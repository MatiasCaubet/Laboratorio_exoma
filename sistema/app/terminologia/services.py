from django.db.models import Q
from django.contrib.postgres.search import TrigramSimilarity
from .models import Concept, Description
from .normalizacion import normalizar


def buscar_terminos(texto, release_id=None, pagina=1, tamano=20):
    """
    Búsqueda escalonada de términos SNOMED CT.

    Etapa 1: coincidencia exacta sobre term_normalized.
    Etapa 2: similitud de trigramas con umbral configurable.
    Etapa 3: semántica (stub).

    Devuelve resultados paginados sin duplicados por concepto.
    """
    if not texto:
        return []

    query_normalizada = normalizar(texto)
    pagina = max(pagina, 1)
    tamano = max(1, min(tamano, 100))
    offset = (pagina - 1) * tamano

    filtros_base = Q(descriptions__active=True, active=True)
    if release_id:
        filtros_base &= Q(release_id=release_id)
        filtros_desc = Q(release_id=release_id, active=True)
    else:
        filtros_desc = Q(active=True)

    # Etapa 1: coincidencia exacta
    etapa1_qs = (
        Description.objects.filter(filtros_desc, term_normalized=query_normalizada)
        .select_related("concept")
        .distinct()
    )
    resultados = []
    vistos = set()

    for desc in etapa1_qs:
        sctid = desc.concept.sctid
        if sctid in vistos:
            continue
        vistos.add(sctid)
        resultados.append(
            {
                "sctid": sctid,
                "description_id": desc.description_id,
                "term": desc.term,
                "score": 1.0,
                "etapa": 1,
            }
        )

    # Etapa 2: similitud trigramas
    if len(resultados) < tamano:
        umbral = 0.3
        etapa2_qs = (
            Description.objects.filter(filtros_desc)
            .annotate(similitud=TrigramSimilarity("term_normalized", query_normalizada))
            .filter(similitud__gt=umbral)
            .select_related("concept")
            .order_by("-similitud")
        )
        for desc in etapa2_qs:
            if len(resultados) >= tamano:
                break
            sctid = desc.concept.sctid
            if sctid in vistos:
                continue
            vistos.add(sctid)
            resultados.append(
                {
                    "sctid": sctid,
                    "description_id": desc.description_id,
                    "term": desc.term,
                    "score": round(float(desc.similitud), 4),
                    "etapa": 2,
                }
            )

    # Etapa 3: semántica (stub)
    # TODO: implementar búsqueda semántica con embeddings
    # if len(resultados) < tamano:
    #     ...

    # Paginación simple en memoria (para prototipo)
    total = len(resultados)
    paginados = resultados[offset : offset + tamano]

    return {
        "pagina": pagina,
        "tamano": tamano,
        "total": total,
        "resultados": paginados,
    }
