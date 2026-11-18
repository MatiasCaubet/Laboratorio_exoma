"""Chatbot de pacientes (módulo 8; LEL S20; ESC-34). Desarrollar el chatbot está fuera de alcance.

Nunca se le envían datos personales ni resultados (GenLab §14.7). La respuesta se muestra tal cual,
según su `tipo`; la derivación a una persona no se implementa (zona gris 29).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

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


def validar_mensaje(mensaje: str) -> None:
    from config.errores import ErrorDeDominio

    if not mensaje or not mensaje.strip() or len(mensaje) > LARGO_MAXIMO_MENSAJE:
        raise ErrorDeDominio("El mensaje debe tener entre 1 y 1000 caracteres.")
