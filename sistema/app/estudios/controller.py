from ninja import Query, Router
from ninja.security import django_auth
from typing import Optional
from . import schemas, services

router = Router(tags=["estudios"], auth=django_auth)

# Fase 03: proxy de SNOMED montado en /api/sintomas/ (la clave nunca llega al frontend).
sintomas_router = Router(tags=["sintomas"], auth=django_auth)


@router.get("/", response=schemas.EstudioPageOut)
def listar_estudios(request,
                    estado: Optional[str] = Query(None, description="Filtrar por estado (ej. Creado, Por_pagar)"),
                    pagina: int = Query(1, ge=1),
                    por_pagina: int = Query(20, ge=1, le=100)):
    """
    Lista estudios con filtro opcional por estado.
    Solo ADMINISTRATIVO.
    """
    return services.listar_estudios(actor=request.auth, estado=estado, pagina=pagina, por_pagina=por_pagina)


@sintomas_router.get("/", response={200: schemas.BusquedaSintomasOut})
def buscar_sintomas(request, q: str = Query(..., min_length=3, max_length=200),
                    limite: int = Query(10, ge=1, le=50)):
    # ESC-03 ep. 3; S13 I1; D-09
    return services.buscar_sintomas(actor=request.auth, consulta=q, limite=limite)
