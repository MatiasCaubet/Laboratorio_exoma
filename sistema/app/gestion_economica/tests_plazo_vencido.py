"""D-43: plazo de pago vencido (D-40) → aviso al Paciente, plazo nuevo una sola vez o desistir del Estudio."""
import json
import os
from datetime import timedelta
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from config.errores import ConflictoDeDominio, RecursoNoEncontrado
from config.factories import estudio, usuario
from estudios.estados import EstadoEstudio
from notificaciones.models import Aviso
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE

from .models import MPPreference, Pago, Presupuesto, Solicitud, SolicitudEstado, ObraSocial
from .services import (EVENTO_PLAZO_VENCIDO, calcular_plazo_pago, crear_solicitud, desistir_estudio,
                       emitir_presupuesto, obtener_presupuesto, registrar_pago_particular, renovar_plazo_pago,
                       plazo_pago_dias)
from .tests_helpers import _plazo_dias  # helper compartido de tests (solo tests, no producción)


class PlazoVencidoTests(TestCase):
    def setUp(self):
        self.admin = usuario('admin_d43', rol=ADMINISTRATIVO)
        self.paciente = usuario('paciente_d43', rol=PACIENTE)
        self.otro = usuario('otro_d43', rol=PACIENTE)
        self.medico = usuario('medico_d43', rol=MEDICO_TRATANTE)
        self.estudio = estudio(estado=EstadoEstudio.POR_PAGAR, medico=self.medico, paciente_usuario=self.paciente)
        emitir_presupuesto(self.admin, SimpleNamespace(id_estudio=self.estudio.id_estudio,
                                                       cantidad_genes_adicionales=0, hallazgos_secundarios=False))

    def _vencer(self, dias=None):
        if dias is None:
            dias = _plazo_dias() + 5
        Presupuesto.objects.filter(id_estudio=self.estudio).update(fecha_creacion=timezone.now() - timedelta(days=dias))

    def _avisos(self):
        return Aviso.objects.filter(id_estudio=self.estudio, evento=EVENTO_PLAZO_VENCIDO)

    # --- cálculo ---
    def test_vigente_no_ofrece_renovar_ni_avisa(self):
        plazo = calcular_plazo_pago(self.estudio)
        self.assertFalse(plazo.vencido)
        self.assertFalse(plazo.puede_renovar)
        obtener_presupuesto(self.paciente, self.estudio.id_estudio)
        self.assertFalse(self._avisos().exists())

    def test_vencido_ofrece_renovar(self):
        self._vencer()
        plazo = calcular_plazo_pago(self.estudio)
        self.assertTrue(plazo.vencido)
        self.assertTrue(plazo.puede_renovar)
        self.assertFalse(plazo.desistido)

    # --- renovación ---
    def test_renovar_da_plazo_nuevo_y_permite_pagar(self):
        """La renovación da PLAZO_PAGO_DIAS días nuevos, una sola vez, y permite pagar."""
        self._vencer()
        r = renovar_plazo_pago(self.paciente, self.estudio.id_estudio)
        self.assertFalse(r.vencido)
        self.assertTrue(r.plazo_renovado)
        self.assertFalse(r.puede_renovar_plazo)
        limite = timezone.localtime(r.vence_en).date()
        self.assertEqual(limite, timezone.localdate() + timedelta(days=_plazo_dias()))
        registrar_pago_particular(self.paciente, SimpleNamespace(id_estudio=self.estudio.id_estudio,
                                                                 cupon_codigo=None, origen='particular_simulado'))
        self.assertEqual(Pago.objects.filter(id_estudio=self.estudio).count(), 1)

    def test_renovar_con_plazo_vigente_409(self):
        with self.assertRaises(ConflictoDeDominio):
            renovar_plazo_pago(self.paciente, self.estudio.id_estudio)

    def test_renovar_una_sola_vez(self):
        self._vencer()
        renovar_plazo_pago(self.paciente, self.estudio.id_estudio)
        Presupuesto.objects.filter(id_estudio=self.estudio).update(
            fecha_renovacion_plazo=timezone.now() - timedelta(days=_plazo_dias() + 1))
        plazo = calcular_plazo_pago(self.estudio)
        self.assertTrue(plazo.vencido)
        self.assertFalse(plazo.puede_renovar)
        with self.assertRaises(ConflictoDeDominio) as cm:
            renovar_plazo_pago(self.paciente, self.estudio.id_estudio)
        self.assertIn('desistir', str(cm.exception))

    def test_renovar_estudio_ajeno_404(self):
        self._vencer()
        with self.assertRaises(RecursoNoEncontrado):
            renovar_plazo_pago(self.otro, self.estudio.id_estudio)
        self.assertIsNone(Presupuesto.objects.get(id_estudio=self.estudio).fecha_renovacion_plazo)

    # --- desistimiento ---
    def test_desistir_solo_con_plazo_vencido(self):
        with self.assertRaises(ConflictoDeDominio):
            desistir_estudio(self.paciente, self.estudio.id_estudio)
        self.assertIsNone(Presupuesto.objects.get(id_estudio=self.estudio).fecha_desistimiento)

    def test_desistir_marca_sin_cambiar_estado_ni_borrar(self):
        self._vencer()
        r = desistir_estudio(self.paciente, self.estudio.id_estudio)
        self.assertTrue(r.desistido)
        self.assertIsNotNone(r.fecha_desistimiento)
        self.assertIsNone(r.vence_en)
        self.estudio.refresh_from_db()
        self.assertEqual(self.estudio.estado, EstadoEstudio.POR_PAGAR)
        self.assertTrue(Presupuesto.objects.filter(id_estudio=self.estudio).exists())
        with self.assertRaises(ConflictoDeDominio):
            desistir_estudio(self.paciente, self.estudio.id_estudio)

    def test_desistido_bloquea_pago_renovacion_y_solicitud(self):
        self._vencer()
        desistir_estudio(self.paciente, self.estudio.id_estudio)
        with self.assertRaises(ConflictoDeDominio) as cm:
            registrar_pago_particular(self.paciente, SimpleNamespace(id_estudio=self.estudio.id_estudio,
                                                                     cupon_codigo=None, origen='particular_simulado'))
        self.assertIn('Desististe', str(cm.exception))
        with self.assertRaises(ConflictoDeDominio):
            renovar_plazo_pago(self.paciente, self.estudio.id_estudio)
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        with self.assertRaises(ConflictoDeDominio):
            crear_preferencia_mp(self.paciente, SimpleNamespace(id_estudio=self.estudio.id_estudio,
                                                                cupon_codigo=None, cuotas=1))
        self.assertEqual(Pago.objects.filter(id_estudio=self.estudio).count(), 0)

    def test_desistido_bloquea_solicitud_de_obra_social(self):
        Estudio = type(self.estudio)
        Estudio.objects.filter(pk=self.estudio.pk).update(estado=EstadoEstudio.CREADO)
        self._vencer()
        desistir_estudio(self.paciente, self.estudio.id_estudio)
        os_local = ObraSocial.objects.create(nombre='OS D43', porcentaje_cobertura=80, id_externo='os-d43')
        with patch('gestion_economica.services.obtener_o_crear_obra_social_local', return_value=os_local):
            with self.assertRaises(ConflictoDeDominio):
                crear_solicitud(self.paciente, self.estudio.id_estudio, 'os-d43', '123456')
        self.assertFalse(Solicitud.objects.filter(referencia_externa=self.estudio).exists())

    def test_webhook_mp_no_registra_pago_de_estudio_desistido(self):
        from gestion_economica.services_mercadopago import _aprobar_pago_mp
        import logging
        pref = MPPreference.objects.create(
            id_estudio=self.estudio, preference_id='pref-d43', external_reference=f'{self.estudio.pk}:d43',
            importe_neto_usd='100.00', cotizacion_usd_ars='1.00', importe_neto_ars='100.00', estado='pendiente')
        self._vencer()
        desistir_estudio(self.paciente, self.estudio.id_estudio)
        with self.assertLogs('d43', level='ERROR'):
            r = _aprobar_pago_mp(pref, 'pay-d43', {'transaction_amount': 100, 'installments': 1},
                                 logging.getLogger('d43'))
        self.assertEqual(r['detail'], 'estudio_desistido')
        self.assertFalse(Pago.objects.filter(id_estudio=self.estudio).exists())

    def test_desistido_bloquea_reclamo_de_obra_social(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .services import cargar_reclamo
        os_local = ObraSocial.objects.create(nombre='OS D43 r', porcentaje_cobertura=80)
        solicitud = Solicitud.objects.create(referencia_externa=self.estudio, id_obra_social=os_local,
                                             numero_afiliado='123456', estado=SolicitudEstado.RECHAZADA)
        Solicitud.objects.filter(pk=solicitud.pk).update(fecha_actualizacion=timezone.now() - timedelta(days=_plazo_dias() + 6))
        self._vencer()
        desistir_estudio(self.paciente, self.estudio.id_estudio)
        pdf = SimpleUploadedFile('reclamo.pdf', b'%PDF-1.4 prueba', content_type='application/pdf')
        with self.assertRaisesRegex(ConflictoDeDominio, 'Desististe'):
            cargar_reclamo(self.paciente, solicitud.id_solicitud, pdf)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudEstado.RECHAZADA)

    def test_desistido_bloquea_autorizacion_del_flujo_viejo(self):
        from .models import Autorizacion
        from .services import registrar_decision_autorizacion
        type(self.estudio).objects.filter(pk=self.estudio.pk).update(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._vencer()
        desistir_estudio(self.paciente, self.estudio.id_estudio)
        os_local = ObraSocial.objects.create(nombre='OS D43 v', porcentaje_cobertura=100)
        with self.assertRaisesRegex(ConflictoDeDominio, 'desistió'):
            registrar_decision_autorizacion(self.admin, SimpleNamespace(
                id_estudio=self.estudio.id_estudio, id_obra_social=os_local.pk, resultado='Autorizada'))
        self.assertFalse(Autorizacion.objects.filter(id_estudio=self.estudio).exists())

    def test_fuera_de_la_etapa_de_pago_no_renueva_ni_desiste(self):
        self._vencer()
        type(self.estudio).objects.filter(pk=self.estudio.pk).update(estado=EstadoEstudio.TURNO_SACADO)
        for accion in (renovar_plazo_pago, desistir_estudio):
            with self.assertRaisesRegex(ConflictoDeDominio, 'etapa de pago'):
                accion(self.paciente, self.estudio.id_estudio)

    # --- aviso ---
    def test_lectura_vencida_avisa_una_sola_vez(self):
        self._vencer()
        with self.captureOnCommitCallbacks(execute=True):
            obtener_presupuesto(self.paciente, self.estudio.id_estudio)
        with self.captureOnCommitCallbacks(execute=True):
            obtener_presupuesto(self.admin, self.estudio.id_estudio)
        avisos = self._avisos()
        self.assertEqual(avisos.count(), 1)
        self.assertEqual(avisos.get().id_usuario, self.paciente)

    def test_plazo_nuevo_vencido_genera_otro_aviso(self):
        self._vencer()
        with self.captureOnCommitCallbacks(execute=True):
            obtener_presupuesto(self.paciente, self.estudio.id_estudio)
        Aviso.objects.filter(evento=EVENTO_PLAZO_VENCIDO).update(fecha_envio=timezone.now() - timedelta(days=6))
        renovar_plazo_pago(self.paciente, self.estudio.id_estudio)
        Presupuesto.objects.filter(id_estudio=self.estudio).update(
            fecha_renovacion_plazo=timezone.now() - timedelta(days=_plazo_dias() + 1))
        with self.captureOnCommitCallbacks(execute=True):
            obtener_presupuesto(self.paciente, self.estudio.id_estudio)
        self.assertEqual(self._avisos().count(), 2)

    def test_desistido_no_avisa(self):
        self._vencer()
        Presupuesto.objects.filter(id_estudio=self.estudio).update(fecha_desistimiento=timezone.now())
        with self.captureOnCommitCallbacks(execute=True):
            obtener_presupuesto(self.paciente, self.estudio.id_estudio)
        self.assertFalse(self._avisos().exists())

    def test_correo_caido_no_falla_la_lectura_y_reintenta(self):
        self._vencer()
        with patch('notificaciones.services.avisar', return_value=False) as avisar, \
                self.captureOnCommitCallbacks(execute=True):
            obtener_presupuesto(self.paciente, self.estudio.id_estudio)
        self.assertEqual(avisar.call_count, 1)
        self.assertFalse(self._avisos().exists())
        with self.captureOnCommitCallbacks(execute=True):
            obtener_presupuesto(self.paciente, self.estudio.id_estudio)
        self.assertEqual(self._avisos().count(), 1)

    def test_error_inesperado_del_aviso_no_rompe_la_lectura(self):
        self._vencer()
        with patch('gestion_economica.services.avisar_plazo_vencido', side_effect=RuntimeError('x')), \
                self.assertLogs('gestion_economica', level='ERROR'):
            r = obtener_presupuesto(self.paciente, self.estudio.id_estudio)
        self.assertTrue(r.vencido)

    def test_comando_sigue_si_un_estudio_falla(self):
        from django.core.management.base import CommandError
        self._vencer()
        with patch('gestion_economica.services.avisar_plazo_vencido', side_effect=RuntimeError('x')), \
                self.assertLogs('gestion_economica', level='ERROR'):
            with self.assertRaises(CommandError):
                call_command('avisar_plazos_vencidos', stdout=StringIO(), stderr=StringIO())

    def test_comando_avisa_vencidos_sin_duplicar(self):
        self._vencer()
        vigente = estudio(estado=EstadoEstudio.POR_PAGAR, medico=self.medico, paciente_usuario=self.otro)
        emitir_presupuesto(self.admin, SimpleNamespace(id_estudio=vigente.id_estudio,
                                                       cantidad_genes_adicionales=0, hallazgos_secundarios=False))
        salida = StringIO()
        with self.captureOnCommitCallbacks(execute=True):
            call_command('avisar_plazos_vencidos', stdout=salida)
        self.assertIn('vencido: 1', salida.getvalue())
        self.assertEqual(self._avisos().count(), 1)
        self.assertFalse(Aviso.objects.filter(id_estudio=vigente).exists())
        with self.captureOnCommitCallbacks(execute=True):
            call_command('avisar_plazos_vencidos', stdout=StringIO())
        self.assertEqual(self._avisos().count(), 1)


class PlazoVencidoEndpointTests(TestCase):
    def setUp(self):
        self.admin = usuario('admin_d43e', rol=ADMINISTRATIVO)
        self.paciente = usuario('paciente_d43e', rol=PACIENTE)
        self.medico = usuario('medico_d43e', rol=MEDICO_TRATANTE)
        self.estudio = estudio(estado=EstadoEstudio.POR_PAGAR, medico=self.medico, paciente_usuario=self.paciente)
        emitir_presupuesto(self.admin, SimpleNamespace(id_estudio=self.estudio.id_estudio,
                                                       cantidad_genes_adicionales=0, hallazgos_secundarios=False))
        Presupuesto.objects.filter(id_estudio=self.estudio).update(fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        self.base = f'/api/gestion-economica/presupuestos/{self.estudio.id_estudio}'

    def _cliente(self, user=None):
        c = Client()
        if user:
            c.force_login(user)
        return c

    def test_401_sin_sesion(self):
        for ruta in ('/plazo/renovacion', '/desistimiento'):
            self.assertEqual(self._cliente().post(self.base + ruta).status_code, 401)

    def test_403_otro_rol(self):
        for ruta in ('/plazo/renovacion', '/desistimiento'):
            self.assertEqual(self._cliente(self.admin).post(self.base + ruta).status_code, 403)

    def test_404_estudio_ajeno(self):
        otro = usuario('otro_d43e', rol=PACIENTE)
        for ruta in ('/plazo/renovacion', '/desistimiento'):
            self.assertEqual(self._cliente(otro).post(self.base + ruta).status_code, 404)

    def test_renovar_y_luego_409(self):
        c = self._cliente(self.paciente)
        r = c.post(self.base + '/plazo/renovacion')
        self.assertEqual(r.status_code, 200, r.content)
        datos = json.loads(r.content)
        self.assertTrue(datos['plazo_renovado'])
        self.assertFalse(datos['vencido'])
        self.assertEqual(datos['plazo_pago_dias'], _plazo_dias())
        self.assertEqual(c.post(self.base + '/plazo/renovacion').status_code, 409)

    def test_desistir_200_y_lectura(self):
        c = self._cliente(self.paciente)
        r = c.post(self.base + '/desistimiento')
        self.assertEqual(r.status_code, 200, r.content)
        datos_desistir = json.loads(r.content)
        self.assertTrue(datos_desistir['desistido'])
        self.assertEqual(datos_desistir['plazo_pago_dias'], _plazo_dias())
        lectura = json.loads(c.get(self.base).content)
        self.assertTrue(lectura['desistido'])
        self.assertFalse(lectura['puede_renovar_plazo'])
        self.assertEqual(lectura['plazo_pago_dias'], _plazo_dias())


class PlazoDesistimientoConfigTests(TestCase):
    """Tests del desistimiento (D-43) con plazo de pago configurable."""

    def setUp(self):
        self.admin = usuario('admin_cfg', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_cfg', rol=PACIENTE)
        self.medico = usuario('medico_cfg', rol=MEDICO_TRATANTE)
        self.estudio = estudio(estado=EstadoEstudio.POR_PAGAR, medico=self.medico,
                               paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': self.estudio.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

    def test_desistimiento_solo_si_vencio(self):
        """El desistimiento solo está habilitado si el plazo venció."""
        # Sin vencer: no se puede desistir.
        with self.assertRaises(ConflictoDeDominio):
            desistir_estudio(self.paciente_user, self.estudio.id_estudio)
        # Vencido: se puede desistir.
        with override_settings(PLAZO_PAGO_DIAS=1):
            self._vencer_cfg(dias=3)
            r = desistir_estudio(self.paciente_user, self.estudio.id_estudio)
            self.assertTrue(r.desistido)

    def _vencer_cfg(self, dias=None):
        if dias is None:
            dias = _plazo_dias() + 5
        Presupuesto.objects.filter(id_estudio=self.estudio).update(
            fecha_creacion=timezone.now() - timedelta(days=dias))


class PlazoSettingTests(TestCase):
    """Tests del setting PLAZO_PAGO_DIAS: validación y respaldo de variable de entorno."""

    def test_plazo_pago_dias_respeta_override_settings(self):
        """plazo_pago_dias() lee el setting en tiempo de llamada."""
        with override_settings(PLAZO_PAGO_DIAS=7):
            self.assertEqual(plazo_pago_dias(), 7)
        with override_settings(PLAZO_PAGO_DIAS=1):
            self.assertEqual(plazo_pago_dias(), 1)

    def test_env_int_positivo_rechaza_cero(self):
        """PLAZO_PAGO_DIAS=0 levanta ImproperlyConfigured."""
        with patch.dict(os.environ, {"PLAZO_PAGO_DIAS": "0"}):
            with self.assertRaises(ImproperlyConfigured):
                from config.settings import _env_int_positivo
                _env_int_positivo("PLAZO_PAGO_DIAS", 15)

    def test_env_int_positivo_rechaza_no_numerico(self):
        """PLAZO_PAGO_DIAS no numérico levanta ValueError."""
        with patch.dict(os.environ, {"PLAZO_PAGO_DIAS": "abc"}):
            with self.assertRaises(ValueError):
                from config.settings import _env_int_positivo
                _env_int_positivo("PLAZO_PAGO_DIAS", 15)

    def test_env_int_positivo_respeta_variable_entorno(self):
        """PLAZO_PAGO_DIAS=7 desde entorno se respeta."""
        with patch.dict(os.environ, {"PLAZO_PAGO_DIAS": "7"}):
            from config.settings import _env_int_positivo
            self.assertEqual(_env_int_positivo("PLAZO_PAGO_DIAS", 15), 7)
