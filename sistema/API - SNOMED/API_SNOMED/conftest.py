"""
Protección de toda la suite: si DATABASE_URL apunta a Supabase, pytest se detiene antes de crear
la base de prueba. Está en la raíz para que cubra cualquier app.
"""
import os

import pytest

from config.proteccion_tests import MENSAJE, es_base_remota


def pytest_configure(config):
    from django.conf import settings

    settings.DATABASES  # importa config.settings, que carga .env en el entorno
    if es_base_remota(os.environ.get("DATABASE_URL", "")):
        pytest.exit(MENSAJE, returncode=1)
