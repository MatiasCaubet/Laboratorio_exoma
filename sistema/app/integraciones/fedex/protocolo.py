"""FedEx (módulo 10; LEL S17, V14; D-24).

El core programa el retiro con día, hora y lugar y guarda la URL de estado que devuelve FedEx (D-24).
`RETIRADO` solo indica que se alcanzó la fecha programada, no confirma el retiro físico (GenLab §11.4).
La franja de 9 a 18 (V14) es regla del core y se valida en el servicio de logística, no acá.
Rechazo o falla de FedEx: zona gris 17 (se propaga el error, sin inventar estados).
CT: `consultar_estado` usa la base configurada más el id del retiro, equivalente a `url_seguimiento`
según GenLab §11.3; así el backend no consulta una URL arbitraria recibida del proveedor. La
`url_seguimiento` se conserva igual para el registro que pide D-24.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

ESTADO_PROGRAMADO = "PROGRAMADO"
ESTADO_RETIRADO = "RETIRADO"
LARGO_MAXIMO_LUGAR = 500


@dataclass(frozen=True)
class RetiroProgramado:
    id: str
    lugar: str
    fecha_programada: datetime
    url_seguimiento: str
    simulado: bool = False


@dataclass(frozen=True)
class EstadoRetiro:
    id: str
    estado: str
    fecha_programada: datetime | None
    simulado: bool = False


class ClienteFedex(Protocol):
    def programar_retiro(self, *, lugar: str, fecha_programada: datetime) -> RetiroProgramado: ...

    def consultar_estado(self, id_retiro: str) -> EstadoRetiro: ...


def validar_retiro(lugar: str, fecha_programada: datetime, ahora: datetime) -> None:
    """Validaciones del contrato (GenLab §11.3): lugar 1–500 caracteres y fecha futura con zona."""
    from config.errores import ErrorDeDominio

    if not lugar.strip() or len(lugar) > LARGO_MAXIMO_LUGAR:
        raise ErrorDeDominio("Lugar de retiro inválido.")
    if fecha_programada.tzinfo is None:
        raise ErrorDeDominio("La fecha de retiro debe indicar zona horaria.")
    if fecha_programada <= ahora:
        raise ErrorDeDominio("La fecha programada debe ser posterior a la fecha y hora actual.")
