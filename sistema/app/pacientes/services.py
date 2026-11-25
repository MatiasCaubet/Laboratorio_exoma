from django.db.models import Q

from config.errores import RecursoNoEncontrado
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE
from usuarios.services import requiere_rol

from .models import Paciente


def pacientes_visibles(actor):
    """Pacientes que el actor puede consultar (criterio técnico provisorio, 2026-11-25).

    - Administrativo: todos, porque tramita presupuestos, autorizaciones y turnos de cualquier Paciente (CT).
    - Médico tratante: solo los Pacientes con al menos un Estudio que él solicitó. Toma como antecedente D-26;
      no resuelve el alcance amplio de D-15 («Estudios de mis pacientes»), que sigue abierto. Tampoco cubre al
      Paciente sin Estudio, porque el modelo no registra quién lo dio de alta (Modelo conceptual v1.1 C11).
    - Resto de los roles: sin acceso al padrón (403).
    """
    requiere_rol(actor, ADMINISTRATIVO, MEDICO_TRATANTE)
    queryset = Paciente.objects.select_related("id_usuario__id_persona")
    if actor.id_rol.nombre == MEDICO_TRATANTE:
        queryset = queryset.filter(estudio__id_usuario=actor).distinct()
    return queryset


def obtener_paciente(actor, paciente_id: int):
    """Detalle de un Paciente visible para el actor; 404 si no existe o no le corresponde."""
    paciente = pacientes_visibles(actor).filter(id_paciente=paciente_id).first()
    if paciente is None:
        raise RecursoNoEncontrado("Paciente no encontrado.")
    return paciente


def obtener_pacientes(actor, buscar: str = None):
    queryset = pacientes_visibles(actor).order_by("id_usuario__id_persona__apellido", "id_usuario__id_persona__nombre")
    if buscar:
        queryset = queryset.filter(
            Q(id_usuario__id_persona__dni__icontains=buscar)
            | Q(id_usuario__id_persona__nombre__icontains=buscar)
            | Q(id_usuario__id_persona__apellido__icontains=buscar)
        )
    return queryset
