"""Cliente HTTP de FedEx (GenLab §11). Alta con Basic Auth (INTEGRACION_FEDEX_USER/PASSWORD);
seguimiento público por UUID. El POST exige hora argentina sin sufijo de zona (YYYY-MM-DDTHH:mm:ss)."""
from __future__ import annotations

import re
from datetime import datetime
from zoneinfo import ZoneInfo

from django.utils import timezone

from config.errores import IntegracionNoDisponible, IntegracionRechazada
from integraciones.base import ClienteHttpBase

from .protocolo import EstadoRetiro, RetiroProgramado, validar_retiro

ZONA_ARGENTINA = ZoneInfo("America/Argentina/Buenos_Aires")
_UUID = re.compile(r"^[0-9a-fA-F-]{36}$")


def _fecha(valor) -> datetime | None:
    try:
        return datetime.fromisoformat(str(valor)) if valor else None
    except ValueError:
        return None


class ClienteHttpFedex(ClienteHttpBase):
    servicio = "FedEx"

    def programar_retiro(self, *, lugar: str, fecha_programada: datetime) -> RetiroProgramado:
        validar_retiro(lugar, fecha_programada, timezone.now())
        self.configuracion.requerir("url", "USER", "PASSWORD")
        local = fecha_programada.astimezone(ZONA_ARGENTINA).replace(tzinfo=None, microsecond=0)
        respuesta = self.solicitar(
            "POST", f"{self.configuracion.url}/retiros",
            auth=(self.configuracion.extras["USER"], self.configuracion.extras["PASSWORD"]),
            json={"lugar": lugar, "fecha_programada": local.isoformat()}, estados_validos=(201,),
        )
        cuerpo = self.json(respuesta)
        retiro = cuerpo.get("retiro") if isinstance(cuerpo, dict) else None
        if not isinstance(retiro, dict) or not retiro.get("id") or not retiro.get("url_seguimiento"):
            raise IntegracionNoDisponible("FedEx no devolvió el retiro programado.", servicio=self.servicio)
        return RetiroProgramado(id=str(retiro["id"]), lugar=str(retiro.get("lugar") or lugar),
                                fecha_programada=_fecha(retiro.get("fecha_programada")) or fecha_programada,
                                url_seguimiento=str(retiro["url_seguimiento"]))

    def consultar_estado(self, id_retiro: str) -> EstadoRetiro:
        if not _UUID.match(id_retiro or ""):
            raise IntegracionRechazada("Identificador de retiro inválido.", servicio=self.servicio)
        self.configuracion.requerir("url")
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/retiros/{id_retiro}", lectura=True,
                                   estados_validos=(200,))
        cuerpo = self.json(respuesta)
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        return EstadoRetiro(id=str(cuerpo.get("id") or id_retiro), estado=str(cuerpo.get("estado") or ""),
                            fecha_programada=_fecha(cuerpo.get("fecha_programada")))
