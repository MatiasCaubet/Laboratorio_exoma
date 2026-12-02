"""Stub de SNOMED (módulo 2): implementación simulada determinista.

Devuelve Síntomas estandarizados plausibles para consultas de texto.
Todo lo que devuelve va marcado como simulado.
"""
from __future__ import annotations

from .protocolo import BusquedaSintomas, SintomaCandidato, LARGO_MINIMO_CONSULTA, LIMITE_MAXIMO, LIMITE_MINIMO

# Síntomas estandarizados plausibles (SCTID, término preferido) para pruebas y desarrollo.
_SINTOMAS_EJEMPLO = [
    ("386661006", "Fiebre"),
    ("248465005", "Tos"),
    ("161911005", "Dolor de cabeza"),
    ("422587007", "Náusea"),
    ("271649006", "Dolor abdominal"),
    ("247583007", "Tos seca"),
    ("161924001", "Dolor de garganta"),
    ("422453000", "Falta de aire"),
    ("302463009", "Diarrea"),
    ("271660002", "Dolor muscular"),
    ("399205005", "Cansancio"),
]


class StubSnomed:
    """Stub determinista de SNOMED: devuelveSíntomas estandarizados plausibles."""

    def buscar_sintomas(self, consulta: str, limite: int) -> BusquedaSintomas:
        if not consulta or len(consulta) < LARGO_MINIMO_CONSULTA:
            return BusquedaSintomas(publicacion=None, resultados=[], simulado=True)
        if not LIMITE_MINIMO <= limite <= LIMITE_MAXIMO:
            return BusquedaSintomas(publicacion=None, resultados=[], simulado=True)
        texto = consulta.lower().strip()
        resultados = []
        for sctid, termino in _SINTOMAS_EJEMPLO:
            if texto in termino.lower():
                resultados.append(
                    SintomaCandidato(
                        sctid=sctid,
                        termino_preferido=termino,
                        termino_coincidente=texto,
                        estrategia="substring",
                        similitud=1.0,
                        origen="stub",
                    )
                )
        # Si hay menos resultados que el límite, rellene con los primeros síntomas
        # de la lista que aún no se hayan incluido, para devolver una página completa.
        if len(resultados) < limite:
            for sctid, termino in _SINTOMAS_EJEMPLO:
                if len(resultados) >= limite:
                    break
                if not any(r.sctid == sctid for r in resultados):
                    resultados.append(
                        SintomaCandidato(
                            sctid=sctid,
                            termino_preferido=termino,
                            termino_coincidente=None,
                            estrategia="relleno",
                            similitud=None,
                            origen="stub",
                        )
                    )
        resultados = resultados[:limite]
        return BusquedaSintomas(
            publicacion="stub-snomed",
            resultados=resultados,
            simulado=True,
        )