from ninja import Router
from ninja.security import django_auth
from django.http import HttpRequest
from typing import List, Optional

from . import schemas, services
from config.errores import ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado

router = Router(tags=["gestion_economica"], auth=django_auth)


@router.post("/presupuestos/emitir", response=schemas.PresupuestoOut)
def emitir_presupuesto(request: HttpRequest, payload: schemas.EmitirPresupuestoIn):
    """Emite un presupuesto para un estudio. Solo ADMINISTRATIVO."""
    try:
        return services.emitir_presupuesto(request.user, payload)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/presupuestos/{id_estudio}", response=schemas.PresupuestoOut)
def obtener_presupuesto(request: HttpRequest, id_estudio: int):
    """Obtiene el presupuesto de un estudio. PACIENTE (dueño) o ADMINISTRATIVO."""
    try:
        return services.obtener_presupuesto(request.user, id_estudio)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/obras-sociales", response=schemas.ObraSocialPageOut)
def listar_obras_sociales(
    request: HttpRequest,
    buscar: Optional[str] = None,
    pagina: int = 1,
    por_pagina: int = 20,
):
    """Lista el catálogo de obras sociales (proxy a integración). PACIENTE o ADMINISTRATIVO."""
    try:
        return services.listar_obras_sociales_catalogo(request.user, buscar, pagina, por_pagina)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/autorizaciones", response=schemas.AutorizacionOut)
def registrar_decision_autorizacion(request: HttpRequest, payload: schemas.AutorizacionIn):
    """Registra la decisión de obra social (Autorizada/Rechazada). Solo ADMINISTRATIVO."""
    try:
        return services.registrar_decision_autorizacion(request.user, payload)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/autorizaciones", response=List[schemas.AutorizacionOut])
def listar_autorizaciones(request: HttpRequest, id_estudio: Optional[int] = None):
    """Lista las autorizaciones registradas. Solo ADMINISTRATIVO."""
    try:
        return services.listar_autorizaciones(request.user, id_estudio)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e