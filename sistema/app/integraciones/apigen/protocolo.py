"""Apigen (módulo 5): Bioinformática API (LEL S12; D-12, D-13).

Solo lecturas autorizadas por el análisis de la fase 03:
- Genes por Patología (S12 I1) y genes de Hallazgos secundarios (S12 I2; catálogo P-22, costo P-04).
- Búsqueda de Gen para Genes adicionales (D-12) y Variantes por Gen (S12 I5).
No se exponen confirma_diagnostico, resultado_diagnostico ni hallazgos_secundarios (P-31; O38)
ni alta_patologia (el catálogo lo administra el Gerente médico en el core, ESC-08).
Apigen tiene seis patologías base; el core se limita a las cinco de D-01 (GenLab P05).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

# D-01: códigos de Apigen de las cinco patologías del core (mapa explícito, GenLab P05).
# POMPE y ASMD figuran literalmente en GenLab §§8.5–8.6; FABRY, GAUCHER y MPS1 se verifican contra
# `listar_patologias` antes de pasar a modo http (no asumir que «MPS I» y «MPS 1» comparten código).
CODIGOS_PATOLOGIAS_CORE = ("FABRY", "POMPE", "GAUCHER", "MPS1", "ASMD")


@dataclass(frozen=True)
class GenesDePatologia:
    patologia: str
    genes: list[str] = field(default_factory=list)
    simulado: bool = False


@dataclass(frozen=True)
class GenHallazgoSecundario:
    gen: str
    condicion: str | None = None
    herencia: str | None = None


@dataclass(frozen=True)
class CatalogoHallazgosSecundarios:
    """Fuente declarada por el proveedor: ACMG SF v3.3 (GenLab §8.1). No fija el catálogo del core (P-22)."""

    fuente: str
    genes: list[GenHallazgoSecundario] = field(default_factory=list)
    simulado: bool = False


@dataclass(frozen=True)
class VarianteGenetica:
    """`identificador` conserva el id completo GEN:c.… (GenLab §8.8)."""

    identificador: str
    hgvs_c: str | None
    proteina: str | None
    clasificacion: str | None


@dataclass(frozen=True)
class PaginaVariantes:
    gen: str
    variantes: list[VarianteGenetica]
    total: int | None
    limite: int
    desplazamiento: int
    simulado: bool = False


@dataclass(frozen=True)
class ResultadoBusquedaGenes:
    genes: list[str] = field(default_factory=list)
    simulado: bool = False


class ClienteApigen(Protocol):
    def genes_por_patologia(self, codigo_patologia: str) -> GenesDePatologia: ...

    def genes_hallazgos_secundarios(self) -> CatalogoHallazgosSecundarios: ...

    def buscar_genes(self, prefijo: str, limite: int = 20) -> ResultadoBusquedaGenes: ...

    def variantes_por_gen(self, gen: str, *, limite: int = 50, desplazamiento: int = 0,
                          clasificacion: str | None = None, identificador: str | None = None) -> PaginaVariantes: ...
