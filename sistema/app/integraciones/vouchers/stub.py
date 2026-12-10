"""Stub del Módulo de cupones (Grupo 4).
Estados: disponible -> medico -> paciente -> usado. Vencimiento 30 días.
Thread-safe, estado en memoria del proceso. 409 si paciente ya tiene cupón en grupo.
"""
from __future__ import annotations

import threading
import itertools
from decimal import Decimal
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

from config.errores import ErrorDeDominio

from .protocolo import CuponExterno, ValidacionCupon, Page


_lock = threading.Lock()
_contador = itertools.count(1)
_cupones: Dict[str, Dict[str, Any]] = {}  # codigo -> dict con campos


def reiniciar() -> None:
    """Solo para tests."""
    global _contador
    with _lock:
        _cupones.clear()
        _contador = itertools.count(1)


def _grupo_id(gerente_id: str) -> str:
    """Deriva grupo_id del gerente_id (simplificación: mismo valor)."""
    return gerente_id


class StubVouchers:
    def generar_lote(self, gerente_id: str, cantidad: int, porcentaje: Decimal) -> List[CuponExterno]:
        porcentaje = Decimal(porcentaje)
        if not Decimal("0") < porcentaje <= Decimal("100"):
            raise ErrorDeDominio("El porcentaje del Cupón debe estar entre 0 y 100.")
        with _lock:
            resultado = []
            for _ in range(cantidad):
                codigo = f"SIM-{next(_contador):06d}"
                fecha_venc = datetime.now() + timedelta(days=30)
                _cupones[codigo] = {
                    "porcentaje": porcentaje,
                    "estado": "disponible",
                    "fecha_vencimiento": fecha_venc,
                    "gerente_id": gerente_id,
                    "medico_id": None,
                    "paciente_id": None,
                }
                resultado.append(CuponExterno(
                    codigo=codigo,
                    porcentaje=porcentaje,
                    estado="disponible",
                    fecha_vencimiento=fecha_venc,
                    gerente_id=gerente_id,
                    simulado=True,
                ))
            return resultado

    def asignar_a_medico(self, gerente_id: str, medico_id: str, codigo: str) -> ValidacionCupon:
        with _lock:
            cupon = _cupones.get(codigo)
            if not cupon:
                return ValidacionCupon(codigo, False, "Cupón inexistente", simulado=True)
            if cupon["estado"] != "disponible":
                return ValidacionCupon(codigo, False, f"Estado inválido: {cupon['estado']}", simulado=True)
            if cupon["gerente_id"] != gerente_id:
                return ValidacionCupon(codigo, False, "El cupón no pertenece a este gerente", simulado=True)
            cupon["estado"] = "medico"
            cupon["medico_id"] = medico_id
        return ValidacionCupon(codigo, True, estado_nuevo="medico", simulado=True)

    def asignar_a_paciente(self, medico_id: str, paciente_id: str, codigo: str) -> ValidacionCupon:
        with _lock:
            cupon = _cupones.get(codigo)
            if not cupon:
                return ValidacionCupon(codigo, False, "Cupón inexistente", simulado=True)
            if cupon["estado"] != "medico":
                return ValidacionCupon(codigo, False, f"Estado inválido para asignar a paciente: {cupon['estado']}", simulado=True)
            if cupon["medico_id"] != medico_id:
                return ValidacionCupon(codigo, False, "El cupón no está asignado a este médico", simulado=True)
            # Validar paciente no tiene cupón previo en grupo
            grupo = _grupo_id(cupon["gerente_id"])
            for c in _cupones.values():
                if c["paciente_id"] == paciente_id and _grupo_id(c["gerente_id"]) == grupo and c["estado"] != "disponible":
                    return ValidacionCupon(codigo, False, "Paciente ya tiene cupón en el grupo", simulado=True)
            cupon["estado"] = "paciente"
            cupon["paciente_id"] = paciente_id
        return ValidacionCupon(codigo, True, estado_nuevo="paciente", simulado=True)

    def validar_para_canje(self, paciente_id: str, codigo: str) -> ValidacionCupon:
        with _lock:
            cupon = _cupones.get(codigo)
            if not cupon:
                return ValidacionCupon(codigo, False, "Cupón no encontrado", simulado=True)
            if cupon["estado"] != "paciente":
                return ValidacionCupon(codigo, False, f"Estado inválido para canje: {cupon['estado']}", simulado=True)
            if cupon["paciente_id"] != paciente_id:
                return ValidacionCupon(codigo, False, "Cupón no pertenece al paciente", simulado=True)
            if cupon["fecha_vencimiento"] < datetime.now():
                return ValidacionCupon(codigo, False, "Cupón vencido", simulado=True)
        return ValidacionCupon(
            codigo, True, estado_nuevo="paciente",
            porcentaje=cupon["porcentaje"],
            fecha_vencimiento=cupon["fecha_vencimiento"],
            simulado=True,
        )

    def canjear(self, paciente_id: str, codigo: str) -> ValidacionCupon:
        with _lock:
            cupon = _cupones.get(codigo)
            if not cupon:
                return ValidacionCupon(codigo, False, "Cupón inexistente", simulado=True)
            if cupon["estado"] != "paciente":
                return ValidacionCupon(codigo, False, f"Estado inválido para canje: {cupon['estado']}", simulado=True)
            if cupon["paciente_id"] != paciente_id:
                return ValidacionCupon(codigo, False, "Cupón no pertenece al paciente", simulado=True)
            if cupon["fecha_vencimiento"] < datetime.now():
                return ValidacionCupon(codigo, False, "Cupón vencido", simulado=True)
            cupon["estado"] = "usado"
        return ValidacionCupon(codigo, True, estado_nuevo="usado", simulado=True)

    def _filtrar_y_paginar(self, items: List[CuponExterno], pagina: int, por_pagina: int) -> Page:
        inicio = (pagina - 1) * por_pagina
        fin = inicio + por_pagina
        return Page(
            items=items[inicio:fin],
            count=len(items),
            page=pagina,
            page_size=por_pagina,
        )

    def listar_asignados_a_pacientes(self) -> List[CuponExterno]:
        with _lock:
            return [
                CuponExterno(codigo=c, porcentaje=d["porcentaje"], estado=d["estado"],
                             fecha_vencimiento=d["fecha_vencimiento"], gerente_id=d["gerente_id"],
                             medico_id=d["medico_id"], paciente_id=d["paciente_id"], simulado=True)
                for c, d in _cupones.items() if d["estado"] == "paciente"
            ]

    def listar_por_medico(self, medico_id: str, pagina: int = 1, por_pagina: int = 20, estado: Optional[str] = None) -> Page:
        with _lock:
            items = [
                CuponExterno(
                    codigo=c,
                    porcentaje=d["porcentaje"],
                    estado=d["estado"],
                    fecha_vencimiento=d["fecha_vencimiento"],
                    gerente_id=d["gerente_id"],
                    medico_id=d["medico_id"],
                    paciente_id=d["paciente_id"],
                    simulado=True,
                )
                for c, d in _cupones.items()
                if d["medico_id"] == medico_id and (estado is None or d["estado"] == estado)
            ]
        return self._filtrar_y_paginar(items, pagina, por_pagina)

    def listar_por_gerente(self, gerente_id: str, pagina: int = 1, por_pagina: int = 20, estado: Optional[str] = None) -> Page:
        with _lock:
            items = [
                CuponExterno(
                    codigo=c,
                    porcentaje=d["porcentaje"],
                    estado=d["estado"],
                    fecha_vencimiento=d["fecha_vencimiento"],
                    gerente_id=d["gerente_id"],
                    medico_id=d["medico_id"],
                    paciente_id=d["paciente_id"],
                    simulado=True,
                )
                for c, d in _cupones.items()
                if d["gerente_id"] == gerente_id and (estado is None or d["estado"] == estado)
            ]
        return self._filtrar_y_paginar(items, pagina, por_pagina)