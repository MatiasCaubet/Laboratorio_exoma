"""Módulo de avisos (módulo 7; LEL O41). Contrato operativo: Email 2.1.0 (GenLab §13).

Solo canal correo (P-30). Qué eventos generan aviso: P-12 (lo decide el módulo notificaciones).
El POST es asíncrono: «aceptado» no significa «enviado». La clave de idempotencia la asigna el evento
de negocio y se reutiliza en cada reintento (GenLab §5.3, §13.5).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

CANAL_CORREO = "email"
MAX_DESTINATARIOS = 50
MAX_ASUNTO = 200
MAX_MENSAJE = 10_000
MAX_CLAVE_IDEMPOTENCIA = 200


@dataclass(frozen=True)
class AvisoAceptado:
    id: str
    estado: str
    creado: bool
    simulado: bool = False


@dataclass(frozen=True)
class EnvioAviso:
    destino: str
    estado: str
    intentos: int | None = None
    ultimo_error: str | None = None


@dataclass(frozen=True)
class EstadoAviso:
    """`pendiente` con `ultimo_error` no es fallido (GenLab §13.7)."""

    id: str
    estado: str
    envios: list[EnvioAviso] = field(default_factory=list)
    simulado: bool = False


class ClienteAvisos(Protocol):
    def enviar_aviso(self, *, asunto: str, mensaje: str, destinatarios: list[str],
                     clave_idempotencia: str, referencia: str | None = None) -> AvisoAceptado: ...

    def consultar_aviso(self, id_aviso: str) -> EstadoAviso: ...


def validar_aviso(asunto: str, mensaje: str, destinatarios: list[str], clave_idempotencia: str) -> None:
    """Límites documentados (GenLab §13.4) verificados antes de llamar, sin enviar nada parcial."""
    from config.errores import ErrorDeDominio

    if not asunto.strip() or len(asunto) > MAX_ASUNTO:
        raise ErrorDeDominio("Asunto de aviso inválido.")
    if not mensaje.strip() or len(mensaje) > MAX_MENSAJE:
        raise ErrorDeDominio("Mensaje de aviso inválido.")
    if not 1 <= len(destinatarios) <= MAX_DESTINATARIOS:
        raise ErrorDeDominio("Cantidad de destinatarios inválida.")
    if not clave_idempotencia or len(clave_idempotencia) > MAX_CLAVE_IDEMPOTENCIA:
        raise ErrorDeDominio("Clave de idempotencia inválida.")
