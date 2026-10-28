"""
Modelo V5 (versión única) de la API de terminología SNOMED CT.

Traducción a Django de `snomed_v5_postgresql.sql` (modelo físico de CasER, archivo
"API Terminologia SNOMED"). Tablas y columnas conservan los nombres del script.
Lo que el ORM no expresa (triggers de inmutabilidad y de clasificación, vista y funciones
de referencia, RLS) está en la migración 0002_reglas_v5.
"""
from django.db import models
from django.db.models import Q
from django.db.models.functions import Collate, Lower, Now

from .normalizacion import SIN_TILDES, TILDES

PATRON_SCTID = r"^[1-9][0-9]{5,17}$"

TIPO_FSN = "900000000000003001"
TIPO_SINONIMO = "900000000000013009"
ACEPTABILIDAD_PREFERIDA = "900000000000548007"
ACEPTABILIDAD_ACEPTABLE = "900000000000549004"
TIPO_ES_UN = "116680003"

# Collation ICU explícita: con la por defecto, lower() depende del locale de la base
# (con locale C no pasa a minúscula "É" ni "Ñ"). Así da lo mismo en local y en Supabase.
COLLATION_NORMALIZACION = "und-x-icu"

# Misma expresión que normalizacion.normalizar() (RN: una sola normalización).
EXPRESION_TERMINO_NORMALIZADO = models.Func(
    Lower(Collate("termino", COLLATION_NORMALIZACION)),
    models.Value(TILDES),
    models.Value(SIN_TILDES),
    function="translate",
    output_field=models.CharField(),
)


def SctidField(**kwargs):
    """Equivalente al dominio `sctid` del script: texto, nunca número (RN04)."""
    return models.CharField(max_length=18, **kwargs)


def restricciones_sctid(tabla, campos):
    """CHECK del patrón SCTID para cada columna (reemplaza el DOMAIN del script)."""
    return [
        models.CheckConstraint(
            condition=Q(**{f"{campo}__regex": PATRON_SCTID}),
            name=f"ck_{tabla}_{campo}_sctid",
        )
        for campo in campos
    ]


class Concepto(models.Model):
    """Una idea clínica de SNOMED CT (RF2 sct2_Concept_Snapshot)."""

    sctid = SctidField()
    fecha_efectiva = models.DateField()
    activo = models.BooleanField()
    modulo = SctidField()
    estado_de_definicion = SctidField()

    class Meta:
        db_table = "concepto"
        constraints = [
            models.UniqueConstraint(fields=["sctid"], name="uq_concepto_sctid"),
            *restricciones_sctid("concepto", ["sctid", "modulo", "estado_de_definicion"]),
        ]

    def __str__(self):
        return self.sctid


class Descripcion(models.Model):
    """Un texto que nombra a un concepto (RF2 sct2_Description_Snapshot)."""

    sctid_descripcion = SctidField()
    concepto = models.ForeignKey(
        Concepto,
        on_delete=models.PROTECT,
        db_column="id_concepto",
        db_index=False,
        related_name="descripciones",
    )
    fecha_efectiva = models.DateField()
    activa = models.BooleanField()
    modulo = SctidField()
    # No decide preferencias (RN08): eso lo hace el refset de idioma.
    codigo_de_idioma = models.CharField(max_length=8)
    tipo = SctidField()
    termino = models.CharField(max_length=4096)
    sensibilidad_a_mayusculas = SctidField()
    termino_normalizado = models.GeneratedField(
        expression=EXPRESION_TERMINO_NORMALIZADO,
        output_field=models.CharField(max_length=4096),
        db_persist=True,
    )
    es_fsn = models.GeneratedField(
        expression=models.ExpressionWrapper(Q(tipo=TIPO_FSN), output_field=models.BooleanField()),
        output_field=models.BooleanField(),
        db_persist=True,
    )

    class Meta:
        db_table = "descripcion"
        constraints = [
            models.UniqueConstraint(fields=["sctid_descripcion"], name="uq_descripcion_sctid"),
            *restricciones_sctid(
                "descripcion", ["sctid_descripcion", "modulo", "tipo", "sensibilidad_a_mayusculas"]
            ),
        ]
        indexes = [
            models.Index(fields=["concepto"], name="ix_descripcion_concepto"),
            # Búsqueda exacta y por prefijo (capa 1).
            models.Index(
                fields=["termino_normalizado"],
                name="ix_descripcion_normalizado",
                opclasses=["text_pattern_ops"],
            ),
        ]

    def __str__(self):
        return f"{self.sctid_descripcion} - {self.termino[:100]}"


class MiembroDeRefsetDeIdioma(models.Model):
    """Preferida o aceptable de una descripción en un refset (RF2 der2_cRefset_LanguageSnapshot)."""

    class Aceptabilidad(models.TextChoices):
        PREFERIDA = ACEPTABILIDAD_PREFERIDA, "preferida"
        ACEPTABLE = ACEPTABILIDAD_ACEPTABLE, "aceptable"

    uuid = models.UUIDField()
    descripcion = models.ForeignKey(
        Descripcion,
        on_delete=models.PROTECT,
        db_column="id_descripcion",
        db_index=False,
        related_name="miembros_de_refset",
    )
    fecha_efectiva = models.DateField()
    activo = models.BooleanField()
    modulo = SctidField()
    refset = SctidField()
    aceptabilidad = SctidField(choices=Aceptabilidad.choices)

    class Meta:
        db_table = "miembro_de_refset_de_idioma"
        constraints = [
            models.UniqueConstraint(fields=["uuid"], name="uq_miembro_uuid"),
            models.CheckConstraint(
                condition=Q(aceptabilidad__in=[ACEPTABILIDAD_PREFERIDA, ACEPTABILIDAD_ACEPTABLE]),
                name="ck_miembro_aceptabilidad",
            ),
            *restricciones_sctid("miembro", ["modulo", "refset"]),
        ]
        indexes = [
            models.Index(fields=["descripcion", "refset"], name="ix_miembro_descripcion_refset"),
        ]


class RelacionEntreConceptos(models.Model):
    """Relación inferida entre conceptos (RF2 sct2_Relationship_Snapshot)."""

    sctid_relacion = SctidField()
    concepto_origen = models.ForeignKey(
        Concepto,
        on_delete=models.PROTECT,
        db_column="id_concepto_origen",
        db_index=False,
        related_name="relaciones_como_origen",
    )
    concepto_destino = models.ForeignKey(
        Concepto,
        on_delete=models.PROTECT,
        db_column="id_concepto_destino",
        db_index=False,
        related_name="relaciones_como_destino",
    )
    concepto_tipo = models.ForeignKey(
        Concepto,
        on_delete=models.PROTECT,
        db_column="id_concepto_tipo",
        db_index=False,
        related_name="relaciones_que_tipifica",
    )
    fecha_efectiva = models.DateField()
    activa = models.BooleanField()
    modulo = SctidField()
    grupo_de_relacion = models.SmallIntegerField()
    tipo_de_caracteristica = SctidField()
    modificador = SctidField()

    class Meta:
        db_table = "relacion_entre_conceptos"
        constraints = [
            models.UniqueConstraint(fields=["sctid_relacion"], name="uq_relacion_sctid"),
            models.CheckConstraint(
                condition=Q(grupo_de_relacion__gte=0), name="ck_relacion_grupo"
            ),
            *restricciones_sctid(
                "relacion", ["sctid_relacion", "modulo", "tipo_de_caracteristica", "modificador"]
            ),
        ]
        indexes = [
            models.Index(fields=["concepto_origen", "concepto_tipo"], name="ix_relacion_origen"),
            models.Index(fields=["concepto_destino", "concepto_tipo"], name="ix_relacion_destino"),
            models.Index(fields=["concepto_tipo"], name="ix_relacion_tipo"),
        ]


class ClasificacionDeSintoma(models.Model):
    """
    Decisión del equipo sobre si un concepto se ofrece como síntoma (RN09).

    No se elimina; una vez validada no se modifica (RN11, trigger en 0002_reglas_v5).
    La vigente es la validada más reciente (RN12, vista clasificacion_vigente).
    """

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente"
        APROBADO = "aprobado"
        RECHAZADO = "rechazado"

    concepto = models.ForeignKey(
        Concepto,
        on_delete=models.PROTECT,
        db_column="id_concepto",
        db_index=False,
        related_name="clasificaciones",
    )
    fecha_de_registro = models.DateTimeField(db_default=Now())
    estado_de_habilitacion = models.CharField(
        max_length=10, choices=Estado.choices, db_default=Estado.PENDIENTE
    )
    criterio_de_seleccion = models.CharField(max_length=500)
    fecha_de_validacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "clasificacion_de_sintoma"
        constraints = [
            models.UniqueConstraint(fields=["concepto", "fecha_de_registro"], name="uq_clasificacion"),
            models.CheckConstraint(
                condition=Q(estado_de_habilitacion__in=["pendiente", "aprobado", "rechazado"]),
                name="ck_clasificacion_estado",
            ),
            # RN10: pendiente <=> sin fecha de validación.
            models.CheckConstraint(
                condition=(
                    Q(estado_de_habilitacion="pendiente", fecha_de_validacion__isnull=True)
                    | (~Q(estado_de_habilitacion="pendiente") & Q(fecha_de_validacion__isnull=False))
                ),
                name="ck_clasificacion_fecha_validacion",
            ),
            models.CheckConstraint(
                condition=(
                    Q(fecha_de_validacion__isnull=True)
                    | Q(fecha_de_validacion__gte=models.F("fecha_de_registro"))
                ),
                name="ck_clasificacion_fechas",
            ),
            # Hace determinista la clasificación vigente: dos validaciones del mismo concepto
            # no pueden coincidir en el mismo instante.
            models.UniqueConstraint(
                fields=["concepto", "fecha_de_validacion"],
                condition=Q(fecha_de_validacion__isnull=False),
                name="uq_clasificacion_validacion",
            ),
        ]


class ExpresionColoquial(models.Model):
    """
    Glosario coloquial argentino (SEM-02): una expresión curada que apunta a un síntoma.

    No es una descripción de SNOMED ni se muestra como término oficial: el candidato lleva
    `origen = coloquial`. Se carga con `cargar_coloquiales` desde glosario/coloquiales.tsv.
    """

    concepto = models.ForeignKey(
        Concepto, on_delete=models.PROTECT, db_column="id_concepto", related_name="expresiones_coloquiales"
    )
    expresion = models.CharField(max_length=500)
    fuente = models.CharField(max_length=200)
    estado = models.CharField(max_length=30)
    nota = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "expresion_coloquial"
        constraints = [
            models.UniqueConstraint(fields=["expresion", "concepto"], name="uq_expresion_coloquial"),
        ]


class TextoIndexado(models.Model):
    """
    Vector de un texto para la capa semántica (SEM-01): una descripción de SNOMED o una
    expresión coloquial. Se calcula offline (`indexar_vectores`) con el MISMO modelo que usa
    la Edge Function para la consulta. Los vectores viven en la base, no en Git (API-14).
    """

    class Origen(models.TextChoices):
        SNOMED = "snomed"
        COLOQUIAL = "coloquial"

    concepto = models.ForeignKey(
        Concepto, on_delete=models.PROTECT, db_column="id_concepto", related_name="textos_indexados"
    )
    descripcion = models.ForeignKey(
        Descripcion,
        on_delete=models.PROTECT,
        db_column="id_descripcion",
        null=True,
        blank=True,
        related_name="textos_indexados",
    )
    texto = models.CharField(max_length=4096)
    origen = models.CharField(max_length=10, choices=Origen.choices)
    modelo = models.CharField(max_length=200)
    # float32 little-endian con largo 1: el coseno es el producto escalar. Binario y no float8[]
    # para que la Edge Function lo lea sin parsear texto (límite de 2 s de CPU).
    vector = models.BinaryField()

    class Meta:
        db_table = "texto_indexado"
        constraints = [
            models.CheckConstraint(
                condition=Q(origen__in=["snomed", "coloquial"]), name="ck_texto_indexado_origen"
            ),
            models.CheckConstraint(
                condition=Q(origen="snomed", descripcion__isnull=False)
                | Q(origen="coloquial", descripcion__isnull=True),
                name="ck_texto_indexado_descripcion",
            ),
        ]
        indexes = [models.Index(fields=["modelo"], name="ix_texto_indexado_modelo")]
