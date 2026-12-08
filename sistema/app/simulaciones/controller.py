"""Botones de simulación de la demo (CT, instrucción del usuario del 2026-12-08). Con `SIMULACIONES_DEMO` apagado,
todos responden 404 salvo `/estado`, que le dice a la SPA si mostrarlos."""
from ninja import Router
from ninja.security import django_auth

from config.simulaciones import simulaciones_activas

from . import schemas, services

router = Router(tags=["simulaciones"], auth=django_auth)


@router.get("/estado", response=schemas.EstadoSimulacionesOut)
def estado(request):
    return {"activas": simulaciones_activas()}


@router.post("/inasistencias", response=schemas.ResultadoOut)
def inasistencias(request):
    return {"mensaje": services.registrar_inasistencias(actor=request.auth)}


@router.post("/retiros-fedex", response=schemas.ResultadoOut)
def retiros_fedex(request):
    return {"mensaje": services.consultar_retiros_fedex(actor=request.auth)}


@router.post("/autorizaciones-ministerio", response=schemas.ResultadoOut)
def autorizaciones_ministerio(request):
    return {"mensaje": services.reintentar_autorizaciones_ministerio(actor=request.auth)}


@router.post("/orden-del-dia", response=schemas.ResultadoOut)
def orden_del_dia(request, payload: schemas.OrdenDelDiaIn):
    return {"mensaje": services.generar_orden_del_dia(actor=request.auth, id_provincia=payload.id_provincia,
                                                      fecha=payload.fecha)}


@router.post("/plazos-vencidos", response=schemas.ResultadoOut)
def plazos_vencidos(request):
    return {"mensaje": services.avisar_plazos_vencidos(actor=request.auth)}


@router.post("/feriados", response=schemas.ResultadoOut)
def feriados(request):
    return {"mensaje": services.actualizar_feriados(actor=request.auth)}
