"""CUR-05: subconjunto de trabajo (subconjunto.py) y su efecto en la importación."""
import csv

import pytest

from apps.terminologia import curaduria, subconjunto
from apps.terminologia.importacion import (
    CRITERIO_RECHAZO,
    CRITERIO_RECHAZO_SUBCONJUNTO,
    ErrorDeImportacion,
    importar,
)
from apps.terminologia.models import ClasificacionDeSintoma

from .conftest import (
    ASIMETRIA,
    CURADOS,
    INCAPAZ,
    LISTA_CERRADA,
    MANIFESTACION,
    REFSET_ES,
    SINTOMA_A,
    TRASTORNO,
)

TODOS = CURADOS | LISTA_CERRADA


# --- Selección (sin base de datos) -------------------------------------------------------------

@pytest.fixture
def sin_lista_cerrada(monkeypatch):
    """El grafo chico de estas pruebas no tiene el concepto CUR-02 de la mini-release."""
    monkeypatch.setattr(curaduria, "MANIFESTACIONES_LISOSOMALES", {})


def grafo_de(aristas):
    """Grafo «es un» de prueba a partir de pares (hijo, padre)."""
    grafo = curaduria.Grafo()
    for hijo, padre in aristas:
        grafo.hijos[padre].add(hijo)
    return grafo


RAIZ = curaduria.HALLAZGO_CLINICO
# general (2 descendientes) > medio (1) > hojas; hoja_profunda está a profundidad 3.
GRAFO = grafo_de([
    ("general", RAIZ), ("medio", "general"), ("hoja_profunda", "medio"),
    ("corto", RAIZ), ("largo", RAIZ), ("empate_b", RAIZ), ("empate_a", RAIZ),
])
SINTOMAS = {"general", "medio", "hoja_profunda", "corto", "largo", "empate_a", "empate_b"}
TERMINOS = {
    "general": "g", "medio": "m", "hoja_profunda": "h", "corto": "ab",
    "largo": "abcdef", "empate_a": "xyz", "empate_b": "xyz",
}


def test_ordena_por_generalidad_profundidad_largo_y_sctid(sin_lista_cerrada):
    orden = [subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, n) for n in range(1, 7)]
    # Cada elegido nuevo al ampliar el máximo muestra el orden del relleno.
    nuevos = [sorted(orden[0])] + [sorted(b - a) for a, b in zip(orden, orden[1:])]
    assert nuevos == [["general"], ["medio"], ["corto"], ["empate_a"], ["empate_b"], ["largo"]]


def test_seleccion_determinista(sin_lista_cerrada):
    assert len({frozenset(subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 4)) for _ in range(5)}) == 1


def test_sin_maximo_devuelve_todos(sin_lista_cerrada):
    assert subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 0) == SINTOMAS
    assert subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 100) == SINTOMAS


def test_obligatorios_entran_primero(monkeypatch, sin_lista_cerrada):
    monkeypatch.setattr(subconjunto, "SEMILLAS", {"largo": "abcdef"})
    assert subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 2) == {"largo", "general"}


def test_relleno_empieza_por_las_familias_de_los_obligatorios(monkeypatch, sin_lista_cerrada):
    # «medio» es semilla: su descendiente entra antes que «general», que tiene más descendientes.
    monkeypatch.setattr(subconjunto, "SEMILLAS", {"medio": "m"})
    assert subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 2) == {"medio", "hoja_profunda"}
    assert subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 3) == {"medio", "hoja_profunda", "general"}


def test_destinos_del_glosario_son_obligatorios(monkeypatch, tmp_path, sin_lista_cerrada):
    glosario = tmp_path / "coloquiales.tsv"
    glosario.write_text("expresion\tsctid\ntengo frío\thoja_profunda\n", encoding="utf-8")
    monkeypatch.setattr(subconjunto, "GLOSARIO", glosario)
    assert subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 1) == {"hoja_profunda"}


def test_semilla_no_ofrecible_aborta(monkeypatch, sin_lista_cerrada):
    monkeypatch.setattr(subconjunto, "SEMILLAS", {"no_existe": "x"})
    with pytest.raises(ValueError, match="no_existe"):
        subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 3)


def test_obligatorios_que_no_entran(monkeypatch, sin_lista_cerrada):
    monkeypatch.setattr(subconjunto, "SEMILLAS", {"corto": "ab", "largo": "abcdef"})
    with pytest.raises(ValueError, match="menor que los síntomas obligatorios"):
        subconjunto.elegir(GRAFO, SINTOMAS, TERMINOS, 1)


def test_semillas_reales_bien_formadas(monkeypatch):
    monkeypatch.undo()  # el fixture automático de conftest las reemplaza por {}
    assert len(subconjunto.SEMILLAS) >= 60
    assert all(sctid.isdigit() and not sctid.startswith("0") for sctid in subconjunto.SEMILLAS)


# --- Importación (base local) ------------------------------------------------------------------

def vigentes():
    filas = ClasificacionDeSintoma.objects.order_by("concepto__sctid", "fecha_de_registro")
    return {c.concepto.sctid: (c.estado_de_habilitacion, c.criterio_de_seleccion) for c in filas}


@pytest.mark.django_db
def test_importar_con_maximo_carga_solo_el_subconjunto(release_mini):
    resultado = importar(release_mini, REFSET_ES, maximo=3)

    # MANIFESTACION es obligatoria (CUR-02); A es el más general (B es su hijo); entre las hojas de
    # profundidad 1 con término de 18 letras gana el SCTID menor (INCAPAZ < ASIMETRIA).
    esperados = {MANIFESTACION, SINTOMA_A, INCAPAZ}
    aprobados = {s for s, (estado, _) in vigentes().items() if estado == "aprobado"}
    assert aprobados == esperados
    assert ASIMETRIA not in vigentes()
    assert resultado.informe.fuera_del_subconjunto == TODOS - esperados
    assert set(resultado.informe.sintomas_completos) == TODOS


@pytest.mark.django_db
def test_reducir_rechaza_con_criterio_propio_y_ampliar_reaprueba(release_mini):
    importar(release_mini, REFSET_ES)
    reducido = importar(release_mini, REFSET_ES, maximo=3)

    assert reducido.rechazadas_por_subconjunto == len(TODOS) - 3 and reducido.rechazadas == 0
    estados = vigentes()
    assert estados[ASIMETRIA] == ("rechazado", CRITERIO_RECHAZO_SUBCONJUNTO)
    assert not ClasificacionDeSintoma.objects.filter(criterio_de_seleccion=CRITERIO_RECHAZO).exists()

    ampliado = importar(release_mini, REFSET_ES, maximo=0)

    assert ampliado.aprobadas == len(TODOS) - 3
    assert {estado for estado, _ in vigentes().values()} == {"aprobado"}
    # RN11: nada se modifica ni se borra; ASIMETRIA tiene aprobación, rechazo y nueva aprobación.
    assert ClasificacionDeSintoma.objects.filter(concepto__sctid=ASIMETRIA).count() == 3


@pytest.mark.django_db
def test_exporta_conjunto_completo_y_subconjunto(release_mini, tmp_path):
    resultado = importar(release_mini, REFSET_ES, maximo=3, exportar_a=tmp_path / "data")

    completo, parcial = resultado.exportados
    assert completo.name == "sintomas_completos_release.tsv" and parcial.name == "subconjunto_release.tsv"
    with completo.open(encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo, delimiter="\t"))
    assert {f["sctid"] for f in filas} == TODOS
    assert {f["termino_preferido"] for f in filas if f["sctid"] == SINTOMA_A} == {"Fiébre Ñ"}
    with parcial.open(encoding="utf-8") as archivo:
        assert len(list(csv.DictReader(archivo, delimiter="\t"))) == 3


@pytest.mark.django_db
def test_semilla_que_no_es_sintoma_aborta_sin_cambiar_la_base(release_mini, monkeypatch):
    monkeypatch.setattr(subconjunto, "SEMILLAS", {TRASTORNO: "trastorno x"})

    with pytest.raises(ErrorDeImportacion, match=TRASTORNO):
        importar(release_mini, REFSET_ES, maximo=3)
    assert not ClasificacionDeSintoma.objects.exists()
