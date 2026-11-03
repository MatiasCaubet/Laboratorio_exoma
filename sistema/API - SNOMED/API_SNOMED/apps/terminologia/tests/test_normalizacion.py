import pytest
from django.db import connection

from apps.terminologia.models import Concepto, Descripcion
from apps.terminologia.normalizacion import normalizar

CASOS = [
    "Fiébre",
    "FIÉBRE",
    "Ñandú",
    "pingüino",
    "ÜÍÓÁÚ",
    "àèìòù âêîôû",
    "dolor  abdominal",
    "post-operatorio",
    "síndrome (trastorno)",
    "  espacios  ",
]


@pytest.mark.parametrize("texto", CASOS)
def test_python_igual_a_la_base(db, texto):
    """normalizar() y la columna generada deben coincidir (una sola normalización)."""
    concepto = Concepto.objects.create(
        sctid="386661006",
        fecha_efectiva="2002-01-31",
        activo=True,
        modulo="900000000000207008",
        estado_de_definicion="900000000000074008",
    )
    descripcion = Descripcion.objects.create(
        sctid_descripcion="2234567012",
        concepto=concepto,
        fecha_efectiva="2010-01-31",
        activa=True,
        modulo="450829007",
        codigo_de_idioma="es",
        tipo="900000000000013009",
        termino=texto,
        sensibilidad_a_mayusculas="900000000000448009",
    )
    descripcion.refresh_from_db()
    assert descripcion.termino_normalizado == normalizar(texto)


def test_conserva_enie_y_no_toca_puntuacion():
    assert normalizar("Ñandú") == "ñandu"
    assert normalizar("post-operatorio") == "post-operatorio"
    assert normalizar("dolor  abdominal") == "dolor  abdominal"


def test_no_texto():
    assert normalizar(None) == ""


def test_base_sin_locale_igual_normaliza(db):
    """Sin collation explícita, lower() depende del locale de la base (con C no baja 'É')."""
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT translate(lower(%s COLLATE "und-x-icu"), 'áàâäéèêëíìîïóòôöúùûü', 'aaaaeeeeiiiioooouuuu')""",
            ["FIÉBRE"],
        )
        assert cursor.fetchone()[0] == "fiebre"
