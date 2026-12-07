"""Endpoints del módulo logística (fase 10). El controller traduce HTTP ↔ Python; el servicio decide.
El armado de Sample sets no tiene endpoint (D-18): lo dispara la llegada registrada."""
from datetime import date

from django.http import HttpResponse
from django.utils import timezone
from ninja import Query, Router
from ninja.pagination import PageNumberPagination, paginate
from ninja.security import django_auth

from . import schemas, services

router = Router(tags=["logistica"], auth=django_auth)
TAMANIO_PAGINA = 25     # CT


@router.get("/orden-del-dia", response=schemas.OrdenDelDiaOut)
def orden_del_dia(request, fecha: date | None = Query(None)):
    # O34 I3, ESC-19; quién la arma: P-26
    return services.orden_del_dia(actor=request.auth, fecha=fecha or timezone.localdate())


@router.get("/historial", response=list[schemas.RecorridoHistorialOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def historial_recorridos(request):
    # CT (P-54): Órdenes del día anteriores del Transportista, solo lectura
    return services.historial_recorridos(actor=request.auth)


@router.post("/recogidas", response={201: list[schemas.MuestraTransporteOut]})
def registrar_recogida(request, payload: schemas.RecogidaIn):
    # V10, ESC-19, D-18 (origen)
    return 201, services.registrar_recogida(actor=request.auth, id_centro=payload.id_centro,
                                            ids_muestras=payload.muestras)


@router.post("/llegadas", response={201: schemas.LlegadaOut})
def registrar_llegada(request):
    # V11, ESC-20 ep. 1–2; dispara el armado automático (D-18)
    return 201, services.registrar_llegada(actor=request.auth)


@router.get("/muestras-recibidas", response=list[schemas.MuestraRecibidaOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def muestras_recibidas(request):
    return services.muestras_recibidas(actor=request.auth)


@router.get("/sample-sets", response=list[schemas.SampleSetOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def sample_sets(request, etapa: schemas.EtapaLote | None = Query(None)):
    # V12 paso 5, O35 I22; filtro por etapa en el servidor (CT)
    return services.sample_sets(actor=request.auth, etapa=etapa)


@router.get("/sample-sets/resumen", response=schemas.ResumenSampleSetsOut)
def resumen_sample_sets(request):
    # CT: contadores por etapa independientes de la página
    return services.resumen_sample_sets(actor=request.auth)


@router.get("/sample-sets/{id_lote}/csv")
def descargar_csv(request, id_lote: int):
    respuesta = HttpResponse(services.obtener_csv(actor=request.auth, id_lote=id_lote), content_type="text/csv")
    respuesta["Content-Disposition"] = f'attachment; filename="sample-set-{id_lote:04d}.csv"'
    return respuesta


@router.get("/sample-sets/{id_lote}/autorizacion.pdf")
def descargar_autorizacion(request, id_lote: int):
    respuesta = HttpResponse(services.obtener_autorizacion_pdf(actor=request.auth, id_lote=id_lote),
                             content_type="application/pdf")
    respuesta["Content-Disposition"] = f'attachment; filename="autorizacion-sample-set-{id_lote:04d}.pdf"'
    return respuesta


@router.post("/sample-sets/{id_lote}/sellado", response=schemas.SampleSetOut)
def registrar_sellado(request, id_lote: int):
    # D-27, R-04
    return services.registrar_sellado(actor=request.auth, id_lote=id_lote)


@router.post("/sample-sets/{id_lote}/retiro", response={201: schemas.SampleSetOut})
def programar_retiro(request, id_lote: int, payload: schemas.ProgramarRetiroIn):
    # ESC-21, V14, D-24
    return 201, services.programar_retiro(actor=request.auth, id_lote=id_lote, fecha_hora=payload.fecha_hora,
                                          lugar=payload.lugar)
