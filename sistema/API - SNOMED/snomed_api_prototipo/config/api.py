"""
API Ninja de terminología.
Solo creación del API y registro del router del controller.
"""
from ninja import NinjaAPI
from apps.terminologia.controller import router

api = NinjaAPI(title="API de terminología SNOMED CT", version="0.1.0")
api.add_router("", router)

