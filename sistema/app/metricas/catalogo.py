"""Catálogo de métricas del tablero de la Dirección (D-33; propuesta v1.1).

Cada métrica tiene una clave estable `pestaña.nombre`: es lo que guarda la configuración de Inicio, no el gráfico.
Los umbrales son valores por defecto configurables por parámetro: no son plazos ni reglas de dominio (P-15)."""

PESTANAS = (
    "estudios", "ingresos", "clinica", "extracciones", "logistica", "bioinformatica", "medicos", "sistema",
    "proyecciones",
)

# clave → título visible
METRICAS: dict[str, str] = {
    # Estudios y circuito
    "estudios.altas": "Estudios solicitados",
    "estudios.informados": "Estudios informados",
    "estudios.pct_informados": "Porcentaje de estudios informados",
    "estudios.alta_a_informe": "Tiempo de alta a informado",
    "estudios.estancados": "Estudios estancados",
    "estudios.serie": "Estudios realizados en el tiempo",
    "estudios.por_estado": "Estudios por estado",
    "estudios.por_etapa": "Estudios por etapa",
    "estudios.proxima_accion": "Pendientes por próxima acción",
    "estudios.pendiente_mas_antiguo": "Pendiente más antiguo por actividad",
    "estudios.tramos": "Tiempo por tramo del circuito",
    "estudios.flujo": "Flujo entre estados",
    # Ingresos
    "ingresos.recaudado": "Dinero recaudado",
    "ingresos.ticket_promedio": "Ticket promedio",
    "ingresos.tasa_autorizacion": "Tasa de autorización de obras sociales",
    "ingresos.serie": "Recaudación en el tiempo",
    "ingresos.medios_pago": "Medios de pago",
    "ingresos.decisiones_os": "Decisiones de obras sociales",
    "ingresos.conversion": "Conversión de presupuestos",
    "ingresos.cuotas": "Distribución de cuotas",
    "ingresos.tasa_por_os": "Autorización por obra social",
    # Clínica y genómica
    "clinica.tasa_positivos": "Tasa de resultado positivo",
    "clinica.pompe_urgente": "Pompe urgente",
    "clinica.por_patologia": "Estudios por patología",
    "clinica.evolucion": "Estudios por patología en el tiempo",
    "clinica.positivos_por_patologia": "Resultado positivo por patología investigada",
    "clinica.clasificacion_variantes": "Variantes por clasificación",
    "clinica.tipo_sospecha": "Tipo de sospecha",
    "clinica.sintomas": "Síntomas más registrados",
    # Extracciones
    "extracciones.menos_2ml": "Muestras con menos de 2 ml",
    "extracciones.ocupacion": "Ocupación de la agenda",
    "extracciones.inasistencia": "Tasa de inasistencia",
    "extracciones.muestras_por_centro": "Muestras tomadas por centro",
    "extracciones.turnos_proximos": "Turnos de los próximos 7 días",
    "extracciones.menos_2ml_por_centro": "Muestras con menos de 2 ml por centro",
    "extracciones.ocupacion_por_centro": "Ocupación de la agenda por centro",
    "extracciones.ausentismo_por_centro": "Inasistencias y cancelaciones por centro",
    "extracciones.demanda_dia": "Demanda por día de la semana",
    "extracciones.demanda_hora": "Demanda por franja horaria",
    # Logística
    "logistica.lotes_abiertos": "Lotes abiertos",
    "logistica.lote_mas_antiguo": "Antigüedad del lote abierto más viejo",
    "logistica.muestras_por_estado": "Muestras por estado logístico",
    "logistica.lotes_por_etapa": "Lotes pendientes por etapa",
    "logistica.completos": "Lotes completos e incompletos",
    "logistica.lotes_en_el_tiempo": "Lotes enviados en el tiempo",
    "logistica.avance_ordenes": "Avance de las Órdenes del día",
    "logistica.traslado": "Tiempo de traslado por provincia",
    # Bioinformática
    "bioinformatica.backlog": "Estudios sin tomar",
    "bioinformatica.pompe_pendiente": "Pompe urgente pendiente",
    "bioinformatica.toma_a_informe": "Tiempo de toma a informe",
    "bioinformatica.antiguedad_backlog": "Antigüedad de los estudios sin tomar",
    "bioinformatica.carga": "Estudios en análisis por bioinformático",
    "bioinformatica.flujo_semanal": "Datos crudos recibidos e informes publicados",
    # Médicos y catálogo
    "medicos.activos": "Médicos activos",
    "medicos.nuevos": "Médicos nuevos",
    "medicos.pct_cupones_usados": "Uso de cupones",
    "medicos.pacientes_nuevos": "Pacientes nuevos",
    "medicos.ranking": "Estudios por médico o especialidad",
    "medicos.catalogo": "Cobertura del catálogo",
    "medicos.cupones": "Cupones por estado",
    # Sistema e integraciones
    "sistema.conciliacion_fedex": "Retiros de FedEx por conciliar",
    "sistema.conciliacion_ministerio": "Envíos al Ministerio por conciliar",
    "sistema.sin_primer_acceso": "Cuentas sin primer acceso",
    "sistema.usuarios_por_rol": "Usuarios por rol",
    "sistema.bandeja": "Bandeja del Administrativo",
    "sistema.avisos": "Avisos enviados",
    "sistema.fallos_integracion": "Fallos de integración",
    # Proyecciones (estimaciones, no normativas)
    "proyecciones.ingresos_proximo": "Recaudación estimada del próximo mes",
    "proyecciones.pipeline": "Ingreso potencial de presupuestos sin pagar",
    "proyecciones.dias_backlog": "Días estimados para vaciar el backlog",
    "proyecciones.ingresos": "Proyección de recaudación",
    "proyecciones.informados": "Proyección de estudios informados",
    "proyecciones.altas": "Proyección de estudios solicitados",
    "proyecciones.turnos": "Demanda de turnos frente a la capacidad",
    "proyecciones.lotes": "Completado estimado de lotes abiertos",
}


def pestana_de(clave: str) -> str:
    return clave.split(".", 1)[0]


# §2.2 de la propuesta: cuatro métricas núcleo del equipo (N1–N4) y el MVP de diez de la fuente.
INICIO_POR_DEFECTO = [
    "estudios.serie",                       # N1
    "extracciones.muestras_por_centro",     # N2
    "clinica.por_patologia",                # N3
    "ingresos.recaudado",                   # N4
    "estudios.por_estado",                  # 1
    "estudios.proxima_accion",              # 2
    "estudios.pendiente_mas_antiguo",       # 3
    "estudios.pct_informados",              # 4
    "estudios.alta_a_informe",              # 5
    "extracciones.turnos_proximos",         # 6
    "extracciones.menos_2ml",               # 7
    "logistica.lotes_por_etapa",            # 8
    "bioinformatica.backlog",               # 9
    "logistica.avance_ordenes",             # 10
]
LIMITE_INICIO = 16
PERIODO_POR_DEFECTO_DIAS = 90
PERIODO_MAXIMO_DIAS = 730

# Umbrales por defecto (CT, configurables; no son reglas de dominio).
UMBRAL_ESTANCADO_DIAS = 15
UMBRAL_LOTE_INCOMPLETO_DIAS = 14
UMBRAL_INASISTENCIA_PCT = 20.0
