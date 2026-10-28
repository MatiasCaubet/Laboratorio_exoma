"""
Mini-release RF2 sintética para probar CUR-01 y el importador. Los SCTID de prueba (1000xxx) y
los términos son inventados; solo se reutilizan los SCTID de las raíces y tipos que el criterio
nombra. No se versionan datos licenciados.
"""
import pytest

REFSET_ES = "450828004"
REFSET_EN = "900000000000509007"
PREFERIDA = "900000000000548007"
ACEPTABLE = "900000000000549004"
FSN = "900000000000003001"
SINONIMO = "900000000000013009"
MODULO = "900000000000207008"
PRIMITIVO = "900000000000074008"
INFERIDA = "900000000000011006"
EXISTENCIAL = "900000000000451002"
CASO = "900000000000448009"

ES_UN = "116680003"
HALLAZGO_CLINICO = "404684003"
ENFERMEDAD = "64572001"
SUSTANCIA = "105590001"
ESTADOS_ADMINISTRATIVOS = "307824009"
AGENTE_CAUSAL = "246075003"
LOCALIZACION = "363698007"
ORGANISMO = "410607006"

SINTOMA_A = "1000011"  # cumple: preferido, aceptable inactivo y sinónimo solo en inglés
SINTOMA_B = "1000021"  # cumple, hijo de A; sin sinónimo preferido (advertencia RN07)
TRASTORNO = "1000031"  # bajo enfermedad
CON_MEDICAMENTO = "1000041"  # agente causal hacia una sustancia
SUSTANCIA_X = "1000051"
ADMINISTRATIVO = "1000061"  # bajo estados administrativos
POLIJERARQUIA = "1000071"  # hijo de A y de estados administrativos
ETIQUETA_TRASTORNO = "1000081"  # hallazgo con FSN «(trastorno)»
INACTIVO = "1000091"
SIN_FSN_ES = "1000101"  # FSN solo en el refset en inglés
ESTRUCTURA = "1000111"  # destino de un atributo de A (no se carga)
BACTERIA = "1000121"
PORTADOR = "1000131"  # agente causal hacia un organismo
DEBIDO_A_TRASTORNO = "1000141"  # «debido a» un trastorno
DEBIDO_A = "42752001"
MANIFESTACION = "1000151"  # trastorno incluido por la lista cerrada CUR-02 de prueba
GRUPO = "105721009"  # exclusión puntual: se excluye sin sus descendientes
AJENO_A_LA_CURADURIA = "1000031"  # el trastorno: si entrara en concepto, la invariante aborta
SINTOMA_C = "1000161"  # hijo de GRUPO: se conserva
TEXTO_ENFERMEDAD = "1000171"  # FSN que nombra una enfermedad (regla textual)
NO_INFECCIOSA = "1000181"  # «no infecciosa» no activa la regla textual
ADICIONAL = "900000000000227009"  # tipo de característica no inferida
NORMAL = "1000191"  # hallazgo normal (regla textual)
CAPAZ = "1000201"  # capacidad conservada (regla textual)
INCAPAZ = "1000211"  # incapacidad: es una manifestación y se conserva
AGRUPADOR = "1000221"  # «hallazgo relacionado con…»: agrupador de navegación
PRESENTE = "1000231"  # hallazgo neutro («… presente»)
ASIMETRIA = "1000241"  # asimetría: es una anormalidad y se conserva
CON_TRASTORNO_EN_TEXTO = "1000251"  # FSN que nombra un trastorno sin atributo

CURADOS = {SINTOMA_A, SINTOMA_B, SINTOMA_C, NO_INFECCIOSA, INCAPAZ, ASIMETRIA}
LISTA_CERRADA = {MANIFESTACION}
CARGADOS = CURADOS | LISTA_CERRADA | {HALLAZGO_CLINICO, ES_UN}

_conceptos = [
    ES_UN, HALLAZGO_CLINICO, ENFERMEDAD, SUSTANCIA, ESTADOS_ADMINISTRATIVOS, AGENTE_CAUSAL,
    LOCALIZACION, SINTOMA_A, SINTOMA_B, TRASTORNO, CON_MEDICAMENTO, SUSTANCIA_X, ADMINISTRATIVO,
    POLIJERARQUIA, ETIQUETA_TRASTORNO, SIN_FSN_ES, ESTRUCTURA, ORGANISMO, BACTERIA, PORTADOR,
    DEBIDO_A_TRASTORNO, DEBIDO_A, MANIFESTACION, GRUPO, SINTOMA_C, TEXTO_ENFERMEDAD, NO_INFECCIOSA,
    NORMAL, CAPAZ, INCAPAZ, AGRUPADOR, PRESENTE, ASIMETRIA, CON_TRASTORNO_EN_TEXTO,
]
CONCEPTOS = [["id", "effectiveTime", "active", "moduleId", "definitionStatusId"]] + [
    [c, "20020131", "1", MODULO, PRIMITIVO] for c in _conceptos
] + [[INACTIVO, "20090731", "0", MODULO, PRIMITIVO]]

# (id descripción, concepto, idioma, tipo, término, activa, [(refset, aceptabilidad)])
_descripciones = [
    ("3000011", SINTOMA_A, "es", FSN, "síntoma a (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000021", SINTOMA_A, "es", SINONIMO, "Fiébre Ñ", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000031", SINTOMA_A, "en", SINONIMO, "fever", "1", [(REFSET_EN, PREFERIDA)]),
    ("3000041", SINTOMA_A, "es", SINONIMO, "término retirado", "0", [(REFSET_ES, ACEPTABLE)]),
    ("3000051", SINTOMA_B, "es", FSN, "síntoma b (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000061", SINTOMA_B, "es", SINONIMO, "síntoma b", "1", [(REFSET_ES, ACEPTABLE)]),
    ("3000071", TRASTORNO, "es", FSN, "trastorno x (trastorno)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000081", CON_MEDICAMENTO, "es", FSN, "hallazgo por sustancia (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000091", ADMINISTRATIVO, "es", FSN, "estado administrativo y (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000101", POLIJERARQUIA, "es", FSN, "doble padre (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000111", ETIQUETA_TRASTORNO, "es", FSN, "mal etiquetado (trastorno)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000121", SIN_FSN_ES, "en", FSN, "english only (finding)", "1", [(REFSET_EN, PREFERIDA)]),
    ("3000131", HALLAZGO_CLINICO, "es", FSN, "hallazgo clínico (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000141", ES_UN, "es", SINONIMO, "es un", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000151", INACTIVO, "es", FSN, "inactivo (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000161", PORTADOR, "es", FSN, "portador de bacteria (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000171", DEBIDO_A_TRASTORNO, "es", FSN, "dolor debido a trastorno x (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000181", MANIFESTACION, "es", FSN, "organomegalia x (trastorno)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000191", MANIFESTACION, "es", SINONIMO, "organomegalia x", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000201", GRUPO, "es", FSN, "grupo general (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000211", SINTOMA_C, "es", FSN, "aura x (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000221", SINTOMA_C, "es", SINONIMO, "aura x", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000231", TEXTO_ENFERMEDAD, "es", FSN, "temor a enfermedad x (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000241", NO_INFECCIOSA, "es", FSN, "leucorrea no infecciosa (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000251", NO_INFECCIOSA, "es", SINONIMO, "leucorrea no infecciosa", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000261", NORMAL, "es", FSN, "reflejo x normal (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000271", CAPAZ, "es", FSN, "capaz de caminar (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000281", INCAPAZ, "es", FSN, "incapaz de caminar (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000291", INCAPAZ, "es", SINONIMO, "incapaz de caminar", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000301", AGRUPADOR, "es", FSN, "hallazgo relacionado con la marcha (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000311", PRESENTE, "es", FSN, "reflejo y presente (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000321", ASIMETRIA, "es", FSN, "asimetría facial x (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000331", ASIMETRIA, "es", SINONIMO, "asimetría facial x", "1", [(REFSET_ES, PREFERIDA)]),
    ("3000341", CON_TRASTORNO_EN_TEXTO, "es", FSN, "trastorno de la marcha x (hallazgo)", "1", [(REFSET_ES, PREFERIDA)]),
]
DESCRIPCIONES = [
    ["id", "effectiveTime", "active", "moduleId", "conceptId", "languageCode", "typeId", "term", "caseSignificanceId"]
] + [[d, "20100131", activa, MODULO, c, idioma, tipo, termino, CASO] for d, c, idioma, tipo, termino, activa, _ in _descripciones]

MIEMBROS = [["id", "effectiveTime", "active", "moduleId", "refsetId", "referencedComponentId", "acceptabilityId"]]
for _n, (_d, *_resto, _miembros) in enumerate(_descripciones):
    for _refset, _aceptabilidad in _miembros:
        MIEMBROS.append([f"00000000-0000-0000-0000-{_n:012d}", "20100131", "1", MODULO, _refset, _d, _aceptabilidad])


def _relacion(id_, origen, destino, tipo=ES_UN, activa="1", caracteristica=INFERIDA):
    return [id_, "20020131", activa, MODULO, origen, destino, "0", tipo, caracteristica, EXISTENCIAL]


RELACIONES = [
    ["id", "effectiveTime", "active", "moduleId", "sourceId", "destinationId", "relationshipGroup", "typeId", "characteristicTypeId", "modifierId"],
    _relacion("2000011", SINTOMA_A, HALLAZGO_CLINICO),
    _relacion("2000021", SINTOMA_B, SINTOMA_A),
    _relacion("2000031", SINTOMA_B, HALLAZGO_CLINICO, activa="0"),  # inactiva: se conserva (RN06)
    _relacion("2000041", ENFERMEDAD, HALLAZGO_CLINICO),
    _relacion("2000051", TRASTORNO, ENFERMEDAD),
    _relacion("2000061", CON_MEDICAMENTO, HALLAZGO_CLINICO),
    _relacion("2000071", CON_MEDICAMENTO, SUSTANCIA_X, tipo=AGENTE_CAUSAL),
    _relacion("2000081", SUSTANCIA_X, SUSTANCIA),
    _relacion("2000091", ESTADOS_ADMINISTRATIVOS, HALLAZGO_CLINICO),
    _relacion("2000101", ADMINISTRATIVO, ESTADOS_ADMINISTRATIVOS),
    _relacion("2000111", POLIJERARQUIA, SINTOMA_A),
    _relacion("2000121", POLIJERARQUIA, ESTADOS_ADMINISTRATIVOS),
    _relacion("2000131", ETIQUETA_TRASTORNO, HALLAZGO_CLINICO),
    _relacion("2000141", INACTIVO, HALLAZGO_CLINICO, activa="0"),
    _relacion("2000151", SIN_FSN_ES, HALLAZGO_CLINICO),
    _relacion("2000161", SINTOMA_A, ESTRUCTURA, tipo=LOCALIZACION),
    _relacion("2000171", BACTERIA, ORGANISMO),
    _relacion("2000181", PORTADOR, HALLAZGO_CLINICO),
    _relacion("2000191", PORTADOR, BACTERIA, tipo=AGENTE_CAUSAL),
    _relacion("2000201", DEBIDO_A_TRASTORNO, SINTOMA_A),
    _relacion("2000211", DEBIDO_A_TRASTORNO, TRASTORNO, tipo=DEBIDO_A),
    _relacion("2000221", MANIFESTACION, ENFERMEDAD),
    _relacion("2000231", GRUPO, HALLAZGO_CLINICO),
    _relacion("2000241", SINTOMA_C, GRUPO),
    _relacion("2000251", TEXTO_ENFERMEDAD, HALLAZGO_CLINICO),
    _relacion("2000261", NO_INFECCIOSA, HALLAZGO_CLINICO),
    _relacion("2000281", NORMAL, HALLAZGO_CLINICO),
    _relacion("2000291", CAPAZ, HALLAZGO_CLINICO),
    _relacion("2000301", INCAPAZ, HALLAZGO_CLINICO),
    _relacion("2000311", AGRUPADOR, HALLAZGO_CLINICO),
    _relacion("2000321", PRESENTE, HALLAZGO_CLINICO),
    _relacion("2000331", ASIMETRIA, HALLAZGO_CLINICO),
    _relacion("2000341", CON_TRASTORNO_EN_TEXTO, HALLAZGO_CLINICO),
    # No inferida: no debe excluir a A aunque apunte a estados administrativos.
    _relacion("2000271", SINTOMA_A, ESTADOS_ADMINISTRATIVOS, caracteristica=ADICIONAL),
]


def escribir_tsv(ruta, filas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    # RF2 usa CRLF; write_bytes evita que Windows duplique el \r.
    ruta.write_bytes("".join("\t".join(fila) + "\r\n" for fila in filas).encode("utf-8"))


def archivo(release, patron):
    return next((release / "Snapshot").glob(patron))


@pytest.fixture(autouse=True)
def lista_cerrada_de_prueba(monkeypatch):
    """La lista CUR-02 real refiere SCTID que la mini-release no tiene."""
    from apps.terminologia import curaduria

    monkeypatch.setattr(curaduria, "MANIFESTACIONES_LISOSOMALES", {MANIFESTACION: ("organomegalia x", "prueba")})


@pytest.fixture(autouse=True)
def subconjunto_sin_obligatorios_reales(monkeypatch, tmp_path):
    """Las semillas y el glosario reales de CUR-05 refieren SCTID que la mini-release no tiene."""
    from apps.terminologia import subconjunto

    monkeypatch.setattr(subconjunto, "SEMILLAS", {})
    monkeypatch.setattr(subconjunto, "GLOSARIO", tmp_path / "sin_glosario.tsv")


@pytest.fixture
def release_mini(tmp_path):
    raiz = tmp_path / "release"
    terminologia = raiz / "Snapshot" / "Terminology"
    escribir_tsv(terminologia / "sct2_Concept_Snapshot_Prueba_20260820.txt", CONCEPTOS)
    escribir_tsv(terminologia / "sct2_Description_Snapshot_Prueba_20260820.txt", DESCRIPCIONES)
    escribir_tsv(terminologia / "sct2_Relationship_Snapshot_Prueba_20260820.txt", RELACIONES)
    escribir_tsv(
        raiz / "Snapshot" / "Refset" / "Language" / "der2_cRefset_LanguageSnapshot_Prueba_20260820.txt",
        MIEMBROS,
    )
    return raiz
