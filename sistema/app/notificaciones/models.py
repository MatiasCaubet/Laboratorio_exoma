from django.db import models
from config.models import Auditable


class Aviso(Auditable):
    """O41: un aviso por correo a un Usuario. Desde 2026-12-09 (CT, plan-avisos-completos.md) registra también el
    resultado del pedido al módulo de avisos: `enviado` (el módulo lo aceptó; no afirma entrega) o `fallido`, para
    poder reintentarlo con la misma clave. «Mis avisos» muestra también los fallidos (O41, ESC-48), salvo los
    reemplazados por un envío posterior."""

    class Estado(models.TextChoices):
        ENVIADO = 'enviado', 'Enviado'
        FALLIDO = 'fallido', 'Fallido'
        # Un envío posterior lo reemplazó (p. ej., el reenvío de credenciales con otra clave): ya no está pendiente.
        REEMPLAZADO = 'reemplazado', 'Reemplazado'

    id_aviso = models.AutoField(primary_key=True)
    evento = models.CharField(max_length=100)
    canal = models.CharField(max_length=50)
    fecha_envio = models.DateTimeField()
    # 'se envía'
    id_usuario = models.ForeignKey(
        'usuarios.Usuario', db_column='id_usuario', on_delete=models.PROTECT, related_name='avisos',
    )
    # 'relacionado': 0..1 Estudio (ajuste 13; V16, O41).
    id_estudio = models.ForeignKey(
        'estudios.Estudio', db_column='id_estudio', null=True, blank=True, on_delete=models.SET_NULL,
    )
    # CT (2026-12-09): estado del pedido y datos para reintentarlo. El contenido no se guarda cuando lleva datos
    # sensibles (credenciales iniciales: `guardar_contenido=False`); esos avisos se resuelven con el reenvío propio.
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.ENVIADO)
    clave = models.CharField(max_length=150, blank=True, default='')
    asunto = models.CharField(max_length=200, blank=True, default='')
    mensaje = models.TextField(blank=True, default='')
    correos_copia = models.JSONField(default=list, blank=True)
    error = models.CharField(max_length=200, blank=True, default='')
    intentos = models.PositiveIntegerField(default=1)
    fecha_ultimo_intento = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'aviso'
        indexes = [models.Index(fields=['estado', 'clave'], name='aviso_estado_clave')]

    def __str__(self):
        return f"Aviso {self.id_aviso}: {self.evento}"
