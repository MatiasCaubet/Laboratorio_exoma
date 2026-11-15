from ninja import Router
from ninja.security import django_auth
router = Router(tags=["extracciones"], auth=django_auth)
