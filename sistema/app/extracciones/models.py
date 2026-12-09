from django.db import models
from config.models import Auditable, RegistroInmutable
from django.db.models import Q


class Provincia(Auditable):
    id_provincia = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    # 'cubre': nulo porque el alta del Transportista es P-09. Un Transportista por provincia (S07).
    id_usuario = models.ForeignKey(
        'usuarios.Usuario', db_column='id_usuario', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='provincias_cubiertas',
    )

    class Meta:
        db_table = 'provincia'

    def __str__(self):
        return self.nombre


class CentroDeExtraccion(Auditable):
    """D-45 (P-27 provisorio): el Administrativo los da de alta y los edita. D-48: no se borran (los Turnos los
    referencian); se desactivan con una marca con fecha, no un estado (el LEL, S10, no define estados del Centro).
    El nombre es CT para distinguirlos en las pantallas; el LEL (S10) no define atributos."""
    id_centro = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150, default="")
    ubicacion = models.CharField(max_length=255)
    # CT de mapa (P-27 sigue abierto): par opcional; nunca se deriva de `ubicacion` ni se geocodifica.
    lat = models.FloatField(null=True, blank=True)
    lon = models.FloatField(null=True, blank=True)
    id_provincia = models.ForeignKey('extracciones.Provincia', db_column='id_provincia', on_delete=models.PROTECT)
    # D-48 (P-72 provisorio): con fecha, el Centro no se ofrece para Turnos nuevos; se conserva con su historial.
    fecha_desactivacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'centro_de_extraccion'
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(lat__isnull=True, lon__isnull=True)
                    | Q(lat__isnull=False, lon__isnull=False,
                        lat__gte=-90, lat__lte=90, lon__gte=-180, lon__lte=180)
                ),
                name='centro_coordenadas_opcionales_validas',
            ),
        ]

    def __str__(self):
        return self.etiqueta

    @property
    def etiqueta(self):
        """Cómo se muestra en pantallas y documentos: nombre y dirección (o solo la dirección si no hay nombre)."""
        if self.nombre and self.nombre != self.ubicacion:
            return f"{self.nombre} - {self.ubicacion}"
        return self.ubicacion


class Turno(Auditable):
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


class Muestra(Auditable):

    @property
    def es_insuficiente(self):
        """E18: None significa volumen todavía desconocido (P-02)."""
        return None if self.volumen_ml is None else self.volumen_ml < 2

    def es_pompe_urgente(self, *, fecha_referencia):
        """E19: el llamador elige explícitamente cuándo evaluar; no resuelve zona 10."""
        from estudios.reglas import es_pompe_urgente
        return es_pompe_urgente(self.id_turno.id_estudio, fecha_referencia=fecha_referencia)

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
    # ESC-50 / D-46 (P-17 provisorio): la Facility informa que la Muestra es inutilizable y el Administrativo lo
    # registra. Es una marca, no un estado logístico: la Muestra conserva dónde estaba.
    fecha_inutilizable = models.DateTimeField(null=True, blank=True)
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

    class Meta:
        db_table = 'muestra'
        constraints = [models.CheckConstraint(condition=models.Q(estado_logistico__in=[
            'Listo para retirar', 'En transporte al laboratorio central',
            'Recibida en laboratorio central', 'En viaje a la Facility de secuenciación',
            'Siendo procesado en la Facility de secuenciación',
        ]), name='muestra_estado_valido')]

    def __str__(self):
        return f"Muestra {self.id_muestra}"


class CambioEstadoMuestra(RegistroInmutable):
    """CT de fase 02: historial de mutaciones conocidas, sin inventar disparadores."""
    muestra = models.ForeignKey(Muestra, on_delete=models.PROTECT, related_name='historial_estados')
    estado = models.CharField(max_length=100, choices=Muestra.EstadoLogistico.choices)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(estado__in=Muestra.EstadoLogistico.values), name='historial_muestra_estado_valido')]


class CalendarioFeriados(Auditable):
    """Copia local del calendario oficial de feriados por año (argentina.gob.ar; 2026-12-07, instrucción del
    usuario). Conserva lo último descargado para seguir funcionando si el sitio no responde.
    `feriados`: lista de {"fecha": aaaa-mm-dd, "nombre", "tipo"}; qué tipos bloquean turnos está en calendario.py.
    `publicado=False`: el sitio todavía no publicó ese año."""
    anio = models.PositiveSmallIntegerField(primary_key=True)
    feriados = models.JSONField(default=list)
    publicado = models.BooleanField(default=False)
    simulado = models.BooleanField(default=False)
    actualizado_en = models.DateTimeField(null=True, blank=True)   # última descarga exitosa
    ultimo_intento = models.DateTimeField(null=True, blank=True)   # último intento, exitoso o no

    class Meta:
        db_table = 'calendario_feriados'

    def __str__(self):
        return f"Feriados {self.anio}"
