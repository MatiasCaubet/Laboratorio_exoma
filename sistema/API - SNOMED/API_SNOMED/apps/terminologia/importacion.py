"""
Importación de la release RF2 Snapshot al modelo V5 (ver docs/IMPORTACION.md).

RN14: se guardan solo los síntomas de CUR-01 y CUR-02 (curaduria.py) y dos auxiliares: la raíz
404684003 |hallazgo clínico| y el tipo «es un». Solo se cargan relaciones «es un» inferidas
entre conceptos cargados: ninguna tabla referencia medicamentos, y las únicas enfermedades son
las manifestaciones de la lista cerrada CUR-02.
RN15: reproducible, idempotente y transaccional. Se copian las filas a tablas temporales con
COPY y se hace upsert en una sola transacción: si algo falla, los datos en uso no cambian.
RN08: el refset de idioma decide qué descripciones se cargan, no el languageCode.
CUR-05: con un máximo, se carga solo el subconjunto de trabajo (subconjunto.py).
"""
import csv
from dataclasses import dataclass, field
from pathlib import Path

from django.db import connection, transaction

from . import curaduria, subconjunto
from .models import ACEPTABILIDAD_PREFERIDA, TIPO_ES_UN, TIPO_FSN

CRITERIO_APROBACION = (
    f"{curaduria.VERSION}: regla terminológica del equipo (2026-10-23), sin validación clínica individual"
)
CRITERIO_LISTA = (
    f"{curaduria.VERSION_LISTA}: manifestación de patología lisosomal (D-01), lista cerrada del equipo "
    "(2026-10-23), a validar por el Gerente médico"
)
CRITERIO_RECHAZO = "Deja de cumplir CUR-01 y no está en CUR-02 en la publicación cargada"
# Distinto de CRITERIO_RECHAZO: sigue siendo síntoma, pero quedó fuera del subconjunto de trabajo.
# Se revierte ampliando el máximo, que registra una aprobación nueva (RN11).
CRITERIO_RECHAZO_SUBCONJUNTO = f"{subconjunto.VERSION}: fuera del subconjunto de trabajo (reversible)"

ENCABEZADOS = {
    "concepto": ["id", "effectiveTime", "active", "moduleId", "definitionStatusId"],
    "descripcion": [
        "id", "effectiveTime", "active", "moduleId", "conceptId",
        "languageCode", "typeId", "term", "caseSignificanceId",
    ],
    "relacion": [
        "id", "effectiveTime", "active", "moduleId", "sourceId",
        "destinationId", "relationshipGroup", "typeId", "characteristicTypeId", "modifierId",
    ],
    "miembro": [
        "id", "effectiveTime", "active", "moduleId", "refsetId",
        "referencedComponentId", "acceptabilityId",
    ],
}

PATRONES_ARCHIVO = {
    "concepto": "Terminology/sct2_Concept_Snapshot*.txt",
    "descripcion": "Terminology/sct2_Description_Snapshot*.txt",
    "relacion": "Terminology/sct2_Relationship_Snapshot*.txt",
    "miembro": "Refset/Language/der2_cRefset_LanguageSnapshot*.txt",
}


class ErrorDeImportacion(Exception):
    pass


@dataclass
class Seleccion:
    conceptos: list = field(default_factory=list)
    descripciones: list = field(default_factory=list)
    miembros: list = field(default_factory=list)
    relaciones: list = field(default_factory=list)


@dataclass
class Resultado:
    escritas: dict = field(default_factory=dict)
    seleccionadas: dict = field(default_factory=dict)
    aprobadas: int = 0
    rechazadas: int = 0
    rechazadas_por_subconjunto: int = 0
    advertencias: list = field(default_factory=list)
    exportados: list = field(default_factory=list)
    informe: curaduria.Informe = field(default_factory=curaduria.Informe)


def localizar_archivos(ruta_release):
    snapshot = Path(ruta_release) / "Snapshot"
    if not snapshot.is_dir():
        raise ErrorDeImportacion(f"No existe la carpeta Snapshot en {ruta_release}")
    archivos = {}
    for clave, patron in PATRONES_ARCHIVO.items():
        encontrados = sorted(snapshot.glob(patron))
        if len(encontrados) != 1:
            raise ErrorDeImportacion(
                f"Se esperaba un archivo {patron} en {snapshot} y hay {len(encontrados)}"
            )
        archivos[clave] = encontrados[0]
    return archivos


def leer_rf2(ruta, clave):
    """Recorre un archivo RF2 (TSV, sin comillas) validando el encabezado."""
    with open(ruta, encoding="utf-8", newline="") as f:
        lector = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        encabezado = next(lector, None)
        if encabezado != ENCABEZADOS[clave]:
            raise ErrorDeImportacion(f"Encabezado inesperado en {ruta.name}: {encabezado}")
        for fila in lector:
            if len(fila) != len(encabezado):
                raise ErrorDeImportacion(f"Fila con {len(fila)} columnas en {ruta.name}: {fila[:1]}")
            yield fila


def terminos_preferidos(descripciones, miembros, refset):
    """SCTID de concepto → término preferido en el refset (sin el FSN), el que se muestra (RN07)."""
    preferidas = {
        fila[5]
        for fila in miembros
        if fila[4] == refset and fila[2] == "1" and fila[6] == ACEPTABILIDAD_PREFERIDA
    }
    return {
        fila[4]: fila[7]
        for fila in descripciones
        if fila[2] == "1" and fila[6] != TIPO_FSN and fila[0] in preferidas
    }


def seleccionar(archivos, refset, maximo=0):
    """Aplica CUR-01, CUR-02 y CUR-05 sobre la release y devuelve las filas RF2 a cargar (RN14).

    Devuelve la selección, el criterio de aprobación de cada síntoma del subconjunto
    (SCTID → criterio) y el informe de la curaduría, que guarda también el conjunto completo.
    `maximo` 0 = sin subconjunto.
    """
    informe = curaduria.Informe()
    grafo = curaduria.construir_grafo(leer_rf2(archivos["relacion"], "relacion"))
    filas_concepto = {fila[0]: fila for fila in leer_rf2(archivos["concepto"], "concepto")}
    activos = {sctid for sctid, fila in filas_concepto.items() if fila[2] == "1"}

    candidatos = curaduria.candidatos(grafo, activos, informe)
    interesan = candidatos | curaduria.AUXILIARES | set(curaduria.MANIFESTACIONES_LISOSOMALES)
    descripciones = [
        fila for fila in leer_rf2(archivos["descripcion"], "descripcion") if fila[4] in interesan
    ]
    ids_descripcion = {fila[0] for fila in descripciones}
    miembros = [
        fila
        for fila in leer_rf2(archivos["miembro"], "miembro")
        if fila[4] == refset and fila[5] in ids_descripcion
    ]
    fsn = curaduria.fsn_preferidos(descripciones, miembros, refset)
    curados = curaduria.filtrar_por_fsn(candidatos, fsn, informe)
    agregados, invalidos = curaduria.lista_cerrada(grafo, activos, fsn, curados, informe)
    if invalidos:
        raise ErrorDeImportacion(
            f"Conceptos de CUR-02 inactivos, fuera de hallazgo clínico o sin FSN en el refset: {invalidos}"
        )
    criterios = {sctid: CRITERIO_APROBACION for sctid in curados}
    criterios.update({sctid: CRITERIO_LISTA for sctid in agregados})

    # CUR-05: el subconjunto se elige entre los ofrecibles; el conjunto completo queda en el informe.
    terminos = terminos_preferidos(descripciones, miembros, refset)
    try:
        elegidos = subconjunto.elegir(grafo, set(criterios), terminos, maximo)
    except ValueError as error:
        raise ErrorDeImportacion(str(error)) from error
    informe.sintomas_completos = dict(criterios)
    informe.terminos = {sctid: terminos.get(sctid, "") for sctid in criterios}
    informe.fuera_del_subconjunto = set(criterios) - elegidos
    criterios = {sctid: criterio for sctid, criterio in criterios.items() if sctid in elegidos}
    sintomas = set(criterios)

    faltantes = curaduria.AUXILIARES - activos
    if faltantes:
        raise ErrorDeImportacion(f"Conceptos auxiliares ausentes o inactivos en la release: {sorted(faltantes)}")
    conjunto = sintomas | curaduria.AUXILIARES

    seleccion = Seleccion()
    seleccion.conceptos = [filas_concepto[sctid] for sctid in sorted(conjunto)]
    # Solo «es un» inferidas desde un síntoma hacia otro concepto cargado (activas o no, RN06).
    seleccion.relaciones = [
        fila
        for fila in leer_rf2(archivos["relacion"], "relacion")
        if fila[7] == TIPO_ES_UN
        and fila[8] == curaduria.CARACTERISTICA_INFERIDA
        and fila[4] in sintomas
        and fila[5] in conjunto
    ]
    concepto_de = {fila[0]: fila[4] for fila in descripciones}
    seleccion.miembros = [fila for fila in miembros if concepto_de[fila[5]] in conjunto]
    referenciadas = {fila[5] for fila in seleccion.miembros}
    seleccion.descripciones = [
        fila for fila in descripciones if fila[4] in conjunto and fila[0] in referenciadas
    ]
    return seleccion, criterios, informe


# Tablas temporales con las columnas RF2 tal como vienen (texto).
STAGING = {
    "concepto": "stg_concepto (id text, effective_time text, active text, module_id text, definition_status_id text)",
    "descripcion": (
        "stg_descripcion (id text, effective_time text, active text, module_id text, concept_id text,"
        " language_code text, type_id text, term text, case_significance_id text)"
    ),
    "relacion": (
        "stg_relacion (id text, effective_time text, active text, module_id text, source_id text,"
        " destination_id text, relationship_group text, type_id text, characteristic_type_id text,"
        " modifier_id text)"
    ),
    "miembro": (
        "stg_miembro (id text, effective_time text, active text, module_id text, refset_id text,"
        " referenced_component_id text, acceptability_id text)"
    ),
}

# Upsert: las columnas inmutables también van en el SET para que, si RF2 las cambiara,
# el trigger rechazar_cambio_inmutable aborte la transacción en vez de ignorarlo en silencio.
# El WHERE evita reescribir filas iguales: una segunda carga idéntica escribe 0 filas.
UPSERT = {
    "concepto": """
        INSERT INTO concepto (sctid, fecha_efectiva, activo, modulo, estado_de_definicion)
        SELECT s.id, to_date(s.effective_time, 'YYYYMMDD'), s.active = '1', s.module_id, s.definition_status_id
          FROM stg_concepto s
        ON CONFLICT (sctid) DO UPDATE SET
            fecha_efectiva = EXCLUDED.fecha_efectiva, activo = EXCLUDED.activo,
            modulo = EXCLUDED.modulo, estado_de_definicion = EXCLUDED.estado_de_definicion
        WHERE (concepto.fecha_efectiva, concepto.activo, concepto.modulo, concepto.estado_de_definicion)
              IS DISTINCT FROM
              (EXCLUDED.fecha_efectiva, EXCLUDED.activo, EXCLUDED.modulo, EXCLUDED.estado_de_definicion)
    """,
    "descripcion": """
        INSERT INTO descripcion (sctid_descripcion, id_concepto, fecha_efectiva, activa, modulo,
                                 codigo_de_idioma, tipo, termino, sensibilidad_a_mayusculas)
        SELECT s.id, c.id, to_date(s.effective_time, 'YYYYMMDD'), s.active = '1', s.module_id,
               s.language_code, s.type_id, s.term, s.case_significance_id
          FROM stg_descripcion s JOIN concepto c ON c.sctid = s.concept_id
        ON CONFLICT (sctid_descripcion) DO UPDATE SET
            id_concepto = EXCLUDED.id_concepto, fecha_efectiva = EXCLUDED.fecha_efectiva,
            activa = EXCLUDED.activa, modulo = EXCLUDED.modulo,
            codigo_de_idioma = EXCLUDED.codigo_de_idioma, tipo = EXCLUDED.tipo,
            termino = EXCLUDED.termino, sensibilidad_a_mayusculas = EXCLUDED.sensibilidad_a_mayusculas
        WHERE (descripcion.id_concepto, descripcion.fecha_efectiva, descripcion.activa, descripcion.modulo,
               descripcion.codigo_de_idioma, descripcion.tipo, descripcion.termino,
               descripcion.sensibilidad_a_mayusculas)
              IS DISTINCT FROM
              (EXCLUDED.id_concepto, EXCLUDED.fecha_efectiva, EXCLUDED.activa, EXCLUDED.modulo,
               EXCLUDED.codigo_de_idioma, EXCLUDED.tipo, EXCLUDED.termino,
               EXCLUDED.sensibilidad_a_mayusculas)
    """,
    "miembro": """
        INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo,
                                                 refset, aceptabilidad)
        SELECT s.id::uuid, d.id, to_date(s.effective_time, 'YYYYMMDD'), s.active = '1', s.module_id,
               s.refset_id, s.acceptability_id
          FROM stg_miembro s JOIN descripcion d ON d.sctid_descripcion = s.referenced_component_id
        ON CONFLICT (uuid) DO UPDATE SET
            id_descripcion = EXCLUDED.id_descripcion, fecha_efectiva = EXCLUDED.fecha_efectiva,
            activo = EXCLUDED.activo, modulo = EXCLUDED.modulo, refset = EXCLUDED.refset,
            aceptabilidad = EXCLUDED.aceptabilidad
        WHERE (miembro_de_refset_de_idioma.id_descripcion, miembro_de_refset_de_idioma.fecha_efectiva,
               miembro_de_refset_de_idioma.activo, miembro_de_refset_de_idioma.modulo,
               miembro_de_refset_de_idioma.refset, miembro_de_refset_de_idioma.aceptabilidad)
              IS DISTINCT FROM
              (EXCLUDED.id_descripcion, EXCLUDED.fecha_efectiva, EXCLUDED.activo, EXCLUDED.modulo,
               EXCLUDED.refset, EXCLUDED.aceptabilidad)
    """,
    "relacion": """
        INSERT INTO relacion_entre_conceptos (sctid_relacion, id_concepto_origen, id_concepto_destino,
                                              id_concepto_tipo, fecha_efectiva, activa, modulo,
                                              grupo_de_relacion, tipo_de_caracteristica, modificador)
        SELECT s.id, o.id, d.id, t.id, to_date(s.effective_time, 'YYYYMMDD'), s.active = '1', s.module_id,
               s.relationship_group::smallint, s.characteristic_type_id, s.modifier_id
          FROM stg_relacion s
          JOIN concepto o ON o.sctid = s.source_id
          JOIN concepto d ON d.sctid = s.destination_id
          JOIN concepto t ON t.sctid = s.type_id
        ON CONFLICT (sctid_relacion) DO UPDATE SET
            id_concepto_origen = EXCLUDED.id_concepto_origen,
            id_concepto_destino = EXCLUDED.id_concepto_destino,
            id_concepto_tipo = EXCLUDED.id_concepto_tipo, fecha_efectiva = EXCLUDED.fecha_efectiva,
            activa = EXCLUDED.activa, modulo = EXCLUDED.modulo,
            grupo_de_relacion = EXCLUDED.grupo_de_relacion,
            tipo_de_caracteristica = EXCLUDED.tipo_de_caracteristica, modificador = EXCLUDED.modificador
        WHERE (relacion_entre_conceptos.id_concepto_origen, relacion_entre_conceptos.id_concepto_destino,
               relacion_entre_conceptos.id_concepto_tipo, relacion_entre_conceptos.fecha_efectiva,
               relacion_entre_conceptos.activa, relacion_entre_conceptos.modulo,
               relacion_entre_conceptos.grupo_de_relacion, relacion_entre_conceptos.tipo_de_caracteristica,
               relacion_entre_conceptos.modificador)
              IS DISTINCT FROM
              (EXCLUDED.id_concepto_origen, EXCLUDED.id_concepto_destino, EXCLUDED.id_concepto_tipo,
               EXCLUDED.fecha_efectiva, EXCLUDED.activa, EXCLUDED.modulo, EXCLUDED.grupo_de_relacion,
               EXCLUDED.tipo_de_caracteristica, EXCLUDED.modificador)
    """,
}

# Filas de staging que el JOIN del upsert descartaría: deben ser cero.
HUERFANAS = {
    "descripcion": "SELECT count(*) FROM stg_descripcion s LEFT JOIN concepto c ON c.sctid = s.concept_id WHERE c.id IS NULL",
    "miembro": "SELECT count(*) FROM stg_miembro s LEFT JOIN descripcion d ON d.sctid_descripcion = s.referenced_component_id WHERE d.id IS NULL",
    "relacion": """
        SELECT count(*) FROM stg_relacion s
          LEFT JOIN concepto o ON o.sctid = s.source_id
          LEFT JOIN concepto d ON d.sctid = s.destination_id
          LEFT JOIN concepto t ON t.sctid = s.type_id
         WHERE o.id IS NULL OR d.id IS NULL OR t.id IS NULL
    """,
}

ORDEN = ["concepto", "descripcion", "miembro", "relacion"]


def cargar(seleccion, criterios, refset, fuera_del_subconjunto=()):
    """Carga la selección en una sola transacción (RN15).

    `fuera_del_subconjunto`: síntomas que siguen cumpliendo CUR-01/CUR-02 pero quedaron fuera de
    CUR-05; si estaban aprobados, se rechazan con su propio criterio, distinto del de CUR-03.
    """
    filas = {
        "concepto": seleccion.conceptos,
        "descripcion": seleccion.descripciones,
        "miembro": seleccion.miembros,
        "relacion": seleccion.relaciones,
    }
    resultado = Resultado(seleccionadas={clave: len(v) for clave, v in filas.items()})

    with transaction.atomic(), connection.cursor() as cursor:
        # Dos importaciones simultáneas podrían duplicar clasificaciones: se serializan.
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext('importar_rf2'))")
        for clave in ORDEN:
            tabla = STAGING[clave]
            nombre = tabla.split(" ", 1)[0]
            # Si la importación corre dentro de otra transacción, ON COMMIT DROP todavía no actuó.
            cursor.execute(f"DROP TABLE IF EXISTS pg_temp.{nombre}")
            cursor.execute(f"CREATE TEMP TABLE {tabla} ON COMMIT DROP")
            with cursor.cursor.copy(f"COPY {nombre} FROM STDIN") as copia:
                for fila in filas[clave]:
                    copia.write_row(fila)
            if clave in HUERFANAS:
                cursor.execute(HUERFANAS[clave])
                (huerfanas,) = cursor.fetchone()
                if huerfanas:
                    raise ErrorDeImportacion(f"{huerfanas} filas de {clave} sin componente referenciado")
            cursor.execute(UPSERT[clave])
            resultado.escritas[clave] = cursor.rowcount

        sintomas = sorted(criterios)
        # Un instante por sentencia (clock_timestamp): dos importaciones en la misma transacción
        # no colisionan en uq_clasificacion.
        # RN11: solo se agregan clasificaciones. Se aprueba lo que cumple CUR-01 y todavía no
        # tiene una aprobación vigente; se rechaza lo aprobado que ya no cumple.
        cursor.execute(
            """
            INSERT INTO clasificacion_de_sintoma
                   (id_concepto, fecha_de_registro, estado_de_habilitacion, criterio_de_seleccion, fecha_de_validacion)
            SELECT c.id, t.ahora, 'aprobado', a.criterio, t.ahora
              FROM (SELECT clock_timestamp() AS ahora) t,
                   unnest(%s::varchar[], %s::varchar[]) AS a(sctid, criterio)
              JOIN concepto c ON c.sctid = a.sctid
              LEFT JOIN clasificacion_vigente cv ON cv.id_concepto = c.id
             WHERE cv.estado_de_habilitacion IS DISTINCT FROM 'aprobado'
            """,
            [sintomas, [criterios[s] for s in sintomas]],
        )
        resultado.aprobadas = cursor.rowcount
        cursor.execute(
            """
            INSERT INTO clasificacion_de_sintoma
                   (id_concepto, fecha_de_registro, estado_de_habilitacion, criterio_de_seleccion, fecha_de_validacion)
            SELECT c.id, t.ahora, 'rechazado', %s, t.ahora
              FROM (SELECT clock_timestamp() AS ahora) t, concepto c
              JOIN clasificacion_vigente cv ON cv.id_concepto = c.id
             WHERE cv.estado_de_habilitacion = 'aprobado' AND c.sctid = ANY(%s)
            """,
            [CRITERIO_RECHAZO_SUBCONJUNTO, sorted(fuera_del_subconjunto)],
        )
        resultado.rechazadas_por_subconjunto = cursor.rowcount
        cursor.execute(
            """
            INSERT INTO clasificacion_de_sintoma
                   (id_concepto, fecha_de_registro, estado_de_habilitacion, criterio_de_seleccion, fecha_de_validacion)
            SELECT c.id, t.ahora, 'rechazado', %s, t.ahora
              FROM (SELECT clock_timestamp() AS ahora) t, concepto c
              JOIN clasificacion_vigente cv ON cv.id_concepto = c.id
             WHERE cv.estado_de_habilitacion = 'aprobado' AND NOT (c.sctid = ANY(%s))
            """,
            [CRITERIO_RECHAZO, sintomas],
        )
        resultado.rechazadas = cursor.rowcount

        # Invariante «solo síntomas»: todo concepto guardado es auxiliar o fue clasificado.
        cursor.execute(
            """
            SELECT count(*) FROM concepto c
             WHERE NOT (c.sctid = ANY(%s))
               AND NOT EXISTS (SELECT 1 FROM clasificacion_de_sintoma cs WHERE cs.id_concepto = c.id)
            """,
            [sorted(curaduria.AUXILIARES)],
        )
        (intrusos,) = cursor.fetchone()
        if intrusos:
            raise ErrorDeImportacion(f"{intrusos} conceptos que no son síntomas ni auxiliares")

        # RN07: síntomas aprobados que no se ofrecen (inactivos o sin término preferido).
        cursor.execute("SELECT sctid, motivo FROM advertencias_sintomas(%s) ORDER BY sctid", [refset])
        resultado.advertencias = cursor.fetchall()

    return resultado


def exportar_conjuntos(informe, criterios, destino, nombre_release):
    """
    Escribe el conjunto completo (CUR-01 + CUR-02) y el subconjunto en `destino` (data/, que no
    se versiona), para poder volver a incluir la tabla completa. Devuelve las rutas escritas.
    """
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    rutas = []
    for nombre, sctids in (
        ("sintomas_completos", informe.sintomas_completos),
        ("subconjunto", criterios),
    ):
        ruta = destino / f"{nombre}_{nombre_release}.tsv"
        with ruta.open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.writer(archivo, delimiter="\t", lineterminator="\n")
            escritor.writerow(["sctid", "termino_preferido", "criterio"])
            for sctid in sorted(sctids):
                escritor.writerow([sctid, informe.terminos.get(sctid, ""), informe.sintomas_completos[sctid]])
        rutas.append(ruta)
    return rutas


def importar(ruta_release, refset, maximo=0, exportar_a=None):
    archivos = localizar_archivos(ruta_release)
    seleccion, criterios, informe = seleccionar(archivos, refset, maximo)
    resultado = cargar(seleccion, criterios, refset, informe.fuera_del_subconjunto)
    resultado.informe = informe
    if exportar_a:
        resultado.exportados = exportar_conjuntos(informe, criterios, exportar_a, Path(ruta_release).name)
    return resultado
