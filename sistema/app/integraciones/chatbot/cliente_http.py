"""Cliente HTTP del Chatbot (GenLab §14; contrato del Grupo 5): headers `apikey` (clave publishable,
INTEGRACION_CHATBOT_KEY) y `x-chatbot-token` (INTEGRACION_CHATBOT_TOKEN, propio del grupo). Timeout 20 s.

Errores (contrato §5, criterio técnico del plan `plan-chatbot-pacientes.md`):
- 429: un único reintento después de `Retry-After` (máximo 10 s); si se repite, `ChatbotSaturado` (429).
- 503: el chatbot está apagado; se devuelve su `detail` tal cual (`ChatbotApagado`).
- 401, 5xx y timeout: error de integración genérico (base)."""
from __future__ import annotations

import time

from integraciones.base import ClienteHttpBase

from .protocolo import ChatbotApagado, ChatbotSaturado, RespuestaChatbot, validar_mensaje

ESPERA_MAXIMA_REINTENTO = 10.0
ESPERA_POR_DEFECTO = 5.0
MENSAJE_APAGADO = "El asistente no está disponible en este momento."


class ClienteHttpChatbot(ClienteHttpBase):
    servicio = "Chatbot"

    def encabezados(self) -> dict[str, str]:
        return {"apikey": self.configuracion.clave,
                "x-chatbot-token": self.configuracion.extras.get("TOKEN", "")}

    @staticmethod
    def _espera(respuesta) -> float:
        try:
            segundos = float(respuesta.headers.get("Retry-After", ESPERA_POR_DEFECTO))
        except (TypeError, ValueError):
            segundos = ESPERA_POR_DEFECTO
        return max(0.0, min(segundos, ESPERA_MAXIMA_REINTENTO))

    def _enviar(self, cuerpo: dict):
        return self.solicitar("POST", self.configuracion.url, json=cuerpo, estados_validos=(200, 429, 503))

    def consultar(self, mensaje: str, conversacion_id: str | None = None) -> RespuestaChatbot:
        validar_mensaje(mensaje)
        self.configuracion.requerir("url", "clave", "TOKEN")
        cuerpo = {"mensaje": mensaje, "conversacion_id": conversacion_id}
        respuesta = self._enviar(cuerpo)
        if respuesta.status_code == 429:
            time.sleep(self._espera(respuesta))
            respuesta = self._enviar(cuerpo)          # un solo reintento (contrato §5)
            if respuesta.status_code == 429:
                raise ChatbotSaturado()
        if respuesta.status_code == 503:
            try:
                detalle = respuesta.json().get("detail")
            except (ValueError, AttributeError):
                detalle = None
            raise ChatbotApagado(detalle if isinstance(detalle, str) and detalle.strip() else MENSAJE_APAGADO)
        datos = self.json(respuesta)
        datos = datos if isinstance(datos, dict) else {}
        return RespuestaChatbot(respuesta=str(datos.get("respuesta") or ""),
                                conversacion_id=(str(datos["conversacion_id"]) if datos.get("conversacion_id") is not None
                                                 else None),
                                tipo=str(datos.get("tipo") or ""))
