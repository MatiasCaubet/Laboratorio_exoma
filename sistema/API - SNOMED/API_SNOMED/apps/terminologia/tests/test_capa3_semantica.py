"""Capa 3 de Python sobre la mini-release, con un codificador falso (sin descargar el modelo)."""
import numpy as np
import pytest

from apps.terminologia.importacion import importar
from apps.terminologia.models import ClasificacionDeSintoma, Concepto, Descripcion, TextoIndexado
from apps.terminologia.services import capa3_semantica

# SINTOMA_C y no SINTOMA_B: B no tiene término preferido, así que no es ofrecible (RN07).
from .conftest import INCAPAZ, REFSET_ES, SINTOMA_A, SINTOMA_C

pytestmark = pytest.mark.django_db
MODELO = "modelo-de-prueba"


class CodificadorFalso:
    """Devuelve siempre el mismo vector, el de la «consulta»."""

    def __init__(self, *valores):
        v = np.array(valores, dtype=np.float32)
        self.vector = v / np.linalg.norm(v)

    def encode(self, textos):
        return np.array([self.vector for _ in textos])


def guardar(sctid, texto, *valores, origen="snomed"):
    v = np.array(valores, dtype=np.float32)
    concepto = Concepto.objects.get(sctid=sctid)
    descripcion = Descripcion.objects.filter(concepto=concepto).first() if origen == "snomed" else None
    TextoIndexado.objects.create(concepto=concepto, descripcion=descripcion, texto=texto, origen=origen,
                                 modelo=MODELO, vector=(v / np.linalg.norm(v)).astype("<f4").tobytes())


@pytest.fixture
def indice(release_mini, settings):
    settings.SNOMED_MODELO_SEMANTICO = MODELO
    importar(release_mini, REFSET_ES)
    guardar(SINTOMA_A, "a1", 1, 0, 0)
    guardar(SINTOMA_A, "a2", 0.9, 0.1, 0)
    guardar(SINTOMA_C, "me cuesta c", 0, 1, 0, origen="coloquial")
    guardar(INCAPAZ, "incapaz", 0, 0, 1)
    capa3_semantica.olvidar_indice()
    yield
    capa3_semantica.olvidar_indice()


def buscar(*consulta, limite=10, umbral=None):
    return capa3_semantica.buscar("consulta", REFSET_ES, limite, CodificadorFalso(*consulta), umbral)


def test_orden_por_coseno_y_un_candidato_por_concepto(indice):
    r = buscar(1, 0.3, 0)
    assert [c.sctid for c in r] == [SINTOMA_A, SINTOMA_C, INCAPAZ]
    assert r[0].metodo == "semantica" and r[0].termino_coincidente == "a2"


def test_origen_coloquial(indice):
    r = buscar(0, 1, 0, limite=1)
    assert (r[0].sctid, r[0].origen, r[0].termino_coincidente) == (SINTOMA_C, "coloquial", "me cuesta c")


def test_umbral_y_limite(indice):
    assert [c.sctid for c in buscar(1, 0, 0, umbral=0.5)] == [SINTOMA_A]
    assert len(buscar(1, 0.3, 0, limite=2)) == 2


def test_rn01_rechazado_despues_de_cargar_no_sale(indice):
    buscar(1, 0, 0)  # carga el índice en memoria
    concepto = Concepto.objects.get(sctid=SINTOMA_A)
    ClasificacionDeSintoma.objects.create(concepto=concepto, estado_de_habilitacion="rechazado",
                                          criterio_de_seleccion="prueba",
                                          fecha_de_validacion="2099-01-01T00:00:00Z")
    assert SINTOMA_A not in {c.sctid for c in buscar(1, 0, 0)}


def test_sin_vectores_no_devuelve_nada(release_mini, settings):
    settings.SNOMED_MODELO_SEMANTICO = "otro-modelo"
    importar(release_mini, REFSET_ES)
    capa3_semantica.olvidar_indice()
    assert buscar(1, 0, 0) == []
