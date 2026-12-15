"""Endpoints del módulo logística (fase 10). El controller traduce HTTP ↔ Python; el servicio decide.
El armado de Sample sets no tiene endpoint (D-18): lo dispara la llegada registrada."""
from datetime import date

from django.http import HttpResponse
from ninja import Query, Router
from ninja.pagination import PageNumberPagination, paginate
from ninja.security import django_auth

from . import schemas, services

router = Router(tags=["logistica"], auth=django_auth)
TAMANIO_PAGINA = 25     # CT


@router.get("/orden-del-dia", response=schemas.OrdenDelDiaOut)
def orden_del_dia(request, fecha: date | None = Query(None)):
    # O34 I3, ESC-19; quién la arma: P-26
    return services.orden_del_dia(actor=request.auth, fecha=fecha)


@router.get("/admin/ordenes-del-dia", response=schemas.OrdenesRevisionOut)
def ordenes_para_revisar(request, fecha: date | None = Query(None)):
    # D-49: revisión del Administrativo de las Órdenes del próximo día hábil
    return services.ordenes_para_revisar(actor=request.auth, fecha=fecha)


@router.post("/admin/ordenes-del-dia/armar", response=schemas.ArmadoOrdenesOut)
def armar_ordenes_del_dia(request):
    # D-49 (P-26 provisorio): arma las que falten para el próximo día hábil
    return services.armar_ordenes_del_dia(actor=request.auth)


@router.put("/admin/ordenes-del-dia/{id_orden}", response=schemas.OrdenesRevisionOut)
def editar_orden_del_dia(request, id_orden: int, payload: schemas.EdicionOrdenIn):
    # D-49: cambio con motivo registrado, solo antes de que la Orden quede fija
    orden = services.editar_orden_del_dia(actor=request.auth, id_orden=id_orden, centros=payload.centros,
                                          motivo=payload.motivo)
    return services.ordenes_para_revisar(actor=request.auth, fecha=orden.fecha)


@router.post("/admin/ordenes-del-dia/{id_orden}/cerrar", response=schemas.OrdenesRevisionOut)
def cerrar_orden_del_dia(request, id_orden: int, payload: schemas.CierreOrdenIn):
    # D-53: cierre o cancelación por el Administrativo, con motivo registrado
    services.cerrar_orden_del_dia(actor=request.auth, id_orden=id_orden, motivo=payload.motivo)
    return services.ordenes_para_revisar(actor=request.auth)


@router.post("/admin/ordenes-del-dia/{id_orden}/reoptimizar", response=schemas.OrdenesRevisionOut)
def reoptimizar_orden_del_dia(request, id_orden: int):
    # D-49/D-51: reordena los centros actuales de la Orden según la API de optimización
    orden = services.reoptimizar_orden_del_dia(actor=request.auth, id_orden=id_orden)
    return services.ordenes_para_revisar(actor=request.auth, fecha=orden.fecha)


@router.get("/historial", response=list[schemas.RecorridoHistorialOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def historial_recorridos(request):
    # CT (P-54, D-53): Órdenes del día cerradas del Transportista, solo lectura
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


# ---------------------------------------------------------------- Facility (D-44, P-03 provisorio)
@router.post("/sample-sets/{id_lote}/en-viaje", response=schemas.SampleSetOut)
def marcar_en_viaje(request, id_lote: int):
    # E13, ESC-22; D-44: lo registra el Administrativo sin consultar a FedEx
    return services.marcar_lote_en_viaje(actor=request.auth, id_lote=id_lote)


@router.post("/sample-sets/{id_lote}/en-secuenciacion", response=schemas.SampleSetOut)
def marcar_en_secuenciacion(request, id_lote: int):
    # E14, ESC-23; D-44 (P-03 provisorio)
    return services.marcar_lote_en_secuenciacion(actor=request.auth, id_lote=id_lote)


@router.get("/sample-sets/{id_lote}/estudios", response=list[schemas.EstudioDeLoteOut])
def estudios_de_lote(request, id_lote: int):
    return services.estudios_de_lote(actor=request.auth, id_lote=id_lote)


@router.post("/estudios/{id_estudio}/datos-recibidos", response=schemas.EstudioDeLoteOut)
def registrar_datos_recibidos(request, id_estudio: int):
    # E15, ESC-24; D-44
    return services.registrar_datos_recibidos(actor=request.auth, id_estudio=id_estudio)


@router.post("/estudios/{id_estudio}/muestra-inutilizable", response=schemas.EstudioDeLoteOut)
def registrar_muestra_inutilizable(request, id_estudio: int):
    # ESC-50, V19; D-46 (P-17 provisorio)
    return services.registrar_muestra_inutilizable(actor=request.auth, id_estudio=id_estudio)


# ---------------------------------------------------------------- Scheduler (Polling FedEx)
@router.get("/scheduler/estado", response=schemas.SchedulerEstadoOut)
def estado_scheduler(request):
    """Estado del scheduler de Logística (polling FedEx, Ministerio, etc.)."""
    from logistica.scheduler import obtener_estado_scheduler
    return obtener_estado_scheduler()
