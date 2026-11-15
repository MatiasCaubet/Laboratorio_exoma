from ninja import Router
from ninja.security import django_auth
from . import schemas, services

router = Router(tags=["logistica"], auth=django_auth)


@router.get("/orden-dia/{transportista_id}/{fecha}", response=schemas.OrdenDiaOut)
def orden_dia(request, transportista_id: int, fecha: str):
    # Control de rol: Transportista - implementar verificación con usuarios.Usuario y Rol D-22
    # raise PermissionDenied si rol != Transportista
    return services.obtener_orden_dia(transportista_id, fecha)


@router.post("/recogida", response={200: dict})
def recogida(request, payload: schemas.RecogidaIn):
    # Control de rol: Transportista
    services.registrar_recogida(payload.muestra_id, payload.parada_id, payload.hora_recogida)
    return {}


@router.post("/llegada", response=schemas.LlegadaOut)
def llegada(request, payload: schemas.LlegadaIn):
    # Control de rol: Transportista
    return services.registrar_llegada(payload.muestra_id, payload.hora_llegada, payload.volumen_ml)


# Armado de Sample set es automático por llegada D-18, sin endpoint manual
# V12 Armar Sample set disparado por registrar_llegada, no expuesto como operación de usuario


@router.post("/fedex/programar", response=schemas.ProgramarRetiroOut)
def programar_retiro(request, payload: schemas.ProgramarRetiroIn):
    # Control de rol: Administrativo
    return services.programar_retiro_fedex(payload.sample_set_id, payload.fecha_retiro, payload.hora_retiro, payload.lugar)
