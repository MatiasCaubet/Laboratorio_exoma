"""Proyecciones del tablero (D-41). Son **estimaciones, no compromisos ni reglas del laboratorio**: tendencia lineal
por mínimos cuadrados sobre una serie histórica, con una banda de ±1 desvío de los residuos. Con menos de
MINIMO_PUNTOS períodos con datos no se extrapola ("sin datos suficientes"). Sin dependencias externas."""
from __future__ import annotations

from dataclasses import dataclass
from statistics import pstdev

MINIMO_PUNTOS = 4


@dataclass(frozen=True)
class Proyeccion:
    valores: list[float]          # un valor por período futuro, nunca negativo
    minimos: list[float]
    maximos: list[float]
    pendiente: float              # variación estimada por período
    puntos_usados: int


def tendencia_lineal(serie: list[float], periodos: int) -> Proyeccion | None:
    """Ajusta y = a + b·x sobre la serie y proyecta `periodos` valores. None si no hay datos suficientes."""
    con_datos = sum(1 for v in serie if v)
    if len(serie) < MINIMO_PUNTOS or con_datos < MINIMO_PUNTOS or periodos < 1:
        return None
    n = len(serie)
    xs = range(n)
    media_x = (n - 1) / 2
    media_y = sum(serie) / n
    sxx = sum((x - media_x) ** 2 for x in xs)
    sxy = sum((x - media_x) * (y - media_y) for x, y in zip(xs, serie))
    pendiente = sxy / sxx if sxx else 0.0
    ordenada = media_y - pendiente * media_x
    residuos = [y - (ordenada + pendiente * x) for x, y in zip(xs, serie)]
    desvio = pstdev(residuos) if n > 1 else 0.0
    valores, minimos, maximos = [], [], []
    for paso in range(1, periodos + 1):
        estimado = max(0.0, ordenada + pendiente * (n - 1 + paso))
        valores.append(round(estimado, 2))
        minimos.append(round(max(0.0, estimado - desvio), 2))
        maximos.append(round(estimado + desvio, 2))
    return Proyeccion(valores, minimos, maximos, round(pendiente, 2), n)


def promedio_reciente(serie: list[float], ventana: int) -> float | None:
    """Promedio de los últimos `ventana` períodos; None si la serie es más corta."""
    if ventana < 1 or len(serie) < ventana:
        return None
    return sum(serie[-ventana:]) / ventana
