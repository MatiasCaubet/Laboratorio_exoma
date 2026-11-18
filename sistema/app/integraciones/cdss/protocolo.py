"""CDSS (módulo 4): API de patologías a partir de síntomas (LEL S22; D-10, D-23).

- Es la fuente de la Patología sospechada; no es diagnóstico (ESC-03, O38).
- El core conserva V01 (cardinal o dos secundarios): el adaptador no evalúa V01 (D-23).
- P-19: cero, una o varias coincidencias y «no compatible» se devuelven tal cual, sin elegir.
- P-28: no se expone el cambio de estrategia; solo se lee la vigente.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class PatologiaSugerida:
    codigo: str
    nombre: str | None = None


@dataclass(frozen=True)
class SugerenciaPatologias:
    """Respuesta normalizada de POST /api/v1/diagnostico (GenLab §7.6)."""

    compatible: bool
    estrategia: str | None
    patologias: list[PatologiaSugerida] = field(default_factory=list)
    ranking: list[PatologiaSugerida] = field(default_factory=list)
    mensaje: str | None = None
    simulado: bool = False


@dataclass(frozen=True)
class ConfiguracionCdss:
    cliente: str | None
    estrategia: str | None
    simulado: bool = False


class ClienteCdss(Protocol):
    def sugerir_patologias(self, sctids: list[str]) -> SugerenciaPatologias: ...

    def obtener_configuracion(self) -> ConfiguracionCdss: ...
