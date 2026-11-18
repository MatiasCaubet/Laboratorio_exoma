"""Stub del Módulo de cupones. Estado en memoria del proceso (CT): solo para desarrollo y tests,
no persiste entre reinicios. Válido = existe y no fue utilizado; sin vencimientos (P-07)."""
from __future__ import annotations

import itertools
import threading
from decimal import Decimal

from config.errores import ErrorDeDominio

from .protocolo import CuponExterno, ValidacionCupon

_lock = threading.Lock()
_contador = itertools.count(1)
_cupones: dict[str, dict] = {}


def reiniciar() -> None:
    """Solo para tests."""
    global _contador
    with _lock:
        _cupones.clear()
        _contador = itertools.count(1)


class StubVouchers:
    def crear_cupon(self, porcentaje: Decimal) -> CuponExterno:
        porcentaje = Decimal(porcentaje)
        # CT: rango técnico mínimo; los límites reales del Cupón siguen abiertos (P-07).
        if not Decimal("0") < porcentaje <= Decimal("100"):
            raise ErrorDeDominio("El porcentaje del Cupón debe estar entre 0 y 100.")
        with _lock:
            codigo = f"SIM-{next(_contador):06d}"
            _cupones[codigo] = {"porcentaje": porcentaje, "utilizado": False}
        return CuponExterno(codigo=codigo, porcentaje=porcentaje, simulado=True)

    def validar_cupon(self, codigo: str) -> ValidacionCupon:
        with _lock:
            cupon = _cupones.get(codigo)
        if cupon is None:
            return ValidacionCupon(codigo, False, "Cupón inexistente.", simulado=True)
        if cupon["utilizado"]:
            return ValidacionCupon(codigo, False, "Cupón ya utilizado.", simulado=True)
        return ValidacionCupon(codigo, True, simulado=True)

    def marcar_utilizado(self, codigo: str) -> ValidacionCupon:
        with _lock:
            cupon = _cupones.get(codigo)
            if cupon is None or cupon["utilizado"]:
                motivo = "Cupón inexistente." if cupon is None else "Cupón ya utilizado."
                return ValidacionCupon(codigo, False, motivo, simulado=True)
            cupon["utilizado"] = True
        return ValidacionCupon(codigo, True, simulado=True)
