from django.test import TestCase, Client
from django.urls import reverse
from .models import Usuario, Rol, Persona
from .services import requiere_rol


class UsuariosTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.rol = Rol.objects.create(nombre="Medico")
        self.persona = Persona.objects.create(nombre="Ana", apellido="Perez", correo="ana@test.com")
        self.user = Usuario.objects.create_user(
            login="ana",
            password="pass123",
            id_rol=self.rol,
            id_persona=self.persona
        )

    def test_requiere_rol_true(self):
        # No debe lanzar excepción
        requiere_rol(self.user, "Medico")

    def test_requiere_rol_false(self):
        from config.errores import PermisoDenegado
        with self.assertRaises(PermisoDenegado):
            requiere_rol(self.user, "Admin")

    def test_login_ok_crea_sesion(self):
        response = self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("sessionid", self.client.cookies)

    def test_login_fail(self):
        response = self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "wrong"},
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 401)

    def test_me_sin_autenticacion(self):
        response = self.client.get("/api/usuarios/me")
        self.assertEqual(response.status_code, 401)

    def test_me_con_autenticacion(self):
        self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        response = self.client.get("/api/usuarios/me")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["login"], "ana")

    def test_logout_cierra_sesion(self):
        self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        response = self.client.post(
            "/api/usuarios/logout",
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        # tras logout, me debe fallar
        response = self.client.get("/api/usuarios/me")
        self.assertEqual(response.status_code, 401)

    def test_cambiar_contrasena_exitoso(self):
        # set flag initially
        self.user.debe_cambiar_contrasena = True
        self.user.save()
        self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        response = self.client.post(
            "/api/usuarios/cambiar-contrasena",
            {"password_actual": "pass123", "password_nueva": "nueva123"},
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.debe_cambiar_contrasena)
        # login con nueva contraseña
        self.client.logout()
        response = self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "nueva123"},
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)

    def test_cambiar_contrasena_password_actual_incorrecta(self):
        self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        response = self.client.post(
            "/api/usuarios/cambiar-contrasena",
            {"password_actual": "incorrecta", "password_nueva": "x"},
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)

    def test_post_sin_csrf_rechazado(self):
        # Test CSRF protection with enforce_csrf_checks on authenticated endpoint
        csrf_client = Client(enforce_csrf_checks=True)
        # login first with normal client to obtain session
        self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        # copy session cookie to csrf client
        session_cookie = self.client.cookies['sessionid']
        csrf_client.cookies['sessionid'] = session_cookie
        # attempt POST to protected endpoint without CSRF token
        response = csrf_client.post(
            "/api/usuarios/cambiar-contrasena",
            {"password_actual": "pass123", "password_nueva": "x"},
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)

    def test_debe_cambiar_contrasena_bloquea_endpoints(self):
        # activar flag
        self.user.debe_cambiar_contrasena = True
        self.user.save()
        self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        # endpoints permitidos
        r_me = self.client.get("/api/usuarios/me")
        self.assertEqual(r_me.status_code, 200)
        # logout permitido mientras flag está activo
        r_logout = self.client.post("/api/usuarios/logout", content_type="application/json")
        self.assertEqual(r_logout.status_code, 200)
        # volver a loguear para probar cambio de contraseña
        self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        # cambiar contraseña permitido
        r_cambio = self.client.post(
            "/api/usuarios/cambiar-contrasena",
            {"password_actual": "pass123", "password_nueva": "nueva123"},
            content_type="application/json"
        )
        self.assertEqual(r_cambio.status_code, 200)
        # después de cambiar, flag se resetea
        self.user.refresh_from_db()
        self.assertFalse(self.user.debe_cambiar_contrasena)

    def test_debe_cambiar_contrasena_bloquea_otros_endpoints(self):
        # activar flag
        self.user.debe_cambiar_contrasena = True
        self.user.save()
        self.client.post(
            "/api/usuarios/login",
            {"login": "ana", "password": "pass123"},
            content_type="application/json"
        )
        # endpoints NO permitidos deben devolver 403 (PermisoDenegado), no 500
        # probamos un endpoint autenticado genérico (requiere login pero no está en permitidos)
        # /api/usuarios/ no existe, así que usamos /api/ - que da 404 sin autenticar
        # pero necesitamos un endpoint protegido que exista. Como no hay otros en esta fase,
        # verificamos que el middleware no lance 500 al bloquear.
        # Simulamos una request a una ruta ficticia bajo /api/ que requeriría auth
        # y comprobamos que si el middleware la bloquea, devuelve 403 no 500.
        # Nota: el middleware bloquea antes de llegar al router, así que cualquier ruta
        # distinta de las permitidas debe dar 403 si el usuario está autenticado y flag=True.
        from django.http import HttpRequest
        from config.middleware import DebeCambiarContrasenaMiddleware
        from config.errores import PermisoDenegado

        # Test directo del middleware
        middleware = DebeCambiarContrasenaMiddleware(lambda req: None)
        request = HttpRequest()
        request.path = "/api/otro-endpoint"
        request.user = self.user

        with self.assertRaises(PermisoDenegado):
            middleware(request)

        # Verificar que /admin/ también se bloquea (no está en permitidos)
        request.path = "/admin/"
        with self.assertRaises(PermisoDenegado):
            middleware(request)

    def test_csrf_token_endpoint_sets_cookie(self):
        # GET a /api/usuarios/csrf-token debe fijar la cookie csrftoken
        response = self.client.get("/api/usuarios/csrf-token")
        self.assertEqual(response.status_code, 200)
        self.assertIn("csrftoken", self.client.cookies)
        # La cookie debe tener atributos esperados
        csrf_cookie = self.client.cookies["csrftoken"]
        self.assertTrue(len(csrf_cookie.value) > 0)

