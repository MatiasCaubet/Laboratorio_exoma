"""Extracción de la base operativa para el ETL del almacén (D-33). Solo lectura: consultas y cálculos sobre los
modelos del core que el ETL transforma en hechos. Nada fuera del ETL usa este módulo."""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime

from django.db.models import Count, Max, Min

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


def desde_cuando_en_estado(estudios) -> dict[int, datetime]:
    """Fecha de entrada al estado actual: el último `CambioDeEstado` a ese estado. Si el historial no lo registra
    (p. ej. el paso a Pendiente de autorización, §5 de la propuesta), se usa la última actualización del Estudio."""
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
