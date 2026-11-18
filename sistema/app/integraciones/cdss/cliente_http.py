"""Cliente HTTP del CDSS (GenLab §7). El esquema completo de ranking no está publicado (GenLab P17):
se toleran elementos como texto o como objeto con `codigo`/`nombre`, sin inventar puntajes."""
from __future__ import annotations

from integraciones.base import ClienteHttpBase

from .protocolo import ConfiguracionCdss, PatologiaSugerida, SugerenciaPatologias


def _patologia(item) -> PatologiaSugerida | None:
    if isinstance(item, str) and item:
        return PatologiaSugerida(codigo=item)
    if isinstance(item, dict):
        codigo = item.get("codigo") or item.get("patologia")
        if codigo:
            nombre = item.get("nombre")
            return PatologiaSugerida(codigo=str(codigo), nombre=str(nombre) if nombre else None)
    return None


def _lista(valor) -> list[PatologiaSugerida]:
    if not isinstance(valor, list):
        return []
    return [p for p in (_patologia(item) for item in valor) if p is not None]


class ClienteHttpCdss(ClienteHttpBase):
    servicio = "CDSS"

    def encabezados(self) -> dict[str, str]:
        return {"X-API-Key": self.configuracion.clave}

    def sugerir_patologias(self, sctids: list[str]) -> SugerenciaPatologias:
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar(
            "POST", f"{self.configuracion.url}/api/v1/diagnostico",
            json={"sintomas": [str(s) for s in sctids]}, estados_validos=(200,),
        )
        cuerpo = self.json(respuesta)
        if not isinstance(cuerpo, dict):
            cuerpo = {}
        return SugerenciaPatologias(
            compatible=bool(cuerpo.get("compatible")),
            estrategia=cuerpo.get("estrategia"),
            patologias=_lista(cuerpo.get("patologias")),
            ranking=_lista(cuerpo.get("ranking")),
            mensaje=cuerpo.get("mensaje"),
        )

    def obtener_configuracion(self) -> ConfiguracionCdss:
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/api/v1/configuracion",
                                   lectura=True, estados_validos=(200,))
        cuerpo = self.json(respuesta)
        if not isinstance(cuerpo, dict):
            cuerpo = {}
        return ConfiguracionCdss(cliente=cuerpo.get("cliente"), estrategia=cuerpo.get("estrategia"))
