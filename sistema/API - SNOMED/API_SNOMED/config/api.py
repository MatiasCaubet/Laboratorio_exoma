"""
API Ninja de terminología.

Sin endpoints todavía: el contrato está pendiente (D-09) y la convención de módulos
(api.py o controller.py) se unifica con el core antes de escribirlos.
"""
from ninja import NinjaAPI

api = NinjaAPI(title="API de terminología SNOMED CT", version="0.1.0")
