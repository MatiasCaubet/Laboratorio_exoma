"""Endpoints del módulo resultados (fase 11). El controller traduce HTTP ↔ Python; el servicio decide."""
from django.http import HttpResponse
from ninja import Query, Router
from ninja.pagination import PageNumberPagination, paginate
from ninja.security import django_auth

from . import schemas, services

router = Router(tags=["resultados"], auth=django_auth)
TAMANIO_PAGINA = 25      # CT: tamaño de página de bandeja e informados


@router.get("/bandeja", response=list[schemas.EstudioBandejaOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def bandeja(request):
    # V16, ESC-25: Pompe urgente primero (D-08, E19)
    return services.bandeja(actor=request.auth)


@router.get("/en-analisis", response=list[schemas.EstudioBandejaOut])
def estudios_en_analisis(request):
    return services.estudios_en_analisis(actor=request.auth)


@router.post("/estudios/{id_estudio}/tomar", response={200: schemas.EstudioBandejaOut})
def tomar_estudio(request, id_estudio: int):
    # S06 I1, E15 I1
    services.tomar(actor=request.auth, id_estudio=id_estudio)
    return next(e for e in services.estudios_en_analisis(actor=request.auth) if e.id_estudio == id_estudio)


@router.get("/estudios/{id_estudio}", response=schemas.DetalleEstudioOut)
def detalle_estudio(request, id_estudio: int):
    datos = services.detalle_estudio(actor=request.auth, id_estudio=id_estudio)
    estudio = datos["estudio"]
    return {
        "id_estudio": estudio.id_estudio, "estado": estudio.estado,
        "paciente": estudio.id_paciente.id_usuario.nombre_completo,
        "medico_tratante": estudio.id_usuario.nombre_completo,
        "patologias": [i.id_patologia.nombre for i in estudio.investiga_set.all()],
        "solicita_hallazgos_secundarios": estudio.solicita_hallazgos_secundarios,
        "fecha_recepcion_datos_crudos": estudio.fecha_recepcion_datos_crudos,
        "tiene_datos_crudos": bool(estudio.archivo_datos_crudos),
        "genes": datos["genes"], "variantes": datos["variantes"],
    }


@router.get("/estudios/{id_estudio}/datos-crudos")
def descargar_datos_crudos(request, id_estudio: int):
    # S06 I4; formato y retención pendientes (zona 19)
    contenido = services.obtener_datos_crudos(actor=request.auth, id_estudio=id_estudio)
    respuesta = HttpResponse(contenido, content_type="text/plain; charset=ascii")
    respuesta["Content-Disposition"] = f'attachment; filename="datos-crudos-EST-{id_estudio:04d}.actg"'
    return respuesta


@router.get("/estudios/{id_estudio}/genes/{gen}/variantes", response=schemas.VariantesDisponiblesOut)
def variantes_disponibles(request, id_estudio: int, gen: str,
                          limite: int = Query(20, ge=1, le=50), desplazamiento: int = Query(0, ge=0)):
    # S12 I5, V17 pasos 1–3
    return services.variantes_disponibles(actor=request.auth, id_estudio=id_estudio, gen=gen,
                                          limite=limite, desplazamiento=desplazamiento)


@router.post("/estudios/{id_estudio}/variantes", response={201: schemas.VarianteRegistradaOut})
def registrar_variante(request, id_estudio: int, payload: schemas.RegistrarVarianteIn):
    # V17 pasos 4–5, S06 I11; clasificación ausente P-35
    registro = services.registrar_variante_informada(
        actor=request.auth, id_estudio=id_estudio, gen=payload.gen, identificador=payload.identificador)
    return 201, registro


@router.post("/estudios/{id_estudio}/informe", response={201: schemas.InformeOut})
def emitir_informe(request, id_estudio: int, payload: schemas.EmitirInformeIn):
    # S06 I13, O38, O39, V18, ESC-26/27; avisos P-36
    return 201, services.emitir_informe(actor=request.auth, id_estudio=id_estudio, resultado=payload.resultado)


@router.get("/informados", response=list[schemas.InformadoOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def informados(request, filtros: Query[schemas.FiltrosInformados]):
    return services.informados(actor=request.auth, id_estudio=filtros.estudio, patologia=filtros.patologia,
                               desde=filtros.desde, hasta=filtros.hasta)


@router.get("/historial", response=list[schemas.HistorialOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def historial(request):
    # ESC-28/29, D-26; paginado como bandeja e informados (más reciente primero).
    return services.historial(actor=request.auth)


@router.get("/historial/{id_estudio}", response=schemas.HistorialOut)
def historial_detalle(request, id_estudio: int):
    # ESC-28/29, D-26; detalle de un estudio del historial (sin paginar).
    return services.historial_detalle(actor=request.auth, id_estudio=id_estudio)


@router.get("/estudios/{id_estudio}/informe.pdf")
def descargar_informe(request, id_estudio: int):
    # ESC-28, ESC-62 (Tutor P-29 pendiente), D-26
    contenido, _ = services.obtener_informe_pdf(actor=request.auth, id_estudio=id_estudio)
    respuesta = HttpResponse(contenido, content_type="application/pdf")
    respuesta["Content-Disposition"] = f'attachment; filename="informe-EST-{id_estudio:04d}.pdf"'
    return respuesta
