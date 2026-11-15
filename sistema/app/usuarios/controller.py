from django.contrib.auth import login as auth_login, logout as auth_logout, update_session_auth_hash
from django.core.exceptions import ValidationError
from django.middleware.csrf import get_token
from ninja.utils import check_csrf
from ninja.errors import HttpError
from ninja import Router
from ninja.security import django_auth
from . import schemas, services

router = Router(tags=["usuarios"], auth=django_auth)


@router.post("/login", auth=None, response={200: schemas.UsuarioOut, 401: dict})
def login(request, payload: schemas.LoginIn):
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    user = services.autenticar(payload.login, payload.password)
    if not user:
        return 401, {"detail": "Credenciales inválidas"}
    auth_login(request, user)
    return 200, user


@router.post("/logout", response={200: dict})
def logout(request):
    auth_logout(request)
    return 200, {}


@router.get("/me", response=schemas.UsuarioOut)
def me(request):
    return request.auth


@router.post("/cambiar-contrasena", response={200: dict, 422: dict})
def cambiar_contrasena(request, payload: schemas.CambiarContrasenaIn):
    try:
        user = services.cambiar_contrasena(request.auth, payload.password_actual, payload.password_nueva)
    except ValidationError as exc:
        return 422, {"detail": exc.messages}
    update_session_auth_hash(request, user)
    return 200, {}


@router.get("/csrf-token", auth=None)
def csrf_token(request):
    get_token(request)
    return {"detail": "csrf cookie set"}
