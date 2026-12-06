"""Consultas reutilizables del módulo resultados (fase 11). Sin mutaciones."""
from django.db.models import Count, Max, Prefetch, Q

from estudios.estados import EstadoEstudio
from estudios.models import Estudio, Incluye, Investiga, SeRegistran

_RELACIONES = ("id_paciente__id_usuario__id_persona", "id_usuario__id_persona", "id_bioinformatico__id_persona")


def _base():
    return (Estudio.objects.select_related(*_RELACIONES)
            .prefetch_related(Prefetch("investiga_set", queryset=Investiga.objects.select_related("id_patologia")))
            .annotate(cantidad_genes=Count("incluye", distinct=True),
                      cantidad_variantes=Count("seregistran", distinct=True),
                      fecha_informe=Max("informe__fecha_publicacion")))


def estudio_completo(id_estudio):
    return _base().get(pk=id_estudio)


def disponibles_para_tomar():
    """V16 / ESC-25: estudios con datos crudos recibidos y sin bioinformático asignado."""
    return _base().filter(estado=EstadoEstudio.DATOS_RECIBIDOS, id_bioinformatico__isnull=True)


def en_analisis_de(actor):
    return (_base().filter(estado=EstadoEstudio.EN_ANALISIS, id_bioinformatico=actor)
            .order_by("fecha_recepcion_datos_crudos", "id_estudio"))


def informados_de(actor, *, id_estudio=None, patologia=None, desde=None, hasta=None):
    """CT (maqueta Bio_Informados): estudios Informados tomados por el actor."""
    consulta = _base().filter(estado=EstadoEstudio.INFORMADO, id_bioinformatico=actor)
    if id_estudio:
        consulta = consulta.filter(id_estudio=id_estudio)
    if patologia:
        consulta = consulta.filter(investiga__id_patologia__nombre__icontains=patologia)
    if desde:
        consulta = consulta.filter(informe__fecha_publicacion__date__gte=desde)
    if hasta:
        consulta = consulta.filter(informe__fecha_publicacion__date__lte=hasta)
    return consulta.distinct().order_by("-fecha_informe", "-id_estudio")


def historial_de(actor, *, como_paciente: bool):
    """ESC-28/29 y D-26: el Paciente ve sus estudios; el Médico tratante, los que solicitó."""
    filtro = Q(id_paciente__id_usuario=actor) if como_paciente else Q(id_usuario=actor)
    return _base().filter(filtro).order_by("-fecha_creacion", "-id_estudio")


def genes_incluidos(estudio):
    return Incluye.objects.filter(id_estudio=estudio).select_related("id_gen").order_by("id_gen__nombre")


def variantes_registradas(estudio):
    return (SeRegistran.objects.filter(id_estudio=estudio)
            .select_related("id_variante__id_gen").order_by("id_variante__id_gen__nombre", "id_variante__nombre"))
