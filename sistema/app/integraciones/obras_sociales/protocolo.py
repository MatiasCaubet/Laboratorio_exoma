"""Módulo de obras sociales (módulo 6; LEL S21; D-25).

Expone el catálogo y las operaciones de solicitud de cobertura: crear solicitud (POST /solicitudes),
autorizar y rechazar mediante las URLs de simulación recibidas, y presentar demanda en PDF
(POST /solicitudes/{id}/demanda). El % de cobertura se conserva como dato informado por el módulo
y NO se aplica al cobro (P-06, R-02). No se expone desistir_solicitud (la API no tiene "cancelar";
el desistimiento es cierre local, D-33) ni consultar_urls_simulacion (las URLs viajan en la respuesta
de POST /solicitudes; no hay GET /solicitudes/{id} para consultarlas, ver P-57).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

POR_PAGINA_MAXIMO = 100

PDF_TAMANIO_MAXIMO = 5 * 1024 * 1024  # 5 MB (GenLab §10.7)


@dataclass(frozen=True)
class ObraSocialCatalogo:
    id: str
    rnos_codigo: str | None
    nombre: str
    sigla: str | None
    porcentaje_cobertura_informado: Decimal | None


@dataclass(frozen=True)
class PaginaObrasSociales:
    obras_sociales: list[ObraSocialCatalogo]
    pagina: int
    por_pagina: int
    total: int | None
    total_paginas: int | None
    simulado: bool = False


@dataclass(frozen=True)
class SolicitudExterna:
    """Respuesta de POST /solicitudes (GenLab §10.4, §10.5)."""

    id: str
    estado: str
    urls_simulacion: dict[str, str]  # {"autorizar": "<url>", "rechazar": "<url>"}
    paciente_nombre: str
    fecha: str
    referencia_externa: str | None
    obra_social: dict | None  # {"id", "rnos_codigo", "nombre"} o None


@dataclass(frozen=True)
class ResultadoAutorizacion:
    """Respuesta de POST a la URL de simulación de autorizar (GenLab §10.6, §10.8)."""

    porcentaje_cobertura: int | None
    estado: str


@dataclass(frozen=True)
class ResultadoRechazo:
    """Respuesta de POST a la URL de simulación de rechazar (GenLab §10.6, §10.8)."""

    motivo: str | None
    estado: str


@dataclass(frozen=True)
class ResultadoDemanda:
    """Respuesta de POST /solicitudes/{id}/demanda (GenLab §10.7)."""

    id_demanda: str | None
    estado: str
    demandas_presentadas: int


class ClienteObrasSociales(Protocol):
    def listar_obras_sociales(self, *, buscar: str | None = None, pagina: int = 1,
                              por_pagina: int = 20) -> PaginaObrasSociales: ...

    def crear_solicitud(self, *, obra_social_id: str, paciente_nombre: str,
                        fecha: str, referencia_externa: str | None) -> SolicitudExterna: ...

    def autorizar_solicitud(self, *, url_autorizar: str,
                            porcentaje: int | None = None) -> ResultadoAutorizacion: ...

    def rechazar_solicitud(self, *, url_rechazar: str, motivo: str) -> ResultadoRechazo: ...

    def presentar_demanda_con_pdf(self, *, id_solicitud: str, pdf_bytes: bytes,
                                  nombre_archivo: str) -> ResultadoDemanda: ...
