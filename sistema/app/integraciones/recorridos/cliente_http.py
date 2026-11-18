"""Cliente HTTP de optimización de recorridos (GenLab §12). La autenticación no está documentada:
si se configura una clave se envía como X-API-Key (CT, a confirmar con el proveedor, GenLab P14)."""
from __future__ import annotations

from integraciones.base import ClienteHttpBase

from .protocolo import Coordenada, RecorridoOptimizado, validar_coordenadas, verificar_extremos


class ClienteHttpRecorridos(ClienteHttpBase):
    servicio = "Recorridos"

    def encabezados(self) -> dict[str, str]:
        return {"X-API-Key": self.configuracion.clave} if self.configuracion.clave else {}

    def optimizar(self, coordenadas: list[Coordenada]) -> RecorridoOptimizado:
        validar_coordenadas(coordenadas)
        self.configuracion.requerir("url")
        respuesta = self.solicitar("POST", self.configuracion.url,
                                   json={"coordenadas": [{"lat": c.lat, "lon": c.lon} for c in coordenadas]},
                                   estados_validos=(200,))
        cuerpo = self.json(respuesta)
        items = cuerpo.get("coordenadas") if isinstance(cuerpo, dict) else None
        try:
            recibidas = [Coordenada(lat=float(i["lat"]), lon=float(i["lon"])) for i in items or []]
        except (KeyError, TypeError, ValueError):
            recibidas = []
        verificar_extremos(coordenadas, recibidas)
        return RecorridoOptimizado(coordenadas=recibidas)
