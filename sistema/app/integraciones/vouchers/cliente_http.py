"""Cliente HTTP del Módulo de cupones (Grupo 4).
Contrato: Edge Function `cupones-api` en Supabase.
Header: X-API-Key, sin p_grupo_id ni Authorization: Bearer.
"""
from __future__ import annotations

from decimal import Decimal
from datetime import datetime
from typing import List, Optional

from django.utils import timezone

from integraciones.base import ClienteHttpBase
from config.errores import IntegracionNoDisponible, IntegracionRechazada

from .protocolo import CuponExterno, ValidacionCupon, Page


def _parse_datetime(valor: Optional[str]) -> Optional[datetime]:
    if not valor:
        return None
    try:
        dt = datetime.fromisoformat(valor.replace('Z', '+00:00'))
        # Django con USE_TZ=True exige datetimes aware; si viene naive, hacerlo aware.
        if timezone.is_naive(dt):
            dt = timezone.make_aware(dt)
        return dt
    except Exception:
        return None


def _to_decimal(valor) -> Optional[Decimal]:
    if valor is None:
        return None
    try:
        return Decimal(str(valor))
    except Exception:
        return None


class ClienteHttpVouchers(ClienteHttpBase):
    servicio = "Vouchers (Grupo 4)"

    def encabezados(self) -> dict[str, str]:
        return {
            "X-API-Key": self.configuracion.clave,
            "Content-Type": "application/json",
        }

    def generar_lote(self, gerente_id: str, cantidad: int, porcentaje: Decimal) -> List[CuponExterno]:
        self.configuracion.requerir("url", "clave")
        body = {
            "p_gerente_id": gerente_id,
            "p_cantidad": cantidad,
            "p_porcentaje_descuento": float(porcentaje),
        }
        respuesta = self.solicitar("POST", f"{self.configuracion.url}/generar_cupones_gerencia", lectura=False,
                                   json=body, estados_validos=(200,))
        data = self.json(respuesta)
        if not isinstance(data, list):
            raise IntegracionNoDisponible("Respuesta inválida al generar lote de cupones")
        cupones = []
        for item in data:
            if isinstance(item, dict) and item.get("codigo_cupon") and item.get("porcentaje") is not None:
                cupones.append(CuponExterno(
                    codigo=str(item["codigo_cupon"]),
                    porcentaje=_to_decimal(item["porcentaje"]),
                    estado="disponible",
                    gerente_id=gerente_id,
                    simulado=False,
                ))
        return cupones

    def asignar_a_medico(self, gerente_id: str, medico_id: str, codigo: str) -> ValidacionCupon:
        self.configuracion.requerir("url", "clave")
        body = {
            "p_gerente_id": gerente_id,
            "p_medico_id": medico_id,
            "p_codigo": codigo,
        }
        respuesta = self.solicitar("POST", f"{self.configuracion.url}/asignar_cupon_a_medico", lectura=False,
                                   json=body, estados_validos=(200,))
        # Respuesta esperada: true
        data = self.json(respuesta)
        if data is True:
            return ValidacionCupon(codigo=codigo, valido=True, estado_nuevo="medico", simulado=False)
        raise IntegracionRechazada("Error al asignar cupón a médico")

    def asignar_a_paciente(self, medico_id: str, paciente_id: str, codigo: str) -> ValidacionCupon:
        self.configuracion.requerir("url", "clave")
        body = {
            "p_medico_id": medico_id,
            "p_paciente_id": paciente_id,
            "p_codigo": codigo,
        }
        respuesta = self.solicitar("POST", f"{self.configuracion.url}/asignar_cupon_a_paciente", lectura=False,
                                   json=body, estados_validos=(200, 409))
        if respuesta.status_code == 409:
            data = self.json(respuesta)
            return ValidacionCupon(
                codigo=codigo, valido=False,
                motivo=data.get("message", "Paciente ya tiene cupón en el grupo"),
                simulado=False,
            )
        return ValidacionCupon(codigo=codigo, valido=True, estado_nuevo="paciente", simulado=False)

    def validar_para_canje(self, paciente_id: str, codigo: str) -> ValidacionCupon:
        self.configuracion.requerir("url", "clave")
        # CUPONES-API.md: GET /cupones solo soporta filtros estado, medico_id, gerente_id.
        # Consultamos con estado=paciente y filtramos localmente por codigo y paciente_id.
        params = {"estado": "paciente", "limit": 100}
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/cupones", lectura=True,
                                   params=params, estados_validos=(200,))
        data = self.json(respuesta)
        items = data.get("items", []) if isinstance(data, dict) else []
        # Filtrar localmente por codigo (codigo o codigo_cupon) y paciente_id
        item = next(
            (it for it in items
             if str(it.get("codigo") or it.get("codigo_cupon") or "") == codigo
             and str(it.get("paciente_id") or "") == paciente_id),
            None,
        )
        if not item:
            return ValidacionCupon(codigo=codigo, valido=False, motivo="Cupón no encontrado", simulado=False)
        # Validar estado, vigencia, pertenencia
        estado = item.get("estado", "desconocido")
        if estado != "paciente":
            return ValidacionCupon(codigo=codigo, valido=False, motivo=f"Estado inválido para canje: {estado}", simulado=False)
        fecha_venc = _parse_datetime(item.get("fecha_vencimiento"))
        if fecha_venc and fecha_venc < timezone.now():
            return ValidacionCupon(codigo=codigo, valido=False, motivo="Cupón vencido", simulado=False)
        # Leer porcentaje de ambos campos posibles (porcentaje / porcentaje_descuento)
        porcentaje = _to_decimal(item.get("porcentaje") if item.get("porcentaje") is not None else item.get("porcentaje_descuento"))
        return ValidacionCupon(
            codigo=codigo, valido=True, estado_nuevo=estado,
            porcentaje=porcentaje,
            fecha_vencimiento=fecha_venc,
            simulado=False,
        )

    def canjear(self, paciente_id: str, codigo: str) -> ValidacionCupon:
        self.configuracion.requerir("url", "clave")
        body = {
            "p_paciente_id": paciente_id,
            "p_codigo": codigo,
        }
        respuesta = self.solicitar("POST", f"{self.configuracion.url}/canjear_cupon", lectura=False,
                                   json=body, estados_validos=(200, 409))
        if respuesta.status_code == 409:
            data = self.json(respuesta)
            return ValidacionCupon(
                codigo=codigo, valido=False,
                motivo=data.get("message", "Cupón ya usado"),
                simulado=False,
            )
        return ValidacionCupon(codigo=codigo, valido=True, estado_nuevo="usado", simulado=False)

    def _listar(self, endpoint: str, id_valor: str, pagina: int, por_pagina: int) -> Page:
        self.configuracion.requerir("url", "clave")
        # CUPONES-API.md: GET /cupones?limit=20&offset=0 ; filtros: estado, medico_id, gerente_id
        offset = (pagina - 1) * por_pagina
        params = {endpoint: id_valor, "limit": por_pagina, "offset": offset}
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/cupones", lectura=True,
                                   params=params, estados_validos=(200,))
        data = self.json(respuesta)
        items = []
        for item in data.get("items", []):
            # Soportar variantes de nombre de campo del proveedor Supabase
            codigo = str(item.get("codigo") or item.get("codigo_cupon") or "")
            porcentaje = _to_decimal(item.get("porcentaje") if item.get("porcentaje") is not None else item.get("porcentaje_descuento"))
            if porcentaje is None:
                porcentaje = Decimal("0")
            fecha_venc = _parse_datetime(item.get("fecha_vencimiento"))
            items.append(CuponExterno(
                codigo=codigo,
                porcentaje=porcentaje,
                estado=item.get("estado", "desconocido"),
                fecha_vencimiento=fecha_venc,
                gerente_id=item.get("gerente_id"),
                medico_id=item.get("medico_id"),
                paciente_id=item.get("paciente_id"),
                simulado=False,
            ))
        return Page(
            items=items,
            count=data.get("total", len(items)),
            page=pagina,
            page_size=por_pagina,
        )

    def listar_por_medico(self, medico_id: str, pagina: int = 1, por_pagina: int = 20) -> Page:
        return self._listar("medico_id", medico_id, pagina, por_pagina)

    def listar_por_gerente(self, gerente_id: str, pagina: int = 1, por_pagina: int = 20) -> Page:
        return self._listar("gerente_id", gerente_id, pagina, por_pagina)