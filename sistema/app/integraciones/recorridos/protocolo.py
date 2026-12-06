"""Optimización de recorrido (módulo 9; O34). Deseable (P-11).

No define quién arma la Orden del día ni cuándo queda fija (P-26). Los Centros tienen un par lat/lon
opcional como CT; su alta, mantenimiento, dirección y responsable siguen abiertos (P-27), sin geocodificación.
Una vez fijada, el Transportista no altera el orden (ESC-19).
Contrato: primera coordenada = origen, última = destino; solo se ordenan las intermedias (GenLab §12).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Coordenada:
    lat: float
    lon: float


@dataclass(frozen=True)
class RecorridoOptimizado:
    coordenadas: list[Coordenada]
    simulado: bool = False


class ClienteRecorridos(Protocol):
    def optimizar(self, coordenadas: list[Coordenada]) -> RecorridoOptimizado: ...


def validar_coordenadas(coordenadas: list[Coordenada]) -> None:
    from config.errores import ErrorDeDominio

    if len(coordenadas) < 2:
        raise ErrorDeDominio("El recorrido requiere al menos origen y destino.")
    for c in coordenadas:
        if not (-90 <= c.lat <= 90 and -180 <= c.lon <= 180):
            raise ErrorDeDominio("Coordenada fuera de rango.")


def verificar_extremos(enviadas: list[Coordenada], recibidas: list[Coordenada]) -> None:
    """GenLab §12.4: la respuesta debe conservar origen, destino y la misma cantidad de paradas."""
    from config.errores import IntegracionNoDisponible

    if (len(recibidas) != len(enviadas) or recibidas[0] != enviadas[0] or recibidas[-1] != enviadas[-1]
            or sorted((c.lat, c.lon) for c in recibidas) != sorted((c.lat, c.lon) for c in enviadas)):
        raise IntegracionNoDisponible("La optimización devolvió un recorrido inconsistente.",
                                      servicio="Recorridos")
