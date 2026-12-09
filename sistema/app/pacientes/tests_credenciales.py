"""Feature 9 de la fase 06: credenciales iniciales del Paciente por correo, sin Estudio previo.

Plan: plans/features/pacientes/plan-credenciales-iniciales.md.
Trazas: V01 p.11–12, ESC-03 ep. 13 (y ESC-35/51/52), ESC-05, P-30 (solo correo), Análisis §3 (la contraseña no se
guarda en claro ni se registra), ajuste 13 (`Aviso.id_estudio` nulo).
Avisos se simula con `StubAvisos` (estado en memoria, `reiniciar()` en cada test); CDSS, Apigen y SNOMED con sus stubs.
Ningún test llama a la red. Los callbacks de `transaction.on_commit` se ejecutan con `captureOnCommitCallbacks`.
"""
import json
import logging
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import Client, TestCase

from config.errores import DatosInvalidos, IntegracionNoDisponible
from config.factories import usuario
from estudios.estados import TipoSintoma
from estudios.models import Patologia, Presentar, SeCaracteriza, Sintoma
from integraciones.apigen.stub import StubApigen
from integraciones.avisos.stub import StubAvisos, _avisos, reiniciar
from integraciones.cdss.stub import StubCdss
from integraciones.snomed.stub import StubSnomed
from notificaciones.models import Aviso
from notificaciones.services import CANAL_CORREO, EVENTO_CREDENCIALES, avisar
from usuarios.models import Rol, Usuario
from usuarios.roles import MEDICO_TRATANTE, PACIENTE
from usuarios.services import cambiar_contrasena

from . import services
from .models import Paciente


class CredencialesBase(TestCase):
    def setUp(self):
        reiniciar()
        self.medico = usuario("medico-credenciales", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.fabry = Patologia.objects.create(nombre="Fabry")
        # SCTID para el que el StubCdss sugiere Fabry (docs/guias/integraciones.md §8).
        Sintoma.objects.create(sctid="247398009", termino_preferido="dolor neuropático")
        SeCaracteriza.objects.create(id_patologia=self.fabry, id_sintoma_id="247398009", tipo=TipoSintoma.CARDINAL)
        self.cliente_http = {
            "avisos": StubAvisos(), "cdss": StubCdss(), "apigen": StubApigen(), "snomed": StubSnomed(),
        }

    def _datos(self, email="anycorreo@gmail.com", **cambios):
        datos = dict(
            dni="30111222", nombre="Ana", apellido="Gómez", fecha_nacimiento=date(1990, 5, 17),
            telefono="2215551234", email=email, resumen_historia_clinica="Resumen", tipo_sospecha="Clínica",
            sintomas=[SimpleNamespace(sctid="247398009", termino_preferido="dolor neuropático")],
            patologias=None, familiares=[],
        )
        datos.update(cambios)
        return SimpleNamespace(**datos)

    def _alta(self, datos=None):
        # `integraciones.obtener_cliente` cubre CDSS, Apigen y SNOMED (se importan dentro de las funciones);
        # `notificaciones.services` importó `obtener_cliente` por nombre y usa el StubAvisos de test_settings.
        with patch("integraciones.obtener_cliente", side_effect=lambda nombre, **kw: self.cliente_http[nombre]):
            with self.captureOnCommitCallbacks(execute=True):
                return services.dar_alta_paciente(actor=self.medico, datos=datos or self._datos())

    def _avisos_caido(self, error):
        self.cliente_http["avisos"].enviar_aviso = Mock(side_effect=error)
        return patch("notificaciones.services.obtener_cliente", return_value=self.cliente_http["avisos"])


class CredencialesPacienteTests(CredencialesBase):
    """ESC-03 ep. 13 y ESC-05: qué se envía, a quién y qué queda registrado."""

    def test_esc03_envia_dni_y_contrasena_inicial_sin_estudio(self):
        resultado = self._alta()
        clave = f"credenciales-paciente-{resultado.paciente.id_usuario_id}"
        self.assertIn(clave, _avisos)
        aviso = _avisos[clave]
        self.assertEqual(aviso["destinatarios"], ["anycorreo@gmail.com"])
        self.assertIn(resultado.paciente.id_usuario.login, aviso["contenido"])
        self.assertIn("cambiá la contraseña en tu primer acceso", aviso["contenido"])
        self.assertIn(resultado.contrasena_inicial, aviso["contenido"])
        self.assertIn(services.ASUNTO_CREDENCIALES, aviso["contenido"])
        self.assertIn(f"PACIENTE-{resultado.paciente.id_usuario_id}", aviso["contenido"])   # referencia, sin Estudio
        registro = Aviso.objects.get(id_usuario=resultado.paciente.id_usuario)
        self.assertIsNone(registro.id_estudio)
        self.assertEqual(registro.evento, EVENTO_CREDENCIALES)
        self.assertEqual(registro.canal, CANAL_CORREO)                                      # P-30: solo correo
        self.assertNotIn(resultado.contrasena_inicial, str(registro.__dict__))

    def test_esc05_el_paciente_ingresa_con_las_credenciales_del_correo_y_debe_cambiarlas(self):
        resultado = self._alta()
        cuenta = Usuario.objects.get(pk=resultado.paciente.id_usuario_id)
        self.assertNotEqual(cuenta.password, resultado.contrasena_inicial)                 # se guarda hasheada
        self.assertTrue(cuenta.debe_cambiar_contrasena)
        self.assertEqual(cuenta.login, "30111222")                                         # login = DNI
        self.assertTrue(cuenta.check_password(resultado.contrasena_inicial))                # la del correo sirve
        cambiada = cambiar_contrasena(cuenta, resultado.contrasena_inicial, "Exoma-Clave-Nueva-2026!")
        self.assertFalse(cambiada.debe_cambiar_contrasena)                                  # ESC-05 ep. 4–5
        self.assertFalse(cambiada.check_password(resultado.contrasena_inicial))

    def test_p01_la_sospecha_familiar_asintomatica_tambien_recibe_credenciales(self):
        resultado = self._alta(self._datos(tipo_sospecha="Familiar", sintomas=[]))
        self.assertTrue(resultado.creado)
        self.assertIn(f"credenciales-paciente-{resultado.paciente.id_usuario_id}", _avisos)
        self.assertEqual(Aviso.objects.filter(evento=EVENTO_CREDENCIALES).count(), 1)

    def test_paciente_existente_no_regenera_ni_reenvia_credenciales(self):
        creado = self._alta()
        cantidad = len(_avisos)
        segundo = self._alta()
        self.assertFalse(segundo.creado)
        self.assertIsNone(segundo.contrasena_inicial)
        self.assertEqual(len(_avisos), cantidad)
        self.assertEqual(Aviso.objects.filter(id_usuario=creado.paciente.id_usuario).count(), 1)

    def test_respuesta_de_alta_no_expone_contrasena(self):
        cliente = Client()
        cliente.force_login(self.medico)
        payload = {
            "dni": "30111222", "nombre": "Ana", "apellido": "Gómez", "fecha_nacimiento": "1990-05-17",
            "telefono": "2215551234", "email": "anycorreo@gmail.com", "resumen_historia_clinica": "Resumen",
            "tipo_sospecha": "Clínica", "sintomas": [{"sctid": "247398009", "termino_preferido": "dolor neuropático"}],
        }
        with patch("integraciones.obtener_cliente", side_effect=lambda nombre, **kw: self.cliente_http[nombre]):
            with self.captureOnCommitCallbacks(execute=True):
                respuesta = cliente.post("/api/pacientes/", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        cuerpo = respuesta.content.decode()
        self.assertNotIn("contrasena", cuerpo)
        self.assertNotIn("password", cuerpo)
        contenido_correo = next(iter(_avisos.values()))["contenido"]                         # el correo sí se envió
        self.assertIn("Tu contraseña inicial es:", contenido_correo)


class FallasDelEnvioTests(CredencialesBase):
    """CT de la feature 9: el envío nunca revierte el alta y la contraseña no llega al log."""

    def test_falla_de_avisos_no_revierte_el_alta_ni_registra_aviso(self):
        with self._avisos_caido(IntegracionNoDisponible("caído", servicio="Avisos")):
            with self.assertLogs("notificaciones", level="WARNING") as registro:
                resultado = self._alta()
        self.assertTrue(resultado.creado)
        self.assertTrue(Paciente.objects.filter(pk=resultado.paciente.pk).exists())
        # CT 2026-12-09: queda un Aviso fallido sin contenido (lleva la contraseña: no se guarda ni se reintenta).
        aviso = Aviso.objects.get()
        self.assertEqual((aviso.estado, aviso.mensaje, aviso.asunto), (Aviso.Estado.FALLIDO, "", ""))
        self.assertEqual(_avisos, {})
        salida = "\n".join(registro.output)
        self.assertIn(f"PACIENTE-{resultado.paciente.id_usuario_id}", salida)
        self.assertNotIn(resultado.contrasena_inicial, salida)

    def test_error_inesperado_del_envio_no_revierte_el_alta(self):
        with self._avisos_caido(RuntimeError("falla inesperada")):
            with self.assertLogs("pacientes", level="ERROR") as registro:
                resultado = self._alta()
        self.assertTrue(resultado.creado)
        self.assertTrue(Usuario.objects.get(login="30111222").debe_cambiar_contrasena)
        self.assertEqual(Aviso.objects.count(), 0)
        salida = "\n".join(registro.output)
        self.assertIn("RuntimeError", salida)
        self.assertNotIn(resultado.contrasena_inicial, salida)

    def test_la_contrasena_no_aparece_en_el_log_de_un_envio_exitoso(self):
        with self.assertLogs(level="DEBUG") as registro:                     # todos los loggers que propagan
            logging.getLogger("pacientes").debug("inicio del alta")          # asegura al menos un registro
            resultado = self._alta()
        self.assertIn(f"credenciales-paciente-{resultado.paciente.id_usuario_id}", _avisos)
        self.assertNotIn(resultado.contrasena_inicial, "\n".join(registro.output))

    def test_un_alta_rechazada_no_envia_credenciales(self):
        with self.assertRaises(DatosInvalidos):
            self._alta(self._datos(email=None))
        self.assertEqual(_avisos, {})
        self.assertEqual(Aviso.objects.count(), 0)

    def test_si_la_transaccion_se_revierte_no_se_envia_nada(self):
        with patch.object(Presentar.objects, "bulk_create", side_effect=RuntimeError("falla simulada")):
            with self.assertRaises(RuntimeError):
                self._alta()
        self.assertFalse(Usuario.objects.filter(login="30111222").exists())
        self.assertEqual(_avisos, {})
        self.assertEqual(Aviso.objects.count(), 0)


class AvisarSinEstudioTests(CredencialesBase):
    """`notificaciones.services.avisar(estudio=None)`: el ajuste que la feature 9 necesita (06 §1, 12 §1)."""

    def setUp(self):
        super().setUp()
        self.paciente = self._alta().paciente
        # El alta ya envió sus credenciales: se limpian para probar `avisar` aislado.
        reiniciar()
        Aviso.objects.all().delete()

    def _avisar(self, **cambios):
        argumentos = dict(evento=EVENTO_CREDENCIALES, usuarios=[self.paciente.id_usuario], asunto="Asunto",
                          mensaje="Mensaje", clave="clave-de-prueba", estudio=None)
        argumentos.update(cambios)
        return avisar(**argumentos)

    def test_sin_estudio_registra_aviso_con_id_estudio_nulo_y_referencia_del_paciente(self):
        self.assertTrue(self._avisar())
        aviso = Aviso.objects.get()
        self.assertIsNone(aviso.id_estudio)
        self.assertEqual(aviso.id_usuario, self.paciente.id_usuario)
        self.assertIn(f"PACIENTE-{self.paciente.id_usuario_id}", _avisos["clave-de-prueba"]["contenido"])

    def test_misma_clave_y_contenido_es_idempotente_en_el_proveedor(self):
        self.assertTrue(self._avisar())
        self.assertTrue(self._avisar())
        self.assertEqual(len(_avisos), 1)

    def test_rechazo_del_proveedor_devuelve_false_y_no_registra(self):
        self.assertTrue(self._avisar())
        with self.assertLogs("notificaciones", level="WARNING"):
            self.assertFalse(self._avisar(mensaje="Otro contenido"))       # misma clave, otro contenido: 409
        self.assertEqual(Aviso.objects.filter(estado=Aviso.Estado.ENVIADO).count(), 1)
