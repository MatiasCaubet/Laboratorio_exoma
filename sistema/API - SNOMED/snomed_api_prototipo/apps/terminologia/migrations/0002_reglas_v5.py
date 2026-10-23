"""
Reglas del modelo V5 que el ORM no expresa, copiadas de `snomed_v5_postgresql.sql`:
triggers de inmutabilidad RF2, protección de la clasificación (RN11), vista
clasificacion_vigente (RN12), funciones de referencia (RN01, RN07) y RLS.

Diferencia con el script: los parámetros y columnas que allí usaban el DOMAIN `sctid`
usan VARCHAR(18); el patrón se valida con los CHECK de 0001_initial.
"""
from django.db import migrations

INMUTABLES = """
CREATE FUNCTION rechazar_cambio_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE col TEXT; viejo TEXT; nuevo TEXT;
BEGIN
    FOREACH col IN ARRAY TG_ARGV LOOP
        EXECUTE format('SELECT ($1).%I::text, ($2).%I::text', col, col)
           INTO viejo, nuevo USING OLD, NEW;
        IF viejo IS DISTINCT FROM nuevo THEN
            RAISE EXCEPTION 'La columna %.% es inmutable según RF2 (% -> %)',
                TG_TABLE_NAME, col, viejo, nuevo
                USING ERRCODE = 'integrity_constraint_violation';
        END IF;
    END LOOP;
    RETURN NEW;
END $$;

CREATE TRIGGER tg_concepto_inmutables BEFORE UPDATE ON concepto
    FOR EACH ROW EXECUTE FUNCTION rechazar_cambio_inmutable('sctid');
CREATE TRIGGER tg_descripcion_inmutables BEFORE UPDATE ON descripcion
    FOR EACH ROW EXECUTE FUNCTION
    rechazar_cambio_inmutable('sctid_descripcion', 'id_concepto', 'codigo_de_idioma', 'tipo');
CREATE TRIGGER tg_miembro_inmutables BEFORE UPDATE ON miembro_de_refset_de_idioma
    FOR EACH ROW EXECUTE FUNCTION rechazar_cambio_inmutable('uuid', 'id_descripcion', 'refset');
CREATE TRIGGER tg_relacion_inmutables BEFORE UPDATE ON relacion_entre_conceptos
    FOR EACH ROW EXECUTE FUNCTION rechazar_cambio_inmutable(
        'sctid_relacion', 'id_concepto_origen', 'id_concepto_destino', 'id_concepto_tipo');
"""

INMUTABLES_REVERSA = """
DROP TRIGGER tg_relacion_inmutables ON relacion_entre_conceptos;
DROP TRIGGER tg_miembro_inmutables ON miembro_de_refset_de_idioma;
DROP TRIGGER tg_descripcion_inmutables ON descripcion;
DROP TRIGGER tg_concepto_inmutables ON concepto;
DROP FUNCTION rechazar_cambio_inmutable();
"""

CLASIFICACION = """
-- RN11: no se eliminan; solo una pendiente puede pasar a aprobada o rechazada.
CREATE FUNCTION proteger_clasificacion() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Las clasificaciones no se eliminan (id %)', OLD.id;
    END IF;
    IF OLD.estado_de_habilitacion <> 'pendiente' THEN
        RAISE EXCEPTION 'La clasificación % ya fue validada: registre una nueva', OLD.id;
    END IF;
    IF NEW.id_concepto <> OLD.id_concepto OR NEW.fecha_de_registro <> OLD.fecha_de_registro THEN
        RAISE EXCEPTION 'No se puede cambiar el concepto ni la fecha de registro de una clasificación';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER tg_clasificacion_proteger BEFORE UPDATE OR DELETE ON clasificacion_de_sintoma
    FOR EACH ROW EXECUTE FUNCTION proteger_clasificacion();
"""

CLASIFICACION_REVERSA = """
DROP TRIGGER tg_clasificacion_proteger ON clasificacion_de_sintoma;
DROP FUNCTION proteger_clasificacion();
"""

CONSULTAS = """
-- Clasificación vigente de cada concepto: la validada más reciente (RN12).
-- security_invoker: sin él la vista consulta con los permisos del dueño y saltea RLS
-- (Supabase da SELECT sobre public a anon/authenticated). Requiere PostgreSQL 15+.
CREATE VIEW clasificacion_vigente WITH (security_invoker = true) AS
SELECT DISTINCT ON (id_concepto)
       id_concepto, id AS id_clasificacion, estado_de_habilitacion, fecha_de_validacion
  FROM clasificacion_de_sintoma
 WHERE estado_de_habilitacion <> 'pendiente'
 ORDER BY id_concepto, fecha_de_validacion DESC;

-- Síntomas que la API puede ofrecer, con su término preferido en el refset indicado (RN01, RN07).
-- DISTINCT: una descripción puede tener miembros activos de dos módulos (internacional y
-- argentino) en el mismo refset; sin él, el síntoma saldría repetido.
CREATE FUNCTION sintomas_disponibles(p_refset VARCHAR)
RETURNS TABLE (sctid VARCHAR, termino_preferido VARCHAR) LANGUAGE sql STABLE AS $$
    SELECT DISTINCT c.sctid, d.termino
      FROM concepto c
      JOIN clasificacion_vigente cv ON cv.id_concepto = c.id AND cv.estado_de_habilitacion = 'aprobado'
      JOIN descripcion d ON d.id_concepto = c.id AND d.activa AND NOT d.es_fsn
      JOIN miembro_de_refset_de_idioma m ON m.id_descripcion = d.id AND m.refset = p_refset
                                        AND m.activo AND m.aceptabilidad = '900000000000548007'
     WHERE c.activo
$$;

-- Informe de carga: síntomas aprobados que no se ofrecerán, y por qué (RN07).
CREATE FUNCTION advertencias_sintomas(p_refset VARCHAR)
RETURNS TABLE (sctid VARCHAR, motivo TEXT) LANGUAGE sql STABLE AS $$
    SELECT c.sctid,
           CASE WHEN NOT c.activo THEN 'concepto inactivo'
                ELSE 'sin término preferido en el refset' END
      FROM concepto c
      JOIN clasificacion_vigente cv ON cv.id_concepto = c.id AND cv.estado_de_habilitacion = 'aprobado'
     WHERE c.sctid NOT IN (SELECT s.sctid FROM sintomas_disponibles(p_refset) s)
$$;
"""

CONSULTAS_REVERSA = """
DROP FUNCTION advertencias_sintomas(VARCHAR);
DROP FUNCTION sintomas_disponibles(VARCHAR);
DROP VIEW clasificacion_vigente;
"""

TABLAS = [
    "concepto",
    "descripcion",
    "miembro_de_refset_de_idioma",
    "relacion_entre_conceptos",
    "clasificacion_de_sintoma",
]

# Sin políticas: en Supabase, PostgREST (roles anon/authenticated) no ve filas.
# Django se conecta como dueño de las tablas y RLS no lo afecta.
RLS = "\n".join(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY;" for t in TABLAS)
RLS_REVERSA = "\n".join(f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY;" for t in TABLAS)


class Migration(migrations.Migration):
    dependencies = [
        ("terminologia", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(INMUTABLES, INMUTABLES_REVERSA),
        migrations.RunSQL(CLASIFICACION, CLASIFICACION_REVERSA),
        migrations.RunSQL(CONSULTAS, CONSULTAS_REVERSA),
        migrations.RunSQL(RLS, RLS_REVERSA),
    ]
