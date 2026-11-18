"""Módulo de familiograma (módulo 1; LEL S14, O22, O46; D-11, CT-01).

El adaptador solo genera la representación a partir de la Información familiar. Cuándo se vuelve a
consultar lo decide el flujo (P-20). El proveedor devuelve SVG y el LEL nombra PDF (O22): divergencia
registrada en P-34, sin convertir formatos en silencio.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

PARENTESCO_PACIENTE = 0
SEXOS = ("hombre", "mujer", "no_identificado")


@dataclass(frozen=True)
class Parentesco:
    id: int
    parentesco: str


@dataclass(frozen=True)
class CodigoNombre:
    codigo: str
    nombre: str


@dataclass(frozen=True)
class PersonaFamiliograma:
    """Una persona de la Información familiar. Exactamente una con parentesco 0 (GenLab §9.2)."""

    parentesco: int
    nombre: str
    apellido: str
    sexo: str | None = None
    edad: float | None = None
    fallecido: bool = False
    sintomas: list[CodigoNombre] = field(default_factory=list)
    diagnosticos: list[CodigoNombre] = field(default_factory=list)


@dataclass(frozen=True)
class FamiliogramaGenerado:
    tipo_mime: str
    contenido_base64: str
    advertencias: list[str] = field(default_factory=list)
    simulado: bool = False


@dataclass(frozen=True)
class CatalogoParentescos:
    parentescos: list[Parentesco]
    simulado: bool = False


class ClienteFamiliograma(Protocol):
    def obtener_parentescos(self) -> CatalogoParentescos: ...

    def generar_familiograma(self, personas: list[PersonaFamiliograma]) -> FamiliogramaGenerado: ...


def validar_personas(personas: list[PersonaFamiliograma]) -> None:
    """Validación local mínima documentada (GenLab §§9.2–9.3): un solo paciente y datos obligatorios."""
    from config.errores import ErrorDeDominio

    if sum(1 for p in personas if p.parentesco == PARENTESCO_PACIENTE) != 1:
        raise ErrorDeDominio("La Información familiar debe incluir exactamente un paciente.")
    for persona in personas:
        if not persona.nombre.strip() or not persona.apellido.strip():
            raise ErrorDeDominio("Cada persona requiere nombre y apellido.")
        if persona.sexo is not None and persona.sexo not in SEXOS:
            raise ErrorDeDominio("Sexo inválido para el familiograma.")


def a_json(persona: PersonaFamiliograma) -> dict:
    """Cuerpo `{personas}` documentado; los opcionales nulos se omiten (no se fuerzan defaults)."""
    datos: dict = {"parentesco": persona.parentesco, "nombre": persona.nombre, "apellido": persona.apellido,
                   "fallecido": persona.fallecido}
    if persona.sexo is not None:
        datos["sexo"] = persona.sexo
    if persona.edad is not None:
        datos["edad"] = persona.edad
    if persona.sintomas:
        datos["sintomas"] = [{"codigo": s.codigo, "nombre": s.nombre} for s in persona.sintomas]
    if persona.diagnosticos:
        datos["diagnosticos"] = [{"codigo": d.codigo, "nombre": d.nombre} for d in persona.diagnosticos]
    return datos
