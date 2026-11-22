import os
import hmac
import hashlib
import json
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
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
        return {'id': f'SIM-{body["items"][0]["title"]}', 'init_point': 'https://sandbox.mercadopago.com.ar/checkout/v1/redirect?pref_id=SIM'}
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
    body = {
        'items': [{'title': f'Estudio Exoma {estudio.id_estudio}', 'quantity': 1, 'unit_price': float(importe_neto_ars), 'currency_id': 'ARS'}],
        'back_urls': {'success': 'https://example.com/success', 'failure': 'https://example.com/failure'},
        'auto_return': 'approved',
        'payment_methods': {'installments': int(payload.cuotas)},
    }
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
    """
    Procesa webhook de Mercado Pago.
    - Idempotencia por mp_event_id
    - Valida firma x-signature (opcional en sandbox) sobre body crudo
    - Consulta API MP para confirmar estado
    - Canjea cupón si aplica
    - Crea Pago + RegistroFinanciero
    - Emite factura ARCA (try/except sin rollback)
    """
    # Parsear JSON del body crudo
    try:
        payload = json.loads(raw_body.decode('utf-8'))
    except Exception:
        # Body inválido - no procesar, dejar que MP reintente
        return True

    # Validar firma (opcional en sandbox) sobre body crudo
    if not _validar_firma_webhook(raw_body, signature_header):
        from config.errores import ErrorDeDominio
        raise ErrorDeDominio('Firma de webhook inválida')

    mp_event_id = str(payload.get('id'))
    obj, created = MPWebhookEvent.objects.get_or_create(mp_event_id=mp_event_id, defaults={'payload': payload})
    if not created:
        return True

    payment_id = str(payload.get('data', {}).get('id'))
    external_ref = payload.get('data', {}).get('external_reference')
    preference_id = external_ref or payment_id

    try:
        preference = MPPreference.objects.select_for_update().get(preference_id=preference_id)
    except MPPreference.DoesNotExist:
        return True

    if preference.estado == 'aprobado':
        obj.procesado = True
        obj.save()
        return True

    cliente = obtener_cliente_mp()
    try:
        pago_info = cliente.consultar_pago(payment_id)
    except Exception:
        # Si falla la consulta a MP (timeout, red), NO marcar como procesado.
        # Devolver True para que MP no reintente indefinidamente, pero NO tocar preference ni obj.
        # En producción: loggear y enviar a cola de reintento manual.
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

    pago = Pago.objects.create(
        importe=preference.importe_neto_ars,
        origen='mercadopago',
        id_estudio=preference.id_estudio,
    )
    _registrar_pago(pago.id_pago)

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
    return True
