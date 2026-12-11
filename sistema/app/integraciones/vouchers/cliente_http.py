"""Cliente HTTP del Módulo de cupones (Grupo 4).
Contrato: Edge Function `cupones-api` en Supabase (explicaciones-APIs/explicaciones-individual/CUPONES-API.md).
Header: X-API-Key, sin p_grupo_id ni Authorization: Bearer.

Errores de negocio de la API (CUPONES-API «Errores de negocio»): 400 datos inválidos, vencido o estado no habilitado;
403 el grupo ya tiene otro gerente; 404 código inexistente o de otro actor; 409 ya usado o paciente con cupón previo.
Se traducen a errores de dominio con el mensaje de la API, para que el usuario vea la causa real. 401 (clave),
5xx y timeouts siguen siendo errores de integración. Las escrituras no se reintentan (contrato: «no repetir
escrituras automáticamente ante timeout»).
"""
from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from typing import List, Optional

import httpx
from django.utils import timezone

from config.errores import (ErrorDeDominio, IntegracionNoDisponible,
                            IntegracionRechazada, RecursoNoEncontrado,
                            TransicionInvalida)
from integraciones.base import ClienteHttpBase

from .protocolo import CuponExterno, Page, ValidacionCupon

ESTADOS_NEGOCIO = (400, 403, 404, 409)


def _parse_datetime(valor: Optional[str]) -> Optional[datetime]:
    """La API devuelve `fecha_vencimiento` como fecha (AAAA-MM-DD): vence al final de ese día."""
    if not valor:
        return None
    try:
        texto = str(valor).replace('Z', '+00:00')
        if len(texto) == 10:
            dt = datetime.combine(date.fromisoformat(texto), time(23, 59, 59))
        else:
            dt = datetime.fromisoformat(texto)
        return timezone.make_aware(dt) if timezone.is_naive(dt) else dt
    except ValueError:
        return None


def _to_decimal(valor) -> Optional[Decimal]:
    if valor is None:
        return None
    try:
        return Decimal(str(valor))
    except Exception:
        return None


def _mensaje(respuesta: httpx.Response, por_defecto: str) -> str:
    try:
        cuerpo = respuesta.json()
    except ValueError:
        return por_defecto
    if isinstance(cuerpo, dict):
        for clave in ("message", "mensaje", "detail", "error"):
            if isinstance(cuerpo.get(clave), str) and cuerpo[clave].strip():
                return cuerpo[clave].strip()
    return por_defecto


class ClienteHttpVouchers(ClienteHttpBase):
    servicio = "Vouchers (Grupo 4)"

    def encabezados(self) -> dict[str, str]:
        return {
            "X-API-Key": self.configuracion.clave,
            "Content-Type": "application/json",
        }

    # ------------------------------------------------------------ transporte
    def _escribir(self, ruta: str, cuerpo: dict):
        """POST de negocio: devuelve el JSON del 200 o levanta el error de dominio con el mensaje de la API."""
        self.configuracion.requerir("url", "clave")
        try:
            respuesta = self.solicitar("POST", f"{self.configuracion.url}/{ruta}", lectura=False,
                                       json=cuerpo, estados_validos=(200, *ESTADOS_NEGOCIO))
        except IntegracionRechazada as exc:
            # 405, 413, 415 y otros 4xx no de negocio llegan acá con detalle_proveedor (code y message del módulo).
            raise IntegracionRechazada(
                f"El módulo de cupones rechazó la solicitud (HTTP {exc.http_status}).",
                servicio=self.servicio, http_status=exc.http_status, detalle_proveedor=exc.detalle_proveedor,
            ) from exc
        if respuesta.status_code == 200:
            return self.json(respuesta)
        codigo = respuesta.status_code
        if codigo == 404:
            raise RecursoNoEncontrado(_mensaje(respuesta, "El cupón no existe o no corresponde a este actor."))
        if codigo == 409:
            raise TransicionInvalida(_mensaje(respuesta, "El cupón ya fue usado o el paciente ya tuvo un cupón."))
        if codigo == 403:
            raise ErrorDeDominio(_mensaje(respuesta, "El grupo ya tiene otro gerente en el módulo de cupones."))
        raise ErrorDeDominio(_mensaje(respuesta, "El módulo de cupones rechazó la operación."))

    def _consultar(self, params: dict) -> dict:
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/cupones", lectura=True,
                                   params=params, estados_validos=(200,))
        data = self.json(respuesta)
        if not isinstance(data, dict):
            raise IntegracionNoDisponible("Respuesta inválida del módulo de cupones.", servicio=self.servicio)
        return data

    @staticmethod
    def _cupon(item: dict) -> CuponExterno:
        porcentaje = _to_decimal(item.get("porcentaje_descuento") if item.get("porcentaje_descuento") is not None
                                 else item.get("porcentaje"))
        return CuponExterno(
            codigo=str(item.get("codigo") or item.get("codigo_cupon") or ""),
            porcentaje=porcentaje if porcentaje is not None else Decimal("0"),
            estado=item.get("estado", "desconocido"),
            fecha_vencimiento=_parse_datetime(item.get("fecha_vencimiento")),
            gerente_id=None if item.get("gerente_id") is None else str(item["gerente_id"]),
            medico_id=None if item.get("medico_id") is None else str(item["medico_id"]),
            paciente_id=None if item.get("paciente_id") is None else str(item["paciente_id"]),
            simulado=False,
        )

    # ------------------------------------------------------------ operaciones
    def generar_lote(self, gerente_id: str, cantidad: int, porcentaje: Decimal) -> List[CuponExterno]:
        data = self._escribir("generar_cupones_gerencia", {
            "p_gerente_id": gerente_id,
            "p_cantidad": cantidad,
            "p_porcentaje_descuento": float(porcentaje),
        })
        if not isinstance(data, list):
            raise IntegracionNoDisponible("Respuesta inválida al generar lote de cupones.", servicio=self.servicio)
        return [
            CuponExterno(codigo=str(item["codigo_cupon"]), porcentaje=_to_decimal(item.get("porcentaje")) or porcentaje,
                         estado="disponible", gerente_id=gerente_id, simulado=False)
            for item in data if isinstance(item, dict) and item.get("codigo_cupon")
        ]

    def asignar_a_medico(self, gerente_id: str, medico_id: str, codigo: str) -> ValidacionCupon:
        data = self._escribir("asignar_cupon_a_medico",
                              {"p_gerente_id": gerente_id, "p_medico_id": medico_id, "p_codigo": codigo})
        if data is not True:
            raise IntegracionNoDisponible("Respuesta inesperada al asignar el cupón al médico.", servicio=self.servicio)
        return ValidacionCupon(codigo=codigo, valido=True, estado_nuevo="medico", simulado=False)

    def asignar_a_paciente(self, medico_id: str, paciente_id: str, codigo: str) -> ValidacionCupon:
        data = self._escribir("asignar_cupon_a_paciente",
                              {"p_medico_id": medico_id, "p_paciente_id": paciente_id, "p_codigo": codigo})
        if data is not True:
            raise IntegracionNoDisponible("Respuesta inesperada al asignar el cupón al paciente.", servicio=self.servicio)
        return ValidacionCupon(codigo=codigo, valido=True, estado_nuevo="paciente", simulado=False)

    def canjear(self, paciente_id: str, codigo: str) -> ValidacionCupon:
        data = self._escribir("canjear_cupon", {"p_paciente_id": paciente_id, "p_codigo": codigo})
        if data is not True:
            raise IntegracionNoDisponible("Respuesta inesperada al canjear el cupón.", servicio=self.servicio)
        return ValidacionCupon(codigo=codigo, valido=True, estado_nuevo="usado", simulado=False)

    def validar_para_canje(self, paciente_id: str, codigo: str) -> ValidacionCupon:
        # GET /cupones solo filtra por estado, medico_id y gerente_id: se busca el código entre los asignados.
        cupon = next((c for c in self.listar_asignados_a_pacientes() if c.codigo == codigo and c.paciente_id == paciente_id),
                     None)
        if cupon is None:
            return ValidacionCupon(codigo=codigo, valido=False, motivo="Cupón no encontrado", simulado=False)
        if cupon.fecha_vencimiento and cupon.fecha_vencimiento < timezone.now():
            return ValidacionCupon(codigo=codigo, valido=False, motivo="Cupón vencido", simulado=False)
        return ValidacionCupon(codigo=codigo, valido=True, estado_nuevo=cupon.estado, porcentaje=cupon.porcentaje,
                               fecha_vencimiento=cupon.fecha_vencimiento, simulado=False)

    def listar_asignados_a_pacientes(self) -> List[CuponExterno]:
        """Cupones del grupo en estado `paciente` (la API no filtra por paciente; se filtra en el servicio)."""
        cupones, offset = [], 0
        while True:
            data = self._consultar({"estado": "paciente", "limit": 100, "offset": offset})
            items = data.get("items", [])
            cupones += [self._cupon(it) for it in items if isinstance(it, dict)]
            offset += len(items)
            if not items or offset >= int(data.get("total", 0)):
                return cupones

    def _listar(self, filtro: str, id_valor: str, pagina: int, por_pagina: int, estado: Optional[str] = None) -> Page:
        params: dict = {filtro: id_valor, "limit": por_pagina, "offset": (pagina - 1) * por_pagina}
        if estado:
            params["estado"] = estado
        data = self._consultar(params)
        items = [self._cupon(it) for it in data.get("items", []) if isinstance(it, dict)]
        return Page(items=items, count=int(data.get("total", len(items))), page=pagina, page_size=por_pagina)

    def listar_por_medico(self, medico_id: str, pagina: int = 1, por_pagina: int = 20, estado: Optional[str] = None) -> Page:
        return self._listar("medico_id", medico_id, pagina, por_pagina, estado=estado)

    def listar_por_gerente(self, gerente_id: str, pagina: int = 1, por_pagina: int = 20, estado: Optional[str] = None) -> Page:
        return self._listar("gerente_id", gerente_id, pagina, por_pagina, estado=estado)
