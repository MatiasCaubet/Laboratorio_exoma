import os
from decimal import Decimal
from django.utils import timezone
import httpx
from usuarios.services import requiere_rol
from usuarios.models import Rol
from gestion_economica.models import MPPreference, MPWebhookEvent, Pago, Cupon
from gestion_economica.schemas import MPPreferenciaIn, MPPreferenciaOut
from gestion_economica.services import validar_cupon_para_canje, canjear_cupon, registrar_pago_particular
from gestion_economica.integridad import _registrar_pago
from estudios.models import Estudio
from gestion_economica.models import Presupuesto
from pacientes.models import Paciente

MERCADOPAGO_SANDBOX = os.getenv('MERCADOPAGO_SANDBOX', 'true').lower() == 'true'
USD_ARS_RATE = Decimal(os.getenv('MERCADOPAGO_USD_ARS_RATE', '1000'))
MP_ACCESS_TOKEN = os.getenv('MERCADOPAGO_ACCESS_TOKEN', '')
MP_BASE_URL = 'https://api.mercadopago.com' if not MERCADOPAGO_SANDBOX else 'https://api.sandbox.mercadopago.com'

class StubMercadoPago:
    def crear_preferencia(self, body):
        return {'id': f'SIM-{body["items"][0]["title"]}', 'init_point': 'https://sandbox.mercadopago.com.ar/checkout/v1/redirect?pref_id=SIM'}
    def consultar_pago(self, payment_id):
        return {'status': 'approved', 'id': payment_id}

class HttpMercadoPago:
    def __init__(self):
        self.headers = {'Authorization': f'Bearer {MP_ACCESS_TOKEN}', 'Content-Type': 'application/json'}
    def crear_preferencia(self, body):
        with httpx.Client() as client:
            r = client.post(f'{MP_BASE_URL}/checkout/preferences', json=body, headers=self.headers, timeout=10)
            r.raise_for_status()
            return r.json()
    def consultar_pago(self, payment_id):
        with httpx.Client() as client:
            r = client.get(f'{MP_BASE_URL}/v1/payments/{payment_id}', headers=self.headers, timeout=10)
            r.raise_for_status()
            return r.json()

def obtener_cliente_mp():
    if MERCADOPAGO_SANDBOX or not MP_ACCESS_TOKEN:
        return StubMercadoPago()
    return HttpMercadoPago()

def crear_preferencia_mp(actor, payload: MPPreferenciaIn) -> MPPreferenciaOut:
    requiere_rol(actor, Rol.PACIENTE)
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


def procesar_webhook_mp(payload) -> bool:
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
    pago_info = cliente.consultar_pago(payment_id)
    if pago_info.get('status') != 'approved':
        preference.estado = 'rechazado'
        preference.save()
        obj.procesado = True
        obj.save()
        return True
    preference.estado = 'aprobado'
    preference.mp_payment_id = payment_id
    preference.save()
    pago = Pago.objects.create(
        importe=preference.importe_neto_ars,
        origen='mercadopago',
        id_estudio=preference.id_estudio,
    )
    _registrar_pago(pago.id_pago)
    obj.procesado = True
    obj.save()
    return True
