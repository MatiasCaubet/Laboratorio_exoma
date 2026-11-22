"""Consultas reutilizables del módulo estudios (fase 07). Sin mutaciones."""
from django.shortcuts import get_object_or_404
from django.db.models import Count, Prefetch

from estudios.models import Estudio, Investiga, Incluye


_RELACIONES = (
    "id_paciente__id_usuario__id_persona",
    "id_usuario__id_persona",
    "id_bioinformatico__id_persona",
)


def _base():
    return (
        Estudio.objects.select_related(*_RELACIONES)
        .prefetch_related(
            Prefetch("investiga_set", queryset=Investiga.objects.select_related("id_patologia")),
            Prefetch("incluye_set", queryset=Incluye.objects.select_related("id_gen")),
        )
        .annotate(cantidad_genes=Count("incluye", distinct=True))
    )


def estudios_visibles_para_medico(*, actor):
    """Estudios solicitados por el Médico tratante (D-15, alcance pendiente: sin ID P)."""
    return _base().filter(id_usuario=actor).order_by("-fecha_creacion", "-id_estudio")


def estudios_por_paciente(*, actor):
    """Estudios asociados al Paciente del usuario autenticado (D-15, alcance pendiente: sin ID P)."""
    return _base().filter(id_paciente__id_usuario=actor).order_by("-fecha_creacion", "-id_estudio")


def estudio_visible_o_404(*, actor, id_estudio: int):
    """Estudio visible para el médico que lo solicitó; 404 si no existe o es ajeno."""
    return get_object_or_404(estudios_visibles_para_medico(actor=actor), pk=id_estudio)


def estudios_con_estado(*, estado: str):
    """Estudios filtrados por estado vigente (O01, orden de estados de Estudio)."""
    return _base().filter(estado=estado).order_by("-fecha_creacion", "-id_estudio")
