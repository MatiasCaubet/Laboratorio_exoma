from config.errores import PermisoDenegado

class DebeCambiarContrasenaMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.permitidos = {
            '/api/usuarios/me',
            '/api/usuarios/logout',
            '/api/usuarios/cambiar-contrasena',
            '/api/usuarios/login',
            '/api/usuarios/csrf-token',
        }

    def __call__(self, request):
        user = getattr(request, 'user', None)
        if user and user.is_authenticated and getattr(user, 'debe_cambiar_contrasena', False):
            path = request.path
            if path not in self.permitidos:
                # permitir rutas con prefijo de usuarios para los permitidos exactos
                # cualquier otra ruta bloquea
                if not path.startswith('/api/usuarios/'):
                    raise PermisoDenegado("Debe cambiar la contraseña antes de continuar")
                # dentro de usuarios, solo permitidos arriba
                if path not in self.permitidos:
                    raise PermisoDenegado("Debe cambiar la contraseña antes de continuar")
        response = self.get_response(request)
        return response
