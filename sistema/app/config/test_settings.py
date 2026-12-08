"""Pruebas aisladas: jamás usar DATABASE_URL para construir la base de tests."""
import os

from .settings import *  # noqa: F403

# Pruebas aisladas de la red (CT, 2026-11-19): el .env local puede tener integraciones en modo http con
# credenciales reales. Se fuerza stub; los tests del cliente HTTP lo cambian con mock.patch.dict y MockTransport.
for _api in ("SNOMED", "CDSS", "APIGEN", "FAMILIOGRAMA", "VOUCHERS", "OBRAS_SOCIALES", "AVISOS", "CHATBOT",
             "RECORRIDOS", "FEDEX", "FERIADOS"):
    os.environ[f"INTEGRACION_{_api}_MODO"] = "stub"

os.environ["MERCADOPAGO_SANDBOX"] = "true"
# Sin token, Mercado Pago usa el stub aunque el .env local tenga credenciales (se cargan antes de los tests).
for _var in ("MERCADOPAGO_ACCESS_TOKEN", "MERCADOPAGO_PUBLIC_KEY", "MERCADOPAGO_WEBHOOK_SECRET"):
    os.environ[_var] = ""
os.environ["ARCA_MODO"] = "stub"

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
ALLOWED_HOSTS = ['testserver', 'localhost', '127.0.0.1']
SECRET_KEY = 'solo-pruebas-locales-no-produccion'
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# 2FA: intervalo reenvío 0 para tests (sin rate limit); feature flag OFF por defecto
SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN = 0
SEGUNDO_FACTOR_HABILITADO = False
