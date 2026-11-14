from django.db import models


class Informe(models.Model):
    id_informe = models.AutoField(primary_key=True)
    archivo_pdf = models.FileField(upload_to='informes/')
    fecha_publicacion = models.DateTimeField()
    id_estudio = models.ForeignKey('estudios.Estudio', db_column='id_estudio', on_delete=models.PROTECT)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'informe'

    def __str__(self):
        return f"Informe {self.id_informe}"