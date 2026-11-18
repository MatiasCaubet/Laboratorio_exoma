"""Cliente HTTP del Chatbot (GenLab §14): headers `apikey` (clave publishable, INTEGRACION_CHATBOT_KEY)
y `x-chatbot-token` (INTEGRACION_CHATBOT_TOKEN, propio del grupo). Timeout sugerido 20 s.
429 → no disponible (el reintento único con Retry-After lo decide el servicio llamador)."""
from __future__ import annotations

from integraciones.base import ClienteHttpBase

from .protocolo import RespuestaChatbot, validar_mensaje


class ClienteHttpChatbot(ClienteHttpBase):
    servicio = "Chatbot"

    def encabezados(self) -> dict[str, str]:
        return {"apikey": self.configuracion.clave,
                "x-chatbot-token": self.configuracion.extras.get("TOKEN", "")}

    def consultar(self, mensaje: str, conversacion_id: str | None = None) -> RespuestaChatbot:
        validar_mensaje(mensaje)
        self.configuracion.requerir("url", "clave", "TOKEN")
        respuesta = self.solicitar("POST", self.configuracion.url,
                                   json={"mensaje": mensaje, "conversacion_id": conversacion_id},
                                   estados_validos=(200,))
        cuerpo = self.json(respuesta)
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        return RespuestaChatbot(respuesta=str(cuerpo.get("respuesta") or ""),
                                conversacion_id=cuerpo.get("conversacion_id"),
                                tipo=str(cuerpo.get("tipo") or ""))
