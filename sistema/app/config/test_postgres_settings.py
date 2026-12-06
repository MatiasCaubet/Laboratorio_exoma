"""Solo PostgreSQL desechable iniciado para esta verificación."""
from .test_settings import *  # noqa: F403
DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql", "NAME": "postgres",
    "USER": "exoma_test", "HOST": "127.0.0.1", "PORT": "55441",
    "TEST": {"NAME": "test_exoma_fase02"},
}}
