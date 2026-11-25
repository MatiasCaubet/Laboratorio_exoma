"""Chatbot de pacientes (módulo 8; LEL S20; ESC-34). Desarrollar el chatbot está fuera de alcance.

Nunca se le envían datos personales ni resultados (GenLab §14.7). La respuesta se muestra tal cual,
según su `tipo`; la derivación a una persona no se implementa (zona gris 29).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from config.errores import ErrorDeDominio

LARGO_MAXIMO_MENSAJE = 1000
TIPOS_RESPUESTA = ("respuesta", "fuera_de_alcance", "derivar_medico", "sin_informacion")


@dataclass(frozen=True)
class RespuestaChatbot:
    respuesta: str
    conversacion_id: str | None
    tipo: str
    simulado: bool = False


class ClienteChatbot(Protocol):
    def consultar(self, mensaje: str, conversacion_id: str | None = None) -> RespuestaChatbot: ...


class ChatbotSaturado(ErrorDeDominio):
    """El servicio siguió respondiendo 429 después del reintento único (contrato §5)."""
    status_code = 429

    def __init__(self, mensaje: str = "El asistente recibió muchas consultas. Probá de nuevo en unos segundos."):
        super().__init__(mensaje)


class ChatbotApagado(ErrorDeDominio):
    """El chatbot está apagado (503): su `detail` se muestra tal cual (contrato §5)."""
    status_code = 503


def validar_mensaje(mensaje: str) -> None:
    if not mensaje or not mensaje.strip() or len(mensaje) > LARGO_MAXIMO_MENSAJE:
        raise ErrorDeDominio("El mensaje debe tener entre 1 y 1000 caracteres.")
