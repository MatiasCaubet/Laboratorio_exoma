"""
Búsqueda en SQL para la Edge Function (API-16) y tablas de la capa semántica (SEM-01, SEM-02).

- pg_trgm y su índice GIN: la capa léxica los usaba sin que ninguna migración los creara.
- normalizar_termino(): la misma expresión que la columna generada termino_normalizado, para
  que Deno no tenga que replicar normalizacion.py.
- buscar_exacta / buscar_prefijo / buscar_lexica: el SQL de capa1_exacta.py y capa2_lexica.py,
  ahora en funciones que llaman la Edge Function y los servicios Python (una sola lógica).
- vectores_semanticos(): los textos indexados de síntomas ofrecibles (RN01) para un modelo.
"""
import django.db.models.deletion
from django.db import migrations, models

from apps.terminologia.normalizacion import SIN_TILDES, TILDES

EXTENSION = r"""
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX IF NOT EXISTS ix_descripcion_normalizado_trgm
    ON descripcion USING gin (termino_normalizado gin_trgm_ops);
"""
EXTENSION_REVERSA = "DROP INDEX IF EXISTS ix_descripcion_normalizado_trgm;"

# Descripciones que pueden coincidir: activas, sin FSN, preferidas o aceptables en el refset,
# de síntomas ofrecibles (el que usaban capa1_exacta.py y capa2_lexica.py).
FUNCIONES = r"""
CREATE FUNCTION normalizar_termino(p_texto TEXT) RETURNS TEXT
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT translate(lower(p_texto COLLATE "und-x-icu"), '__TILDES__', '__SIN_TILDES__')
$$;

CREATE FUNCTION coincidencias_sintomas(p_refset VARCHAR)
RETURNS TABLE (sctid VARCHAR, termino_preferido VARCHAR, termino_coincidente VARCHAR,
               termino_normalizado VARCHAR, es_preferida BOOLEAN)
LANGUAGE sql STABLE AS $$
    SELECT e.sctid, e.termino_preferido, d.termino, d.termino_normalizado,
           m.aceptabilidad = '900000000000548007'
      FROM sintomas_disponibles(p_refset) e
      JOIN concepto c ON c.sctid = e.sctid
      JOIN descripcion d ON d.id_concepto = c.id AND d.activa AND NOT d.es_fsn
      JOIN miembro_de_refset_de_idioma m ON m.id_descripcion = d.id AND m.refset = p_refset AND m.activo
                                        AND m.aceptabilidad IN ('900000000000548007', '900000000000549004')
$$;

-- Capa 1: término normalizado igual a la consulta. Un candidato por concepto, preferida primero.
CREATE FUNCTION buscar_exacta(p_consulta TEXT, p_refset VARCHAR, p_limite INT)
RETURNS TABLE (sctid VARCHAR, termino_preferido VARCHAR, termino_coincidente VARCHAR)
LANGUAGE sql STABLE AS $$
    SELECT x.sctid, x.termino_preferido, x.termino_coincidente FROM (
        SELECT DISTINCT ON (k.sctid) k.sctid, k.termino_preferido, k.termino_coincidente, k.es_preferida
          FROM coincidencias_sintomas(p_refset) k
         WHERE k.termino_normalizado = normalizar_termino(p_consulta)
         ORDER BY k.sctid, k.es_preferida DESC, k.termino_coincidente
    ) x
    ORDER BY x.es_preferida DESC, x.termino_preferido, x.sctid
    LIMIT p_limite
$$;

-- Capa 1: término que empieza con la consulta (comodines de LIKE escapados).
CREATE FUNCTION buscar_prefijo(p_consulta TEXT, p_refset VARCHAR, p_limite INT)
RETURNS TABLE (sctid VARCHAR, termino_preferido VARCHAR, termino_coincidente VARCHAR)
LANGUAGE sql STABLE AS $$
    SELECT x.sctid, x.termino_preferido, x.termino_coincidente FROM (
        SELECT DISTINCT ON (k.sctid) k.sctid, k.termino_preferido, k.termino_coincidente, k.es_preferida
          FROM coincidencias_sintomas(p_refset) k
         WHERE k.termino_normalizado LIKE
               replace(replace(replace(normalizar_termino(p_consulta), '\', '\\'), '%', '\%'), '_', '\_') || '%'
               ESCAPE '\'
         ORDER BY k.sctid, k.es_preferida DESC, k.termino_coincidente
    ) x
    ORDER BY x.es_preferida DESC, x.termino_preferido, x.sctid
    LIMIT p_limite
$$;

-- Capa 2: similitud por trigramas. El operador % usa pg_trgm.similarity_threshold, que se fija
-- solo para la transacción en curso (is_local = true) al mínimo pedido.
CREATE FUNCTION buscar_lexica(p_consulta TEXT, p_refset VARCHAR, p_limite INT, p_similitud_min REAL)
RETURNS TABLE (sctid VARCHAR, termino_preferido VARCHAR, termino_coincidente VARCHAR, similitud REAL)
LANGUAGE plpgsql STABLE AS $$
DECLARE
    v_consulta TEXT := normalizar_termino(p_consulta);
BEGIN
    PERFORM set_config('pg_trgm.similarity_threshold', p_similitud_min::text, true);
    RETURN QUERY
    SELECT x.sctid, x.termino_preferido, x.termino_coincidente, x.similitud FROM (
        SELECT DISTINCT ON (k.sctid) k.sctid, k.termino_preferido, k.termino_coincidente,
               similarity(k.termino_normalizado, v_consulta) AS similitud
          FROM coincidencias_sintomas(p_refset) k
         WHERE k.termino_normalizado % v_consulta
         ORDER BY k.sctid, similarity(k.termino_normalizado, v_consulta) DESC, k.termino_coincidente
    ) x
    ORDER BY x.similitud DESC, x.termino_preferido, x.sctid
    LIMIT p_limite;
END
$$;

-- Capa 3: vectores de los síntomas ofrecibles para un modelo (RN01: solo aprobados vigentes).
CREATE FUNCTION vectores_semanticos(p_refset VARCHAR, p_modelo VARCHAR)
RETURNS TABLE (sctid VARCHAR, termino_preferido VARCHAR, texto VARCHAR, origen VARCHAR, vector BYTEA)
LANGUAGE sql STABLE AS $$
    SELECT e.sctid, e.termino_preferido, t.texto, t.origen, t.vector
      FROM texto_indexado t
      JOIN concepto c ON c.id = t.id_concepto
      JOIN sintomas_disponibles(p_refset) e ON e.sctid = c.sctid
     WHERE t.modelo = p_modelo
     ORDER BY t.id
$$;
""".replace("__TILDES__", TILDES).replace("__SIN_TILDES__", SIN_TILDES)

FUNCIONES_REVERSA = """
DROP FUNCTION vectores_semanticos(VARCHAR, VARCHAR);
DROP FUNCTION buscar_lexica(TEXT, VARCHAR, INT, REAL);
DROP FUNCTION buscar_prefijo(TEXT, VARCHAR, INT);
DROP FUNCTION buscar_exacta(TEXT, VARCHAR, INT);
DROP FUNCTION coincidencias_sintomas(VARCHAR);
DROP FUNCTION normalizar_termino(TEXT);
"""

TABLAS = ["expresion_coloquial", "texto_indexado"]
# Mismo patrón que 0002: RLS sin políticas, PostgREST no ve filas.
RLS = "\n".join(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY;" for t in TABLAS)
RLS_REVERSA = "\n".join(f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY;" for t in TABLAS)


class Migration(migrations.Migration):
    dependencies = [
        ("terminologia", "0002_reglas_v5"),
    ]

    operations = [
        migrations.CreateModel(
            name="ExpresionColoquial",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("expresion", models.CharField(max_length=500)),
                ("fuente", models.CharField(max_length=200)),
                ("estado", models.CharField(max_length=30)),
                ("nota", models.CharField(blank=True, default="", max_length=500)),
                (
                    "concepto",
                    models.ForeignKey(
                        db_column="id_concepto",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="expresiones_coloquiales",
                        to="terminologia.concepto",
                    ),
                ),
            ],
            options={
                "db_table": "expresion_coloquial",
                "constraints": [
                    models.UniqueConstraint(fields=("expresion", "concepto"), name="uq_expresion_coloquial"),
                ],
            },
        ),
        migrations.CreateModel(
            name="TextoIndexado",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("texto", models.CharField(max_length=4096)),
                (
                    "origen",
                    models.CharField(choices=[("snomed", "Snomed"), ("coloquial", "Coloquial")], max_length=10),
                ),
                ("modelo", models.CharField(max_length=200)),
                ("vector", models.BinaryField()),
                (
                    "concepto",
                    models.ForeignKey(
                        db_column="id_concepto",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="textos_indexados",
                        to="terminologia.concepto",
                    ),
                ),
                (
                    "descripcion",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_descripcion",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="textos_indexados",
                        to="terminologia.descripcion",
                    ),
                ),
            ],
            options={
                "db_table": "texto_indexado",
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(origen__in=["snomed", "coloquial"]), name="ck_texto_indexado_origen"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(origen="snomed", descripcion__isnull=False)
                        | models.Q(origen="coloquial", descripcion__isnull=True),
                        name="ck_texto_indexado_descripcion",
                    ),
                ],
                "indexes": [models.Index(fields=["modelo"], name="ix_texto_indexado_modelo")],
            },
        ),
        migrations.RunSQL(EXTENSION, EXTENSION_REVERSA),
        migrations.RunSQL(FUNCIONES, FUNCIONES_REVERSA),
        migrations.RunSQL(RLS, RLS_REVERSA),
    ]
