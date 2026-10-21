# Aclaraciones posteriores del Product Owner

**Versión 1.0 · Registro 2026-10-21.** Fuente **PO-20261021**: instrucción del usuario en esta sesión, once cambios atribuidos expresamente a aclaraciones posteriores del PO. La fecha identifica su incorporación al repositorio; la fecha de la reunión y sus segmentos de transcripción no fueron suministrados. Cada apartado de la fuente se identifica como §1 a §11. No se atribuyen estas afirmaciones a F3.

Este documento conserva la evidencia y las sustituciones. La especificación completa vigente se consulta desde [ESPECIFICACION_VIGENTE.md](ESPECIFICACION_VIGENTE.md). Los PDF anteriores permanecen como antecedentes; sus reglas incompatibles quedan sustituidas por esta revisión. **Firme** significa confirmado por la aclaración indicada; **Criterio técnico derivado** expresa una consecuencia de integridad, no una tecnología elegida por el PO. **Pendiente** no autoriza a implementar una respuesta supuesta.

## 1 Patología sospechada a partir de síntomas

**Firme · D-10 · PO-20261021 §1.** Médico tratante registra los síntomas. El sistema consulta la API correspondiente, recibe la patología sospechada y autocompleta ese dato. No exige que el médico escriba o seleccione manualmente la patología como origen del flujo. La sugerencia es presuntiva: no equivale al diagnóstico definitivo. Se conserva la validación de síntoma cardinal o al menos dos secundarios; el caso familiar asintomático continúa abierto (P-01).

**Sustituye:** selección o ingreso manual de patología/diagnóstico presuntivo como inicio del alta en Análisis §§2.2, 2.3 y 4; LEL S02, O11–O20, V01–V02; ESC-03, ESC-06, ESC-35, ESC-51–55. También sustituye la afirmación general de que solo se comprueba coincidencia y nunca se obtiene una patología a partir de síntomas. La inferencia definitiva de diagnóstico sigue sin atribuirse a El sistema.

**Pendiente · P-19:** identidad del módulo, endpoint, respuesta, cero o varias coincidencias, confirmación y descarte por el médico. D-09 solo respalda autocompletado terminológico de síntomas con API SNOMED; no confirma que esta API sugiera patologías.

**Comprobación documental CA-01:** dados síntomas y una respuesta de la API con patología sospechada, El sistema autocompleta esa patología sin pedir escritura manual al médico. No especificar resultados para cero o varias coincidencias.

## 2 Información familiar y familiograma

**Firme · D-11 · PO-20261021 §2.** La información familiar es el dato de origen; el familiograma es su representación generada por el módulo. El sistema puede conservar el PDF, detecta su desactualización tras cambios en el origen y vuelve a obtenerlo antes de mostrarlo como correspondiente a los datos actuales. Agregar un pariente es un cambio explícitamente incluido. La mera existencia del archivo guardado no acredita actualidad.

**Criterio técnico derivado CT-01:** una marca de modificación o versiones puede detectar el cambio. Ninguno de esos mecanismos queda impuesto como tecnología.

**Pendiente · P-20:** consulta inmediata al guardar o diferida hasta la visualización.

**Sustituye:** reutilización del PDF por su sola existencia, donde la documentación o maqueta la sugiera. **CA-02:** generar familiograma, agregar familiar y comprobar que la siguiente visualización presentada como actual incorpora al familiar.

## 3 Genes requeridos por patología

**Firme · D-12 · PO-20261021 §3.** Todos los genes asociados a cada patología incluida en el estudio son obligatorios. Médico tratante puede agregar genes adicionales, pero no desmarcar genes requeridos por una patología que permanezca incluida. El sistema mantiene la coherencia del conjunto de genes frente a cambios de patologías.

**Criterio técnico derivado CT-02:** el backend impide guardar un estudio sin genes obligatorios incluso mediante una solicitud directa; una casilla deshabilitada es insuficiente. Un gen compartido permanece obligatorio mientras alguna patología incluida lo requiera. Retirar una patología no implica borrar automáticamente todos sus genes ni los requeridos por otra razón.

**Pendiente · P-21:** operación para retirar una patología dentro del nuevo flujo de sugerencias y tratamiento de los genes que dejan de ser obligatorios.

**Sustituye:** selección discrecional de genes informados por Bioinformática API (LEL S02, O05, O11, V02; ESC-06, ESC-53–55). **CA-03:** un estudio con Pompe rechaza un guardado sin sus genes asociados, también por solicitud directa a la API. El identificador concreto de esos genes lo determina el contrato de Bioinformática API, no esta aclaración.

## 4 Solicitud global de hallazgos secundarios

**Firme · D-13 · PO-20261021 §4.** Médico tratante elige incluir o excluir el análisis del conjunto completo de genes de hallazgos secundarios. El sistema incorpora el conjunto completo al activar la opción; no permite seleccionar individualmente un subconjunto. Desactivar la opción retira la solicitud adicional. Un gen requerido también por una patología permanece por ese motivo. La solicitud del análisis es distinta de los hallazgos efectivamente encontrados y registrados después.

**Pendiente · P-04 y P-22:** costo y versión del catálogo, respectivamente. **Sustituye:** cualquier interpretación de la opción como selección individual de genes/hallazgos. **CA-04:** activación con conjunto completo; desactivación sin solicitud adicional y con conservación de genes requeridos por patologías.

## 5 Facility de secuenciación

**Firme · D-14 · PO-20261021 §5.** El participante externo se denomina **Facility de secuenciación**, independientemente del proveedor o ubicación. Conserva las operaciones externas de recepción, procesamiento y entrega de datos individuales.

**Aclaración del proyecto N-01:** para esta revisión se adopta la normalización propuesta por el usuario. La terminología genérica está confirmada por el PO; la redacción completa de las etiquetas es una normalización documental, no una transcripción literal aprobada.

| ID conservado | Etiqueta histórica | Etiqueta normalizada |
|---|---|---|
| S18 | Corea | Facility de secuenciación |
| E13 | En viaje a Corea | En viaje a la Facility de secuenciación |
| E14 | Siendo procesado en Corea | Siendo procesado en la Facility de secuenciación |
| E15 | Datos crudos recibidos desde Corea | Datos crudos recibidos desde la Facility de secuenciación |
| E16 | En análisis de un bioinformático | En análisis de un bioinformático |

**Pendiente conservado P-03:** señal externa de recepción e inicio de procesamiento. Se retira de ESC-23 la notificación inventada. Las cuatro situaciones no se fusionan.

**Criterio técnico derivado CT-03:** antes de un futuro cambio de código, revisar etiquetas, enumeraciones y contratos. Esta edición no renombra valores persistidos, identificadores públicos ni migra datos. **CA-05:** la especificación distingue viaje, procesamiento, datos recibidos y toma por bioinformático con los mismos identificadores funcionales.

## 6 Acceso del médico a estudios

**Firme · D-15 · PO-20261021 §6.** Navegación, títulos y accesos equivalentes del médico se denominan **Estudios de mis pacientes**. Sustituye «Mis estudios» y «Estudios» cuando designen ese acceso. No cambia la entidad Estudio ni concede permisos nuevos. **CA-06:** las referencias vigentes de presentación usan esa etiqueta; las maquetas históricas se identifican como antecedentes pendientes de adecuación visual.

## 7 Retorno a pago por inasistencias

**Firme · D-16 · PO-20261021 §7.** La condición es `cantidad de inasistencias > 5`: cinco no disparan el retorno, la sexta sí. El estudio vuelve a la instancia de pago, representada por **Por pagar**, y deja de estar habilitado para continuar el circuito hasta resolver nuevamente la instancia económica. Cancelación e inasistencia son situaciones distintas; no se suman cancelaciones al contador por inferencia.

**Sustituye:** quinta inasistencia, pérdida del pago como regla irrevocable y anotación del umbral/retorno como propuesta pendiente (Análisis §§2.10 y 4; DECISIONES P-10; LEL P-10, E02/E06; ESC-42).

**Pendiente · P-10 reformulado:** contador global por paciente o por estudio; actor o mecanismo que determina inasistencia; reinicio; tratamiento de estudios autorizados por obra social; conservación y vinculación del pago anterior e importe nuevo. Volver a pago no significa borrar operaciones previas ni efectuar una devolución. El requisito previo de registro financiero se conserva; su tratamiento contable detallado sigue abierto.

**CA-07:** con cinco inasistencias no se dispara esta regla; con seis El sistema devuelve el estudio a pago y bloquea la continuación por la habilitación previa. No se define un nuevo cobro para obra social ni un importe sin resolver P-10.

## 8 Bandeja del administrativo

**Firme · D-17 · PO-20261021 §8.** La pantalla inicial del Administrativo del laboratorio central muestra actividades pendientes agrupadas por tipo, sus cantidades y acceso desde cada grupo a sus elementos. Conserva el acceso al estudio y su circuito. Se organiza alrededor de acciones pendientes. El rol es distinto del Administrador general, cuya inclusión sigue pendiente.

«Generación de presupuesto: 30 estudios» y «autorización del Ministerio: 15 sample sets» son ejemplos, no cantidades fijas ni catálogo aprobado. La integración automática CSV/PDF del Ministerio se conserva.

**Pendiente · P-23:** catálogo definitivo, bandeja compartida o asignada y eventual intervención del administrativo en autorización ministerial. No se incorporan reparto, prioridades ni vencimientos sin respaldo. **CA-08:** abrir la bandeja, consultar cantidades por actividad, acceder a sus elementos y al detalle del estudio. La autorización ministerial no se presenta como tarea manual confirmada.

## 9 Formación automática de sample sets

**Firme · D-18 · PO-20261021 §9.** La llegada registrada de muestras al central dispara automáticamente la formación o completado de sample sets con las muestras recibidas y disponibles. No requiere abrir una pantalla ni un botón administrativo. Puede combinar muestras de distintos transportistas y conserva el origen de cada muestra. El administrativo ve los lotes ya generados. Se mantienen diez como capacidad normal, la espera del incompleto, la prohibición de reabrir sellados y Pompe urgente sin omitir pago, Ministerio o retiro ordinario de FedEx.

**Criterios técnicos derivados CT-04 y CT-05:** una muestra no se asigna a dos lotes; dos entregas simultáneas no pueden exceder la capacidad normal. No se impone una estrategia de bloqueo o transacción concreta.

**Pendiente · P-24:** orden de selección y política entre varios lotes incompletos elegibles. No queda establecido que solo exista un lote abierto.

**Fuera de alcance confirmado:** pérdida de muestras por el transportista. **Sustituye:** dependencia del armado respecto de la interacción del administrativo y pertenencia exclusiva por transportista, donde estuvieran sugeridas. **CA-09a:** 32 muestras, circuito normal y sin otros lotes por completar, producen 10 + 10 + 10 + 2. **CA-09b:** un lote abierto con tres muestras de un transportista se completa con siete de otro; el origen de las diez permanece trazable.

## 10 Cupones masivos y distribución digital

**Firme · D-19 · PO-20261021 §10.** Gerente médico indica cantidad y descuento porcentual; El sistema permite crear esa cantidad en una operación. Para asignar a un médico, el gerente elige un médico ya registrado de la lista interna, consulta agrupaciones disponibles por descuento y elige grupo y cantidad. No se consulta al Ministerio para seleccionar o validar al médico.

Médico tratante asigna digitalmente una unidad de cupón de su disponibilidad a un paciente. El sistema la deja disponible al paciente y reduce la disponibilidad del médico: diez menos una unidad deja nueve. Asignación al paciente y aplicación al pago son operaciones distintas; se conserva el circuito posterior de validación y consumo contra el módulo de cupones.

**Criterios técnicos derivados CT-06 y CT-07:** no asignar más unidades que las disponibles ni la misma unidad simultáneamente a dos destinatarios. El modelo representa unidades, no un código reutilizable treinta veces. No se prescribe el mecanismo de concurrencia.

**Pendiente · P-07 reformulado:** límites de generación/asignación, soporte adicional de descuentos de importe fijo, compatibilidad con obra social y tratamiento de cupones con igual descuento pero vigencias diferentes. El porcentaje queda confirmado; las reglas concretas de vigencia no quedan cerradas. «30 cupones del 30 %» es solo un ejemplo.

**Sustituye:** creación/asignación exclusivamente de una unidad por operación, distribución solo física y tipo porcentual aún no confirmado. **CA-10a:** generar treinta unidades al 30 % en una operación y asignar una cantidad disponible a un médico registrado sin Ministerio. **CA-10b:** médico con diez unidades asigna una al paciente; quedan nueve y no se registra todavía un pago ni consumo por aplicación.

## 11 Reclamo directo ante obra social

**Firme · D-20 · PO-20261021 §11.** Paciente gestiona directamente el reclamo ante la obra social. Se elimina al administrativo como receptor/intermediario del reclamo; conserva su responsabilidad de gestionar y registrar la autorización inicial. La presentación del reclamo no equivale a autorización favorable.

**Sustituye:** continuación administrativa del reclamo y envío obligatorio del PDF por el administrativo (LEL V06, E05; ESC-40; referencias equivalentes de pantallas). El requisito anterior de carga obligatoria en la aplicación de PDF judicial deja de ser una interfaz confirmada de este reclamo.

**Pendiente · P-25:** existencia de endpoint en módulo de obras sociales, canal, formato documental y gestión dentro o fuera de la aplicación. No se confirma que haya endpoint. **CA-11:** escenario de reclamo con Paciente y Obra social como participantes, sin remisión administrativa ni carga de PDF impuesta. No especificar controles o transporte digital hasta definir el canal.

## Registro de conservación y validación

Las referencias históricas F1–F5 y A1–A3 se conservan en la revisión del LEL; se agrega PO-20261021. La línea base kernel v2 no está disponible y no se afirma haberla cotejado. El LEL v3.1 accesible contiene 105 símbolos; su inventario difiere del kernel v2 citado por AGENTS.md y se registra sin borrar esa historia.

Las comprobaciones CA-01–CA-11 son criterios de aceptación documentados. Esta tarea no ejecuta comprobaciones de la aplicación ni modifica su código. La revisión de escenarios comprueba componentes, numeración, secuencia y referencias; la conformidad formal con F1/F2 queda pendiente por ausencia de esas fuentes.
