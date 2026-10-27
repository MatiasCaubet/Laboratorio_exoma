"""
API Ninja de terminología.
Rutas delegadas al controller de la app terminologia.
"""
from ninja import NinjaAPI

api = NinjaAPI(title="API de terminología SNOMED CT", version="0.1.0")

# Registro del router del controller
from apps.terminologia.controller import router
api.add_router("", router)

