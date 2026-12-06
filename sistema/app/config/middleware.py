from django.http import JsonResponse


class DebeCambiarContrasenaMiddleware:
    """ESC-05: impedir operaciones API hasta reemplazar la contraseña inicial."""

    permitidos = {
        '/api/usuarios/me', '/api/usuarios/logout',
        '/api/usuarios/cambiar-contrasena', '/api/usuarios/login',
        '/api/usuarios/csrf-token',
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        if (request.path.startswith('/api/') and user and user.is_authenticated
                and getattr(user, 'debe_cambiar_contrasena', False)
                and request.path not in self.permitidos):
            # Middleware queda fuera del manejo de excepciones de Ninja.
            return JsonResponse(
                {"detail": "Debe cambiar la contraseña antes de continuar"}, status=403,
            )
        return self.get_response(request)
