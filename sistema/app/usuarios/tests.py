import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
from django.test import TestCase, Client
from django.core.management import call_command
from django.core.management.base import CommandError
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from config.factories import usuario
from config.errores import PermisoDenegado
from .services import requiere_rol, registrar_medico, listar_especialidades, obtener_perfil_paciente, actualizar_perfil_paciente
from .roles import MEDICO_TRATANTE, PACIENTE
from .models import Rol, Especialidad, Usuario, Persona, Declara
from pacientes.models import Paciente
from estudios.models import Patologia, Estudio
from extracciones.models import Provincia
from gestion_economica.models import ObraSocial


class UsuariosTests(TestCase):
    def setUp(self):
        # Cargar roles y catálogos base para tests
        from django.core.management import call_command
        from io import StringIO
        call_command('cargar_datos_iniciales', stdout=StringIO())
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

    # --- Feature 1: Autoregistro Médico (ESC-01) ---

    def test_especialidades_list_publico(self):
        """GET /api/usuarios/especialidades público devuelve lista ordenada."""
        # Crear especialidades de prueba
        Especialidad.objects.create(nombre="Genética clínica")
        Especialidad.objects.create(nombre="Pediatría")
        Especialidad.objects.create(nombre="Neurología")

        response = self.client.get('/api/usuarios/especialidades')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 3)
        # Verificar orden alfabético
        self.assertEqual(data[0]['nombre'], 'Genética clínica')
        self.assertEqual(data[1]['nombre'], 'Neurología')
        self.assertEqual(data[2]['nombre'], 'Pediatría')
        # Verificar estructura
        for esp in data:
            self.assertIn('id_especialidad', esp)
            self.assertIn('nombre', esp)

    def test_esc01_registro_medico_exitoso(self):
        """POST /api/usuarios/registro/medico crea médico con especialidades y debe_cambiar_contrasena=False."""
        # Obtener CSRF token
        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value

        # Obtener IDs de especialidades existentes
        esp1 = Especialidad.objects.create(nombre="Genética clínica")
        esp2 = Especialidad.objects.create(nombre="Pediatría")

        payload = {
            "matricula": "MAT99999",
            "especialidades": [esp1.id_especialidad, esp2.id_especialidad],
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1122334455",
            "email": "juan.perez@test.com",
            "login": "juanperez",
            "password": "Segura-Exoma-2026!",
        }

        response = self.client.post(
            '/api/usuarios/registro/medico',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(data['login'], 'juanperez')
        self.assertEqual(data['rol'], 'medico')
        self.assertEqual(data['rol_nombre'], 'Médico tratante')
        self.assertFalse(data['debe_cambiar_contrasena'])
        self.assertEqual(data['email'], 'juan.perez@test.com')
        self.assertEqual(data['nombre_completo'], 'Juan Pérez')

        # Verificar en BD
        usuario = Usuario.objects.get(login='juanperez')
        self.assertEqual(usuario.matricula, 'MAT99999')
        self.assertFalse(usuario.debe_cambiar_contrasena)
        self.assertEqual(usuario.id_rol.nombre, 'Médico tratante')
        self.assertEqual(usuario.id_persona.nombre, 'Juan')
        self.assertEqual(usuario.id_persona.apellido, 'Pérez')
        self.assertEqual(usuario.id_persona.correo, 'juan.perez@test.com')
        self.assertEqual(usuario.id_persona.telefono, '1122334455')

        # Verificar especialidades asociadas
        declara = Declara.objects.filter(id_usuario=usuario).values_list('id_especialidad', flat=True)
        self.assertEqual(set(declara), {esp1.id_especialidad, esp2.id_especialidad})

    def test_esc01_registro_medico_login_duplicado(self):
        """POST /api/usuarios/registro/medico falla 422 si login ya existe."""
        # Crear usuario existente con login 'medico_test'
        rol_medico = Rol.objects.get(nombre="Médico tratante")
        persona_existente = Persona.objects.create(
            dni="11111111", nombre="Existente", apellido="Médico", correo="existente@test.com"
        )
        Usuario.objects.create_user(
            login="medico_test", password="pass1234",
            id_rol=rol_medico, id_persona=persona_existente, matricula="MAT00000"
        )

        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value

        esp = Especialidad.objects.create(nombre="Genética clínica")

        payload = {
            "matricula": "MAT11111",
            "especialidades": [esp.id_especialidad],
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1122334455",
            "email": "juan1@test.com",
            "login": "medico_test",  # Login ya existe
            "password": "Segura-Exoma-2026!",
        }

        response = self.client.post(
            '/api/usuarios/registro/medico',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn('detail', response.json())
        detail = response.json()['detail']
        if isinstance(detail, list):
            detail = ' '.join(detail)
        self.assertIn('login', detail.lower())

    def test_esc01_registro_medico_email_duplicado(self):
        """POST /api/usuarios/registro/medico falla 422 si email ya existe."""
        # Crear persona existente con email 'medico_test@test.com'
        rol_medico = Rol.objects.get(nombre="Médico tratante")
        persona_existente = Persona.objects.create(
            dni="22222222", nombre="Existente", apellido="Médico", correo="medico_test@test.com"
        )
        Usuario.objects.create_user(
            login="otro_login", password="pass1234",
            id_rol=rol_medico, id_persona=persona_existente, matricula="MAT00001"
        )

        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value

        esp = Especialidad.objects.create(nombre="Genética clínica")

        payload = {
            "matricula": "MAT22222",
            "especialidades": [esp.id_especialidad],
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1122334455",
            "email": "medico_test@test.com",  # Email ya existe
            "login": "nuevomedico",
            "password": "Segura-Exoma-2026!",
        }

        response = self.client.post(
            '/api/usuarios/registro/medico',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn('detail', response.json())
        detail = response.json()['detail']
        if isinstance(detail, list):
            detail = ' '.join(detail)
        self.assertIn('email', detail.lower())

    def test_esc01_registro_medico_especialidad_inexistente(self):
        """POST /api/usuarios/registro/medico falla 422 si especialidad no existe."""
        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value

        payload = {
            "matricula": "MAT33333",
            "especialidades": [99999],  # ID inexistente
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1122334455",
            "email": "juan3@test.com",
            "login": "juanperez3",
            "password": "Segura-Exoma-2026!",
        }

        response = self.client.post(
            '/api/usuarios/registro/medico',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn('detail', response.json())
        detail = response.json()['detail']
        if isinstance(detail, list):
            detail = ' '.join(detail)
        self.assertIn('especialidad', detail.lower())

    def test_esc01_registro_medico_sin_especialidades(self):
        """POST /api/usuarios/registro/medico falla 422 si no envía especialidades."""
        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value

        payload = {
            "matricula": "MAT44444",
            "especialidades": [],
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1122334455",
            "email": "juan4@test.com",
            "login": "juanperez4",
            "password": "Segura-Exoma-2026!",
        }

        response = self.client.post(
            '/api/usuarios/registro/medico',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn('detail', response.json())
        detail = response.json()['detail']
        if isinstance(detail, list):
            detail = ' '.join(detail)
        self.assertIn('especialidad', detail.lower())

    def test_esc01_registro_medico_validacion_422_campos_requeridos(self):
        """POST /api/usuarios/registro/medico falla 422 con campos requeridos faltantes."""
        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value

        payload = {
            "matricula": "MAT55555",
            # Falta especialidades, nombre, apellido, telefono, email, login, password
        }

        response = self.client.post(
            '/api/usuarios/registro/medico',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn('detail', response.json())

    def test_esc01_registro_medico_csrf_requerido(self):
        """POST /api/usuarios/registro/medico requiere CSRF (403 sin token)."""
        esp = Especialidad.objects.create(nombre="Genética clínica")

        payload = {
            "matricula": "MAT66666",
            "especialidades": [esp.id_especialidad],
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1122334455",
            "email": "juan6@test.com",
            "login": "juanperez6",
            "password": "Segura-Exoma-2026!",
        }

        # Sin obtener CSRF token
        response = self.client.post(
            '/api/usuarios/registro/medico',
            json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn('CSRF', response.json()['detail'])

    # --- Feature 2: Perfil de Paciente (Paciente_Perfil) ---

    def setUpPerfilPaciente(self):
        """Configura un usuario paciente con Persona y Paciente para tests de perfil."""
        rol_paciente = Rol.objects.get(nombre=PACIENTE)
        persona = Persona.objects.create(
            dni="99999999",
            nombre="Paciente",
            apellido="TestPerfil",
            correo="paciente_perfil@test.com",
            telefono="1199999999",
        )
        user = Usuario.objects.create_user(
            login="paciente_perfil",
            password="paciente1234",
            id_rol=rol_paciente,
            id_persona=persona,
            debe_cambiar_contrasena=False,
        )
        Paciente.objects.create(
            id_usuario=user,
            fecha_nacimiento=date(1990, 5, 15),
            resumen_historia_clinica="Historia de prueba",
            tipo_sospecha="Clínica",
        )
        return user

    def login_paciente(self, login='paciente_perfil', password='paciente1234'):
        """Helper para login de paciente y obtener CSRF token fresco post-login."""
        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value
        response = self.client.post(
            '/api/usuarios/login',
            json.dumps({'login': login, 'password': password}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 200)
        # Django rota CSRF en login: obtener token fresco
        self.client.get('/api/usuarios/csrf-token')
        return self.client.cookies['csrftoken'].value

    def test_perfil_paciente_get_exitoso(self):
        """GET /api/usuarios/perfil devuelve datos del paciente (solo lectura + contacto)."""
        user = self.setUpPerfilPaciente()
        csrf = self.login_paciente()

        response = self.client.get('/api/usuarios/perfil', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        
        # Verificar estructura completa
        self.assertEqual(data['dni'], '99999999')
        self.assertEqual(data['nombre'], 'Paciente')
        self.assertEqual(data['apellido'], 'TestPerfil')
        self.assertEqual(data['fecha_nacimiento'], '1990-05-15')
        self.assertEqual(data['telefono'], '1199999999')
        self.assertEqual(data['email'], 'paciente_perfil@test.com')
        # obra_social puede ser None si no hay estudios
        self.assertIn('obra_social', data)

    def test_perfil_paciente_get_con_obra_social(self):
        """GET /api/usuarios/perfil incluye obra_social del estudio más reciente."""
        user = self.setUpPerfilPaciente()
        paciente = Paciente.objects.get(id_usuario=user)
        obra_social = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=100)
        Estudio.objects.create(
            id_usuario=user,
            id_paciente=paciente,
            estado='Creado',
            modalidad_economica='Obra Social',
            id_obra_social=obra_social,
        )
        csrf = self.login_paciente()

        response = self.client.get('/api/usuarios/perfil', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['obra_social'], 'OSDE')

    def test_perfil_paciente_patch_actualiza_telefono_y_email(self):
        """PATCH /api/usuarios/perfil actualiza teléfono y email correctamente."""
        user = self.setUpPerfilPaciente()
        csrf = self.login_paciente()

        payload = {
            "telefono": "1188888888",
            "email": "nuevo_email@test.com",
        }
        response = self.client.patch(
            '/api/usuarios/perfil',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(data['telefono'], '1188888888')
        self.assertEqual(data['email'], 'nuevo_email@test.com')
        # Verificar que datos de solo lectura no cambiaron
        self.assertEqual(data['dni'], '99999999')
        self.assertEqual(data['nombre'], 'Paciente')
        self.assertEqual(data['apellido'], 'TestPerfil')
        self.assertEqual(data['fecha_nacimiento'], '1990-05-15')

        # Verificar persistencia en BD
        user.refresh_from_db()
        self.assertEqual(user.id_persona.telefono, '1188888888')
        self.assertEqual(user.id_persona.correo, 'nuevo_email@test.com')

    def test_perfil_paciente_patch_actualiza_solo_telefono(self):
        """PATCH /api/usuarios/perfil permite actualizar solo teléfono."""
        user = self.setUpPerfilPaciente()
        csrf = self.login_paciente()

        payload = {"telefono": "1177777777"}
        response = self.client.patch(
            '/api/usuarios/perfil',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['telefono'], '1177777777')
        self.assertEqual(data['email'], 'paciente_perfil@test.com')  # Sin cambios

    def test_perfil_paciente_patch_actualiza_solo_email(self):
        """PATCH /api/usuarios/perfil permite actualizar solo email."""
        user = self.setUpPerfilPaciente()
        csrf = self.login_paciente()

        payload = {"email": "otro_email@test.com"}
        response = self.client.patch(
            '/api/usuarios/perfil',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['email'], 'otro_email@test.com')
        self.assertEqual(data['telefono'], '1199999999')  # Sin cambios

    def test_perfil_paciente_patch_email_duplicado_falla_422(self):
        """PATCH /api/usuarios/perfil falla 422 si email ya está en uso por otro usuario."""
        # Crear otro usuario con email 'ocupado@test.com'
        rol_paciente = Rol.objects.get(nombre=PACIENTE)
        persona_otro = Persona.objects.create(
            dni="88888888", nombre="Otro", apellido="Usuario", correo="ocupado@test.com"
        )
        Usuario.objects.create_user(
            login="otro_usuario", password="pass1234",
            id_rol=rol_paciente, id_persona=persona_otro
        )

        user = self.setUpPerfilPaciente()
        csrf = self.login_paciente()

        payload = {"email": "ocupado@test.com"}
        response = self.client.patch(
            '/api/usuarios/perfil',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 422)
        detail = response.json()['detail']
        if isinstance(detail, list):
            detail = ' '.join(detail)
        self.assertIn('email', detail.lower())

    def test_perfil_paciente_patch_email_invalido_falla_422(self):
        """PATCH /api/usuarios/perfil falla 422 con email de formato inválido."""
        user = self.setUpPerfilPaciente()
        csrf = self.login_paciente()

        payload = {"email": "no-es-un-email"}
        response = self.client.patch(
            '/api/usuarios/perfil',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 422)
        detail = response.json()['detail']
        if isinstance(detail, list):
            detail = ' '.join(detail)
        self.assertIn('email', detail.lower())

    def test_perfil_paciente_get_sin_sesion_falla_401(self):
        """GET /api/usuarios/perfil sin autenticación devuelve 401."""
        # GET no requiere CSRF, así que 401 por auth
        response = self.client.get('/api/usuarios/perfil')
        self.assertEqual(response.status_code, 401)

    def test_perfil_paciente_patch_sin_sesion_falla_403(self):
        """PATCH /api/usuarios/perfil sin autenticación devuelve 403 (CSRF middleware antes que auth)."""
        # Con enforce_csrf_checks=True, CSRF middleware rechaza antes que auth
        payload = {"telefono": "1188888888"}
        response = self.client.patch(
            '/api/usuarios/perfil',
            json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)

    def test_perfil_paciente_get_desde_medico_falla_403(self):
        """GET /api/usuarios/perfil desde rol médico devuelve 403."""
        # Usar usuario médico del setUp (rol MEDICO_TRATANTE)
        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value
        self.client.post(
            '/api/usuarios/login',
            json.dumps({'login': 'ana', 'password': 'Segura-Exoma-2026!'}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        
        response = self.client.get('/api/usuarios/perfil', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 403)
        detail = response.json()['detail']
        if isinstance(detail, list):
            detail = ' '.join(detail)
        self.assertIn('paciente', detail.lower())

    def test_perfil_paciente_patch_desde_medico_falla_403(self):
        """PATCH /api/usuarios/perfil desde rol médico devuelve 403."""
        # Login y obtener CSRF token fresco (Django rota CSRF en login)
        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value
        self.client.post(
            '/api/usuarios/login',
            json.dumps({'login': 'ana', 'password': 'Segura-Exoma-2026!'}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        # Obtener nuevo CSRF token después de login
        self.client.get('/api/usuarios/csrf-token')
        csrf = self.client.cookies['csrftoken'].value
        
        payload = {"telefono": "1188888888"}
        response = self.client.patch(
            '/api/usuarios/perfil',
            json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 403)
        detail = response.json()['detail']
        if isinstance(detail, list):
            detail = ' '.join(detail)
        self.assertIn('paciente', detail.lower())

    def test_perfil_paciente_patch_csrf_requerido(self):
        """PATCH /api/usuarios/perfil requiere CSRF (403 sin token)."""
        user = self.setUpPerfilPaciente()
        self.login_paciente()  # Hace login pero no usamos el csrf de acá
        
        # Hacer request sin CSRF header
        payload = {"telefono": "1188888888"}
        response = self.client.patch(
            '/api/usuarios/perfil',
            json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn('CSRF', response.json()['detail'])

    # --- Correcciones post-review (2026-11-21) ---

    def _payload_medico(self, **cambios):
        esp, _ = Especialidad.objects.get_or_create(nombre="Genética clínica")
        payload = {
            "matricula": "MAT55555",
            "especialidades": [esp.id_especialidad],
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1122334455",
            "email": "juan.review@test.com",
            "login": "juanreview",
            "password": "Segura-Exoma-2026!",
        }
        payload.update(cambios)
        return payload

    def _registrar(self, payload):
        return self.client.post('/api/usuarios/registro/medico', json.dumps(payload),
                                content_type='application/json', HTTP_X_CSRFTOKEN=self.token())

    def _detalle(self, response):
        detail = response.json()['detail']
        return ' '.join(detail) if isinstance(detail, list) else detail

    def test_esc01_registro_inicia_sesion(self):
        """Tras registrarse, el Médico queda con sesión: /me responde 200 con su usuario."""
        response = self._registrar(self._payload_medico())
        self.assertEqual(response.status_code, 201, response.content)
        me = self.client.get('/api/usuarios/me')
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()['login'], 'juanreview')

    def test_esc01_registro_rechaza_contrasena_debil(self):
        response = self._registrar(self._payload_medico(password="1"))
        self.assertEqual(response.status_code, 422)
        self.assertFalse(Usuario.objects.filter(login='juanreview').exists())
        self.assertFalse(Persona.objects.filter(correo='juan.review@test.com').exists())

    def test_esc01_registro_detalle_es_texto_con_motivo(self):
        """El 422 de dominio devuelve `detail` como texto, para que la SPA muestre el motivo."""
        Persona.objects.create(nombre="Ana", apellido="Previa", correo="juan.review@test.com")
        response = self._registrar(self._payload_medico())
        self.assertEqual(response.status_code, 422)
        detail = response.json()['detail']
        self.assertIsInstance(detail, str)
        self.assertIn('email', detail.lower())

    def test_esc01_registro_telefono_demasiado_largo_422(self):
        response = self._registrar(self._payload_medico(telefono="1" * 31))
        self.assertEqual(response.status_code, 422)
        self.assertFalse(Usuario.objects.filter(login='juanreview').exists())

    def test_esc01_registro_telefono_en_blanco_422(self):
        """Criterio técnico: el teléfono es obligatorio también en el backend (no solo en la UI)."""
        response = self._registrar(self._payload_medico(telefono="   "))
        self.assertEqual(response.status_code, 422)
        self.assertIn('teléfono', self._detalle(response).lower())
        self.assertFalse(Usuario.objects.filter(login='juanreview').exists())

    def test_esc01_registro_duplicado_no_revela_cual_existe(self):
        """Login y email duplicados devuelven el mismo mensaje (mitiga enumeración de cuentas)."""
        Persona.objects.create(nombre="Ana", apellido="Previa", correo="juan.review@test.com")
        r_email = self._registrar(self._payload_medico())
        usuario('juanreview')
        r_login = self._registrar(self._payload_medico(email="otro@test.com"))
        self.assertEqual(r_email.status_code, 422)
        self.assertEqual(r_login.status_code, 422)
        self.assertEqual(self._detalle(r_email), self._detalle(r_login))

    def test_esc01_registro_rechaza_email_invalido(self):
        response = self._registrar(self._payload_medico(email="x"))
        self.assertEqual(response.status_code, 422)
        self.assertIn('email', self._detalle(response).lower())
        self.assertFalse(Usuario.objects.filter(login='juanreview').exists())

    def test_esc01_registro_email_duplicado_sin_distinguir_mayusculas(self):
        Persona.objects.create(nombre="Ana", apellido="Previa", correo="ana@mail.com")
        response = self._registrar(self._payload_medico(email="Ana@Mail.com"))
        self.assertEqual(response.status_code, 422)
        self.assertIn('email', self._detalle(response).lower())

    def test_esc01_registro_normaliza_email(self):
        response = self._registrar(self._payload_medico(email="  Juan.Review@Test.com "))
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Usuario.objects.get(login='juanreview').id_persona.correo, 'juan.review@test.com')

    def test_esc01_registro_especialidades_repetidas(self):
        esp, _ = Especialidad.objects.get_or_create(nombre="Genética clínica")
        response = self._registrar(self._payload_medico(especialidades=[esp.id_especialidad, esp.id_especialidad]))
        self.assertEqual(response.status_code, 201, response.content)
        usuario = Usuario.objects.get(login='juanreview')
        self.assertEqual(Declara.objects.filter(id_usuario=usuario).count(), 1)

    def test_esc01_registro_integrity_error_devuelve_422_y_revierte(self):
        """Carrera simulada: el login se ocupa entre la validación previa y la creación."""
        from unittest import mock
        from django.db import IntegrityError
        with mock.patch.object(Usuario.objects, 'create_user', side_effect=IntegrityError('duplicate key')):
            response = self._registrar(self._payload_medico())
        self.assertEqual(response.status_code, 422)
        self.assertNotIn('transaction', self._detalle(response).lower())
        self.assertFalse(Persona.objects.filter(correo='juan.review@test.com').exists())

    def test_perfil_get_paciente_sin_registro_paciente_devuelve_422(self):
        """Usuario con rol Paciente sin fila Paciente: 422 controlado, no 500."""
        rol_paciente = Rol.objects.get(nombre=PACIENTE)
        persona = Persona.objects.create(nombre="Sin", apellido="Paciente", correo="sinpac@test.com")
        Usuario.objects.create_user(login="sinpac", password="paciente1234", id_rol=rol_paciente,
                                    id_persona=persona, debe_cambiar_contrasena=False)
        csrf = self.login_paciente('sinpac', 'paciente1234')
        response = self.client.get('/api/usuarios/perfil', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 422)

    def test_perfil_patch_vaciar_telefono(self):
        self.setUpPerfilPaciente()
        csrf = self.login_paciente()
        response = self.client.patch('/api/usuarios/perfil', json.dumps({"telefono": ""}),
                                     content_type='application/json', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()['telefono'])

    def test_perfil_patch_vaciar_email_falla_422(self):
        self.setUpPerfilPaciente()
        csrf = self.login_paciente()
        response = self.client.patch('/api/usuarios/perfil', json.dumps({"email": "  "}),
                                     content_type='application/json', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(Persona.objects.get(dni="99999999").correo, 'paciente_perfil@test.com')

    def test_perfil_patch_email_duplicado_sin_distinguir_mayusculas(self):
        self.setUpPerfilPaciente()
        Persona.objects.create(nombre="Otra", apellido="Persona", correo="otra@mail.com")
        csrf = self.login_paciente()
        response = self.client.patch('/api/usuarios/perfil', json.dumps({"email": "OTRA@mail.com"}),
                                     content_type='application/json', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 422)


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
