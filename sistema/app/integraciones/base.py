"""Infraestructura común de los adaptadores de integración (fase 03).

Criterio técnico derivado (docs/guias/integraciones.md §1 y conciliacion_genlab.md):
- Cada API se configura con INTEGRACION_<API>_MODO=stub|http, _URL, _KEY y _TIMEOUT.
- Las claves solo las lee el backend; nunca se incluyen en mensajes de error ni en logs.
- Los errores del proveedor se normalizan a excepciones del core (GenLab §5.2) y la API
  las traduce a HTTP una sola vez en config/api.py.
- Un error de integración nunca se convierte en éxito simulado (GenLab §16.1.7): si el modo
  es http y falta configuración, se informa «no configurada».
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from config.errores import IntegracionNoDisponible, IntegracionRechazada

MODO_STUB = "stub"
MODO_HTTP = "http"
MODOS = (MODO_STUB, MODO_HTTP)


@dataclass(frozen=True)
class ConfiguracionIntegracion:
    """Valores de entorno de una integración. `extras` guarda credenciales adicionales del proveedor."""

    nombre: str
    modo: str
    url: str
    clave: str
    timeout: float
    extras: dict[str, str] = field(default_factory=dict)

    def requerir(self, *campos: str) -> None:
        """Falla en forma explicable si falta un dato obligatorio para el modo http (GenLab §16.2)."""
        faltantes = []
        for campo in campos:
            valor = getattr(self, campo, None) if campo in ("url", "clave") else self.extras.get(campo)
            if not valor:
                faltantes.append(campo)
        if faltantes:
            raise IntegracionNoDisponible(
                f"La integración {self.nombre} no está configurada.", servicio=self.nombre,
            )


def _variable(nombre_api: str, sufijo: str, defecto: str = "") -> str:
    return os.environ.get(f"INTEGRACION_{nombre_api.upper()}_{sufijo}", defecto).strip()


def leer_configuracion(nombre_api: str, *, timeout_defecto: float = 10.0,
                       extras: tuple[str, ...] = (), modo_defecto: str = MODO_STUB,
                       url_defecto: str = "", alias_clave: str = "") -> ConfiguracionIntegracion:
    """Lee la configuración en cada llamada, así los cambios de entorno (y los tests) se respetan.

    `url_defecto` solo se usa para URLs públicas documentadas; `alias_clave` admite el nombre de
    variable del instructivo del proveedor (p. ej. SNOMED_API_KEY) cuando falta INTEGRACION_<API>_KEY.
    """
    modo = (_variable(nombre_api, "MODO", modo_defecto) or modo_defecto).lower()
    if modo not in MODOS:
        raise IntegracionNoDisponible(
            f"Modo inválido para la integración {nombre_api}.", servicio=nombre_api,
        )
    try:
        timeout = float(_variable(nombre_api, "TIMEOUT") or timeout_defecto)
    except ValueError:
        timeout = timeout_defecto
    return ConfiguracionIntegracion(
        nombre=nombre_api,
        modo=modo,
        url=(_variable(nombre_api, "URL") or url_defecto).rstrip("/"),
        clave=_variable(nombre_api, "KEY") or (os.environ.get(alias_clave, "").strip() if alias_clave else ""),
        timeout=timeout,
        extras={extra: _variable(nombre_api, extra) for extra in extras},
    )


def _mensaje_proveedor(respuesta: httpx.Response) -> str:
    """Extrae code y message del JSON del proveedor para no ocultar la causa real (GenLab §5.2)."""
    try:
        cuerpo = respuesta.json()
    except ValueError:
        return f"HTTP {respuesta.status_code} sin cuerpo JSON"
    if isinstance(cuerpo, dict):
        codigo = cuerpo.get("code")
        mensaje = (
            cuerpo.get("detalle")
            or cuerpo.get("detail")
            or cuerpo.get("message")
            or cuerpo.get("mensaje")
        )
        error = cuerpo.get("error")
        if isinstance(error, str):
            mensaje = mensaje or error
        elif isinstance(error, dict) and isinstance(error.get("mensaje"), str):
            mensaje = mensaje or error["mensaje"]
        partes = []
        if isinstance(codigo, str) and codigo:
            partes.append(f"code={codigo}")
        if isinstance(mensaje, str) and mensaje:
            partes.append(f"message={mensaje}")
        if partes:
            return "; ".join(partes)
        return f"HTTP {respuesta.status_code} sin cuerpo interpretable"
    return f"HTTP {respuesta.status_code} respuesta no es un objeto JSON"


class ClienteHttpBase:
    """Transporte común: timeout, reintentos limitados de lectura y traducción de errores.

    `transport` permite inyectar httpx.MockTransport en los tests; en producción es None.
    """

    servicio = "integracion"
    reintentos_lectura = 0          # CT: solo lecturas idempotentes; las altas nunca se reintentan (GenLab §5.3)
    espera_reintento = 0.5

    def __init__(self, configuracion: ConfiguracionIntegracion, transport: httpx.BaseTransport | None = None):
        self.configuracion = configuracion
        self._transport = transport

    def encabezados(self) -> dict[str, str]:
        return {}

    def _cliente(self) -> httpx.Client:
        return httpx.Client(timeout=self.configuracion.timeout, transport=self._transport,
                            headers=self.encabezados())

    def solicitar(self, metodo: str, url: str, *, lectura: bool = False,
                  estados_validos: tuple[int, ...] = (200, 201, 202), **kwargs: Any) -> httpx.Response:
        intentos = 1 + (self.reintentos_lectura if lectura else 0)
        ultima: httpx.Response | None = None
        for intento in range(intentos):
            try:
                with self._cliente() as cliente:
                    ultima = cliente.request(metodo, url, **kwargs)
            except httpx.HTTPError as exc:
                # Log temporal de diagnóstico (no incluye secretos, cuerpos ni códigos 2FA)
                url_final = getattr(getattr(exc, "request", None), "url", url)
                status = getattr(getattr(exc, "response", None), "status_code", None)
                print(
                    f"[DEBUG 2FA integración] tipo_excepcion={type(exc).__name__}, "
                    f"status={status}, url_final={url_final}, servicio={self.servicio}"
                )
                if intento + 1 < intentos:
                    time.sleep(self.espera_reintento)
                    continue
                raise IntegracionNoDisponible(
                    f"La integración {self.servicio} no responde.", servicio=self.servicio,
                ) from exc
            if ultima.status_code in (500, 502, 503, 504) and intento + 1 < intentos:
                time.sleep(self.espera_reintento)
                continue
            break
        assert ultima is not None
        return self._verificar(ultima, estados_validos)

    def _verificar(self, respuesta: httpx.Response, estados_validos: tuple[int, ...]) -> httpx.Response:
        if respuesta.status_code in estados_validos:
            return respuesta
        if respuesta.status_code in (401, 403):
            # Error de configuración propio (clave inválida): no se muestra al usuario final.
            raise IntegracionNoDisponible(
                f"La integración {self.servicio} rechazó las credenciales configuradas.",
                servicio=self.servicio, http_status=respuesta.status_code,
            )
        if respuesta.status_code >= 500 or respuesta.status_code == 429:
            raise IntegracionNoDisponible(
                f"La integración {self.servicio} no está disponible.",
                servicio=self.servicio, http_status=respuesta.status_code,
            )
        raise IntegracionRechazada(
            f"La integración {self.servicio} rechazó la solicitud.",
            servicio=self.servicio, http_status=respuesta.status_code,
            detalle_proveedor=_mensaje_proveedor(respuesta),
        )

    def json(self, respuesta: httpx.Response) -> Any:
        try:
            return respuesta.json()
        except ValueError as exc:
            raise IntegracionNoDisponible("Respuesta de la integración con formato inválido.",
                                          servicio=self.servicio, http_status=respuesta.status_code) from exc
