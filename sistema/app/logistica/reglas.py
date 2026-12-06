"""Reglas puras y derivados de lectura del módulo logística (fase 10). Sin consultas propias ni mutaciones:
trabajan sobre objetos ya precargados por `queries.py` (sin N+1). Plan: plans/fases/10-logistica.md."""
from __future__ import annotations

import logging
from datetime import date, datetime
from zoneinfo import ZoneInfo

from estudios.reglas import es_pompe_urgente

from .models import CAPACIDAD_LOTE

logger = logging.getLogger("logistica")
ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
HORA_MINIMA_RETIRO, HORA_MAXIMA_RETIRO = 9, 18          # V14


def en_franja_de_retiro(fecha_hora: datetime) -> bool:
    """V14: día y hora entre las 9 y las 18, hora local. Única definición (schema y servicio)."""
    local = fecha_hora.astimezone(ZONA)
    minutos = local.hour * 60 + local.minute
    return HORA_MINIMA_RETIRO * 60 <= minutos <= HORA_MAXIMA_RETIRO * 60


def muestra_pompe_urgente(muestra, hoy: date) -> bool:
    """E19 / D-08 evaluado a `hoy` (momento pendiente, zona 10). Fecha inválida: no urgente, con log."""
    try:
        return es_pompe_urgente(muestra.id_turno.id_estudio, fecha_referencia=hoy)
    except ValueError:
        logger.warning("Fecha de nacimiento inválida en la Muestra %s.", muestra.pk)
        return False


def lote_pompe_urgente(lote, hoy: date) -> bool:
    """Motivo de salida del lote (E19 / D-08).

    Un lote en condiciones de envío (`fecha_listo_envio`) con menos de CAPACIDAD_LOTE Muestras solo pudo
    quedar así por Pompe urgente: se informa con lo persistido en el armado, aunque hoy el Paciente ya tenga
    4 meses (CT zona 10). Mientras el lote está abierto, se evalúa con la fecha de hoy.
    """
    muestras = list(lote.muestras.all())
    if lote.fecha_listo_envio is not None and len(muestras) < CAPACIDAD_LOTE:
        return True
    return any(muestra_pompe_urgente(m, hoy) for m in muestras)


def origen_del_lote(lote) -> list[dict]:
    """D-18: cantidad de Muestras por Transportista de origen."""
    origen: dict[str, int] = {}
    for muestra in lote.muestras.all():
        nombre = muestra.id_transportista.nombre_completo if muestra.id_transportista else "—"
        origen[nombre] = origen.get(nombre, 0) + 1
    return [{"transportista": k, "cantidad": v} for k, v in origen.items()]
