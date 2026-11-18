"""Módulo de obras sociales (módulo 6; LEL S21; D-25).

Solo el catálogo. El % de cobertura se conserva como dato informado por el módulo y NO se aplica al
cobro (P-06, R-02). No se exponen: alta de solicitud (P-32), URLs de simulación para autorizar o
rechazar (la decisión la registra el Administrativo, D-25/ESC-14) ni demandas en PDF (D-20, P-25).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

POR_PAGINA_MAXIMO = 100


@dataclass(frozen=True)
class ObraSocialCatalogo:
    id: str
    rnos_codigo: str | None
    nombre: str
    sigla: str | None
    porcentaje_cobertura_informado: Decimal | None


@dataclass(frozen=True)
class PaginaObrasSociales:
    obras_sociales: list[ObraSocialCatalogo]
    pagina: int
    por_pagina: int
    total: int | None
    total_paginas: int | None
    simulado: bool = False


class ClienteObrasSociales(Protocol):
    def listar_obras_sociales(self, *, buscar: str | None = None, pagina: int = 1,
                              por_pagina: int = 20) -> PaginaObrasSociales: ...
