"""
API Ninja de terminología.

Capa 1 implementada de forma provisoria.
TODO: API key, validaciones de contrato, orquestador completo.
"""
from ninja import NinjaAPI, Schema
from ninja.params import Query

api = NinjaAPI(title="API de terminología SNOMED CT", version="0.1.0")

# Rutas sin duplicar /api; config/urls.py monta bajo /api/
ROUTE_SINTOMAS = "/terminologia/sintomas"
ROUTE_AUTOCOMPLETAR = "/terminologia/sintomas/autocompletar"

class SintomaResult(Schema):
    sctid: str
    termino_preferido: str
    termino_coincidente: str
    estrategia: str
    similitud: object = None

class BusquedaContractResponse(Schema):
    publicacion: str
    resultados: list[SintomaResult]

def _get_refset():
    from django.conf import settings
    return getattr(settings, "SNOMED_REFSET_IDIOMA", "450828004")

def _get_publicacion():
    from django.conf import settings
    return getattr(settings, "SNOMED_PUBLICACION", None)

def _to_contract(candidatos):
    # Mapeo provisional Candidato -> esquema de contrato
    return [
        {
            "sctid": c.sctid,
            "termino_preferido": c.termino_preferido,
            "termino_coincidente": c.termino_coincidente,
            "estrategia": c.metodo,
            "similitud": c.similitud,
        }
        for c in candidatos
    ]

@api.get(ROUTE_SINTOMAS, response=BusquedaContractResponse, tags=["terminologia"])
def buscar_sintomas(
    request,
    q: str = Query(..., description="Texto a buscar"),
    limite: int = Query(10, ge=1, le=25, description="Límite de resultados"),
):
    # TODO: validar API key X-API-Key
    from apps.terminologia.services.busqueda_directa import buscar_capa1
    refset = _get_refset()
    candidatos = buscar_capa1(q, refset, modo="buscar", limite=limite, pagina=1)
    pub = _get_publicacion()
    data = {"resultados": _to_contract(candidatos)}
    if pub:
        data["publicacion"] = pub
    return data

@api.get(ROUTE_AUTOCOMPLETAR, response=BusquedaContractResponse, tags=["terminologia"])
def autocompletar_sintomas(
    request,
    q: str = Query(..., description="Texto a buscar"),
    limite: int = Query(10, ge=1, le=25, description="Límite de resultados"),
):
    # TODO: validar API key X-API-Key
    from apps.terminologia.services.busqueda_directa import buscar_capa1
    refset = _get_refset()
    candidatos = buscar_capa1(q, refset, modo="autocompletar", limite=limite, pagina=1)
    pub = _get_publicacion()
    data = {"resultados": _to_contract(candidatos)}
    if pub:
        data["publicacion"] = pub
    return data

