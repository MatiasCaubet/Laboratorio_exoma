"""Endpoints del módulo extracciones (fase 09). El controller traduce HTTP ↔ Python; el servicio decide.
El aviso del Bot y las inasistencias no tienen endpoint: se simulan por comando (P-16, P-10)."""
from datetime import date

from django.http import HttpResponse
from ninja import Query, Router
from ninja.pagination import PageNumberPagination, paginate
from ninja.security import django_auth

from . import schemas, services

router = Router(tags=["extracciones"], auth=django_auth)
TAMANIO_PAGINA = 20     # CT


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
