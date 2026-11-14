from django.db import models
from django.db.models import Q


class Provincia(models.Model):
    id_provincia = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    # 'cubre': nulo porque el alta del Transportista es P-09. Un Transportista por provincia (S07).
    id_usuario = models.ForeignKey(
        'usuarios.Usuario', db_column='id_usuario', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='provincias_cubiertas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'provincia'

    def __str__(self):
        return self.nombre


class CentroDeExtraccion(models.Model):
    """Alta, mantenimiento y dirección: P-27."""
    id_centro = models.AutoField(primary_key=True)
    ubicacion = models.CharField(max_length=255)
    id_provincia = models.ForeignKey('extracciones.Provincia', db_column='id_provincia', on_delete=models.PROTECT)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'centro_de_extraccion'

    def __str__(self):
        return self.ubicacion


class Turno(models.Model):
    """Bloques de 15 min, lunes a viernes de 9 a 18, sin feriados (O30, V07).
    Esas reglas de calendario se validan en el servicio, no en el model."""
    id_turno = models.AutoField(primary_key=True)
    fecha_hora = models.DateTimeField()
    indicaciones = models.TextField(blank=True)
    cancelado = models.BooleanField(default=False)
    inasistencia = models.BooleanField(default=False)
    id_estudio = models.ForeignKey('estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT)
    id_centro_de_extraccion = models.ForeignKey(
        CentroDeExtraccion, db_column='id_centro_de_extraccion', on_delete=models.PROTECT,
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'turno'
        constraints = [
            # cancelado e inasistencia son excluyentes (ajuste 11; D-16, P-10).
            models.CheckConstraint(
                condition=~(Q(cancelado=True) & Q(inasistencia=True)),
                name='turno_cancelado_e_inasistencia_excluyentes',
            ),
            # Una persona por turno y centro (CT-04/CT-05). CT: al cancelar se libera el horario.
            models.UniqueConstraint(
                fields=['id_centro_de_extraccion', 'fecha_hora'],
                condition=Q(cancelado=False),
                name='turno_unico_por_centro_y_horario_activo',
            ),
        ]

    def __str__(self):
        return f"Turno {self.id_turno}"


class Muestra(models.Model):

    class EstadoLogistico(models.TextChoices):
        # O33 (docs/guias/modelo_datos.md, §2). "Insuficiente" NO es un estado:
        # se deriva de volumen_ml < 2 (E18).
        LISTO_PARA_RETIRAR = 'Listo para retirar', 'Listo para retirar'
        EN_TRANSPORTE = 'En transporte al laboratorio central', 'En transporte al laboratorio central'
        RECIBIDA = 'Recibida en laboratorio central', 'Recibida en laboratorio central'
        EN_VIAJE_FACILITY = (
            'En viaje a la Facility de secuenciación', 'En viaje a la Facility de secuenciación',
        )
        PROCESANDO_FACILITY = (
            'Siendo procesado en la Facility de secuenciación',
            'Siendo procesado en la Facility de secuenciación',
        )

    id_muestra = models.AutoField(primary_key=True)
    # Nulo hasta que se carga (P-02).
    volumen_ml = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    estado_logistico = models.CharField(max_length=100, choices=EstadoLogistico.choices)
    fecha_recogida = models.DateTimeField(null=True, blank=True)
    fecha_llegada_central = models.DateTimeField(null=True, blank=True)
    # 'se obtiene'. Una muestra inutilizable se resuelve con un nuevo Turno y una nueva Muestra (V19).
    id_turno = models.ForeignKey(Turno, db_column='id_turno', on_delete=models.PROTECT)
    # 'traslada': FK nula, obligatoria al registrar la recogida (ajuste 9; D-18, ESC-72).
    id_transportista = models.ForeignKey(
        'usuarios.Usuario', db_column='id_transportista', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='muestras_trasladadas',
    )
    # 'agrupa': una Muestra va a un solo lote (CT-04). Se asigna al registrar la llegada (D-18).
    id_sample_set = models.ForeignKey(
        'logistica.SampleSet', db_column='id_sample_set', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='muestras',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'muestra'

    def __str__(self):
        return f"Muestra {self.id_muestra}"