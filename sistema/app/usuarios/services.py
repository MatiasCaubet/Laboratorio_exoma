from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction, IntegrityError
from config.errores import PermisoDenegado
from .models import Usuario, Persona, Rol, Especialidad, Declara
from pacientes.models import Paciente
from estudios.models import Estudio
from gestion_economica.models import ObraSocial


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
