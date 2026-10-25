from ninja import Router, Query
from ninja.errors import HttpError
from django.conf import settings
from .schemas import SintomaResult, BusquedaContractResponse
from .services import buscar_sintomas, autocompletar, obtener_sintoma
from ninja.errors import HttpError

router = Router(tags=["terminologia"])

ROUTE_SINTOMAS = "/terminologia/sintomas"
ROUTE_AUTOCOMPLETAR = "/terminologia/sintomas/autocompletar"

def _refset():
    return getattr(settings, "SNOMED_REFSET_IDIOMA", "450828004")

def _publicacion():
    return getattr(settings, "SNOMED_PUBLICACION", None)

def _to_contract(candidatos):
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

@router.get(ROUTE_SINTOMAS, response=BusquedaContractResponse)
def buscar(request, q: str = Query(...), limite: int = Query(10, ge=1, le=25)):
    candidatos = buscar_sintomas(q, _refset(), limite, pagina=1)
    data = {"resultados": _to_contract(candidatos)}
    pub = _publicacion()
    if pub:
        data["publicacion"] = pub
    return data

@router.get(ROUTE_AUTOCOMPLETAR, response=BusquedaContractResponse)
def autocompletar_view(request, q: str = Query(...), limite: int = Query(10, ge=1, le=25)):
    candidatos = autocompletar(q, _refset(), limite, pagina=1)
    data = {"resultados": _to_contract(candidatos)}
    pub = _publicacion()
    if pub:
        data["publicacion"] = pub
    return data

@router.get("/terminologia/sintomas/{sctid}", response={200: dict})
def get_sintoma(request, sctid: str):
    # Validación de formato: solo dígitos, 6-18, no empieza con 0
    if not sctid.isdigit() or not 6 <= len(sctid) <= 18 or sctid.startswith("0"):
        raise HttpError(422, "SCTID inválido: debe ser numérico de 6 a 18 dígitos y no comenzar con 0")
    res = obtener_sintoma(sctid, _refset())
    if not res:
        raise HttpError(404, "No encontrado")
    return res
