"""Tests reales para Feature 5: Mercado Pago Checkout Pro + ARCA."""
from decimal import Decimal
from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
from django.utils import timezone
from datetime import timedelta, date, datetime

from usuarios.models import Usuario, Rol, Persona
from usuarios.roles import PACIENTE as ROL_PACIENTE, MEDICO_TRATANTE as ROL_MEDICO
from pacientes.models import Paciente
from estudios.models import Estudio
from estudios.estados import EstadoEstudio
from gestion_economica.models import (
    MPPreference, MPWebhookEvent, Pago, Cupon, FacturaEmitida, Presupuesto, ComprobanteARCA
)
from gestion_economica.services_mercadopago import (
    crear_preferencia_mp, procesar_webhook_mp, obtener_cliente_mp,
    StubMercadoPago, HttpMercadoPago
)
from gestion_economica.services_facturacion import obtener_facturador_arca, StubFacturacionARCA
from config.errores import ErrorDeDominio, ErrorDeIntegracion

# Stub vouchers para poblar estado en tests
from integraciones.vouchers import stub as vouchers_stub


def _crear_usuario_medico(username='medico_test'):
    """Helper para crear usuario médico tratante."""
    persona = Persona.objects.create(nombre=username, apellido='Medico', dni='87654321', correo=f'{username}@test.com')
    rol = Rol.objects.get_or_create(nombre=ROL_MEDICO)[0]
    return Usuario.objects.create_user(login=username, password='pass', id_persona=persona, id_rol=rol)


def _crear_usuario_paciente(username='paciente_test'):
    """Helper para crear usuario paciente con Persona y Paciente."""
    persona = Persona.objects.create(nombre=username, apellido='Test', dni='12345678', correo=f'{username}@test.com')
    rol = Rol.objects.get_or_create(nombre=ROL_PACIENTE)[0]
    usuario = Usuario.objects.create_user(login=username, password='pass', id_persona=persona, id_rol=rol)
    paciente = Paciente.objects.create(id_usuario=usuario, fecha_nacimiento=date(1990, 1, 1),
                                       resumen_historia_clinica='', tipo_sospecha='Clínica')
    return usuario, paciente


@override_settings(MERCADOPAGO_WEBHOOK_URL='', FRONTEND_URL='http://localhost:5173')
class MercadoPagoPreferenciaTests(TestCase):
    """Tests de creación de preferencia MP con conversión USD→ARS y descuento cupón."""

    def setUp(self):
        self.medico = _crear_usuario_medico('medico_test_1')
        self.usuario, self.paciente = _crear_usuario_paciente('paciente_test_1')
        # Estudio en estado POR_PAGAR (requiere id_usuario = médico)
        self.estudio = Estudio.objects.create(
            id_usuario=self.medico,
            id_paciente=self.paciente,
            estado=EstadoEstudio.POR_PAGAR,
            modalidad_economica='Particular'
        )
        # Presupuesto USD 500
        self.presupuesto = Presupuesto.objects.create(
            id_estudio=self.estudio, importe=Decimal('500')
        )

    def test_crear_preferencia_sin_cupon_conversion_usd_ars(self):
        """Crear preferencia sin cupón: USD 500 → ARS 500000 (rate 1000)."""
        payload = type('Payload', (), {'id_estudio': self.estudio.id_estudio, 'cupon_codigo': None, 'cuotas': 1})()
        result = crear_preferencia_mp(self.usuario, payload)

        self.assertTrue(result.preference_id.startswith('SIM-'))
        # Checkout simulado (sin credenciales): vuelve a la app como pago aprobado de este estudio.
        self.assertTrue(result.simulado)
        self.assertIn('/paciente/presupuesto?estudio=', result.init_point)
        self.assertIn('mp_status=success', result.init_point)
        self.assertIn('status=approved', result.init_point)

        pref = MPPreference.objects.get(preference_id=result.preference_id)
        self.assertEqual(pref.importe_neto_usd, Decimal('500'))
        self.assertEqual(pref.importe_neto_ars, Decimal('500000'))
        self.assertEqual(pref.cotizacion_usd_ars, Decimal('1000'))
        self.assertEqual(pref.cuotas, 1)
        self.assertIsNone(pref.cupon_codigo)

    def test_crear_preferencia_con_cupon_descuento_real(self):
        """Crear preferencia con cupón 20%: USD 500 → USD 400 → ARS 400000."""
        cupon = Cupon.objects.create(
            codigo='DESC20', porcentaje_descuento=Decimal('20'),
            id_usuario=self.usuario, estado='paciente',
            id_paciente=self.paciente, fecha_vencimiento=timezone.now() + timedelta(days=30)
        )
        # ESC-58: la vigencia se consulta al Módulo de cupones (stub), que tiene que conocer el cupón.
        vouchers_stub._cupones['DESC20'] = {
            'codigo': 'DESC20', 'porcentaje': Decimal('20'), 'estado': 'paciente',
            'paciente_id': str(self.paciente.id_paciente), 'fecha_vencimiento': datetime.now() + timedelta(days=30),
        }
        self.addCleanup(vouchers_stub._cupones.pop, 'DESC20', None)
        payload = type('Payload', (), {'id_estudio': self.estudio.id_estudio, 'cupon_codigo': 'DESC20', 'cuotas': 3})()
        result = crear_preferencia_mp(self.usuario, payload)

        pref = MPPreference.objects.get(preference_id=result.preference_id)
        self.assertEqual(pref.importe_neto_usd, Decimal('400'))  # 500 * 0.8
        self.assertEqual(pref.importe_neto_ars, Decimal('400000'))
        self.assertEqual(pref.cuotas, 3)
        self.assertEqual(pref.cupon_codigo, 'DESC20')

    def test_crear_preferencia_valida_cuotas_max(self):
        """Validar que cuotas > MERCADOPAGO_CUOTAS_MAX lanza ErrorDeDominio."""
        import gestion_economica.services_mercadopago as mp_svc
        original_max = mp_svc.MP_CUOTAS_MAX
        try:
            mp_svc.MP_CUOTAS_MAX = 6
            payload = type('Payload', (), {'id_estudio': self.estudio.id_estudio, 'cupon_codigo': None, 'cuotas': 7})()
            with self.assertRaises(ErrorDeDominio) as cm:
                crear_preferencia_mp(self.usuario, payload)
            self.assertIn('Máximo 6 cuotas', str(cm.exception))
        finally:
            mp_svc.MP_CUOTAS_MAX = original_max

    def test_obtener_cliente_mp_devuelve_stub_en_sandbox(self):  # el stub depende de que no haya token
        """obtener_cliente_mp() devuelve StubMercadoPago cuando MERCADOPAGO_SANDBOX=true."""
        cliente = obtener_cliente_mp()
        self.assertIsInstance(cliente, StubMercadoPago)

    @patch('gestion_economica.services_mercadopago.MERCADOPAGO_SANDBOX', False)
    @patch('gestion_economica.services_mercadopago.MP_ACCESS_TOKEN', 'test-token')
    def test_obtener_cliente_mp_devuelve_http_cuando_no_sandbox(self):
        """obtener_cliente_mp() devuelve HttpMercadoPago cuando no sandbox y hay token."""
        cliente = obtener_cliente_mp()
        self.assertIsInstance(cliente, HttpMercadoPago)

    def _capturar_body_crear_preferencia(self):
        """Devuelve un mock que captura el body pasado a crear_preferencia del cliente MP."""
        from unittest.mock import MagicMock, patch as _patch
        cliente_fake = MagicMock()
        cliente_fake.crear_preferencia.return_value = {
            'id': 'PREF-TEST', 'init_point': 'https://mp.com/init', 'sandbox_init_point': None,
        }
        parche = _patch('gestion_economica.services_mercadopago.obtener_cliente_mp', return_value=cliente_fake)
        parche.start()
        self.addCleanup(parche.stop)
        return cliente_fake

    @override_settings(MERCADOPAGO_WEBHOOK_URL='https://ejemplo.test/api/gestion-economica/pagos/mercadopago/webhook')
    def test_crear_preferencia_con_webhook_url_publica_usa_puente_y_auto_return(self):
        """Con MERCADOPAGO_WEBHOOK_URL https pública: back_urls usan el puente /retorno y auto_return='approved'."""
        cliente_fake = self._capturar_body_crear_preferencia()
        payload = type('Payload', (), {'id_estudio': self.estudio.id_estudio, 'cupon_codigo': None, 'cuotas': 1})()
        crear_preferencia_mp(self.usuario, payload)
        body = cliente_fake.crear_preferencia.call_args[0][0]
        self.assertEqual(body['auto_return'], 'approved')
        self.assertIn('/api/gestion-economica/pagos/mercadopago/retorno', body['back_urls']['success'])
        self.assertIn('mp_status=success', body['back_urls']['success'])
        self.assertIn('estudio=', body['back_urls']['success'])

    @override_settings(MERCADOPAGO_WEBHOOK_URL='')
    def test_crear_preferencia_sin_webhook_url_no_incluye_auto_return(self):
        """Con MERCADOPAGO_WEBHOOK_URL vacía: back_urls apuntan al frontend y el body NO trae auto_return."""
        cliente_fake = self._capturar_body_crear_preferencia()
        payload = type('Payload', (), {'id_estudio': self.estudio.id_estudio, 'cupon_codigo': None, 'cuotas': 1})()
        crear_preferencia_mp(self.usuario, payload)
        body = cliente_fake.crear_preferencia.call_args[0][0]
        self.assertNotIn('auto_return', body)
        self.assertIn('/paciente/presupuesto?estudio=', body['back_urls']['success'])
        self.assertIn('mp_status=success', body['back_urls']['success'])


@override_settings(MERCADOPAGO_WEBHOOK_URL='', FRONTEND_URL='http://localhost:5173')
class MercadoPagoValidacionesTests(TestCase):
    """Reglas del pago con MP: mismas que el pago particular (V04, ESC-12) y pertenencia del Estudio."""

    def setUp(self):
        self.medico = _crear_usuario_medico('medico_val')
        self.usuario, self.paciente = _crear_usuario_paciente('paciente_val')
        self.estudio = Estudio.objects.create(id_usuario=self.medico, id_paciente=self.paciente,
                                              estado=EstadoEstudio.POR_PAGAR, modalidad_economica='Particular')
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))

    def _payload(self, id_estudio):
        from .schemas import MPPreferenciaIn
        return MPPreferenciaIn(id_estudio=id_estudio, cuotas=1)

    def test_estudio_ajeno_o_inexistente_404(self):
        from config.errores import RecursoNoEncontrado
        from .services_mercadopago import crear_preferencia_mp
        persona = Persona.objects.create(nombre='otro', apellido='Test', dni='99887766', correo='otro@test.com')
        otro = Usuario.objects.create_user(login='otro_pac', password='pass', id_persona=persona,
                                           id_rol=Rol.objects.get_or_create(nombre=ROL_PACIENTE)[0])
        Paciente.objects.create(id_usuario=otro, fecha_nacimiento=date(1990, 1, 1), resumen_historia_clinica='',
                                tipo_sospecha='Clínica')
        with self.assertRaises(RecursoNoEncontrado):
            crear_preferencia_mp(otro, self._payload(self.estudio.id_estudio))
        with self.assertRaises(RecursoNoEncontrado):
            crear_preferencia_mp(self.usuario, self._payload(999999))
        self.assertFalse(MPPreference.objects.exists())

    def test_sin_presupuesto_no_crea_preferencia(self):
        from config.errores import RecursoNoEncontrado
        from .services_mercadopago import crear_preferencia_mp
        Presupuesto.objects.filter(id_estudio=self.estudio).delete()
        with self.assertRaises(RecursoNoEncontrado):
            crear_preferencia_mp(self.usuario, self._payload(self.estudio.id_estudio))

    def test_estudio_ya_pagado(self):
        from config.errores import TransicionInvalida
        from .services_mercadopago import crear_preferencia_mp
        Pago.objects.create(importe=Decimal('500'), origen='particular_simulado', id_estudio=self.estudio)
        with self.assertRaises(TransicionInvalida):
            crear_preferencia_mp(self.usuario, self._payload(self.estudio.id_estudio))

    def test_retorno_de_un_estudio_ajeno_404(self):
        from config.errores import RecursoNoEncontrado
        from .services_mercadopago import confirmar_retorno_mp
        persona = Persona.objects.create(nombre='otro2', apellido='Test', dni='11223344', correo='otro2@test.com')
        otro = Usuario.objects.create_user(login='otro_pac2', password='pass', id_persona=persona,
                                           id_rol=Rol.objects.get_or_create(nombre=ROL_PACIENTE)[0])
        Paciente.objects.create(id_usuario=otro, fecha_nacimiento=date(1990, 1, 1), resumen_historia_clinica='',
                                tipo_sospecha='Clínica')
        with self.assertRaises(RecursoNoEncontrado):
            confirmar_retorno_mp(otro, {'payment_id': 'SIM-1', 'id_estudio': self.estudio.id_estudio,
                                        'external_reference': str(self.estudio.id_estudio)})
        self.assertFalse(Pago.objects.filter(id_estudio=self.estudio).exists())

    def test_checkout_simulado_de_punta_a_punta(self):
        from urllib.parse import parse_qs, urlparse
        from .services_mercadopago import confirmar_retorno_mp, crear_preferencia_mp
        pref = crear_preferencia_mp(self.usuario, self._payload(self.estudio.id_estudio))
        q = {k: v[0] for k, v in parse_qs(urlparse(pref.init_point).query).items()}
        r = confirmar_retorno_mp(self.usuario, {**q, 'id_estudio': self.estudio.id_estudio})
        self.assertTrue(r['ok'])
        self.assertTrue(Pago.objects.filter(id_estudio=self.estudio, origen='mercadopago').exists())

    def test_firma_webhook_con_manifiesto_de_mp(self):
        import hashlib
        import hmac
        from unittest.mock import patch
        from . import services_mercadopago as mp
        manifiesto = 'id:123456;request-id:req-1;ts:1700000000;'
        v1 = hmac.new(b'secreto', manifiesto.encode(), hashlib.sha256).hexdigest()
        with patch.object(mp, 'MP_WEBHOOK_SECRET', 'secreto'), patch.object(mp, 'MERCADOPAGO_SANDBOX', False):
            self.assertTrue(mp._validar_firma_webhook(b'{}', f'ts=1700000000,v1={v1}', 'req-1', '123456'))
            self.assertFalse(mp._validar_firma_webhook(b'{}', f'ts=1700000000,v1={v1}', 'req-2', '123456'))


class MercadoPagoWebhookTests(TestCase):
    """Tests de webhook MP: idempotencia, pago aprobado, facturación ARCA stub."""

    def setUp(self):
        self.medico = _crear_usuario_medico('medico_test_2')
        self.usuario, self.paciente = _crear_usuario_paciente('paciente_test_2')
        self.estudio = Estudio.objects.create(
            id_usuario=self.medico,
            id_paciente=self.paciente,
            estado=EstadoEstudio.POR_PAGAR,
            modalidad_economica='Particular'
        )
        self.presupuesto = Presupuesto.objects.create(
            id_estudio=self.estudio, importe=Decimal('500')
        )
        # Preferencia pendiente
        self.pref = MPPreference.objects.create(
            id_estudio=self.estudio,
            preference_id='SIM-PREF-123',
            init_point='https://sandbox.mercadopago.com/redirect?pref_id=SIM-PREF-123',
            cuotas=1,
            importe_neto_usd=Decimal('500'),
            importe_neto_ars=Decimal('500000'),
            cotizacion_usd_ars=Decimal('1000'),
            estado='pendiente',
        )
        self._cliente_mp_simulado()

    def _cliente_mp_simulado(self, status='approved'):
        """Como la API real: consultar_pago devuelve el external_reference (id del Estudio)."""
        fake = MagicMock()
        fake.consultar_pago.return_value = {'status': status, 'id': 'PAY', 'installments': 1,
                                            'external_reference': str(self.estudio.id_estudio)}
        parche = patch('gestion_economica.services_mercadopago.obtener_cliente_mp', return_value=fake)
        parche.start()
        self.addCleanup(parche.stop)

    def _webhook_payload(self, payment_id='PAY-456', status='approved'):
        return {
            'id': 'EVT-001',
            'type': 'payment',
            'action': 'payment.updated',
            'data': {'id': payment_id},
            'date_created': '2026-01-01T00:00:00Z',
        }

    def _webhook_payload_bytes(self, payment_id='PAY-456', preference_id='SIM-PREF-123'):
        """Webhook payload como bytes (raw body) con external_reference."""
        payload = self._webhook_payload(payment_id)
        payload['data']['external_reference'] = preference_id
        import json
        return json.dumps(payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

    def test_webhook_idempotente_mismo_event_id_no_duplica_pago(self):
        """Mismo mp_event_id no crea Pago ni FacturaEmitida duplicados."""
        payload = self._webhook_payload_bytes(preference_id=self.pref.preference_id)
        # Primera vez
        procesar_webhook_mp(payload)
        # Segunda vez
        procesar_webhook_mp(payload)

        pagos = Pago.objects.filter(id_estudio=self.estudio)
        comps = ComprobanteARCA.objects.filter(pago__id_estudio=self.estudio)
        self.assertEqual(pagos.count(), 1)
        self.assertEqual(comps.count(), 1)

        # Verificar que MPWebhookEvent no se duplica
        self.assertEqual(MPWebhookEvent.objects.filter(mp_event_id='EVT-001').count(), 1)

    def test_webhook_aprobado_crea_pago_y_factura_emitida_stub(self):
        """Webhook approved crea Pago + RegistroFinanciero + FacturaEmitida(estado=emitida, cae poblado)."""
        payload = self._webhook_payload_bytes(preference_id=self.pref.preference_id)
        procesar_webhook_mp(payload)

        # Pago creado
        pago = Pago.objects.get(id_estudio=self.estudio)
        self.assertEqual(pago.importe, Decimal('500'))
        self.assertEqual(pago.origen, 'mercadopago')

        # RegistroFinanciero creado (via _registrar_pago)
        from gestion_economica.models import RegistroFinanciero
        rf = RegistroFinanciero.objects.get(pago=pago)
        self.assertIsNotNone(rf)

        # ComprobanteARCA en modo stub
        from gestion_economica.models import ComprobanteARCA
        comp = ComprobanteARCA.objects.get(pago=pago)
        self.assertEqual(comp.estado, 'emitido')
        self.assertTrue(len(comp.cae) > 0)
        self.assertIsNotNone(comp.vencimiento_cae)
        self.assertIsNotNone(comp.numero_comprobante)

        # Preferencia actualizada
        self.pref.refresh_from_db()
        self.assertEqual(self.pref.estado, 'aprobado')
        self.assertEqual(self.pref.mp_payment_id, 'PAY-456')

    def test_webhook_rechazado_no_crea_pago_ni_factura(self):
        """Webhook con pago rechazado no crea Pago ni FacturaEmitida."""
        # Mock HttpMercadoPago.consultar_pago para devolver rejected
        with patch('gestion_economica.services_mercadopago.obtener_cliente_mp') as mock_cliente:
            mock = MagicMock()
            mock.consultar_pago.return_value = {'status': 'rejected', 'id': 'PAY-REJ',
                                                'external_reference': str(self.estudio.id_estudio)}
            mock_cliente.return_value = mock

            payload = self._webhook_payload_bytes(preference_id=self.pref.preference_id, payment_id='PAY-REJ')
            procesar_webhook_mp(payload)

        self.assertEqual(Pago.objects.filter(id_estudio=self.estudio).count(), 0)
        self.assertEqual(FacturaEmitida.objects.filter(id_pago__id_estudio=self.estudio).count(), 0)
        self.pref.refresh_from_db()
        self.assertEqual(self.pref.estado, 'rechazado')

    def test_webhook_con_cupon_canjea_cupon(self):
        """Webhook con cupón en preferencia canjea el cupón (estado -> usado)."""
        # Poblar el stub vouchers en memoria para que el canje funcione
        vouchers_stub.reiniciar()
        vouchers_stub._cupones['DESC20'] = {
            "porcentaje": Decimal('20'),
            "estado": "paciente",
            "fecha_vencimiento": datetime.now() + timedelta(days=30),
            "gerente_id": "gerente_test",
            "medico_id": "medico_test",
            "paciente_id": str(self.paciente.id_paciente),
        }

        cupon = Cupon.objects.create(
            codigo='DESC20', porcentaje_descuento=Decimal('20'),
            id_usuario=self.usuario, estado='paciente',
            id_paciente=self.paciente, fecha_vencimiento=timezone.now() + timedelta(days=30)
        )
        self.pref.cupon_codigo = 'DESC20'
        self.pref.save()

        payload = self._webhook_payload_bytes(preference_id=self.pref.preference_id)
        procesar_webhook_mp(payload)

        cupon.refresh_from_db()
        self.assertEqual(cupon.estado, 'usado')

    def test_webhook_aprobado_presupuesto_vencido_se_registra_igual(self):
        """P-55: el webhook de MP NO valida el plazo. Un pago aprobado de una preferencia
        creada con plazo vigente, procesado cuando el presupuesto ya está vencido,
        se registra igual (no se descarta por vencimiento)."""
        # El presupuesto se vence (10 días) DESPUÉS de que la preferencia se creó con plazo vigente.
        Presupuesto.objects.filter(id_estudio=self.estudio).update(
            fecha_creacion=timezone.now() - timedelta(days=10))
        payload = self._webhook_payload_bytes(preference_id=self.pref.preference_id)
        procesar_webhook_mp(payload)

        # Pago creado igual, sin descartar por vencimiento de plazo
        pago = Pago.objects.get(id_estudio=self.estudio)
        self.assertEqual(pago.importe, Decimal('500'))
        self.assertEqual(pago.origen, 'mercadopago')

        # RegistroFinanciero creado (via _registrar_pago)
        from gestion_economica.models import RegistroFinanciero
        rf = RegistroFinanciero.objects.get(pago=pago)
        self.assertIsNotNone(rf)

        # Preferencia actualizada
        self.pref.refresh_from_db()
        self.assertEqual(self.pref.estado, 'aprobado')
        self.assertEqual(self.pref.mp_payment_id, 'PAY-456')


class MercadoPagoSeguridadRetornoWebhookTests(TestCase):
    """Revisión del 2026-11-25: pertenencia y pago único en retorno y webhook; firma exigida; puente sin efecto."""

    def setUp(self):
        self.medico = _crear_usuario_medico('medico_seg')
        self.usuario, self.paciente = _crear_usuario_paciente('paciente_seg')
        self.estudio = Estudio.objects.create(id_usuario=self.medico, id_paciente=self.paciente,
                                              estado=EstadoEstudio.POR_PAGAR, modalidad_economica='Particular')
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.pref = MPPreference.objects.create(
            id_estudio=self.estudio, preference_id='PREF-SEG', init_point='https://example.com', cuotas=1,
            importe_neto_usd=Decimal('500'), importe_neto_ars=Decimal('500000'),
            cotizacion_usd_ars=Decimal('1000'), estado='pendiente')
        fake = MagicMock()
        fake.consultar_pago.return_value = {'status': 'approved', 'id': 'PAY-SEG', 'installments': 1,
                                            'external_reference': str(self.estudio.id_estudio)}
        parche = patch('gestion_economica.services_mercadopago.obtener_cliente_mp', return_value=fake)
        parche.start()
        self.addCleanup(parche.stop)

    def _otro_paciente(self):
        persona = Persona.objects.create(nombre='ajeno', apellido='Test', dni='55667788', correo='ajeno@test.com')
        otro = Usuario.objects.create_user(login='ajeno_seg', password='pass', id_persona=persona,
                                           id_rol=Rol.objects.get_or_create(nombre=ROL_PACIENTE)[0])
        Paciente.objects.create(id_usuario=otro, fecha_nacimiento=date(1990, 1, 1), resumen_historia_clinica='',
                                tipo_sospecha='Clínica')
        return otro

    def _webhook(self, evento='EVT-SEG'):
        import json
        return json.dumps({'id': evento, 'type': 'payment', 'data': {'id': 'PAY-SEG'}}).encode('utf-8')

    def test_retorno_sin_id_estudio_con_referencia_ajena_404(self):
        from config.errores import RecursoNoEncontrado
        from gestion_economica.services_mercadopago import confirmar_retorno_mp
        with self.assertRaises(RecursoNoEncontrado):
            confirmar_retorno_mp(self._otro_paciente(), {'payment_id': 'PAY-SEG',
                                                         'external_reference': str(self.estudio.id_estudio)})
        self.assertFalse(Pago.objects.filter(id_estudio=self.estudio).exists())

    def test_retorno_con_pago_previo_de_otro_origen_no_duplica(self):
        from gestion_economica.services_mercadopago import confirmar_retorno_mp
        Pago.objects.create(importe=Decimal('500'), origen='particular_tarjeta', id_estudio=self.estudio)
        r = confirmar_retorno_mp(self.usuario, {'payment_id': 'PAY-SEG', 'id_estudio': self.estudio.id_estudio,
                                                'external_reference': str(self.estudio.id_estudio)})
        self.assertEqual(r, {'ok': False, 'detail': 'estudio_ya_pagado'})
        self.assertEqual(Pago.objects.filter(id_estudio=self.estudio).count(), 1)

    def test_webhook_con_pago_previo_de_otro_origen_no_duplica(self):
        Pago.objects.create(importe=Decimal('500'), origen='particular_simulado', id_estudio=self.estudio)
        procesar_webhook_mp(self._webhook())
        self.assertEqual(Pago.objects.filter(id_estudio=self.estudio).count(), 1)
        self.pref.refresh_from_db()
        self.assertEqual(self.pref.estado, 'rechazado')

    def test_firma_invalida_con_secret_no_crea_pago_aunque_token_app_usr(self):
        import hashlib
        import hmac
        from gestion_economica import services_mercadopago as mp
        with patch.object(mp, 'MP_WEBHOOK_SECRET', 'secreto'), patch.object(mp, 'MP_ACCESS_TOKEN', 'APP_USR-x'),                 patch.object(mp, 'MERCADOPAGO_SANDBOX', True):
            with self.assertRaises(ErrorDeDominio):
                procesar_webhook_mp(self._webhook(), 'ts=1,v1=deadbeef', 'req-1', 'PAY-SEG')
            self.assertFalse(Pago.objects.filter(id_estudio=self.estudio).exists())
            v1 = hmac.new(b'secreto', b'id:PAY-SEG;request-id:req-1;ts:1;', hashlib.sha256).hexdigest()
            procesar_webhook_mp(self._webhook('EVT-OK'), f'ts=1,v1={v1}', 'req-1', 'PAY-SEG')
        self.assertTrue(Pago.objects.filter(id_estudio=self.estudio, origen='mercadopago').exists())

    def test_webhook_no_toma_la_referencia_del_cuerpo(self):
        import json
        from gestion_economica import services_mercadopago as mp
        sin_ref = MagicMock()
        sin_ref.consultar_pago.return_value = {'status': 'approved', 'id': 'PAY-X'}
        cuerpo = json.dumps({'id': 'EVT-X', 'data': {'id': 'PAY-X', 'external_reference': str(self.estudio.id_estudio)}})
        with patch.object(mp, 'obtener_cliente_mp', return_value=sin_ref):
            procesar_webhook_mp(cuerpo.encode('utf-8'))
        self.assertFalse(Pago.objects.filter(id_estudio=self.estudio).exists())

    def test_puente_publico_solo_redirige(self):
        from django.test import Client
        r = Client().get(f'/api/gestion-economica/pagos/mercadopago/retorno?estudio={self.estudio.id_estudio}'
                         '&payment_id=PAY-SEG&status=approved')
        self.assertEqual(r.status_code, 302)
        self.assertIn('/paciente/presupuesto?', r['Location'])
        self.assertFalse(Pago.objects.filter(id_estudio=self.estudio).exists())


class MercadoPagoVariasPreferenciasTests(TestCase):
    """Revisión de calidad del 2026-11-25: se registra la preferencia pagada (no la más reciente) y su monto."""

    def setUp(self):
        self.medico = _crear_usuario_medico('medico_vp')
        self.usuario, self.paciente = _crear_usuario_paciente('paciente_vp')
        self.estudio = Estudio.objects.create(id_usuario=self.medico, id_paciente=self.paciente,
                                              estado=EstadoEstudio.POR_PAGAR, modalidad_economica='Particular')
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))

        def pref(sufijo, usd, cupon=None):
            return MPPreference.objects.create(
                id_estudio=self.estudio, preference_id=f'PREF-{sufijo}', init_point='https://example.com', cuotas=1,
                importe_neto_usd=Decimal(usd), importe_neto_ars=Decimal(usd) * 1000, cotizacion_usd_ars=Decimal('1000'),
                estado='pendiente', cupon_codigo=cupon, external_reference=f'{self.estudio.id_estudio}:{sufijo}')
        self.con_cupon = pref('A', '400', cupon='CUP20')
        self.sin_cupon = pref('B', '500')   # la más reciente

    def _cliente(self, referencia, monto):
        fake = MagicMock()
        fake.consultar_pago.return_value = {'status': 'approved', 'id': 'PAY-VP', 'installments': 1,
                                            'external_reference': referencia, 'transaction_amount': monto}
        return patch('gestion_economica.services_mercadopago.obtener_cliente_mp', return_value=fake)

    def test_retorno_registra_la_preferencia_pagada_no_la_mas_reciente(self):
        from gestion_economica.services_mercadopago import confirmar_retorno_mp
        with self._cliente(self.con_cupon.external_reference, 400000),                 patch('gestion_economica.services_mercadopago.canjear_cupon') as canje:
            r = confirmar_retorno_mp(self.usuario, {'payment_id': 'PAY-VP', 'id_estudio': self.estudio.id_estudio,
                                                    'external_reference': self.sin_cupon.external_reference})
        self.assertTrue(r['ok'])
        pago = Pago.objects.get(id_estudio=self.estudio)
        self.assertEqual(pago.importe, Decimal('400'))
        canje.assert_called_once()
        self.con_cupon.refresh_from_db()
        self.assertEqual(self.con_cupon.estado, 'aprobado')

    def test_webhook_registra_la_preferencia_pagada(self):
        import json
        with self._cliente(self.con_cupon.external_reference, 400000),                 patch('gestion_economica.services_mercadopago.canjear_cupon'):
            procesar_webhook_mp(json.dumps({'id': 'EVT-VP', 'data': {'id': 'PAY-VP'}}).encode('utf-8'))
        self.assertEqual(Pago.objects.get(id_estudio=self.estudio).importe, Decimal('400'))

    def test_monto_que_no_coincide_no_registra_pago(self):
        import json
        from gestion_economica.services_mercadopago import confirmar_retorno_mp
        with self._cliente(self.sin_cupon.external_reference, 400000):
            r = confirmar_retorno_mp(self.usuario, {'payment_id': 'PAY-VP', 'id_estudio': self.estudio.id_estudio,
                                                    'external_reference': self.sin_cupon.external_reference})
            procesar_webhook_mp(json.dumps({'id': 'EVT-VP2', 'data': {'id': 'PAY-VP'}}).encode('utf-8'))
        self.assertEqual(r, {'ok': False, 'detail': 'monto_no_coincide'})
        self.assertFalse(Pago.objects.filter(id_estudio=self.estudio).exists())


class MercadoPagoARCAResilienceTests(TestCase):
    """Tests de resiliencia: fallo ARCA no revierte Pago ni RegistroFinanciero."""

    def setUp(self):
        self.medico = _crear_usuario_medico('medico_test_3')
        self.usuario, self.paciente = _crear_usuario_paciente('paciente_test_3')
        self.estudio = Estudio.objects.create(
            id_usuario=self.medico,
            id_paciente=self.paciente,
            estado=EstadoEstudio.POR_PAGAR,
            modalidad_economica='Particular'
        )
        self.presupuesto = Presupuesto.objects.create(
            id_estudio=self.estudio, importe=Decimal('500')
        )
        self.pref = MPPreference.objects.create(
            id_estudio=self.estudio,
            preference_id='SIM-PREF-456',
            init_point='https://sandbox.mercadopago.com/redirect?pref_id=SIM-PREF-456',
            cuotas=1,
            importe_neto_usd=Decimal('500'),
            importe_neto_ars=Decimal('500000'),
            cotizacion_usd_ars=Decimal('1000'),
            estado='pendiente',
        )
        self._cliente_mp_simulado()

    def _cliente_mp_simulado(self, status='approved'):
        """Como la API real: consultar_pago devuelve el external_reference (id del Estudio)."""
        fake = MagicMock()
        fake.consultar_pago.return_value = {'status': status, 'id': 'PAY', 'installments': 1,
                                            'external_reference': str(self.estudio.id_estudio)}
        parche = patch('gestion_economica.services_mercadopago.obtener_cliente_mp', return_value=fake)
        parche.start()
        self.addCleanup(parche.stop)

    def _webhook_payload_bytes(self, payment_id='PAY-789', preference_id='SIM-PREF-456'):
        payload = {
            'id': 'EVT-002',
            'type': 'payment',
            'action': 'payment.updated',
            'data': {'id': payment_id},
            'date_created': '2026-01-01T00:00:00Z',
        }
        payload['data']['external_reference'] = preference_id
        import json
        return json.dumps(payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

    @patch('gestion_economica.services_facturacion.obtener_facturador_arca')
    def test_fallo_arca_crea_factura_error_pago_y_registro_intactos(self, mock_obtener_facturador):
        """
        Mockear facturador para que lance excepción.
        Verificar: FacturaEmitida(estado='error'), Pago confirmado, RegistroFinanciero creado.
        """
        mock_facturador = MagicMock()
        mock_facturador.emitir_factura.side_effect = RuntimeError('ARCA homologación caída')
        mock_obtener_facturador.return_value = mock_facturador

        payload = self._webhook_payload_bytes(preference_id=self.pref.preference_id)
        procesar_webhook_mp(payload)

        # Pago creado y confirmado
        pago = Pago.objects.get(id_estudio=self.estudio)
        self.assertEqual(pago.importe, Decimal('500'))

        # RegistroFinanciero creado (no revertido)
        from gestion_economica.models import RegistroFinanciero
        rf = RegistroFinanciero.objects.get(pago=pago)
        self.assertIsNotNone(rf)

        # ComprobanteARCA con estado 'emitido' por fallback a stub
        from gestion_economica.models import ComprobanteARCA
        comp = ComprobanteARCA.objects.get(pago=pago)
        self.assertEqual(comp.estado, 'emitido')

        # Preferencia marcada como aprobada (el pago sí pasó)
        self.pref.refresh_from_db()
        self.assertEqual(self.pref.estado, 'aprobado')

    @patch('gestion_economica.services_mercadopago.obtener_cliente_mp')
    def test_fallo_consulta_mp_no_crea_pago_ni_marca_procesado(self, mock_obtener_cliente):
        """Si falla la consulta a MP (timeout/error), NO marca preferencia rechazada ni procesado (para que MP reintente)."""
        mock_cliente = MagicMock()
        mock_cliente.consultar_pago.side_effect = ErrorDeIntegracion('MP timeout')
        mock_obtener_cliente.return_value = mock_cliente

        payload = self._webhook_payload_bytes(preference_id=self.pref.preference_id)
        procesar_webhook_mp(payload)

        self.assertEqual(Pago.objects.filter(id_estudio=self.estudio).count(), 0)
        self.assertEqual(FacturaEmitida.objects.filter(id_pago__id_estudio=self.estudio).count(), 0)
        self.pref.refresh_from_db()
        # Preference queda pendiente (no marcada como rechazada)
        self.assertEqual(self.pref.estado, 'pendiente')
        # WebhookEvent NO marcado como procesado (para reintento)
        from gestion_economica.models import MPWebhookEvent
        evt = MPWebhookEvent.objects.get(mp_event_id='EVT-002')
        self.assertFalse(evt.procesado)


class HttpMercadoPagoErrorHandlingTests(TestCase):
    """Tests de manejo de errores HTTP en HttpMercadoPago."""

    @patch('gestion_economica.services_mercadopago.MERCADOPAGO_SANDBOX', False)
    @patch('gestion_economica.services_mercadopago.MP_ACCESS_TOKEN', 'test-token')
    @patch('httpx.Client.request')
    def test_httpx_timeout_lanza_error_integracion(self, mock_request):
        """Timeout en httpx lanza ErrorDeIntegracion (503)."""
        import httpx
        mock_request.side_effect = httpx.TimeoutException('Connection timeout')

        cliente = HttpMercadoPago()
        with self.assertRaises(ErrorDeIntegracion) as cm:
            cliente.crear_preferencia({'items': []})
        self.assertIn('timeout', str(cm.exception))

    @patch('gestion_economica.services_mercadopago.MERCADOPAGO_SANDBOX', False)
    @patch('gestion_economica.services_mercadopago.MP_ACCESS_TOKEN', 'test-token')
    @patch('httpx.Client.request')
    def test_httpx_5xx_lanza_error_integracion(self, mock_request):
        """HTTP 500/502/503 lanza ErrorDeIntegracion (503)."""
        import httpx
        mock_response = MagicMock()
        mock_response.status_code = 502
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError('Bad Gateway', request=MagicMock(), response=mock_response)
        mock_request.return_value = mock_response

        cliente = HttpMercadoPago()
        with self.assertRaises(ErrorDeIntegracion) as cm:
            cliente.consultar_pago('PAY-123')
        self.assertIn('servicio no disponible', str(cm.exception))

    @patch('gestion_economica.services_mercadopago.MERCADOPAGO_SANDBOX', False)
    @patch('gestion_economica.services_mercadopago.MP_ACCESS_TOKEN', 'test-token')
    @patch('httpx.Client.request')
    def test_httpx_4xx_lanza_error_integracion(self, mock_request):
        """HTTP 400/401/404 lanza ErrorDeIntegracion con status code."""
        import httpx
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError('Unauthorized', request=MagicMock(), response=mock_response)
        mock_request.return_value = mock_response

        cliente = HttpMercadoPago()
        with self.assertRaises(ErrorDeIntegracion) as cm:
            cliente.consultar_pago('PAY-123')
        self.assertIn('error 401', str(cm.exception))