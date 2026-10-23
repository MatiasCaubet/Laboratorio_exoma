"""Pruebas unitarias de las reglas textuales de CUR-01 (sin base de datos)."""
from apps.terminologia import curaduria


def filtrar(fsn):
    return curaduria.filtrar_por_fsn(set(fsn), fsn, curaduria.Informe())


def test_simetria_excluye_y_asimetria_conserva():
    fsn = {"1": "pelvis simétrica (hallazgo)", "2": "asimetría facial (hallazgo)", "3": "tórax asimétrico (hallazgo)"}
    assert filtrar(fsn) == {"2", "3"}


def test_permeable_excluye_y_no_permeable_conserva():
    fsn = {
        "1": "vía aérea nasal permeable (hallazgo)",
        "2": "ano no permeable (hallazgo)",
        "3": "ano permeable (hallazgo)",  # «ano permeable» no es una negación
    }
    assert filtrar(fsn) == {"2"}


def test_signos_presentes_conservados():
    nistagmo = next(iter(curaduria.SIGNOS_PRESENTES_CONSERVADOS))
    fsn = {nistagmo: "nistagmo presente (hallazgo)", "2": "diente presente (hallazgo)"}
    assert filtrar(fsn) == {nistagmo}


def test_muerte_excluye_estado_y_conserva_pensamientos():
    fsn = {"1": "muerte - muerte súbita (hallazgo)", "2": "pensamientos sobre la muerte (hallazgo)"}
    assert filtrar(fsn) == {"2"}


def test_regla_textual_trastorno_y_organismos():
    fsn = {
        "1": "trastorno de la marcha (hallazgo)",
        "2": "gusanos en materia fecal (hallazgo)",
        "3": "Sociedad Estadounidense de Anestesistas - estado físico clase 1 (hallazgo)",
        "4": "dolor (hallazgo)",
    }
    assert filtrar(fsn) == {"4"}


def test_agrupador():
    fsn = {"1": "hallazgo relacionado con la marcha (hallazgo)", "2": "reflejo de deglución - hallazgo (hallazgo)", "3": "tos (hallazgo)"}
    assert filtrar(fsn) == {"3"}
