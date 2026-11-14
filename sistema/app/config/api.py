from ninja import NinjaAPI
from usuarios.controller import router as usuarios_router
from pacientes.controller import router as pacientes_router
from estudios.controller import router as estudios_router
from gestion_economica.controller import router as gestion_economica_router
from extracciones.controller import router as extracciones_router
from logistica.controller import router as logistica_router
from resultados.controller import router as resultados_router
from notificaciones.controller import router as notificaciones_router
from config.errores import PermisoDenegado, TransicionInvalida, ErrorDeDominio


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


api.add_router("/usuarios/", usuarios_router)
api.add_router("/pacientes/", pacientes_router)
api.add_router("/estudios/", estudios_router)
api.add_router("/gestion-economica/", gestion_economica_router)
api.add_router("/extracciones/", extracciones_router)
api.add_router("/logistica/", logistica_router)
api.add_router("/resultados/", resultados_router)
api.add_router("/notificaciones/", notificaciones_router)
