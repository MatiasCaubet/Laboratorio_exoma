import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from django.test import TestCase, Client
from django.core.management import call_command
from django.core.management.base import CommandError
from django.contrib.auth.models import AnonymousUser
from config.factories import usuario
from config.errores import PermisoDenegado
from .services import requiere_rol
from .roles import MEDICO_TRATANTE
from .models import Rol, Especialidad
from estudios.models import Patologia
from extracciones.models import Provincia


class UsuariosTests(TestCase):
    def setUp(self):
        self.user = usuario('ana')
        self.client = Client(enforce_csrf_checks=True)

    def token(self):
        self.client.get('/api/usuarios/csrf-token')
        return self.client.cookies['csrftoken'].value

    def post(self, ruta, datos):
        return self.client.post('/api/usuarios/'+ruta, datos, content_type='application/json',
                                HTTP_X_CSRFTOKEN=self.token())

    def login(self):
        return self.post('login', {'login':'ana','password':'Segura-Exoma-2026!'})

    def test_login_csrf_y_sesion(self):
        self.assertEqual(self.client.post('/api/usuarios/login', {'login':'ana','password':'x'}, content_type='application/json').status_code,403)
        self.assertEqual(self.login().status_code,200)
        self.assertEqual(self.client.get('/api/usuarios/me').status_code,200)
        self.assertEqual(self.post('logout',{}).status_code,200)
        self.assertEqual(self.client.get('/api/usuarios/me').status_code,401)

    def test_me_sin_correo_devuelve_email_vacio(self):
        # Persona.correo es opcional: /me no debe fallar con 500 (fix postmerge fase 04).
        self.assertIsNone(self.user.id_persona.correo)
        self.assertEqual(self.login().status_code, 200)
        r = self.client.get('/api/usuarios/me')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['email'], '')

    def test_credenciales_invalidas(self):
        self.assertEqual(self.post('login',{'login':'ana','password':'incorrecta'}).status_code,401)

    def test_csrf_autenticado(self):
        self.login()
        self.assertEqual(self.client.post('/api/usuarios/logout',{},content_type='application/json').status_code,403)

    def test_esc05_cambio_obligatorio_y_validacion(self):
        self.user.debe_cambiar_contrasena=True
        self.user.save()
        self.login()
        response=self.client.get('/api/logistica/orden-dia/1/2026-11-16')
        self.assertEqual(response.status_code,403)
        self.assertIn('detail',response.json())
        self.assertEqual(self.post('cambiar-contrasena',{'password_actual':'Segura-Exoma-2026!','password_nueva':'1'}).status_code,422)
        self.assertEqual(self.post('cambiar-contrasena',{'password_actual':'incorrecta','password_nueva':'Nueva-Exoma-2026!'}).status_code,403)
        self.assertEqual(self.post('cambiar-contrasena',{'password_actual':'Segura-Exoma-2026!','password_nueva':'Nueva-Exoma-2026!'}).status_code,200)
        self.assertEqual(self.client.get('/api/usuarios/me').status_code,200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.debe_cambiar_contrasena)
        self.assertTrue(self.user.check_password('Nueva-Exoma-2026!'))

    def test_roles(self):
        requiere_rol(self.user,MEDICO_TRATANTE)
        for actor in [None,AnonymousUser(),self.user]:
            with self.assertRaises(PermisoDenegado):
                requiere_rol(actor,'Transportista')


    def test_csrf_token_endpoint_sets_cookie(self):
        response = self.client.get('/api/usuarios/csrf-token')
        self.assertEqual(response.status_code, 200)
        self.assertIn('csrftoken', self.client.cookies)
        self.assertTrue(self.client.cookies['csrftoken'].value)

    def test_esc05_bloquea_api_hasta_cambiar_contrasena(self):
        self.user.debe_cambiar_contrasena = True
        self.user.save()
        self.assertEqual(self.login().status_code, 200)
        response = self.client.get('/api/operacion-no-permitida')
        self.assertEqual(response.status_code, 403)
        self.assertIn('detail', response.json())
        self.assertEqual(self.client.get('/api/usuarios/me').status_code, 200)


class SemillasTests(TestCase):
    def test_idempotencia_y_catalogos(self):
        with TemporaryDirectory() as carpeta:
            archivo=Path(carpeta)/'catalogos.json'
            archivo.write_text(json.dumps({'especialidades':[{'nombre':'Del equipo'}],
                                          'provincias':[{'nombre':'Provincia de prueba'}]}),encoding='utf-8')
            for _ in range(2):
                call_command('cargar_datos_iniciales',catalogos=archivo,stdout=StringIO())
        self.assertEqual(Rol.objects.count(),6)
        self.assertEqual(Patologia.objects.count(),5)
        self.assertEqual(Especialidad.objects.count(),1)
        self.assertEqual(Provincia.objects.count(),1)

    def test_archivo_invalido_no_escribe(self):
        with TemporaryDirectory() as carpeta:
            archivo=Path(carpeta)/'catalogos.json'
            archivo.write_text('{"especialidades":[{"nombre":""}],"provincias":[]}',encoding='utf-8')
            with self.assertRaises(CommandError):
                call_command('cargar_datos_iniciales',catalogos=archivo)
        self.assertEqual(Rol.objects.count(),0)
