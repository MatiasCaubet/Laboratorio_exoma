"""
Capa 3: búsqueda semántica (SEM-01) para el orquestador de Django.

Misma lógica que la Edge Function (supabase/functions/terminologia/semantica.ts), que es la que
se publica (API-16): vectores de `vectores_semanticos()` en memoria, vector de la consulta con el
mismo modelo (q8), coseno (producto escalar: los vectores tienen largo 1), un candidato por
concepto y filtro RN01 por request. Requiere el grupo opcional `semantica`
(poetry install --with semantica) y el modelo en SNOMED_MODELO_DIR; si faltan, el orquestador
registra el error y sigue sin esta capa.

Recibe la consulta normalizada porque así la llama el orquestador; el modelo vio texto con tildes
al indexar, y normalizar() solo quita tildes y pasa a minúsculas (diferencia menor, ver SEM-01).
"""
from functools import lru_cache

from django.conf import settings
from django.db import connection

from ..semantica import PREFIJO, CodificadorOnnx
from .candidato import Candidato


@lru_cache(maxsize=1)
def _codificador():
    return CodificadorOnnx(settings.SNOMED_MODELO_DIR, settings.SNOMED_MODELO_ONNX)


@lru_cache(maxsize=4)
def _indice(refset: str, modelo: str):
    """Matriz N × d y filas paralelas. Se carga una vez por proceso, como en la Edge Function."""
    import numpy as np

    with connection.cursor() as cur:
        cur.execute(
            "SELECT sctid, termino_preferido, texto, origen, vector FROM vectores_semanticos(%s, %s)",
            [refset, modelo],
        )
        filas = cur.fetchall()
    if not filas:
        return np.zeros((0, 0), dtype=np.float32), []
    matriz = np.vstack([np.frombuffer(bytes(f[4]), dtype="<f4") for f in filas])
    return matriz, [f[:4] for f in filas]


def _disponibles(refset: str, sctids: list[str]) -> set[str]:
    if not sctids:
        return set()
    with connection.cursor() as cur:
        cur.execute(
            "SELECT sctid FROM sintomas_disponibles(%s) WHERE sctid = ANY(%s::varchar[])",
            [refset, sctids],
        )
        return {fila[0] for fila in cur.fetchall()}


def buscar(consulta_norm: str, refset: str, limite: int, codificador=None, umbral: float | None = None) -> list[Candidato]:
    import numpy as np

    matriz, filas = _indice(refset, settings.SNOMED_MODELO_SEMANTICO)
    if not filas:
        return []
    codificador = codificador or _codificador()
    umbral = settings.SNOMED_SEMANTICA_SIMILITUD_MIN if umbral is None else umbral
    vector = codificador.encode([PREFIJO + consulta_norm])[0]
    puntajes = matriz @ vector

    candidatos, vistos = [], set()
    for i in np.argsort(-puntajes):
        puntaje = float(puntajes[i])
        if umbral is not None and puntaje < umbral:
            break
        sctid, preferido, texto, origen = filas[i]
        if sctid in vistos:
            continue
        vistos.add(sctid)
        candidatos.append(Candidato(sctid=sctid, termino_preferido=preferido, termino_coincidente=texto,
                                    metodo="semantica", similitud=round(puntaje, 4), origen=origen))
        if len(candidatos) == limite * 2:  # de más: el filtro RN01 puede descartar algunos
            break
    vigentes = _disponibles(refset, [c.sctid for c in candidatos])
    return [c for c in candidatos if c.sctid in vigentes][:limite]


def olvidar_indice():
    """Para recargar los vectores después de reindexar (y en los tests)."""
    _indice.cache_clear()
