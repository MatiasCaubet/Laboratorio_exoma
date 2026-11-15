from ninja import Router
from ninja.security import django_auth
from . import schemas, services

router = Router(tags=["gestion_economica"], auth=django_auth)
