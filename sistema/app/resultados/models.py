from django.db import models
from config.models import Auditable


class Informe(Auditable):
    id_informe = models.AutoField(primary_key=True)
    archivo_pdf = models.FileField(upload_to='informes/')
    fecha_publicacion = models.DateTimeField()
    id_estudio = models.ForeignKey('estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT)

    class Meta:
        db_table = 'informe'

    def __str__(self):
        return f"Informe {self.id_informe}"