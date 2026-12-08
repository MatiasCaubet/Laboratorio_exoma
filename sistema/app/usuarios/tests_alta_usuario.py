"""D-47: alta de usuarios internos por el Administrativo (Gerente médico, Transportista, Bioinformático y
Director/a). Plan: plans/features/usuarios/plan-alta-usuarios.md."""
import json
from types import SimpleNamespace

from django.test import Client, TestCase

from config.errores import DatosInvalidos, PermisoDenegado
from config.factories import usuario
from extracciones.models import Provincia
from integraciones.avisos.stub import _avisos, reiniciar
from usuarios.models import Rol, Usuario
from usuarios.roles import (
    ADMINISTRATIVO, BIOINFORMATICO, DIRECTOR, GERENTE_MEDICO, MEDICO_TRATANTE, PACIENTE, TRANSPORTISTA,
)

from . import services

URL = "/api/usuarios/registro/usuario"


class AltaUsuarioTests(TestCase):
    def setUp(self):
        reiniciar()
        for rol in (GERENTE_MEDICO, TRANSPORTISTA, BIOINFORMATICO, DIRECTOR, ADMINISTRATIVO, PACIENTE):
            Rol.objects.get_or_create(nombre=rol)
        self.admin = usuario("admin-alta", ADMINISTRATIVO)
        self.provincia = Provincia.objects.create(nombre="Provincia libre")
        self.cliente = Client()
        self.cliente.force_login(self.admin)

    def payload(self, **cambios):
        datos = {"rol": BIOINFORMATICO, "login": "nuevo_usuario", "password": "Clave-Segura-2026",
                 "nombre": "Ana", "apellido": "Gómez", "telefono": "2215550000", "email": "nuevo@example.com"}
        datos.update(cambios)
        return datos

    def post(self, cliente=None, **cambios):
        return (cliente or self.cliente).post(URL, data=json.dumps(self.payload(**cambios)),
                                              content_type="application/json")

    def test_crea_cada_rol_con_cambio_de_contrasena_y_sin_correo(self):
        for n, (rol, valor) in enumerate([(GERENTE_MEDICO, "gerente"), (BIOINFORMATICO, "bioinformatico"),
                                          (DIRECTOR, "director")]):
            r = self.post(rol=rol, login=f"u{n}", email=f"u{n}@example.com")
            self.assertEqual(r.status_code, 201, r.content)
            self.assertEqual(r.json()["rol"], valor)
            self.assertTrue(r.json()["debe_cambiar_contrasena"])
            self.assertNotIn("Clave-Segura-2026", r.content.decode())
            creado = Usuario.objects.get(login=f"u{n}")
            self.assertTrue(creado.check_password("Clave-Segura-2026"))
        self.assertEqual(_avisos, {})

    def test_transportista_con_provincia_libre(self):
        r = self.post(rol=TRANSPORTISTA, id_provincia=self.provincia.pk)
        self.assertEqual(r.status_code, 201, r.content)
        self.provincia.refresh_from_db()
        self.assertEqual(self.provincia.id_usuario.login, "nuevo_usuario")
        otro = self.post(rol=TRANSPORTISTA, id_provincia=self.provincia.pk, login="otro", email="otro@example.com")
        self.assertEqual(otro.status_code, 409)

    def test_provincia_solo_para_el_transportista(self):
        self.assertEqual(self.post(rol=TRANSPORTISTA).status_code, 422)
        self.assertEqual(self.post(rol=GERENTE_MEDICO, id_provincia=self.provincia.pk).status_code, 422)
        self.assertEqual(self.post(rol=TRANSPORTISTA, id_provincia=9999).status_code, 404)
        self.assertFalse(Usuario.objects.filter(login="nuevo_usuario").exists())

    def test_roles_no_permitidos(self):
        for rol in (ADMINISTRATIVO, PACIENTE, MEDICO_TRATANTE):
            self.assertEqual(self.post(rol=rol).status_code, 422, rol)
        with self.assertRaises(DatosInvalidos):
            services.registrar_usuario_interno(self.admin, SimpleNamespace(**self.payload(rol=ADMINISTRATIVO),
                                                                            id_provincia=None))
        self.assertFalse(Usuario.objects.filter(login="nuevo_usuario").exists())

    def test_permisos_y_duplicados(self):
        self.assertEqual(self.post(Client()).status_code, 401)
        medico = Client()
        medico.force_login(usuario("medico-alta", MEDICO_TRATANTE))
        self.assertEqual(self.post(medico).status_code, 403)
        with self.assertRaises(PermisoDenegado):
            services.registrar_usuario_interno(usuario("gerente-x", GERENTE_MEDICO),
                                               SimpleNamespace(**self.payload(), id_provincia=None))
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.post(email="otro@example.com").status_code, 409)       # login repetido
        self.assertEqual(self.post(login="otro").status_code, 409)                   # email repetido

    def test_validaciones(self):
        self.assertEqual(self.post(password="123").status_code, 422)
        self.assertEqual(self.post(nombre="  ").status_code, 422)
        self.assertEqual(self.post(email="no-es-email").status_code, 422)
