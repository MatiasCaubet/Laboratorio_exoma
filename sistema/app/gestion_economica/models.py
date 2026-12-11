from django.db import models
from django.utils import timezone
from datetime import timedelta
from config.models import Auditable, RegistroInmutable


def default_vencimiento_cupon():
    """Callable para default de fecha_vencimiento: 30 días desde ahora."""
    return timezone.now() + timedelta(days=30)


class ObraSocial(models.Model):
    id_obra_social = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    # Dato de catálogo del módulo 6, SIN lógica de cobro (ajuste 2; D-25, P-06).
    # Puede ser nulo si el catálogo del módulo de obras sociales no lo informa.
    porcentaje_cobertura = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    # Id del catálogo externo del módulo de obras sociales (Grupo 9), p. ej. "sim-os-001".
    id_externo = models.CharField(max_length=100, unique=True, null=True, blank=True,
                                  help_text="Id del catálogo externo del módulo de obras sociales (Grupo 9).")

    class Meta:
        db_table = 'obra_social'

    def __str__(self):
        return self.nombre


class Presupuesto(Auditable):
    id_presupuesto = models.AutoField(primary_key=True)
    importe = models.DecimalField(max_digits=12, decimal_places=2)
    id_estudio = models.ForeignKey('estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT)
    # D-43: con el plazo de pago vencido (D-40) el Paciente puede pedir un plazo nuevo una sola vez o desistir
    # del Estudio. Desistir es una marca, no un estado del Estudio; no borra Presupuesto, Pago ni Cupón.
    fecha_renovacion_plazo = models.DateTimeField(null=True, blank=True)
    fecha_desistimiento = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'presupuesto'

    def __str__(self):
        return f"Presupuesto {self.id_presupuesto}"


class Cupon(Auditable):
    """Cada fila es UNA unidad de cupón (D-19); el grupo se deriva por porcentaje."""
    id_cupon = models.AutoField(primary_key=True)
    # CT (ajuste 6): identificador de la unidad para validarla y marcarla como usada.
    # El PDF no define su formato.
    codigo = models.CharField(max_length=50, unique=True)
    porcentaje_descuento = models.DecimalField(max_digits=5, decimal_places=2)
    # Vencimiento a 30 días (P-07, contrato Grupo 4).
    fecha_vencimiento = models.DateTimeField(default=default_vencimiento_cupon)
    # Estado del cupón según contrato Grupo 4: disponible -> medico -> paciente -> usado
    ESTADO_CHOICES = [
        ('disponible', 'Disponible'),
        ('medico', 'Médico'),
        ('paciente', 'Paciente'),
        ('usado', 'Usado'),
    ]
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='disponible')
    # 'crea': el Gerente que lo crea.
    id_usuario = models.ForeignKey(
        'usuarios.Usuario', db_column='id_usuario', on_delete=models.PROTECT,
        related_name='cupones_creados',
    )
    # Asignar no es aplicar. Cada unidad tiene 0..1 médico y 0..1 paciente (ajuste 7; CT-06, CT-07).
    id_medico = models.ForeignKey(
        'usuarios.Usuario', db_column='id_medico', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='cupones_asignados_como_medico',
    )
    id_paciente = models.ForeignKey(
        'pacientes.Paciente', db_column='id_paciente', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='cupones_asignados',
    )

    class Meta:
        db_table = 'cupon'

    def __str__(self):
        return self.codigo


class Pago(Auditable):
    """Pago particular. Una Autorizada se considera pagada (E04) y no genera Pago.
    Es 0..N por Estudio y nunca se borra (O25, D-16)."""
    id_pago = models.AutoField(primary_key=True)
    importe = models.DecimalField(max_digits=12, decimal_places=2)
    # Significado de `origen` pendiente de definir con el equipo (ajuste 3).
    origen = models.CharField(max_length=100)
    id_estudio = models.ForeignKey('estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT)
    cuotas_totales = models.PositiveIntegerField(default=1)
    # 'aplicar': cada cupón se aplica a lo sumo una vez (UNIQUE, CT-07).
    # Que un Pago admita un solo cupón es una hipótesis (Modelo v1.1 R22).
    id_cupon = models.OneToOneField(
        Cupon, db_column='id_cupon', null=True, blank=True, on_delete=models.PROTECT,
    )

    class Meta:
        db_table = 'pago'

    def __str__(self):
        return f"Pago {self.id_pago}"


class Autorizacion(Auditable):
    """0..N por Estudio, para no perder la historia Rechazada -> Autorizada (ajuste 5)."""

    class Resultado(models.TextChoices):
        AUTORIZADA = 'Autorizada', 'Autorizada'
        RECHAZADA = 'Rechazada', 'Rechazada'

    id_autorizacion = models.AutoField(primary_key=True)
    resultado = models.CharField(max_length=50, choices=Resultado.choices)
    id_estudio = models.ForeignKey('estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT)
    # Vínculo opcional a la Solicitud de cobertura. Las decisiones registradas
    # antes de este campo (flujo viejo) quedan en NULL.
    id_solicitud = models.ForeignKey(
        'gestion_economica.Solicitud', db_column='id_solicitud',
        null=True, blank=True, on_delete=models.PROTECT,
    )
    # Datos congelados al momento de la decisión, para no depender de que la
    # Solicitud vinculada cambie después (p. ej. al autorizar se borra el motivo
    # y se pone el porcentaje).
    porcentaje_cobertura = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    motivo_rechazo = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'autorizacion'
        constraints = [models.CheckConstraint(condition=models.Q(resultado__in=['Autorizada', 'Rechazada']), name='autorizacion_resultado_valido')]

    def __str__(self):
        return f"Autorizacion {self.id_autorizacion}: {self.resultado}"


class RegistroFinanciero(RegistroInmutable):
    """O26: operación y fuente; no fija monto de cobertura ni resuelve P-06."""
    pago = models.OneToOneField(Pago, null=True, blank=True, on_delete=models.PROTECT)
    autorizacion = models.OneToOneField(Autorizacion, null=True, blank=True, on_delete=models.PROTECT)
    obra_social = models.ForeignKey(ObraSocial, null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=(models.Q(pago__isnull=False, autorizacion__isnull=True, obra_social__isnull=True)
                       | models.Q(pago__isnull=True, autorizacion__isnull=False, obra_social__isnull=False)),
            name='registro_financiero_fuente_unica',
        )]


class MPPreference(Auditable):
    id_preferencia = models.AutoField(primary_key=True)
    id_estudio = models.ForeignKey('estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT)
    preference_id = models.CharField(max_length=100, unique=True)
    init_point = models.URLField()
    cuotas = models.PositiveIntegerField(default=1)
    cupon_codigo = models.CharField(max_length=50, null=True, blank=True)
    importe_neto_usd = models.DecimalField(max_digits=12, decimal_places=2)
    importe_neto_ars = models.DecimalField(max_digits=12, decimal_places=2)
    cotizacion_usd_ars = models.DecimalField(max_digits=12, decimal_places=4)
    estado = models.CharField(max_length=20, choices=[
        ('pendiente', 'Pendiente'),
        ('aprobado', 'Aprobado'),
        ('rechazado', 'Rechazado'),
    ], default='pendiente')
    mp_payment_id = models.CharField(max_length=100, null=True, blank=True)
    # external_reference único por preferencia («<id_estudio>:<token>»): el pago identifica sin ambigüedad la
    # preferencia que se pagó, aunque el Estudio tenga varias (p. ej. con y sin cupón).
    external_reference = models.CharField(max_length=100, unique=True, null=True, blank=True)

    class Meta:
        db_table = 'mp_preference'


class MPWebhookEvent(Auditable):
    mp_event_id = models.CharField(max_length=100, unique=True)
    payload = models.JSONField()
    procesado = models.BooleanField(default=False)

    class Meta:
        db_table = 'mp_webhook_event'


class FacturaEmitida(Auditable):
    id_factura = models.AutoField(primary_key=True)
    id_pago = models.OneToOneField(Pago, db_column='id_pago', on_delete=models.PROTECT)
    cae = models.CharField(max_length=100)
    vto_cae = models.DateField()
    numero_comprobante = models.CharField(max_length=50)
    xml_request = models.TextField()
    xml_response = models.TextField()
    estado = models.CharField(max_length=20, choices=[
        ('emitida', 'Emitida'),
        ('error', 'Error'),
    ], default='emitida')

    class Meta:
        db_table = 'factura_emitida'


class ComprobanteARCA(Auditable):
    id_comprobante = models.AutoField(primary_key=True)
    pago = models.OneToOneField(Pago, on_delete=models.PROTECT, related_name='comprobante_arca')
    estudio = models.ForeignKey('estudios.Estudio', on_delete=models.PROTECT)
    tipo_comprobante = models.PositiveSmallIntegerField(default=11)
    punto_venta = models.PositiveIntegerField(default=1)
    numero_comprobante = models.PositiveIntegerField(null=True, blank=True)
    cae = models.CharField(max_length=14, blank=True, default='')
    vencimiento_cae = models.DateField(null=True, blank=True)
    importe_usd = models.DecimalField(max_digits=12, decimal_places=2)
    cotizacion_usd = models.DecimalField(max_digits=12, decimal_places=6, default=1)
    importe_ars = models.DecimalField(max_digits=14, decimal_places=2)
    estado = models.CharField(max_length=25, choices=[
        ('pendiente', 'pendiente'),
        ('emitido', 'emitido'),
        ('rechazado', 'rechazado'),
        ('pendiente_reintento', 'pendiente_reintento'),
    ], default='pendiente')
    respuesta_raw = models.TextField(blank=True, default='')
    intento_enviado = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'comprobante_arca'


class SolicitudEstado(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente'
    AUTORIZADA = 'autorizada', 'Autorizada'
    RECHAZADA = 'rechazada', 'Rechazada'
    DESISTIDA = 'desistida', 'Desistida'
    EN_RECLAMO = 'en_reclamo', 'En reclamo'


class Solicitud(Auditable):
    """Seguimiento de la solicitud de cobertura de obra social (Feature 7).

    Tabla propia, referencia al Estudio mediante referencia_externa = id_estudio.
    Sin estados nuevos en Estudio. El ciclo de vida es:
    pendiente -> autorizada / rechazada / desistida; rechazada -> en_reclamo (reclamo).
    """
    id_solicitud = models.AutoField(primary_key=True)
    referencia_externa = models.ForeignKey(
        'estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT,
        help_text='id del Estudio al que se refiere esta solicitud',
    )
    id_solicitud_externa = models.CharField(
        max_length=100, null=True, blank=True,
        help_text='id de la solicitud en la API externa de obras sociales',
    )
    id_obra_social = models.ForeignKey(
        'gestion_economica.ObraSocial', db_column='id_obra_social', on_delete=models.PROTECT,
    )
    numero_afiliado = models.CharField(max_length=100)
    estado = models.CharField(max_length=50, choices=SolicitudEstado.choices,
                              default=SolicitudEstado.PENDIENTE)
    url_autorizar = models.URLField(null=True, blank=True)
    url_rechazar = models.URLField(null=True, blank=True)
    porcentaje_cobertura = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        help_text='Porcentaje de cobertura devuelto por el módulo al autorizar.',
    )
    motivo_rechazo = models.TextField(null=True, blank=True,
                                      help_text='Motivo del rechazo (D-25).')
    archivo_demanda = models.FileField(
        upload_to='solicitudes/demandas/', blank=True,
        help_text='PDF del reclamo cargado por el Paciente (commit 7b).',
    )
    demanda_presentada_en = models.DateTimeField(
        null=True, blank=True,
        help_text='Fecha en que el Administrativo presentó la demanda (commit 7d).',
    )

    class Meta:
        db_table = 'solicitud'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(estado__in=[c[0] for c in SolicitudEstado.choices]),
                name='solicitud_estado_valido',
            ),
            # Una sola solicitud pendiente o en_reclamo por Estudio (bloqueo previo a D-32, Feature 8).
            models.UniqueConstraint(
                fields=['referencia_externa'],
                condition=models.Q(estado__in=['pendiente', 'en_reclamo']),
                name='una_solicitud_pendiente_o_en_reclamo_por_estudio',
            ),
        ]

    def __str__(self):
        return f"Solicitud {self.id_solicitud}: {self.estado}"



