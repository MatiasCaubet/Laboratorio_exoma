from django.db import models
from config.models import Auditable, RegistroInmutable
from .estados import EstadoEstudio, ResultadoEstudio, TipoSintoma
from usuarios.models import Usuario
from pacientes.models import Paciente, Familiar


class Sintoma(models.Model):
    sctid = models.CharField(max_length=50, primary_key=True)
    termino_preferido = models.CharField(max_length=255)
    publicacion = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = 'sintoma'


class Patologia(Auditable):
    id_patologia = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=255)

    class Meta:
        db_table = 'patologia'


class Gen(models.Model):
    id_gen = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = 'gen'
        constraints = [
            models.UniqueConstraint(fields=['nombre'], name='gen_nombre_unico'),
        ]


class Variante(models.Model):
    id_variante = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=255)
    id_gen = models.ForeignKey(Gen, db_column='id_gen', on_delete=models.PROTECT)

    class Meta:
        db_table = 'variante'
        # Fase 11 (CT): `nombre` guarda el identificador completo GEN:c.… de Apigen; get_or_create seguro.
        constraints = [models.UniqueConstraint(fields=['nombre', 'id_gen'], name='variante_unica_por_gen')]


class Estudio(Auditable):
    id_estudio = models.AutoField(primary_key=True)
    estado = models.CharField(max_length=100, choices=EstadoEstudio.choices)
    solicita_hallazgos_secundarios = models.BooleanField(default=False)
    modalidad_economica = models.CharField(max_length=100, null=True, blank=True)
    resultado = models.CharField(max_length=100, null=True, blank=True, choices=ResultadoEstudio.choices)
    archivo_datos_crudos = models.FileField(upload_to='estudios/datos_crudos/', null=True, blank=True)
    fecha_recepcion_datos_crudos = models.DateTimeField(null=True, blank=True)
    id_usuario = models.ForeignKey(Usuario, db_column='id_usuario', on_delete=models.PROTECT, related_name='estudios_solicitados')
    id_paciente = models.ForeignKey(Paciente, db_column='id_paciente', on_delete=models.PROTECT)
    id_bioinformatico = models.ForeignKey(Usuario, db_column='id_bioinformatico', null=True, blank=True, on_delete=models.SET_NULL, related_name='estudios_tomados')
    id_obra_social = models.ForeignKey('gestion_economica.ObraSocial', db_column='id_obra_social', null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        db_table = 'estudio'
        constraints = [models.CheckConstraint(condition=models.Q(estado__in=EstadoEstudio.values), name='estudio_estado_valido')]


class CambioDeEstado(RegistroInmutable):
    id_cambio = models.AutoField(primary_key=True)
    estado = models.CharField(max_length=100, choices=EstadoEstudio.choices)
    id_estudio = models.ForeignKey(Estudio, db_column='id_estudio', on_delete=models.CASCADE)

    class Meta:
        db_table = 'cambio_de_estado'
        constraints = [models.CheckConstraint(condition=models.Q(estado__in=EstadoEstudio.values), name='cambio_estado_valido')]


class Reanalisis(Auditable):
    id_reanalisis = models.AutoField(primary_key=True)
    id_estudio = models.ForeignKey(Estudio, db_column='id_estudio', on_delete=models.CASCADE)

    class Meta:
        db_table = 'reanalisis'


class SeCaracteriza(models.Model):
    id = models.AutoField(primary_key=True)
    id_patologia = models.ForeignKey(Patologia, db_column='id_patologia', on_delete=models.CASCADE)
    id_sintoma = models.ForeignKey(Sintoma, db_column='id_sintoma', to_field='sctid', on_delete=models.CASCADE)
    tipo = models.CharField(max_length=50, choices=TipoSintoma.choices)

    class Meta:
        db_table = 'se_caracteriza'
        unique_together = ('id_patologia', 'id_sintoma')
        constraints = [
            models.CheckConstraint(condition=models.Q(tipo__in=TipoSintoma.values), name='tipo_sintoma_valido'),
            # Ajuste 19 (O11, O18, S08 I3): como máximo un síntoma Cardinal por patología.
            # "Exactamente uno" lo valida el servicio: la base no puede exigir que exista.
            models.UniqueConstraint(
                fields=['id_patologia'], condition=models.Q(tipo='Cardinal'),
                name='se_caracteriza_un_solo_cardinal_por_patologia',
            ),
        ]


class SeAsocia(models.Model):
    id = models.AutoField(primary_key=True)
    id_patologia = models.ForeignKey(Patologia, db_column='id_patologia', on_delete=models.CASCADE)
    id_gen = models.ForeignKey(Gen, db_column='id_gen', on_delete=models.CASCADE)

    class Meta:
        db_table = 'se_asocia'
        unique_together = ('id_patologia', 'id_gen')


class Investiga(models.Model):
    id = models.AutoField(primary_key=True)
    id_estudio = models.ForeignKey(Estudio, db_column='id_estudio', on_delete=models.CASCADE)
    id_patologia = models.ForeignKey(Patologia, db_column='id_patologia', on_delete=models.CASCADE)

    class Meta:
        db_table = 'investiga'
        unique_together = ('id_estudio', 'id_patologia')


class Incluye(models.Model):
    id = models.AutoField(primary_key=True)
    id_estudio = models.ForeignKey(Estudio, db_column='id_estudio', on_delete=models.CASCADE)
    id_gen = models.ForeignKey(Gen, db_column='id_gen', on_delete=models.CASCADE)
    agregado_por_medico = models.BooleanField(default=False)
    es_hallazgo_secundario = models.BooleanField(default=False)  # CT: divergencia 2 fase 07

    class Meta:
        db_table = 'incluye'
        unique_together = ('id_estudio', 'id_gen')


class SeRegistran(models.Model):
    id = models.AutoField(primary_key=True)
    id_estudio = models.ForeignKey(Estudio, db_column='id_estudio', on_delete=models.CASCADE)
    id_variante = models.ForeignKey(Variante, db_column='id_variante', on_delete=models.CASCADE)
    clasificacion = models.CharField(max_length=100)

    class Meta:
        db_table = 'se_registran'
        unique_together = ('id_estudio', 'id_variante')


class Presentar(models.Model):
    id = models.AutoField(primary_key=True)
    id_paciente = models.ForeignKey(Paciente, db_column='id_paciente', on_delete=models.CASCADE)
    id_sintoma = models.ForeignKey(Sintoma, db_column='id_sintoma', to_field='sctid', on_delete=models.CASCADE)

    class Meta:
        db_table = 'presentar'
        unique_together = ('id_paciente', 'id_sintoma')


class Manifiesta(models.Model):
    id = models.AutoField(primary_key=True)
    id_familiar = models.ForeignKey(Familiar, db_column='id_familiar', on_delete=models.CASCADE)
    id_sintoma = models.ForeignKey(Sintoma, db_column='id_sintoma', to_field='sctid', on_delete=models.CASCADE)

    class Meta:
        db_table = 'manifiesta'
        unique_together = ('id_familiar', 'id_sintoma')


class DiagnosticoPresuntivo(models.Model):
    id = models.AutoField(primary_key=True)
    id_paciente = models.ForeignKey(Paciente, db_column='id_paciente', on_delete=models.CASCADE)
    id_patologia = models.ForeignKey(Patologia, db_column='id_patologia', on_delete=models.CASCADE)

    class Meta:
        db_table = 'diagnostico_presuntivo'
        unique_together = ('id_paciente', 'id_patologia')


class DiagnosticoPresuntivoGen(models.Model):
    """D-30: instantánea de los Genes obligatorios registrados para cada Diagnóstico presuntivo."""
    id = models.AutoField(primary_key=True)
    id_diagnostico = models.ForeignKey(DiagnosticoPresuntivo, db_column='id_diagnostico', on_delete=models.CASCADE,
                                       related_name='genes')
    id_gen = models.ForeignKey(Gen, db_column='id_gen', on_delete=models.PROTECT)

    class Meta:
        db_table = 'diagnostico_presuntivo_gen'
        unique_together = ('id_diagnostico', 'id_gen')


class TieneUnDiagnosticoConocidoDe(models.Model):
    id = models.AutoField(primary_key=True)
    id_familiar = models.ForeignKey(Familiar, db_column='id_familiar', on_delete=models.CASCADE)
    id_patologia = models.ForeignKey(Patologia, db_column='id_patologia', on_delete=models.CASCADE)

    class Meta:
        db_table = 'tiene_un_diagnostico_conocido_de'
        unique_together = ('id_familiar', 'id_patologia')
