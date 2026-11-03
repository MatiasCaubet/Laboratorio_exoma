"""
API Ninja de terminología.
Rutas delegadas al controller de la app terminologia.
"""
from ninja import NinjaAPI
from ninja.errors import AuthenticationError

from apps.terminologia.controller import router

from .auth import ApiKeyAuth

api = NinjaAPI(title="API de terminología SNOMED CT", version="0.1.0", auth=ApiKeyAuth())


@api.exception_handler(AuthenticationError)
def no_autenticado(request, exc):
    return api.create_response(request, {"detalle": "API key ausente o inválida"}, status=401)


api.add_router("", router)