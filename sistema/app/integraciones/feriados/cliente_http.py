"""Cliente del calendario oficial de feriados (argentina.gob.ar). Archivo público, sin clave.
URL: `<INTEGRACION_FERIADOS_URL>/holidays-<año>-es.json`; por defecto, la carpeta pública del sitio."""
from __future__ import annotations

from config.errores import IntegracionNoDisponible
from integraciones.base import ClienteHttpBase

from .protocolo import CalendarioAnual, interpretar


class ClienteHttpFeriados(ClienteHttpBase):
    servicio = "Feriados"
    reintentos_lectura = 1

    def encabezados(self) -> dict[str, str]:
        return {"Accept": "application/json"}

    def calendario(self, anio: int) -> CalendarioAnual:
        self.configuracion.requerir("url")
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/holidays-{anio}-es.json", lectura=True,
                                   estados_validos=(200, 404), follow_redirects=True)
        if respuesta.status_code == 404:
            return CalendarioAnual(anio=anio, publicado=False)
        try:
            feriados = interpretar(anio, self.json(respuesta))
        except (ValueError, TypeError, AttributeError) as exc:
            raise IntegracionNoDisponible("Respuesta de la integración con formato inválido.",
                                          servicio=self.servicio) from exc
        return CalendarioAnual(anio=anio, publicado=True, feriados=feriados)
