"""
Capa 1: búsqueda directa exacta y por prefijo.
"""
from django.db import connection

from .candidato import Candidato
from .elegibilidad import ACEPTABILIDAD_ACEPTABLE, ACEPTABILIDAD_PREFERIDA

MIN_PREFIJO = 3

_SQL = """
    WITH coincidencias AS (
        SELECT DISTINCT ON (e.sctid)
               e.sctid,
               e.termino_preferido,
               d.termino AS termino_coincidente,
               (m.aceptabilidad = %s) AS pref_coincide
          FROM sintomas_disponibles(%s) e
          JOIN concepto c ON c.sctid = e.sctid
          JOIN descripcion d ON d.id_concepto = c.id AND d.activa AND NOT d.es_fsn
          JOIN miembro_de_refset_de_idioma m ON m.id_descripcion = d.id
                                            AND m.refset = %s AND m.activo
                                            AND m.aceptabilidad IN (%s, %s)
         WHERE {condicion}
         ORDER BY e.sctid, (m.aceptabilidad = %s) DESC, d.termino
    )
    SELECT sctid, termino_preferido, termino_coincidente
      FROM coincidencias
     ORDER BY pref_coincide DESC, termino_preferido, sctid
     LIMIT %s
"""

_COND_EXACTA = "d.termino_normalizado = %s"
_COND_PREFIJO = "d.termino_normalizado LIKE %s ESCAPE '\\'"


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _consultar(condicion: str, valor: str, refset: str, limite: int, metodo: str) -> list[Candidato]:
    params = [
        ACEPTABILIDAD_PREFERIDA, refset, refset,
        ACEPTABILIDAD_PREFERIDA, ACEPTABILIDAD_ACEPTABLE,
        valor, ACEPTABILIDAD_PREFERIDA, limite,
    ]
    with connection.cursor() as cur:
        cur.execute(_SQL.format(condicion=condicion), params)
        filas = cur.fetchall()
    return [Candidato(sctid=f[0], termino_preferido=f[1], termino_coincidente=f[2], metodo=metodo)
            for f in filas]


def buscar_exactos(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    return _consultar(_COND_EXACTA, consulta_norm, refset, limite, "directa_exacta")


def buscar_por_prefijo(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    if len(consulta_norm) < MIN_PREFIJO:
        return []
    return _consultar(_COND_PREFIJO, _escape_like(consulta_norm) + "%", refset, limite, "directa_prefijo")


def buscar_directa(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    """Capa 1 completa: exacta; si no hay ninguna, prefijo. Lista vacía = pasar a la capa 2."""
    return buscar_exactos(consulta_norm, refset, limite) or buscar_por_prefijo(consulta_norm, refset, limite)