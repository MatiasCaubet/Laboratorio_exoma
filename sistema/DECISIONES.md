# DECISIONES.md — Registro de decisiones y cuestiones abiertas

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
| D-09 | **El equipo desarrolla la API SNOMED** a partir de la release RF2 de SNOMED CT Argentina Edition 20260820; se entrega antes que El sistema (≈ 2 semanas la API, ≈ poco más de un mes El sistema, fechas a confirmar) | Instrucción del equipo (Matías Caubet), 2026-10-20 | S13 se actualiza en LEL v3.2; Análisis v1.1 §§1/2.2/5 precisa la frontera. **Contrato definido el 2026-10-28**, por instrucción del equipo y de la cátedra (no del PO): endpoint único `GET /terminologia/sintomas` que devuelve el resultado exacto o los Síntomas más cercanos, desplegado en Supabase, ver `API - SNOMED/API_SNOMED/docs/CONTRATO_API.md` y sus decisiones API-15 a API-19. Lo reflejan `CONTEXTO_DOMINIO.md` v1.4, la noción de S13 del LEL v3.2 y el Análisis v1.1 §1 y §5 (zona 26), actualizados el 2026-10-28. No atribuye a SNOMED la función de sugerir patologías de D-10. Ver el [WBS compartido](https://claude.ai/artifact/88rDUvbdJ2Wj6KfiVuyd1R) (copia estática en «Documentación de requerimientos/Productos de especificación de requerimientos/WBS.html»). |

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
| P-02 | Actor que registra el volumen de la muestra | LEL kernel v2 §9; entrevista segmento 059 |
| P-03 | Señal/evento mediante el cual El sistema conoce recepción e inicio de procesamiento en la Facility de secuenciación | LEL kernel v2 §§8–9; LEL v3.1 E13/E14; D-14 no lo resuelve |
| P-04 | Costo de hallazgos secundarios | Destilación §7; LEL kernel v2 §9 |
| P-05 | Precio y actor que solicita/selecciona nuevos genes para reanálisis | LEL kernel v2 §9 |
| P-06 | Tratamiento de cobertura parcial por obra social | Destilación §7; LEL kernel v2 §9 |
| P-07 | Límites de generación/asignación, soporte adicional de importe fijo, compatibilidad con obra social y agrupación de igual descuento con distintas vigencias | Reformulado por D-19, PO-20261021 §10: descuento porcentual confirmado; no confirma importes fijos ni reglas concretas de vigencia |
| P-08 | Si variantes benignas e inocuas son categorías distintas | Destilación §7; LEL kernel v2 §9 |
| P-09 | Quién da de alta transportistas, bioinformáticos y gerentes médicos; seguridad del autoregistro de administrativos | Destilación §7; LEL kernel v2 §9 |
| P-10 | Contador global por Paciente o por Estudio; actor/mecanismo que registra inasistencia; reinicio; estudios con obra social; conservación/vinculación del pago anterior y nuevo importe | Reformulado por D-16, PO-20261021 §7. Umbral > 5 y retorno a pago confirmados; no borrar pago ni inventar devolución. El antecedente de quinta inasistencia queda sustituido |
| P-11 | Inclusión definitiva del administrador general, optimización de rutas y mejoras deseables | Destilación §§5–7; LEL kernel v2 §9 |
| P-12 | Lista de avisos internos: evidencia con diferente firmeza entre entrevista y destilación | Entrevista y LEL kernel v2, símbolo Aviso |
| P-13 | Denominación del estado posterior a pago/autorización y anterior a turno | LEL v3.1 p. 52; habilitación confirmada, nombre pendiente |
| P-14 | Otros destinos del Estudio tras cancelación, inasistencia, logística, remuestreo y reanálisis | LEL v3.1 p. 52; D-16 resuelve retorno > 5, no los demás intervalos ni tratamiento del reanálisis |
| P-15 | Eventos temporales, métricas y granularidad | LEL v3.1 p. 52; tablero fuera del alcance implementado |
| P-16 | Origen/formato del aviso automático de extracción; identificación y duplicados | LEL v3.1 pp. 12/53; análisis anterior zona gris 9 |
| P-17 | Quién comunica Muestra inutilizable y en qué punto, sin procesos internos de Facility | LEL v3.1 pp. 40/53 |
| P-18 | Actor del cierre físico y señal que registra sellado del lote | LEL v3.1 p. 53 |
| P-19 | API de Patologías: identidad, endpoint, respuesta, cero/múltiples coincidencias y confirmación/descarte médico | PO-20261021 §1; no atribuir a SNOMED |
| P-20 | Nueva consulta del Familiograma inmediata al guardar o al visualizar | PO-20261021 §2 |
| P-21 | Retiro de Patología en el nuevo flujo y tratamiento de Genes que dejan de ser obligatorios | PO-20261021 §3; sin eliminación automática supuesta |
| P-22 | Versión del catálogo de Genes de Hallazgos secundarios | PO-20261021 §4; costo conserva P-04 |
| P-23 | Catálogo de actividades, bandeja compartida/asignada e intervención administrativa en autorización ministerial | PO-20261021 §8; integración automática vigente |
| P-24 | Orden de selección de Muestras y política entre varios lotes incompletos elegibles | PO-20261021 §9; no se establece un único lote abierto |
| P-25 | Canal del reclamo a obra social, existencia de endpoint, formato y operación dentro/fuera de la aplicación | PO-20261021 §11; la transcripción referida termina sin confirmarlo |

Los restantes interrogantes de las treinta zonas grises originales se conservan con estado actualizado en [Análisis v1.1 §5](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md#5-cuestiones-abiertas-y-antecedentes); no se consideran cerrados por no tener un ID P propio.

## Historial de sustituciones

- D-02 mantiene su granularidad; D-14 sustituye exclusivamente la dependencia terminológica de Corea. Etiquetas anteriores en la copia histórica v1.1 y PDF v3.1.
- D-07 conserva kernel v2 como antecedente. No se confunde su inventario de 100 símbolos/373 impactos con el PDF v3.1 de 105 símbolos ni con v3.2 de 108.
- P-07 anterior dejaba fijo/porcentaje abierto. D-19 confirma porcentaje y conserva pendiente el soporte adicional de importe fijo.
- P-10 anterior decía «Quinta inasistencia: pérdida del pago y retorno a por pagar; fue improvisado en la entrevista» (seg. 060 según registro heredado). D-16 sustituye esa formulación por > 5 y retorno confirmado; no confirma pérdida contable, borrado ni devolución.
- D-09 decía «Contrato pendiente» (v1.2). Desde v1.3 (2026-10-28) remite al contrato de la API (endpoint único); la redacción anterior está en la copia histórica v1.2.
- D-22 (2026-11-01) sustituye la jerarquía Usuario → seis subtipos del modelo conceptual v1.0. Esa versión queda como antecedente en la carpeta «Modelo de datos».
- El resto de sustituciones por documento, símbolo y escenario se detalla en PO-20261021 y la matriz. Las fuentes F1–F5/A1–A3 se preservan como referencias heredadas; no se afirma haberlas consultado en esta revisión.

## Procedimiento de cambio
Al recibir una corrección: (1) citar origen, fecha y responsable; (2) marcar decisión sustituida si corresponde; (3) actualizar este registro y `CONTEXTO_DOMINIO.md`; (4) revisar impactos, estados y escenarios afectados; (5) anotar cambios sin borrar decisiones históricas. Si solo existe una inferencia, registrarla como **hipótesis**, nunca como decisión confirmada.

## Advertencia de portabilidad
Este registro documenta decisiones evidenciadas en el material del proyecto disponible y contexto conversacional accesible; **no certifica que todas las conversaciones históricas hayan sido volcadas exhaustivamente**. Contrastarlo con actas y nuevos acuerdos del equipo.
