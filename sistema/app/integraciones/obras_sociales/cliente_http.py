"""Cliente HTTP del Módulo de obras sociales, solo GET /obras-sociales (GenLab §10.3).
El parámetro de página no está documentado explícitamente; se envía `pagina`, igual que la respuesta."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from integraciones.base import ClienteHttpBase

from .protocolo import POR_PAGINA_MAXIMO, ObraSocialCatalogo, PaginaObrasSociales


def _decimal(valor) -> Decimal | None:
    try:
        return None if valor is None else Decimal(str(valor))
    except InvalidOperation:
        return None


def _entero(valor) -> int | None:
    return valor if isinstance(valor, int) else None


class ClienteHttpObrasSociales(ClienteHttpBase):
    servicio = "Obras sociales"

    def encabezados(self) -> dict[str, str]:
        return {"x-api-key": self.configuracion.clave}

    def listar_obras_sociales(self, *, buscar: str | None = None, pagina: int = 1,
                              por_pagina: int = 20) -> PaginaObrasSociales:
        self.configuracion.requerir("url", "clave")
        params: dict = {"pagina": pagina, "por_pagina": max(1, min(por_pagina, POR_PAGINA_MAXIMO))}
        if buscar:
            params["buscar"] = buscar
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/obras-sociales", lectura=True,
                                   params=params, estados_validos=(200,))
        cuerpo = self.json(respuesta)
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        obras = [
            ObraSocialCatalogo(id=str(i["id"]), rnos_codigo=i.get("rnos_codigo"), nombre=str(i["nombre"]),
                               sigla=i.get("sigla"),
                               porcentaje_cobertura_informado=_decimal(i.get("porcentaje_cobertura")))
            for i in (cuerpo.get("datos") or []) if isinstance(i, dict) and i.get("id") and i.get("nombre")
        ]
        return PaginaObrasSociales(
            obras_sociales=obras, pagina=_entero(cuerpo.get("pagina")) or pagina,
            por_pagina=_entero(cuerpo.get("por_pagina")) or params["por_pagina"],
            total=_entero(cuerpo.get("total")), total_paginas=_entero(cuerpo.get("total_paginas")),
        )
