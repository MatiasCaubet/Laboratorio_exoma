"""Endpoints del módulo extracciones (fase 09). El controller traduce HTTP ↔ Python; el servicio decide.
El aviso del Bot se simula por comando o, en la demo, con un botón del Administrativo (CT; P-16)."""
from datetime import date

from django.http import HttpResponse
from ninja import Query, Router
from ninja.pagination import PageNumberPagination, paginate
from ninja.security import django_auth

from . import schemas, services

router = Router(tags=["extracciones"], auth=django_auth)
TAMANIO_PAGINA = 25     # CT


@router.get("/mis-estudios", response=list[schemas.EstudioTurnoOut])
def mis_estudios(request):
    # O30, E02–E07
    return services.mis_estudios(actor=request.auth)


@router.get("/centros", response=list[schemas.CentroOut])
def centros(request):
    # V07 paso 1, ESC-15 ep. 1: lista y mapa de Centros; alta y coordenadas: P-27
    return services.centros(actor=request.auth)


@router.get("/feriados", response=list[schemas.FeriadoOut])
def feriados(request, desde: date = Query(...), hasta: date = Query(...)):
    # O30, V07 paso 3, ESC-15: días sin turnos por feriado (D-42), para no ofrecerlos en el calendario
    return [{"fecha": dia, "nombre": nombre}
            for dia, nombre in services.feriados(actor=request.auth, desde=desde, hasta=hasta)]


@router.get("/centros/{id_centro}/disponibilidad", response=list[str])
def disponibilidad(request, id_centro: int, fecha: date = Query(...)):
    # V07 pasos 2–3, O30
    return [f.isoformat() for f in services.disponibilidad(actor=request.auth, id_centro=id_centro, fecha=fecha)]


@router.post("/estudios/{id_estudio}/turnos", response={201: schemas.TurnoOut})
def reservar_turno(request, id_estudio: int, payload: schemas.ReservaIn):
    # ESC-15, V07, D-28; ESC-42; ESC-43
    return 201, services.reservar_turno(actor=request.auth, id_estudio=id_estudio, id_centro=payload.id_centro,
                                        fecha_hora=payload.fecha_hora)


@router.post("/turnos/{id_turno}/cancelacion", response=schemas.TurnoOut)
def cancelar_turno(request, id_turno: int):
    # ESC-41, V08
    return services.cancelar_turno(actor=request.auth, id_turno=id_turno)


def _pdf(contenido: bytes, nombre: str) -> HttpResponse:
    respuesta = HttpResponse(contenido, content_type="application/pdf")
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return respuesta


@router.get("/turnos/{id_turno}/orden.pdf")
def orden_extraccion(request, id_turno: int):
    # ESC-16, O31
    return _pdf(services.orden_extraccion_pdf(actor=request.auth, id_turno=id_turno), f"orden-turno-{id_turno}.pdf")


@router.get("/turnos/{id_turno}/consentimiento.pdf")
def consentimiento(request, id_turno: int):
    # ESC-16, O32, R-06 (se firma en papel; no se almacena)
    return _pdf(services.consentimiento_pdf(actor=request.auth, id_turno=id_turno),
                f"consentimiento-turno-{id_turno}.pdf")


@router.get("/avisos", response=list[schemas.AvisoMuestraOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def avisos(request):
    # V09 (CT: vista del Administrativo de la maqueta Admin_Muestras; P-23)
    return services.avisos_recibidos(actor=request.auth)


# ---------------------------------------------------------------- simulación de demo (CT; P-16, P-02)
@router.get("/simulacion/turnos-sin-aviso", response=list[schemas.TurnoSinAvisoOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def turnos_sin_aviso(request):
    return services.turnos_sin_aviso(actor=request.auth)


@router.post("/simulacion/turnos/{id_turno}/aviso-centro", response={201: schemas.AvisoMuestraOut})
def simular_aviso_centro(request, id_turno: int, payload: schemas.AvisoCentroIn):
    # V09 / ESC-18 simulado (lo mismo que el comando simular_aviso_bot)
    muestra = services.simular_aviso_centro(actor=request.auth, id_turno=id_turno, volumen_ml=payload.volumen_ml)
    return 201, services.aviso_para_salida(muestra.pk)


# ---------------------------------------------------------------- Centros de extracción (D-45, P-27 provisorio)
@router.get("/admin/provincias", response=list[schemas.ProvinciaOut])
def provincias(request):
    return services.provincias(actor=request.auth)


@router.get("/admin/centros", response=list[schemas.CentroAdminOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def centros_admin(request):
    return services.centros_admin(actor=request.auth)


@router.post("/admin/centros", response={201: schemas.CentroAdminOut})
def crear_centro(request, payload: schemas.CentroIn):
    return 201, services.crear_centro(actor=request.auth, **payload.dict())


@router.put("/admin/centros/{id_centro}", response=schemas.CentroAdminOut)
def editar_centro(request, id_centro: int, payload: schemas.CentroIn):
    return services.editar_centro(actor=request.auth, id_centro=id_centro, **payload.dict())


@router.post("/admin/centros/{id_centro}/desactivar", response=schemas.CentroAdminOut)
def desactivar_centro(request, id_centro: int):
    """D-48: deja de dar Turnos nuevos; conserva Turnos reservados e historial."""
    return services.desactivar_centro(actor=request.auth, id_centro=id_centro)


@router.post("/admin/centros/{id_centro}/reactivar", response=schemas.CentroAdminOut)
def reactivar_centro(request, id_centro: int):
    return services.reactivar_centro(actor=request.auth, id_centro=id_centro)
