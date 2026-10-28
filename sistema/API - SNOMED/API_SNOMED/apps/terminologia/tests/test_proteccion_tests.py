"""La suite no debe poder correr contra Supabase (AGENTS.md, «Restricciones de tests»)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from config.proteccion_tests import es_base_remota

RAIZ = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://u:p@db.abcd.supabase.co:5432/postgres",
        "postgresql://u:p@aws-0-sa-east-1.pooler.supabase.com:5432/postgres",
        "postgresql://u:p@MI-POOLER.example:6543/x",
    ],
)
def test_detecta_base_remota(url):
    assert es_base_remota(url)


@pytest.mark.parametrize("url", ["postgresql://u:p@127.0.0.1:5433/snomed", "", None])
def test_base_local_no_es_remota(url):
    assert not es_base_remota(url)


def test_pytest_aborta_con_url_de_supabase():
    # Otro proceso de pytest, sin tests que correr: debe cortar en pytest_configure.
    entorno = {**os.environ, "DATABASE_URL": "postgresql://u:p@db.abcd.supabase.co:5432/postgres"}
    proceso = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "config"],
        cwd=RAIZ, env=entorno, capture_output=True, text=True, timeout=120,
    )
    assert proceso.returncode != 0
    assert "solo se pueden ejecutar contra una base de datos local" in proceso.stdout + proceso.stderr
