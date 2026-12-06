from django.db import models
from django.utils import timezone
from config.models import Auditable


class Informe(Auditable):
    id_informe = models.AutoField(primary_key=True)
    archivo_pdf = models.FileField(upload_to='informes/')
    fecha_publicacion = models.DateTimeField(default=timezone.now)
    id_estudio = models.ForeignKey('estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT)

    class Meta:
        db_table = 'informe'
        # Fase 11 (CT): un Informe por Estudio; corrección o reemisión sin definir (zona 20).
        constraints = [models.UniqueConstraint(fields=['id_estudio'], name='informe_unico_por_estudio')]

    def __str__(self):
        return f"Informe {self.id_informe}"