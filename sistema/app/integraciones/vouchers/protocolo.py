"""Módulo de cupones (módulo 3, «Vouchers»; LEL S15, O29; D-19).

Contrato real Grupo 4: Edge Function `cupones-api` en Supabase.
Header `X-API-Key`, sin `p_grupo_id` ni `Authorization: Bearer`.
Endpoints: GET /cupones, POST /generar_cupones_gerencia, POST /asignar_cupon_a_medico,
POST /asignar_cupon_a_paciente, POST /canjear_cupon.
Estados: disponible -> medico -> paciente -> usado. Vencimiento 30 días.
409 si paciente ya tuvo cupón en el grupo.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from typing import Protocol, Optional, List


@dataclass(frozen=True)
class CuponExterno:
    codigo: str
    porcentaje: Decimal
    estado: str = 'disponible'
    fecha_vencimiento: Optional[datetime] = None
    gerente_id: Optional[str] = None
    medico_id: Optional[str] = None
    paciente_id: Optional[str] = None
    simulado: bool = False


@dataclass(frozen=True)
class ValidacionCupon:
    codigo: str
    valido: bool
    motivo: Optional[str] = None
    estado_nuevo: Optional[str] = None
    porcentaje: Optional[Decimal] = None
    fecha_vencimiento: Optional[datetime] = None
    simulado: bool = False


@dataclass(frozen=True)
class Page:
    items: List[object]
    count: int
    page: int
    page_size: int


class ClienteVouchers(Protocol):
    def generar_lote(self, gerente_id: str, cantidad: int, porcentaje: Decimal) -> List[CuponExterno]: ...

    def asignar_a_medico(self, gerente_id: str, medico_id: str, codigo: str) -> ValidacionCupon: ...

    def asignar_a_paciente(self, medico_id: str, paciente_id: str, codigo: str) -> ValidacionCupon: ...

    def validar_para_canje(self, paciente_id: str, codigo: str) -> ValidacionCupon: ...

    def canjear(self, paciente_id: str, codigo: str) -> ValidacionCupon: ...

    def listar_asignados_a_pacientes(self) -> List[CuponExterno]: ...

    def listar_por_medico(self, medico_id: str, pagina: int = 1, por_pagina: int = 20) -> Page: ...

    def listar_por_gerente(self, gerente_id: str, pagina: int = 1, por_pagina: int = 20) -> Page: ...