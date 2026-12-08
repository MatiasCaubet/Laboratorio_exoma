"""Stub del calendario de feriados: no inventa feriados. Los tests y el desarrollo sin red usan DJANGO_FERIADOS."""
from __future__ import annotations

from .protocolo import CalendarioAnual


class StubFeriados:
    def calendario(self, anio: int) -> CalendarioAnual:
        return CalendarioAnual(anio=anio, publicado=True, feriados=[], simulado=True)
