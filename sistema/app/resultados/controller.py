from ninja import Router
from ninja.security import django_auth
router = Router(tags=["resultados"], auth=django_auth)
