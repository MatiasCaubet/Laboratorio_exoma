"""Stub del Chatbot: respuesta fija marcada como simulada, sin contenido clínico (GenLab §14.6)."""
from __future__ import annotations

import uuid

from .protocolo import RespuestaChatbot, validar_mensaje


class StubChatbot:
    def consultar(self, mensaje: str, conversacion_id: str | None = None) -> RespuestaChatbot:
        validar_mensaje(mensaje)
        return RespuestaChatbot(
            respuesta="Respuesta simulada del asistente automático. No reemplaza la consulta médica.",
            conversacion_id=conversacion_id or str(uuid.uuid4()),
            tipo="sin_informacion",
            simulado=True,
        )
