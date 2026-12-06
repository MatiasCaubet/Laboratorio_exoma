"""Tablero de la Dirección (D-33, decisión del proyecto). La única persistencia propia es la configuración de la
pestaña Inicio de cada Director/a: las métricas se calculan siempre a partir de los datos del core (solo lectura)."""
from django.db import models

from config.models import Auditable


class PreferenciaTablero(Auditable):
    """CT: lista ordenada de claves de `catalogo.METRICAS` fijadas en Inicio y período por defecto en días."""
    id_preferencia = models.AutoField(primary_key=True)
    id_usuario = models.OneToOneField(
        "usuarios.Usuario", db_column="id_usuario", on_delete=models.CASCADE, related_name="preferencia_tablero",
    )
    claves = models.JSONField(default=list)
    periodo_dias = models.PositiveSmallIntegerField(default=90)
    # Umbrales de las alertas (CT, configurables por cada Director/a; no son plazos ni reglas de dominio, P-15).
    umbral_estancado_dias = models.PositiveSmallIntegerField(default=15)
    umbral_lote_dias = models.PositiveSmallIntegerField(default=14)
    umbral_inasistencia_pct = models.PositiveSmallIntegerField(default=20)
    # Nivel de agregación elegido en cada gráfico: {clave: {"tiempo": "mes", "dimension": "provincia"}} (CT).
    niveles = models.JSONField(default=dict)
    # Métricas ocultas en las pestañas y nivel de tiempo elegido por pestaña (persisten entre sesiones).
    ocultos = models.JSONField(default=list)
    niveles_pestana = models.JSONField(default=dict)

    class Meta:
        db_table = "preferencia_tablero"

    def __str__(self):
        return f"Preferencia del tablero {self.id_preferencia}"


class TarjetaPersonalizada(Auditable):
    """Tarjeta que el Director/a arma en Inicio: una medida del almacén, con un filtro opcional, un período propio o el
    del tablero y una forma de verla (número o línea de tiempo). Ver `metricas/tarjetas.py` (CT, D-33)."""
    VISUALES = (("numero", "Número"), ("linea", "Línea de tiempo"))

    id_tarjeta = models.AutoField(primary_key=True)
    id_usuario = models.ForeignKey("usuarios.Usuario", db_column="id_usuario", on_delete=models.CASCADE,
                                   related_name="tarjetas_tablero")
    titulo = models.CharField(max_length=80)
    medida = models.CharField(max_length=40)
    filtro_dimension = models.CharField(max_length=20, blank=True)
    filtro_valor = models.CharField(max_length=255, blank=True)
    periodo_dias = models.PositiveSmallIntegerField(null=True, blank=True)   # null: el período del tablero
    visual = models.CharField(max_length=10, choices=VISUALES, default="numero")
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "tarjeta_personalizada"
        ordering = ["orden", "id_tarjeta"]

    def __str__(self):
        return f"Tarjeta {self.id_tarjeta}"
