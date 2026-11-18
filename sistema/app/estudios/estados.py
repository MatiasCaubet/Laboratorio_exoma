from django.db import models


class EstadoEstudio(models.TextChoices):
    CREADO = "Creado", "Creado"
    POR_PAGAR = "Por pagar", "Por pagar"
    PENDIENTE_AUTORIZACION = "Pendiente de autorización", "Pendiente de autorización"
    TURNO_SACADO = "Turno sacado", "Turno sacado"
    LISTO_PARA_RETIRAR = "Listo para retirar", "Listo para retirar"
    EN_VIAJE = "En viaje a la Facility de secuenciación", "En viaje a la Facility de secuenciación"
    PROCESANDO = "Siendo procesado en la Facility de secuenciación", "Siendo procesado en la Facility de secuenciación"
    DATOS_RECIBIDOS = "Datos crudos recibidos desde la Facility de secuenciación", "Datos crudos recibidos desde la Facility de secuenciación"
    EN_ANALISIS = "En análisis de un bioinformático", "En análisis de un bioinformático"
    INFORMADO = "Informado", "Informado"


class ResultadoEstudio(models.TextChoices):
    """O38 (Firme) y Modelo conceptual v1.1, entidad 10: positivo o negativo, aun sin variantes."""
    POSITIVO = "Positivo", "Positivo"
    NEGATIVO = "Negativo", "Negativo"


class TipoSintoma(models.TextChoices):
    CARDINAL = "Cardinal", "Cardinal"
    SECUNDARIO = "Secundario", "Secundario"
