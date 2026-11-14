from django.db import models


class OrdenDelDia(models.Model):
    """Solo de lunes a viernes, sin feriados; los centros deben ser de la provincia del
    transportista (validación de servicio). Quién la arma y cuándo queda fija: P-26."""
    id_orden = models.AutoField(primary_key=True)
    fecha = models.DateField()
    # 'recibe': el Transportista.
    id_usuario = models.ForeignKey(
        'usuarios.Usuario', db_column='id_usuario', on_delete=models.PROTECT,
        related_name='ordenes_del_dia',
    )
    centros = models.ManyToManyField(
        'extracciones.CentroDeExtraccion', through='Recorre', related_name='ordenes_del_dia',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orden_del_dia'
        constraints = [
            models.UniqueConstraint(fields=['id_usuario', 'fecha'], name='orden_del_dia_unica_por_transportista_y_fecha'),
        ]

    def __str__(self):
        return f"Orden {self.id_orden} ({self.fecha})"


class Recorre(models.Model):
    id = models.AutoField(primary_key=True)
    id_orden_del_dia = models.ForeignKey(OrdenDelDia, db_column='id_orden_del_dia', on_delete=models.CASCADE)
    id_centro_de_extraccion = models.ForeignKey(
        'extracciones.CentroDeExtraccion', db_column='id_centro_de_extraccion', on_delete=models.PROTECT,
    )
    # Orden de la ruta; queda fijo una vez establecido (ajuste 22).
    posicion = models.PositiveIntegerField()

    class Meta:
        db_table = 'recorre'
        unique_together = ('id_orden_del_dia', 'id_centro_de_extraccion')
        constraints = [
            models.UniqueConstraint(fields=['id_orden_del_dia', 'posicion'], name='recorre_posicion_unica_por_orden'),
        ]
        ordering = ['posicion']


class SampleSet(models.Model):
    """Estados derivados en dimensiones independientes (ajuste 24): cantidad (se cuenta
    desde `muestras`: incompleto/completo), `sellado` y `localizacion`. Pompe urgente se
    deriva de la edad del paciente (E19, D-08). Capacidad concurrente: CT-05 (servicio)."""
    id_sample_set = models.AutoField(primary_key=True)
    sellado = models.BooleanField(default=False)  # actor y señal: P-18
    localizacion = models.CharField(max_length=100, blank=True, default='')
    archivo_csv = models.FileField(upload_to='sample_sets/csv/', null=True, blank=True)
    pdf_autorizacion_ministerio = models.FileField(upload_to='sample_sets/autorizaciones/', null=True, blank=True)
    fecha_hora_retiro_fedex = models.DateTimeField(null=True, blank=True)
    url_retiro_fedex = models.URLField(max_length=500, null=True, blank=True)  # D-24
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sample_set'

    def __str__(self):
        return f"SampleSet {self.id_sample_set}"