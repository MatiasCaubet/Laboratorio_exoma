from ninja import Router
from ninja.security import django_auth
from . import schemas, services

router = Router(tags=["pacientes"], auth=django_auth)
