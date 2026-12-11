import logging
from typing import List, Union
from django.contrib.auth import login as auth_login, logout as auth_logout, update_session_auth_hash
from django.core.exceptions import ValidationError
from django.middleware.csrf import get_token
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from ninja.utils import check_csrf
from ninja.errors import HttpError
from ninja import Router
from ninja.security import django_auth
from . import schemas, services
from .models import DispositivoConfianza

router = Router(tags=["usuarios"], auth=django_auth)

logger = logging.getLogger(__name__)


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


@router.get("/provincias/disponibles", response=List[schemas.ProvinciaOut])
def listar_provincias_disponibles(request):
    """D-33: Provincias sin Transportista, solo para el Administrativo."""
    return services.listar_provincias_disponibles(request.auth)


@router.post("/registro/transportista", response={201: schemas.UsuarioOut, 422: dict})
def registrar_transportista(request, payload: schemas.RegistroTransportistaIn):
    """D-33: alta de Transportista por el Administrativo, con contraseña inicial de primer acceso."""
    try:
        usuario = services.registrar_transportista(request.auth, payload)
    except ValidationError as exc:
        return 422, {"detail": " ".join(exc.messages)}
    return 201, usuario


@router.post("/registro/usuario", response={201: schemas.UsuarioOut, 422: dict})
def registrar_usuario(request, payload: schemas.AltaUsuarioIn):
    """D-47: alta de Gerente médico, Transportista, Bioinformático o Director/a por el Administrativo, con
    contraseña inicial que se cambia en el primer acceso."""
    try:
        usuario = services.registrar_usuario_interno(request.auth, payload)
    except ValidationError as exc:
        return 422, {"detail": " ".join(exc.messages)}
    return 201, usuario


@router.post("/login", auth=None, response={200: Union[schemas.UsuarioOut, schemas.Requiere2FAOut], 400: dict, 401: dict, 403: dict, 429: dict, 503: dict})
def login(request, payload: schemas.LoginIn):
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    user = services.autenticar(payload.login, payload.password)
    if not user:
        return 401, {"detail": "Credenciales inválidas"}
    
    # Si 2FA está deshabilitado, login directo
    if not services._segundo_factor_habilitado():
        auth_login(request, user)
        return 200, user

    # 2FA habilitado: verificar dispositivo de confianza
    persona = user.id_persona
    if not persona or not persona.correo:
        logger.warning(
            "Usuario %s sin correo para 2FA: revisar check_usuarios_sin_correo",
            user.id_usuario,
        )
        auth_login(request, user)
        return 200, user

    # Primer acceso / dispositivo nuevo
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
    except services.Error2FA as e:
        # Bloqueo activo, tope por hora o correo faltante
        if e.codigo_error == services.CodigoError2FA.BLOQUEO_TEMPORAL:
            return 403, {"detail": str(e)}
        elif e.codigo_error == services.CodigoError2FA.TOPE_HORA:
            return 429, {"detail": str(e)}
        elif e.codigo_error == services.CodigoError2FA.CODIGO_SIN_CORREO:
            return 400, {"detail": str(e)}
        return 403, {"detail": str(e)}

    # Enviar código por correo SÍNCRONO
    from notificaciones.services import enviar_codigo_2fa
    huella = intento.codigo_hmac[:8]
    exito = enviar_codigo_2fa(
        destinatario_email=persona.correo,
        codigo=codigo,
        intento_id=intento.id_intento,
        n_envio=1,
        huella=huella,
    )
    if not exito:
        services._marcar_envio_fallido(intento)
        return 503, {"detail": "Error enviando código 2FA"}

    # Setea cookie HttpOnly con token de dispositivo (SIN auth_login)
    ahora = timezone.now()
    expira_en_segundos = services._segundos_restantes(intento.expiracion, ahora)
    reenvio_en_segundos = services._segundos_restantes(
        (intento.ultimo_reenvio or intento.fecha_creacion) + timedelta(minutes=services._reenvio_intervalo_min()),
        ahora,
    )
    response_data = schemas.Requiere2FAOut(
        requiere_2fa=True,
        expira_en_segundos=expira_en_segundos,
        reenvio_en_segundos=reenvio_en_segundos,
    )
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
@transaction.atomic
def validar_codigo_2fa(request, payload: schemas.Codigo2FAIn):
    """Valida el código 2FA enviado por correo.
    
    No requiere sesión (auth=None); el usuario se obtiene del Intento2FA via cookie.
    El token de dispositivo viene en cookie HttpOnly.
    """
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    
    token = request.COOKIES.get('dispositivo_token')
    if not token:
        return 400, {"detail": "Token de dispositivo no encontrado"}
    
    token_hash = services._hash_token(token)
    codigo = payload.codigo
    
    # Buscar el intento para obtener el usuario (no usado, mismo token_hash)
    from usuarios.models import Intento2FA
    from django.utils import timezone
    try:
        intento = (
            Intento2FA.objects.select_for_update()
            .filter(token_hash=token_hash, usado=False)
            .order_by('-fecha_creacion')
            .first()
        )
        if intento is None:
            raise Intento2FA.DoesNotExist
    except Intento2FA.DoesNotExist:
        return 400, {"detail": "Sesión 2FA inválida o expirada. Vuelva a iniciar sesión."}
    
    user = intento.id_usuario
    
    # Solo aplicar 2FA para Paciente con feature habilitado
    if not services._segundo_factor_habilitado():
        return 400, {"detail": "2FA no requerido para este usuario"}
    
    ok, codigo_error, msg, intento_val = services.validar_codigo_2fa(user, token_hash, codigo)
    
    if ok:
        # Éxito: registrar dispositivo de confianza + auth_login (backend explícito) + cookie renovada
        services.registrar_dispositivo_confianza(user, token_hash)
        services.renovar_fecha_ultimo_uso(user, token_hash)
        from django.contrib.auth import login as auth_login
        auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        return 200, user
    
    # Mapear códigos de error a HTTP status
    if codigo_error in (services.CodigoError2FA.CODIGO_INVALIDO,
                         services.CodigoError2FA.CODIGO_VENCIDO,
                         services.CodigoError2FA.SESION_INVALIDA):
        return 400, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.BLOQUEO_TEMPORAL:
        return 403, {"detail": msg}
    elif codigo_error in (services.CodigoError2FA.INTENTOS_AGOTADOS,
                           services.CodigoError2FA.TOPE_HORA):
        return 429, {"detail": msg}
    else:
        return 400, {"detail": msg or "Error validando código"}


@router.post("/login/2fa/reenviar", auth=None, response={200: schemas.Codigo2FAOut, 400: dict, 403: dict, 429: dict, 503: dict})
@transaction.atomic
def reenviar_codigo_2fa(request, payload: schemas.ReenviarCodigoIn):
    """Reenvía el código 2FA al correo del paciente.
    
    No requiere sesión (auth=None); el usuario se obtiene del Intento2FA via cookie.
    El token de dispositivo viene en cookie HttpOnly.
    """
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    
    token = request.COOKIES.get('dispositivo_token')
    if not token:
        return 400, {"detail": "Token de dispositivo no encontrado"}
    
    token_hash = services._hash_token(token)
    
    # Buscar el intento para obtener el usuario (no usado, mismo token_hash)
    from usuarios.models import Intento2FA
    try:
        intento = (
            Intento2FA.objects.select_for_update()
            .filter(token_hash=token_hash, usado=False)
            .order_by('-fecha_creacion')
            .first()
        )
        if intento is None:
            raise Intento2FA.DoesNotExist
    except Intento2FA.DoesNotExist:
        return 400, {"detail": "Sesión 2FA inválida o expirada. Vuelva a iniciar sesión."}
    
    user = intento.id_usuario
    
    # Solo aplicar 2FA para Paciente con feature habilitado
    if not services._segundo_factor_habilitado():
        return 400, {"detail": "2FA no requerido para este usuario"}
    
    ok, codigo_error, msg, intento_reenv, codigo = services.reenviar_codigo_2fa(user, token_hash)
    
    if ok:
        # Enviar código por correo SÍNCRONO
        from notificaciones.services import enviar_codigo_2fa
        from usuarios.models import Persona
        
        persona = user.id_persona
        if not persona or not persona.correo:
            services._marcar_envio_fallido(intento)
            return 503, {"detail": "No hay email configurado para envío de código 2FA"}
        
        n_envio = intento_reenv.reenvios
        huella = intento_reenv.codigo_hmac[:8]
        exito = enviar_codigo_2fa(
            destinatario_email=persona.correo,
            codigo=codigo,
            intento_id=intento.id_intento,
            n_envio=n_envio,
            huella=huella,
        )
        if not exito:
            services._marcar_envio_fallido(intento)
            return 503, {"detail": "Error reenviando código 2FA"}
        
        # Persistir cambios del intento
        intento_reenv.save(update_fields=['codigo_hmac', 'expiracion', 'reenvios', 'ultimo_reenvio', 'envio_fallido', 'fecha_actualizacion'])

        ahora = timezone.now()
        expira_en_segundos = services._segundos_restantes(intento_reenv.expiracion, ahora)
        reenvio_en_segundos = services._segundos_restantes(
            (intento_reenv.ultimo_reenvio or intento_reenv.fecha_creacion) + timedelta(minutes=services._reenvio_intervalo_min()),
            ahora,
        )
        return 200, schemas.Codigo2FAOut(
            exito=True,
            mensaje="Código reenviado",
            expira_en_segundos=expira_en_segundos,
            reenvio_en_segundos=reenvio_en_segundos,
        )
    
    # Mapear códigos de error a HTTP status
    if codigo_error in (services.CodigoError2FA.REENVIO_NO_DISPONIBLE,
                         services.CodigoError2FA.TOPE_HORA):
        return 429, {"detail": msg}
    elif codigo_error == services.CodigoError2FA.BLOQUEO_TEMPORAL:
        return 403, {"detail": msg}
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
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    # Primer cambio vs cambio posterior (flag debe_cambiar_contrasena)
    es_primer_cambio = request.auth.debe_cambiar_contrasena
    try:
        user = services.cambiar_contrasena(request.auth, payload.password_actual, payload.password_nueva)
    except ValidationError as exc:
        return 422, {"detail": " ".join(exc.messages)}
    update_session_auth_hash(request, user)
    # ESC-05: manejar dispositivo de confianza al cambiar contraseña
    if services._segundo_factor_habilitado():
        token = request.COOKIES.get('dispositivo_token')
        if token:
            token_hash = services._hash_token(token)
            services.manejar_dispositivos_cambio_contrasena(user, token_hash, es_primer_cambio)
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
    usuario = request.auth
    # Capturar email anterior para detectar cambios
    email_anterior = usuario.id_persona.correo if usuario.id_persona else None
    try:
        perfil = services.actualizar_perfil_paciente(
            usuario,
            telefono=payload.telefono,
            email=payload.email,
        )
    except services.PermisoDenegado as exc:
        return 403, {"detail": str(exc)}
    except ValidationError as exc:
        return 422, {"detail": " ".join(exc.messages)}
    # Regla de seguridad: cambio de email borra dispositivos de confianza
    # (excepto setup inicial ESC-05, que se maneja en cambiar-contrasena)
    email_nuevo = payload.email
    if email_nuevo is not None and email_anterior != email_nuevo:
        services.borrar_dispositivos_confianza(usuario)
    return 200, perfil


@router.get("/login/2fa/dispositivos", response={200: List[schemas.DispositivoConfianzaOut], 403: dict})
def listar_dispositivos_confianza(request):
    """Lista dispositivos de confianza del usuario autenticado."""
    usuario = request.auth
    # Cualquier usuario autenticado puede ver sus dispositivos de confianza
    vigencia = timezone.now() - timedelta(days=services._vigencia_dias())
    dispositivos = DispositivoConfianza.objects.filter(
        id_usuario=usuario,
        activo=True,
        fecha_ultimo_uso__gte=vigencia,
    ).order_by('-fecha_ultimo_uso')
    resultado = []
    for d in dispositivos:
        resultado.append(schemas.DispositivoConfianzaOut(
            id_dispositivo=d.id_dispositivo,
            nombre_legible=d.nombre_legible,
            fecha_ultimo_uso=d.fecha_ultimo_uso.isoformat(),
            activo=d.activo,
            huella=d.token_hash[-8:] if d.token_hash else '',
        ))
    return 200, resultado


@router.delete("/login/2fa/dispositivos/{id_dispositivo}", response={200: dict, 403: dict, 404: dict})
def revocar_dispositivo_confianza(request, id_dispositivo: int):
    """Revoca (desactiva) un dispositivo de confianza específico."""
    if check_csrf(request) is not None:
        raise HttpError(403, "CSRF inválido o ausente")
    usuario = request.auth
    # Cualquier usuario autenticado puede revocar sus dispositivos
    try:
        dispositivo = DispositivoConfianza.objects.get(
            id_dispositivo=id_dispositivo,
            id_usuario=usuario,
            activo=True,
        )
    except DispositivoConfianza.DoesNotExist:
        return 404, {"detail": "Dispositivo no encontrado"}
    dispositivo.activo = False
    dispositivo.fecha_actualizacion = timezone.now()
    dispositivo.save(update_fields=['activo', 'fecha_actualizacion'])
    return 200, {"detail": "Dispositivo revocado"}
