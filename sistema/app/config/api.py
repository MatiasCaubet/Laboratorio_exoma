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
from notificaciones.controller import router as notificaciones_router
from config.errores import PermisoDenegado, TransicionInvalida, ErrorDeDominio, ErrorDeIntegracion


logger = logging.getLogger("integraciones")

api = NinjaAPI(title="Sistema core Exoma Clínico", version="1.0.0")


@api.exception_handler(PermisoDenegado)
def permiso_denegado_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)


@api.exception_handler(TransicionInvalida)
def transicion_invalida_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)


@api.exception_handler(ErrorDeDominio)
def error_dominio_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)


@api.exception_handler(ErrorDeIntegracion)
def error_integracion_handler(request, exc):
    # Skill §7 y GenLab §5.2/§14.5: texto fijo por clase. El detalle del proveedor (code/message)
    # se incluye en la respuesta para depuración controlada, sin claves ni credenciales.
    logger.warning("Integración %s falló (HTTP proveedor %s): %s | detalle_proveedor=%s",
                   exc.servicio or "-", exc.http_status, exc, exc.detalle_proveedor)
    cuerpo = {"detail": exc.mensaje_publico}
    if exc.detalle_proveedor:
        cuerpo["detalle_proveedor"] = exc.detalle_proveedor
    return api.create_response(request, cuerpo, status=exc.status_code)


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
