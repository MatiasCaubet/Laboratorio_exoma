"""Cliente HTTP del Módulo de familiograma (GenLab §9). POST a la BASE exacta, sin repetir el sufijo."""
from __future__ import annotations

from integraciones.base import ClienteHttpBase

from .protocolo import (
    CatalogoParentescos, FamiliogramaGenerado, Parentesco, PersonaFamiliograma, a_json, validar_personas,
)


class ClienteHttpFamiliograma(ClienteHttpBase):
    servicio = "Familiograma"

    def encabezados(self) -> dict[str, str]:
        return {"x-api-key": self.configuracion.clave}

    def obtener_parentescos(self) -> CatalogoParentescos:
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/parentescos", lectura=True,
                                   estados_validos=(200,))
        cuerpo = self.json(respuesta)
        items = cuerpo if isinstance(cuerpo, list) else []
        return CatalogoParentescos(parentescos=[
            Parentesco(id=int(i["id"]), parentesco=str(i["parentesco"]))
            for i in items if isinstance(i, dict) and "id" in i and "parentesco" in i
        ])

    def generar_familiograma(self, personas: list[PersonaFamiliograma]) -> FamiliogramaGenerado:
        validar_personas(personas)
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar("POST", self.configuracion.url,
                                   json={"personas": [a_json(p) for p in personas]}, estados_validos=(200,))
        cuerpo = self.json(respuesta)
        imagen = cuerpo.get("imagen") if isinstance(cuerpo, dict) else None
        if not isinstance(imagen, dict) or not imagen.get("base64"):
            from config.errores import IntegracionNoDisponible
            raise IntegracionNoDisponible("El familiograma no devolvió imagen.", servicio=self.servicio)
        advertencias = cuerpo.get("advertencias") or []
        return FamiliogramaGenerado(
            tipo_mime=str(imagen.get("tipo") or "image/svg+xml"),
            contenido_base64=str(imagen["base64"]),
            advertencias=[str(a) for a in advertencias] if isinstance(advertencias, list) else [],
        )
