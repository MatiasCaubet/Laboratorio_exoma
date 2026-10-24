"""
Capa 1: búsqueda directa exacta y por prefijo.
Elegibilidad de concepto y término preferido delegada a sintomas_disponibles(refset).
"""
from django.db import connection
from ..normalizacion import normalizar
from .candidato import Candidato

ACEPTABILIDAD_PREFERIDA = "900000000000548007"
ACEPTABILIDAD_ACEPTABLE = "900000000000549004"

MIN_PREFIX_CHARS = 3
LIMITE_DEFECTO = 10
LIMITE_MAX = 25

_NORMALIZE_SQL = "translate(lower(%s), 'áàâäéèêëíìîïóòôöúùûü', 'aaaaeeeeiiiioooouuuu')"

def _validar_entrada(texto: str, limite: int):
    if not texto or not texto.strip():
        raise ValueError("Parámetro 'q' vacío")
    if limite < 1:
        limite = LIMITE_DEFECTO
    if limite > LIMITE_MAX:
        limite = LIMITE_MAX
    return limite

def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

def _fetch_exactos(q_norm: str, refset: str, limite: int, offset: int):
    # Elegibilidad vía sintomas_disponibles, descripción coincidente filtrada aparte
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
        LIMIT %s OFFSET %s
    """
    params = [
        refset,
        ACEPTABILIDAD_PREFERIDA,
        refset,
        ACEPTABILIDAD_PREFERIDA,
        ACEPTABILIDAD_ACEPTABLE,
        q_norm,
        ACEPTABILIDAD_PREFERIDA,
        limite,
        offset,
    ]
    with connection.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return [
        Candidato(sctid=r[0], termino_preferido=r[1], termino_coincidente=r[2], metodo="directa_exacta", similitud=None)
        for r in rows
    ]

def _fetch_prefijo(q_norm: str, refset: str, limite: int, offset: int):
    pattern = _escape_like(q_norm) + "%"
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
        LIMIT %s OFFSET %s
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
        offset,
    ]
    with connection.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return [
        Candidato(sctid=r[0], termino_preferido=r[1], termino_coincidente=r[2], metodo="directa_prefijo", similitud=None)
        for r in rows
    ]

def buscar_capa1(consulta: str, refset: str, modo: str = "autocompletar", limite: int = LIMITE_DEFECTO, pagina: int = 1):
    limite = _validar_entrada(consulta, limite)
    if pagina < 1:
        pagina = 1
    offset = (pagina - 1) * limite

    q_norm = normalizar(consulta.strip())
    modo = (modo or "autocompletar").lower()

    resultados = _fetch_exactos(q_norm, refset, limite, offset)
    if resultados:
        return resultados

    if modo == "autocompletar" and len(q_norm) >= MIN_PREFIX_CHARS:
        resultados = _fetch_prefijo(q_norm, refset, limite, offset)
        return resultados

    return []

