# DECISIONES.md — Registro de decisiones y cuestiones abiertas

**Versión 1.9 · 2026-11-18.** Registra la decisión del usuario sobre la reserva del Turno de extracción (D-28, resuelve P-13 sin crear un estado) y anota en P-02, P-10, P-14 y P-16 los criterios técnicos provisorios de la fase 09 de extracciones, que no los resuelven. Se conserva [v1.8](historial/DECISIONES_v1.8_2026-11-17.md).

**Versión 1.8 · 2026-11-17.** Registra la decisión del usuario sobre el sellado del Sample set (D-27, resuelve P-18 en cuanto al actor) y un pendiente surgido al planificar la fase 10 de logística: P-37 (si la Muestra insuficiente viaja en un lote). P-24 y P-26 siguen abiertos; la fase 10 usa un criterio técnico provisorio y un comando de simulación. Se conserva [v1.7](historial/DECISIONES_v1.7_2026-11-17.md).

**Versión 1.7 · 2026-11-17.** Registra la decisión del usuario sobre el acceso al Informe individual (D-26) y dos pendientes surgidos al planificar la fase 11 de resultados: P-35 (Apigen no informa la clasificación de la variante en su contrato) y P-36 (orden entre los avisos y el paso a Informado: V18 frente a ESC-26/27). Se conserva [v1.6](historial/DECISIONES_v1.6_2026-11-17.md).

**Versión 1.6 · 2026-11-17.** Agrega dos pendientes detectados al implementar la fase 03 de integraciones (consulta a `analista-requerimientos` del 2026-11-17): P-33 (identidad común entre el catálogo de Síntomas del Gerente médico y los SCTID de SNOMED/CDSS) y P-34 (formato del Familiograma: SVG del módulo frente a PDF del LEL). No agrega decisiones. Se conserva [v1.5 del 07/11/2026](historial/DECISIONES_v1.5_2026-11-07.md).

**Versión 1.5 · 2026-11-07.** Registra tres decisiones del proyecto sobre los módulos externos de la cátedra (D-23 a D-25) y siete pendientes que aparecieron al conciliar el modelo de datos v1.3 (P-26 a P-32), y reformula P-19. Propagado el mismo día a `CONTEXTO_DOMINIO.md` v1.6 y a `ESPECIFICACION_VIGENTE.md`. Queda pendiente revisar la redacción de V14, S17, O35, ESC-21 y ESC-22 por D-24. Fuente nueva: `Documentación de requerimientos/Fuentes/TTPS 2026 - Módulos adicionales.pdf` (material de la cátedra, **no** aclaración del PO), con diez módulos externos: 1 Familiograma, 2 Términos médicos SNOMED (grupo 4), 3 Vouchers, 4 CDSS, 5 Apigen, 6 Obras sociales, 7 Avisos, 8 Chatbot, 9 Optimización de recorrido y 10 FedEx. Se conserva [v1.4 del 01/11/2026](historial/DECISIONES_v1.4_2026-11-01.md).

**Versión 1.4 · 2026-11-01.** Agrega dos decisiones sobre el modelo de datos:
- **D-21:** cambio de requerimiento del PO sobre fechas de auditoría, comunicado por el usuario.
- **D-22:** decisión del equipo sobre roles de usuario y normalización.

Se conserva [v1.3 del 28/10/2026](historial/DECISIONES_v1.3_2026-10-28.md).

**Versión 1.3 · 2026-10-28.** Actualiza D-09: el contrato de la API SNOMED ya no está pendiente (endpoint único, instrucción del equipo y de la cátedra del 2026-10-28; no es confirmación del PO). Se conserva [v1.2 del 21/10/2026](historial/DECISIONES_v1.2_2026-10-21.md). **v1.2 · 2026-10-21.** Incorporó once aclaraciones posteriores del PO suministradas por el usuario, fuente [PO-20261021](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ACLARACIONES_PO_2026-10-21.md), §§1–11. La fecha corresponde al registro; no se conoce la fecha de reunión. Las confirmaciones son específicas, no una aprobación integral de la especificación. Se conserva [v1.1 del 20/10/2026](historial/DECISIONES_v1.1_2026-10-20.md), incluidos los cambios preexistentes D-09. Documentación vigente: [índice](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ESPECIFICACION_VIGENTE.md).

## Decisiones consolidadas del proyecto
| ID | Decisión vigente | Procedencia / evidencia | Efecto |
|---|---|---|---|
| D-01 | Cinco patologías: **Fabry, Pompe, Mucopolisacaridosis I, Gaucher, ASMD** | A1 del LEL kernel v2; aclaración del equipo posterior a entrevista | Sustituye nombres incompletos/ambiguos de la transcripción; no inventar otras enfermedades. |
| D-02 | Cuatro situaciones separadas: viaje, procesamiento en la Facility de secuenciación, datos crudos recibidos y toma por Bioinformático | A2 del LEL kernel v2 y conversación del proyecto; terminología posterior D-14/N-01 | Se conserva la granularidad; las etiquetas históricas de Corea quedan sustituidas por D-14. No fusionar datos recibidos y toma. |
| D-03 | Los impactos se redactan como **oraciones kernel** con sujeto ejecutor, acción concreta y objeto/recurso | A3; LEL kernel v2, §§1–3; artículo EBNF | Atomizar sin perder pasos, roles, integraciones ni complejidad. |
| D-04 | **Las excepciones se modelan como escenarios separados**, no como ítems de escenarios principales | Acuerdo explícito posterior del proyecto recogido en LEL kernel v2 §3 | Hacer escenario excepcional autónomo y conectarlo por trazabilidad al escenario base. |
| D-05 | Se respeta **estrictamente** el formato metodológico de escenarios de Leite suministrado | Acuerdo explícito del equipo; fuente `download.pdf` | Revisar la fuente antes de producir escenas; no improvisar estructura. |
| D-06 | El LEL describe el **macrosistema**, no solamente la interfaz del core | LEL kernel v2 §1; entrevista y destilación | Incorporar mundo externo sin asumir implementación de terceros. |
| D-07 | **LEL kernel v2** es la línea base histórica citada: 100 símbolos y 373 impactos; no está disponible. La revisión documental de trabajo actual es **LEL v3.2**, derivada del PDF v3.1 accesible (105 símbolos) | Kernel v2 §§2–3 según registro heredado; PDF v3.1 pp. 1–2; revisión del 21/10/2026 | Se preservan PDF y antecedentes. v3.2 no significa aprobación integral del PO ni validación EBNF; conserva 105 IDs y agrega S22/O46/O47 (108 símbolos). |
| D-08 | **Pompe urgente**: paciente menor de 4 meses; sale lote como esté, con todas las muestras disponibles; no elimina pago ni espera/retiro ordinario de FedEx | Entrevista segmentos 109–120; destilación §4 y §8; LEL kernel v2 | Excepción al lote de 10, no excepción a la gestión económica y logística restante. |
| D-09 | **El equipo desarrolla la API SNOMED** a partir de la release RF2 de SNOMED CT Argentina Edition 20260820; se entrega antes que El sistema (≈ 2 semanas la API, ≈ poco más de un mes El sistema, fechas a confirmar) | Instrucción del equipo (Matías Caubet), 2026-10-20 | S13 se actualiza en LEL v3.2; Análisis v1.1 §§1/2.2/5 precisa la frontera. **Contrato definido el 2026-10-28**, por instrucción del equipo y de la cátedra (no del PO): endpoint único `GET /terminologia/sintomas` que devuelve el resultado exacto o los Síntomas más cercanos, desplegado en Supabase, ver `sistema/app/docs/integraciones/snomed/CONTRATO_API.md` y sus decisiones API-15 a API-19. Lo reflejan `CONTEXTO_DOMINIO.md` v1.4, la noción de S13 del LEL v3.2 y el Análisis v1.1 §1 y §5 (zona 26), actualizados el 2026-10-28. No atribuye a SNOMED la función de sugerir patologías de D-10. Ver el [WBS compartido](https://claude.ai/artifact/88rDUvbdJ2Wj6KfiVuyd1R) (copia estática en «Documentación de requerimientos/Productos de especificación de requerimientos/WBS.html»). |

## Confirmaciones posteriores del PO

Todas las filas siguientes son **Firme** por PO-20261021. Los detalles, sustituciones y criterios CA se conservan en [la fuente registrada](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ACLARACIONES_PO_2026-10-21.md); las correspondencias están en [la matriz](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/TRAZABILIDAD_CAMBIOS_2026-10-21.md).

| ID | Regla vigente | Evidencia | Sustitución o límite |
|---|---|---|---|
| D-10 | Médico ingresa Síntomas; El sistema consulta API y autocompleta Patología sospechada | §1 | Sustituye ingreso/selección manual como origen; no diagnóstico definitivo; no asignar a SNOMED sin contrato. P-01/P-19. |
| D-11 | Cambiar Información familiar desactualiza el Familiograma; obtenerlo actualizado antes de presentarlo como actual | §2 | Un PDF existente no basta. Momento de consulta P-20; tecnología CT-01. |
| D-12 | Genes de toda Patología incluida son obligatorios; Médico puede agregar adicionales y no quitar requeridos | §3 | Sustituye selección discrecional de genes; integridad CT-02; operación de retiro de Patología P-21. |
| D-13 | Hallazgos secundarios se solicitan globalmente con el conjunto completo de Genes | §4 | Sin selección individual; solicitud ≠ hallazgos encontrados. Costo P-04 y catálogo P-22. |
| D-14 | Participante externo: Facility de secuenciación | §5 | Sustituye dependencia de Corea; conserva D-02 y P-03; etiquetas completas por normalización N-01. |
| D-15 | Acceso médico: Estudios de mis pacientes | §6 | Sustituye Mis estudios/Estudios equivalentes; sin cambio de entidad ni permisos. |
| D-16 | Cantidad de inasistencias > 5 devuelve el Estudio a pago y bloquea continuación por habilitación anterior | §7 | Cinco no dispara; sexta sí. Sustituye quinta inasistencia y pendiente sobre umbral/retorno; detalles P-10. Cancelación distinta. |
| D-17 | Pantalla inicial del Administrativo como bandeja por actividades pendientes con cantidades y acceso a elementos/detalle | §8 | Rol distinto del Administrador general; no hace manual al Ministerio. Catálogo/distribución/intervención P-23. |
| D-18 | Llegada registrada dispara armado/completado automático de Sample sets con Muestras de distintos Transportistas | §9 | Sin botón administrativo; conserva origen, capacidad normal, sellado y Pompe. Política entre incompletos P-24; pérdida por Transportista fuera de alcance. |
| D-19 | Creación conjunta de unidades de Cupones con porcentaje; asignación por grupo/cantidad a médico interno; distribución digital de unidad al paciente con reducción de disponibilidad | §10 | Sin Ministerio para seleccionar médico. Asignación ≠ aplicación al Pago. Límites/importe fijo adicional/obra social/vigencias P-07. |
| D-20 | Paciente gestiona directamente el Reclamo ante Obra social | §11 | Sustituye intermediación administrativa y PDF obligatorio en aplicación; autorización inicial conserva Administrativo. Canal/endpoint/documento P-25. |

## Cambios posteriores sobre el modelo de datos (2026-11-01)

| ID | Regla vigente | Procedencia / evidencia | Efecto |
|---|---|---|---|
| D-21 | **Cambio de requerimiento del PO.** Las tablas principales del sistema registran fecha de creación y fecha de actualización de cada registro, para auditoría del sistema. | Comunicado por el usuario (Matías Caubet) el 2026-11-01 como cambio de requerimiento del PO. Fuente: PO-20261101. La fecha es la de registro; la fecha de la reunión con el PO no se conoce. | **Firme.** Se aplica en el [Modelo conceptual v1.1](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Modelo%20de%20datos/Modelo_Conceptual_Core_v1.1.md). Qué tablas son "principales" es una interpretación del equipo (Criterio técnico derivado): las entidades transaccionales y los catálogos mantenidos dentro del sistema. Sin definir: si también se registra el usuario que crea o modifica (pendiente relacionado con P-15). La etiqueta PO-20261101 solo remite a esta comunicación del usuario; no hay un documento de aclaraciones propio. Propagado a la zona 23 del Análisis v1.1 y al índice ESPECIFICACION_VIGENTE. |
| D-22 | **Decisión del equipo.** Los tipos de usuario se modelan con una entidad **Rol** asociada a Usuario, no con una entidad por tipo. El acceso a funciones depende del rol. El modelo de datos debe estar al menos en **tercera forma normal** y simplificado para el ORM. | Instrucción del usuario (Matías Caubet), 2026-11-01. Es decisión del proyecto, no del PO. | Sustituye la jerarquía de subtipos del modelo conceptual v1.0. Los roles del dominio (Médico tratante, Paciente, Administrativo, Bioinformático, Transportista, Gerente médico; S02, S03 y S05–S08) se conservan como valores de Rol. El Tutor (S04) no es un valor de Rol mientras sus datos y su cuenta sigan pendientes. Por la simplificación para el ORM, el equipo no dibuja el Tutor como entidad hasta que tenga datos definidos: S04 sigue siendo Firme. Los datos propios del paciente quedan en una entidad Paciente vinculada a su Usuario. |

**Aclaración del proyecto N-01:** se adopta documentalmente la nomenclatura propuesta por el usuario: En viaje a la Facility de secuenciación; Siendo procesado en la Facility de secuenciación; Datos crudos recibidos desde la Facility de secuenciación; En análisis de un bioinformático. El nombre genérico es confirmado; las etiquetas completas no son una cita literal aprobada por el PO. S18/E13–E16 conservan sus IDs.

**Criterios técnicos derivados:** CT-01 marca/versión posible para actualidad del Familiograma; CT-02 integridad de genes en backend y gen compartido; CT-03 revisar contratos antes de renombres futuros; CT-04 exclusividad de Muestra por lote; CT-05 capacidad ante concurrencia; CT-06 no superar disponibilidad de Cupones; CT-07 exclusividad concurrente de unidad. No son decisiones de tecnología del PO. Detalle en PO-20261021.

## Decisiones sobre los módulos externos de la cátedra (2026-11-07)

Instrucciones del usuario (Matías Caubet) del 2026-11-07. Son decisiones del proyecto (AGENTS §3.1), no del PO. Surgen de contrastar el PDF de módulos adicionales con el nivel 0, a partir de la consulta de Fase 0 a `analista-requerimientos`.

| ID | Decisión vigente | Procedencia / evidencia | Efecto |
|---|---|---|---|
| D-23 | **CDSS (módulo 4) y validación clínica.** El sistema conserva su propia validación V01 (síntoma cardinal o al menos dos síntomas secundarios) con el catálogo del Gerente médico. Usa el CDSS solo como fuente de la Patología sospechada (D-10). | Instrucción del usuario, 2026-11-07. El CDSS exige al menos un síntoma cardinal y devuelve «no compatible con patologías lisosomales», lo que contradice V01, O17–O20, ESC-51/52 y PO-20261021 §1. | No sustituye V01 ni ESC-51/52. La identidad del módulo deja de ser incierta: P-19 se reformula y conserva el tratamiento de la respuesta (cero o múltiples coincidencias, la respuesta «no compatible» y la confirmación o descarte médico). El caso familiar asintomático sigue en P-01; quién configura la estrategia, en P-28. |
| D-24 | **FedEx (módulo 10).** Se adopta el contrato de la cátedra: El sistema programa el retiro enviando día, hora y lugar, y guarda la URL que devuelve FedEx para consultar el estado del retiro. El paso a «En viaje a la Facility de secuenciación» se obtiene de ese estado. | Instrucción del usuario, 2026-11-07. Invierte el sentido de lo documentado: el Administrativo entrega a FedEx una URL del Sample set y FedEx la impacta al retirar. Afecta a V14 pasos 3–4, S17 I2, O35 I8 e I16, ESC-21 ep. 4 y su recurso «URL del Sample set», ESC-22 ep. 1–2 y CONTEXTO_DOMINIO §10. | Sustituye la entrega de una URL del laboratorio a FedEx. Se conservan la franja de 9 a 18, el Sample set sellado como paquete independiente y la programación a cargo del Administrativo (ESC-21). V14, S17, O35, ESC-21 y ESC-22 quedan señalados para revisar su redacción, sin reescribirlos en esta versión. |
| D-25 | **Obras sociales (módulo 6).** El catálogo de obras sociales se obtiene del módulo. El Administrativo del laboratorio central sigue gestionando la autorización y registrando la decisión Autorizada o Rechazada (ESC-14, ESC-39). El sistema no toma la decisión desde la web del módulo. Si El sistema invoca el alta del estudio en el módulo queda pendiente (P-32). | Instrucción del usuario, 2026-11-07. El módulo propone que la obra social decida desde su web, lo que difiere de V05, ESC-14 y D-20. | Conserva D-20 y ESC-14. El % de cobertura que informa el módulo se guarda como dato del catálogo, **sin aplicarlo al cobro**: la cobertura parcial sigue pendiente (P-06, R-02). El módulo no ofrece un canal de reclamo, en línea con P-25. |

## Decisiones sobre resultados (2026-11-17)

Instrucción del usuario (Matías Caubet) del 2026-11-17, al planificar la fase 11 de resultados. Es decisión del proyecto (AGENTS §3.1), no del PO.

| ID | Decisión vigente | Procedencia / evidencia | Efecto |
|---|---|---|---|
| D-26 | **Acceso al Informe individual.** Descargan el PDF del Informe el Paciente dueño del estudio, el Médico tratante que dio de alta el estudio y el Bioinformático que lo tomó. | Instrucción del usuario, 2026-11-17. O39 I5/I10 y ESC-28 nombran solo al Paciente; E17 y V18 dicen que el informe queda «disponible para el Médico tratante» sin un impacto de descarga; ninguna fuente nombra al Bioinformático. | No resuelve el alcance amplio de «Estudios de mis pacientes» (D-15): el acceso del médico se limita a los estudios que solicitó. El Tutor sigue en P-29. |

## Decisiones sobre logística (2026-11-17)

Instrucción del usuario (Matías Caubet) del 2026-11-17, al planificar la fase 10 de logística. Es decisión del proyecto (AGENTS §3.1), no del PO.

| ID | Decisión vigente | Procedencia / evidencia | Efecto |
|---|---|---|---|
| D-27 | **Sellado del Sample set.** El Administrativo del laboratorio central registra en el sistema el sellado (cierre físico) del Sample set, después de que el lote tiene la Autorización del Ministerio. Un lote sellado no admite Muestras ni se reabre (R-04). | Instrucción del usuario, 2026-11-17. P-18 dejaba abiertos el actor del cierre físico y la señal que registra el sellado; ESC-21 exige un lote autorizado y sellado para programar el retiro de FedEx. | Resuelve el actor de P-18 para el core. No define el procedimiento físico del cierre. P-24 (orden y lotes incompletos) y P-26 (quién arma la Orden del día) siguen abiertos: la fase 10 usa un criterio técnico provisorio (llenar primero el lote incompleto más antiguo) y un comando de simulación, sin resolverlos. |

## Decisiones sobre extracciones (2026-11-18)

Instrucción del usuario (Matías Caubet) del 2026-11-18, al planificar la fase 09 de extracciones. Es decisión del proyecto (AGENTS §3.1), no del PO.

| ID | Decisión vigente | Procedencia / evidencia | Efecto |
|---|---|---|---|
| D-28 | **Reserva del Turno de extracción.** Con habilitación económica vigente (un Pago registrado o una Autorización de obra social Autorizada), la reserva del Turno pasa el Estudio de Por pagar o Pendiente de autorización directamente a Turno sacado. No se crea un estado intermedio. | Instrucción del usuario, 2026-11-18. P-13 dejaba sin nombre el estado posterior al pago o a la autorización y anterior al turno; ESC-15 y O30 confirman la habilitación y el paso a Turno sacado. | Resuelve P-13 sin agregar un estado. «Vigente» significa posterior al último retorno a Por pagar (D-16). P-14 sigue abierto: tras una cancelación o una inasistencia (5 o menos) la fase 09 deja el Estudio en Turno sacado sin turno activo, como criterio técnico provisorio. |

## Reglas respaldadas pero con riesgos de interpretación
| ID | Aspecto | Fuente | Cuidado al modelar |
|---|---|---|---|
| R-01 | Solo médico tratante inicia estudio; orden general de llegada | Entrevista segmentos 010–011; destilación §4 | Pompe urgente introduce prioridad específica en lista bioinformática. |
| R-02 | Pago previo a turno, o autorización de obra social como equivalente | Entrevista segmentos 045–046; destilación §3 | No definir cobertura parcial sin PO. |
| R-03 | Muestras inferiores a 2 ml deben remuestrearse sin recargo | Entrevista segmentos 059, 040–044 | Quién carga mililitros sigue abierto. |
| R-04 | Lotes normales de 10, completos para envío; sellados no se reabren | Entrevista 035, 073, 117–120 | Excepción Pompe urgente D-08. |
| R-05 | Datos crudos en ACTG simulados y pipeline bioinformático externo | Entrevista 053–055; destilación §3 | No diseñar procesamiento interno al core. |
| R-06 | Consentimiento físico, firma de tutor si menor; no se guarda firmado | Entrevista 064, 112; destilación §3 | No pedir digitalización obligatoria. |

## Pendientes de decisión: prohibido asumir respuesta
| ID | Pendiente | Fuente / observación |
|---|---|---|
| P-01 | Cómo conciliar validación de síntoma cardinal o dos secundarios con sospecha familiar asintomática | LEL kernel v2 §9; entrevista segmentos 032 y 103–104 |
| P-02 | Actor que registra el volumen de la muestra | LEL kernel v2 §9; entrevista segmento 059; fase 09 (2026-11-18): un comando de simulación del Bot admite el volumen, como criterio técnico sin resolver el actor |
| P-03 | Señal/evento mediante el cual El sistema conoce recepción e inicio de procesamiento en la Facility de secuenciación | LEL kernel v2 §§8–9; LEL v3.1 E13/E14; D-14 no lo resuelve |
| P-04 | Costo de hallazgos secundarios | Destilación §7; LEL kernel v2 §9 |
| P-05 | Precio y actor que solicita/selecciona nuevos genes para reanálisis | LEL kernel v2 §9 |
| P-06 | Tratamiento de cobertura parcial por obra social | Destilación §7; LEL kernel v2 §9 |
| P-07 | Límites de generación/asignación, soporte adicional de importe fijo, compatibilidad con obra social y agrupación de igual descuento con distintas vigencias | Reformulado por D-19, PO-20261021 §10: descuento porcentual confirmado; no confirma importes fijos ni reglas concretas de vigencia |
| P-08 | Si variantes benignas e inocuas son categorías distintas | Destilación §7; LEL kernel v2 §9 |
| P-09 | Quién da de alta transportistas, bioinformáticos y gerentes médicos; seguridad del autoregistro de administrativos | Destilación §7; LEL kernel v2 §9 |
| P-10 | Contador global por Paciente o por Estudio; actor/mecanismo que registra inasistencia; reinicio; estudios con obra social; conservación/vinculación del pago anterior y nuevo importe | Reformulado por D-16, PO-20261021 §7. Umbral > 5 y retorno a pago confirmados; no borrar pago ni inventar devolución. El antecedente de quinta inasistencia queda sustituido; fase 09 (2026-11-18): criterio técnico provisorio, contador por Estudio sin reinicio y registro por comando de simulación; tras el retorno a Por pagar solo rehabilita un Pago posterior, y el caso de obra social y el importe siguen abiertos; sin reinicio, la siguiente inasistencia después de un Pago nuevo vuelve a Por pagar |
| P-11 | Inclusión definitiva del administrador general, optimización de rutas y mejoras deseables | Destilación §§5–7; LEL kernel v2 §9 |
| P-12 | Lista de avisos internos: evidencia con diferente firmeza entre entrevista y destilación | Entrevista y LEL kernel v2, símbolo Aviso |
| P-13 | Denominación del estado posterior a pago/autorización y anterior a turno | LEL v3.1 p. 52; habilitación confirmada, nombre pendiente; resuelto por D-28 (2026-11-18) |
| P-14 | Otros destinos del Estudio tras cancelación, inasistencia, logística, remuestreo y reanálisis | LEL v3.1 p. 52; D-16 resuelve retorno > 5, no los demás intervalos ni tratamiento del reanálisis; fase 09 (2026-11-18): tras cancelación o inasistencia (5 o menos) el Estudio queda en Turno sacado sin turno activo, y con Muestra insuficiente queda en Listo para retirar hasta el nuevo turno (ESC-43), como criterios técnicos provisorios |
| P-15 | Eventos temporales, métricas y granularidad | LEL v3.1 p. 52; tablero fuera del alcance implementado |
| P-16 | Origen/formato del aviso automático de extracción; identificación y duplicados | LEL v3.1 pp. 12/53; análisis anterior zona gris 9; fase 09 (2026-11-18): un comando simula el aviso y crea la Muestra del turno, como criterio técnico |
| P-17 | Quién comunica Muestra inutilizable y en qué punto, sin procesos internos de Facility | LEL v3.1 pp. 40/53 |
| P-18 | Actor del cierre físico y señal que registra sellado del lote | LEL v3.1 p. 53; el actor lo fija D-27 (2026-11-17) |
| P-19 | API de Patologías: tratamiento de la respuesta, cero/múltiples coincidencias, respuesta «no compatible con patologías lisosomales» cuando V01 se cumple, y confirmación/descarte médico | PO-20261021 §1; no atribuir a SNOMED. Reformulado por D-23 (2026-11-07): la identidad es el CDSS (módulo 4 de la cátedra); su endpoint concreto llega con la clave del grupo |
| P-20 | Nueva consulta del Familiograma inmediata al guardar o al visualizar | PO-20261021 §2 |
| P-21 | Retiro de Patología en el nuevo flujo y tratamiento de Genes que dejan de ser obligatorios | PO-20261021 §3; sin eliminación automática supuesta |
| P-22 | Versión del catálogo de Genes de Hallazgos secundarios | PO-20261021 §4; costo conserva P-04 |
| P-23 | Catálogo de actividades, bandeja compartida/asignada e intervención administrativa en autorización ministerial | PO-20261021 §8; integración automática vigente |
| P-24 | Orden de selección de Muestras y política entre varios lotes incompletos elegibles | PO-20261021 §9; no se establece un único lote abierto |
| P-25 | Canal del reclamo a obra social, existencia de endpoint, formato y operación dentro/fuera de la aplicación | PO-20261021 §11; la transcripción referida termina sin confirmarlo |
| P-26 | Quién arma la Orden del día y cuándo queda fija; si el orden lo propone el módulo de optimización de recorrido (deseable, P-11) | O34 I3 («El sistema pone a disposición»); ESC-19; módulo 9 de la cátedra; conciliación del modelo v1.3, 2026-11-07 |
| P-27 | Quién da de alta y mantiene los Centros de extracción y las Provincias, y con qué dirección | O30, O34, S10; el modelo v1.3 solo tiene `ubicación`; conciliación 2026-11-07 |
| P-28 | Quién configura la estrategia del CDSS (más síntomas, más cardinales coincidentes o menor diferencia) y cuál se usa por defecto. La estrategia de «más cardinales coincidentes» supone varios cardinales por patología, contra O11 y S08 I3 (uno solo) | Módulo 4 de la cátedra; D-23; conciliación 2026-11-07 |
| P-29 | Umbral de edad del Tutor: el Análisis v1.1 §2.2 indica menores de 18 años con correo del tutor asociado, y el Modelo conceptual v1.1 C12 afirma que el umbral no está documentado | S04, D-22, ESC-46/59–63; conciliación 2026-11-07 |
| P-30 | Canales de aviso: el módulo 7 ofrece WhatsApp, Telegram y mail; el Análisis v1.1 §1 deja WhatsApp fuera de alcance y los canales adicionales son la zona 27. Mientras no se decida, solo correo | O41; Análisis v1.1 §1 y §5 zona 27; conciliación 2026-11-07 |
| P-31 | Uso de `confirmaDiagnostico` y `hallazgosSecundarios` del módulo Apigen. El core no infiere diagnóstico definitivo (O38, PO-20261021 §1) y el resultado lo consigna el Bioinformático (S06 I13); el registro de hallazgos secundarios encontrados no tiene modelo (O23) | Módulo 5 de la cátedra; S12; conciliación 2026-11-07 |
| P-32 | Si El sistema invoca el alta del estudio en el módulo de Obras sociales (nombre del paciente y fecha) y con qué uso, dado que la decisión la registra el Administrativo | Módulo 6 de la cátedra; D-25; ESC-14 |
| P-33 | Identidad común entre los Síntomas que el Gerente médico define como cardinal o secundarios de cada Patología (ESC-08/09, O11) y los SCTID que el Médico tratante selecciona en SNOMED. V01 (D-23) los compara, pero ningún documento fija que el catálogo del Gerente use SCTID ni que SNOMED y el CDSS compartan catálogo. Tampoco está documentado que el Gerente médico consulte SNOMED | D-09, D-23; GenLab P04; análisis de la fase 03 del 2026-11-17 |
| P-34 | Formato del Familiograma: el Módulo de familiograma devuelve una imagen SVG y el LEL (O22, S14 I2) nombra un PDF. Si se conserva el SVG, se convierte o se ajusta el LEL | Módulo 1 de la cátedra; GenLab §9.4; análisis de la fase 03 del 2026-11-17 |
| P-35 | Clasificación de la variante: S06 I11 y V17 paso 5 dicen que la API bioinformática la informa y el Bioinformático registra esa clasificación, pero el contrato de Apigen no garantiza el campo (puede venir nulo). Qué hacer cuando la API no informa clasificación | S06 I11, V17, O08, P-08; GenLab §8.7; `docs/guias/integraciones.md` §5; planificación fase 11, 2026-11-17 |
| P-36 | Orden entre los avisos al Médico tratante y al Paciente y el paso a Informado: V18 avisa antes de registrar Informado (pasos 3–5) y ESC-26/27 avisan después (ep. 11–13). Criterio técnico provisorio: pasar a Informado y avisar después de confirmar la transacción | V18; ESC-26, ESC-27; O41 I4/I5; planificación fase 11, 2026-11-17 |
| P-37 | Si la Muestra insuficiente (menos de 2 ml, E18) viaja en un Sample set o queda fuera hasta el remuestreo. Criterio técnico provisorio de la fase 10: no entra en un lote | E18, R-03, ESC-43; `docs/guias/modelo_datos.md` ajuste 25; planificación fase 10, 2026-11-17 |
| P-38 | Valor de `Pago.origen` para pago con tarjeta simulada en cuotas | Vacío detectado al planificar Feature 6 (Fase 08, 2026-11-23): `models.py` línea 81-82 deja el significado de `origen` pendiente; no hay documento que defina valores más allá de `"particular_simulado"` (Feature 3) y `"mercadopago"` (Feature 5). **Decisión técnica derivada (no del PO):** usar `"particular_tarjeta"` para distinguir del pago simulado simple y del pago Mercado Pago. |
| P-39 | Fuente de cotización USD→ARS para preview de cuotas en pago con tarjeta simulada | Vacío detectado al planificar Feature 6 (Fase 08, 2026-11-23): el plan menciona conversión a ARS para preview de cuotas pero no define la fuente. **Decisión técnica derivada (no del PO):** reusar `settings.MERCADOPAGO_USD_ARS_RATE` (ya definido para Factura C en `services_facturacion.py`) como cotización de referencia para el preview frontend. |
| P-40 | Conjunto de cuotas válidas `{1, 3, 6, 12}` y código de error HTTP | Vacío detectado al planificar Feature 6 (Fase 08, 2026-11-23): ningún documento de nivel 0 ni de Feature 5 define el conjunto válido (Feature 5 usa `ge=1, le=12`, rango continuo). **Decisión técnica derivada (no del PO):** validar `cuotas_totales` en `{1, 3, 6, 12}` en el schema Pydantic de `PagoIn`, devolviendo 422 para otro valor (validación de entrada, consistente con CT-O1 de app/AGENTS.md). |
| P-41 | Convivencia de botones de pago particular ("Pagar (simulado)", "Pagar con Mercado Pago", "Pagar con tarjeta") | Vacío detectado al planificar Feature 6 (Fase 08, 2026-11-23): no hay decisión del PO ni del equipo sobre si deben coexistir o reemplazar. **Instrucción del usuario del 2026-11-23:** reemplazar `"Pagar (simulado)"` por `"Pagar con tarjeta"` en `Presupuesto.tsx`. |

Los restantes interrogantes de las treinta zonas grises originales se conservan con estado actualizado en [Análisis v1.1 §5](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md#5-cuestiones-abiertas-y-antecedentes); no se consideran cerrados por no tener un ID P propio.

## Historial de sustituciones

- D-02 mantiene su granularidad; D-14 sustituye exclusivamente la dependencia terminológica de Corea. Etiquetas anteriores en la copia histórica v1.1 y PDF v3.1.
- D-07 conserva kernel v2 como antecedente. No se confunde su inventario de 100 símbolos/373 impactos con el PDF v3.1 de 105 símbolos ni con v3.2 de 108.
- P-07 anterior dejaba fijo/porcentaje abierto. D-19 confirma porcentaje y conserva pendiente el soporte adicional de importe fijo.
- P-10 anterior decía «Quinta inasistencia: pérdida del pago y retorno a por pagar; fue improvisado en la entrevista» (seg. 060 según registro heredado). D-16 sustituye esa formulación por > 5 y retorno confirmado; no confirma pérdida contable, borrado ni devolución.
- D-09 decía «Contrato pendiente» (v1.2). Desde v1.3 (2026-10-28) remite al contrato de la API (endpoint único); la redacción anterior está en la copia histórica v1.2.
- D-22 (2026-11-01) sustituye la jerarquía Usuario → seis subtipos del modelo conceptual v1.0. Esa versión queda como antecedente en la carpeta «Modelo de datos».
- D-24 (2026-11-07) sustituye la entrega de una URL del laboratorio a FedEx (V14 pasos 3–4, S17 I2, O35 I8/I16, ESC-21 ep. 4, ESC-22 ep. 1–2): ahora FedEx devuelve la URL de estado. La redacción anterior está en la copia histórica v1.4.
- P-19 (v1.4) decía «identidad, endpoint, respuesta, cero/múltiples coincidencias y confirmación/descarte médico». D-23 (2026-11-07) fija la identidad (CDSS) y P-19 conserva el tratamiento de la respuesta.
- El resto de sustituciones por documento, símbolo y escenario se detalla en PO-20261021 y la matriz. Las fuentes F1–F5/A1–A3 se preservan como referencias heredadas; no se afirma haberlas consultado en esta revisión.

## Procedimiento de cambio
Al recibir una corrección: (1) citar origen, fecha y responsable; (2) marcar decisión sustituida si corresponde; (3) actualizar este registro y `CONTEXTO_DOMINIO.md`; (4) revisar impactos, estados y escenarios afectados; (5) anotar cambios sin borrar decisiones históricas. Si solo existe una inferencia, registrarla como **hipótesis**, nunca como decisión confirmada.

## Advertencia de portabilidad
Este registro documenta decisiones evidenciadas en el material del proyecto disponible y contexto conversacional accesible; **no certifica que todas las conversaciones históricas hayan sido volcadas exhaustivamente**. Contrastarlo con actas y nuevos acuerdos del equipo.
