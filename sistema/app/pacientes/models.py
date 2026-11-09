from django.db import models
from usuarios.models import Usuario, Persona


class Paciente(models.Model):
    id_paciente = models.AutoField(primary_key=True)
    fecha_nacimiento = models.DateField()
    resumen_historia_clinica = models.TextField()
    tipo_sospecha = models.CharField(max_length=100)
    id_usuario = models.ForeignKey(Usuario, db_column='id_usuario', on_delete=models.PROTECT)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'paciente'

    def __str__(self):
        return f"Paciente {self.id_paciente}"


class Familiar(models.Model):
    id_familiar = models.AutoField(primary_key=True)
    parentesco = models.CharField(max_length=100)
    id_paciente = models.ForeignKey(Paciente, db_column='id_paciente', on_delete=models.CASCADE)
    id_persona = models.OneToOneField(Persona, db_column='id_persona', on_delete=models.CASCADE)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'familiar'

    def __str__(self):
        return f"Familiar {self.id_familiar}"


class Familiograma(models.Model):
    id_familiograma = models.AutoField(primary_key=True)
    archivo_pdf = models.FileField(upload_to='familiogramas/')
    fecha_generacion = models.DateTimeField()
    desactualizado = models.BooleanField(default=False)
    id_paciente = models.ForeignKey(Paciente, db_column='id_paciente', on_delete=models.CASCADE)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'familiograma'
