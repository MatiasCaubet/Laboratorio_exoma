"""Extracción de la base operativa para el ETL del almacén (D-41). Solo lectura: consultas y cálculos sobre los
modelos del core que el ETL transforma en hechos. Nada fuera del ETL usa este módulo."""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime

from django.db.models import Count, Max, Min

from estudios.estados import EstadoEstudio
from estudios.models import CambioDeEstado


# ------------------------------------------------------------------ duraciones
def dias_entre(inicio, fin) -> float | None:
    if inicio is None or fin is None or fin < inicio:
        return None
    return round((fin - inicio).total_seconds() / 86400, 1)


def percentil(valores: list[float], p: float) -> float | None:
    """Percentil por rango más cercano (sin interpolar); None con la lista vacía."""
    if not valores:
        return None
    ordenados = sorted(valores)
    indice = max(0, min(len(ordenados) - 1, math.ceil(p / 100 * len(ordenados)) - 1))
    return round(ordenados[indice], 1)


# ------------------------------------------------------------------ historial de estados
def primer_cambio_por_estudio(estado: str, ids=None) -> dict[int, datetime]:
    consulta = CambioDeEstado.objects.filter(estado=estado)
    if ids is not None:
        consulta = consulta.filter(id_estudio__in=ids)
    return dict(consulta.values("id_estudio").annotate(f=Min("fecha_creacion")).values_list("id_estudio", "f"))


def ultimo_cambio_por_estudio(estado: str, ids=None) -> dict[int, datetime]:
    consulta = CambioDeEstado.objects.filter(estado=estado)
    if ids is not None:
        consulta = consulta.filter(id_estudio__in=ids)
    return dict(consulta.values("id_estudio").annotate(f=Max("fecha_creacion")).values_list("id_estudio", "f"))


def retornos_a_pago(ids=None) -> dict[int, list[datetime]]:
    """Retornos a pago (D-16): cambios a Por pagar posteriores a un Turno sacado del mismo Estudio. El paso
    Creado → Por pagar al pagar no es un retorno y no invalida los pagos anteriores."""
    E = EstadoEstudio
    consulta = CambioDeEstado.objects.filter(estado__in=(E.TURNO_SACADO, E.POR_PAGAR))
    if ids is not None:
        consulta = consulta.filter(id_estudio__in=ids)
    retornos, con_turno = defaultdict(list), set()
    for id_estudio, estado, fecha in (consulta.order_by("fecha_creacion", "pk")
                                      .values_list("id_estudio", "estado", "fecha_creacion")):
        if estado == E.TURNO_SACADO:
            con_turno.add(id_estudio)
        elif id_estudio in con_turno:
            retornos[id_estudio].append(fecha)
    return dict(retornos)


def ultimo_retorno_a_pago(ids=None) -> dict[int, datetime]:
    return {id_estudio: fechas[-1] for id_estudio, fechas in retornos_a_pago(ids).items()}


def desde_cuando_en_estado(estudios) -> dict[int, datetime]:
    """Fecha de entrada al estado actual: el último `CambioDeEstado` a ese estado. Si el historial no lo registra
    (datos anteriores sin ese cambio), se usa la última actualización del Estudio."""
    por_estado = defaultdict(list)
    for e in estudios:
        por_estado[e.estado].append(e.id_estudio)
    resultado = {}
    for estado, ids in por_estado.items():
        resultado.update(ultimo_cambio_por_estudio(estado, ids))
    for e in estudios:
        resultado.setdefault(e.id_estudio, e.fecha_actualizacion)
    return resultado


def conteo_por(consulta, campo: str) -> dict:
    return dict(consulta.order_by().values(campo).annotate(n=Count("pk")).values_list(campo, "n"))
