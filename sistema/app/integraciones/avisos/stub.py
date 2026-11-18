"""Stub de avisos: no envía correos. Reproduce la idempotencia documentada (misma clave y contenido →
mismo aviso, `creado=False`; otro contenido → rechazo) con estado en memoria del proceso (CT)."""
from __future__ import annotations

import json
import threading
import uuid

from config.errores import IntegracionRechazada

from .protocolo import AvisoAceptado, EnvioAviso, EstadoAviso, validar_aviso

_lock = threading.Lock()
_avisos: dict[str, dict] = {}


def reiniciar() -> None:
    """Solo para tests."""
    with _lock:
        _avisos.clear()


class StubAvisos:
    def enviar_aviso(self, *, asunto: str, mensaje: str, destinatarios: list[str],
                     clave_idempotencia: str, referencia: str | None = None) -> AvisoAceptado:
        validar_aviso(asunto, mensaje, destinatarios, clave_idempotencia)
        contenido = json.dumps([asunto, mensaje, referencia, destinatarios], ensure_ascii=False)
        with _lock:
            previo = _avisos.get(clave_idempotencia)
            if previo is not None:
                if previo["contenido"] != contenido:
                    raise IntegracionRechazada("Idempotency-Key utilizada con otro contenido.", servicio="Avisos",
                                               http_status=409)
                return AvisoAceptado(id=previo["id"], estado="pendiente", creado=False, simulado=True)
            id_aviso = str(uuid.uuid5(uuid.NAMESPACE_URL, f"aviso-simulado:{clave_idempotencia}"))
            _avisos[clave_idempotencia] = {"id": id_aviso, "contenido": contenido, "destinatarios": destinatarios}
        return AvisoAceptado(id=id_aviso, estado="pendiente", creado=True, simulado=True)

    def consultar_aviso(self, id_aviso: str) -> EstadoAviso:
        with _lock:
            aviso = next((a for a in _avisos.values() if a["id"] == id_aviso), None)
        if aviso is None:
            raise IntegracionRechazada("Aviso no encontrado.", servicio="Avisos", http_status=404)
        return EstadoAviso(id=id_aviso, estado="pendiente",
                           envios=[EnvioAviso(destino=d, estado="pendiente", intentos=0)
                                   for d in aviso["destinatarios"]], simulado=True)
