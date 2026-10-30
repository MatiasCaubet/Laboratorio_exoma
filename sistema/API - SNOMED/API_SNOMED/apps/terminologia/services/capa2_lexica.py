"""
Capa 2: búsqueda léxica con pg_trgm (similitud por trigramas).
Encuentra términos parecidos por caracteres: errores de tipeo, letras omitidas o cambiadas.

El SQL vive en la función buscar_lexica (migración 0003), que también llama la Edge Function.
"""
from django.conf import settings
from django.db import connection

from .candidato import Candidato

# Por debajo de esta longitud los trigramas casi no discriminan. Valor a confirmar con el grupo.
LEXICO_CARACTERES_MIN = 3


def _similitud_minima() -> float:
    return getattr(settings, "SNOMED_LEXICO_SIMILITUD_MIN", 0.35)


def buscar(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    if len(consulta_norm) < LEXICO_CARACTERES_MIN:
        return []
    with connection.cursor() as cur:
        cur.execute(
            "SELECT sctid, termino_preferido, termino_coincidente, similitud FROM buscar_lexica(%s, %s, %s, %s)",
            [consulta_norm, refset, limite, _similitud_minima()],
        )
        rows = cur.fetchall()
    return [
        Candidato(
            sctid=r[0],
            termino_preferido=r[1],
            termino_coincidente=r[2],
            metodo="lexica",
            similitud=float(r[3]),
        )
        for r in rows
    ]
