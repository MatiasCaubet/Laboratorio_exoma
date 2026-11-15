from django.db import models
from config.models import Auditable


class Aviso(Auditable):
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

    class Meta:
        db_table = 'aviso'

    def __str__(self):
        return f"Aviso {self.id_aviso}: {self.evento}"