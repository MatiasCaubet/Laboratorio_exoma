from django.db.models import Q
from .models import Paciente


def obtener_paciente(paciente_id: int):
    return Paciente.objects.filter(id_paciente=paciente_id).first()


def obtener_pacientes(buscar: str = None):
    queryset = Paciente.objects.select_related("id_usuario__id_persona").all()
    if buscar:
        queryset = queryset.filter(
            Q(id_usuario__id_persona__dni__icontains=buscar)
            | Q(id_usuario__id_persona__nombre__icontains=buscar)
            | Q(id_usuario__id_persona__apellido__icontains=buscar)
        )
    return queryset
