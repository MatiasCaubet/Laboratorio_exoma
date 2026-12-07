"""D-33: alta de Transportista por Administrativo y asignación única de Provincia."""
import json
from types import SimpleNamespace
from unittest.mock import patch

from django.db import IntegrityError
from django.test import Client, TestCase

from config.factories import usuario
from extracciones.models import Provincia
from integraciones.avisos.stub import reiniciar, _avisos
from notificaciones.models import Aviso
from usuarios.models import Rol, Usuario
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, TRANSPORTISTA

from . import services


class AltaTransportistaTests(TestCase):
    def setUp(self):
        reiniciar()
        self.admin = usuario("admin-transportista", ADMINISTRATIVO)
        self.medico = usuario("medico-sin-permiso", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=TRANSPORTISTA)
        self.provincia = Provincia.objects.create(nombre="Provincia libre")
        self.cliente = Client()
        self.cliente.force_login(self.admin)

    def _payload(self, **cambios):
        datos = {
            "login": "transportista_nuevo",
            "password": "Clave-Segura-2026",
            "nombre": "Laura",
            "apellido": "Pérez",
            "telefono": "2215550000",
            "email": "transportista@example.com",
            "id_provincia": self.provincia.pk,
        }
        datos.update(cambios)
        return datos

    def test_d33_admin_crea_transportista_con_provincia_y_cambio_inicial(self):
        resultado = services.registrar_transportista(self.admin, SimpleNamespace(**self._payload()))
        self.assertEqual(resultado.id_rol.nombre, TRANSPORTISTA)
        self.assertTrue(resultado.debe_cambiar_contrasena)
        self.assertTrue(resultado.check_password("Clave-Segura-2026"))
        self.assertNotEqual(resultado.password, "Clave-Segura-2026")
        self.provincia.refresh_from_db()
        self.assertEqual(self.provincia.id_usuario, resultado)
        self.assertEqual(Aviso.objects.count(), 0)
        self.assertEqual(_avisos, {})

    def test_d33_endpoint_devuelve_201_sin_contrasena(self):
        respuesta = self.cliente.post(
            "/api/usuarios/registro/transportista", data=json.dumps(self._payload()), content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(respuesta.json()["rol"], "transportista")
        self.assertNotIn("Clave-Segura-2026", respuesta.content.decode())
        self.assertNotIn("password", respuesta.content.decode())

    def test_d33_otro_rol_no_puede_dar_de_alta(self):
        otro = Client()
        otro.force_login(self.medico)
        respuesta = otro.post(
            "/api/usuarios/registro/transportista", data=json.dumps(self._payload()), content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(Usuario.objects.filter(login="transportista_nuevo").count(), 0)

    def test_d33_login_duplicado_409(self):
        services.registrar_transportista(self.admin, SimpleNamespace(**self._payload()))
        respuesta = self.cliente.post(
            "/api/usuarios/registro/transportista",
            data=json.dumps(self._payload(email="otro@example.com")), content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(Usuario.objects.filter(login="transportista_nuevo").count(), 1)

    def test_d33_email_duplicado_409(self):
        services.registrar_transportista(self.admin, SimpleNamespace(**self._payload()))
        respuesta = self.cliente.post(
            "/api/usuarios/registro/transportista",
            data=json.dumps(self._payload(login="otro_transportista")), content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 409)
        self.assertFalse(Usuario.objects.filter(login="otro_transportista").exists())

    def test_d33_conflicto_de_integridad_por_cuenta_duplicada_409(self):
        with patch("usuarios.services.Persona.objects.create", side_effect=IntegrityError):
            respuesta = self.cliente.post(
                "/api/usuarios/registro/transportista", data=json.dumps(self._payload()), content_type="application/json",
            )
        self.assertEqual(respuesta.status_code, 409)
        self.assertFalse(Usuario.objects.filter(login="transportista_nuevo").exists())

    def test_d33_provincia_ocupada_409(self):
        services.registrar_transportista(self.admin, SimpleNamespace(**self._payload()))
        respuesta = self.cliente.post(
            "/api/usuarios/registro/transportista",
            data=json.dumps(self._payload(login="otro_transportista", email="otro@example.com")),
            content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 409)
        self.assertFalse(Usuario.objects.filter(login="otro_transportista").exists())

    def test_d33_provincia_inexistente_404(self):
        respuesta = self.cliente.post(
            "/api/usuarios/registro/transportista", data=json.dumps(self._payload(id_provincia=999999)),
            content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 404)

    def test_d33_contrasena_debil_422(self):
        respuesta = self.cliente.post(
            "/api/usuarios/registro/transportista", data=json.dumps(self._payload(password="123")),
            content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 422)
        self.assertFalse(Usuario.objects.filter(login="transportista_nuevo").exists())

    def test_d33_provincias_disponibles_excluye_ocupadas(self):
        services.registrar_transportista(self.admin, SimpleNamespace(**self._payload()))
        otra = Provincia.objects.create(nombre="Otra libre")
        respuesta = self.cliente.get("/api/usuarios/provincias/disponibles")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([p["id_provincia"] for p in respuesta.json()], [otra.pk])
        otro_cliente = Client()
        otro_cliente.force_login(self.medico)
        self.assertEqual(otro_cliente.get("/api/usuarios/provincias/disponibles").status_code, 403)
