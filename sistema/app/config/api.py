import logging

from ninja import NinjaAPI
from usuarios.controller import router as usuarios_router
from pacientes.controller import router as pacientes_router
from estudios.controller import router as estudios_router, sintomas_router
from gestion_economica.controller import router as gestion_economica_router
from gestion_economica.controller import webhook_router as gestion_economica_webhook_router
from extracciones.controller import router as extracciones_router
from logistica.controller import router as logistica_router
from resultados.controller import router as resultados_router
from notificaciones.controller import router as notificaciones_router, chatbot_router
from metricas.controller import router as metricas_router
from simulaciones.controller import router as simulaciones_router
from config.errores import PermisoDenegado, TransicionInvalida, ErrorDeDominio, ErrorDeIntegracion


logger = logging.getLogger("integraciones")

api = NinjaAPI(title="GenomIT · Sistema core Exoma Clínico", version="1.0.0")


@api.exception_handler(PermisoDenegado)
def permiso_denegado_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)


@api.exception_handler(TransicionInvalida)
def transicion_invalida_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)


@api.exception_handler(ErrorDeDominio)
def error_dominio_handler(request, exc):
    cuerpo = {"detail": str(exc)}
    # DatosInvalidos por campo: `errores` mapea el campo del payload a su mensaje; `detail` se conserva en texto
    # para los consumidores que solo muestran el mensaje general.
    if getattr(exc, "campos", None):
        cuerpo["errores"] = exc.campos
    return api.create_response(request, cuerpo, status=exc.status_code)


@api.exception_handler(ErrorDeIntegracion)
def error_integracion_handler(request, exc):
    # Skill §7 y GenLab §5.2/§14.5: texto fijo por clase. El detalle del proveedor (code/message) queda solo en
    # el log; no se devuelve al cliente (config/errores.py). Los errores de negocio de una API que el usuario debe
    # ver (p. ej. cupones 400/403/404/409) se traducen a errores de dominio en su cliente y llegan como `detail`.
    logger.warning("Integración %s falló (HTTP proveedor %s): %s | detalle_proveedor=%s",
                   exc.servicio or "-", exc.http_status, exc, exc.detalle_proveedor)
    return api.create_response(request, {"detail": exc.mensaje_publico}, status=exc.status_code)


api.add_router("/usuarios/", usuarios_router)
api.add_router("/pacientes/", pacientes_router)
api.add_router("/estudios/", estudios_router)
api.add_router("/gestion-economica/", gestion_economica_router)
api.add_router("/gestion-economica/", gestion_economica_webhook_router)
api.add_router("/extracciones/", extracciones_router)
api.add_router("/logistica/", logistica_router)
api.add_router("/resultados/", resultados_router)
api.add_router("/notificaciones/", notificaciones_router)
api.add_router("/sintomas/", sintomas_router)
api.add_router("/chatbot/", chatbot_router)
api.add_router("/metricas/", metricas_router)
api.add_router("/simulaciones/", simulaciones_router)
