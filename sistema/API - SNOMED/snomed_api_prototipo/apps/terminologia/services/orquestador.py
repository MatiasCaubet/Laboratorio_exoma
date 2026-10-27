"""
Orquestador de búsqueda.
Valida entrada, normaliza, encadena capas, deduplica por SCTID, pagina.
"""
import logging
from django.conf import settings
from django.db import connection
from ..normalizacion import normalizar
from .candidato import Candidato
from .capa1_exacta import buscar_exactos, buscar_por_prefijo
from .capa2_lexica import buscar as buscar_lexica
from .capa3_semantica import buscar as buscar_semantica

LIMITE_DEFECTO = 10
LIMITE_MAX = 25
MIN_PREFIX_CHARS = 3

LEXICO_SIMILITUD_MIN = getattr(settings, "SNOMED_LEXICO_SIMILITUD_MIN", 0.50)
LEXICO_CORTE = getattr(settings, "SNOMED_LEXICO_CORTE", 0.80)
SEMANTICA_SIMILITUD_MIN = getattr(settings, "SNOMED_SEMANTICA_SIMILITUD_MIN", None)

logger = logging.getLogger(__name__)

def _validar(q: str, limite: int):
    if not q or not q.strip():
        raise ValueError("Parámetro 'q' vacío")
    if limite < 1:
        limite = LIMITE_DEFECTO
    if limite > LIMITE_MAX:
        limite = LIMITE_MAX
    return limite

def _deduplicar(candidatos: list[Candidato]) -> list[Candidato]:
    vistos = set()
    out = []
    for c in candidatos:
        if c.sctid not in vistos:
            vistos.add(c.sctid)
            out.append(c)
    return out

def _pagina(lista: list, limite: int, pagina: int):
    if pagina < 1:
        pagina = 1
    offset = (pagina - 1) * limite
    return lista[offset:offset+limite]

def _ejecutar_seguro(fn, *args):
    try:
        return fn(*args)
    except Exception as e:
        logger.warning("Capa de búsqueda falló: %s", e)
        return []

def buscar_sintomas(q: str, refset: str, limite: int = LIMITE_DEFECTO, pagina: int = 1):
    limite = _validar(q, limite)
    q_norm = normalizar(q.strip())
    ventana = limite * max(pagina, 1)

    resultados = []
    # Capa 1 exacta
    exactos = _ejecutar_seguro(buscar_exactos, q_norm, refset, ventana)
    resultados.extend(exactos)

    if not exactos:
        # Capa 1 prefijo solo para autocompletar se maneja en autocompletar
        # Para buscar, pasamos a capa 2/3
        lexicos = _ejecutar_seguro(buscar_lexica, q_norm, refset, ventana)
        # Filtrar por similitud mínima
        lexicos = [c for c in lexicos if c.similitud is None or c.similitud >= LEXICO_SIMILITUD_MIN]
        resultados.extend(lexicos)
        # Corte capa 2
        mejor = max((c.similitud or 0 for c in lexicos), default=0)
        if not lexicos or mejor < LEXICO_CORTE:
            semanticos = _ejecutar_seguro(buscar_semantica, q_norm, refset, ventana)
            if SEMANTICA_SIMILITUD_MIN is not None:
                semanticos = [c for c in semanticos if c.similitud is None or c.similitud >= SEMANTICA_SIMILITUD_MIN]
            resultados.extend(semanticos)

    # Deduplicar conservando primera aparición
    resultados = _deduplicar(resultados)
    return _pagina(resultados, limite, pagina)

def autocompletar(q: str, refset: str, limite: int = LIMITE_DEFECTO, pagina: int = 1):
    limite = _validar(q, limite)
    q_norm = normalizar(q.strip())
    ventana = limite * max(pagina, 1)

    resultados = []
    exactos = _ejecutar_seguro(buscar_exactos, q_norm, refset, ventana)
    resultados.extend(exactos)

    if not exactos and len(q_norm) >= MIN_PREFIX_CHARS:
        prefijos = _ejecutar_seguro(buscar_por_prefijo, q_norm, refset, ventana)
        resultados.extend(prefijos)

    resultados = _deduplicar(resultados)
    return _pagina(resultados, limite, pagina)

def obtener_sintoma(sctid: str, refset: str):
    # Validación simple de formato
    if not sctid.isdigit() or not 6 <= len(sctid) <= 18:
        raise ValueError("SCTID inválido")
    # Implementación con sintomas_disponibles
    sql = """
        SELECT s.sctid, s.termino_preferido
        FROM sintomas_disponibles(%s) s
        WHERE s.sctid = %s
    """
    with connection.cursor() as cur:
        cur.execute(sql, [refset, sctid])
        row = cur.fetchone()
    if not row:
        return None
    return {"sctid": row[0], "termino_preferido": row[1]}
