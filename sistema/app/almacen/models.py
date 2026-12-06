"""Almacén de datos del tablero de la Dirección (D-41; instrucción del usuario del 2026-12-06). Esquema estrella.

CT: se llena solo con el ETL de `almacen/etl.py`, que lee la base operativa y reemplaza estas tablas. Nada del core
escribe acá y el tablero no lee la base operativa. Las tablas `dw_*` viven en la misma base o, si se configura
`ALMACEN_DATABASE_URL`, en una base aparte (`almacen/router.py`).

- Dimensiones (`Dim*`): fecha (día → semana → mes → trimestre → año), patología, centro (centro → provincia),
  personal (médico → especialidad; bioinformático; transportista) y estado (estado → etapa). Las jerarquías son los
  niveles de agregación que elige el tablero.
- Hechos (`Hecho*`): una fila por evento o entidad del core (grano indicado en cada uno), con claves a las
  dimensiones y medidas ya calculadas (duraciones en días, importes netos, banderas). No guardan la clave natural del
  core: con la carga completa no hace falta y así la copia por fila no se puede cruzar con la base operativa.
- Agregados (`Agregado*`): sumas diarias por categoría, ya precalculadas, para las series de tiempo. Cualquier nivel
  superior (semana, mes, trimestre, año) se obtiene sumando sobre `DimFecha`.

Sin nombres, DNI, fecha de nacimiento ni datos de contacto de Pacientes; sin Informes, datos crudos, Familiogramas,
Información familiar ni texto de Avisos. Síntomas, diagnósticos presuntivos y variantes se guardan sin la clave del
Paciente o del Estudio. Los nombres de personal (médicos, bioinformáticos, transportistas)
sí se guardan, para los rankings que ve el Director/a con supresión de valores chicos.
"""
from django.db import models


# =================================================================== Dimensiones
class DimFecha(models.Model):
    """Un día. Clave «aaaammdd». Cubre desde el primer dato del core hasta 180 días después de hoy."""
    id_fecha = models.IntegerField(primary_key=True)
    fecha = models.DateField(unique=True)
    anio = models.SmallIntegerField()
    trimestre = models.SmallIntegerField()
    mes = models.SmallIntegerField()
    semana_inicio = models.DateField()          # lunes de la semana
    dia_semana = models.SmallIntegerField()     # 0 = lunes
    es_habil = models.BooleanField()            # lunes a viernes, sin feriado
    es_feriado = models.BooleanField()

    class Meta:
        db_table = "dw_dim_fecha"


class DimPatologia(models.Model):
    id_patologia = models.IntegerField(primary_key=True)
    nombre = models.CharField(max_length=255)

    class Meta:
        db_table = "dw_dim_patologia"


class DimCentro(models.Model):
    id_centro = models.IntegerField(primary_key=True)
    nombre = models.CharField(max_length=255)       # nombre corto, sin dirección
    provincia = models.CharField(max_length=150)

    class Meta:
        db_table = "dw_dim_centro"


class DimPersonal(models.Model):
    """Personal del laboratorio con rol operativo (no Pacientes). `especialidad` es la primera declarada; todas
    están en `PuenteMedicoEspecialidad`."""
    id_personal = models.IntegerField(primary_key=True)
    nombre = models.CharField(max_length=310)       # «Apellido, Nombre»
    rol = models.CharField(max_length=100)
    especialidad = models.CharField(max_length=150, blank=True)
    fecha_alta = models.ForeignKey(DimFecha, on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "dw_dim_personal"


class PuenteMedicoEspecialidad(models.Model):
    personal = models.ForeignKey(DimPersonal, on_delete=models.CASCADE, related_name="especialidades")
    especialidad = models.CharField(max_length=150)

    class Meta:
        db_table = "dw_puente_medico_especialidad"


class DimEstado(models.Model):
    """Estado del Estudio (valores exactos de EstadoEstudio) con su etapa de la vista agrupada."""
    estado = models.CharField(max_length=100, primary_key=True)
    etapa = models.CharField(max_length=50)
    orden = models.SmallIntegerField()

    class Meta:
        db_table = "dw_dim_estado"


def _fecha(related, nula=True):
    return models.ForeignKey(DimFecha, on_delete=models.PROTECT, null=nula, blank=nula, related_name=related)


# =================================================================== Hechos
class HechoEstudio(models.Model):
    """Grano: un Estudio (snapshot acumulativo). Cada hito tiene su fecha; las duraciones ya vienen calculadas."""
    fecha_alta = _fecha("+", nula=False)
    fecha_presupuesto = _fecha("+")
    fecha_primer_turno = _fecha("+")
    fecha_muestra = _fecha("+")
    fecha_envio_facility = _fecha("+")
    fecha_datos_crudos = _fecha("+")
    fecha_toma = _fecha("+")
    fecha_informe = _fecha("+")
    estado = models.ForeignKey(DimEstado, on_delete=models.PROTECT, related_name="+")
    medico = models.ForeignKey(DimPersonal, null=True, on_delete=models.PROTECT, related_name="+")
    bioinformatico = models.ForeignKey(DimPersonal, null=True, on_delete=models.PROTECT, related_name="+")
    centro = models.ForeignKey(DimCentro, null=True, on_delete=models.PROTECT, related_name="+")
    resultado = models.CharField(max_length=20, blank=True)            # Positivo / Negativo / vacío
    modalidad = models.CharField(max_length=50, blank=True)
    tipo_sospecha = models.CharField(max_length=50, blank=True)
    pompe_urgente_alta = models.BooleanField(default=False)             # zona 10: evaluado a la fecha de alta
    pompe_urgente_hoy = models.BooleanField(default=False)              # evaluado a la fecha de la carga
    # Medidas (días)
    dias_alta_turno = models.FloatField(null=True)
    dias_alta_informe = models.FloatField(null=True)
    dias_envio_datos = models.FloatField(null=True)
    dias_datos_toma = models.FloatField(null=True)
    dias_toma_informe = models.FloatField(null=True)
    dias_en_estado = models.FloatField(null=True)                       # a la fecha de la carga
    # Ciclos que el snapshot no muestra por sí solo (CT, criterios provisorios de D-16/P-10 y P-14): cada hito
    # guarda su PRIMERA ocurrencia y estas cuentas registran los reingresos.
    retornos_a_pago = models.SmallIntegerField(default=0)
    remuestreos = models.SmallIntegerField(default=0)
    # Próxima acción derivada a la fecha de la carga (criterio técnico; no es un estado)
    accion = models.CharField(max_length=120, blank=True)
    responsable = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "dw_hecho_estudio"


class PuenteEstudioPatologia(models.Model):
    """Patologías investigadas por cada Estudio (un Estudio con varias cuenta en cada una)."""
    estudio = models.ForeignKey(HechoEstudio, on_delete=models.CASCADE, related_name="patologias")
    patologia = models.ForeignKey(DimPatologia, on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "dw_puente_estudio_patologia"


class HechoTramo(models.Model):
    """Grano: un tramo terminado del circuito para un Estudio, Muestra o lote (§3.1.2 de la propuesta)."""
    tramo = models.CharField(max_length=80)
    orden = models.SmallIntegerField()
    fecha_fin = _fecha("+", nula=False)
    dias = models.FloatField()

    class Meta:
        db_table = "dw_hecho_tramo"


class HechoPaciente(models.Model):
    """Grano: un Paciente dado de alta (sin datos identificatorios)."""
    fecha_alta = _fecha("+", nula=False)
    medico_alta = models.ForeignKey(DimPersonal, null=True, on_delete=models.PROTECT, related_name="+")
    tipo_sospecha = models.CharField(max_length=50, blank=True)

    class Meta:
        db_table = "dw_hecho_paciente"


class HechoPresuntivo(models.Model):
    """Grano: un diagnóstico presuntivo registrado en el alta de un Paciente. Sin clave del Paciente: solo cuenta
    por fecha de alta y Patología (no se reconstruye qué Paciente tuvo qué sospecha)."""
    fecha_alta = _fecha("+", nula=False)
    patologia = models.ForeignKey(DimPatologia, on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "dw_hecho_presuntivo"


class HechoSintoma(models.Model):
    """Grano: un Síntoma registrado en el alta de un Paciente. Sin clave del Paciente (zona 25, P-43)."""
    fecha_alta = _fecha("+", nula=False)
    sintoma = models.CharField(max_length=255)

    class Meta:
        db_table = "dw_hecho_sintoma"


class HechoPresupuesto(models.Model):
    """Grano: un Presupuesto emitido. `en_pipeline`: sin Pago vigente (corte D-28/D-16) y fuera de la vía obra social."""
    fecha = _fecha("+", nula=False)
    importe = models.DecimalField(max_digits=12, decimal_places=2)
    habilitado = models.BooleanField()                    # pagado o autorizado
    dias_hasta_habilitacion = models.FloatField(null=True)
    en_pipeline = models.BooleanField()

    class Meta:
        db_table = "dw_hecho_presupuesto"


class HechoPago(models.Model):
    """Grano: un Pago. `importe_neto` en USD (el particular con cupón se descuenta; Mercado Pago ya es neto)."""
    fecha = _fecha("+", nula=False)
    medico = models.ForeignKey(DimPersonal, null=True, on_delete=models.PROTECT, related_name="+")
    medio = models.CharField(max_length=50)               # «Mercado Pago» / «Otros pagos particulares»
    importe_neto = models.DecimalField(max_digits=12, decimal_places=2)
    cuotas = models.SmallIntegerField()
    con_cupon = models.BooleanField()

    class Meta:
        db_table = "dw_hecho_pago"


class HechoAutorizacion(models.Model):
    """Grano: una decisión de obra social. `es_ultima`: la última decisión del Estudio."""
    fecha = _fecha("+", nula=False)
    resultado = models.CharField(max_length=20)
    es_ultima = models.BooleanField()

    class Meta:
        db_table = "dw_hecho_autorizacion"


class HechoTurno(models.Model):
    """Grano: un Turno de extracción."""
    fecha = _fecha("+", nula=False)                       # día del turno
    fecha_reserva = _fecha("+", nula=False)
    centro = models.ForeignKey(DimCentro, on_delete=models.PROTECT, related_name="+")
    hora = models.SmallIntegerField()
    cancelado = models.BooleanField()
    inasistencia = models.BooleanField()
    dias_espera = models.FloatField(null=True)

    class Meta:
        db_table = "dw_hecho_turno"


class HechoMuestra(models.Model):
    """Grano: una Muestra."""
    fecha_toma = _fecha("+", nula=False)
    fecha_llegada = _fecha("+")
    centro = models.ForeignKey(DimCentro, on_delete=models.PROTECT, related_name="+")
    transportista = models.ForeignKey(DimPersonal, null=True, on_delete=models.PROTECT, related_name="+")
    estado_logistico = models.CharField(max_length=100)
    volumen_ml = models.DecimalField(max_digits=6, decimal_places=2, null=True)
    insuficiente = models.BooleanField(null=True)          # null: volumen todavía no cargado (P-02)
    dias_traslado = models.FloatField(null=True)
    dias_turno_recogida = models.FloatField(null=True)

    class Meta:
        db_table = "dw_hecho_muestra"


class HechoLote(models.Model):
    """Grano: un Sample set, con su etapa a la fecha de la carga."""
    fecha_creacion = _fecha("+", nula=False)
    fecha_listo = _fecha("+")
    cantidad = models.SmallIntegerField()
    abierto = models.BooleanField()
    completo = models.BooleanField()
    etapa = models.CharField(max_length=60)
    dias_abierto = models.FloatField(null=True)              # solo lotes abiertos, a la fecha de la carga
    conciliar_fedex = models.BooleanField(default=False)
    conciliar_ministerio = models.BooleanField(default=False)

    class Meta:
        db_table = "dw_hecho_lote"


class HechoOrden(models.Model):
    """Grano: una Orden del día de un Transportista."""
    fecha = _fecha("+", nula=False)
    transportista = models.ForeignKey(DimPersonal, null=True, on_delete=models.PROTECT, related_name="+")
    centros = models.SmallIntegerField()
    recogidas = models.SmallIntegerField()
    entregadas = models.SmallIntegerField()

    class Meta:
        db_table = "dw_hecho_orden"


class HechoVariante(models.Model):
    """Grano: una Variante registrada. Sin clave del Estudio: el rol no puede reconstruir variantes por Estudio
    (D-26, D-41); solo cuenta por clasificación y fecha del informe."""
    fecha = _fecha("+")                                    # fecha del informe, si existe
    clasificacion = models.CharField(max_length=100)

    class Meta:
        db_table = "dw_hecho_variante"


class HechoAviso(models.Model):
    fecha = _fecha("+", nula=False)
    evento = models.CharField(max_length=100)
    canal = models.CharField(max_length=50)
    rol_destinatario = models.CharField(max_length=100)

    class Meta:
        db_table = "dw_hecho_aviso"


class HechoUsuario(models.Model):
    """Grano: una cuenta de usuario (sin identificarla): rol y actividad a la fecha de la carga."""
    rol = models.CharField(max_length=100)
    fecha_alta = _fecha("+", nula=False)
    dias_desde_ultimo_acceso = models.FloatField(null=True)
    sin_primer_acceso = models.BooleanField()

    class Meta:
        db_table = "dw_hecho_usuario"


class HechoCupon(models.Model):
    estado = models.CharField(max_length=20)
    medico = models.ForeignKey(DimPersonal, null=True, on_delete=models.PROTECT, related_name="+")
    vencido = models.BooleanField()

    class Meta:
        db_table = "dw_hecho_cupon"


class HechoCatalogo(models.Model):
    """Grano: una Patología del catálogo, con su cobertura (cardinal, secundarios y genes)."""
    patologia = models.ForeignKey(DimPatologia, on_delete=models.PROTECT, related_name="+")
    cardinales = models.SmallIntegerField()
    secundarios = models.SmallIntegerField()
    genes = models.SmallIntegerField()

    class Meta:
        db_table = "dw_hecho_catalogo"


class HechoBandeja(models.Model):
    """Grano: un grupo de la bandeja del Administrativo (foto de la carga)."""
    grupo = models.CharField(max_length=150)
    cantidad = models.IntegerField()

    class Meta:
        db_table = "dw_hecho_bandeja"


# =================================================================== Agregados diarios
class AgregadoEstudiosDia(models.Model):
    fecha = models.ForeignKey(DimFecha, on_delete=models.PROTECT, related_name="+")
    solicitados = models.IntegerField(default=0)
    informados = models.IntegerField(default=0)
    datos_crudos = models.IntegerField(default=0)

    class Meta:
        db_table = "dw_agg_estudios_dia"


class AgregadoIngresosDia(models.Model):
    fecha = models.ForeignKey(DimFecha, on_delete=models.PROTECT, related_name="+")
    medio = models.CharField(max_length=50)
    pagos = models.IntegerField(default=0)
    monto = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        db_table = "dw_agg_ingresos_dia"


class AgregadoMuestrasDia(models.Model):
    fecha = models.ForeignKey(DimFecha, on_delete=models.PROTECT, related_name="+")
    centro = models.ForeignKey(DimCentro, on_delete=models.PROTECT, related_name="+")
    muestras = models.IntegerField(default=0)
    con_volumen = models.IntegerField(default=0)
    insuficientes = models.IntegerField(default=0)

    class Meta:
        db_table = "dw_agg_muestras_dia"


class AgregadoTurnosDia(models.Model):
    fecha = models.ForeignKey(DimFecha, on_delete=models.PROTECT, related_name="+")
    centro = models.ForeignKey(DimCentro, on_delete=models.PROTECT, related_name="+")
    turnos = models.IntegerField(default=0)            # no cancelados
    cancelados = models.IntegerField(default=0)
    inasistencias = models.IntegerField(default=0)

    class Meta:
        db_table = "dw_agg_turnos_dia"


# =================================================================== Registro de cargas
class Carga(models.Model):
    """Una ejecución del ETL: cuándo, cómo terminó y cuántas filas cargó por tabla."""
    inicio = models.DateTimeField()
    fin = models.DateTimeField(null=True)
    exitosa = models.BooleanField(default=False)
    filas = models.JSONField(default=dict)
    error = models.CharField(max_length=500, blank=True)

    class Meta:
        db_table = "dw_carga"
        ordering = ["-inicio"]
