"""Stub de FedEx: replica la regla documentada del estado (PROGRAMADO antes de la fecha, RETIRADO al
alcanzarla, GenLab §11.4). La URL de seguimiento es ficticia.

CT (fase 10): sin estado en memoria. El id del retiro codifica la fecha programada, así la consulta funciona
desde otro proceso (por ejemplo, el comando `consultar_retiros_fedex` mientras corre `runserver`)."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone as dt_timezone

from django.utils import timezone

from config.errores import IntegracionRechazada

from .protocolo import ESTADO_PROGRAMADO, ESTADO_RETIRADO, EstadoRetiro, RetiroProgramado, validar_retiro

_PREFIJO = "SIM"


def reiniciar() -> None:
    """Compatibilidad con los tests: el stub ya no guarda estado."""


def _fecha_del_id(id_retiro: str) -> datetime:
    try:
        prefijo, segundos, _ = id_retiro.split("-", 2)
        if prefijo != _PREFIJO:
            raise ValueError
        return datetime.fromtimestamp(int(segundos), tz=dt_timezone.utc)
    except (AttributeError, ValueError) as exc:
        raise IntegracionRechazada("Retiro inexistente.", servicio="FedEx", http_status=404) from exc


class StubFedex:
    def programar_retiro(self, *, lugar: str, fecha_programada: datetime) -> RetiroProgramado:
        validar_retiro(lugar, fecha_programada, timezone.now())
        fecha = fecha_programada.replace(microsecond=0)
        id_retiro = f"{_PREFIJO}-{int(fecha.timestamp())}-{uuid.uuid4().hex[:12]}"
        return RetiroProgramado(id=id_retiro, lugar=lugar, fecha_programada=fecha,
                                url_seguimiento=f"https://fedex.simulado.invalid/retiros/{id_retiro}",
                                simulado=True)

    def consultar_estado(self, id_retiro: str) -> EstadoRetiro:
        fecha = _fecha_del_id(id_retiro)
        estado = ESTADO_RETIRADO if timezone.now() >= fecha else ESTADO_PROGRAMADO
        return EstadoRetiro(id=id_retiro, estado=estado, fecha_programada=fecha, simulado=True)
