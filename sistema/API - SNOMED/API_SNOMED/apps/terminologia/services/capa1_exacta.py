"""
Capa 1: búsqueda directa exacta y por prefijo.

El SQL vive en las funciones buscar_exacta y buscar_prefijo (migración 0003), que también llama
la Edge Function: una sola lógica para Python y Deno (API-16).
"""
from django.db import connection

from .candidato import Candidato

MIN_PREFIJO = 3


def _consultar(funcion: str, consulta: str, refset: str, limite: int, metodo: str) -> list[Candidato]:
    with connection.cursor() as cur:
        cur.execute(
            f"SELECT sctid, termino_preferido, termino_coincidente FROM {funcion}(%s, %s, %s)",
            [consulta, refset, limite],
        )
        filas = cur.fetchall()
    return [Candidato(sctid=f[0], termino_preferido=f[1], termino_coincidente=f[2], metodo=metodo)
            for f in filas]


def buscar_exactos(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    return _consultar("buscar_exacta", consulta_norm, refset, limite, "directa_exacta")


def buscar_por_prefijo(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    if len(consulta_norm) < MIN_PREFIJO:
        return []
    return _consultar("buscar_prefijo", consulta_norm, refset, limite, "directa_prefijo")


def buscar_directa(consulta_norm: str, refset: str, limite: int) -> list[Candidato]:
    """Capa 1 completa: exacta; si no hay ninguna, prefijo. Lista vacía = pasar a la capa 2."""
    return buscar_exactos(consulta_norm, refset, limite) or buscar_por_prefijo(consulta_norm, refset, limite)
