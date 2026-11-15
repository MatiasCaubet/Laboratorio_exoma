from ninja import Router
from ninja.security import django_auth
router = Router(tags=["notificaciones"], auth=django_auth)
