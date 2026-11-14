from ninja import Router
from ninja.security import django_auth
from . import schemas, services
from .models import Usuario
from config.errores import PermisoDenegado
from django.views.decorators.csrf import ensure_csrf_cookie
from functools import wraps

router = Router(tags=["usuarios"])

def csrf_cookie(handler):
    @wraps(handler)
    def _wrapped(request, *args, **kwargs):
        response = handler(request, *args, **kwargs)
        from django.middleware.csrf import get_token
        get_token(request)
        return response
    return _wrapped

def bloquear_si_debe_cambiar(handler):
    @wraps(handler)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if user.is_authenticated and user.debe_cambiar_contrasena:
            # permitir solo me, logout y cambiar-contrasena
            if request.path not in ['/api/usuarios/me', '/api/usuarios/logout', '/api/usuarios/cambiar-contrasena']:
                raise PermisoDenegado("Debe cambiar la contraseña antes de continuar")
        return handler(request, *args, **kwargs)
    return _wrapped


@router.post("/login", auth=None, response={200: schemas.UsuarioOut, 401: dict})
def login(request, payload: schemas.LoginIn):
    user = services.autenticar(payload.login, payload.password)
    if not user:
        return 401, {"detail": "Credenciales inválidas"}
    from django.contrib.auth import login as auth_login
    auth_login(request, user)
    return 200, schemas.UsuarioOut(id_usuario=user.id_usuario, login=user.login, id_rol_id=user.id_rol_id, id_persona_id=user.id_persona_id)


@router.post("/logout", auth=django_auth, response={200: dict})
def logout(request):
    from django.contrib.auth import logout as auth_logout
    auth_logout(request)
    return 200, {}


@router.get("/me", auth=django_auth, response=schemas.UsuarioOut)
def me(request):
    user = request.user
    return schemas.UsuarioOut(id_usuario=user.id_usuario, login=user.login, id_rol_id=user.id_rol_id, id_persona_id=user.id_persona_id)


@router.post("/cambiar-contrasena", auth=django_auth, response={200: dict, 403: dict})
def cambiar_contrasena(request, payload: schemas.CambiarContrasenaIn):
    ok = services.cambiar_contrasena(request.user, payload.password_actual, payload.password_nueva)
    if not ok:
        raise PermisoDenegado("Contraseña actual incorrecta")
    return 200, {}

@router.get("/csrf-token", auth=None)
@csrf_cookie
def csrf_token(request):
    return {"detail": "csrf cookie set"}
