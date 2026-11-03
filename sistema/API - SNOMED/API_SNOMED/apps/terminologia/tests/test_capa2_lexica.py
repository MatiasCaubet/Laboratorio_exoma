"""Capa 2 (pg_trgm) sobre la mini-release: ejercita la función SQL buscar_lexica (0003)."""
import re
from pathlib import Path

import pytest
from django.conf import settings

from apps.terminologia.importacion import importar
from apps.terminologia.normalizacion import normalizar
from apps.terminologia.services import capa2_lexica

from .conftest import REFSET_EN, REFSET_ES, SINTOMA_A

pytestmark = pytest.mark.django_db


@pytest.fixture
def cargada(release_mini):
    importar(release_mini, REFSET_ES)


def buscar(texto, refset=REFSET_ES, limite=10):
    return capa2_lexica.buscar(normalizar(texto), refset, limite)


def test_error_de_tipeo_encuentra_el_sintoma(cargada):
    candidatos = buscar("fiebbre ñ")  # «Fiébre Ñ» con una letra de más
    assert [c.sctid for c in candidatos][:1] == [SINTOMA_A]
    assert candidatos[0].metodo == "lexica" and 0.35 <= candidatos[0].similitud < 1
    assert candidatos[0].termino_preferido == "Fiébre Ñ"


def test_por_debajo_del_umbral_no_devuelve_nada(cargada):
    assert buscar("zzzz qqqq") == []


def test_solo_descripciones_del_refset(cargada):
    # «fever» es preferida solo en el refset en inglés: con el castellano no aparece.
    assert SINTOMA_A not in {c.sctid for c in buscar("fevers")}
    assert buscar("fiebbre ñ", refset=REFSET_EN) == []


def test_descripcion_inactiva_no_coincide(cargada):
    assert SINTOMA_A not in {c.sctid for c in buscar("termino retirad")}


def test_umbrales_iguales_en_python_y_en_la_edge_function():
    # API-20: el mínimo y el corte léxicos se definen en settings y en orquestador.ts; deben coincidir.
    ts = (Path(settings.BASE_DIR) / "supabase/functions/terminologia/orquestador.ts").read_text(encoding="utf-8")
    constante = lambda nombre: float(re.search(rf"export const {nombre} = ([0-9.]+);", ts).group(1))
    assert constante("LEXICO_SIMILITUD_MIN") == settings.SNOMED_LEXICO_SIMILITUD_MIN == 0.35, "¿SNOMED_LEXICO_SIMILITUD_MIN definido en el .env? Debe coincidir con orquestador.ts"
    assert constante("LEXICO_CORTE") == settings.SNOMED_LEXICO_CORTE
