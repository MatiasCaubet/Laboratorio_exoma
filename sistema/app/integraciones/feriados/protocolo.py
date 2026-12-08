"""Calendario oficial de feriados nacionales (argentina.gob.ar/feriados). Instrucción del usuario del 2026-12-07.

El sitio publica un JSON-LD por año: `mainEntity.itemListElement[].item` con `startDate` (aaaa-mm-dd), `name` y
`additionalProperty.value` (tipo). Tipos: inamovible, trasladable, turistico, no_laborable y especial. Qué tipos
bloquean turnos lo decide `extracciones/calendario.py`, no el adaptador.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol


@dataclass(frozen=True)
class FeriadoOficial:
    fecha: date
    nombre: str
    tipo: str


@dataclass(frozen=True)
class CalendarioAnual:
    anio: int
    publicado: bool                      # False: el sitio todavía no publicó ese año (404)
    feriados: list[FeriadoOficial] = field(default_factory=list)
    simulado: bool = False


class ClienteFeriados(Protocol):
    def calendario(self, anio: int) -> CalendarioAnual: ...


def interpretar(anio: int, cuerpo: Any) -> list[FeriadoOficial]:
    """Toma solo las fechas del año pedido: el archivo de un año puede traer el 1 de enero del siguiente."""
    entidad = cuerpo.get("mainEntity") if isinstance(cuerpo, dict) else None
    items = entidad.get("itemListElement") if isinstance(entidad, dict) else None
    if not isinstance(items, list):
        raise ValueError("El calendario de feriados no tiene la estructura esperada.")
    feriados: list[FeriadoOficial] = []
    for elemento in items:
        item = elemento.get("item") if isinstance(elemento, dict) else None
        if not isinstance(item, dict):
            continue
        try:
            fecha = date.fromisoformat(str(item["startDate"])[:10])
            tipo = str(item["additionalProperty"]["value"]).strip().lower()
        except (KeyError, TypeError, ValueError):
            continue
        if fecha.year == anio and tipo:
            feriados.append(FeriadoOficial(fecha=fecha, nombre=str(item.get("name", "")).strip(), tipo=tipo))
    if not feriados:
        # Todo año publicado tiene feriados: una lista vacía es un cambio de formato, no «sin feriados». Así no se
        # pisa la copia anterior con un calendario vacío.
        raise ValueError("El calendario de feriados no trae fechas reconocibles.")
    return feriados
