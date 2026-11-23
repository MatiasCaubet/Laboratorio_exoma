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
from gestion_economica.services import validar_cupon_para_canje, canjear_cupon
from gestion_economica.integridad import _registrar_pago
from estudios.models import Estudio
from gestion_economica.models import Presupuesto
from pacientes.models import Paciente
from config.errores import ErrorDeIntegracion, ErrorDeDominio

MERCADOPAGO_SANDBOX = os.getenv('MERCADOPAGO_SANDBOX', 'true').lower() == 'true'
USD_ARS_RATE = Decimal(os.getenv('MERCADOPAGO_USD_ARS_RATE', '1000'))
MP_ACCESS_TOKEN = os.getenv('MERCADOPAGO_ACCESS_TOKEN', '')
MP_WEBHOOK_SECRET = os.getenv('MERCADOPAGO_WEBHOOK_SECRET', '')
MP_CUOTAS_MAX = int(os.getenv('MERCADOPAGO_CUOTAS_MAX', '12'))
MP_BASE_URL = 'https://api.mercadopago.com' if not MERCADOPAGO_SANDBOX else 'https://api.sandbox.mercadopago.com'

class StubMercadoPago:
    def crear_preferencia(self, body):
        uid = uuid.uuid4().hex[:8]
        title = body["items"][0]["title"]
        return {'id': f'SIM-{title}-{uid}', 'init_point': f'https://sandbox.mercadopago.com.ar/checkout/v1/redirect?pref_id=SIM-{uid}'}
    def consultar_pago(self, payment_id):
        return {'status': 'approved', 'id': payment_id}

class HttpMercadoPago:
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
    if MERCADOPAGO_SANDBOX or not MP_ACCESS_TOKEN:
        return StubMercadoPago()
    return HttpMercadoPago()

def _validar_firma_webhook(raw_body: bytes, signature_header: str = '') -> bool:
    """
    Valida firma x-signature de Mercado Pago (HMAC SHA256) sobre el body crudo.
    Según docs MP: x-signature = ts=<timestamp>,v1=<hmac_sha256(raw_body, secret)>
    En sandbox/stub mode, saltamos validación si no hay secret.
    """
    if not MP_WEBHOOK_SECRET or MERCADOPAGO_SANDBOX:
        return True
    if not signature_header:
        return False
    try:
        # Parsear header: "ts=1234567890,v1=abcdef..."
        parts = dict(part.split('=') for part in signature_header.split(','))
        ts = parts.get('ts')
        v1 = parts.get('v1')
        if not ts or not v1:
            return False
        # Recalcular HMAC sobre body crudo
        expected = hmac.new(
            MP_WEBHOOK_SECRET.encode(),
            raw_body,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(v1, expected)
    except Exception:
        return False

def crear_preferencia_mp(actor, payload: MPPreferenciaIn) -> MPPreferenciaOut:
    requiere_rol(actor, ROL_PACIENTE_STR)
    # Validar cuotas contra límite configurado
    if payload.cuotas > MP_CUOTAS_MAX:
        from config.errores import ErrorDeDominio
        raise ErrorDeDominio(f'Máximo {MP_CUOTAS_MAX} cuotas permitidas.')

    estudio = Estudio.objects.get(id_estudio=payload.id_estudio)
    presupuesto = Presupuesto.objects.filter(id_estudio=estudio).first()
    importe_neto_usd = presupuesto.importe if presupuesto else Decimal('500')
    cupon_codigo = payload.cupon_codigo
    if cupon_codigo:
        validar_cupon_para_canje(actor, cupon_codigo)
        cupon = Cupon.objects.get(codigo=cupon_codigo)
        descuento = Decimal(cupon.porcentaje_descuento) / Decimal('100')
        importe_neto_usd = importe_neto_usd * (Decimal('1') - descuento)
    importe_neto_ars = importe_neto_usd * USD_ARS_RATE
    cliente = obtener_cliente_mp()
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
        'external_reference': str(estudio.id_estudio),
        'payment_methods': {'installments': 12},
    }
    if is_public_https:
        body['auto_return'] = 'approved'
    if webhook_url:
        # solo incluir si es https valida
        if webhook_url.strip().lower().startswith('https://'):
            body['notification_url'] = webhook_url.strip()
    resp = cliente.crear_preferencia(body)
    preference_id = resp.get('id', f'SIM-{estudio.id_estudio}-{int(timezone.now().timestamp())}')
    init_point = resp.get('init_point', f'https://sandbox.mercadopago.com.ar/checkout/v1/redirect?pref_id={preference_id}')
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
    )
    return MPPreferenciaOut(preference_id=preference_id, init_point=init_point, sandbox_init_point=init_point)


@transaction.atomic
def procesar_webhook_mp(raw_body: bytes, signature_header: str = '') -> bool:
    logger = logging.getLogger('gestion_economica.mp')
    """
    Procesa webhook de Mercado Pago.
    - Idempotencia por mp_event_id
    - Valida firma x-signature (opcional en sandbox) sobre body crudo
    - Consulta API MP para confirmar estado
    - Canjea cupón si aplica
    - Crea Pago + RegistroFinanciero
    - Emite factura ARCA (try/except sin rollback)
    """
    logger.info('Webhook MP recibido, size=%d', len(raw_body) if raw_body else 0)
    # Parsear JSON del body crudo
    try:
        payload = json.loads(raw_body.decode('utf-8')) if raw_body else {}
    except Exception as e:
        logger.exception('Webhook MP body inválido')
        return True

    # Validar firma (opcional en sandbox) sobre body crudo
    firma_ok = _validar_firma_webhook(raw_body, signature_header)
    if not firma_ok:
        # En desarrollo/sandbox sin secret, seguimos si la consulta API confirma aprobación
        is_dev = (not MP_WEBHOOK_SECRET) or MERCADOPAGO_SANDBOX or MP_ACCESS_TOKEN.startswith('TEST-') or MP_ACCESS_TOKEN.startswith('APP_USR-')
        if is_dev:
            logger.warning('Firma webhook MP no válida, pero ambiente dev/sandbox: se continúa con verificación API')
        else:
            from config.errores import ErrorDeDominio
            raise ErrorDeDominio('Firma de webhook inválida')

    mp_event_id = str(payload.get('id'))
    obj, created = MPWebhookEvent.objects.get_or_create(mp_event_id=mp_event_id, defaults={'payload': payload})
    if not created:
        return True

    payment_id = str(payload.get('data', {}).get('id'))
    # Primero consultar MP para obtener external_reference y estado real
    cliente = obtener_cliente_mp()
    import time
    pago_info = None
    for attempt in range(5):
        try:
            pago_info = cliente.consultar_pago(payment_id)
            break
        except Exception:
            logger.warning('Error consultando pago MP %s intento %d', payment_id, attempt+1)
            if attempt < 4:
                time.sleep(1.0)
            else:
                logger.exception('Error consultando pago MP %s', payment_id)
                return True

    # external_reference viene del pago en MP (lo seteamos como estudio.id_estudio al crear preferencia)
    external_ref = pago_info.get('external_reference') or payload.get('data', {}).get('external_reference')
    preference_id = payload.get('data', {}).get('preference_id') or payload.get('data', {}).get('id')

    # Buscar MPPreference por preference_id o por estudio via external_reference
    preference = None
    if preference_id:
        try:
            preference = MPPreference.objects.select_for_update().get(preference_id=preference_id)
        except MPPreference.DoesNotExist:
            preference = None

    if not preference and external_ref:
        # Si external_ref es numérico, es id_estudio; si no, puede ser preference_id
        try:
            estudio_id = int(external_ref)
            preference = MPPreference.objects.select_for_update().filter(id_estudio_id=estudio_id, estado='pendiente').order_by('-id_preferencia').first()
        except ValueError:
            # No numérico → intentar como preference_id
            try:
                preference = MPPreference.objects.select_for_update().get(preference_id=external_ref)
            except MPPreference.DoesNotExist:
                preference = None
        except Exception:
            preference = None

    if not preference:
        logger.warning('MPPreference no encontrada para payment %s external_ref %s', payment_id, external_ref)
        return True

    # Actualizar cuotas reales desde MP
    try:
        installments = int(pago_info.get('installments') or 1)
    except Exception:
        installments = 1
    if preference.cuotas != installments:
        preference.cuotas = installments
        preference.save()

    if preference.estado == 'aprobado':
        obj.procesado = True
        obj.save()
        return True

    if pago_info.get('status') != 'approved':
        preference.estado = 'rechazado'
        preference.save()
        obj.procesado = True
        obj.save()
        return True

    preference.estado = 'aprobado'
    preference.mp_payment_id = payment_id
    preference.save()

    # Canjear cupón si aplica (obtener paciente del estudio)
    if preference.cupon_codigo:
        try:
            from .services import canjear_cupon
            # preference.id_estudio.id_paciente es el Paciente (FK)
            paciente = preference.id_estudio.id_paciente
            if paciente:
                # actor debe ser el usuario del paciente (paciente.id_usuario)
                canjear_cupon(paciente.id_usuario, paciente.id_paciente, preference.cupon_codigo)
        except Exception:
            # No fallar el pago si el canje falla; log en producción
            pass

    # Pago idempotente
    pago_existente = Pago.objects.filter(id_estudio=preference.id_estudio, origen='mercadopago').first()
    if not pago_existente:
        pago = Pago.objects.create(
            importe=preference.importe_neto_usd,
            origen='mercadopago',
            id_estudio=preference.id_estudio,
            cuotas_totales=installments,
        )
        _registrar_pago(pago.id_pago)
    else:
        pago = pago_existente
        if pago.cuotas_totales != installments:
            pago.cuotas_totales = installments
            pago.save(update_fields=['cuotas_totales'])

    # Facturación ARCA post-pago sin revertir cobro
    from .services_facturacion import obtener_facturador_arca
    from gestion_economica.models import FacturaEmitida
    from datetime import datetime, date
    try:
        facturador = obtener_facturador_arca()
        # Obtener paciente para facturación (preference.id_estudio.id_paciente es el Paciente)
        paciente = preference.id_estudio.id_paciente
        resultado = facturador.emitir_factura(pago, paciente, preference.id_estudio)
        vto_date = None
        try:
            vto_date = datetime.strptime(resultado.vto_cae, '%Y-%m-%d').date()
        except Exception:
            vto_date = date(1900, 1, 1)
        FacturaEmitida.objects.create(
            id_pago=pago,
            cae=resultado.cae,
            vto_cae=vto_date,
            numero_comprobante=resultado.numero_comprobante,
            xml_request='',
            xml_response='',
            estado='emitida'
        )
    except Exception:
        # No revertir pago, registrar error
        FacturaEmitida.objects.create(
            id_pago=pago,
            cae='',
            vto_cae=date(1900, 1, 1),  # fecha dummy para campo NOT NULL
            numero_comprobante='',
            xml_request='',
            xml_response='',
            estado='error'
        )

    obj.procesado = True
    obj.save()
    logger.info('Webhook MP procesado para payment %s, estudio %s', payment_id, preference.id_estudio_id)
    return True


def confirmar_retorno_mp(actor, payload: dict):
    logger = logging.getLogger('gestion_economica.mp')
    requiere_rol(actor, ROL_PACIENTE_STR)
    payment_id = str(payload.get('payment_id') or payload.get('id') or '')
    status = str(payload.get('status') or '').lower()
    external_ref = str(payload.get('external_reference') or payload.get('external_reference') or '')
    if not payment_id or not external_ref:
        # Intentar buscar por estudio si viene id_estudio
        estudio_id = payload.get('id_estudio')
        if estudio_id:
            try:
                pref = MPPreference.objects.filter(id_estudio_id=estudio_id).order_by('-id_preferencia').first()
                if pref:
                    external_ref = str(pref.preference_id)
                    payment_id = pref.mp_payment_id or payment_id
            except Exception:
                pass
    if not payment_id:
        return {'ok': False, 'detail': 'payment_id requerido'}
    # Idempotente: consultar MP con reintentos cortos si 404
    cliente = obtener_cliente_mp()
    import time
    pago_info = None
    for attempt in range(5):
        try:
            pago_info = cliente.consultar_pago(payment_id)
            break
        except Exception as e:
            logger.warning('Error consultando pago MP %s intento %d: %s', payment_id, attempt+1, e)
            if attempt < 4:
                time.sleep(1.0)
            else:
                logger.exception('Error confirmando retorno MP %s', payment_id)
                return {'ok': False, 'detail': 'error_consulta'}
    if not pago_info or pago_info.get('status') != 'approved':
        return {'ok': False, 'detail': 'no_aprobado'}
    # Registrar pago idempotente
    try:
        pref = MPPreference.objects.select_for_update().get(preference_id=external_ref)
    except MPPreference.DoesNotExist:
        # Buscar por external_reference = estudio id
        try:
            pref = MPPreference.objects.select_for_update().get(id_estudio_id=int(external_ref))
        except Exception:
            pref = None
    if not pref:
        return {'ok': False, 'detail': 'preferencia_no_encontrada'}
    # Persistir cuotas reales devueltas por MP
    try:
        installments = int(pago_info.get('installments') or 1)
    except Exception:
        installments = 1
    if pref.cuotas != installments:
        pref.cuotas = installments
    pref.estado = 'aprobado'
    pref.mp_payment_id = payment_id
    pref.save()
    # Crear pago si no existe
    from gestion_economica.models import Pago
    pago_existente = Pago.objects.filter(id_estudio=pref.id_estudio, origen='mercadopago').first()
    if not pago_existente:
        pago = Pago.objects.create(importe=pref.importe_neto_usd, origen='mercadopago', id_estudio=pref.id_estudio, cuotas_totales=installments)
        from gestion_economica.integridad import _registrar_pago
        _registrar_pago(pago.id_pago)
    else:
        if pago_existente.cuotas_totales != installments:
            pago_existente.cuotas_totales = installments
            pago_existente.save(update_fields=['cuotas_totales'])
    logger.info('Confirmación retorno MP aprobada para payment %s estudio %s', payment_id, pref.id_estudio_id)
    return {'ok': True, 'message': 'aprobado'}

