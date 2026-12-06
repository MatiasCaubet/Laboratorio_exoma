"""Ayudas de prueba del módulo pacientes (fase 06, feature 5).

Arman el catálogo clínico propio del core (`se_caracteriza`) que V01 necesita. Los SCTID y términos que se pasan son
ficticios: ningún dato clínico real vive en el código ni en los tests (plan-catalogo-clinico.md, «No se inventan
datos clínicos»). No contiene TestCase: el runner lo importa sin ejecutar nada.
"""
from estudios.estados import TipoSintoma
from estudios.models import Patologia, SeCaracteriza, Sintoma


def sintoma(sctid: str, termino: str | None = None) -> Sintoma:
    """Síntoma del catálogo local (equivale a uno ya confirmado en SNOMED, P-33)."""
    obj, _ = Sintoma.objects.get_or_create(sctid=sctid, defaults={"termino_preferido": termino or f"Síntoma {sctid}"})
    return obj


def catalogo_v01(patologia: Patologia, *, cardinal: str | None = None, secundarios=()) -> Patologia:
    """Deja a la Patología con un Cardinal (opcional) y los Secundarios indicados. Devuelve la Patología.

    Respeta el ajuste 19: a lo sumo un Cardinal por Patología (restricción de base).
    """
    if cardinal is not None:
        SeCaracteriza.objects.create(id_patologia=patologia, id_sintoma=sintoma(cardinal), tipo=TipoSintoma.CARDINAL)
    for sctid in secundarios:
        # Secundario = todo Síntoma de la Patología que no es su Cardinal (O19). Se toma el valor de TipoSintoma que no
        # es el Cardinal para no repetir el literal.
        tipo = next(v for v in TipoSintoma.values if v != TipoSintoma.CARDINAL)
        SeCaracteriza.objects.create(id_patologia=patologia, id_sintoma=sintoma(sctid), tipo=tipo)
    return patologia
