"""Sin contrato publicado del Módulo de cupones (conciliacion_genlab.md): el modo http informa
«no configurada» en lugar de fabricar endpoints (GenLab §0.1)."""
from __future__ import annotations

from decimal import Decimal

from config.errores import IntegracionNoDisponible
from integraciones.base import ClienteHttpBase

from .protocolo import CuponExterno, ValidacionCupon


class ClienteHttpVouchers(ClienteHttpBase):
    servicio = "Vouchers"

    def _sin_contrato(self):
        raise IntegracionNoDisponible(
            "La integración Vouchers no tiene contrato disponible; usar modo stub.", servicio=self.servicio,
        )

    def crear_cupon(self, porcentaje: Decimal) -> CuponExterno:
        self._sin_contrato()

    def validar_cupon(self, codigo: str) -> ValidacionCupon:
        self._sin_contrato()

    def marcar_utilizado(self, codigo: str) -> ValidacionCupon:
        self._sin_contrato()
