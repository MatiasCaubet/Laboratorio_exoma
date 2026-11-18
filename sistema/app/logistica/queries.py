"""Consultas reutilizables del módulo logística (fase 10). Sin mutaciones."""
from django.db.models import Count, Prefetch

from extracciones.models import Muestra

from .models import OrdenDelDia, Recorre, SampleSet

_MUESTRA_RELACIONES = (
    "id_turno__id_estudio__id_paciente__id_usuario__id_persona",
    "id_turno__id_centro_de_extraccion",
    "id_transportista__id_persona",
)


def orden_del_dia(actor, fecha):
    return (OrdenDelDia.objects.filter(id_usuario=actor, fecha=fecha)
            .prefetch_related(Prefetch("recorre_set", queryset=Recorre.objects.select_related(
                "id_centro_de_extraccion").order_by("posicion")))
            .first())


def muestras_para_retirar(id_centro):
    return (Muestra.objects.filter(id_turno__id_centro_de_extraccion_id=id_centro,
                                   estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
            .order_by("id_muestra"))


def muestras_en_transporte_de(actor):
    return (Muestra.objects.filter(id_transportista=actor, estado_logistico=Muestra.EstadoLogistico.EN_TRANSPORTE)
            .order_by("id_muestra"))


def muestras_sin_lote():
    """V12: Muestras recibidas todavía sin lote, por orden de llegada (P-24: orden de selección pendiente)."""
    return (Muestra.objects.select_related(*_MUESTRA_RELACIONES)
            .filter(estado_logistico=Muestra.EstadoLogistico.RECIBIDA, id_sample_set__isnull=True)
            .order_by("fecha_llegada_central", "id_muestra"))


def lotes_abiertos():
    """CT provisorio de P-24: lotes abiertos (no sellados, no listos para el envío), del más antiguo al más nuevo.
    La capacidad se verifica al asignar, con el lote bloqueado (CT-05)."""
    return (SampleSet.objects.filter(sellado=False, fecha_listo_envio__isnull=True,
                                     fecha_autorizacion_ministerio__isnull=True)
            .order_by("fecha_creacion", "id_sample_set"))


def muestras_recibidas():
    return (Muestra.objects.select_related(*_MUESTRA_RELACIONES)
            .filter(estado_logistico=Muestra.EstadoLogistico.RECIBIDA)
            .order_by("-fecha_llegada_central", "-id_muestra"))


def sample_sets():
    return (SampleSet.objects.annotate(cantidad=Count("muestras"))
            .prefetch_related(Prefetch("muestras", queryset=Muestra.objects.select_related(*_MUESTRA_RELACIONES)
                                       .prefetch_related("id_turno__id_estudio__investiga_set__id_patologia")))
            .order_by("-fecha_creacion", "-id_sample_set"))


def lotes_pendientes_de_autorizacion():
    return SampleSet.objects.filter(fecha_listo_envio__isnull=False,
                                    fecha_autorizacion_ministerio__isnull=True).order_by("pk")


def lote_de_estudio(estudio):
    """V13 pasos 5–6 / ESC-20 ep. 10–11: el CSV y la Autorización se asocian al Estudio por derivación
    Estudio → Turno → Muestra → Sample set (CT, modelo_datos ajuste 25; sin FK duplicada)."""
    return (SampleSet.objects.filter(muestras__id_turno__id_estudio=estudio)
            .order_by("-fecha_creacion").first())


def lotes_con_retiro_pendiente():
    return (SampleSet.objects.filter(id_retiro_fedex__isnull=False)
            .exclude(localizacion=Muestra.EstadoLogistico.EN_VIAJE_FACILITY).order_by("pk"))


def muestras_de_lote(lote):
    return Muestra.objects.filter(id_sample_set=lote).select_related(*_MUESTRA_RELACIONES).order_by("id_muestra")
