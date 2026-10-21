from ninja import Router
from .schemas import BusquedaQuerySchema, BusquedaRespuestaSchema, ConceptoRespuestaSchema
from .services import buscar_terminos
from .models import Concept

router = Router(tags=["Terminología"])


@router.get("/buscar", response=BusquedaRespuestaSchema, summary="Buscar términos SNOMED CT")
def buscar(request, q: str, pagina: int = 1, tamano: int = 20, release_id: int | None = None):
    """
    Busca términos de SNOMED CT con búsqueda escalonada:
    1) coincidencia exacta
    2) similitud trigramas
    3) semántica (stub)

    Parámetros:
    - q: texto a buscar
    - pagina: número de página
    - tamano: resultados por página
    - release_id: filtro opcional por lanzamiento
    """
    resultado = buscar_terminos(texto=q, release_id=release_id, pagina=pagina, tamano=tamano)
    return resultado


@router.get("/concepto/{sctid}", response=ConceptoRespuestaSchema, summary="Obtener concepto por SCTID")
def get_concepto(request, sctid: str):
    """
    Devuelve un concepto y sus descripciones activas a partir del SCTID.
    Útil para completar información del término encontrado.
    """
    concepto = (
        Concept.objects.filter(sctid=sctid, active=True)
        .prefetch_related("descriptions")
        .first()
    )
    if not concepto:
        return {"concepto": None, "mensaje": "Concepto no encontrado"}

    descripciones = [
        {
            "description_id": d.description_id,
            "term": d.term,
            "language_code": d.language_code,
            "type_id": d.type_id,
            "active": d.active,
        }
        for d in concepto.descriptions.filter(active=True)
    ]

    respuesta = {
        "sctid": concepto.sctid,
        "active": concepto.active,
        "module_id": concepto.module_id,
        "definition_status_id": concepto.definition_status_id,
        "descripciones": descripciones,
    }
    return {"concepto": respuesta}
