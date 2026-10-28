"""
Configuración de la API de terminología SNOMED CT (Edición Argentina).

La base es PostgreSQL (local en desarrollo, Supabase después): el modelo V5 usa columnas
generadas, triggers y funciones de PostgreSQL, por eso no hay alternativa SQLite.
"""
import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-insegura-cambiar")

DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "apps.terminologia",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = None

if not os.environ.get("DATABASE_URL"):
    raise ImproperlyConfigured(
        "Falta DATABASE_URL (ver .env.example). El modelo V5 requiere PostgreSQL."
    )

DATABASES = {
    "default": dj_database_url.config(env="DATABASE_URL", conn_max_age=0),
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [],
        },
    },
]

STATIC_URL = '/static/'

LANGUAGE_CODE = "es-ar"

TIME_ZONE = "America/Argentina/Buenos_Aires"

USE_I18N = True

USE_TZ = True

# Terminología
# Carpeta raíz del paquete RF2 (la que contiene Snapshot/). No se versiona.
SNOMED_RELEASE_PATH = os.environ.get("SNOMED_RELEASE_PATH", "")

# Refset de idioma que decide términos preferidos y aceptables (RN07, RN08).
# 450828004 (castellano para América Latina): decisión API-08, único refset castellano
# declarado en release_package_information.json.
SNOMED_REFSET_IDIOMA = os.environ.get("SNOMED_REFSET_IDIOMA", "450828004")
SNOMED_PUBLICACION = os.environ.get("SNOMED_PUBLICACION") or None

# CUR-05: máximo de síntomas del subconjunto de trabajo (0 = conjunto completo).
SNOMED_SINTOMAS_MAX = int(os.environ.get("SNOMED_SINTOMAS_MAX", "1500"))
# Carpeta (no versionada) donde la importación exporta el conjunto completo y el subconjunto.
SNOMED_EXPORTACION_PATH = os.environ.get("SNOMED_EXPORTACION_PATH", str(BASE_DIR / "data"))

# Capa semántica (SEM-01): nombre de los vectores (la Edge Function usa el mismo) y carpeta local
# del modelo recortado, que no se versiona.
SNOMED_MODELO_SEMANTICO = os.environ.get("SNOMED_MODELO_SEMANTICO", "e5-small-es-q8-v1")
# q8: fp16 (69 MB) no entra en una Edge Function de Supabase (SEM-01, medición del 2026-10-28).
SNOMED_MODELO_ONNX = os.environ.get("SNOMED_MODELO_ONNX", "onnx/model_quantized.onnx")
SNOMED_MODELO_DIR = os.environ.get("SNOMED_MODELO_DIR", str(BASE_DIR / "data" / "modelo_recortado"))

# Umbrales de búsqueda
SNOMED_LEXICO_SIMILITUD_MIN = float(os.environ.get("SNOMED_LEXICO_SIMILITUD_MIN", "0.50"))
SNOMED_LEXICO_CORTE = float(os.environ.get("SNOMED_LEXICO_CORTE", "0.80"))
SNOMED_SEMANTICA_SIMILITUD_MIN = os.environ.get("SNOMED_SEMANTICA_SIMILITUD_MIN")
if SNOMED_SEMANTICA_SIMILITUD_MIN is not None:
    SNOMED_SEMANTICA_SIMILITUD_MIN = float(SNOMED_SEMANTICA_SIMILITUD_MIN)

def _leer_api_keys(raw: str) -> dict[str, str]:
    claves = {}
    for par in raw.split(","):
        par = par.strip()
        if not par:
            continue
        nombre, sep, clave = par.partition(":")
        if not sep or not nombre.strip() or not clave.strip():
            raise ImproperlyConfigured("SNOMED_API_KEYS debe tener el formato nombre:clave,nombre:clave")
        claves[nombre.strip()] = clave.strip()
    return claves

# Claves de acceso por grupo consumidor (header X-API-Key). Sin claves: se rechaza todo.
SNOMED_API_KEYS = _leer_api_keys(os.environ.get("SNOMED_API_KEYS", ""))