"""Endpoints de la bandeja del Administrativo y de los Avisos internos (fase 12). Solo lectura."""
from ninja import Router
from ninja.pagination import PageNumberPagination, paginate
from ninja.security import django_auth

from . import schemas, services

router = Router(tags=["notificaciones"], auth=django_auth)
# Chatbot de pacientes (fase 12 §3.6, ESC-34), montado en /api/chatbot/: el token nunca llega al frontend.
chatbot_router = Router(tags=["chatbot"], auth=django_auth)
TAMANIO_PAGINA = 25     # CT


@router.get("/bandeja", response=list[schemas.GrupoBandejaOut])
def bandeja(request):
    # D-17, O47 I1/I3, ESC-70 ep. 1–2; catálogo de grupos: criterio provisorio de P-23
    return services.resumen_bandeja(actor=request.auth)


@router.get("/bandeja/{grupo}", response=list[schemas.ElementoBandejaOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def bandeja_grupo(request, grupo: str):
    # O47 I2, ESC-70 ep. 3–4; grupo desconocido → 404
    return services.elementos_bandeja(actor=request.auth, grupo=grupo)


@router.get("/mis-avisos", response=list[schemas.AvisoOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def mis_avisos(request):
    # ESC-48, O41 I3 (Deseable); contenido: P-12
    return services.mis_avisos(actor=request.auth)


@chatbot_router.post("/", response=schemas.RespuestaChatbotOut)
def consultar_chatbot(request, payload: schemas.ConsultaChatbotIn):
    # ESC-34 ep. 1–4; S20 I1; S01 I15
    return services.consultar_chatbot(actor=request.auth, mensaje=payload.mensaje,
                                      conversacion_id=payload.conversacion_id)
