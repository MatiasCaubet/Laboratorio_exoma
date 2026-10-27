"""
Capa 2: búsqueda léxica con pg_trgm (similitud por trigramas).
Encuentra términos parecidos por caracteres: errores de tipeo, letras omitidas o cambiadas.
"""
from django.conf import settings
from django.db import connection, transaction

from .candidato import Candidato
from .elegibilidad import (
    ACEPTABILIDAD_ACEPTABLE,
    ACEPTABILIDAD_PREFERIDA,
    ELEGIBLE_DESC_CLAUSE,
)

# Por debajo de esta longitud los trigramas casi no discriminan. Valor a confirmar con el grupo.
LEXICO_CARACTERES_MIN = 3

# Usa el operador % de pg_trgm para que el índice GIN pueda aplicarse.
# ELEGIBLE_DESC_CLAUSE es una constante del módulo (no recibe texto del usuario), por eso el f-string es seguro.
# En el SQL, %% es el operador % escapado para el driver.
SQL = f"""
WITH elegibles AS (
    SELECT sctid, termino_preferido FROM sintomas_disponibles(%s)
),
coincidencias AS (
    SELECT e.sctid,
           e.termino_preferido,
           coinc.termino AS termino_coincidente,
           similarity(coinc.termino_normalizado, %s) AS similitud
      FROM elegibles e
      JOIN concepto c ON c.sctid = e.sctid
      {ELEGIBLE_DESC_CLAUSE}
     WHERE coinc.termino_normalizado %% %s
),
mejores AS (
    SELECT DISTINCT ON (sctid) sctid, termino_preferido, termino_coincidente, similitud
      FROM coincidencias
     ORDER BY sctid, similitud DESC, termino_coincidente
)
SELECT sctid, termino_preferido, termino_coincidente, similitud
  FROM mejores
 ORDER BY similitud DESC, termino_preferido, sctid
 LIMIT %s
"""


def _similitud_minima() -> float:
    return getattr(settings, "SNOMED_LEXICO_SIMILITUD_MIN", 0.50)


def buscar(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    if len(consulta_norm) < LEXICO_CARACTERES_MIN:
        return []

    params = [
        refset,                      # sintomas_disponibles(%s)
        consulta_norm,               # similarity(..., %s) en SELECT
        refset,                      # ELEGIBLE_DESC_CLAUSE: refset
        ACEPTABILIDAD_PREFERIDA,     # ELEGIBLE_DESC_CLAUSE: aceptabilidad IN (preferida,
        ACEPTABILIDAD_ACEPTABLE,     #                        aceptable)
        consulta_norm,               # operador % en WHERE
        limite,                      # LIMIT
    ]

    with transaction.atomic():
        with connection.cursor() as cur:
            # El operador % compara contra pg_trgm.similarity_threshold (por defecto 0,3).
            # Se fija para esta transacción (is_local = true) al mínimo configurado.
            cur.execute(
                "SELECT set_config('pg_trgm.similarity_threshold', %s, true)",
                [str(_similitud_minima())],
            )
            cur.execute(SQL, params)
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