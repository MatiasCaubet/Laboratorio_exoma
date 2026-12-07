"""ESC-03/05: envío de credenciales iniciales del Paciente, sin Estudio previo."""
import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import Client, TestCase

from config.errores import IntegracionNoDisponible
from config.factories import usuario
from estudios.estados import TipoSintoma
from estudios.models import Patologia, SeCaracteriza, Sintoma
from integraciones.avisos.stub import StubAvisos, reiniciar, _avisos
from integraciones.cdss.stub import StubCdss
from integraciones.apigen.stub import StubApigen
from integraciones.snomed.stub import StubSnomed
from notificaciones.models import Aviso
from usuarios.models import Rol
from usuarios.roles import MEDICO_TRATANTE, PACIENTE

from . import services


class CredencialesPacienteTests(TestCase):
    def setUp(self):
        reiniciar()
        self.medico = usuario("medico-credenciales", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.fabry = Patologia.objects.create(nombre="Fabry")
        Sintoma.objects.create(sctid="247398009", termino_preferido="dolor neuropático")
        SeCaracteriza.objects.create(id_patologia=self.fabry, id_sintoma_id="247398009", tipo=TipoSintoma.CARDINAL)
        self.cliente_http = {
            "avisos": StubAvisos(), "cdss": StubCdss(), "apigen": StubApigen(), "snomed": StubSnomed(),
        }

    def _datos(self, email="anycorreo@gmail.com"):
        return SimpleNamespace(
            dni="30111222", nombre="Ana", apellido="Gómez", fecha_nacimiento=__import__("datetime").date(1990, 5, 17),
            telefono="2215551234", email=email, resumen_historia_clinica="Resumen", tipo_sospecha="Clínica",
            sintomas=[SimpleNamespace(sctid="247398009", termino_preferido="dolor neuropático")],
            patologias=None, familiares=[],
        )

    def _alta(self, datos=None):
        with patch("integraciones.obtener_cliente", side_effect=lambda nombre, **kw: self.cliente_http[nombre]):
            with self.captureOnCommitCallbacks(execute=True):
                return services.dar_alta_paciente(actor=self.medico, datos=datos or self._datos())

    def test_esc03_envia_dni_y_contrasena_inicial_sin_estudio(self):
        resultado = self._alta()
        clave = f"credenciales-paciente-{resultado.paciente.id_usuario_id}"
        self.assertIn(clave, _avisos)
        aviso = _avisos[clave]
        self.assertEqual(aviso["destinatarios"], ["anycorreo@gmail.com"])
        self.assertIn(resultado.paciente.id_usuario.login, aviso["contenido"])
        self.assertIn("cambiá la contraseña en tu primer acceso", aviso["contenido"])
        self.assertIn(resultado.contrasena_inicial, aviso["contenido"])
        registro = Aviso.objects.get(id_usuario=resultado.paciente.id_usuario)
        self.assertIsNone(registro.id_estudio)
        self.assertEqual(registro.evento, "credenciales iniciales")
        self.assertNotIn(resultado.contrasena_inicial, str(registro.__dict__))

    def test_paciente_existente_no_regenera_ni_reenvia_credenciales(self):
        creado = self._alta()
        cantidad = len(_avisos)
        self._alta()
        self.assertEqual(len(_avisos), cantidad)
        self.assertEqual(Aviso.objects.filter(id_usuario=creado.paciente.id_usuario).count(), 1)

    def test_falla_de_avisos_no_revierte_el_alta_y_queda_pendiente(self):
        self.cliente_http["avisos"].enviar_aviso = Mock(
            side_effect=IntegracionNoDisponible("caído", servicio="Avisos")
        )
        with patch("notificaciones.services.obtener_cliente", return_value=self.cliente_http["avisos"]):
            resultado = self._alta()
        self.assertTrue(resultado.creado)
        self.assertEqual(Aviso.objects.count(), 0)
        self.assertEqual(_avisos, {})

    def test_respuesta_de_alta_no_expone_contrasena(self):
        cliente = Client()
        cliente.force_login(self.medico)
        datos = self._datos()
        payload = {
            "dni": datos.dni, "nombre": datos.nombre, "apellido": datos.apellido,
            "fecha_nacimiento": "1990-05-17", "telefono": datos.telefono, "email": datos.email,
            "resumen_historia_clinica": datos.resumen_historia_clinica, "tipo_sospecha": datos.tipo_sospecha,
            "sintomas": [{"sctid": "247398009", "termino_preferido": "dolor neuropático"}],
        }
        with patch("integraciones.obtener_cliente", side_effect=lambda nombre, **kw: self.cliente_http[nombre]):
            with self.captureOnCommitCallbacks(execute=True):
                respuesta = cliente.post("/api/pacientes/", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertNotIn("contrasena", respuesta.content.decode())
        self.assertNotIn("password", respuesta.content.decode())
