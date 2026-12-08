from datetime import timedelta
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction, IntegrityError
from django.db.models import F
from django.utils import timezone
from config.errores import ConflictoDeDominio, PermisoDenegado, ErrorDeDominio, ErrorDeIntegracion, RecursoNoEncontrado
from .models import Usuario, Persona, Rol, Especialidad, Declara, DispositivoConfianza, Intento2FA
from pacientes.models import Paciente
from estudios.models import Estudio
from gestion_economica.models import ObraSocial
import hashlib
import hmac
import math
import secrets
from django.conf import settings


def requiere_rol(actor, *roles: str) -> None:
    if (not getattr(actor, 'is_authenticated', False)
            or getattr(getattr(actor, 'id_rol', None), 'nombre', None) not in roles):
        raise PermisoDenegado("Operación no permitida para el rol del usuario.")


MENSAJE_CUENTA_EXISTENTE = "El login o el email ya están registrados"


def normalizar_email(email):
    """Recorta y pasa a minúsculas; devuelve None si queda vacío."""
    if email is None:
        return None
    return email.strip().lower() or None


def validar_formato_email(email):
    try:
        validate_email(email)
    except ValidationError:
        raise ValidationError("Formato de email inválido")


def autenticar(login: str, password: str):
    return authenticate(username=login, password=password)


def obtener_usuario_actual(usuario):
    return Usuario.objects.filter(pk=usuario.pk).first()


@transaction.atomic
def cambiar_contrasena(usuario: Usuario, password_actual: str, password_nueva: str):
    actualizado = Usuario.objects.select_for_update().get(pk=usuario.pk)
    if not actualizado.check_password(password_actual):
        raise PermisoDenegado("Contraseña actual incorrecta")
    validate_password(password_nueva, actualizado)
    actualizado.set_password(password_nueva)
    actualizado.debe_cambiar_contrasena = False
    actualizado.save(update_fields=['password', 'debe_cambiar_contrasena', 'fecha_actualizacion'])
    return actualizado


def manejar_dispositivos_cambio_contrasena(usuario: Usuario, token_hash: str, es_primer_cambio: bool):
    """ESC-05: al cambiar contraseña, registra el dispositivo solo en el primer cambio;
    en cambios posteriores borra los dispositivos de confianza (mismo criterio que
    el cambio de correo en actualizar_perfil: todos los activos)."""
    if es_primer_cambio:
        registrar_dispositivo_confianza(usuario, token_hash)
        renovar_fecha_ultimo_uso(usuario, token_hash)
    else:
        borrar_dispositivos_confianza(usuario)


def listar_especialidades():
    """Devuelve todas las especialidades ordenadas por nombre."""
    return Especialidad.objects.all().order_by('nombre')


def listar_medicos():
    """Lista usuarios con rol 'Médico tratante' para asignación de cupones."""
    return Usuario.objects.filter(id_rol__nombre="Médico tratante").select_related("id_persona").order_by(
        "id_persona__apellido", "id_persona__nombre"
    )


@transaction.atomic
def registrar_medico(data):
    """
    Registra un nuevo médico:
    - Crea Persona con datos personales
    - Crea Usuario con rol 'Médico tratante', matrícula y debe_cambiar_contrasena=False
    - Asocia especialidades (validando IDs)
    Valida duplicados (login, email) y especialidades inexistentes.
    """
    # Validar especialidades (sin duplicados, conservando el orden)
    especialidades_ids = list(dict.fromkeys(data.especialidades or []))
    if not especialidades_ids:
        raise ValidationError("Debe seleccionar al menos una especialidad")

    especialidades = list(Especialidad.objects.filter(id_especialidad__in=especialidades_ids))
    if len(especialidades) != len(especialidades_ids):
        ids_encontrados = {e.id_especialidad for e in especialidades}
        ids_invalidos = [eid for eid in especialidades_ids if eid not in ids_encontrados]
        raise ValidationError(f"Especialidad(es) no encontrada(s): {ids_invalidos}")

    # Datos obligatorios de ESC-01 ep. 1-3 (que el teléfono sea obligatorio es criterio
    # técnico derivado: ESC-01 lo registra pero no lo califica).
    campos = {
        'matricula': 'La matrícula',
        'nombre': 'El nombre',
        'apellido': 'El apellido',
        'telefono': 'El teléfono',
        'login': 'El login',
    }
    valores = {}
    for campo, etiqueta in campos.items():
        valor = (getattr(data, campo) or '').strip()
        if not valor:
            raise ValidationError(f"{etiqueta} es obligatorio")
        valores[campo] = valor

    email = normalizar_email(data.email)
    if not email:
        raise ValidationError("El email es obligatorio")
    validar_formato_email(email)

    # Validar duplicados ANTES de crear nada. Mensaje único para login y email: no revela
    # cuál de los dos ya existe (mitiga la enumeración de cuentas; el rate limiting sigue pendiente).
    if (Usuario.objects.filter(login=valores['login']).exists()
            or Persona.objects.filter(correo__iexact=email).exists()):
        raise ValidationError(MENSAJE_CUENTA_EXISTENTE)

    # Obtener rol Médico tratante
    try:
        rol_medico = Rol.objects.get(nombre="Médico tratante")
    except Rol.DoesNotExist:
        raise ValidationError("Rol 'Médico tratante' no configurado")

    # Misma política de contraseñas que cambiar_contrasena (AUTH_PASSWORD_VALIDATORS)
    validate_password(data.password, Usuario(login=valores['login']))

    # Crear Persona y Usuario. Si una carrera concurrente viola una restricción única,
    # @transaction.atomic revierte todo; no se borra nada a mano.
    try:
        with transaction.atomic():
            persona = Persona.objects.create(
                nombre=valores['nombre'],
                apellido=valores['apellido'],
                telefono=valores['telefono'],
                correo=email,
            )
            usuario = Usuario.objects.create_user(
                login=valores['login'],
                password=data.password,
                id_rol=rol_medico,
                id_persona=persona,
                matricula=valores['matricula'],
                debe_cambiar_contrasena=False,
            )
    except IntegrityError:
        raise ValidationError(MENSAJE_CUENTA_EXISTENTE)

    # Asociar especialidades
    for esp in especialidades:
        Declara.objects.create(id_usuario=usuario, id_especialidad=esp)

    return usuario


def listar_provincias_disponibles(actor):
    """D-33: Provincias que todavía no tienen un Transportista asignado."""
    from usuarios.roles import ADMINISTRATIVO
    from extracciones.models import Provincia

    requiere_rol(actor, ADMINISTRATIVO)
    return Provincia.objects.filter(id_usuario__isnull=True).order_by("nombre")


def _roles_alta_interna():
    from usuarios.roles import BIOINFORMATICO, DIRECTOR, GERENTE_MEDICO, TRANSPORTISTA
    return (GERENTE_MEDICO, TRANSPORTISTA, BIOINFORMATICO, DIRECTOR)


@transaction.atomic
def registrar_usuario_interno(actor, data):
    """D-47 (P-09 provisorio, 2026-12-08): el Administrativo da de alta Gerentes médicos, Transportistas,
    Bioinformáticos y Directores/as. No crea Administrativos (criterio técnico: se crean por superusuario o comando),
    ni Pacientes (los crea el Médico, ESC-03) ni Médicos tratantes (autorregistro, ESC-01).

    Igual que D-33 para todos: la contraseña inicial la elige el Administrativo, queda hasheada, no se envía por
    correo y se cambia en el primer acceso. Solo el Transportista lleva una Provincia libre, bloqueada para impedir
    asignaciones concurrentes duplicadas (S07)."""
    from config.errores import DatosInvalidos
    from usuarios.roles import ADMINISTRATIVO, TRANSPORTISTA
    from extracciones.models import Provincia

    requiere_rol(actor, ADMINISTRATIVO)
    if data.rol not in _roles_alta_interna():
        raise DatosInvalidos("El Administrativo no puede dar de alta usuarios con ese rol.")
    es_transportista = data.rol == TRANSPORTISTA
    if es_transportista and data.id_provincia is None:
        raise ValidationError("La provincia es obligatoria para el Transportista")
    if not es_transportista and data.id_provincia is not None:
        raise ValidationError("La provincia solo corresponde al Transportista")
    campos = {
        "login": "El login", "nombre": "El nombre", "apellido": "El apellido",
        "telefono": "El teléfono", "password": "La contraseña inicial",
    }
    valores = {}
    for campo, etiqueta in campos.items():
        valor = (getattr(data, campo) or "").strip()
        if not valor:
            raise ValidationError(f"{etiqueta} es obligatorio")
        valores[campo] = valor
    email = normalizar_email(data.email)
    if not email:
        raise ValidationError("El email es obligatorio")
    validar_formato_email(email)
    validate_password(data.password, Usuario(login=valores["login"]))
    if Usuario.objects.filter(login=valores["login"]).exists() or Persona.objects.filter(correo__iexact=email).exists():
        raise ConflictoDeDominio(MENSAJE_CUENTA_EXISTENTE)

    provincia = None
    if es_transportista:
        provincia = Provincia.objects.select_for_update().filter(pk=data.id_provincia).first()
        if provincia is None:
            raise RecursoNoEncontrado("La provincia indicada no existe.")
        if provincia.id_usuario_id is not None:
            raise ConflictoDeDominio("La provincia ya tiene un Transportista asignado.")
    rol = Rol.objects.filter(nombre=data.rol).first()
    if rol is None:
        raise ErrorDeDominio(f"El rol {data.rol} no está configurado.")
    try:
        with transaction.atomic():
            persona = Persona.objects.create(
                nombre=valores["nombre"], apellido=valores["apellido"],
                telefono=valores["telefono"], correo=email,
            )
            usuario = Usuario.objects.create_user(
                login=valores["login"], password=data.password,
                id_rol=rol, id_persona=persona, debe_cambiar_contrasena=True,
            )
            if provincia is not None:
                provincia.id_usuario = usuario
                provincia.save(update_fields=["id_usuario", "fecha_actualizacion"])
    except IntegrityError:
        raise ConflictoDeDominio(MENSAJE_CUENTA_EXISTENTE)
    return usuario


def registrar_transportista(actor, data):
    """D-33: el Administrativo crea un Transportista con una única Provincia libre. Desde D-47 es un caso de
    `registrar_usuario_interno`; el endpoint se conserva por compatibilidad."""
    from types import SimpleNamespace
    from usuarios.roles import TRANSPORTISTA
    return registrar_usuario_interno(actor, SimpleNamespace(
        rol=TRANSPORTISTA, login=data.login, password=data.password, nombre=data.nombre, apellido=data.apellido,
        telefono=data.telefono, email=data.email, id_provincia=data.id_provincia))


def obtener_perfil_paciente(usuario: Usuario) -> dict:
    """
    Obtiene el perfil completo del paciente autenticado.
    Incluye datos personales (solo lectura), contacto (editable) y obra social (solo lectura).
    Valida que el usuario tenga rol 'paciente'.
    """
    if usuario.rol != 'paciente':
        raise PermisoDenegado("Solo pacientes pueden acceder a este perfil")

    persona = usuario.id_persona
    if not persona:
        raise ValidationError("Usuario sin datos de persona asociados")

    # Obtener paciente asociado
    try:
        paciente = Paciente.objects.get(id_usuario=usuario)
    except Paciente.DoesNotExist:
        raise ValidationError("Perfil de paciente no encontrado")

    # Obtener obra social del estudio más reciente (si existe)
    obra_social_nombre = None
    estudio_reciente = Estudio.objects.filter(id_paciente=paciente).order_by('-fecha_creacion').first()
    if estudio_reciente and estudio_reciente.id_obra_social:
        obra_social_nombre = estudio_reciente.id_obra_social.nombre

    return {
        'dni': persona.dni or '',
        'nombre': persona.nombre,
        'apellido': persona.apellido,
        'fecha_nacimiento': paciente.fecha_nacimiento.isoformat() if paciente.fecha_nacimiento else '',
        'telefono': persona.telefono,
        'email': persona.correo,
        'obra_social': obra_social_nombre,
    }


@transaction.atomic
def actualizar_perfil_paciente(usuario: Usuario, telefono: str = None, email: str = None) -> dict:
    """
    Actualiza los datos de contacto del paciente (teléfono y/o email).
    Valida email duplicado y formato.
    """
    if usuario.rol != 'paciente':
        raise PermisoDenegado("Solo pacientes pueden actualizar su perfil")

    persona = usuario.id_persona
    if not persona:
        raise ValidationError("Usuario sin datos de persona asociados")

    # Email: None lo deja sin cambios; no se puede vaciar porque es el canal de
    # credenciales y Avisos al Paciente (ESC-03 ep. 13, ESC-05 ep. 1, P-30).
    # Criterio técnico derivado.
    if email is not None:
        email = normalizar_email(email)
        if not email:
            raise ValidationError("El email es obligatorio")
        validar_formato_email(email)
        # Verificar duplicado (excluyendo el propio usuario)
        if Persona.objects.filter(correo__iexact=email).exclude(pk=persona.pk).exists():
            raise ValidationError("El email ya está registrado por otro usuario")
        persona.correo = email

    # Teléfono: None lo deja sin cambios; "" lo vacía.
    if telefono is not None:
        persona.telefono = telefono.strip() or None

    try:
        with transaction.atomic():
            persona.save(update_fields=['correo', 'telefono', 'fecha_actualizacion'])
    except IntegrityError:
        raise ValidationError("El email ya está registrado por otro usuario")

    # Retornar perfil actualizado
    return obtener_perfil_paciente(usuario)


# ==============================================================================
# Segundo Factor (2FA) — t-3-12-5
# ==============================================================================

from enum import Enum


class CodigoError2FA(str, Enum):
    """Códigos de error estandarizados para 2FA."""
    SESION_INVALIDA = "SESION_INVALIDA"
    CODIGO_INVALIDO = "CODIGO_INVALIDO"
    INTENTOS_AGOTADOS = "INTENTOS_AGOTADOS"
    REENVIO_NO_DISPONIBLE = "REENVIO_NO_DISPONIBLE"
    TOPE_HORA = "TOPE_HORA"
    BLOQUEO_TEMPORAL = "BLOQUEO_TEMPORAL"
    CODIGO_VENCIDO = "CODIGO_VENCIDO"
    CODIGO_SIN_CORREO = "CODIGO_SIN_CORREO"


class Error2FA(ErrorDeDominio):
    """Excepción de 2FA con código de error estructurado."""
    def __init__(self, mensaje: str, codigo_error: CodigoError2FA):
        super().__init__(mensaje)
        self.codigo_error = codigo_error


# Constantes de 2FA (no configurables por entorno, salvo intervalo reenvío para tests)
CODIGO_2FA_LONGITUD = 6
CODIGO_2FA_INTENTOS_MAX = 5
CODIGO_2FA_REENVIOS_MAX = 3
CODIGO_2FA_VENTANA_REENVIO_MIN = 60


def _reenvio_intervalo_min() -> int:
    """Intervalo mínimo entre reenvíos (min). En tests se puede poner 0."""
    return getattr(settings, 'SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN', 5)


def _obtener_clave_hmac() -> bytes:
    """Deriva clave HMAC-SHA256 de DJANGO_SECRET_KEY (32 bytes)."""
    secret = getattr(settings, 'SECRET_KEY', '') or ''
    return hmac.new(secret.encode(), b'2fa-codigo', hashlib.sha256).digest()[:32]


def _hash_token(token: str) -> str:
    """SHA-256 hex del token de dispositivo."""
    return hashlib.sha256(token.encode()).hexdigest()


def _generar_token_dispositivo() -> str:
    """Token aleatorio criptográfico (32 bytes, URL-safe)."""
    return secrets.token_urlsafe(32)


def _generar_codigo_2fa() -> str:
    """Código numérico de 6 dígitos."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _calcular_hmac_codigo(codigo: str) -> str:
    """HMAC-SHA256 hex del código."""
    clave = _obtener_clave_hmac()
    return hmac.new(clave, codigo.encode(), hashlib.sha256).hexdigest()


def _verificar_hmac_codigo(codigo: str, hmac_esperado: str) -> bool:
    """Compara HMAC del código con valor esperado (timing-safe)."""
    hmac_calculado = _calcular_hmac_codigo(codigo)
    return hmac.compare_digest(hmac_calculado, hmac_esperado)


def _obtener_config_2fa(nombre: str, default):
    """Lee setting SEGUNDO_FACTOR_* con fallback a default."""
    return getattr(settings, nombre, default)


def _segundo_factor_habilitado() -> bool:
    return _obtener_config_2fa('SEGUNDO_FACTOR_HABILITADO', False)


def _vigencia_dias() -> int:
    return _obtener_config_2fa('SEGUNDO_FACTOR_VIGENCIA_DIAS', 30)


def _expiracion_min() -> int:
    return _obtener_config_2fa('SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN', 15)


def _tope_hora() -> int:
    return _obtener_config_2fa('SEGUNDO_FACTOR_TOPE_HORA', 10)


def _bloqueo_min() -> int:
    return _obtener_config_2fa('SEGUNDO_FACTOR_BLOQUEO_MIN', 15)


def _segundos_restantes(futuro, ahora) -> int:
    """Segundos enteros entre `ahora` y `futuro`, mínimo 0, redondeado hacia arriba."""
    return max(0, int(math.ceil((futuro - ahora).total_seconds())))


@transaction.atomic
def _marcar_intentos_anteriores_usados(usuario: Usuario, token_hash: str) -> None:
    """Marca usado=True los Intento2FA previos sin usar del mismo (usuario, token_hash)."""
    Intento2FA.objects.filter(
        id_usuario=usuario,
        token_hash=token_hash,
        usado=False,
    ).update(usado=True, fecha_actualizacion=timezone.now())


def _hay_bloqueo_activo(usuario: Usuario) -> tuple[bool, str | None]:
    """
    Verifica si hay bloqueo temporal activo para el usuario.
    Retorna (hay_bloqueo, mensaje_con_tiempo_restante).
    El bloqueo afecta a cualquier intento del usuario (no solo al token actual).
    """
    ahora = timezone.now()
    bloqueo = Intento2FA.objects.filter(
        id_usuario=usuario,
        bloqueado_hasta__gt=ahora,
    ).order_by('-bloqueado_hasta').first()
    if bloqueo:
        minutos = int((bloqueo.bloqueado_hasta - ahora).total_seconds() / 60) + 1
        return True, f"Acceso bloqueado temporalmente, intente en {minutos} minutos"
    return False, None


def _contar_codigos_ultima_hora(usuario: Usuario) -> int:
    """
    Cuenta códigos generados en la última hora para el usuario.
    Suma (1 + reenvios) de Intento2FA con envio_fallido=False.
    """
    hace_una_hora = timezone.now() - timedelta(hours=1)
    intentos = Intento2FA.objects.filter(
        id_usuario=usuario,
        fecha_creacion__gte=hace_una_hora,
        envio_fallido=False,
    )
    total = 0
    for i in intentos:
        total += 1 + i.reenvios
    return total


@transaction.atomic
def crear_intento_2fa(usuario: Usuario, token_hash: str) -> tuple[Intento2FA, str]:
    """
    Crea un Intento2FA para el usuario y token_hash.
    - Bloquea fila de Usuario para serializar logins concurrentes del mismo usuario
    - Marca usados los intentos previos sin usar del mismo (usuario, token_hash)
    - Genera código, HMAC, expiración
    - Verifica tope por hora y bloqueo activo ANTES de crear
    - Retorna (Intento2FA creado, código en claro) — código solo en memoria, nunca guardado ni logueado
    - Lanza Error2FA con codigo_error = BLOQUEO_TEMPORAL o TOPE_HORA
    """
    # Serializar logins concurrentes del mismo usuario
    Usuario.objects.select_for_update().get(pk=usuario.pk)

    # Verificar bloqueo activo (cualquier fila del usuario)
    hay_bloqueo, msg = _hay_bloqueo_activo(usuario)
    if hay_bloqueo:
        raise Error2FA(msg, CodigoError2FA.BLOQUEO_TEMPORAL)

    # Verificar tope por hora
    if _contar_codigos_ultima_hora(usuario) >= _tope_hora():
        raise Error2FA("Demasiados códigos solicitados", CodigoError2FA.TOPE_HORA)

    # Marcar intentos anteriores del mismo dispositivo como usados
    _marcar_intentos_anteriores_usados(usuario, token_hash)

    ahora = timezone.now()
    expiracion = ahora + timedelta(minutes=_expiracion_min())
    codigo = _generar_codigo_2fa()
    codigo_hmac = _calcular_hmac_codigo(codigo)

    intento = Intento2FA.objects.create(
        id_usuario=usuario,
        token_hash=token_hash,
        codigo_hmac=codigo_hmac,
        expiracion=expiracion,
        intentos_validacion=0,
        reenvios=0,
        usado=False,
        envio_fallido=False,
    )
    return intento, codigo


def _marcar_envio_fallido(intento: Intento2FA) -> None:
    """Marca el intento como envío fallido (excluido del conteo tope/hora)."""
    intento.envio_fallido = True
    intento.save(update_fields=['envio_fallido', 'fecha_actualizacion'])


@transaction.atomic
def validar_codigo_2fa(usuario: Usuario, token_hash: str, codigo: str) -> tuple[bool, CodigoError2FA | None, str | None, Intento2FA | None]:
    """
    Valida el código 2FA para (usuario, token_hash).
    - Incremento condicional atómico de intentos ANTES de comparar HMAC
    - Bloqueo en el 5to error (intentos_validacion llega a 5)
    - En éxito, marca usado=True con filter().update() y verifica fila afectada
    - Retorna (exito, codigo_error, mensaje_error, intento)
    """
    ahora = timezone.now()

    # Buscar intento (no usado, mismo usuario y token_hash) - SIN filtro de expiración para detectar vencidos
    try:
        intento = Intento2FA.objects.select_for_update().get(
            id_usuario=usuario,
            token_hash=token_hash,
            usado=False,
        )
    except Intento2FA.DoesNotExist:
        # Opción simple: mensaje claro para volver a iniciar sesión
        return False, CodigoError2FA.SESION_INVALIDA, "Sesión 2FA inválida o expirada. Vuelva a iniciar sesión.", None

    # Verificar si vencido
    if intento.expiracion <= ahora:
        return False, CodigoError2FA.CODIGO_VENCIDO, "Código vencido, solicite reenvío.", intento

    # Verificar bloqueo en ESTE intento
    if intento.bloqueado_hasta and intento.bloqueado_hasta > ahora:
        minutos = int((intento.bloqueado_hasta - ahora).total_seconds() / 60) + 1
        return False, CodigoError2FA.BLOQUEO_TEMPORAL, f"Acceso bloqueado temporalmente, intente en {minutos} minutos", intento

    # Incremento condicional atómico: solo si intentos < 5
    # 5to error (intentos_validacion llega a 5 y se intenta incrementar) → bloqueo
    actualizados = Intento2FA.objects.filter(
        pk=intento.pk,
        intentos_validacion__lt=CODIGO_2FA_INTENTOS_MAX,
    ).update(intentos_validacion=F('intentos_validacion') + 1)

    if actualizados == 0:
        # Intentos agotados (ya estaba en 5): setear bloqueo
        bloqueo_hasta = ahora + timedelta(minutes=_bloqueo_min())
        Intento2FA.objects.filter(pk=intento.pk).update(
            bloqueado_hasta=bloqueo_hasta,
            fecha_actualizacion=ahora,
        )
        return False, CodigoError2FA.INTENTOS_AGOTADOS, "Intentos agotados", intento

    # Refrescar intento tras update
    intento.refresh_from_db()

    # Verificar HMAC
    if not _verificar_hmac_codigo(codigo, intento.codigo_hmac):
        # Si tras este error se alcanza el límite (5), fijar bloqueo
        if intento.intentos_validacion >= CODIGO_2FA_INTENTOS_MAX:
            bloqueo_hasta = ahora + timedelta(minutes=_bloqueo_min())
            Intento2FA.objects.filter(pk=intento.pk).update(
                bloqueado_hasta=bloqueo_hasta,
                fecha_actualizacion=ahora,
            )
            return False, CodigoError2FA.INTENTOS_AGOTADOS, "Intentos agotados", intento
        return False, CodigoError2FA.CODIGO_INVALIDO, "Código inválido", intento

    # Código correcto: marcar usado=True atómicamente y verificar fila afectada
    actualizados = Intento2FA.objects.filter(
        pk=intento.pk,
        usado=False,
    ).update(usado=True, fecha_actualizacion=ahora)

    if actualizados == 0:
        # Ya fue marcado como usado por otra request concurrente
        return False, CodigoError2FA.SESION_INVALIDA, "Sesión 2FA inválida o expirada. Vuelva a iniciar sesión.", None

    # Éxito
    intento.usado = True
    return True, None, None, intento


@transaction.atomic
def reenviar_codigo_2fa(usuario: Usuario, token_hash: str) -> tuple[bool, CodigoError2FA | None, str | None, Intento2FA | None, str | None]:
    """
    Reenvía código 2FA: genera nuevo código, invalida anterior, actualiza HMAC/expiración/reenvios/ultimo_reenvio.
    - Permite reenviar intento NO usado y NO bloqueado aunque esté vencido (expiración se renueva).
    - Solo si fecha_creacion está dentro de CODIGO_2FA_VENTANA_REENVIO_MIN (60 min); si no, SESION_INVALIDA.
    - Primer reenvío inmediato; rate limit 5 min desde ultimo_reenvio (subsecuentes).
    - Máx 3 reenvíos por intento original; tope/hora; bloqueo.
    - NO persiste: el controlador guarda tras envío OK (tests llaman .save()).
    - Retorna (exito, codigo_error, mensaje_error, intento_modificado_en_memoria, código_en_claro) — código solo en memoria, nunca guardado ni logueado.
    """
    ahora = timezone.now()

    try:
        intento = Intento2FA.objects.select_for_update().get(
            id_usuario=usuario,
            token_hash=token_hash,
            usado=False,
        )
    except Intento2FA.DoesNotExist:
        return False, CodigoError2FA.SESION_INVALIDA, "Sesión 2FA inválida o expirada", None, None

    # Verificar ventana de reenvío: fecha_creacion dentro de los últimos 60 min
    if intento.fecha_creacion < ahora - timedelta(minutes=CODIGO_2FA_VENTANA_REENVIO_MIN):
        return False, CodigoError2FA.SESION_INVALIDA, "Sesión 2FA inválida o expirada", None, None

    # Verificar bloqueo en ESTE intento
    if intento.bloqueado_hasta and intento.bloqueado_hasta > ahora:
        minutos = int((intento.bloqueado_hasta - ahora).total_seconds() / 60) + 1
        return False, CodigoError2FA.BLOQUEO_TEMPORAL, f"Acceso bloqueado temporalmente, intente en {minutos} minutos", intento, None

    # Rate limit reenvío: intervalo desde ultimo_reenvio, o desde fecha_creacion si no hubo reenvíos (regla A: el primer reenvío ya no es inmediato).
    referencia_reenvio = intento.ultimo_reenvio or intento.fecha_creacion
    if referencia_reenvio > ahora - timedelta(minutes=_reenvio_intervalo_min()):
        return False, CodigoError2FA.REENVIO_NO_DISPONIBLE, "Reenvío no disponible, espere unos minutos", intento, None

    # Máx 3 reenvíos por intento original
    if intento.reenvios >= CODIGO_2FA_REENVIOS_MAX:
        return False, CodigoError2FA.REENVIO_NO_DISPONIBLE, "Reenvío no disponible, límite alcanzado", intento, None

    # Tope por hora (cuenta envíos + reenvíos exitosos)
    if _contar_codigos_ultima_hora(usuario) >= _tope_hora():
        return False, CodigoError2FA.TOPE_HORA, "Demasiados códigos solicitados", intento, None

    # Generar nuevo código e invalidar anterior (renueva expiración)
    codigo = _generar_codigo_2fa()
    codigo_hmac = _calcular_hmac_codigo(codigo)
    expiracion = ahora + timedelta(minutes=_expiracion_min())

    # Actualizar intento en memoria (el controlador persiste tras envío OK)
    intento.codigo_hmac = codigo_hmac
    intento.expiracion = expiracion
    intento.reenvios += 1
    intento.ultimo_reenvio = ahora
    intento.envio_fallido = False

    return True, None, None, intento, codigo


@transaction.atomic
def registrar_dispositivo_confianza(usuario: Usuario, token_hash: str) -> DispositivoConfianza:
    """
    Registra/actualiza DispositivoConfianza para (usuario, token_hash).
    Usa update_or_create. Fija fecha_ultimo_uso explícitamente (no auto_now).
    """
    ahora = timezone.now()
    dispositivo, _ = DispositivoConfianza.objects.update_or_create(
        id_usuario=usuario,
        token_hash=token_hash,
        defaults={
            'activo': True,
            'fecha_ultimo_uso': ahora,
        }
    )
    # update_or_create ya persiste fecha_ultimo_uso; no hace falta update extra
    return dispositivo


def dispositivo_reconocido(usuario: Usuario, token_hash: str) -> bool:
    """Verifica si el dispositivo ya es de confianza (activo y dentro de vigencia)."""
    vigencia = timezone.now() - timedelta(days=_vigencia_dias())
    return DispositivoConfianza.objects.filter(
        id_usuario=usuario,
        token_hash=token_hash,
        activo=True,
        fecha_ultimo_uso__gte=vigencia,
    ).exists()


def renovar_fecha_ultimo_uso(usuario: Usuario, token_hash: str) -> bool:
    """
    Renueva fecha_ultimo_uso del dispositivo de confianza (vigencia deslizante).
    Retorna True si se actualizó, False si no existe.
    """
    ahora = timezone.now()
    actualizados = DispositivoConfianza.objects.filter(
        id_usuario=usuario,
        token_hash=token_hash,
        activo=True,
    ).update(fecha_ultimo_uso=ahora, fecha_actualizacion=ahora)
    return actualizados > 0


def obtener_o_crear_token_dispositivo(request) -> str:
    """
    Obtiene token de dispositivo de cookie HttpOnly o crea uno nuevo.
    Retorna el token plano (no hasheado).
    """
    token = request.COOKIES.get('dispositivo_token')
    if not token:
        token = _generar_token_dispositivo()
    return token


def setear_cookie_dispositivo(response, token: str) -> None:
    """Setea cookie HttpOnly+Secure con configuración idéntica a sesión Django."""
    max_age = _vigencia_dias() * 24 * 60 * 60
    response.set_cookie(
        'dispositivo_token',
        token,
        max_age=max_age,
        httponly=True,
        secure=getattr(settings, 'SESSION_COOKIE_SECURE', False),
        samesite=getattr(settings, 'SESSION_COOKIE_SAMESITE', 'Lax'),
    )


def borrar_dispositivos_confianza(usuario: Usuario) -> int:
    """Borra (desactiva) todos los dispositivos de confianza ACTIVOS del usuario. Retorna cantidad."""
    return DispositivoConfianza.objects.filter(id_usuario=usuario, activo=True).update(activo=False, fecha_actualizacion=timezone.now())
