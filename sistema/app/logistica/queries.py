"""Consultas reutilizables del módulo logística (fase 10). Sin mutaciones."""
from django.db.models import Count, F, IntegerField, OuterRef, Prefetch, Q, Subquery, Value
from django.db.models.functions import Coalesce

from extracciones.models import Muestra

from .models import OrdenDelDia, Recorre, SampleSet

_MUESTRA_RELACIONES = (
    "id_turno__id_estudio__id_paciente__id_usuario__id_persona",
    "id_turno__id_centro_de_extraccion",
    "id_transportista__id_persona",
)


def _con_paradas(ordenes):
    return ordenes.prefetch_related(Prefetch("recorre_set", queryset=Recorre.objects.select_related(
        "id_centro_de_extraccion").order_by("posicion")))


def orden_del_dia(actor, fecha):
    return _con_paradas(OrdenDelDia.objects.filter(id_usuario=actor, fecha=fecha)).first()


def ordenes_sin_cerrar(transportista):
    """D-53: a lo sumo una (restricción en la base)."""
    return OrdenDelDia.objects.filter(id_usuario=transportista, cerrado_en__isnull=True)


def orden_en_curso(actor, hoy):
    """D-53: la Orden sin cerrar y ya iniciada (fecha <= hoy) del Transportista."""
    return _con_paradas(ordenes_sin_cerrar(actor).filter(fecha__lte=hoy)).first()


def recogidas_de_orden(orden, actor, centro):
    """Muestras de un Centro recogidas durante la Orden: desde su fecha y, si está cerrada, hasta el cierre."""
    muestras = Muestra.objects.filter(id_transportista=actor, id_turno__id_centro_de_extraccion=centro,
                                      fecha_recogida__date__gte=orden.fecha)
    if orden.cerrado_en is not None:
        muestras = muestras.filter(fecha_recogida__lte=orden.cerrado_en)
    return muestras.count()


def historial_ordenes(actor, hoy):
    """CT (P-54, D-53): Órdenes del día cerradas del Transportista, de la más reciente a la más antigua. Las
    canceladas antes de su fecha no son un recorrido y no se listan.

    Las Muestras se cuentan por fecha (Muestra no tiene FK a la Orden): recogidas por ese Transportista desde la
    fecha de la Orden hasta su cierre, y de ellas cuántas tienen la llegada al Laboratorio central registrada."""
    del_recorrido = Muestra.objects.filter(id_transportista=actor, fecha_recogida__date__gte=OuterRef("fecha"),
                                           fecha_recogida__lte=OuterRef("cerrado_en"))

    def contar(qs):
        return Coalesce(Subquery(qs.order_by().values("id_transportista").annotate(n=Count("pk")).values("n")[:1],
                                 output_field=IntegerField()), Value(0))

    return _con_paradas(OrdenDelDia.objects.filter(id_usuario=actor, cerrado_en__date__gte=F("fecha"),
                                                   fecha__lte=hoy)
                        .annotate(muestras_recogidas=contar(del_recorrido),
                                  muestras_con_llegada=contar(
                                      del_recorrido.filter(fecha_llegada_central__isnull=False)))
                        ).order_by("-fecha", "-id_orden")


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


_PATOLOGIAS_DEL_ESTUDIO = "id_turno__id_estudio__investiga_set__id_patologia"     # es_pompe_urgente (E19)


def muestras_recibidas():
    """Paginable: el prefetch de patologías se ejecuta solo sobre la página (Pompe urgente sin N+1)."""
    return (Muestra.objects.select_related(*_MUESTRA_RELACIONES)
            .prefetch_related(_PATOLOGIAS_DEL_ESTUDIO)
            .filter(estado_logistico=Muestra.EstadoLogistico.RECIBIDA)
            .order_by("-fecha_llegada_central", "-id_muestra"))


# CT (fase 10): etapas del envío para filtrar en el servidor; reflejan las dimensiones independientes del lote
# (ajuste 24) en el orden de V13–V14 y no agregan estados de dominio. «autorizados» agrupa todas las etapas
# posteriores a la Autorización del Ministerio (vista de envíos del Administrativo).
_EN_VIAJE = Muestra.EstadoLogistico.EN_VIAJE_FACILITY
_EN_SECUENCIACION = Muestra.EstadoLogistico.PROCESANDO_FACILITY      # D-44 (P-03 provisorio)
SALIDOS_DEL_LABORATORIO = (_EN_VIAJE, _EN_SECUENCIACION)
_CON_AUTORIZACION = Q(fecha_autorizacion_ministerio__isnull=False)
FILTROS_ETAPA = {
    "pendiente_autorizacion": Q(fecha_autorizacion_ministerio__isnull=True),
    "autorizados": _CON_AUTORIZACION,
    "autorizado": _CON_AUTORIZACION & Q(sellado=False),
    "sellado": Q(sellado=True, id_retiro_fedex__isnull=True),
    "retiro_programado": Q(id_retiro_fedex__isnull=False) & ~Q(localizacion__in=SALIDOS_DEL_LABORATORIO),
    "en_viaje": Q(localizacion=_EN_VIAJE),
    "en_secuenciacion": Q(localizacion=_EN_SECUENCIACION),
}


def _sample_sets_con_muestras():
    return (SampleSet.objects.annotate(cantidad=Count("muestras"))
            .prefetch_related(Prefetch("muestras", queryset=Muestra.objects.select_related(*_MUESTRA_RELACIONES)
                                       .prefetch_related(_PATOLOGIAS_DEL_ESTUDIO))))


def sample_sets(etapa: str | None = None):
    """Orden estable (más nuevo primero, desempate por id). El prefetch se ejecuta solo sobre la página."""
    consulta = _sample_sets_con_muestras()
    if etapa is not None:
        consulta = consulta.filter(FILTROS_ETAPA[etapa])
    return consulta.order_by("-fecha_creacion", "-id_sample_set")


def sample_set(id_lote):
    return _sample_sets_con_muestras().filter(pk=id_lote).first()


def resumen_sample_sets() -> dict[str, int]:
    """Cantidad de lotes por etapa en una sola consulta (los contadores no dependen de la página)."""
    return SampleSet.objects.aggregate(**{etapa: Count("pk", filter=filtro) for etapa, filtro in FILTROS_ETAPA.items()})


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
            .exclude(localizacion__in=SALIDOS_DEL_LABORATORIO).order_by("pk"))


def muestras_de_lote(lote):
    return Muestra.objects.filter(id_sample_set=lote).select_related(*_MUESTRA_RELACIONES).order_by("id_muestra")


def muestras_de_lote_con_estudio(lote):
    """Muestras del lote con el Estudio y sus Patologías precargados (panel de la Facility del Administrativo)."""
    return (Muestra.objects.filter(id_sample_set=lote)
            .select_related("id_turno__id_estudio")
            .prefetch_related("id_turno__id_estudio__investiga_set__id_patologia")
            .order_by("id_muestra"))
