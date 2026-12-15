import os
import hmac
import hashlib
import json
import uuid
import logging
from decimal import Decimal
from urllib.parse import urlparse
from django.utils import timezone
from django.db import transaction
from django.conf import settings
import httpx
from usuarios.services import requiere_rol
from usuarios.roles import PACIENTE as ROL_PACIENTE_STR
from gestion_economica.models import MPPreference, MPWebhookEvent, Pago, Cupon
from gestion_economica.schemas import MPPreferenciaIn, MPPreferenciaOut
from gestion_economica.services import (
    validar_cupon_para_canje,
    canjear_cupon,
    validar_bloqueo_por_solicitud,
    validar_plazo_pago,
    porcentaje_cobertura_estudio,
    ESTADOS_PAGABLES,
    _elegir_modalidad,
)
from gestion_economica.integridad import _registrar_pago
from estudios.estados import EstadoEstudio
from estudios.models import Estudio
from gestion_economica.models import Presupuesto
from pacientes.models import Paciente
from config.errores import ConflictoDeDominio, ErrorDeIntegracion, ErrorDeDominio

# Modo: con MERCADOPAGO_ACCESS_TOKEN se usa la API real de Mercado Pago. Las credenciales de prueba (TEST-…) ya son
# el entorno de prueba de MP; no existe otro host de «sandbox». Sin token, o con MERCADOPAGO_SANDBOX=true y sin token,
# se usa el stub, que simula el checkout y vuelve a la app como pago aprobado.
MERCADOPAGO_SANDBOX = os.getenv('MERCADOPAGO_SANDBOX', 'true').lower() == 'true'
USD_ARS_RATE = Decimal(os.getenv('MERCADOPAGO_USD_ARS_RATE', '1000'))
MP_ACCESS_TOKEN = os.getenv('MERCADOPAGO_ACCESS_TOKEN', '')
MP_WEBHOOK_SECRET = os.getenv('MERCADOPAGO_WEBHOOK_SECRET', '')
MP_CUOTAS_MAX = int(os.getenv('MERCADOPAGO_CUOTAS_MAX', '12'))
MP_BASE_URL = 'https://api.mercadopago.com'

class StubMercadoPago:
    """Checkout simulado: en lugar de una página de MP que no existe, vuelve directo a la URL de éxito de la app
    con un payment_id simulado, como lo haría Mercado Pago después de un pago aprobado."""
    simulado = True

    def crear_preferencia(self, body):
        uid = uuid.uuid4().hex[:8]
        externa = body.get('external_reference', '')
        exito = body['back_urls']['success']
        separador = '&' if '?' in exito else '?'
        retorno = (f'{exito}{separador}payment_id=SIM-PAY-{uid}&collection_id=SIM-PAY-{uid}'
                   f'&status=approved&collection_status=approved&external_reference={externa}')
        return {'id': f'SIM-{externa}-{uid}', 'init_point': retorno, 'sandbox_init_point': retorno}

    def consultar_pago(self, payment_id):
        return {'status': 'approved', 'id': payment_id}

class HttpMercadoPago:
    simulado = False

    def __init__(self):
        self.headers = {'Authorization': f'Bearer {MP_ACCESS_TOKEN}', 'Content-Type': 'application/json'}

    def _request(self, method: str, path: str, **kwargs):
        """Wrapper con manejo de errores httpx -> ErrorDeIntegracion (503/502)."""
        url = f'{MP_BASE_URL}{path}'
        try:
            with httpx.Client(timeout=10) as client:
                r = client.request(method, url, headers=self.headers, **kwargs)
                r.raise_for_status()
                return r.json()
        except httpx.TimeoutException as e:
            raise ErrorDeIntegracion('Mercado Pago: timeout') from e
        except httpx.HTTPStatusError as e:
            try:
                error_body = e.response.text
            except Exception:
                error_body = ''
            logging.warning('Mercado Pago HTTP %s error for %s %s: %s', e.response.status_code, method, url, error_body[:500])
            if 500 <= e.response.status_code < 600:
                raise ErrorDeIntegracion('Mercado Pago: servicio no disponible') from e
            raise ErrorDeIntegracion(f'Mercado Pago: error {e.response.status_code}') from e
        except httpx.RequestError as e:
            raise ErrorDeIntegracion('Mercado Pago: error de conexión') from e

    def crear_preferencia(self, body):
        return self._request('POST', '/checkout/preferences', json=body)

    def consultar_pago(self, payment_id):
        return self._request('GET', f'/v1/payments/{payment_id}')

def obtener_cliente_mp():
    if not MP_ACCESS_TOKEN:
        return StubMercadoPago()
    return HttpMercadoPago()


def _estudio_pagable_del_paciente(actor, id_estudio: int, *, bloquear: bool = False):
    """Mismas reglas que el pago particular simulado (V04, ESC-12): Estudio existente, del Paciente autenticado,
    en CREADO, POR_PAGAR o PENDIENTE_AUTORIZACION (ESTADOS_PAGABLES), con Presupuesto emitido y sin Pago previo."""
    from config.errores import PermisoDenegado, RecursoNoEncontrado, TransicionInvalida
    from pacientes.models import Paciente
    consulta = Estudio.objects.select_for_update() if bloquear else Estudio.objects
    estudio = consulta.filter(pk=id_estudio).first()
    paciente = Paciente.objects.filter(id_usuario=actor).first()
    if estudio is None or paciente is None or estudio.id_paciente_id != paciente.id_paciente:
        # 404 también para un Estudio ajeno: no se revela que existe.
        raise RecursoNoEncontrado("Estudio no encontrado.")
    if estudio.estado not in ESTADOS_PAGABLES:
        raise ErrorDeDominio("El estudio no está en un estado que permita pagar.")
    presupuesto = Presupuesto.objects.filter(id_estudio=estudio).first()
    if presupuesto is None:
        raise RecursoNoEncontrado("Presupuesto no emitido para este estudio.")
    if Pago.objects.filter(id_estudio=estudio).exists():
        raise TransicionInvalida("El estudio ya tiene un pago registrado.")
    return estudio, presupuesto

def _validar_firma_webhook(raw_body: bytes, signature_header: str = '', request_id: str = '', data_id: str = '') -> bool:
    """
    Valida la firma x-signature de Mercado Pago: x-signature = «ts=<ts>,v1=<hmac>», donde
    hmac = HMAC-SHA256(secret, «id:<data.id>;request-id:<x-request-id>;ts:<ts>;»). data.id llega como query param
    (en minúsculas si es alfanumérico); las partes ausentes se omiten del manifiesto, como indica la documentación.
    Sin secret no se valida (entorno local sin webhook público).
    """
    if not MP_WEBHOOK_SECRET:
        return True
    if not signature_header:
        return False
    try:
        # Parsear header: "ts=1234567890,v1=abcdef..."
        parts = dict(part.strip().split('=', 1) for part in signature_header.split(','))
        ts = parts.get('ts')
        v1 = parts.get('v1')
        if not ts or not v1:
            return False
        if not data_id:
            try:
                data_id = str((json.loads(raw_body.decode('utf-8')) or {}).get('data', {}).get('id') or '')
            except Exception:
                data_id = ''
        manifiesto = ''
        if data_id:
            manifiesto += f'id:{data_id.lower() if data_id.isalnum() else data_id};'
        if request_id:
            manifiesto += f'request-id:{request_id};'
        manifiesto += f'ts:{ts};'
        expected = hmac.new(MP_WEBHOOK_SECRET.encode(), manifiesto.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(v1, expected)
    except Exception:
        return False

def crear_preferencia_mp(actor, payload: MPPreferenciaIn) -> MPPreferenciaOut:
    requiere_rol(actor, ROL_PACIENTE_STR)
    # Validar cuotas contra límite configurado
    if payload.cuotas > MP_CUOTAS_MAX:
        from config.errores import ErrorDeDominio
        raise ErrorDeDominio(f'Máximo {MP_CUOTAS_MAX} cuotas permitidas.')

    estudio, presupuesto = _estudio_pagable_del_paciente(actor, payload.id_estudio)
    # D-32: no crear preferencia de Mercado Pago si hay solicitud pendiente o reclamo en curso.
    validar_bloqueo_por_solicitud(estudio.id_estudio)
    # D-40: plazo para pagar vencido -> no se puede pagar
    validar_plazo_pago(estudio)
    # D-35: con cobertura total (100%), una Autorizada ya habilita y no se puede
    # crear preferencia MP. Con cobertura parcial se puede pagar el saldo (el
    # importe se ajusta en el commit 8-3).
    pct = porcentaje_cobertura_estudio(estudio.id_estudio)
    if pct is not None and pct >= 100:
        raise ConflictoDeDominio(
            "No se puede crear la preferencia de Mercado Pago: el estudio ya tiene "
            "una autorización de obra social vigente con cobertura total."
        )
    # D-36 (commit 8-3): importe_neto_usd arranca en importe_base (saldo tras cobertura parcial);
    # sin Autorizada (pct=None) no hay descuento de obra social: importe_base = bruto.
    importe_bruto = presupuesto.importe
    if pct is None:
        importe_base = importe_bruto
    else:
        importe_base = (importe_bruto * (Decimal('1') - pct / Decimal('100'))).quantize(Decimal('0.01'))
    importe_neto_usd = importe_base
    cupon_codigo = payload.cupon_codigo
    if cupon_codigo:
        validar_cupon_para_canje(actor, cupon_codigo)
        cupon = Cupon.objects.get(codigo=cupon_codigo)
        descuento = Decimal(cupon.porcentaje_descuento) / Decimal('100')
        importe_neto_usd = (importe_neto_usd * (Decimal('1') - descuento)).quantize(Decimal('0.01'))
    importe_neto_ars = importe_neto_usd * USD_ARS_RATE
    cliente = obtener_cliente_mp()
    referencia = f'{estudio.id_estudio}:{uuid.uuid4().hex[:12]}'
    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
    webhook_url = getattr(settings, 'MERCADOPAGO_WEBHOOK_URL', '')
    # Si webhook_url es https público, usar su origen para back_urls y habilitar auto_return
    use_public_origin = False
    public_origin = ''
    if webhook_url and webhook_url.strip().lower().startswith('https://'):
        try:
            parsed = urlparse(webhook_url.strip())
            if parsed.scheme == 'https' and parsed.netloc:
                public_origin = f'{parsed.scheme}://{parsed.netloc}'
                use_public_origin = True
        except Exception:
            use_public_origin = False

    if use_public_origin:
        base_back = f'{public_origin.rstrip("/")}/api/gestion-economica/pagos/mercadopago/retorno?estudio={estudio.id_estudio}'
        success_url = f'{base_back}&mp_status=success'
        failure_url = f'{base_back}&mp_status=failure'
        pending_url = f'{base_back}&mp_status=pending'
        is_public_https = True
    else:
        base_back = f'{frontend_url.rstrip("/")}/paciente/presupuesto?estudio={estudio.id_estudio}'
        success_url = f'{base_back}&mp_status=success'
        failure_url = f'{base_back}&mp_status=failure'
        pending_url = f'{base_back}&mp_status=pending'
        is_public_https = success_url.lower().startswith('https://') and 'localhost' not in success_url.lower() and '127.0.0.1' not in success_url.lower()

    body = {
        'items': [{'title': f'Estudio Exoma {estudio.id_estudio}', 'quantity': 1, 'unit_price': float(importe_neto_ars), 'currency_id': 'ARS'}],
        'back_urls': {
            'success': success_url,
            'failure': failure_url,
            'pending': pending_url,
        },
        'external_reference': referencia,
        'payment_methods': {'installments': MP_CUOTAS_MAX},
    }
    if is_public_https:
        body['auto_return'] = 'approved'
    if webhook_url:
        # solo incluir si es https valida
        if webhook_url.strip().lower().startswith('https://'):
            body['notification_url'] = webhook_url.strip()
    resp = cliente.crear_preferencia(body)
    preference_id = resp.get('id') or f'SIM-{estudio.id_estudio}-{int(timezone.now().timestamp())}'
    # Con credenciales de prueba (TEST-…) MP devuelve también sandbox_init_point; se usa ese para el checkout.
    init_point = (resp.get('sandbox_init_point') if MP_ACCESS_TOKEN.startswith('TEST-') else None) or resp.get('init_point')
    if not init_point:
        raise ErrorDeIntegracion('Mercado Pago: la preferencia no trae URL de pago')
    MPPreference.objects.create(
        id_estudio=estudio,
        preference_id=preference_id,
        init_point=init_point,
        cuotas=payload.cuotas,
        cupon_codigo=cupon_codigo,
        importe_neto_usd=importe_neto_usd,
        importe_neto_ars=importe_neto_ars,
        cotizacion_usd_ars=USD_ARS_RATE,
        estado='pendiente',
        external_reference=referencia,
    )
    return MPPreferenciaOut(preference_id=preference_id, init_point=init_point, sandbox_init_point=init_point,
                            simulado=getattr(cliente, 'simulado', False))


def _consultar_pago_mp(cliente, payment_id: str, logger):
    """Consulta el pago en MP con reintentos cortos. Devuelve None si no se pudo (MP reintentará el webhook)."""
    import time
    for intento in range(5):
        try:
            return cliente.consultar_pago(payment_id)
        except Exception as e:
            logger.warning('Error consultando pago MP %s intento %d: %s', payment_id, intento + 1, e)
            if intento < 4:
                time.sleep(1.0)
    logger.error('Error consultando pago MP %s', payment_id)
    return None


def _preferencia_de_referencia(referencia: str):
    """external_reference = «<id_estudio>:<token>», único por preferencia. Se acepta también un preference_id y,
    para preferencias anteriores a ese formato, el id del Estudio (la más reciente sin referencia propia)."""
    if not referencia:
        return None
    pref = MPPreference.objects.select_for_update().filter(external_reference=referencia).first()
    if pref is None:
        pref = MPPreference.objects.select_for_update().filter(preference_id=referencia).first()
    if pref is None and referencia.isdigit():
        pref = (MPPreference.objects.select_for_update()
                .filter(id_estudio_id=int(referencia), external_reference__isnull=True)
                .order_by('-id_preferencia').first())
    return pref


def _aprobar_pago_mp(pref, payment_id: str, pago_info: dict, logger) -> dict:
    """Registra el Pago de un pago aprobado en MP con las reglas del pago particular (V04, ESC-12, AGENTS §7):
    Estudio bloqueado, en CREADO, POR_PAGAR o PENDIENTE_AUTORIZACION (ESTADOS_PAGABLES), y pago único.
    Si ya existe el Pago de MP del Estudio, es idempotente."""
    estudio = Estudio.objects.select_for_update().get(pk=pref.id_estudio_id)
    try:
        cuotas = int(pago_info.get('installments') or 1)
    except (TypeError, ValueError):
        cuotas = 1
    monto = pago_info.get('transaction_amount')
    if monto is not None and abs(Decimal(str(monto)) - Decimal(pref.importe_neto_ars)) > Decimal('0.01'):
        # El cobro no corresponde a esta preferencia: no se registra el Pago y se deja para revisión manual.
        logger.error('Pago MP %s por %s no coincide con la preferencia %s (%s)', payment_id, monto,
                     pref.preference_id, pref.importe_neto_ars)
        return {'ok': False, 'detail': 'monto_no_coincide'}

    pago_mp = Pago.objects.filter(id_estudio=estudio, origen='mercadopago').first()
    if pago_mp is None and Presupuesto.objects.filter(id_estudio=estudio, fecha_desistimiento__isnull=False).exists():
        # D-43: el Paciente desistió después de crear la preferencia. El cobro no habilita el Estudio y queda para
        # gestión manual, igual que un cobro sobre un Estudio ya pagado.
        logger.error('Pago MP %s aprobado para el estudio %s, del que el Paciente desistió', payment_id, estudio.pk)
        pref.estado, pref.mp_payment_id = 'rechazado', payment_id
        pref.save()
        return {'ok': False, 'detail': 'estudio_desistido'}
    if pago_mp:
        pago_previo = (MPPreference.objects.filter(id_estudio=estudio, estado='aprobado')
                       .exclude(mp_payment_id__isnull=True).exclude(mp_payment_id='')
                       .values_list('mp_payment_id', flat=True).first())
        if pago_previo and pago_previo != payment_id:
            # Doble cobro: otro pago de MP aprobado para un Estudio ya pagado. Se registra para devolverlo a mano.
            logger.error('Doble cobro MP: pago %s aprobado para el estudio %s, ya pagado con %s',
                         payment_id, estudio.pk, pago_previo)
            if pref.mp_payment_id != pago_previo:
                pref.estado, pref.mp_payment_id = 'rechazado', payment_id
                pref.save()
            return {'ok': False, 'detail': 'estudio_ya_pagado'}
        if pago_mp.cuotas_totales != cuotas:
            pago_mp.cuotas_totales = cuotas
            pago_mp.save(update_fields=['cuotas_totales'])
        pref.cuotas, pref.estado, pref.mp_payment_id = cuotas, 'aprobado', payment_id
        pref.save()
        return {'ok': True, 'message': 'aprobado'}
    if Pago.objects.filter(id_estudio=estudio).exists():
        # Pago único: ya se pagó por otro medio. El cobro de MP queda para gestión manual (devolución).
        logger.error('Pago MP %s aprobado para el estudio %s, que ya tenía un pago de otro origen', payment_id, estudio.pk)
        pref.estado, pref.mp_payment_id = 'rechazado', payment_id
        pref.save()
        return {'ok': False, 'detail': 'estudio_ya_pagado'}
    if estudio.estado not in ESTADOS_PAGABLES:
        logger.error('Pago MP %s aprobado para el estudio %s en estado %s', payment_id, estudio.pk, estudio.estado)
        pref.estado, pref.mp_payment_id = 'rechazado', payment_id
        pref.save()
        return {'ok': False, 'detail': 'estado_no_permite_pago'}

    pref.cuotas, pref.estado, pref.mp_payment_id = cuotas, 'aprobado', payment_id
    pref.save()
    pago = Pago.objects.create(importe=pref.importe_neto_usd, origen='mercadopago', id_estudio=estudio,
                               cuotas_totales=cuotas)
    _registrar_pago(pago.id_pago)
    _elegir_modalidad(estudio, EstadoEstudio.POR_PAGAR)
    # El dinero ya se cobró en MP: si el canje del cupón falla no se revierte el Pago (difiere del pago simulado,
    # donde el canje es lo último de la transacción). Se registra para resolverlo a mano.
    if pref.cupon_codigo:
        try:
            with transaction.atomic():   # savepoint: un error de base de datos no inutiliza la transacción
                paciente = estudio.id_paciente
                canjear_cupon(paciente.id_usuario, paciente.id_paciente, pref.cupon_codigo)
        except Exception:
            logger.exception('No se pudo canjear el cupón %s del pago MP %s', pref.cupon_codigo, payment_id)
    try:
        from .services_facturacion import emitir_comprobante_pago
        with transaction.atomic():
            emitir_comprobante_pago(pago)
    except Exception:
        logger.exception('Falló la emisión ARCA del pago %s', pago.pk)
    return {'ok': True, 'message': 'aprobado'}


@transaction.atomic
def procesar_webhook_mp(raw_body: bytes, signature_header: str = '', request_id: str = '', data_id: str = '') -> bool:
    """Webhook de Mercado Pago (público).
    - Con MERCADOPAGO_WEBHOOK_SECRET, una firma ausente o inválida rechaza el evento sin procesarlo.
    - Idempotencia por mp_event_id.
    - El estado y el external_reference salen de la API de MP (consultar_pago), nunca del cuerpo del aviso.
    - El Pago se registra con las reglas de _aprobar_pago_mp.
    """
    logger = logging.getLogger('gestion_economica.mp')
    try:
        payload = json.loads(raw_body.decode('utf-8')) if raw_body else {}
    except Exception:
        logger.exception('Webhook MP body inválido')
        return True

    if not _validar_firma_webhook(raw_body, signature_header, request_id, data_id):
        logger.warning('Webhook MP con firma inválida: se descarta')
        raise ErrorDeDominio('Firma de webhook inválida')

    payment_id = str((payload.get('data') or {}).get('id') or '')
    if not payment_id:
        return True
    # Sin id del evento se usa el del pago, para no mezclar avisos distintos bajo «None».
    mp_event_id = str(payload.get('id') or f'pago-{payment_id}')
    evento, creado = MPWebhookEvent.objects.get_or_create(mp_event_id=mp_event_id, defaults={'payload': payload})
    if not creado and evento.procesado:
        return True

    pago_info = _consultar_pago_mp(obtener_cliente_mp(), payment_id, logger)
    if pago_info is None:
        return True   # sin marcar procesado: MP reintenta

    pref = _preferencia_de_referencia(str(pago_info.get('external_reference') or ''))
    if not pref:
        logger.warning('Webhook MP: sin preferencia para el pago %s', payment_id)
        evento.procesado = True
        evento.save()
        return True

    if pago_info.get('status') != 'approved':
        if pref.estado == 'pendiente':
            pref.estado = 'rechazado'
            pref.save()
        evento.procesado = True
        evento.save()
        return True

    _aprobar_pago_mp(pref, payment_id, pago_info, logger)
    evento.procesado = True
    evento.save()
    logger.info('Webhook MP procesado para payment %s, estudio %s', payment_id, pref.id_estudio_id)
    return True


@transaction.atomic
def confirmar_retorno_mp(actor, payload: dict):
    """Confirmación del retorno del checkout por el Paciente autenticado.

    El Estudio se resuelve siempre (id_estudio o external_reference) y debe ser del Paciente; si no, 404.
    El estado del pago y su external_reference se verifican en la API de MP.
    """
    from config.errores import RecursoNoEncontrado
    from pacientes.models import Paciente
    logger = logging.getLogger('gestion_economica.mp')
    requiere_rol(actor, ROL_PACIENTE_STR)

    referencia = str(payload.get('external_reference') or '')
    pref_ref = _preferencia_de_referencia(referencia)
    id_estudio = payload.get('id_estudio') or (pref_ref.id_estudio_id if pref_ref else None)
    paciente = Paciente.objects.filter(id_usuario=actor).first()
    if (not id_estudio or paciente is None
            or not Estudio.objects.filter(pk=id_estudio, id_paciente=paciente).exists()):
        raise RecursoNoEncontrado("Estudio no encontrado.")
    id_estudio = int(id_estudio)
    if pref_ref and pref_ref.id_estudio_id != id_estudio:
        raise RecursoNoEncontrado("Estudio no encontrado.")
    pref = pref_ref or (MPPreference.objects.select_for_update().filter(id_estudio_id=id_estudio)
                        .order_by('-id_preferencia').first())
    if not pref:
        return {'ok': False, 'detail': 'preferencia_no_encontrada'}

    payment_id = str(payload.get('payment_id') or payload.get('collection_id') or payload.get('id')
                     or pref.mp_payment_id or '')
    if not payment_id:
        return {'ok': False, 'detail': 'payment_id requerido'}

    pago_info = _consultar_pago_mp(obtener_cliente_mp(), payment_id, logger)
    if pago_info is None:
        return {'ok': False, 'detail': 'error_consulta'}
    if pago_info.get('status') != 'approved':
        return {'ok': False, 'detail': 'no_aprobado'}
    # La preferencia que cuenta es la que identifica el pago en MP (su external_reference), no la más reciente.
    referencia_mp = str(pago_info.get('external_reference') or '')
    if referencia_mp:
        pref_pagada = _preferencia_de_referencia(referencia_mp)
        if pref_pagada is None or pref_pagada.id_estudio_id != id_estudio:
            logger.warning('Pago MP %s con external_reference %s ajeno al estudio %s', payment_id, referencia_mp, id_estudio)
            return {'ok': False, 'detail': 'pago_de_otro_estudio'}
        pref = pref_pagada

    resultado = _aprobar_pago_mp(pref, payment_id, pago_info, logger)
    logger.info('Confirmación retorno MP para payment %s estudio %s: %s', payment_id, id_estudio, resultado)
    return resultado
