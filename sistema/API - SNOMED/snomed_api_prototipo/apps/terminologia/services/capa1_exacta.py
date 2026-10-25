"""
Capa 1: búsqueda directa exacta y por prefijo.
"""
from django.db import connection
from .candidato import Candidato
from .elegibilidad import ACEPTABILIDAD_PREFERIDA, ACEPTABILIDAD_ACEPTABLE

def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

def buscar_exactos(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    sql = """
        WITH elegibles AS (
            SELECT sctid, termino_preferido FROM sintomas_disponibles(%s)
        ),
        coincidencias AS (
            SELECT DISTINCT ON (e.sctid)
                e.sctid,
                e.termino_preferido,
                coinc.termino AS termino_coincidente,
                (m_coinc.aceptabilidad = %s) AS pref_coincide
            FROM elegibles e
            JOIN concepto c ON c.sctid = e.sctid
            JOIN descripcion coinc
              ON coinc.id_concepto = c.id
             AND coinc.activa = TRUE
             AND coinc.es_fsn = FALSE
            JOIN miembro_de_refset_de_idioma m_coinc
              ON m_coinc.id_descripcion = coinc.id
             AND m_coinc.refset = %s
             AND m_coinc.activo = TRUE
             AND m_coinc.aceptabilidad IN (%s, %s)
            WHERE coinc.termino_normalizado = %s
            ORDER BY e.sctid, (m_coinc.aceptabilidad = %s) DESC, coinc.termino
        )
        SELECT sctid, termino_preferido, termino_coincidente
        FROM coincidencias
        ORDER BY pref_coincide DESC, termino_preferido, sctid
        LIMIT %s
    """
    params = [
        refset,
        ACEPTABILIDAD_PREFERIDA,
        refset,
        ACEPTABILIDAD_PREFERIDA,
        ACEPTABILIDAD_ACEPTABLE,
        consulta_norm,
        ACEPTABILIDAD_PREFERIDA,
        limite,
    ]
    with connection.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return [Candidato(sctid=r[0], termino_preferido=r[1], termino_coincidente=r[2], metodo="directa_exacta", similitud=None) for r in rows]

def buscar_por_prefijo(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    pattern = _escape_like(consulta_norm) + "%"
    sql = """
        WITH elegibles AS (
            SELECT sctid, termino_preferido FROM sintomas_disponibles(%s)
        ),
        coincidencias AS (
            SELECT DISTINCT ON (e.sctid)
                e.sctid,
                e.termino_preferido,
                coinc.termino AS termino_coincidente,
                (m_coinc.aceptabilidad = %s) AS pref_coincide
            FROM elegibles e
            JOIN concepto c ON c.sctid = e.sctid
            JOIN descripcion coinc
              ON coinc.id_concepto = c.id
             AND coinc.activa = TRUE
             AND coinc.es_fsn = FALSE
            JOIN miembro_de_refset_de_idioma m_coinc
              ON m_coinc.id_descripcion = coinc.id
             AND m_coinc.refset = %s
             AND m_coinc.activo = TRUE
             AND m_coinc.aceptabilidad IN (%s, %s)
            WHERE coinc.termino_normalizado LIKE %s ESCAPE '\\'
            ORDER BY e.sctid, (m_coinc.aceptabilidad = %s) DESC, coinc.termino
        )
        SELECT sctid, termino_preferido, termino_coincidente
        FROM coincidencias
        ORDER BY pref_coincide DESC, termino_preferido, sctid
        LIMIT %s
    """
    params = [
        refset,
        ACEPTABILIDAD_PREFERIDA,
        refset,
        ACEPTABILIDAD_PREFERIDA,
        ACEPTABILIDAD_ACEPTABLE,
        pattern,
        ACEPTABILIDAD_PREFERIDA,
        limite,
    ]
    with connection.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return [Candidato(sctid=r[0], termino_preferido=r[1], termino_coincidente=r[2], metodo="directa_prefijo", similitud=None) for r in rows]
