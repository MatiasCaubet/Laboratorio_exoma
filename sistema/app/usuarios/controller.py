from typing import List, Union
from django.contrib.auth import login as auth_login, logout as auth_logout, update_session_auth_hash
from django.core.exceptions import ValidationError
from django.middleware.csrf import get_token
from django.conf import settings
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


@router.post("/login", auth=None, response={200: Union[schemas.UsuarioOut, schemas.Requiere2FAOut], 401: dict, 403: dict, 503: dict})
def login(request, payload: schemas.LoginIn):
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    user = services.autenticar(payload.login, payload.password)
    if not user:
        return 401, {"detail": "Credenciales inválidas"}
    
    # Si 2FA está deshabilitado o el rol no es Paciente, login directo
    if not services._segundo_factor_habilitado() or user.rol != 'paciente':
        auth_login(request, user)
        return 200, user
    
    # 2FA habilitado + rol Paciente: verificar dispositivo de confianza
    token = services.obtener_o_crear_token_dispositivo(request)
    token_hash = services._hash_token(token)
    
    if services.dispositivo_reconocido(user, token_hash):
        # Dispositivo conocido: login directo, renovar vigencia deslizante
        services.renovar_fecha_ultimo_uso(user, token_hash)
        auth_login(request, user)
        # Usar HttpResponse para poder setear cookie de dispositivo
        from django.http import HttpResponse
        response = HttpResponse(
            content=schemas.UsuarioOut.from_orm(user).model_dump_json(),
            content_type='application/json',
            status=200,
        )
        services.setear_cookie_dispositivo(response, token)
        return response
    
    # Dispositivo no reconocido: iniciar flujo 2FA
    try:
        intento, codigo = services.crear_intento_2fa(user, token_hash)
    except services.ErrorDeDominio as e:
        # Bloqueo activo o tope por hora
        return 403, {"detail": str(e)}
    
    # Enviar código por correo (async via transaction.on_commit)
    from django.db import transaction
    from notificaciones.services import enviar_codigo_2fa
    from usuarios.models import Persona
    
    persona = user.id_persona
    if not persona or not persona.correo:
        # No hay email para enviar código - error 503
        return 503, {"detail": "No hay email configurado para envío de código 2FA"}
    
    def _enviar():
        exito = enviar_codigo_2fa(
            destinatario_email=persona.correo,
            codigo=codigo,
            intento_id=intento.id_intento,
            n_envio=1,
        )
        if not exito:
            services._marcar_envio_fallido(intento)
    
    transaction.on_commit(_enviar)
    
    # Setea cookie HttpOnly con token de dispositivo
    auth_login(request, user)
    response_data = schemas.Requiere2FAOut(requiere_2fa=True)
    # Usar HttpResponse para poder setear cookie
    from django.http import HttpResponse
    response = HttpResponse(
        content=response_data.model_dump_json(),
        content_type='application/json',
        status=200,
    )
    services.setear_cookie_dispositivo(response, token)
    return response


@router.post("/login/2fa/validar", auth=None, response={200: schemas.UsuarioOut, 400: dict, 403: dict, 429: dict})
def validar_codigo_2fa(request, payload: schemas.Codigo2FAIn):
    """Valida el código 2FA enviado por correo.
    
    Requiere sesión autenticada (login previo exitoso que retornó requiere_2fa=true).
    El token de dispositivo viene en cookie HttpOnly.
    """
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    
    # Verificar que el usuario esté autenticado
    if not request.user.is_authenticated:
        return 401, {"detail": "Sesión no válida"}
    
    user = request.user
    # Solo aplicar 2FA para Paciente con feature habilitado
    if not services._segundo_factor_habilitado() or user.rol != 'paciente':
        return 400, {"detail": "2FA no requerido para este usuario"}
    
    token = request.COOKIES.get('dispositivo_token')
    if not token:
        return 400, {"detail": "Token de dispositivo no encontrado"}
    
    token_hash = services._hash_token(token)
    codigo = payload.codigo
    
    ok, codigo_error, msg, intento = services.validar_codigo_2fa(user, token_hash, codigo)
    
    if ok:
        # Éxito: registrar dispositivo de confianza (ESC-05 registration at password change completion)
        # NOTA: El registro ESC-05 se hace al completar cambio de contraseña, no aquí
        services.registrar_dispositivo_confianza(user, token_hash)
        # Renovar fecha último uso (vigencia deslizante)
        services.renovar_fecha_ultimo_uso(user, token_hash)
        # Retornar usuario logueado
        return 200, user
    
    # Mapear códigos de error a HTTP status
    if codigo_error == services.CodigoError2FA.CODIGO_INVALIDO:
        return 400, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.CODIGO_VENCIDO:
        return 400, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.SESION_INVALIDA:
        return 400, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.INTENTOS_AGOTADOS:
        return 429, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.BLOQUEO_TEMPORAL:
        return 429, {"detail": msg}
    else:
        return 400, {"detail": msg or "Error validando código"}


@router.post("/login/2fa/reenviar", auth=None, response={200: schemas.Codigo2FAOut, 400: dict, 403: dict, 429: dict})
def reenviar_codigo_2fa(request, payload: schemas.ReenviarCodigoIn):
    """Reenvía el código 2FA al correo del paciente.
    
    Requiere sesión autenticada (login previo exitoso que retornó requiere_2fa=true).
    El token de dispositivo viene en cookie HttpOnly.
    """
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    
    # Verificar que el usuario esté autenticado
    if not request.user.is_authenticated:
        return 401, {"detail": "Sesión no válida"}
    
    user = request.user
    # Solo aplicar 2FA para Paciente con feature habilitado
    if not services._segundo_factor_habilitado() or user.rol != 'paciente':
        return 400, {"detail": "2FA no requerido para este usuario"}
    
    token = request.COOKIES.get('dispositivo_token')
    if not token:
        return 400, {"detail": "Token de dispositivo no encontrado"}
    
    token_hash = services._hash_token(token)
    
    ok, codigo_error, msg, intento, codigo = services.reenviar_codigo_2fa(user, token_hash)
    
    if ok:
        # Enviar código por correo (async via transaction.on_commit)
        from django.db import transaction
        from notificaciones.services import enviar_codigo_2fa
        from usuarios.models import Persona
        
        persona = user.id_persona
        if not persona or not persona.correo:
            # No hay email - marcar envío fallido
            services._marcar_envio_fallido(intento)
            return 503, {"detail": "No hay email configurado para envío de código 2FA"}
        
        n_envio = intento.reenvios  # número de reenvío actual (1, 2, o 3)
        
        def _enviar():
            exito = enviar_codigo_2fa(
                destinatario_email=persona.correo,
                codigo=codigo,
                intento_id=intento.id_intento,
                n_envio=n_envio,
            )
            if not exito:
                services._marcar_envio_fallido(intento)
            else:
                # Persistir cambios del intento (código HMAC, expiración, reenvios, último_reenvio)
                intento.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])
        
        transaction.on_commit(_enviar)
        
        return 200, schemas.Codigo2FAOut(exito=True, mensaje="Código reenviado")
    
    # Mapear códigos de error a HTTP status
    if codigo_error == services.CodigoError2FA.REENVIO_NO_DISPONIBLE:
        return 429, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.TOPE_HORA:
        return 429, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.BLOQUEO_TEMPORAL:
        return 429, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.SESION_INVALIDA:
        return 400, {"detail": msg}
    else:
        return 400, {"detail": msg or "Error reenviando código"}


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
