from django.db import models
from config.models import Auditable
from usuarios.models import Usuario, Persona


class Paciente(Auditable):
    id_paciente = models.AutoField(primary_key=True)
    fecha_nacimiento = models.DateField()
    resumen_historia_clinica = models.TextField()
    tipo_sospecha = models.CharField(max_length=100)
    id_usuario = models.ForeignKey(Usuario, db_column='id_usuario', on_delete=models.PROTECT)
    # CT D-30/P-43: permite autorizar la primera precarga clínica sin convertirlo en alcance general del padrón.
    id_medico_alta = models.ForeignKey(Usuario, db_column='id_medico_alta', null=True, blank=True,
                                       on_delete=models.PROTECT, related_name='pacientes_dados_de_alta')
    # CT-01 (versiones, plans/features/pacientes/plan-familiograma.md): se incrementa con cada cambio de la
    # Información familiar (O46). Un Familiograma es actual solo si se generó con esta versión (D-11).
    version_informacion_familiar = models.PositiveIntegerField(default=0)
    # Feature 10 (S04, Análisis §2.2, modelo_datos fila 12, P-29 provisorio; pacientes/tutor.py): correo del padre,
    # madre o tutor del Paciente menor. El Tutor no tiene cuenta ni Persona (D-22, 06-pacientes §3.4). Nulo para el
    # mayor de edad. No es único: dos hermanos pueden compartir Tutor.
    correo_tutor = models.EmailField(max_length=254, null=True, blank=True)

    class Meta:
        db_table = 'paciente'

    def __str__(self):
        return f"Paciente {self.id_paciente}"


class Familiar(Auditable):
    id_familiar = models.AutoField(primary_key=True)
    # O46: parentesco, nombre (Persona), Síntomas (Manifiesta) y diagnóstico conocido (TieneUnDiagnosticoConocidoDe).
    # `parentesco` guarda la etiqueta del catálogo del Módulo de familiograma y `codigo_parentesco` su id (1–15).
    parentesco = models.CharField(max_length=100)
    id_paciente = models.ForeignKey(Paciente, db_column='id_paciente', on_delete=models.CASCADE)
    id_persona = models.OneToOneField(Persona, db_column='id_persona', on_delete=models.CASCADE)
    # CT: datos que pide el contrato del módulo (CONTRATO_API.md §6) y no están en O46. Opcionales (GenLab §9.3).
    codigo_parentesco = models.PositiveSmallIntegerField(null=True, blank=True)
    sexo = models.CharField(max_length=20, null=True, blank=True)
    edad = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    fallecido = models.BooleanField(default=False)

    class Meta:
        db_table = 'familiar'

    def __str__(self):
        return f"Familiar {self.id_familiar}"


class Familiograma(Auditable):
    """Representación de la Información familiar generada por el Módulo de familiograma (O22, S14, ESC-04/66).

    P-34 (a, provisoria): `archivo_pdf` guarda el SVG del módulo; el nombre del campo no se cambia (CT-03).
    CT-01 (versiones): se conserva el historial; es actual si no está desactualizado y `version_origen` coincide con
    `Paciente.version_informacion_familiar` (D-11).
    """
    id_familiograma = models.AutoField(primary_key=True)
    archivo_pdf = models.FileField(upload_to='familiogramas/')
    fecha_generacion = models.DateTimeField()
    desactualizado = models.BooleanField(default=False)
    id_paciente = models.ForeignKey(Paciente, db_column='id_paciente', on_delete=models.CASCADE)
    version_origen = models.PositiveIntegerField(default=0)
    tipo_contenido = models.CharField(max_length=50, default='image/svg+xml')
    advertencias = models.JSONField(default=list, blank=True)
    simulado = models.BooleanField(default=False)

    class Meta:
        db_table = 'familiograma'
