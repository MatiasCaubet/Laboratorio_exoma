"""Integraciones externas del core (fase 03). Ver docs/guias/integraciones.md.

Uso desde un servicio:  cliente = obtener_cliente("snomed");  cliente.buscar_sintomas("fiebre")

`INTEGRACION_<API>_MODO=stub|http` elige la implementación (por defecto stub; SNOMED por defecto http,
D-09). Los simuladores internos (ministerio, facility, bot_mensajeria, pago) solo tienen modo stub.
"""
from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module

from config.errores import IntegracionNoDisponible

from .base import MODO_HTTP, MODO_STUB, leer_configuracion


@dataclass(frozen=True)
class _Registro:
    stub: str                          # "modulo:Clase"
    http: str | None = None
    timeout: float = 10.0
    extras: tuple[str, ...] = ()
    modo_defecto: str = MODO_STUB
    url_defecto: str = ""
    alias_clave: str = ""


_REGISTRO: dict[str, _Registro] = {
    "snomed": _Registro("integraciones.snomed.stub:StubSnomed", "integraciones.snomed.cliente_http:ClienteHttpSnomed",
                        timeout=15.0, extras=("REGION",), modo_defecto=MODO_HTTP,
                        # Base pública del contrato (CONTRATO_API.md); la clave nunca tiene valor por defecto.
                        url_defecto="https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia",
                        alias_clave="SNOMED_API_KEY"),
    "cdss": _Registro("integraciones.cdss.stub:StubCdss", "integraciones.cdss.cliente_http:ClienteHttpCdss"),
    "apigen": _Registro("integraciones.apigen.stub:StubApigen", "integraciones.apigen.cliente_http:ClienteHttpApigen",
                        timeout=5.0, extras=("GRUPO_ID",)),
    "familiograma": _Registro("integraciones.familiograma.stub:StubFamiliograma",
                              "integraciones.familiograma.cliente_http:ClienteHttpFamiliograma"),
    "vouchers": _Registro("integraciones.vouchers.stub:StubVouchers",
                          "integraciones.vouchers.cliente_http:ClienteHttpVouchers"),
    "obras_sociales": _Registro("integraciones.obras_sociales.stub:StubObrasSociales",
                                "integraciones.obras_sociales.cliente_http:ClienteHttpObrasSociales"),
    "avisos": _Registro("integraciones.avisos.stub:StubAvisos", "integraciones.avisos.cliente_http:ClienteHttpAvisos"),
    "chatbot": _Registro("integraciones.chatbot.stub:StubChatbot",
                         "integraciones.chatbot.cliente_http:ClienteHttpChatbot", timeout=20.0, extras=("TOKEN",)),
    "recorridos": _Registro("integraciones.recorridos.stub:StubRecorridos",
                            "integraciones.recorridos.cliente_http:ClienteHttpRecorridos"),
    "fedex": _Registro("integraciones.fedex.stub:StubFedex", "integraciones.fedex.cliente_http:ClienteHttpFedex",
                       timeout=15.0, extras=("USER", "PASSWORD")),
    # Calendario oficial de feriados (2026-12-07, instrucción del usuario): archivo público, sin clave.
    "feriados": _Registro("integraciones.feriados.stub:StubFeriados",
                          "integraciones.feriados.cliente_http:ClienteHttpFeriados", timeout=8.0,
                          modo_defecto=MODO_HTTP, url_defecto="https://www.argentina.gob.ar/sites/default/files"),
    "ministerio": _Registro("integraciones.simuladores:SimuladorMinisterio"),
    "facility": _Registro("integraciones.simuladores:SimuladorFacility"),
    "bot_mensajeria": _Registro("integraciones.simuladores:SimuladorBotMensajeria"),
    "pago": _Registro("integraciones.simuladores:SimuladorPago"),
}

INTEGRACIONES = tuple(_REGISTRO)


def _clase(ruta: str):
    modulo, nombre = ruta.split(":")
    return getattr(import_module(modulo), nombre)


def _configuracion_integracion(nombre: str):
    """Construye la configuración para una integración (lógica compartida con obtener_cliente).
    Lanza ValueError si la integración no existe, IntegracionNoDisponible si modo inválido.
    """
    registro = _REGISTRO.get(nombre)
    if registro is None:
        raise ValueError(f"Integración desconocida: {nombre}")
    if registro.http is None:
        return None  # Solo stub disponible
    return leer_configuracion(nombre, timeout_defecto=registro.timeout, extras=registro.extras,
                              modo_defecto=registro.modo_defecto, url_defecto=registro.url_defecto,
                              alias_clave=registro.alias_clave)


def modo_configurado(nombre: str) -> str:
    """Devuelve el modo efectivo configurado para una integración ('stub' o 'http').
    Usa la misma lógica que obtener_cliente: si no hay clase http -> 'stub';
    si hay http, lee la configuración y devuelve el modo ('stub' o 'http').
    Lanza ValueError si la integración no existe.
    Lanza IntegracionNoDisponible si el modo configurado es inválido.
    """
    configuracion = _configuracion_integracion(nombre)
    if configuracion is None:
        return MODO_STUB
    if configuracion.modo not in (MODO_STUB, MODO_HTTP):
        raise IntegracionNoDisponible(f"Modo inválido para la integración {nombre}.", servicio=nombre)
    return configuracion.modo


def obtener_cliente(nombre: str, *, transport=None):
    """Devuelve la implementación configurada. `transport` solo se usa en tests (httpx.MockTransport)."""
    registro = _REGISTRO.get(nombre)
    if registro is None:
        raise ValueError(f"Integración desconocida: {nombre}")
    if registro.http is None:
        return _clase(registro.stub)()
    configuracion = _configuracion_integracion(nombre)
    if configuracion.modo == MODO_STUB:
        return _clase(registro.stub)()
    if configuracion.modo == MODO_HTTP:
        return _clase(registro.http)(configuracion, transport=transport)
    raise IntegracionNoDisponible(f"Modo inválido para la integración {nombre}.", servicio=nombre)
