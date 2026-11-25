from typing import List
from django.contrib.auth import login as auth_login, logout as auth_logout, update_session_auth_hash
from django.core.exceptions import ValidationError
from django.middleware.csrf import get_token
from ninja.utils import check_csrf
from ninja.errors import HttpError
from ninja import Router
from ninja.security import django_auth
from . import schemas, services

router = Router(tags=["usuarios"], auth=django_auth)


@router.get("/especialidades", auth=None, response=List[schemas.EspecialidadOut])
def listar_especialidades(request):
    """Catálogo público de especialidades médicas."""
    return services.listar_especialidades()


@router.get("/medicos", response=List[schemas.UsuarioOut])
def listar_medicos(request):
    """Lista médicos tratantes para asignación de cupones. Requiere sesión autenticada."""
    return services.listar_medicos()


@router.post("/registro/medico", auth=None, response={201: schemas.UsuarioOut, 422: dict})
def registrar_medico(request, payload: schemas.RegistroMedicoIn):
    """Autoregistro público de Médico tratante (ESC-01).

    Al registrarse queda con sesión iniciada (criterio técnico derivado: ESC-01 no
    exige aprobación previa y acepta la matrícula declarada).
    """
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    try:
        usuario = services.registrar_medico(payload)
    except ValidationError as exc:
        # Datos inválidos, contraseña débil, especialidades inexistentes o duplicados
        return 422, {"detail": " ".join(exc.messages)}
    auth_login(request, usuario)
    return 201, usuario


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
        return 422, {"detail": " ".join(exc.messages)}
    update_session_auth_hash(request, user)
    return 200, {}


@router.get("/csrf-token", auth=None)
def csrf_token(request):
    get_token(request)
    return {"detail": "csrf cookie set"}


@router.get("/perfil", response={200: schemas.PerfilPacienteOut, 403: dict, 422: dict})
def obtener_perfil(request):
    """Obtiene el perfil del paciente autenticado (solo rol paciente)."""
    try:
        perfil = services.obtener_perfil_paciente(request.auth)
    except services.PermisoDenegado as exc:
        return 403, {"detail": str(exc)}
    except ValidationError as exc:
        return 422, {"detail": " ".join(exc.messages)}
    return 200, perfil


@router.patch("/perfil", response={200: schemas.PerfilPacienteOut, 403: dict, 422: dict})
def actualizar_perfil(request, payload: schemas.PerfilPacienteIn):
    """Actualiza datos de contacto del paciente (teléfono, email). Solo rol paciente."""
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    try:
        perfil = services.actualizar_perfil_paciente(
            request.auth,
            telefono=payload.telefono,
            email=payload.email,
        )
    except services.PermisoDenegado as exc:
        return 403, {"detail": str(exc)}
    except ValidationError as exc:
        return 422, {"detail": " ".join(exc.messages)}
    return 200, perfil
