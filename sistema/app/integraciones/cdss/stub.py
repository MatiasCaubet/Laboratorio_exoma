"""Stub determinista del CDSS. No implementa la lógica clínica del tercero (V7 de revision.md).

Regla simulada y marcada como tal: si llega el SCTID de dolor neuropático (247398009, ejemplo de
GenLab §7.1) sugiere FABRY; si no, responde «no compatible». Sirve para probar los dos caminos de P-19.
"""
from __future__ import annotations

from .protocolo import ConfiguracionCdss, PatologiaSugerida, SugerenciaPatologias

_ESTRATEGIA_SIMULADA = "MAYOR_CANTIDAD_SINTOMAS"
_SINTOMA_EJEMPLO = "247398009"


class StubCdss:
    def sugerir_patologias(self, sctids: list[str]) -> SugerenciaPatologias:
        if _SINTOMA_EJEMPLO in {str(s) for s in sctids}:
            fabry = PatologiaSugerida(codigo="FABRY", nombre="Enfermedad de Fabry")
            return SugerenciaPatologias(compatible=True, estrategia=_ESTRATEGIA_SIMULADA,
                                        patologias=[fabry], ranking=[fabry], simulado=True)
        return SugerenciaPatologias(
            compatible=False, estrategia=_ESTRATEGIA_SIMULADA,
            mensaje="No compatible con patologías lisosomales (respuesta simulada).", simulado=True,
        )

    def obtener_configuracion(self) -> ConfiguracionCdss:
        return ConfiguracionCdss(cliente=None, estrategia=_ESTRATEGIA_SIMULADA, simulado=True)
