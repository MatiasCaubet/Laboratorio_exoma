import pytest
from django.db import connection

from apps.terminologia import curaduria, importacion
from apps.terminologia.importacion import (
    CRITERIO_APROBACION,
    CRITERIO_LISTA,
    CRITERIO_RECHAZO,
    ErrorDeImportacion,
    importar,
)
from apps.terminologia.models import (
    ClasificacionDeSintoma,
    Concepto,
    Descripcion,
    MiembroDeRefsetDeIdioma,
    RelacionEntreConceptos,
)

from .conftest import (
    AJENO_A_LA_CURADURIA,
    CARGADOS,
    CONCEPTOS,
    CURADOS,
    ESTADOS_ADMINISTRATIVOS,
    GRUPO,
    INACTIVO,
    LISTA_CERRADA,
    MANIFESTACION,
    CAPAZ,
    INCAPAZ,
    ASIMETRIA,
    CON_TRASTORNO_EN_TEXTO,
    NO_INFECCIOSA,
    NORMAL,
    PRESENTE,
    REFSET_ES,
    RELACIONES,
    SINTOMA_A,
    SINTOMA_B,
    SINTOMA_C,
    TEXTO_ENFERMEDAD,
    archivo,
    escribir_tsv,
)

pytestmark = pytest.mark.django_db


def conteos():
    return {
        "concepto": Concepto.objects.count(),
        "descripcion": Descripcion.objects.count(),
        "miembro": MiembroDeRefsetDeIdioma.objects.count(),
        "relacion": RelacionEntreConceptos.objects.count(),
        "clasificacion": ClasificacionDeSintoma.objects.count(),
    }


def consultar(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def test_solo_sintomas_lista_cerrada_y_auxiliares(release_mini):
    """Trastornos, hallazgos con medicamentos u organismos, administrativos, polijerarquía
    excluida, etiqueta FSN incorrecta, regla textual, inactivos y sin FSN quedan afuera."""
    resultado = importar(release_mini, REFSET_ES)

    excluidos = resultado.informe.excluidos
    assert set(Concepto.objects.values_list("sctid", flat=True)) == CARGADOS
    assert excluidos["64572001 enfermedad (trastorno)"] == 3  # enfermedad, trastorno y manifestación
    assert excluidos["atributo hacia sustancia, producto o medicamento"] == 1
    assert excluidos["atributo hacia organismo (infección, colonización o portador)"] == 1
    assert excluidos["atributo hacia trastorno (síntoma debido a o asociado con una enfermedad)"] == 1
    assert excluidos[f"{ESTADOS_ADMINISTRATIVOS} estados administrativos"] == 3
    assert excluidos["FSN sin etiqueta «(hallazgo)» en el refset"] == 2
    assert excluidos[
        "FSN que nombra enfermedad, trastorno, infección, organismo, fármaco, sustancia, síndrome, "
        "tumor, prueba o puntaje"
    ] == 2  # «temor a enfermedad x», «trastorno de la marcha x»
    assert excluidos[
        "FSN que describe un hallazgo normal o neutro, una capacidad conservada, el contexto o la muerte"
    ] == 3  # normal, capaz, presente
    assert excluidos["agrupador de navegación («hallazgo relacionado con…», «… - hallazgo»)"] == 1
    assert resultado.informe.lista_cerrada == 1


def test_regla_textual(release_mini):
    importar(release_mini, REFSET_ES)

    sctids = set(Concepto.objects.values_list("sctid", flat=True))
    assert TEXTO_ENFERMEDAD not in sctids  # «temor a enfermedad x»
    assert NO_INFECCIOSA in sctids  # «no infecciosa» no nombra una infección
    assert NORMAL not in sctids and CAPAZ not in sctids and PRESENTE not in sctids
    assert CON_TRASTORNO_EN_TEXTO not in sctids
    assert INCAPAZ in sctids and ASIMETRIA in sctids


def test_exclusion_puntual_conserva_descendientes(release_mini):
    importar(release_mini, REFSET_ES)

    sctids = set(Concepto.objects.values_list("sctid", flat=True))
    assert GRUPO not in sctids
    assert SINTOMA_C in sctids


def test_relacion_no_inferida_no_excluye(release_mini):
    """A tiene una relación «es un» adicional (no inferida) hacia estados administrativos."""
    importar(release_mini, REFSET_ES)

    assert Concepto.objects.filter(sctid=SINTOMA_A).exists()
    assert not RelacionEntreConceptos.objects.filter(sctid_relacion="2000271").exists()


def test_solo_relaciones_es_un_entre_cargados(release_mini):
    importar(release_mini, REFSET_ES)

    assert set(RelacionEntreConceptos.objects.values_list("sctid_relacion", flat=True)) == {
        "2000011", "2000021", "2000031", "2000261", "2000301", "2000331",
    }
    assert set(RelacionEntreConceptos.objects.values_list("concepto_tipo__sctid", flat=True)) == {"116680003"}
    assert RelacionEntreConceptos.objects.get(sctid_relacion="2000031").activa is False  # RN06


def test_refset_decide_descripciones_no_language_code(release_mini):
    importar(release_mini, REFSET_ES)

    assert not Descripcion.objects.filter(sctid_descripcion="3000031").exists()  # solo en inglés (RN08)
    assert not MiembroDeRefsetDeIdioma.objects.exclude(refset=REFSET_ES).exists()
    assert Descripcion.objects.get(sctid_descripcion="3000041").activa is False  # se conserva (RN06)


def test_criterio_de_cada_clasificacion(release_mini):
    resultado = importar(release_mini, REFSET_ES)

    assert resultado.aprobadas == len(CURADOS) + len(LISTA_CERRADA) and resultado.rechazadas == 0
    criterios = dict(
        ClasificacionDeSintoma.objects.filter(estado_de_habilitacion="aprobado").values_list(
            "concepto__sctid", "criterio_de_seleccion"
        )
    )
    assert criterios == {
        **{sctid: CRITERIO_APROBACION for sctid in CURADOS},
        MANIFESTACION: CRITERIO_LISTA,
    }


def test_sintomas_ofrecidos(release_mini):
    resultado = importar(release_mini, REFSET_ES)

    assert consultar("SELECT sctid, termino_preferido FROM sintomas_disponibles(%s) ORDER BY 1", [REFSET_ES]) == [
        (SINTOMA_A, "Fiébre Ñ"),
        (MANIFESTACION, "organomegalia x"),
        (SINTOMA_C, "aura x"),
        (NO_INFECCIOSA, "leucorrea no infecciosa"),
        (INCAPAZ, "incapaz de caminar"),
        (ASIMETRIA, "asimetría facial x"),
    ]
    assert resultado.advertencias == [(SINTOMA_B, "sin término preferido en el refset")]


def test_auxiliares_no_se_clasifican(release_mini):
    importar(release_mini, REFSET_ES)

    assert not ClasificacionDeSintoma.objects.exclude(concepto__sctid__in=CURADOS | LISTA_CERRADA).exists()


def test_termino_normalizado_tras_importar(release_mini):
    importar(release_mini, REFSET_ES)

    assert Descripcion.objects.get(sctid_descripcion="3000021").termino_normalizado == "fiebre ñ"


def test_segunda_carga_identica_no_escribe(release_mini):
    importar(release_mini, REFSET_ES)
    antes = conteos()

    resultado = importar(release_mini, REFSET_ES)

    assert conteos() == antes
    assert set(resultado.escritas.values()) == {0}
    assert resultado.aprobadas == 0 and resultado.rechazadas == 0


def test_sintoma_que_deja_de_cumplir_se_rechaza(release_mini):
    importar(release_mini, REFSET_ES)
    relaciones = [list(fila) for fila in RELACIONES]
    relaciones.append(["2000901", "20270131", "1", "900000000000207008", SINTOMA_B, ESTADOS_ADMINISTRATIVOS,
                       "0", "116680003", "900000000000011006", "900000000000451002"])
    escribir_tsv(archivo(release_mini, "Terminology/sct2_Relationship*"), relaciones)

    resultado = importar(release_mini, REFSET_ES)

    assert resultado.rechazadas == 1
    vigente = consultar(
        "SELECT cv.estado_de_habilitacion FROM clasificacion_vigente cv JOIN concepto c ON c.id = cv.id_concepto"
        " WHERE c.sctid = %s",
        [SINTOMA_B],
    )
    assert vigente == [("rechazado",)]
    assert ClasificacionDeSintoma.objects.filter(criterio_de_seleccion=CRITERIO_RECHAZO).count() == 1
    assert ClasificacionDeSintoma.objects.filter(concepto__sctid=SINTOMA_B).count() == 2  # RN11


def test_lista_cerrada_con_concepto_invalido(release_mini, monkeypatch):
    monkeypatch.setattr(curaduria, "MANIFESTACIONES_LISOSOMALES", {INACTIVO: ("inactivo", "prueba")})

    with pytest.raises(ErrorDeImportacion, match="CUR-02"):
        importar(release_mini, REFSET_ES)


def test_invariante_aborta_con_concepto_no_clasificado(release_mini):
    archivos = importacion.localizar_archivos(release_mini)
    seleccion, criterios, _ = importacion.seleccionar(archivos, REFSET_ES)
    seleccion.conceptos.append(next(fila for fila in CONCEPTOS if fila[0] == AJENO_A_LA_CURADURIA))

    with pytest.raises(ErrorDeImportacion, match="no son síntomas ni auxiliares"):
        importacion.cargar(seleccion, criterios, REFSET_ES)

    assert set(conteos().values()) == {0}


def test_falla_a_mitad_de_carga_no_cambia_nada(release_mini, monkeypatch):
    monkeypatch.setitem(importacion.UPSERT, "relacion", "SELECT * FROM tabla_que_no_existe")

    with pytest.raises(Exception):
        importar(release_mini, REFSET_ES)

    assert set(conteos().values()) == {0}


def test_encabezado_inesperado(release_mini):
    archivo(release_mini, "Terminology/sct2_Concept*").write_text("id\tactive\n", encoding="utf-8")

    with pytest.raises(ErrorDeImportacion, match="Encabezado inesperado"):
        importar(release_mini, REFSET_ES)


def test_falta_auxiliar(release_mini):
    escribir_tsv(
        archivo(release_mini, "Terminology/sct2_Concept*"),
        [fila for fila in CONCEPTOS if fila[0] != "116680003"],
    )

    with pytest.raises(ErrorDeImportacion, match="auxiliares"):
        importar(release_mini, REFSET_ES)
