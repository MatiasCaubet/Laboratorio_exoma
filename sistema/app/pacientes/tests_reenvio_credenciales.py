"""Feature 9, reenvío de credenciales iniciales (plans/features/pacientes/plan-reenvio-credenciales.md).

Criterio provisorio del proyecto (2026-12-07). Trazas: V01 p.11–12, ESC-03 ep. 13, ESC-05, P-30 (solo correo),
Análisis §3, GenLab §13.5 (clave de idempotencia). Avisos se simula con StubAvisos (en memoria). Ningún test llama a la red.
"""
import re
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import Client, TestCase

from config.errores import IntegracionNoDisponible
from config.factories import usuario
from integraciones.avisos.stub import _avisos, reiniciar
from notificaciones.models import Aviso
from usuarios.models import Rol, Usuario
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE

from . import services

PATRON_CONTRASENA = re.compile(r"contraseña inicial es: ([\w-]+)\.")


class ReenvioBase(TestCase):
    def setUp(self):
        reiniciar()
        self.medico = usuario("medico-reenvio", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)

    def _alta(self):
        """Alta de una sospecha familiar asintomática (sin CDSS ni SNOMED) y limpieza de su correo inicial."""
        datos = SimpleNamespace(
            dni="30111222", nombre="Ana", apellido="Gómez", fecha_nacimiento=date(1990, 5, 17),
            telefono="2215551234", email="ana@ejemplo.com", resumen_historia_clinica="Resumen",
            tipo_sospecha="Familiar", sintomas=[], patologias=None, familiares=[],
        )
        with self.captureOnCommitCallbacks(execute=True):
            resultado = services.dar_alta_paciente(actor=self.medico, datos=datos)
        reiniciar()
        Aviso.objects.all().delete()
        return resultado.paciente, resultado.contrasena_inicial

    def _cliente(self, actor):
        cliente = Client()
        cliente.force_login(actor)
        return cliente

    def _url(self, paciente):
        return f"/api/pacientes/{paciente.pk}/credenciales"


class ReenvioTests(ReenvioBase):
    def test_medico_que_dio_el_alta_reenvia_y_la_contrasena_anterior_deja_de_servir(self):
        paciente, anterior = self._alta()
        r = self._cliente(self.medico).post(self._url(paciente))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["enviado"])
        contenido = next(iter(_avisos.values()))["contenido"]
        nueva = PATRON_CONTRASENA.search(contenido).group(1)
        self.assertNotEqual(nueva, anterior)
        cuenta = Usuario.objects.get(pk=paciente.id_usuario_id)
        self.assertTrue(cuenta.check_password(nueva))
        self.assertFalse(cuenta.check_password(anterior))
        self.assertTrue(cuenta.debe_cambiar_contrasena)                    # ESC-05 sigue vigente
        self.assertNotIn(nueva, r.content.decode())                        # la respuesta no la expone
        registro = Aviso.objects.get(id_usuario=paciente.id_usuario)
        self.assertIsNone(registro.id_estudio)

    def test_cada_reenvio_usa_una_clave_nueva_y_se_puede_repetir_mientras_no_cambie(self):
        paciente, _ = self._alta()
        cliente = self._cliente(self.medico)
        self.assertEqual(cliente.post(self._url(paciente)).status_code, 200)
        self.assertEqual(cliente.post(self._url(paciente)).status_code, 200)
        claves = [c for c in _avisos if c.startswith(f"credenciales-paciente-{paciente.id_usuario_id}-reenvio-")]
        self.assertEqual(len(claves), 2)
        self.assertEqual(len(set(claves)), 2)

    def test_paciente_que_ya_cambio_la_contrasena_recibe_409_y_no_hay_correo(self):
        paciente, anterior = self._alta()
        cuenta = Usuario.objects.get(pk=paciente.id_usuario_id)
        cuenta.debe_cambiar_contrasena = False
        cuenta.save(update_fields=["debe_cambiar_contrasena"])
        r = self._cliente(self.medico).post(self._url(paciente))
        self.assertEqual(r.status_code, 409, r.content)
        self.assertEqual(_avisos, {})
        cuenta.refresh_from_db()
        self.assertTrue(cuenta.check_password(anterior))                   # no se cambió

    def test_otro_medico_no_ve_al_paciente_404_y_no_cambia_nada(self):
        paciente, anterior = self._alta()
        ajeno = usuario("medico-ajeno", MEDICO_TRATANTE)
        r = self._cliente(ajeno).post(self._url(paciente))
        self.assertEqual(r.status_code, 404, r.content)
        self.assertEqual(_avisos, {})
        self.assertTrue(Usuario.objects.get(pk=paciente.id_usuario_id).check_password(anterior))

    def test_administrativo_recibe_403(self):
        paciente, anterior = self._alta()
        admin = usuario("admin-reenvio", ADMINISTRATIVO)
        r = self._cliente(admin).post(self._url(paciente))
        self.assertEqual(r.status_code, 403, r.content)
        self.assertEqual(_avisos, {})
        self.assertTrue(Usuario.objects.get(pk=paciente.id_usuario_id).check_password(anterior))

    def test_el_propio_paciente_recibe_403(self):
        paciente, _ = self._alta()
        r = self._cliente(paciente.id_usuario).post(self._url(paciente))
        self.assertEqual(r.status_code, 403, r.content)
        self.assertEqual(_avisos, {})

    def test_paciente_inexistente_404(self):
        r = self._cliente(self.medico).post("/api/pacientes/999999/credenciales")
        self.assertEqual(r.status_code, 404, r.content)


class FallasDelReenvioTests(ReenvioBase):
    def test_falla_del_aviso_informa_enviado_false_y_la_contrasena_nueva_rige(self):
        paciente, anterior = self._alta()
        enviar = Mock(side_effect=IntegracionNoDisponible("caído", servicio="Avisos"))
        with patch("notificaciones.services.obtener_cliente", return_value=Mock(enviar_aviso=enviar)):
            with self.assertLogs("pacientes", level="WARNING"):
                r = self._cliente(self.medico).post(self._url(paciente))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(r.json()["enviado"])
        self.assertIn("reintentar", r.json()["mensaje"])
        self.assertFalse(Usuario.objects.get(pk=paciente.id_usuario_id).check_password(anterior))
        aviso = Aviso.objects.get()                       # CT 2026-12-09: fallido y sin la contraseña guardada
        self.assertEqual((aviso.estado, aviso.mensaje), (Aviso.Estado.FALLIDO, ""))

    def test_la_contrasena_no_aparece_en_el_log_ni_en_la_respuesta_ante_falla(self):
        paciente, _ = self._alta()
        enviar = Mock(side_effect=RuntimeError("falla inesperada"))
        with patch("notificaciones.services.obtener_cliente", return_value=Mock(enviar_aviso=enviar)):
            with self.assertLogs(level="DEBUG") as registro:
                r = self._cliente(self.medico).post(self._url(paciente))
        nueva = PATRON_CONTRASENA.search(enviar.call_args.kwargs["mensaje"]).group(1)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(r.json()["enviado"])
        self.assertNotIn(nueva, "\n".join(registro.output))
        self.assertNotIn(nueva, r.content.decode())

    def test_tras_una_falla_el_reintento_envia_con_una_clave_nueva(self):
        paciente, _ = self._alta()
        cliente = self._cliente(self.medico)
        with patch("notificaciones.services.obtener_cliente",
                   return_value=Mock(enviar_aviso=Mock(side_effect=IntegracionNoDisponible("caído", servicio="Avisos")))):
            with self.assertLogs("pacientes", level="WARNING"):
                self.assertFalse(cliente.post(self._url(paciente)).json()["enviado"])
        r = cliente.post(self._url(paciente))
        self.assertTrue(r.json()["enviado"])
        self.assertEqual(Aviso.objects.filter(id_usuario=paciente.id_usuario, estado=Aviso.Estado.ENVIADO).count(), 1)