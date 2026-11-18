"""Cliente HTTP de avisos por correo (Email 2.1.0, GenLab §13). El POST nunca se reintenta solo:
el reintento lo decide quien persiste la clave de idempotencia (GenLab §5.3)."""
from __future__ import annotations

import re

from config.errores import IntegracionRechazada
from integraciones.base import ClienteHttpBase

from .protocolo import CANAL_CORREO, AvisoAceptado, EnvioAviso, EstadoAviso, validar_aviso

_UUID = re.compile(r"^[0-9a-fA-F-]{36}$")


class ClienteHttpAvisos(ClienteHttpBase):
    servicio = "Avisos"

    def encabezados(self) -> dict[str, str]:
        return {"X-API-Key": self.configuracion.clave}

    def enviar_aviso(self, *, asunto: str, mensaje: str, destinatarios: list[str],
                     clave_idempotencia: str, referencia: str | None = None) -> AvisoAceptado:
        validar_aviso(asunto, mensaje, destinatarios, clave_idempotencia)
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar(
            "POST", f"{self.configuracion.url}/avisos",
            headers={"Idempotency-Key": clave_idempotencia},
            json={"asunto": asunto, "mensaje": mensaje, "referencia": referencia,
                  "destinatarios": [{"canal": CANAL_CORREO, "destino": d} for d in destinatarios]},
            estados_validos=(200, 202),
        )
        cuerpo = self.json(respuesta)
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        return AvisoAceptado(id=str(cuerpo.get("id") or ""), estado=str(cuerpo.get("estado") or ""),
                             creado=bool(cuerpo.get("creado")))

    def consultar_aviso(self, id_aviso: str) -> EstadoAviso:
        if not _UUID.match(id_aviso or ""):
            raise IntegracionRechazada("Identificador de aviso inválido.", servicio=self.servicio)
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/avisos/{id_aviso}", lectura=True,
                                   estados_validos=(200,))
        cuerpo = self.json(respuesta)
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        envios = [EnvioAviso(destino=str(e.get("destino") or ""), estado=str(e.get("estado") or ""),
                             intentos=e.get("intentos"), ultimo_error=e.get("ultimo_error"))
                  for e in (cuerpo.get("envios") or []) if isinstance(e, dict)]
        return EstadoAviso(id=str(cuerpo.get("id") or id_aviso), estado=str(cuerpo.get("estado") or ""),
                           envios=envios)
