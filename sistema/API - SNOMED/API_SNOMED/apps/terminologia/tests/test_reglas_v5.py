"""
Porta `snomed_v5_pruebas.sql` (escenario válido y 17 casos inválidos) sobre las migraciones.

Las FK de Django son DEFERRABLE INITIALLY DEFERRED: se verifican al confirmar. Como cada test
corre dentro de una transacción que se revierte, `debe_fallar` fuerza la verificación con
SET CONSTRAINTS ALL IMMEDIATE.
"""
import pytest
from django.db import DatabaseError, connection, transaction

pytestmark = pytest.mark.django_db

REFSET = "450828004"

DATOS_VALIDOS = """
INSERT INTO concepto (sctid, fecha_efectiva, activo, modulo, estado_de_definicion) VALUES
 ('386661006','2002-01-31',true,'900000000000207008','900000000000074008'),
 ('116680003','2002-01-31',true,'900000000000012004','900000000000074008'),
 ('404684003','2002-01-31',true,'900000000000207008','900000000000074008'),
 ('22253000', '2002-01-31',true,'900000000000207008','900000000000074008');
INSERT INTO descripcion (sctid_descripcion, id_concepto, fecha_efectiva, activa, modulo, codigo_de_idioma, tipo, termino, sensibilidad_a_mayusculas) VALUES
 ('1234567011',(SELECT id FROM concepto WHERE sctid='386661006'),'2010-01-31',true,'450829007','es','900000000000003001','fiebre (hallazgo)','900000000000448009'),
 ('2234567012',(SELECT id FROM concepto WHERE sctid='386661006'),'2010-01-31',true,'450829007','es','900000000000013009','Fiébre','900000000000448009'),
 ('3234567013',(SELECT id FROM concepto WHERE sctid='386661006'),'2010-01-31',true,'450829007','es','900000000000013009','pirexia','900000000000448009'),
 ('4234567014',(SELECT id FROM concepto WHERE sctid='22253000'), '2010-01-31',true,'450829007','es','900000000000013009','dolor','900000000000448009');
INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo, refset, aceptabilidad) VALUES
 ('11111111-1111-1111-1111-111111111111',(SELECT id FROM descripcion WHERE sctid_descripcion='2234567012'),'2010-01-31',true,'450829007','450828004','900000000000548007'),
 ('22222222-2222-2222-2222-222222222222',(SELECT id FROM descripcion WHERE sctid_descripcion='3234567013'),'2010-01-31',true,'450829007','450828004','900000000000549004'),
 ('33333333-3333-3333-3333-333333333333',(SELECT id FROM descripcion WHERE sctid_descripcion='4234567014'),'2010-01-31',true,'450829007','450828004','900000000000549004');
INSERT INTO relacion_entre_conceptos (sctid_relacion, id_concepto_origen, id_concepto_destino, id_concepto_tipo, fecha_efectiva, activa, modulo, grupo_de_relacion, tipo_de_caracteristica, modificador)
VALUES ('5234567025',(SELECT id FROM concepto WHERE sctid='386661006'),(SELECT id FROM concepto WHERE sctid='404684003'),(SELECT id FROM concepto WHERE sctid='116680003'),'2002-01-31',true,'900000000000207008',0,'900000000000011006','900000000000451002');
INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, fecha_de_registro) VALUES
 ((SELECT id FROM concepto WHERE sctid='386661006'),'Hallazgo informado por el paciente + revisión clínica','2026-10-01'),
 ((SELECT id FROM concepto WHERE sctid='22253000'), 'Hallazgo informado por el paciente + revisión clínica','2026-10-01');
UPDATE clasificacion_de_sintoma SET estado_de_habilitacion='aprobado', fecha_de_validacion='2026-10-02';
"""

FIEBRE = "(SELECT id FROM concepto WHERE sctid='386661006')"


def consultar(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def ejecutar(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)


def debe_fallar(sql):
    with pytest.raises(DatabaseError):
        with transaction.atomic():
            ejecutar(sql)
            ejecutar("SET CONSTRAINTS ALL IMMEDIATE")


@pytest.fixture
def datos():
    ejecutar(DATOS_VALIDOS)


# ----- Escenario válido -----

def test_termino_normalizado(datos):
    filas = dict(consultar("SELECT termino, termino_normalizado FROM descripcion WHERE NOT es_fsn"))
    assert filas["Fiébre"] == "fiebre"


def test_sintomas_disponibles_y_advertencias(datos):
    assert consultar("SELECT sctid, termino_preferido FROM sintomas_disponibles(%s)", [REFSET]) == [
        ("386661006", "Fiébre")
    ]
    assert consultar("SELECT sctid, motivo FROM advertencias_sintomas(%s)", [REFSET]) == [
        ("22253000", "sin término preferido en el refset")
    ]


def test_pendiente_nueva_no_cambia_vigente_y_rechazo_si(datos):
    ejecutar(
        f"INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, fecha_de_registro)"
        f" VALUES ({FIEBRE},'Revisión 2027','2027-01-10')"
    )
    vigente = f"SELECT estado_de_habilitacion FROM clasificacion_vigente WHERE id_concepto={FIEBRE}"
    assert consultar(vigente) == [("aprobado",)]

    ejecutar(
        "UPDATE clasificacion_de_sintoma SET estado_de_habilitacion='rechazado',"
        " fecha_de_validacion='2027-01-11' WHERE fecha_de_registro='2027-01-10'"
    )
    assert consultar(vigente) == [("rechazado",)]
    assert consultar("SELECT sctid FROM sintomas_disponibles(%s)", [REFSET]) == []
    assert consultar(f"SELECT count(*) FROM clasificacion_de_sintoma WHERE id_concepto={FIEBRE}") == [(2,)]


def test_upsert_publicacion_nueva(datos):
    ejecutar(
        f"""INSERT INTO descripcion (sctid_descripcion, id_concepto, fecha_efectiva, activa, modulo,
               codigo_de_idioma, tipo, termino, sensibilidad_a_mayusculas)
        VALUES ('2234567012',{FIEBRE},'2027-01-31',true,'450829007','es','900000000000013009','fiebre','900000000000448009')
        ON CONFLICT (sctid_descripcion) DO UPDATE SET fecha_efectiva=EXCLUDED.fecha_efectiva,
            activa=EXCLUDED.activa, modulo=EXCLUDED.modulo, termino=EXCLUDED.termino,
            sensibilidad_a_mayusculas=EXCLUDED.sensibilidad_a_mayusculas"""
    )
    assert consultar("SELECT count(*) FROM descripcion") == [(4,)]
    ejecutar("UPDATE concepto SET activo=false, fecha_efectiva='2027-01-31' WHERE sctid='22253000'")
    assert consultar("SELECT sctid, motivo FROM advertencias_sintomas(%s)", [REFSET]) == [
        ("22253000", "concepto inactivo")
    ]


# ----- Casos que deben fallar (17) -----

CASOS_INVALIDOS = {
    "SCTID de concepto duplicado": "INSERT INTO concepto (sctid, fecha_efectiva, activo, modulo, estado_de_definicion) VALUES ('386661006','2002-01-31',true,'900000000000207008','900000000000074008')",
    "SCTID con formato inválido": "INSERT INTO concepto (sctid, fecha_efectiva, activo, modulo, estado_de_definicion) VALUES ('0123456','2002-01-31',true,'900000000000207008','900000000000074008')",
    "Descripción de un concepto inexistente": "INSERT INTO descripcion (sctid_descripcion, id_concepto, fecha_efectiva, activa, modulo, codigo_de_idioma, tipo, termino, sensibilidad_a_mayusculas) VALUES ('9234567019',999999,'2010-01-31',true,'450829007','es','900000000000013009','x','900000000000448009')",
    "Miembro de una descripción inexistente": "INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo, refset, aceptabilidad) VALUES (gen_random_uuid(), 999999,'2010-01-31',true,'450829007','450828004','900000000000548007')",
    "Aceptabilidad inválida": "INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo, refset, aceptabilidad) SELECT gen_random_uuid(), id,'2010-01-31',true,'450829007','450828004','900000000000003001' FROM descripcion LIMIT 1",
    "Cambiar typeId (inmutable)": "UPDATE descripcion SET tipo='900000000000003001' WHERE sctid_descripcion='2234567012'",
    "Cambiar conceptId (inmutable)": "UPDATE descripcion SET id_concepto=(SELECT id FROM concepto WHERE sctid='22253000') WHERE sctid_descripcion='2234567012'",
    "Cambiar refsetId (inmutable)": "UPDATE miembro_de_refset_de_idioma SET refset='999999999999'",
    "Cambiar destinationId (inmutable)": "UPDATE relacion_entre_conceptos SET id_concepto_destino=id_concepto_origen",
    "Cambiar el SCTID de un concepto": "UPDATE concepto SET sctid='123456789' WHERE sctid='386661006'",
    "Borrar un concepto referenciado": "DELETE FROM concepto WHERE sctid='116680003'",
    "Pendiente con fecha de validación": f"INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, fecha_de_validacion) VALUES ({FIEBRE},'x',now())",
    "Aprobada sin fecha de validación": f"INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, estado_de_habilitacion) VALUES ({FIEBRE},'x','aprobado')",
    "Estado de habilitación inválido": f"INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, estado_de_habilitacion) VALUES ({FIEBRE},'x','dudoso')",
    "Dos validaciones del mismo concepto en el mismo instante": f"INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, estado_de_habilitacion, fecha_de_registro, fecha_de_validacion) VALUES ({FIEBRE},'x','aprobado','2026-09-05','2026-10-02')",
    "Modificar una clasificación validada": "UPDATE clasificacion_de_sintoma SET criterio_de_seleccion='otro' WHERE estado_de_habilitacion='aprobado'",
    "Eliminar clasificaciones": "DELETE FROM clasificacion_de_sintoma",
}


def test_son_diecisiete_casos():
    assert len(CASOS_INVALIDOS) == 17


@pytest.mark.parametrize("sql", CASOS_INVALIDOS.values(), ids=CASOS_INVALIDOS.keys())
def test_caso_invalido(datos, sql):
    debe_fallar(sql)


# ----- Seguridad (Supabase) -----

def test_vista_respeta_rls():
    """Sin security_invoker, PostgREST expondría la vista aunque la tabla tenga RLS."""
    assert consultar("SELECT reloptions FROM pg_class WHERE relname = 'clasificacion_vigente'") == [
        (["security_invoker=true"],)
    ]


def test_tablas_con_rls():
    filas = consultar(
        "SELECT relname, relrowsecurity FROM pg_class WHERE relname = ANY(%s) ORDER BY relname",
        [["concepto", "descripcion", "miembro_de_refset_de_idioma", "relacion_entre_conceptos", "clasificacion_de_sintoma"]],
    )
    assert len(filas) == 5 and all(rls for _, rls in filas)


# ----- Casos ambiguos (RN13) -----

def test_mismo_termino_normalizado_en_conceptos_distintos(datos):
    """Dos conceptos con el mismo término normalizado se cargan y se ofrecen sin fusionarse.

    9999991 es un SCTID ficticio: no se sugiere ninguna equivalencia clínica real.
    """
    ejecutar(
        """
        INSERT INTO concepto (sctid, fecha_efectiva, activo, modulo, estado_de_definicion)
        VALUES ('9999991','2002-01-31',true,'900000000000207008','900000000000074008');
        INSERT INTO descripcion (sctid_descripcion, id_concepto, fecha_efectiva, activa, modulo, codigo_de_idioma, tipo, termino, sensibilidad_a_mayusculas)
        VALUES ('6234567016',(SELECT id FROM concepto WHERE sctid='9999991'),'2010-01-31',true,'450829007','es','900000000000013009','fiebre','900000000000448009');
        INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo, refset, aceptabilidad)
        VALUES ('44444444-4444-4444-4444-444444444444',(SELECT id FROM descripcion WHERE sctid_descripcion='6234567016'),'2010-01-31',true,'450829007','450828004','900000000000548007');
        INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, fecha_de_registro)
        VALUES ((SELECT id FROM concepto WHERE sctid='9999991'),'prueba','2026-10-01');
        UPDATE clasificacion_de_sintoma SET estado_de_habilitacion='aprobado', fecha_de_validacion='2026-10-03'
         WHERE estado_de_habilitacion='pendiente';
        """
    )
    assert consultar(
        "SELECT count(DISTINCT id_concepto) FROM descripcion WHERE termino_normalizado = 'fiebre'"
    ) == [(2,)]
    assert sorted(consultar("SELECT sctid FROM sintomas_disponibles(%s)", [REFSET])) == [
        ("386661006",),
        ("9999991",),
    ]


def test_preferido_en_dos_modulos_no_duplica(datos):
    """Una descripción puede tener miembros activos de dos módulos en el mismo refset."""
    ejecutar(
        """INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo, refset, aceptabilidad)
        VALUES ('55555555-5555-5555-5555-555555555555',(SELECT id FROM descripcion WHERE sctid_descripcion='2234567012'),
                '2026-08-20',true,'11000221109','450828004','900000000000548007')"""
    )
    assert consultar("SELECT sctid FROM sintomas_disponibles(%s)", [REFSET]) == [("386661006",)]
