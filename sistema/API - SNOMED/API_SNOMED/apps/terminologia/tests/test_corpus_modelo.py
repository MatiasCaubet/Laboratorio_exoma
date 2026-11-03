"""Corpus del recorte del modelo (SEM-01, `exportar_corpus`): se lee de la release, sin la base."""
import csv

from django.core.management import call_command

from apps.terminologia import importacion
from apps.terminologia.semantica import corpus_del_modelo

from .conftest import (
    ASIMETRIA, INCAPAZ, MANIFESTACION, NO_INFECCIOSA, REFSET_ES, SINTOMA_A, SINTOMA_B, SINTOMA_C,
)


def test_corpus_del_conjunto_completo(release_mini):
    seleccion, criterios, _ = importacion.seleccionar(importacion.localizar_archivos(release_mini), REFSET_ES)

    filas = corpus_del_modelo(seleccion, criterios, REFSET_ES)

    # Sin FSN, sin inactivas, sin las del refset inglés; B no tiene preferido (no es ofrecible).
    assert {(sctid, termino) for sctid, _, termino, _ in filas} == {
        (SINTOMA_A, "Fiébre Ñ"), (SINTOMA_C, "aura x"), (NO_INFECCIOSA, "leucorrea no infecciosa"),
        (INCAPAZ, "incapaz de caminar"), (ASIMETRIA, "asimetría facial x"), (MANIFESTACION, "organomegalia x"),
    }
    assert SINTOMA_B not in {fila[0] for fila in filas}
    assert all(preferido for *_, preferido in filas)


def test_comando_escribe_el_tsv(release_mini, tmp_path):
    salida = tmp_path / "corpus.tsv"

    call_command("exportar_corpus", release=str(release_mini), refset=REFSET_ES, salida=str(salida))

    with salida.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo, delimiter="\t"))
    assert list(filas[0]) == ["sctid", "sctid_descripcion", "termino", "termino_preferido"]
    assert len(filas) == 6
