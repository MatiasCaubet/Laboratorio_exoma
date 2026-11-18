"""Módulo de cupones (módulo 3, «Vouchers»; LEL S15, O29; D-19).

Solo stub: GenLab no publica contrato (conciliacion_genlab.md). La creación conjunta de una cantidad
con un porcentaje se hace con N llamadas a `crear_cupon` (CT). La asignación Gerente médico → Médico →
Paciente y la disponibilidad son del core (D-19, CT-06/07); asignar no es aplicar al Pago.
Vigencias, límites e importe fijo: P-07 (el stub no inventa vencimientos).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class CuponExterno:
    codigo: str
    porcentaje: Decimal
    simulado: bool = False


@dataclass(frozen=True)
class ValidacionCupon:
    codigo: str
    valido: bool
    motivo: str | None = None
    simulado: bool = False


class ClienteVouchers(Protocol):
    def crear_cupon(self, porcentaje: Decimal) -> CuponExterno: ...

    def validar_cupon(self, codigo: str) -> ValidacionCupon: ...

    def marcar_utilizado(self, codigo: str) -> ValidacionCupon: ...
