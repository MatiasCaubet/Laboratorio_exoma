import json
import os
from io import StringIO
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date, timedelta
from unittest.mock import patch
from django.test import TestCase, Client, override_settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.utils import timezone
from config.factories import usuario
from config.errores import PermisoDenegado, ErrorDeDominio
from .services import requiere_rol, registrar_medico, listar_especialidades, obtener_perfil_paciente, actualizar_perfil_paciente, crear_intento_2fa, validar_codigo_2fa, reenviar_codigo_2fa, registrar_dispositivo_confianza, dispositivo_reconocido, renovar_fecha_ultimo_uso, borrar_dispositivos_confianza, _hash_token, _generar_token_dispositivo, _calcular_hmac_codigo, _contar_codigos_ultima_hora, CodigoError2FA
from .roles import MEDICO_TRATANTE, PACIENTE
from .models import Rol, Especialidad, Usuario, Persona, Declara, DispositivoConfianza, Intento2FA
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
        Persona.objects.filter(pk=self.user.id_persona_id).update(correo=None)
        self.user.refresh_from_db()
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


    def test_no_se_puede_crear_usuario_sin_correo_en_persona(self):
        """No se puede crear un Usuario si su Persona no tiene correo (ValidationError)."""
        p = Persona.objects.create(nombre="Sin", apellido="Correo", correo=None)
        with self.assertRaises(ValidationError):
            Usuario.objects.create_user(
                login="usuario_sin_correo",
                password="pass1234",
                id_rol=Rol.objects.get(nombre=PACIENTE),
                id_persona=p,
            )

    def test_no_se_puede_vaciar_correo_de_persona_con_usuario(self):
        """No se puede vaciar el correo de una Persona con Usuario."""
        p = Persona.objects.create(nombre="Con", apellido="Correo", correo="con.correo@test.com")
        Usuario.objects.create_user(
            login="user_con_correo", password="pass1234",
            id_rol=Rol.objects.get(nombre=PACIENTE), id_persona=p,
        )
        p.correo = None
        with self.assertRaises(ValidationError):
            p.save()

    def test_persona_sin_usuario_puede_crearse_sin_correo(self):
        """Una Persona sin Usuario se crea sin correo."""
        p = Persona.objects.create(nombre="Sin", apellido="Correo", correo=None)
        self.assertIsNone(p.correo)
        self.assertIsNotNone(p.id_persona)
        self.assertFalse(Usuario.objects.filter(id_persona=p).exists())

    def test_usuario_sin_correo_puede_actualizar_telefono_perfil(self):
        """Usuario viejo sin correo edita teléfono por PATCH /perfil (200)."""
        self.setUpPerfilPaciente()
        Persona.objects.filter(dni="99999999").update(correo=None)
        csrf = self.login_paciente()
        response = self.client.patch('/api/usuarios/perfil',
                                     json.dumps({'telefono': '1122334455'}),
                                     content_type='application/json',
                                     HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 200)

    def test_check_usuarios_sin_correo_command_error_si_hay_sin_correo(self):
        """Comando lanza CommandError si hay usuarios sin correo (vaciados con update)."""
        p = Persona.objects.create(nombre="Con", apellido="Correo", correo="con.correo@test.com")
        Usuario.objects.create_user(
            login="user_con_correo", password="pass1234",
            id_rol=Rol.objects.get(nombre=PACIENTE), id_persona=p,
        )
        Persona.objects.filter(pk=p.pk).update(correo=None)

        out = StringIO()
        with self.assertRaises(CommandError):
            call_command('check_usuarios_sin_correo', stdout=out)

    def test_check_usuarios_sin_correo_salida_vacia_si_no_hay(self):
        """Comando salida vacía si no hay usuarios sin correo."""
        p = Persona.objects.create(nombre="Con", apellido="Correo", correo="con.correo@test.com")
        Usuario.objects.create_user(
            login="user_con_correo", password="pass1234",
            id_rol=Rol.objects.get(nombre=PACIENTE), id_persona=p,
        )

        out = StringIO()
        call_command('check_usuarios_sin_correo', stdout=out)
        self.assertEqual(out.getvalue(), "")

    # --- Cambio de contraseña y dispositivos de confianza (ESC-05) ---

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_cambiar_contrasena_primer_cambio_registra_dispositivo(self):
        """Primer cambio de contraseña: registra el dispositivo de confianza."""
        self.user.debe_cambiar_contrasena = True
        self.user.save()
        self.client.force_login(self.user)
        token = _generar_token_dispositivo()
        self.client.cookies['dispositivo_token'] = token

        response = self.post('cambiar-contrasena', {
            'password_actual': 'Segura-Exoma-2026!',
            'password_nueva': 'Nueva-Exoma-2026!',
        })
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.debe_cambiar_contrasena)
        token_hash = _hash_token(token)
        self.assertTrue(DispositivoConfianza.objects.filter(
            id_usuario=self.user, token_hash=token_hash, activo=True
        ).exists())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_cambiar_contrasena_posterior_borra_dispositivos(self):
        """Cambio posterior de contraseña: borra los dispositivos de confianza."""
        self.user.debe_cambiar_contrasena = False
        self.user.save()
        self.client.force_login(self.user)
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        registrar_dispositivo_confianza(self.user, token_hash)
        self.client.cookies['dispositivo_token'] = token

        response = self.post('cambiar-contrasena', {
            'password_actual': 'Segura-Exoma-2026!',
            'password_nueva': 'Nueva-Exoma-2026!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(DispositivoConfianza.objects.filter(
            id_usuario=self.user, token_hash=token_hash, activo=True
        ).exists())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=False)
    def test_cambiar_contrasena_2fa_deshabilitado_no_toca_dispositivos(self):
        """2FA deshabilitado: no se toca ningún dispositivo de confianza."""
        self.user.debe_cambiar_contrasena = True
        self.user.save()
        self.client.force_login(self.user)
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        registrar_dispositivo_confianza(self.user, token_hash)
        self.client.cookies['dispositivo_token'] = token

        response = self.post('cambiar-contrasena', {
            'password_actual': 'Segura-Exoma-2026!',
            'password_nueva': 'Nueva-Exoma-2026!',
        })
        self.assertEqual(response.status_code, 200)
        # El dispositivo preexistente sigue activo: no se registró de nuevo ni se borró.
        self.assertTrue(DispositivoConfianza.objects.filter(
            id_usuario=self.user, token_hash=token_hash, activo=True
        ).exists())


class SemillasTests(TestCase):
    def test_idempotencia_y_catalogos(self):
        with TemporaryDirectory() as carpeta:
            archivo=Path(carpeta)/'catalogos.json'
            archivo.write_text(json.dumps({'especialidades':[{'nombre':'Del equipo'}],
                                          'provincias':[{'nombre':'Provincia de prueba'}]}),encoding='utf-8')
            for _ in range(2):
                call_command('cargar_datos_iniciales',catalogos=archivo,stdout=StringIO())
        self.assertEqual(Rol.objects.count(),7)   # D-22 (seis roles) + Director/a del laboratorio (D-41)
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


# ==============================================================================
# Tests de Segundo Factor (2FA) — t-3-12-5
# ==============================================================================

class SegundoFactorTests(TestCase):
    """Tests unitarios de servicios 2FA (no endpoints HTTP)."""

    def setUp(self):
        from django.core.management import call_command
        from io import StringIO
        call_command('cargar_datos_iniciales', stdout=StringIO())
        self.rol_paciente = Rol.objects.get(nombre=PACIENTE)
        self.persona = Persona.objects.create(
            dni="99999999",
            nombre="Paciente",
            apellido="Test2FA",
            correo="paciente_2fa@test.com",
            telefono="1199999999",
        )
        self.usuario = Usuario.objects.create_user(
            login="paciente_2fa",
            password="paciente1234",
            id_rol=self.rol_paciente,
            id_persona=self.persona,
            debe_cambiar_contrasena=False,
        )

    def _crear_token_y_hash(self):
        token = _generar_token_dispositivo()
        return token, _hash_token(token)

    def test_generar_token_y_hash(self):
        """Token y hash se generan correctamente."""
        token, token_hash = self._crear_token_y_hash()
        self.assertIsInstance(token, str)
        self.assertEqual(len(token_hash), 64)  # SHA-256 hex
        self.assertNotEqual(token, token_hash)

    def test_crear_intento_2fa_retorna_codigo(self):
        """crear_intento_2fa retorna (Intento2FA, codigo_en_claro)."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        self.assertIsInstance(intento, Intento2FA)
        self.assertEqual(intento.id_usuario, self.usuario)
        self.assertEqual(intento.token_hash, token_hash)
        self.assertEqual(len(codigo), 6)
        self.assertTrue(codigo.isdigit())
        self.assertFalse(intento.usado)
        self.assertFalse(intento.envio_fallido)
        self.assertEqual(intento.intentos_validacion, 0)
        self.assertEqual(intento.reenvios, 0)

    def test_crear_intento_2fa_marca_anteriores_usados(self):
        """Intentos previos del mismo (usuario, token_hash) se marcan usados."""
        token, token_hash = self._crear_token_y_hash()
        intento1, _ = crear_intento_2fa(self.usuario, token_hash)
        intento2, _ = crear_intento_2fa(self.usuario, token_hash)
        intento1.refresh_from_db()
        self.assertTrue(intento1.usado)
        self.assertFalse(intento2.usado)

    def test_validar_codigo_2fa_exitoso(self):
        """validar_codigo_2fa con código correcto marca usado y retorna éxito."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        ok, codigo_error, msg, intento_val = validar_codigo_2fa(self.usuario, token_hash, codigo)
        self.assertTrue(ok)
        self.assertIsNone(codigo_error)
        self.assertIsNone(msg)
        self.assertEqual(intento_val.pk, intento.pk)
        self.assertTrue(intento_val.usado)

    def test_validar_codigo_2fa_invalido(self):
        """validar_codigo_2fa con código incorrecto incrementa intentos."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        ok, codigo_error, msg, intento_val = validar_codigo_2fa(self.usuario, token_hash, "000000")
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.CODIGO_INVALIDO)
        self.assertEqual(msg, "Código inválido")
        intento.refresh_from_db()
        self.assertEqual(intento.intentos_validacion, 1)
        self.assertFalse(intento.usado)

    def test_validar_codigo_2fa_bloqueo_quinto_error(self):
        """5to error (intentos llega a 5) setea bloqueado_hasta."""
        token, token_hash = self._crear_token_y_hash()
        intento, _ = crear_intento_2fa(self.usuario, token_hash)
        for _ in range(5):
            ok, codigo_error, msg, _ = validar_codigo_2fa(self.usuario, token_hash, "000000")
        # 5to error = bloqueo
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.INTENTOS_AGOTADOS)
        self.assertEqual(msg, "Intentos agotados")
        intento.refresh_from_db()
        self.assertIsNotNone(intento.bloqueado_hasta)

    def test_validar_codigo_2fa_bloqueo_despues_codigo_correcto(self):
        """Tras bloqueo por 5 errores, un código correcto devuelve BLOQUEO_TEMPORAL."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        # 5 intentos fallidos -> bloqueo (INTENTOS_AGOTADOS + bloqueado_hasta)
        for _ in range(5):
            ok, codigo_error, msg, _ = validar_codigo_2fa(self.usuario, token_hash, "000000")
            self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.INTENTOS_AGOTADOS)
        intento.refresh_from_db()
        self.assertIsNotNone(intento.bloqueado_hasta)
        # Código correcto tras bloqueo: BLOQUEO_TEMPORAL (sin validar HMAC)
        ok, codigo_error, msg, intento_val = validar_codigo_2fa(self.usuario, token_hash, codigo)
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.BLOQUEO_TEMPORAL)
        self.assertIn("bloqueado", msg.lower())

    def test_validar_codigo_2fa_vencido(self):
        """Intento vencido retorna mensaje para volver a iniciar sesión."""
        from django.utils import timezone
        from datetime import timedelta
        token, token_hash = self._crear_token_y_hash()
        intento, _ = crear_intento_2fa(self.usuario, token_hash)
        # Simular expiración
        Intento2FA.objects.filter(pk=intento.pk).update(
            expiracion=timezone.now() - timedelta(minutes=1)
        )
        ok, codigo_error, msg, _ = validar_codigo_2fa(self.usuario, token_hash, "123456")
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.CODIGO_VENCIDO)
        self.assertIn("solicite reenvío", msg)

    def test_validar_codigo_2fa_sesion_inexistente(self):
        """Intento inexistente retorna mensaje de sesión inválida."""
        ok, codigo_error, msg, _ = validar_codigo_2fa(self.usuario, "hash_inexistente", "123456")
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.SESION_INVALIDA)
        self.assertIn("Vuelva a iniciar sesión", msg)

    @override_settings(SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=0)
    def test_reenviar_codigo_2fa_exitoso(self):
        """reenviar_codigo_2fa genera nuevo código e invalida anterior."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo1 = crear_intento_2fa(self.usuario, token_hash)
        ok, codigo_error, msg, intento_reenv, codigo2 = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertTrue(ok)
        self.assertIsNone(codigo_error)
        self.assertIsNone(msg)
        # Simular guardado tras envío exitoso (lo haría el endpoint)
        intento_reenv.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        intento_reenv.refresh_from_db()
        self.assertEqual(intento_reenv.pk, intento.pk)
        self.assertEqual(intento_reenv.reenvios, 1)
        self.assertNotEqual(codigo1, codigo2)
        self.assertEqual(len(codigo2), 6)

    @override_settings(SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=0)
    def test_reenviar_codigo_2fa_no_reinicia_intentos(self):
        """Reenvío NO reinicia intentos_validacion."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        # Un intento fallido
        validar_codigo_2fa(self.usuario, token_hash, "000000")
        intento.refresh_from_db()
        self.assertEqual(intento.intentos_validacion, 1)
        # Reenviar (el servicio retorna el mismo objeto intento modificado en memoria)
        ok, _, _, intento_obj, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertTrue(ok)
        # Simular guardado tras envío exitoso (usar el objeto retornado que tiene las modificaciones)
        intento_obj.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        intento.refresh_from_db()
        # intentos_validacion debe seguir en 1
        self.assertEqual(intento.intentos_validacion, 1)

    def test_registrar_dispositivo_confianza(self):
        """registrar_dispositivo_confianza crea/actualiza dispositivo."""
        token, token_hash = self._crear_token_y_hash()
        disp = registrar_dispositivo_confianza(self.usuario, token_hash)
        self.assertIsInstance(disp, DispositivoConfianza)
        self.assertTrue(disp.activo)
        self.assertIsNotNone(disp.fecha_ultimo_uso)
        # Segunda llamada actualiza
        disp2 = registrar_dispositivo_confianza(self.usuario, token_hash)
        self.assertEqual(disp.pk, disp2.pk)

    def test_dispositivo_reconocido(self):
        """dispositivo_reconocido detecta dispositivo dentro de vigencia."""
        token, token_hash = self._crear_token_y_hash()
        registrar_dispositivo_confianza(self.usuario, token_hash)
        self.assertTrue(dispositivo_reconocido(self.usuario, token_hash))
        # Hash distinto no reconocido
        self.assertFalse(dispositivo_reconocido(self.usuario, "otro_hash"))

    def test_renovar_fecha_ultimo_uso(self):
        """renovar_fecha_ultimo_uso actualiza vigencia deslizante."""
        token, token_hash = self._crear_token_y_hash()
        disp = registrar_dispositivo_confianza(self.usuario, token_hash)
        fecha_anterior = disp.fecha_ultimo_uso
        import time
        time.sleep(0.01)  # Pequeña pausa para diferencia de timestamp
        ok = renovar_fecha_ultimo_uso(self.usuario, token_hash)
        self.assertTrue(ok)
        disp.refresh_from_db()
        self.assertGreater(disp.fecha_ultimo_uso, fecha_anterior)

    def test_borrar_dispositivos_confianza(self):
        """borrar_dispositivos_confianza desactiva todos los dispositivos."""
        token1, hash1 = self._crear_token_y_hash()
        token2, hash2 = self._crear_token_y_hash()
        registrar_dispositivo_confianza(self.usuario, hash1)
        registrar_dispositivo_confianza(self.usuario, hash2)
        count = borrar_dispositivos_confianza(self.usuario)
        self.assertEqual(count, 2)
        self.assertFalse(dispositivo_reconocido(self.usuario, hash1))
        self.assertFalse(dispositivo_reconocido(self.usuario, hash2))

    # --- Tests adicionales solicitados ---

    def test_bloqueo_afecta_cualquier_fila_usuario(self):
        """Bloqueo en una fila afecta a crear_intento_2fa para el mismo usuario (cualquier token)."""
        token1, hash1 = self._crear_token_y_hash()
        token2, hash2 = self._crear_token_y_hash()
        # Crear intento con hash1 y agotar intentos para bloquear
        intento, _ = crear_intento_2fa(self.usuario, hash1)
        for _ in range(5):
            validar_codigo_2fa(self.usuario, hash1, "000000")
        # Ahora crear_intento_2fa con hash2 debe fallar por bloqueo global con Error2FA
        from usuarios.services import Error2FA
        with self.assertRaises(Error2FA) as cm:
            crear_intento_2fa(self.usuario, hash2)
        self.assertEqual(cm.exception.codigo_error, CodigoError2FA.BLOQUEO_TEMPORAL)
        self.assertIn("bloqueado", str(cm.exception).lower())

    def test_doble_uso_codigo(self):
        """Un código válido solo puede usarse una vez; segundo uso falla."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        # Primer uso: éxito
        ok, codigo_error, msg, intento_val = validar_codigo_2fa(self.usuario, token_hash, codigo)
        self.assertTrue(ok)
        # Segundo uso: falla (ya usado)
        ok, codigo_error, msg, _ = validar_codigo_2fa(self.usuario, token_hash, codigo)
        self.assertFalse(ok)
        self.assertIn("Vuelva a iniciar sesión", msg)

    def test_tope_hora_sin_contar_envio_fallido(self):
        """Tope por hora NO cuenta filas con envio_fallido=True.
        Primero crea fila fallida, luego 10 exitosas: el tope debe dispararse en la 11ª."""
        from django.utils import timezone
        from datetime import timedelta
        from usuarios.services import Error2FA
        # 1. Crear fila con envio_fallido=True (NO debe contar)
        Intento2FA.objects.create(
            id_usuario=self.usuario,
            token_hash=_hash_token(_generar_token_dispositivo()),
            codigo_hmac=_calcular_hmac_codigo("123456"),
            expiracion=timezone.now() + timedelta(minutes=15),
            envio_fallido=True,
        )
        # 2. Crear 10 intentos exitosos (tope=10)
        for i in range(10):
            token, token_hash = self._crear_token_y_hash()
            intento, _ = crear_intento_2fa(self.usuario, token_hash)
            intento.envio_fallido = False
            intento.save()
        # 3. 11º intento debe fallar por tope con Error2FA(TOPE_HORA)
        token, token_hash = self._crear_token_y_hash()
        with self.assertRaises(Error2FA) as cm:
            crear_intento_2fa(self.usuario, token_hash)
        self.assertEqual(cm.exception.codigo_error, CodigoError2FA.TOPE_HORA)
        self.assertIn("demasiados", str(cm.exception).lower())
        # 4. Verificar que el conteo excluye el fallido (total = 10, no 11)
        from usuarios.services import _contar_codigos_ultima_hora
        total = _contar_codigos_ultima_hora(self.usuario)
        self.assertEqual(total, 10, "La fila con envio_fallido=True no debe contar para el tope")

    def test_dispositivo_vencido_y_desactivado(self):
        """dispositivo_reconocido: False si fuera de vigencia o desactivado."""
        from django.utils import timezone
        from datetime import timedelta
        token, token_hash = self._crear_token_y_hash()
        disp = registrar_dispositivo_confianza(self.usuario, token_hash)
        # Dentro de vigencia: reconocido
        self.assertTrue(dispositivo_reconocido(self.usuario, token_hash))
        # Fuera de vigencia (simular fecha_ultimo_uso antigua)
        DispositivoConfianza.objects.filter(pk=disp.pk).update(
            fecha_ultimo_uso=timezone.now() - timedelta(days=31)
        )
        self.assertFalse(dispositivo_reconocido(self.usuario, token_hash))
        # Reactivar dentro de vigencia
        DispositivoConfianza.objects.filter(pk=disp.pk).update(
            fecha_ultimo_uso=timezone.now()
        )
        self.assertTrue(dispositivo_reconocido(self.usuario, token_hash))
        # Desactivado
        DispositivoConfianza.objects.filter(pk=disp.pk).update(activo=False)
        self.assertFalse(dispositivo_reconocido(self.usuario, token_hash))

    def test_quinto_intento_codigo_correcto_valida(self):
        """5to intento (intentos_validacion=4) con código correcto valida sin bloquear."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        # 4 intentos fallidos
        for _ in range(4):
            ok, codigo_error, msg, _ = validar_codigo_2fa(self.usuario, token_hash, "000000")
            self.assertFalse(ok)
        # 5to intento con código correcto: debe validar
        ok, codigo_error, msg, intento_val = validar_codigo_2fa(self.usuario, token_hash, codigo)
        self.assertTrue(ok, f"5to intento correcto debería validar, msg={msg}")
        self.assertIsNone(msg)
        self.assertTrue(intento_val.usado)

    # --- Tests nuevos solicitados ---

    def test_reenviar_intento_usado_devuelve_sesion_invalida(self):
        """Reenviar un intento ya usado devuelve SESION_INVALIDA."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        # Usar el código (marca usado=True)
        ok, _, _, _ = validar_codigo_2fa(self.usuario, token_hash, codigo)
        self.assertTrue(ok)
        # Intentar reenviar: debe fallar con SESION_INVALIDA
        ok, codigo_error, msg, _, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.SESION_INVALIDA)
        self.assertIn("inválida", msg)

    # --- Tests para ventana de reenvío 60 min (CODIGO_2FA_VENTANA_REENVIO_MIN) ---

    def test_reenviar_intento_creado_hace_20_min_se_reenvia_y_valida(self):
        """Intento creado hace 20 min (dentro de ventana 60 min) se reenvía y el código nuevo valida."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo_original = crear_intento_2fa(self.usuario, token_hash)
        # Simular creación hace 20 min (dentro de ventana)
        from django.utils import timezone
        from datetime import timedelta
        Intento2FA.objects.filter(pk=intento.pk).update(
            fecha_creacion=timezone.now() - timedelta(minutes=20)
        )
        # Reenviar: debe funcionar
        ok, codigo_error, msg, intento_reenv, codigo_nuevo = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertTrue(ok)
        self.assertIsNone(codigo_error)
        self.assertIsNone(msg)
        self.assertNotEqual(codigo_original, codigo_nuevo)
        intento_reenv.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        # El código nuevo debe validar
        ok, codigo_error, msg, intento_val = validar_codigo_2fa(self.usuario, token_hash, codigo_nuevo)
        self.assertTrue(ok)
        self.assertIsNone(codigo_error)
        self.assertIsNone(msg)
        self.assertTrue(intento_val.usado)

    def test_reenviar_intento_creado_hace_2h_devuelve_sesion_invalida(self):
        """Intento creado hace 2 h (fuera de ventana 60 min) -> SESION_INVALIDA."""
        token, token_hash = self._crear_token_y_hash()
        intento, _ = crear_intento_2fa(self.usuario, token_hash)
        # Simular creación hace 2 h (fuera de ventana)
        Intento2FA.objects.filter(pk=intento.pk).update(
            fecha_creacion=timezone.now() - timedelta(hours=2)
        )
        # Reenviar: debe fallar con SESION_INVALIDA
        ok, codigo_error, msg, _, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.SESION_INVALIDA)
        self.assertIn("inválida", msg)

    @override_settings(SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=0)
    def test_reenviar_max_3_sin_rate_limit_verifica_codigo_error(self):
        """Con interval=0, máx 3 reenvíos y el 4to falla con codigo_error REENVIO_NO_DISPONIBLE."""
        token, token_hash = self._crear_token_y_hash()
        intento, _ = crear_intento_2fa(self.usuario, token_hash)
        for _ in range(3):
            ok, _, _, intento_obj, _ = reenviar_codigo_2fa(self.usuario, token_hash)
            self.assertTrue(ok)
            intento_obj.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        ok, codigo_error, _, _, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.REENVIO_NO_DISPONIBLE)

    @override_settings(SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=0)
    def test_reenviar_intento_vencido_funciona_y_nuevo_codigo_valida(self):
        """Reenviar un intento vencido (no usado, no bloqueado) funciona y el código nuevo valida."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo_original = crear_intento_2fa(self.usuario, token_hash)
        # Simular expiración
        Intento2FA.objects.filter(pk=intento.pk).update(
            expiracion=timezone.now() - timedelta(minutes=1)
        )
        # Reenviar: debe funcionar aunque esté vencido
        ok, codigo_error, msg, intento_reenv, codigo_nuevo = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertTrue(ok)
        self.assertIsNone(codigo_error)
        self.assertIsNone(msg)
        self.assertNotEqual(codigo_original, codigo_nuevo)
        # Simular guardado tras envío exitoso
        intento_reenv.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        # El código nuevo debe validar correctamente
        ok, codigo_error, msg, intento_val = validar_codigo_2fa(self.usuario, token_hash, codigo_nuevo)
        self.assertTrue(ok)
        self.assertIsNone(codigo_error)
        self.assertIsNone(msg)
        self.assertTrue(intento_val.usado)

    def test_reenviar_intento_usado_devuelve_sesion_invalida(self):
        """Reenviar un intento ya usado devuelve SESION_INVALIDA."""
        token, token_hash = self._crear_token_y_hash()
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        # Usar el código (marca usado=True)
        ok, _, _, _ = validar_codigo_2fa(self.usuario, token_hash, codigo)
        self.assertTrue(ok)
        # Intentar reenviar: debe fallar con SESION_INVALIDA
        ok, codigo_error, msg, _, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.SESION_INVALIDA)
        self.assertIn("inválida", msg)

    @override_settings(SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=5)
    def test_reenviar_rate_limit_real_5min_verifica_codigo_error(self):
        """Con interval=5 min, reenvío inmediato falla con codigo_error REENVIO_NO_DISPONIBLE."""
        token, token_hash = self._crear_token_y_hash()
        intento, _ = crear_intento_2fa(self.usuario, token_hash)
        # Establecer fecha_creacion en el pasado para que el primer reenvío pase el rate limit
        Intento2FA.objects.filter(pk=intento.pk).update(
            fecha_creacion=timezone.now() - timedelta(minutes=10)
        )
        ok, _, _, intento_obj, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertTrue(ok)
        intento_obj.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        # Reenvío inmediato: debe fallar por rate limit con codigo_error correcto
        ok, codigo_error, _, _, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.REENVIO_NO_DISPONIBLE)

    @override_settings(SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=0)
    def test_reenviar_max_3_sin_rate_limit_verifica_codigo_error(self):
        """Con interval=0, máx 3 reenvíos y el 4to falla con codigo_error REENVIO_NO_DISPONIBLE."""
        token, token_hash = self._crear_token_y_hash()
        intento, _ = crear_intento_2fa(self.usuario, token_hash)
        for _ in range(3):
            ok, _, _, intento_obj, _ = reenviar_codigo_2fa(self.usuario, token_hash)
            self.assertTrue(ok)
            intento_obj.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        ok, codigo_error, _, _, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertFalse(ok)
        self.assertEqual(codigo_error, CodigoError2FA.REENVIO_NO_DISPONIBLE)








# ==============================================================================
# Tests de System Checks 2FA — t-3-12-5
# ==============================================================================

class SegundoFactorSystemChecksTests(TestCase):
    """Tests de los system checks de 2FA (usuarios.E001, E002, E003)."""

    def _get_errors(self):
        """Ejecuta checks y retorna lista de errores (ids)."""
        from django.core.checks import run_checks
        import os
        from unittest.mock import patch
        # Forzar los overrides en os.environ dentro del check
        # (los tests configuran os.environ vía patch.dict antes de llamar)
        with patch.dict(os.environ, {}, clear=False):
            errors = run_checks(tags=['seguridad'])
        return [e.id for e in errors]

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
        SECRET_KEY='dev-insegura-cambiar',
    )
    def test_check_e001_secret_key_default(self):
        """E001: 2FA activo + DEBUG=False + SECRET_KEY por defecto -> Error (también E002 por stub)."""
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "stub"}, clear=False):
            errors = self._get_errors()
        self.assertIn('usuarios.E001', errors)
        self.assertIn('usuarios.E002', errors)  # ambos se disparan

    def test_check_e001_secret_key_empty(self):
        """E001: 2FA activo + DEBUG=False + SECRET_KEY vacía -> Error (no debe lanzar excepción)."""
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "stub"}, clear=False):
            with override_settings(SEGUNDO_FACTOR_HABILITADO=True, DEBUG=False, SECRET_KEY=''):
                errors = self._get_errors()
        self.assertIn('usuarios.E001', errors)
        self.assertIn('usuarios.E002', errors)

    def test_check_e002_stub_mode(self):
        """E002: 2FA activo + DEBUG=False + modo stub en avisos -> Error."""
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "stub"}, clear=False):
            with override_settings(
                SEGUNDO_FACTOR_HABILITADO=True,
                DEBUG=False,
                SECRET_KEY='clave-segura-produccion-12345678901234567890',
            ):
                errors = self._get_errors()
        self.assertIn('usuarios.E002', errors)

    def test_check_ok_produccion(self):
        """Sin errores en producción con config correcta (http)."""
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "http"}, clear=False):
            with override_settings(
                SEGUNDO_FACTOR_HABILITADO=True,
                DEBUG=False,
                SECRET_KEY='clave-segura-produccion-12345678901234567890',
            ):
                errors = self._get_errors()
        self.assertNotIn('usuarios.E001', errors)
        self.assertNotIn('usuarios.E002', errors)
        self.assertNotIn('usuarios.E003', errors)

    def test_check_ok_debug_true(self):
        """DEBUG=True no dispara checks aunque config sea insegura."""
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "stub"}, clear=False):
            with override_settings(
                SEGUNDO_FACTOR_HABILITADO=True,
                DEBUG=True,  # DEBUG=True no debe disparar checks
                SECRET_KEY='dev-insegura-cambiar',
            ):
                errors = self._get_errors()
        self.assertNotIn('usuarios.E001', errors)
        self.assertNotIn('usuarios.E002', errors)
        self.assertNotIn('usuarios.E003', errors)

    def test_check_ok_2fa_off(self):
        """2FA deshabilitado no dispara checks aunque config sea insegura."""
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "stub"}, clear=False):
            with override_settings(
                SEGUNDO_FACTOR_HABILITADO=False,  # 2FA deshabilitado
                DEBUG=False,
                SECRET_KEY='dev-insegura-cambiar',
            ):
                errors = self._get_errors()
        self.assertNotIn('usuarios.E001', errors)
        self.assertNotIn('usuarios.E002', errors)
        self.assertNotIn('usuarios.E003', errors)

    def test_check_env_ausente_default_stub(self):
        """Variable INTEGRACION_AVISOS_MODO ausente del entorno -> modo_defecto (stub para avisos)."""
        with patch.dict('os.environ', {}, clear=False):
            os.environ.pop("INTEGRACION_AVISOS_MODO", None)
            self.assertNotIn("INTEGRACION_AVISOS_MODO", os.environ)
            with override_settings(
                SEGUNDO_FACTOR_HABILITADO=True,
                DEBUG=False,
                SECRET_KEY='clave-segura-produccion-12345678901234567890',
            ):
                # avisos tiene modo_defecto = stub
                from integraciones import modo_configurado
                self.assertEqual(modo_configurado("avisos"), "stub")
                errors = self._get_errors()
        self.assertIn('usuarios.E002', errors)  # debe disparar E002 por modo stub

    def test_check_modo_invalido_e003(self):
        """Modo inválido (p.ej. 'real') -> E003, sin excepción."""
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "real"}, clear=False):
            with override_settings(
                SEGUNDO_FACTOR_HABILITADO=True,
                DEBUG=False,
                SECRET_KEY='clave-segura-produccion-12345678901234567890',
            ):
                errors = self._get_errors()
        self.assertIn('usuarios.E003', errors)
        self.assertNotIn('usuarios.E001', errors)
        self.assertNotIn('usuarios.E002', errors)

    def test_check_output_contains_hint(self):
        """Verifica que el output del comando check incluye hints útiles."""
        from django.core.management import call_command
        from io import StringIO
        from django.core.management.base import SystemCheckError
        out = StringIO()
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "stub"}, clear=False):
            with override_settings(
                SEGUNDO_FACTOR_HABILITADO=True,
                DEBUG=False,
                SECRET_KEY='clave-segura-produccion-12345678901234567890',
            ):
                try:
                    call_command('check', '--tag', 'seguridad', stdout=out, stderr=out)
                except SystemCheckError as e:
                    output = str(e)
                else:
                    output = out.getvalue()
        self.assertIn('E002', output)
        self.assertIn('INTEGRACION_AVISOS_MODO=http', output)


# ==============================================================================
# Tests de Schemas 2FA (t-3-12-5)
# ==============================================================================

class Schema2FATests(TestCase):
    """Tests para los schemas de 2FA (t-3-12-5)."""

    def test_codigo2fa_in_valido(self):
        """Código válido: 6 dígitos."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        # Código válido
        schema = Codigo2FAIn(codigo="123456")
        self.assertEqual(schema.codigo, "123456")

    def test_codigo2fa_in_5_digitos(self):
        """5 dígitos -> 422 ValidationError."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo="12345")

    def test_codigo2fa_in_7_digitos(self):
        """7 dígitos -> 422 ValidationError."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo="1234567")

    def test_codigo2fa_in_con_letras(self):
        """Con letras -> 422 ValidationError."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo="12345a")

    def test_codigo2fa_in_con_espacios(self):
        """Con espacios -> 422 ValidationError (sin strip implícito)."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo=" 123456")

    def test_codigo2fa_in_vacio(self):
        """Vacío -> 422 ValidationError."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo="")

    def test_codigo2fa_out(self):
        """Codigo2FAOut: exito y mensaje."""
        from usuarios.schemas import Codigo2FAOut
        
        out = Codigo2FAOut(exito=True, mensaje="OK")
        self.assertTrue(out.exito)
        self.assertEqual(out.mensaje, "OK")

    def test_reenviar_codigo_in_vacio(self):
        """ReenviarCodigoIn acepta {} vacío."""
        from usuarios.schemas import ReenviarCodigoIn
        
        schema = ReenviarCodigoIn()
        # Sin campos, instancia vacía válida
        self.assertIsInstance(schema, ReenviarCodigoIn)

    def test_requiere_2fa_out_true(self):
        """Requiere2FAOut con True."""
        from usuarios.schemas import Requiere2FAOut
        
        out = Requiere2FAOut(requiere_2fa=True)
        self.assertTrue(out.requiere_2fa)

    def test_requiere_2fa_out_false(self):
        """Requiere2FAOut con False."""
        from usuarios.schemas import Requiere2FAOut
        
        out = Requiere2FAOut(requiere_2fa=False)
        self.assertFalse(out.requiere_2fa)

    def test_codigo2fa_in_con_newline(self):
        """Código con newline -> 422 ValidationError."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo="123456\n")

    def test_codigo2fa_in_unicode_digits(self):
        """Dígitos Unicode (arabic-indic) -> 422 ValidationError."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo="١٢٣٤٥٦")

    def test_codigo2fa_in_leading_trailing_spaces(self):
        """Espacios al inicio y al final -> 422 ValidationError."""
        from usuarios.schemas import Codigo2FAIn
        from pydantic import ValidationError
        
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo=" 123456")
        with self.assertRaises(ValidationError):
            Codigo2FAIn(codigo="123456 ")


# ==============================================================================
# Tests HTTP 2FA (t-3-12-5) — endpoints /login, /login/2fa/*
# ==============================================================================

class Login2FAHTTPTests(TestCase):
    """Tests HTTP para endpoints de login con 2FA (t-3-12-5)."""

    def setUp(self):
        from django.core.management import call_command
        from io import StringIO
        call_command('cargar_datos_iniciales', stdout=StringIO())
        self.rol_paciente = Rol.objects.get(nombre=PACIENTE)
        self.persona = Persona.objects.create(
            dni="99999999",
            nombre="Paciente",
            apellido="Test2FA",
            correo="paciente_2fa@test.com",
            telefono="1199999999",
        )
        self.usuario = Usuario.objects.create_user(
            login="paciente_2fa",
            password="paciente1234",
            id_rol=self.rol_paciente,
            id_persona=self.persona,
            debe_cambiar_contrasena=False,
        )
        # Crear fila Paciente asociada (necesaria para endpoint /perfil)
        from pacientes.models import Paciente
        from datetime import date
        Paciente.objects.create(
            id_usuario=self.usuario,
            fecha_nacimiento=date(1990, 1, 1),
        )
        self.client = Client(enforce_csrf_checks=True)

    def _csrf_token(self):
        self.client.get('/api/usuarios/csrf-token')
        return self.client.cookies['csrftoken'].value

    def _post(self, ruta, datos):
        return self.client.post('/api/usuarios/' + ruta, datos, content_type='application/json',
                                HTTP_X_CSRFTOKEN=self._csrf_token())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=False)
    def test_login_2fa_off_devuelve_usuario_directo(self):
        """2FA off: login normal sin requiere_2fa."""
        response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['login'], 'paciente_2fa')
        # Sesión iniciada
        self.assertEqual(self.client.get('/api/usuarios/me').status_code, 200)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_login_medico_sin_2fa(self):
        """Médico tratante con dispositivo nuevo: 2FA se aplica (requiere_2fa=true, /me 401) y se puede validar el código."""
        rol_medico = Rol.objects.get(nombre=MEDICO_TRATANTE)
        self.usuario.id_rol = rol_medico
        self.usuario.save()

        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})

                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertTrue(data['requiere_2fa'])
                # No hay sesión iniciada todavía
                self.assertEqual(self.client.get('/api/usuarios/me').status_code, 401)
                mock_enviar.assert_called_once()
                call_kwargs = mock_enviar.call_args.kwargs
                self.assertEqual(call_kwargs['destinatario_email'], 'paciente_2fa@test.com')
                self.assertEqual(call_kwargs['n_envio'], 1)
                self.assertEqual(len(call_kwargs['huella']), 8)

                # Capturar el código en claro y validar
                codigo = call_kwargs['codigo']
                response_val = self._post('login/2fa/validar', {'codigo': codigo})
                self.assertEqual(response_val.status_code, 200)
                self.assertEqual(self.client.get('/api/usuarios/me').status_code, 200)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_login_paciente_sin_correo_devuelve_usuario(self):
        """Paciente sin correo hace login con el usuario del setUp ('paciente_2fa')."""
        Persona.objects.filter(pk=self.persona.pk).update(correo=None)
        response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['login'], 'paciente_2fa')

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_login_usuario_sin_correo_200_y_warning(self):
        """Usuario sin correo con 2FA habilitado: login normal (200), /me 200 y logger.warning."""
        Persona.objects.filter(pk=self.persona.pk).update(correo=None)
        self.usuario.refresh_from_db()
        self.assertIsNone(self.usuario.id_persona.correo)

        with self.assertLogs('usuarios.controller', level='WARNING') as cm:
            with redirect_stdout(StringIO()):
                response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['login'], 'paciente_2fa')
        # Sesión iniciada
        self.assertEqual(self.client.get('/api/usuarios/me').status_code, 200)
        # El warning menciona check_usuarios_sin_correo y el id del usuario (nunca la contraseña)
        self.assertIn(str(self.usuario.id_usuario), cm.output[0])
        self.assertIn('check_usuarios_sin_correo', cm.output[0])

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_login_primer_acceso_devuelve_requiere_2fa_y_cookie(self):
        """Primer acceso (dispositivo nuevo): retorna requiere_2fa=true y setea cookie dispositivo_token."""
        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True

                response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})

                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertTrue(data['requiere_2fa'])
                # Cookie HttpOnly dispositivo_token presente
                self.assertIn('dispositivo_token', self.client.cookies)
                # NO hay sesión iniciada todavía (GET /me -> 401)
                self.assertEqual(self.client.get('/api/usuarios/me').status_code, 401)
                # enviar_codigo_2fa llamado con parámetros correctos
                mock_enviar.assert_called_once()
                call_kwargs = mock_enviar.call_args.kwargs
                self.assertEqual(call_kwargs['destinatario_email'], 'paciente_2fa@test.com')
                self.assertEqual(call_kwargs['n_envio'], 1)
                self.assertEqual(len(call_kwargs['huella']), 8)  # huella = 8 chars

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_login_dispositivo_reconocido_devuelve_usuario_y_renueva_cookie(self):
        """Dispositivo reconocido: login directo, cookie renovada."""
        from usuarios.services import registrar_dispositivo_confianza, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        registrar_dispositivo_confianza(self.usuario, token_hash)
        
        # Simular cookie existente
        self.client.cookies['dispositivo_token'] = token
        
        with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
            response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
            
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data['login'], 'paciente_2fa')  # UsuarioOut, no Requiere2FAOut
            self.assertEqual(self.client.get('/api/usuarios/me').status_code, 200)
            mock_enviar.assert_not_called()

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_login_bloqueo_activo_devuelve_403(self):
        """Bloqueo activo (Error2FA BLOQUEO_TEMPORAL) -> 403."""
        from usuarios.services import crear_intento_2fa, validar_codigo_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        # Agotar intentos para generar bloqueo
        crear_intento_2fa(self.usuario, token_hash)
        for _ in range(5):
            validar_codigo_2fa(self.usuario, token_hash, "000000")
        
        self.client.cookies['dispositivo_token'] = token
        response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
        self.assertEqual(response.status_code, 403)
        self.assertIn('bloqueado', response.json()['detail'].lower())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_login_tope_hora_devuelve_429(self):
        """Tope por hora (Error2FA TOPE_HORA) -> 429."""
        from usuarios.services import Error2FA, CodigoError2FA, crear_intento_2fa
        from unittest.mock import patch
        
        with patch('usuarios.services.crear_intento_2fa', side_effect=Error2FA("Demasiados códigos solicitados", CodigoError2FA.TOPE_HORA)):
            response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
            self.assertEqual(response.status_code, 429)
            self.assertIn('demasiados', response.json()['detail'].lower())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_login_envio_falla_devuelve_503(self):
        """Si enviar_codigo_2fa falla -> _marcar_envio_fallido + 503."""
        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = False

                response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
                self.assertEqual(response.status_code, 503)
                self.assertIn('error', response.json()['detail'].lower())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_validar_codigo_ok_registra_dispositivo_y_loguea(self):
        """POST /login/2fa/validar con código correcto -> registra dispositivo + auth_login + 200 UsuarioOut."""
        from usuarios.services import crear_intento_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        intento, codigo = crear_intento_2fa(self.usuario, token_hash)
        
        self.client.cookies['dispositivo_token'] = token
        
        with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
            response = self._post('login/2fa/validar', {'codigo': codigo})
            
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data['login'], 'paciente_2fa')
            # Sesión iniciada
            self.assertEqual(self.client.get('/api/usuarios/me').status_code, 200)
            # Dispositivo registrado
            from usuarios.models import DispositivoConfianza
            self.assertTrue(DispositivoConfianza.objects.filter(
                id_usuario=self.usuario, token_hash=token_hash, activo=True
            ).exists())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_validar_codigo_invalido_devuelve_400(self):
        """Código inválido -> 400."""
        from usuarios.services import crear_intento_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        
        self.client.cookies['dispositivo_token'] = token
        
        response = self._post('login/2fa/validar', {'codigo': '000000'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['detail'], 'Código inválido')

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_validar_codigo_vencido_devuelve_400(self):
        """Código vencido -> 400."""
        from usuarios.services import crear_intento_2fa, _hash_token, _generar_token_dispositivo
        from django.utils import timezone
        from datetime import timedelta
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        intento, _ = crear_intento_2fa(self.usuario, token_hash)
        # Simular expiración
        Intento2FA.objects.filter(pk=intento.pk).update(
            expiracion=timezone.now() - timedelta(minutes=1)
        )
        
        self.client.cookies['dispositivo_token'] = token
        
        response = self._post('login/2fa/validar', {'codigo': '123456'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('reenvío', response.json()['detail'])

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_reenviar_codigo_ok_envia_y_persiste(self):
        """POST /login/2fa/reenviar -> envía código sincrónico + persiste intento -> 200."""
        from usuarios.services import crear_intento_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        # Establecer fecha_creacion en el pasado para que el primer reenvío pase el rate limit (regla A)
        Intento2FA.objects.filter(token_hash=token_hash).update(
            fecha_creacion=timezone.now() - timedelta(minutes=10)
        )
        
        self.client.cookies['dispositivo_token'] = token

        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True

                response = self._post('login/2fa/reenviar', {})

                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.json()['exito'])
                mock_enviar.assert_called_once()
                call_kwargs = mock_enviar.call_args.kwargs
                self.assertEqual(call_kwargs['n_envio'], 1)
                self.assertEqual(len(call_kwargs['huella']), 8)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True, SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=5)
    def test_reenviar_rate_limit_devuelve_429(self):
        """Rate limit reenvío (5 min) -> REENVIO_NO_DISPONIBLE -> 429."""
        from usuarios.services import crear_intento_2fa, reenviar_codigo_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        # Establecer fecha_creacion en el pasado para que el primer reenvío pase el rate limit (regla A)
        Intento2FA.objects.filter(token_hash=token_hash).update(
            fecha_creacion=timezone.now() - timedelta(minutes=10)
        )
        # Primer reenvío (persistir cambios para que el rate limit se vea en DB)
        ok, _, _, intento_reenv, _ = reenviar_codigo_2fa(self.usuario, token_hash)
        self.assertTrue(ok)
        intento_reenv.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        
        self.client.cookies['dispositivo_token'] = token
        
        with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
            mock_enviar.return_value = True
            response = self._post('login/2fa/reenviar', {})
        self.assertEqual(response.status_code, 429)
        self.assertIn('espere', response.json()['detail'].lower())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_reenviar_max_3_devuelve_429(self):
        """4to reenvío (máx 3) -> REENVIO_NO_DISPONIBLE -> 429."""
        from usuarios.services import crear_intento_2fa, reenviar_codigo_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        # Establecer fecha_creacion en el pasado para que el primer reenvío pase el rate limit (regla A)
        Intento2FA.objects.filter(token_hash=token_hash).update(
            fecha_creacion=timezone.now() - timedelta(minutes=10)
        )
        for _ in range(3):
            ok, _, _, intento_reenv, _ = reenviar_codigo_2fa(self.usuario, token_hash)
            self.assertTrue(ok)
            intento_reenv.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        
        self.client.cookies['dispositivo_token'] = token
        
        with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
            mock_enviar.return_value = True
            response = self._post('login/2fa/reenviar', {})
        self.assertEqual(response.status_code, 429)
        self.assertIn('límite', response.json()['detail'].lower())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_validar_codigo_sin_csrf_devuelve_403(self):
        """POST /login/2fa/validar sin token CSRF -> 403."""
        from usuarios.services import crear_intento_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        self.client.cookies['dispositivo_token'] = token
        # Sin header HTTP_X_CSRFTOKEN
        response = self.client.post('/api/usuarios/login/2fa/validar',
                                    json.dumps({'codigo': '123456'}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 403)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_reenviar_codigo_sin_csrf_devuelve_403(self):
        """POST /login/2fa/reenviar sin token CSRF -> 403."""
        from usuarios.services import crear_intento_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        self.client.cookies['dispositivo_token'] = token
        # Sin header HTTP_X_CSRFTOKEN
        response = self.client.post('/api/usuarios/login/2fa/reenviar',
                                    json.dumps({}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 403)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_listar_dispositivos_confianza(self):
        """GET /login/2fa/dispositivos lista dispositivos de confianza del usuario."""
        from usuarios.services import registrar_dispositivo_confianza, _hash_token, _generar_token_dispositivo
        from usuarios.models import DispositivoConfianza
        
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        registrar_dispositivo_confianza(self.usuario, token_hash)
        # Renombrar para identificar en el test
        DispositivoConfianza.objects.filter(id_usuario=self.usuario, token_hash=token_hash).update(
            nombre_legible="Mi laptop"
        )
        
        self.client.cookies['dispositivo_token'] = token

        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                # Primero hacer login para establecer cookie dispositivo_token
                self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})

        # force_login para establecer sesión completa (necesario porque login con 2FA no hace auth_login)
        self.client.force_login(self.usuario)
        
        response = self.client.get('/api/usuarios/login/2fa/dispositivos',
                                   HTTP_X_CSRFTOKEN=self._csrf_token())
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['nombre_legible'], 'Mi laptop')
        self.assertTrue(data[0]['activo'])
        self.assertEqual(len(data[0]['huella']), 8)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_listar_dispositivos_no_paciente_devuelve_403(self):
        """Cualquier rol autenticado lista sus dispositivos con 200 (2FA para todos los roles)."""
        rol_medico = Rol.objects.get(nombre=MEDICO_TRATANTE)
        self.usuario.id_rol = rol_medico
        self.usuario.save()

        from usuarios.services import registrar_dispositivo_confianza, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        registrar_dispositivo_confianza(self.usuario, token_hash)
        DispositivoConfianza.objects.filter(id_usuario=self.usuario, token_hash=token_hash).update(
            nombre_legible="Mi laptop"
        )

        # Cookie dispositivo_token + sesión completa (force_login)
        self.client.cookies['dispositivo_token'] = token
        self.client.force_login(self.usuario)

        response = self.client.get('/api/usuarios/login/2fa/dispositivos',
                                   HTTP_X_CSRFTOKEN=self._csrf_token())
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['nombre_legible'], 'Mi laptop')
        self.assertTrue(data[0]['activo'])

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_revocar_dispositivo_confianza(self):
        """DELETE /login/2fa/dispositivos/{id} revoca un dispositivo."""
        from usuarios.services import registrar_dispositivo_confianza, _hash_token, _generar_token_dispositivo
        from usuarios.models import DispositivoConfianza
        
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        dispositivo = registrar_dispositivo_confianza(self.usuario, token_hash)
        
        self.client.cookies['dispositivo_token'] = token

        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})

        # force_login para sesión completa
        self.client.force_login(self.usuario)
        
        response = self.client.delete(f'/api/usuarios/login/2fa/dispositivos/{dispositivo.id_dispositivo}',
                                      HTTP_X_CSRFTOKEN=self._csrf_token())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['detail'], 'Dispositivo revocado')
        
        dispositivo.refresh_from_db()
        self.assertFalse(dispositivo.activo)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_revocar_dispositivo_no_encontrado_devuelve_404(self):
        """DELETE dispositivo inexistente -> 404."""
        with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
            mock_enviar.return_value = True
            self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
        
        # force_login para sesión completa
        self.client.force_login(self.usuario)
        
        response = self.client.delete('/api/usuarios/login/2fa/dispositivos/99999',
                                      HTTP_X_CSRFTOKEN=self._csrf_token())
        self.assertEqual(response.status_code, 404)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_perfil_cambio_email_borra_dispositivos(self):
        """PATCH /perfil con cambio de email borra dispositivos de confianza."""
        from usuarios.services import registrar_dispositivo_confianza, _hash_token, _generar_token_dispositivo
        from usuarios.models import DispositivoConfianza
        
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        registrar_dispositivo_confianza(self.usuario, token_hash)
        self.assertTrue(DispositivoConfianza.objects.filter(
            id_usuario=self.usuario, activo=True
        ).exists())
        
        self.client.cookies['dispositivo_token'] = token

        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})

        # force_login para sesión completa
        self.client.force_login(self.usuario)
        
        # Cambiar email -> debe borrar dispositivos
        email_nuevo = f"nuevo_email_{self.usuario.id_usuario}@test.com"
        response = self.client.patch('/api/usuarios/perfil',
                                     json.dumps({'email': email_nuevo}),
                                     content_type='application/json',
                                     HTTP_X_CSRFTOKEN=self._csrf_token())
        self.assertEqual(response.status_code, 200)
        
        # Dispositivos deben estar desactivados
        self.assertFalse(DispositivoConfianza.objects.filter(
            id_usuario=self.usuario, activo=True
        ).exists())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_perfil_cambio_telefono_no_borra_dispositivos(self):
        """PATCH /perfil con cambio de teléfono NO borra dispositivos."""
        from usuarios.services import registrar_dispositivo_confianza, _hash_token, _generar_token_dispositivo
        from usuarios.models import DispositivoConfianza
        
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        registrar_dispositivo_confianza(self.usuario, token_hash)
        
        self.client.cookies['dispositivo_token'] = token
        
        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
        
        # force_login para sesión completa
        self.client.force_login(self.usuario)
        
        # Cambiar solo teléfono -> dispositivos deben seguir activos
        response = self.client.patch('/api/usuarios/perfil',
                                     json.dumps({'telefono': '1111111111'}),
                                     content_type='application/json',
                                     HTTP_X_CSRFTOKEN=self._csrf_token())
        self.assertEqual(response.status_code, 200)
        
        self.assertTrue(DispositivoConfianza.objects.filter(
            id_usuario=self.usuario, activo=True
        ).exists())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_validar_bloqueo_temporal_devuelve_403(self):
        """validar con BLOQUEO_TEMPORAL -> 403."""
        from usuarios.services import crear_intento_2fa, validar_codigo_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        for _ in range(5):
            validar_codigo_2fa(self.usuario, token_hash, "000000")

        self.client.cookies['dispositivo_token'] = token
        response = self._post('login/2fa/validar', {'codigo': '123456'})
        self.assertEqual(response.status_code, 403)
        self.assertIn('bloqueado', response.json()['detail'].lower())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_reenviar_bloqueo_temporal_devuelve_403(self):
        """reenviar con BLOQUEO_TEMPORAL -> 403."""
        from usuarios.services import Error2FA, CodigoError2FA, crear_intento_2fa, _hash_token, _generar_token_dispositivo
        from unittest.mock import patch
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)

        self.client.cookies['dispositivo_token'] = token

        with patch('usuarios.services.reenviar_codigo_2fa', return_value=(False, CodigoError2FA.BLOQUEO_TEMPORAL, "bloqueado", None, None)):
            response = self._post('login/2fa/reenviar', {})
        self.assertEqual(response.status_code, 403)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True)
    def test_reenviar_tope_hora_devuelve_429(self):
        """reenviar con TOPE_HORA -> 429."""
        from usuarios.services import Error2FA, CodigoError2FA, crear_intento_2fa, _hash_token, _generar_token_dispositivo
        from unittest.mock import patch
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)

        self.client.cookies['dispositivo_token'] = token

        with patch('usuarios.services.reenviar_codigo_2fa', return_value=(False, CodigoError2FA.TOPE_HORA, "demasiados", None, None)):
            response = self._post('login/2fa/reenviar', {})
        self.assertEqual(response.status_code, 429)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True, SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=5)
    def test_login_2fa_devuelve_expira_y_reenvio_en_segundos(self):
        """Login con 2FA devuelve expira_en_segundos y reenvio_en_segundos en rangos válidos."""
        from usuarios.services import _expiracion_min, _reenvio_intervalo_min
        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['requiere_2fa'])
        expiracion_max = _expiracion_min() * 60
        intervalo_max = _reenvio_intervalo_min() * 60
        self.assertGreaterEqual(data['expira_en_segundos'], 1)
        self.assertLessEqual(data['expira_en_segundos'], expiracion_max)
        self.assertGreaterEqual(data['reenvio_en_segundos'], 1)
        self.assertLessEqual(data['reenvio_en_segundos'], intervalo_max)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True, SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=5)
    def test_reenviar_ok_devuelve_expira_y_reenvio_en_segundos(self):
        """Reenviar OK devuelve expira_en_segundos y reenvio_en_segundos en rangos válidos."""
        from usuarios.services import crear_intento_2fa, _expiracion_min, _reenvio_intervalo_min, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        # Establecer fecha_creacion en el pasado para pasar el rate limit (regla A)
        Intento2FA.objects.filter(token_hash=token_hash).update(
            fecha_creacion=timezone.now() - timedelta(minutes=10)
        )
        self.client.cookies['dispositivo_token'] = token
        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                response = self._post('login/2fa/reenviar', {})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['exito'])
        expiracion_max = _expiracion_min() * 60
        intervalo_max = _reenvio_intervalo_min() * 60
        self.assertGreaterEqual(data['expira_en_segundos'], 1)
        self.assertLessEqual(data['expira_en_segundos'], expiracion_max)
        self.assertGreaterEqual(data['reenvio_en_segundos'], 1)
        self.assertLessEqual(data['reenvio_en_segundos'], intervalo_max)

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True, SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=5)
    def test_reenviar_inmediato_despues_login_devuelve_429(self):
        """Regla A: reenviar inmediatamente después del login devuelve 429 'espere'."""
        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                response = self._post('login', {'login': 'paciente_2fa', 'password': 'paciente1234'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['requiere_2fa'])
        token = self.client.cookies['dispositivo_token'].value
        self.client.cookies['dispositivo_token'] = token
        # Reenviar inmediatamente (regla A: ya no es inmediato)
        with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
            mock_enviar.return_value = True
            response = self._post('login/2fa/reenviar', {})
        self.assertEqual(response.status_code, 429)
        self.assertIn('espere', response.json()['detail'].lower())

    @override_settings(SEGUNDO_FACTOR_HABILITADO=True, SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN=0)
    def test_reenviar_despues_intervalo_funciona(self):
        """Con intervalo 0 (tiempo transcurrido más allá del intervalo), el reenvío funciona."""
        from usuarios.services import crear_intento_2fa, _hash_token, _generar_token_dispositivo
        token = _generar_token_dispositivo()
        token_hash = _hash_token(token)
        crear_intento_2fa(self.usuario, token_hash)
        self.client.cookies['dispositivo_token'] = token
        with redirect_stdout(StringIO()):
            with patch('notificaciones.services.enviar_codigo_2fa') as mock_enviar:
                mock_enviar.return_value = True
                response = self._post('login/2fa/reenviar', {})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['exito'])
