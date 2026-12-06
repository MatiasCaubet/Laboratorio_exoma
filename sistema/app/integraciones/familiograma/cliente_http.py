"""Cliente HTTP del Módulo de familiograma (GenLab §9). POST a la BASE exacta, sin repetir el sufijo."""
from __future__ import annotations

from integraciones.base import ClienteHttpBase

import re

from .protocolo import (
    CatalogoParentescos, FamiliogramaGenerado, InformacionFamiliarNoRepresentable, Parentesco, PersonaFamiliograma,
    a_json, validar_personas,
)

_MAX_DETALLES = 5
_PREFIJO_CODIGO = re.compile(r"^[A-Z_]+:\s*")


def _mensaje_422(cuerpo) -> tuple[str, list[str]]:
    """`{"error": {"mensaje", "detalles": [{"ruta", "mensaje": "CODIGO: texto"}]}}` (CONTRATO_API.md §11).

    Devuelve un mensaje legible para el Médico y la lista de detalles sin el código técnico del prefijo.
    """
    error = cuerpo.get("error") if isinstance(cuerpo, dict) else None
    error = error if isinstance(error, dict) else {}
    detalles = []
    for detalle in error.get("detalles") or []:
        texto = detalle.get("mensaje") if isinstance(detalle, dict) else None
        if isinstance(texto, str) and texto.strip():
            detalles.append(_PREFIJO_CODIGO.sub("", texto.strip()))
    detalles = detalles[:_MAX_DETALLES]
    base = "El Módulo de familiograma no pudo representar la Información familiar"
    mensaje = f"{base}: {' '.join(detalles)}" if detalles else f"{base}."
    return mensaje, detalles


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
        try:
            return CatalogoParentescos(parentescos=[
                Parentesco(id=int(i["id"]), parentesco=str(i["parentesco"]))
                for i in items if isinstance(i, dict) and "id" in i and "parentesco" in i
            ])
        except (TypeError, ValueError) as exc:
            from config.errores import IntegracionNoDisponible
            raise IntegracionNoDisponible("Respuesta de la integración con formato inválido.",
                                          servicio=self.servicio, http_status=respuesta.status_code) from exc

    def generar_familiograma(self, personas: list[PersonaFamiliograma]) -> FamiliogramaGenerado:
        validar_personas(personas)
        self.configuracion.requerir("url", "clave")
        # Sin `opciones.reglaSospecha`: la validación es V01 del core (D-23) y el evaluador del módulo hoy responde 502.
        respuesta = self.solicitar("POST", self.configuracion.url,
                                   json={"personas": [a_json(p) for p in personas]}, estados_validos=(200, 422))
        cuerpo = self.json(respuesta)
        if respuesta.status_code == 422:
            raise InformacionFamiliarNoRepresentable(*_mensaje_422(cuerpo))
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
