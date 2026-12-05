"""Stub del módulo de obras sociales con los ejemplos DEMO de GenLab §10.3 (datos de demostración
del proveedor, no del padrón SSSalud). Estado en memoria del proceso; determinista y sin red.
"""
from __future__ import annotations

import math
import uuid
from decimal import Decimal
from typing import Dict, Any

from config.errores import ErrorDeDominio

from .protocolo import (POR_PAGINA_MAXIMO, PDF_TAMANIO_MAXIMO, ObraSocialCatalogo,
                        PaginaObrasSociales, SolicitudExterna, ResultadoAutorizacion,
                        ResultadoRechazo, ResultadoDemanda)

_CATALOGO = (
    ObraSocialCatalogo("sim-os-001", "DEMO-001", "OSDE", "OSDE", Decimal("80")),
    ObraSocialCatalogo("sim-os-003", "DEMO-003", "Galeno", None, Decimal("70")),
    ObraSocialCatalogo("sim-os-006", "DEMO-006", "Accord Salud", None, Decimal("50")),
    ObraSocialCatalogo("sim-os-010", "DEMO-010", "Federada Salud", None, Decimal("40")),
)

# Registro en memoria de solicitudes creadas por el stub: id -> dict con estado, urls y obra_social.
_solicitudes: Dict[str, Dict[str, Any]] = {}


def reiniciar() -> None:
    """Solo para tests: limpia las solicitudes creadas por el stub."""
    _solicitudes.clear()


def _url_simulacion(token: str, operacion: str) -> str:
    """URL de simulación del stub. El token es distinto del id de solicitud (GenLab §10.5)."""
    return f"http://stub-obras-sociales/simulacion/{token}/{operacion}"


class StubObrasSociales:
    def listar_obras_sociales(self, *, buscar: str | None = None, pagina: int = 1,
                              por_pagina: int = 20) -> PaginaObrasSociales:
        por_pagina = max(1, min(por_pagina, POR_PAGINA_MAXIMO))
        pagina = max(1, pagina)
        termino = (buscar or "").casefold()
        coincidencias = [o for o in _CATALOGO if not termino or termino in o.nombre.casefold()
                         or termino in (o.sigla or "").casefold() or termino in (o.rnos_codigo or "").casefold()]
        inicio = (pagina - 1) * por_pagina
        return PaginaObrasSociales(
            obras_sociales=coincidencias[inicio:inicio + por_pagina], pagina=pagina, por_pagina=por_pagina,
            total=len(coincidencias), total_paginas=max(1, math.ceil(len(coincidencias) / por_pagina)),
            simulado=True,
        )

    def crear_solicitud(self, *, obra_social_id: str, paciente_nombre: str,
                        fecha: str, referencia_externa: str | None) -> SolicitudExterna:
        obra_social = next((o for o in _CATALOGO if o.id == obra_social_id), None)
        if obra_social is None:
            raise ErrorDeDominio(f"Obra social inexistente: {obra_social_id}.")
        solicitud_id = str(uuid.uuid4())
        token = str(uuid.uuid4())
        _solicitudes[solicitud_id] = {
            "estado": "pendiente",
            "urls_simulacion": {
                "autorizar": _url_simulacion(token, "autorizar"),
                "rechazar": _url_simulacion(token, "rechazar"),
            },
            "obra_social": {"id": obra_social.id, "rnos_codigo": obra_social.rnos_codigo,
                            "nombre": obra_social.nombre},
        }
        return SolicitudExterna(
            id=solicitud_id,
            estado="pendiente",
            urls_simulacion=_solicitudes[solicitud_id]["urls_simulacion"],
            paciente_nombre=paciente_nombre,
            fecha=fecha,
            referencia_externa=referencia_externa,
            obra_social=_solicitudes[solicitud_id]["obra_social"],
        )

    def autorizar_solicitud(self, *, url_autorizar: str,
                            porcentaje: int | None = None) -> ResultadoAutorizacion:
        """El stub no valida que la URL sea la devuelta al crear; solo responde el resultado."""
        if porcentaje is not None:
            porcentaje_cobertura = porcentaje
        else:
            porcentaje_cobertura = next((o.porcentaje_cobertura_informado for o in _CATALOGO
                                          if o.id in _solicitudes.get(next(iter(_solicitudes)), {}).get("obra_social", {}).get("id", "")),
                                         Decimal("50")) if _solicitudes else Decimal("50")
        return ResultadoAutorizacion(porcentaje_cobertura=int(porcentaje_cobertura),
                                     estado="autorizada")

    def rechazar_solicitud(self, *, url_rechazar: str, motivo: str) -> ResultadoRechazo:
        return ResultadoRechazo(motivo=motivo, estado="rechazada")

    def presentar_demanda_con_pdf(self, *, id_solicitud: str, pdf_bytes: bytes,
                                  nombre_archivo: str) -> ResultadoDemanda:
        if not nombre_archivo.lower().endswith(".pdf"):
            raise ErrorDeDominio("El archivo de demanda debe ser un PDF (.pdf).")
        if not pdf_bytes.startswith(b"%PDF-"):
            raise ErrorDeDominio("El contenido no es un PDF válido (debe comenzar con %PDF-).")
        if len(pdf_bytes) > PDF_TAMANIO_MAXIMO:
            raise ErrorDeDominio("El PDF de la demanda supera los 5 MB.")
        if id_solicitud not in _solicitudes:
            raise ErrorDeDominio(f"Solicitud inexistente: {id_solicitud}.")
        _solicitudes[id_solicitud]["estado"] = "demanda_en_curso"
        _solicitudes[id_solicitud]["demandas_presentadas"] = (
            _solicitudes[id_solicitud].get("demandas_presentadas", 0) + 1)
        return ResultadoDemanda(
            id_demanda=str(uuid.uuid4()),
            estado="demanda_en_curso",
            demandas_presentadas=_solicitudes[id_solicitud]["demandas_presentadas"],
        )
