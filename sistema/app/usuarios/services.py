from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from config.errores import PermisoDenegado
from .models import Usuario, Persona, Rol, Especialidad
from pacientes.models import Paciente
from estudios.models import Estudio
from gestion_economica.models import ObraSocial


def requiere_rol(actor, *roles: str) -> None:
    if (not getattr(actor, 'is_authenticated', False)
            or getattr(getattr(actor, 'id_rol', None), 'nombre', None) not in roles):
        raise PermisoDenegado("Operación no permitida para el rol del usuario.")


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


@transaction.atomic
def registrar_medico(data):
    """
    Registra un nuevo médico:
    - Crea Persona con datos personales
    - Crea Usuario con rol 'Médico tratante', matrícula y debe_cambiar_contrasena=False
    - Asocia especialidades (validando IDs)
    Valida duplicados (login, email) y especialidades inexistentes.
    """
    # Validar especialidades
    especialidades_ids = data.especialidades
    if not especialidades_ids:
        raise ValidationError("Debe seleccionar al menos una especialidad")
    
    especialidades = list(Especialidad.objects.filter(id_especialidad__in=especialidades_ids))
    if len(especialidades) != len(especialidades_ids):
        ids_encontrados = {e.id_especialidad for e in especialidades}
        ids_invalidos = [eid for eid in especialidades_ids if eid not in ids_encontrados]
        raise ValidationError(f"Especialidad(es) no encontrada(s): {ids_invalidos}")
    
    # Validar duplicados ANTES de crear nada
    if Usuario.objects.filter(login=data.login).exists():
        raise ValidationError("El login ya está en uso")
    if Persona.objects.filter(correo=data.email).exists():
        raise ValidationError("El email ya está registrado")
    
    # Obtener rol Médico tratante
    try:
        rol_medico = Rol.objects.get(nombre="Médico tratante")
    except Rol.DoesNotExist:
        raise ValidationError("Rol 'Médico tratante' no configurado")
    
    # Crear Persona
    persona = Persona.objects.create(
        nombre=data.nombre,
        apellido=data.apellido,
        telefono=data.telefono,
        correo=data.email,
    )
    
    # Crear Usuario
    try:
        usuario = Usuario.objects.create_user(
            login=data.login,
            password=data.password,
            id_rol=rol_medico,
            id_persona=persona,
            matricula=data.matricula,
            debe_cambiar_contrasena=False,
        )
    except IntegrityError as exc:
        # Eliminar persona creada si falla el usuario
        persona.delete()
        raise ValidationError("Error al crear el usuario: " + str(exc))
    
    # Asociar especialidades
    from .models import Declara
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
    
    # Validar email si se proporciona
    if email is not None:
        email = email.strip()
        if email:
            # Validar formato básico
            if '@' not in email:
                raise ValidationError("Formato de email inválido")
            # Verificar duplicado (excluyendo el propio usuario)
            if Persona.objects.filter(correo__iexact=email).exclude(pk=persona.pk).exists():
                raise ValidationError("El email ya está registrado por otro usuario")
        persona.correo = email or None
    
    # Actualizar teléfono si se proporciona
    if telefono is not None:
        persona.telefono = telefono.strip() or None
    
    persona.save(update_fields=['correo', 'telefono', 'fecha_actualizacion'])
    
    # Retornar perfil actualizado
    return obtener_perfil_paciente(usuario)
