"""Orden de las paradas por cercanía (CT, criterio provisorio de P-26, decisión del usuario del 2026-12-09).

Vecino más cercano desde el laboratorio central: se va siempre al Centro más cercano que falte, en línea recta. Es una
estimación local, no un recorrido por calles ni una optimización del servicio de recorridos. Los Centros sin punto en
el mapa quedan al final, por nombre.
"""
from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

from django.conf import settings


def distancia_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distancia en línea recta (haversine) entre dos puntos (lat, lon)."""
    lat1, lon1, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


def ordenar_por_cercania(centros, origen: tuple[float, float] | None = None) -> list:
    origen = origen or settings.LABORATORIO_CENTRAL
    con_punto = [c for c in centros if c.lat is not None and c.lon is not None]
    sin_punto = sorted((c for c in centros if c.lat is None or c.lon is None), key=lambda c: (c.nombre, c.pk))
    ordenados, actual = [], origen
    pendientes = sorted(con_punto, key=lambda c: (c.nombre, c.pk))      # desempate estable
    while pendientes:
        siguiente = min(pendientes, key=lambda c: distancia_km(actual, (c.lat, c.lon)))
        ordenados.append(siguiente)
        pendientes.remove(siguiente)
        actual = (siguiente.lat, siguiente.lon)
    return ordenados + sin_punto
