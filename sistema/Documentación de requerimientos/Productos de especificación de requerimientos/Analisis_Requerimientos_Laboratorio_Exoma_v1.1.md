# Análisis de requerimientos del laboratorio de exoma clínico

**Versión 1.1 · 2026-10-21.** Revisión completa del [análisis anterior](Analisis_Requerimientos_Laboratorio_Exoma%20(1).pdf), que se conserva como antecedente. Incorpora D-01–D-09 y [las once aclaraciones posteriores del PO](ACLARACIONES_PO_2026-10-21.md), D-10–D-20. No reemplaza los hechos de la entrevista por inferencias. Las referencias al análisis anterior identifican evidencia de trabajo accesible; la entrevista y sus auxiliares originales no están disponibles en esta revisión.

Las reglas **Firme** se conservan de la especificación de trabajo o se identifican expresamente como confirmación posterior del PO. **Aclaración del proyecto** identifica decisiones del equipo y normalizaciones. **Criterio técnico derivado** identifica controles necesarios de integridad sin imponer tecnología. **Deseable**, **Pendiente** y **Fuera de alcance** mantienen esa condición. El registro de pendientes y su procedencia se centraliza en [DECISIONES.md](../../DECISIONES.md).

## 1 Objetivo y frontera

**Firme en la especificación de trabajo:** construir El sistema del laboratorio central de La Plata para coordinar el estudio de exoma clínico desde el alta del paciente hasta el informe individual. El recorrido comprende alta, presupuesto, pago/autorización, turnos, extracción externa, trazabilidad de muestras, lotes, autorización ministerial, envío a la Facility de secuenciación, recepción de datos crudos, análisis bioinformático externo e informe. El sistema automatiza las operaciones respaldadas y conserva información financiera y temporal para análisis futuro. Fuente: análisis anterior §1; LEL S01 y O01.

**Aclaración del proyecto D-01:** cinco patologías: Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD. **Firme D-14:** el proveedor externo se denomina Facility de secuenciación; proveedor y ubicación pueden cambiar. La terminología no elimina etapas.

**Fuera de alcance:** operación interna de centros tercerizados, procesamiento interno de la Facility, pipeline bioinformático, pagos reales, WhatsApp y tablero gerencial implementado. **Fuera de alcance confirmado D-18:** modelar pérdida de muestras por el transportista. El macrosistema describe interacciones externas sin atribuir su implementación al core.

**Aclaración del proyecto D-09:** el equipo desarrolla la API SNOMED a partir de RF2 SNOMED CT Argentina Edition 20260820 y la entrega antes que el core. El resto de módulos se consume sin implementar sus operaciones internas. **Aclaración del proyecto, 28/10/2026:** el equipo y la cátedra, no el PO, definieron el contrato de la API SNOMED. Es un endpoint único de búsqueda de síntomas, desplegado en Supabase, que devuelve el síntoma exacto o los más cercanos como candidatos para que el médico elija (`API - SNOMED/API_SNOMED/docs/CONTRATO_API.md`). Los contratos y las simulaciones de los demás módulos, incluida la API de patologías (P-19), siguen pendientes. Fuente: DECISIONES D-09; sustituye la generalización del análisis anterior §§1 y 3 de que todas las APIs pertenecen a otros equipos.

## 2 Requerimientos funcionales

### 2.1 Usuarios y roles

**Firme en la especificación de trabajo:** Médico tratante, Paciente, Tutor para menor de edad, Administrativo del laboratorio central, Transportista, Bioinformático y Gerente médico tienen vistas propias. Los centros de extracción no son usuarios del core. Médicos y administrativos se autoregistran. Médico declara matrícula, varias especialidades de catálogo estandarizado, nombre, apellido, teléfono y correo. Administrativo y Bioinformático tienen nombre, apellido, teléfono y correo. El sistema envía credenciales al paciente y exige cambio de contraseña inicial. Fuente: análisis anterior §2.1; LEL S02–S10, O42 y O43.

**Pendiente P-09 y P-11:** quién da de alta los otros roles, protección del autoregistro administrativo e incorporación del Administrador general. ESC-07 es una propuesta heredada de alta del gerente, no una confirmación de iguales requisitos que el médico.

**Firme D-15:** el acceso del médico se llama **Estudios de mis pacientes**, con la misma denominación en navegación y títulos equivalentes. No cambia la entidad Estudio ni los permisos.

### 2.2 Alta del paciente y datos clínicos

**Firme en la especificación de trabajo:** Médico tratante registra DNI, nombre, apellido, nacimiento, teléfono, correo, resumen clínico, síntomas y tipo de sospecha clínica o familiar. Paciente existente se selecciona sin duplicarlo. Para menores de 18 años opera el padre o tutor y su correo queda asociado. El familiograma es opcional. Fuente: análisis anterior §2.2; LEL V01, S04 y O21–O22.

**Firme D-10:** Médico tratante ingresa los síntomas; El sistema consulta la API correspondiente, recibe la patología sospechada y autocompleta ese dato presuntivo. No exige elegirla o escribirla manualmente como origen del flujo. No equivale a diagnóstico definitivo. El autocompletado de terminología de síntomas por SNOMED se conserva, sin atribuirle el servicio de patología por síntomas. **Pendiente P-19:** identidad del módulo, endpoint, formato, cero/múltiples coincidencias y confirmación o descarte por el médico.

**Firme conservado:** se comprueba síntoma cardinal o al menos dos secundarios para la patología sospechada. **Pendiente P-01:** tratamiento de la sospecha familiar asintomática. La nueva obtención de patología no suprime esa validación ni decide ese caso. **Deseable:** dictado por voz con transcripción del resumen; la escritura manual se conserva. Fuente: LEL O17–O20, P-01; ESC-03/35/51/52, ESC-38 y ESC-64.

**Firme D-11:** Médico tratante registra información familiar con parentesco, nombre, síntomas y diagnóstico conocido. El sistema la envía al módulo de familiograma, que devuelve PDF. El sistema distingue origen y representación, detecta desactualización al cambiar el origen, incluido agregar pariente, y obtiene una representación actual antes de presentarla como actual. El PDF guardado no basta. **Criterio técnico derivado CT-01:** marca o versiones son posibles mecanismos. **Pendiente P-20:** regeneración inmediata o al visualizar. Fuente: PO-20261021 §2; LEL O22/O46; ESC-04, ESC-65–66.

### 2.3 Alta y composición del estudio

**Firme conservado:** solo Médico tratante inicia un Estudio. Paciente puede tener varios y consultar su historial. El estado inicial es Creado; cada Estudio tiene un solo estado de trazabilidad a la vez. Reanálisis reutiliza el exoma sin nueva extracción; inicio, selección de nuevos genes, costo y tratamiento de resultados siguen pendientes P-05/P-14. Fuente: análisis anterior §2.3; LEL O01 y V20.

**Firme D-10 y D-12:** las patologías sospechadas del estudio provienen de la respuesta de la API a los síntomas. El sistema obtiene de Bioinformática API todos los genes asociados a cada patología incluida y los incorpora obligatoriamente. Médico puede agregar genes adicionales; no puede desmarcar genes requeridos por patologías incluidas. El conjunto debe mantenerse coherente ante cambios de patologías. **Pendiente P-21:** cómo retirar una patología en el nuevo flujo y qué ocurre con los genes que dejan de ser obligatorios. No se presupone su eliminación automática.

**Criterio técnico derivado CT-02:** el backend rechaza guardar estudios sin genes obligatorios, incluso por solicitud directa a su API. Un gen compartido continúa requerido mientras alguna patología incluida lo necesite. El bloqueo visual no basta.

**Firme D-13:** la elección de hallazgos secundarios es global: incluir o excluir la solicitud del conjunto completo de genes informado por Bioinformática API. No se eligen genes secundarios individuales. Desactivar la opción retira esa solicitud adicional y conserva genes requeridos por patologías. Solicitud de análisis y hallazgos efectivamente encontrados se distinguen. **Pendiente P-04 y P-22:** costo, cómputo económico y versión del catálogo. Fuente: PO-20261021 §§3–4; LEL O05/O23 y V02; ESC-06/53–55, ESC-67–68.

### 2.4 Presupuesto y habilitación económica

**Firme conservado:** Administrativo emite Presupuesto, disponible al paciente. Precio documentado: USD 500 hasta cinco genes y USD 30 por adicional; precio base no modificable. El pago particular es simulado en una única operación. La cobertura se consulta al módulo de obras sociales; Administrativo tramita externamente por teléfono y registra autorizado/rechazado. Autorizado equivale a autorizado y pagado para habilitar turno. Se conserva registro financiero por paciente/obra social, operaciones y deuda para gestión futura. **Pendiente:** cobertura parcial P-06, moneda/tipo de cambio y detalle económico de hallazgos secundarios. Fuente: análisis anterior §§2.4 y 4; LEL V03–V05, O24–O27 y S21.

**Firme D-20:** después de rechazo, el reclamo lo gestiona directamente Paciente ante Obra social. Administrativo no recibe ni remite ese reclamo; conserva la autorización inicial. El reclamo no habilita turno por sí solo. **Pendiente P-25:** canal, existencia de endpoint, formato documental y presentación dentro o fuera de la aplicación. La carga de PDF judicial en El sistema no se mantiene como interfaz obligatoria confirmada. Fuente: PO-20261021 §11; LEL V06/O28/E05; ESC-40.

### 2.5 Turnos y asistencia

**Firme conservado:** turno después de pago o autorización, mapa de centros, agenda por centro, intervalos de 15 minutos, una persona por turno, lunes a viernes de 9 a 18 sin feriados. Cancelación sin penalidad. El sistema entrega orden con fecha, hora e indicaciones y consentimiento informado PDF para imprimir, completar, firmar y entregar. Firma el tutor para menores; el papel firmado no se almacena escaneado en el core. **Deseable:** recordatorios. Fuente: análisis anterior §2.5; LEL O30–O32 y V07–V08.

**Firme D-16:** `cantidad de inasistencias > 5` devuelve el estudio a la instancia de pago, representada por Por pagar, y bloquea la continuación por la habilitación económica previa. Cinco inasistencias no dispara la regla; la sexta sí. Cancelar no equivale a inasistir. No se borra el pago previo ni se inventa devolución. **Pendiente P-10 reformulado:** alcance del contador, actor de registro/determinación, reinicio, obra social, conservación/vinculación financiera y nuevo importe. Fuente: PO-20261021 §7; LEL E02/E06; ESC-42/69. El retorno confirmado no define por sí solo un cobro de obra social.

### 2.6 Extracción y logística al central

**Firme conservado:** Centro de extracción obtiene muestra y el aviso mediante bot permite actualizar a Listo para retirar. Se conservan mililitros. Menos de 2 ml exige remuestreo gratuito sobre el mismo Estudio; también se conserva remuestreo por muestra inutilizable. Actor/canal que carga volumen P-02, señal automática de origen P-16 y comunicación de inutilizabilidad P-17 continúan abiertos. No se crea un usuario del centro en el core. Fuente: LEL S10/S19, O33, V09/V19; ESC-17/18/43/50.

**Firme conservado:** un transportista por provincia, orden diaria de lunes a viernes sin feriados y orden fijo durante recorrido. Registra recogida y llegada al central; El sistema refleja la trazabilidad. **Deseable según confirmación:** optimización de rutas y seguimiento en mapa; alcance/precisión siguen abiertos. Fuente: análisis anterior §2.6; LEL S07, O34, V10–V11; P-11.

**Firme D-18:** llegada registrada dispara automáticamente formación o completado de sample sets con muestras recibidas y disponibles, sin pantalla ni botón del Administrativo. Pueden mezclar transportistas, conservando origen de cada muestra. Administrativo consulta lotes ya generados. Caso normal: 32 muestras sin lotes previos produce 10+10+10+2. Un lote abierto de tres de un transportista puede completarse con siete de otro. No impone un solo lote abierto.

**Criterios técnicos derivados CT-04/CT-05:** impedir doble asignación de muestra y sobrepasar capacidad normal por entregas concurrentes. **Pendiente P-24:** orden de selección y política entre lotes incompletos elegibles. **Fuera de alcance confirmado:** pérdida de muestras por transportista. Fuente: PO-20261021 §9; LEL O35 y V12; ESC-20/44/45/71/72.

### 2.7 Ministerio y envío a la Facility de secuenciación

**Firme conservado:** lotes normales de diez; incompletos esperan. Pompe urgente, menor de cuatro meses, permite preparar el lote tal como esté con todas las muestras, sin omitir habilitación económica, Ministerio ni retiro ordinario FedEx. No implica costo extra de urgencia. **Pendiente:** momento de evaluación de edad. Fuente: D-08; LEL E19.

**Firme conservado:** El sistema genera CSV de pacientes del lote apto, lo envía al Ministerio y recibe PDF de autorización, asociado al lote/estudios; CSV asociado a estudios. Administrativo programa retiro FedEx con fecha, hora de 9 a 18 y URL; FedEx impacta esa URL al retirar. Cada sample set es paquete independiente; sellado no se reabre. Actor/señal del cierre físico P-18; fallos de FedEx o Ministerio sin comportamiento cerrado. Fuente: análisis anterior §2.7; LEL V13–V14, O35–O36/O45.

**Firme D-14; normalización documental N-01:** En viaje a la Facility de secuenciación → Siendo procesado en la Facility de secuenciación → Datos crudos recibidos desde la Facility de secuenciación → En análisis de un bioinformático. **Pendiente P-03:** señal externa de recepción e inicio del procesamiento; no se inventa callback de la Facility. El cambio no renombra identificadores técnicos ni migra datos. Fuente: PO-20261021 §5; LEL E13–E16; ESC-22–25.

### 2.8 Datos crudos e informe

**Firme conservado:** Facility devuelve datos por estudio, simulables con ACTG. El sistema los asocia al estudio, registra Datos crudos recibidos desde la Facility de secuenciación y avisa a todos los bioinformáticos. Uno toma el estudio; El sistema registra responsable y cambia a En análisis de un bioinformático. La toma es distinta de la recepción. Pompe urgente aparece primero en la bandeja bioinformática. Fuente: D-02/D-08; LEL V15–V16.

**Firme conservado:** Bioinformático analiza mediante pipeline externo, selecciona gen y variantes consultadas a Bioinformática API, registra clasificación y resultado. Puede finalizar sin variantes. Informe individual PDF sobre plantilla, disponible y avisado por correo al médico y paciente; estado Informado. Positivo/negativo no autoriza inferir diagnóstico definitivo por El sistema. **Pendiente:** benigna/inocua P-08, firma/validación del informe, formato/tamaño/retención de datos crudos y tratamiento de VUS. Fuente: análisis anterior §2.8; LEL V17–V18, O08–O10/O37–O39; ESC-26/27.

### 2.9 Funciones transversales y cupones

**Firme conservado:** gerente mantiene patologías con síntoma cardinal y secundarios. Chatbot externo responde preguntas mediante El sistema. **Pendiente:** derivación humana y límites del chatbot; ESC-34 heredado no constituye confirmación de exclusión de derivación. Se conserva registro financiero y temporal; tablero futuro sin implementación actual. **Deseable:** lista de avisos internos, recordatorios, 2FA por correo ante dispositivo nuevo, voz y QR. Fuente: análisis anterior §2.9; clasificación consolidada del LEL; P-11/P-12/P-15.

**Firme D-19:** Gerente indica cantidad y porcentaje para creación conjunta de múltiples unidades de cupón. Selecciona médico registrado en la lista interna, consulta grupos disponibles por descuento y elige grupo/cantidad para asignar; no consulta al Ministerio para validar al médico. Médico asigna digitalmente una unidad disponible al paciente. El sistema la pone a disposición del paciente y reduce la del médico: diez pasa a nueve. Asignar no aplica al pago ni consume el cupón por uso. Treinta al 30 % es ejemplo, sin límite implícito.

**Firme conservado:** en aplicación al pago, el módulo controla vigencia/uso previo y consume/vence después de la operación. **Deseable:** presentación por QR; código numérico como alternativa. **Criterios técnicos derivados CT-06/CT-07:** no asignar más unidades de las disponibles ni la misma unidad a dos destinatarios concurrentemente. No se autoriza un código reutilizable treinta veces. **Pendiente P-07 reformulado:** límites, importe fijo adicional al porcentaje confirmado, compatibilidad con obra social y agrupación por igual descuento con diferentes vigencias. Fuente: PO-20261021 §10; LEL S08/S15/O29; ESC-30–33/74.

**Firme D-17:** pantalla inicial del Administrativo como bandeja de actividades pendientes por tipo y cantidades, acceso a los elementos y al detalle del estudio/circuito. Los ejemplos de presupuestos y autorizaciones ministeriales no fijan cantidades ni catálogo. El Ministerio sigue como integración automática. **Pendiente P-23:** catálogo, vista compartida o asignada e intervención administrativa ministerial. No se agregan reparto, prioridades o vencimientos. Fuente: PO-20261021 §8; LEL O47; ESC-70.

### 2.10 Estados y retrocesos

**Aclaración del proyecto:** el inventario de 19 estados/condiciones E01–E19 se conserva. Se diferencian entidad Estudio, Muestra, Sample set y autorización. Pompe urgente y aptitud/cantidad/sellado no son etapas excluyentes del Estudio. LEL E01–E19 especifica entradas y transiciones sin crear destinos no definidos.

**Firme:** Creado → instancia económica → Turno sacado → Listo para retirar → trazabilidad logística → viaje → procesamiento externo → datos recibidos → toma bioinformática → Informado. La notación resume el recorrido, no define un enumerado único. Remuestreo conserva estudio y pago. **Firme D-16:** más de cinco inasistencias devuelve a pago; cancelación no lo dispara. **Pendiente P-13/P-14:** nombre entre habilitación económica y reserva; otros reflejos intermedios del estudio, reanálisis y cancelación. Se conserva pendiente la aplicación económica de D-16 a obra social (P-10).

## 3 No funcionales y decisiones de presentación

**Firme en la especificación de trabajo:** seguridad como prioridad, protección de información genética, cambio de contraseña inicial, interfaz responsive, trazabilidad financiera y temporal, integración mediante APIs y automatización de eventos respaldados. El volumen/rendimiento esperado y los criterios mensurables requieren precisión; no se inventan umbrales. Fuente: análisis anterior §3; LEL O26/O44; CONTEXTO_DOMINIO.

**Deseable:** 2FA por correo, dictado, recordatorios, lista de avisos, seguimiento en mapa, QR y optimización de recorridos, con los pendientes indicados. No se eleva su obligatoriedad por el lenguaje del análisis anterior. **Aclaración del proyecto heredada de análisis §3:** logo con molécula de ADN; nombre y paleta por el equipo, sin inventar una marca aprobada por el PO.

**Criterios técnicos derivados de esta revisión:** CT-01 actualización de representación familiar; CT-02 integridad de genes en backend; CT-03 revisar contratos antes de futuros renombres; CT-04/05 exclusividad y capacidad concurrente de lotes; CT-06/07 disponibilidad y exclusividad concurrente de cupones. Se documentan en PO-20261021, separados de decisiones tecnológicas concretas.

## 4 Reglas y validación

Las reglas por etapa están en §§2.2–2.10. [DECISIONES.md](../../DECISIONES.md) conserva su procedencia; [LEL v3.2](LEL_Laboratorio_Exoma_Clinico_v3.2.md) define símbolos e impactos; [escenarios v1.1](Escenarios_Leite_v1.1.md) separa alternativas en episodios secuenciales. [La matriz](TRAZABILIDAD_CAMBIOS_2026-10-21.md) enlaza cada cambio y criterio CA con símbolos/episodios y evidencia posterior.

## 5 Cuestiones abiertas y antecedentes

Se conservan las treinta zonas grises del análisis anterior como antecedentes en sus pp. 5–6. Su estado actual se explicita aquí; las nuevas cuestiones P-19–P-25 y los detalles de P-07/P-10 se centralizan en DECISIONES.md. No se cierran preguntas por omisión.

| Zona gris anterior | Estado en esta revisión |
|---|---|
| 1 Patologías | Nombres aclarados por D-01; política de expansión de catálogo no confirmada. |
| 2 Ubicación | Central de La Plata según contexto consolidado; no se agrega operación del core en Tucumán. |
| 3 Roles y APM | Administrativo ≠ Administrador general; inclusión/altas generales P-09/P-11; no se incorpora APM. |
| 4 Hallazgos secundarios | Elección global confirmada D-13; costo/cómputo económico/informe y versión de catálogo pendientes. |
| 5 Estados | Granularidad D-02/D-14 y LEL E01–E19; P-03/P-13/P-14 continúan. |
| 6 Inasistencias | Umbral > 5 y retorno confirmados D-16; restantes detalles en P-10. |
| 7 Cancelación | Sin penalidad; no se equipara a inasistencia. Plazo mínimo sin definición. |
| 8 Reanálisis | Sin extracción; costo, presupuesto/autorización, inicio y resultado pendientes P-05/P-14. |
| 9 Bot | Formato, identificación, duplicados/errores y señal de origen pendientes P-16. |
| 10 Pompe urgente | Regla D-08 conservada; momento de cálculo de edad pendiente. |
| 11 Cobertura parcial | Pendiente P-06. |
| 12 Cupones | Porcentaje, unidades y distribución digital confirmados D-19; límites, fijo adicional, obra social y vigencias P-07. |
| 13 Reautorización | Reclamo directo D-20; canal, documento y endpoint P-25; límites y validación documental sin definición. |
| 14 Moneda | Moneda de cobro/tipo de cambio pendientes; precios documentados en USD. |
| 15 Transportista sin muestras | Sin política definida de orden/visita sin muestras. |
| 16 Asignación a lotes | Automatismo y mezcla confirmados D-18; orden y múltiples incompletos P-24. |
| 17 Fallos de envío e invalidez | Rechazo ministerial/fallo FedEx sin flujo cerrado; comunicación de muestra inutilizable P-17; no modelar procesos internos de Facility. |
| 18 Mapa | Alcance de usuarios y precisión pendientes; funcionalidad deseable. |
| 19 Datos crudos | ACTG simulado conservado; formato final, tamaño y retención pendientes. |
| 20 Informe | PDF/plantilla y publicación conservados; firma/validación no definidos. |
| 21 VUS y negativos | Resultado sin variantes conservado; categorías P-08 y validación médica pendientes. |
| 22 Consentimiento | Papel no almacenado; eventual registro digital de entrega sin definición. |
| 23 Seguridad y normativa | Políticas concretas de retención y consentimiento de uso sin definición; no se añade asesoramiento normativo. Auditoría: desde el 2026-11-01, D-21 (cambio de requerimiento del PO) exige fecha de creación y de actualización en las tablas principales. Siguen abiertos la autoría (quién crea o modifica) y la retención. |
| 24 Segundo factor | Deseable; alcance y pacientes sin correo pendientes. |
| 25 Privacidad familiar | Política de privacidad de datos de familiares pendiente. |
| 26 Contratos | D-09 precisa la propiedad de la API SNOMED. Desde el 28/10/2026 también tiene contrato, un endpoint único definido por el equipo y la cátedra. No define la API de patologías (P-19). Los demás contratos, la disponibilidad y las simulaciones siguen pendientes. |
| 27 Avisos | Correo de eventos confirmados conservado; canales adicionales, momentos y anticipación no definidos. |
| 28 Tablero | Fuera del alcance implementado actual; métricas/eventos/granularidad P-15. |
| 29 Chatbot | Integración conservada; derivación y límites pendientes. |
| 30 Fases | D-09 informa orden de entrega; fechas exactas/MVP y prioridades no se cierran por esta revisión. |

## 6 Historial

Antecedente: análisis de seis páginas conservado sin modificación. Revisión 1.1, 21/10/2026: once aclaraciones D-10–D-20 y D-09 se integran por etapa. Se sustituyen selección manual de patología, elección libre de genes requeridos, interpretación individual de hallazgos secundarios, dependencia de Corea, quinta inasistencia, creación exclusivamente unitaria y reclamo intermediado. Se precisan actualización del familiograma, bandeja administrativa y formación automática de lotes de distintos transportistas. Se conserva el resto del circuito y sus preguntas abiertas.

Actualización del 01/11/2026, dentro de la versión 1.1: la zona 23 incorpora D-21 (cambio de requerimiento del PO, PO-20261101): fecha de creación y de actualización en las tablas principales. Autoría y retención siguen abiertas. No cambian etapas ni frontera.

Actualización del 28/10/2026, dentro de la versión 1.1: §1 y la zona gris 26 de §5 incorporan el contrato de la API SNOMED definido por el equipo y la cátedra (D-09, DECISIONES v1.3). Es una aclaración del proyecto, no del PO. No cambian requisitos funcionales, etapas ni la frontera. La API de patologías (P-19) sigue pendiente.
