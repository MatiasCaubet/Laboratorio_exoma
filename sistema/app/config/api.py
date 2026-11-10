from ninja import NinjaAPI
from logistica.controller import router as logistica_router

api = NinjaAPI(title="Sistema core Exoma Clínico", version="1.0.0")

api.add_router("/logistica/", logistica_router)
