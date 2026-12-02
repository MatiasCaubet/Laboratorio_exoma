"""SNOMED (módulo 2): API de términos médicos estandarizados (LEL S13).

Exponen al core los Síntomas estandarizados sugeridos por la consulta de texto.
No sugieren Patologías (D-09, S22): la Patología sospechada es autocompletada por el core.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

LARGO_MINIMO_CONSULTA = 3
LIMITE_MINIMO = 1
LIMITE_MAXIMO = 50


@dataclass(frozen=True)
class SintomaCandidato:
    sctid: str
    termino_preferido: str
    termino_coincidente: str | None = None
    estrategia: str | None = None
    similitud: float | None = None
    origen: str | None = None


@dataclass(frozen=True)
class BusquedaSintomas:
    publicacion: str | None
    resultados: list[SintomaCandidato] = field(default_factory=list)
    simulado: bool = False


class ClienteSnomed(Protocol):
    def buscar_sintomas(self, consulta: str, limite: int) -> BusquedaSintomas: ...