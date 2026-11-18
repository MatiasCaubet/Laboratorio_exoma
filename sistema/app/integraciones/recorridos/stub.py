"""Stub de recorridos: devuelve el mismo orden recibido (no simula una optimización que no existe)."""
from __future__ import annotations

from .protocolo import Coordenada, RecorridoOptimizado, validar_coordenadas


class StubRecorridos:
    def optimizar(self, coordenadas: list[Coordenada]) -> RecorridoOptimizado:
        validar_coordenadas(coordenadas)
        return RecorridoOptimizado(coordenadas=list(coordenadas), simulado=True)
