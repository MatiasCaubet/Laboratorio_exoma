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
    MPPreference, MPWebhookEvent, Pago, Cupon, FacturaEmitida, Presupuesto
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
        self.assertIn('sandbox.mercadopago', result.init_point)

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

    def test_obtener_cliente_mp_devuelve_stub_en_sandbox(self):
        """obtener_cliente_mp() devuelve StubMercadoPago cuando MERCADOPAGO_SANDBOX=true."""
        cliente = obtener_cliente_mp()
        self.assertIsInstance(cliente, StubMercadoPago)

    @patch('gestion_economica.services_mercadopago.MERCADOPAGO_SANDBOX', False)
    @patch('gestion_economica.services_mercadopago.MP_ACCESS_TOKEN', 'test-token')
    def test_obtener_cliente_mp_devuelve_http_cuando_no_sandbox(self):
        """obtener_cliente_mp() devuelve HttpMercadoPago cuando no sandbox y hay token."""
        cliente = obtener_cliente_mp()
        self.assertIsInstance(cliente, HttpMercadoPago)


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
        facturas = FacturaEmitida.objects.filter(id_pago__id_estudio=self.estudio)
        self.assertEqual(pagos.count(), 1)
        self.assertEqual(facturas.count(), 1)

        # Verificar que MPWebhookEvent no se duplica
        self.assertEqual(MPWebhookEvent.objects.filter(mp_event_id='EVT-001').count(), 1)

    def test_webhook_aprobado_crea_pago_y_factura_emitida_stub(self):
        """Webhook approved crea Pago + RegistroFinanciero + FacturaEmitida(estado=emitida, cae poblado)."""
        payload = self._webhook_payload_bytes(preference_id=self.pref.preference_id)
        procesar_webhook_mp(payload)

        # Pago creado
        pago = Pago.objects.get(id_estudio=self.estudio)
        self.assertEqual(pago.importe, Decimal('500000'))
        self.assertEqual(pago.origen, 'mercadopago')

        # RegistroFinanciero creado (via _registrar_pago)
        from gestion_economica.models import RegistroFinanciero
        rf = RegistroFinanciero.objects.get(pago=pago)
        self.assertIsNotNone(rf)

        # FacturaEmitida en modo stub
        factura = FacturaEmitida.objects.get(id_pago=pago)
        self.assertEqual(factura.estado, 'emitida')
        self.assertEqual(factura.cae, '12345678901234')  # stub CAE
        self.assertIsNotNone(factura.vto_cae)
        self.assertEqual(factura.numero_comprobante, '0001')

        # Preferencia actualizada
        self.pref.refresh_from_db()
        self.assertEqual(self.pref.estado, 'aprobado')
        self.assertEqual(self.pref.mp_payment_id, 'PAY-456')

    def test_webhook_rechazado_no_crea_pago_ni_factura(self):
        """Webhook con pago rechazado no crea Pago ni FacturaEmitida."""
        # Mock HttpMercadoPago.consultar_pago para devolver rejected
        with patch('gestion_economica.services_mercadopago.obtener_cliente_mp') as mock_cliente:
            mock = MagicMock()
            mock.consultar_pago.return_value = {'status': 'rejected', 'id': 'PAY-REJ'}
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
        self.assertEqual(pago.importe, Decimal('500000'))

        # RegistroFinanciero creado (no revertido)
        from gestion_economica.models import RegistroFinanciero
        rf = RegistroFinanciero.objects.get(pago=pago)
        self.assertIsNotNone(rf)

        # FacturaEmitida con estado='error', sin CAE
        factura = FacturaEmitida.objects.get(id_pago=pago)
        self.assertEqual(factura.estado, 'error')
        self.assertEqual(factura.cae, '')
        self.assertEqual(factura.vto_cae, date(1900, 1, 1))  # fecha dummy por NOT NULL
        self.assertEqual(factura.numero_comprobante, '')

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