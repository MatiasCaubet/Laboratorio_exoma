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


def catalogo_clinico_de(patologias):
    """Catálogo clínico propio del core (`se_caracteriza`) de cada Patología: `{id_patologia: {sctid: tipo}}`.

    Es el insumo de V01 (D-23, O18, O19). Toda Patología pedida figura en el resultado; con `{}` si todavía no tiene
    Síntomas clasificados. Una sola consulta para todas las Patologías.
    """
    from estudios.models import SeCaracteriza

    catalogo = {p.pk: {} for p in patologias}
    if not catalogo:
        return catalogo
    filas = SeCaracteriza.objects.filter(id_patologia_id__in=list(catalogo)).values_list(
        "id_patologia_id", "id_sintoma_id", "tipo")
    for id_patologia, sctid, tipo in filas:
        catalogo[id_patologia][sctid] = tipo
    return catalogo
