"""Consultas reutilizables de pacientes (skill django-ninja-api §10)."""
from .models import Familiar, Familiograma


def familiares_del_paciente(paciente):
    """Información familiar (O46) con sus Síntomas y diagnósticos conocidos, en orden de carga."""
    return (Familiar.objects.filter(id_paciente=paciente).select_related("id_persona")
            .prefetch_related("manifiesta_set__id_sintoma", "tieneundiagnosticoconocidode_set__id_patologia")
            .order_by("id_familiar"))


def ultimo_familiograma(paciente):
    """Familiograma más reciente por versión de origen (CT-01: se conserva el historial). Puede estar desactualizado.

    Se ordena primero por `version_origen`: si una generación de una versión vieja termina después de la de una
    versión nueva (carrera), no tapa a la actual (D-11).
    """
    return (Familiograma.objects.filter(id_paciente=paciente)
            .order_by("-version_origen", "-fecha_generacion", "-id_familiograma").first())

