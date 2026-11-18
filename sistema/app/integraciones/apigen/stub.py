"""Stub determinista de Apigen.

- Genes de las cinco patologías de D-01: genes reales asociados (SMPD1 y GAA figuran en GenLab §§8.5–8.6;
  GLA, GBA1 e IDUA son los genes de referencia de Fabry, Gaucher y MPS I). Valor simulado: el catálogo
  definitivo sale de Apigen.
- Variantes ficticias y marcadas como tales: no representan clasificaciones clínicas reales.
"""
from __future__ import annotations

from config.errores import IntegracionRechazada

from .protocolo import (
    CatalogoHallazgosSecundarios, GenHallazgoSecundario, GenesDePatologia, PaginaVariantes,
    ResultadoBusquedaGenes, VarianteGenetica,
)

_GENES = {
    "FABRY": ["GLA"],
    "POMPE": ["GAA"],
    "GAUCHER": ["GBA1"],
    "MPS1": ["IDUA"],
    "ASMD": ["SMPD1"],
}
_HALLAZGOS = (
    GenHallazgoSecundario("BRCA1", "Cáncer de mama y ovario hereditario", "dominante"),
    GenHallazgoSecundario("BRCA2", "Cáncer de mama y ovario hereditario", "dominante"),
)
_CLASIFICACIONES = ("patogenica", "probablemente_patogenica", "vus", "benigna")
_TOTAL_SIMULADO = 8


class StubApigen:
    def genes_por_patologia(self, codigo_patologia: str) -> GenesDePatologia:
        codigo = codigo_patologia.upper()
        if codigo not in _GENES:
            raise IntegracionRechazada("Patología inexistente en Apigen (simulado).", servicio="Apigen")
        return GenesDePatologia(patologia=codigo, genes=list(_GENES[codigo]), simulado=True)

    def genes_hallazgos_secundarios(self) -> CatalogoHallazgosSecundarios:
        return CatalogoHallazgosSecundarios(fuente="ACMG SF v3.3 (simulado, lista parcial)",
                                            genes=list(_HALLAZGOS), simulado=True)

    def buscar_genes(self, prefijo: str, limite: int = 20) -> ResultadoBusquedaGenes:
        todos = sorted({g for genes in _GENES.values() for g in genes} | {h.gen for h in _HALLAZGOS})
        return ResultadoBusquedaGenes(genes=[g for g in todos if g.startswith(prefijo.upper())][:limite],
                                      simulado=True)

    def variantes_por_gen(self, gen: str, *, limite: int = 50, desplazamiento: int = 0,
                          clasificacion: str | None = None, identificador: str | None = None) -> PaginaVariantes:
        gen = gen.upper()
        todas = [
            VarianteGenetica(identificador=f"{gen}:c.{100 + i}SIM>T", hgvs_c=f"c.{100 + i}SIM>T",
                             proteina=None, clasificacion=_CLASIFICACIONES[i % len(_CLASIFICACIONES)])
            for i in range(_TOTAL_SIMULADO)
        ]
        if clasificacion:
            todas = [v for v in todas if v.clasificacion == clasificacion]
        if identificador:
            todas = [v for v in todas if v.identificador == identificador]
        return PaginaVariantes(gen=gen, variantes=todas[desplazamiento:desplazamiento + limite],
                               total=len(todas), limite=limite, desplazamiento=desplazamiento, simulado=True)
