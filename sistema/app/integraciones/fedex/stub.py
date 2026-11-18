"""Stub de FedEx: replica la regla documentada del estado (PROGRAMADO antes de la fecha, RETIRADO al
alcanzarla, GenLab §11.4). Estado en memoria del proceso (CT); la URL de seguimiento es ficticia."""
from __future__ import annotations

import threading
import uuid
from datetime import datetime

from django.utils import timezone

from config.errores import IntegracionRechazada

from .protocolo import ESTADO_PROGRAMADO, ESTADO_RETIRADO, EstadoRetiro, RetiroProgramado, validar_retiro

_lock = threading.Lock()
_retiros: dict[str, RetiroProgramado] = {}


def reiniciar() -> None:
    """Solo para tests."""
    with _lock:
        _retiros.clear()


class StubFedex:
    def programar_retiro(self, *, lugar: str, fecha_programada: datetime) -> RetiroProgramado:
        validar_retiro(lugar, fecha_programada, timezone.now())
        id_retiro = str(uuid.uuid4())
        retiro = RetiroProgramado(id=id_retiro, lugar=lugar, fecha_programada=fecha_programada,
                                  url_seguimiento=f"https://fedex.simulado.invalid/retiros/{id_retiro}",
                                  simulado=True)
        with _lock:
            _retiros[id_retiro] = retiro
        return retiro

    def consultar_estado(self, id_retiro: str) -> EstadoRetiro:
        with _lock:
            retiro = _retiros.get(id_retiro)
        if retiro is None:
            raise IntegracionRechazada("Retiro inexistente.", servicio="FedEx", http_status=404)
        estado = ESTADO_RETIRADO if timezone.now() >= retiro.fecha_programada else ESTADO_PROGRAMADO
        return EstadoRetiro(id=id_retiro, estado=estado, fecha_programada=retiro.fecha_programada, simulado=True)
