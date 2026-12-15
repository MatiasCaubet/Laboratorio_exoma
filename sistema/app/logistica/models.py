from django.db import models
from django.utils import timezone
from config.models import Auditable, RegistroInmutable


class OrdenDelDia(Auditable):
    """D-53: un Transportista tiene como máximo una Orden sin cerrar; puede durar varios días. Solo de lunes a viernes, sin feriados; los centros deben ser de la provincia del
    transportista (validación de servicio). Quién la arma y cuándo queda fija: P-26."""
    id_orden = models.AutoField(primary_key=True)
    fecha = models.DateField()
    # CT de optimización previa (P-11/P-26): null=no aplicada; true=stub; false=respuesta HTTP.
    optimizacion_simulada = models.BooleanField(null=True, blank=True)
    # CT (P-26 provisorio, 2026-12-09): orden estimado en el core por cercanía desde el laboratorio central. Es
    # independiente de la optimización del servicio de recorridos (que queda en optimizacion_simulada).
    orden_por_cercania = models.BooleanField(default=False)
    # D-53 (del proyecto, no del PO): marca de cierre, no un estado. La pone la llegada al laboratorio central o el
    # Administrativo con motivo.
    cerrado_en = models.DateTimeField(null=True, blank=True)
    # 'recibe': el Transportista.
    id_usuario = models.ForeignKey(
        'usuarios.Usuario', db_column='id_usuario', on_delete=models.PROTECT,
        related_name='ordenes_del_dia',
    )
    centros = models.ManyToManyField(
        'extracciones.CentroDeExtraccion', through='Recorre', related_name='ordenes_del_dia',
    )

    class Meta:
        db_table = 'orden_del_dia'
        constraints = [
            models.UniqueConstraint(fields=['id_usuario', 'fecha'], name='orden_del_dia_unica_por_transportista_y_fecha'),
            models.UniqueConstraint(fields=['id_usuario'], condition=models.Q(cerrado_en__isnull=True),
                                    name='orden_del_dia_una_abierta_por_transportista'),
        ]

    @property
    def cancelada(self) -> bool:
        """D-53: cerrada por el Administrativo antes de que empezara su día."""
        return self.cerrado_en is not None and timezone.localtime(self.cerrado_en).date() < self.fecha

    def __str__(self):
        return f"Orden {self.id_orden} ({self.fecha})"


class CambioOrdenDelDia(RegistroInmutable):
    """D-49 (P-26 provisorio): cambio del Administrativo a una Orden del día todavía no fija, con su motivo. Guarda
    las paradas antes y después ([{posicion, id_centro, centro}]). No se edita ni se borra."""
    id = models.AutoField(primary_key=True)
    id_orden = models.ForeignKey(OrdenDelDia, db_column='id_orden', on_delete=models.PROTECT, related_name='cambios')
    id_usuario = models.ForeignKey('usuarios.Usuario', db_column='id_usuario', on_delete=models.PROTECT,
                                   related_name='cambios_de_ordenes')
    motivo = models.TextField()
    antes = models.JSONField()
    despues = models.JSONField()

    class Meta:
        db_table = 'cambio_orden_del_dia'
        ordering = ['-fecha_creacion', '-id']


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


CAPACIDAD_LOTE = 10      # O35: lote normal de 10 Muestras


class SampleSet(Auditable):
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
    # Fase 10 (CT): id del retiro que devuelve FedEx (para consultar el estado, D-24) y momento en
    # que se asoció la Autorización del Ministerio (V13). Con Autorización el lote no admite Muestras.
    id_retiro_fedex = models.CharField(max_length=100, null=True, blank=True)
    # CT (fase 10, skill §11): el retiro lo devolvió el stub de FedEx (URL ficticia); se expone al frontend.
    retiro_fedex_simulado = models.BooleanField(default=False)
    fecha_autorizacion_ministerio = models.DateTimeField(null=True, blank=True)
    # CT: momento en que el lote quedó en condiciones de envío (completo o con Pompe urgente evaluado al armar;
    # zona 10). Desde ahí el lote no admite Muestras y el CSV coincide con su contenido.
    fecha_listo_envio = models.DateTimeField(null=True, blank=True)

    class EstadoCantidad(models.TextChoices):
        INCOMPLETO = 'Sample set incompleto', 'Sample set incompleto'
        COMPLETO = 'Sample set completo', 'Sample set completo'

    @property
    def estado_cantidad(self):
        cantidad = self.muestras.count()
        if cantidad > CAPACIDAD_LOTE:
            raise ValueError("Lote con capacidad inválida.")
        return self.EstadoCantidad.COMPLETO if cantidad == CAPACIDAD_LOTE else self.EstadoCantidad.INCOMPLETO

    class Meta:
        db_table = 'sample_set'

    def __str__(self):
        return f"SampleSet {self.id_sample_set}"


class CambioEstadoSampleSet(RegistroInmutable):
    """CT: instantánea de dimensiones independientes; localización sin enum inventado."""
    sample_set = models.ForeignKey(SampleSet, on_delete=models.PROTECT, related_name='historial_estados')
    cantidad = models.PositiveSmallIntegerField()
    sellado = models.BooleanField()
    localizacion = models.CharField(max_length=100, blank=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(cantidad__lte=10), name='historial_lote_capacidad')]
