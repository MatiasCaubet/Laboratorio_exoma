"""Stub del Módulo de familiograma: catálogo documentado (GenLab §9.2) y un SVG simple rotulado SIMULADO."""
from __future__ import annotations

import base64
from html import escape

from .protocolo import (
    CatalogoParentescos, FamiliogramaGenerado, Parentesco, PersonaFamiliograma, validar_personas,
)

_PARENTESCOS = (
    "paciente", "progenitor", "hermano/a", "abuelo/a materno/a", "abuelo/a paterno/a",
    "tío/a materno/a", "tío/a paterno/a", "primo/a materno/a", "primo/a paterno/a", "hijo/a",
    "medio hermano/a materno/a", "medio hermano/a paterno/a", "pareja del paciente", "suegro/a",
    "sobrino/a", "nieto/a",
)


class StubFamiliograma:
    def obtener_parentescos(self) -> CatalogoParentescos:
        return CatalogoParentescos(
            parentescos=[Parentesco(id=i, parentesco=p) for i, p in enumerate(_PARENTESCOS)], simulado=True,
        )

    def generar_familiograma(self, personas: list[PersonaFamiliograma]) -> FamiliogramaGenerado:
        validar_personas(personas)
        alto = 40 + 24 * len(personas)
        filas = "".join(
            f'<text x="16" y="{56 + 24 * i}" font-size="13">{escape(_PARENTESCOS[p.parentesco] if 0 <= p.parentesco < len(_PARENTESCOS) else str(p.parentesco))}'
            f'{" †" if p.fallecido else ""}</text>'
            for i, p in enumerate(personas)
        )
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="{alto}">'
               f'<text x="16" y="24" font-size="14" font-weight="bold">FAMILIOGRAMA SIMULADO</text>{filas}</svg>')
        return FamiliogramaGenerado(
            tipo_mime="image/svg+xml",
            contenido_base64=base64.b64encode(svg.encode("utf-8")).decode("ascii"),
            advertencias=["Representación simulada: no proviene del Módulo de familiograma."],
            simulado=True,
        )
