# CONTEXTO_DOMINIO.md — Sistema core de laboratorio de exoma clínico

**Versión 1.5 · 2026-11-01.** Agrega D-21 (fechas de auditoría, cambio de requerimiento del PO) y D-22 (Rol asociado a Usuario, tercera forma normal). Se conserva [v1.4](historial/CONTEXTO_DOMINIO_v1.4_2026-10-28.md). **Versión 1.4 · 2026-10-28.** Actualiza la API SNOMED según D-09 v1.3 (contrato definido); se conserva [v1.3](historial/CONTEXTO_DOMINIO_v1.3_2026-10-21.md). **v1.3 · 2026-10-21.** Revisión por [PO-20261021](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ACLARACIONES_PO_2026-10-21.md), once aclaraciones posteriores del PO suministradas por el usuario. Fecha de registro, no de reunión. Se conserva [v1.2](historial/CONTEXTO_DOMINIO_v1.2_2026-10-20.md). Mapa derivado: no sustituye fuentes originales ni equivale a aprobación integral. [Índice vigente](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ESPECIFICACION_VIGENTE.md), [decisiones](DECISIONES.md), [análisis completo](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md).

## Dominio y frontera

**Firme en la especificación de trabajo:** laboratorio central en **La Plata**, cinco patologías **Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD** (D-01). Centros tercerizados sin usuarios del core. La logística provincial y el trabajo de la **Facility de secuenciación** (D-14) pertenecen al macrosistema externo. El sistema gestiona altas, estudio, presupuesto, pago/autorización, turno, trazabilidad, lotes, integraciones, datos crudos, variantes e informes. No implementa las operaciones físicas o internas de terceros.

## Actores del sistema

- **Médico tratante — Firme:** autoregistro, alta clínica y único iniciador de estudios. Ingresa Síntomas; El sistema obtiene Patología sospechada de API (D-10). Agrega Genes adicionales y solicita globalmente Hallazgos secundarios (D-12/D-13). Acceso **Estudios de mis pacientes** (D-15); asignación digital de Cupón a paciente (D-19).
- **Paciente**, o **Tutor** si es menor: presupuesto, pago, reclamo de obra social, turno, historial, informe, consentimiento firmado en papel.
- **Administrativo del laboratorio central — Firme:** presupuesto, trámite externo y registro de autorización inicial de obra social, programación FedEx; bandeja inicial de actividades pendientes por tipo/cantidad, acceso a elementos/detalle y circuito (D-17). Consulta lotes ya generados automáticamente (D-18). No intermedia reclamos (D-20). Autoregistro con protección pendiente P-09.
- **Transportista** (uno por provincia): orden fija, marcas de recogida y entrega.
- **Bioinformático**: toma estudio disponible, análisis fuera del core y registro de variantes.
- **Gerente médico — Firme:** mantenimiento de patologías/síntomas y Cupones; crea conjuntamente cantidad con porcentaje y asigna grupo/cantidad a médico interno sin consulta al Ministerio (D-19). No se incorporan otras políticas de vigencia/límites.
- **Administrador general**: rol optativo no cerrado.
- **Sistemas externos:** apis de sistemas externos que no se implementan en el sistema a desarrollar (api del ministerio de salud, apis de familiogramas, bioinformática api, modulo de obras sociales, api de bot de mensajería, api para identificación de rutas más cortas -transportista-, api para cupones.)
- **API SNOMED:** por decisión del equipo (D-09, 2026-10-20), la desarrolla el propio equipo a partir de la release RF2 de SNOMED CT Argentina Edition 20260820 y se entrega antes que el sistema core. El core la consume para buscar Síntomas: contrato del equipo y de la cátedra del 2026-10-28 (no del PO), con un endpoint único que devuelve el Síntoma exacto o los más cercanos, desplegado en Supabase (`API - SNOMED/API_SNOMED/docs/CONTRATO_API.md`). Devuelve candidatos; el Médico confirma.
- **API de patologías a partir de síntomas — Firme funcional D-10:** informa la Patología sospechada. Identidad y contrato P-19; no se atribuye a SNOMED.

## Recorrido operativo de extremo a extremo

1. **Alta de paciente — Firme:** Médico ingresa DNI, nombre, apellido, nacimiento, teléfono, correo, resumen clínico, Síntomas normalizados y sospecha clínica/familiar. El sistema consulta API y autocompleta Patología sospechada sin exigir ingreso manual (D-10); no es diagnóstico definitivo. Cardinal o dos secundarios se conserva; familiar asintomático P-01, contrato/respuestas/confirmación P-19. Información familiar opcional y distinta del Familiograma PDF: modificar el origen, incluido agregar pariente, desactualiza el PDF y exige obtener uno actual antes de presentarlo como tal (D-11). Momento de consulta P-20; marca/versiones CT-01.
2. **Alta del estudio — Firme:** solo Médico, Patologías sospechadas obtenidas por API. Bioinformática API informa todos los Genes obligatorios por Patología; no pueden desmarcarse mientras una Patología incluida los requiera. Genes adicionales opcionales. Hallazgos secundarios como solicitud global del conjunto completo, distinta de resultados encontrados (D-12/D-13). Estado **Creado**. Retiro de Patología P-21; catálogo P-22; integridad backend CT-02.
3. **Presupuesto:** administrativo. USD 500 hasta 5 genes, USD 30 por gen adicional; extras de hallazgos secundarios pendientes.
4. **Habilitación económica — Firme:** pago particular simulado en una operación y Cupón opcional, o autorización inicial de Obra social gestionada externamente por Administrativo y registrada. Rechazo permite reclamo directo del Paciente ante Obra social (D-20), sin PDF/canal impuesto en aplicación (P-25); cobertura parcial P-06. Cupones D-19: creación conjunta por cantidad/porcentaje, asignación al médico interno por grupo/cantidad y asignación digital de una unidad al paciente; disminuye disponibilidad del médico, sin aplicación al pago todavía. Límites/fijo adicional/obra social/vigencias P-07.
5. **Turno:** pago/autorización previa; mapa de centros, franjas de 15 minutos, lunes a viernes de 9 a 18, excluidos feriados; una persona por turno en cada centro; cancelación sin penalidad. Orden y consentimiento se ponen a disposición; papel firmado no se guarda en el core.
6. **Extracción:** centro externo obtiene muestra, comunica al bot que está disponible; el core refleja **Listo para retirar** y guarda el volumen disponible; menos de 2 ml deriva a remuestreo gratuito.
7. **Logística al central:** orden diaria fija por transportista y provincia; marca recogida y llegada. Estado de muestras: transporte al central, recepción en el central.
8. **Sample set — Firme D-18:** llegada registrada dispara armado/completado automático con Muestras recibidas y disponibles de distintos Transportistas; conserva origen y presenta lotes ya generados al Administrativo, sin botón disparador. Capacidad normal diez; 32 sin otros lotes produce 10+10+10+2; tres de un Transportista más siete de otro completa diez. Orden/elección entre incompletos P-24; no imponer un único abierto. Incompleto espera; Pompe urgente menor de cuatro meses activa salida con todas sus Muestras sin omitir pago, Ministerio ni FedEx. Sellados no se reabren. Exclusividad/capacidad concurrente CT-04/05.
9. **Ministerio — Firme:** El sistema envía CSV del lote y recibe PDF de autorización asociado a lotes/estudios. D-17 no lo convierte en tarea manual; eventual intervención administrativa P-23.
10. **FedEx y Facility de secuenciación — Firme:** Administrativo programa fecha, hora 9–18 y URL de retiro. FedEx la impacta. Sellado no se reabre. Viaje y procesamiento se conservan separados; señal externa de recepción/inicio P-03.
11. **Datos crudos y análisis — Firme:** Facility devuelve datos por estudio (simulables con ACTG). Recepción ≠ toma bioinformática. El sistema avisa a todos; uno toma, usa pipeline externo, consulta genes/variantes vía API y registra resultado.
12. **Informe:** PDF individual, resultado y variantes según correspondan, aviso al médico y paciente, descarga del informe e historial; estado **Informado**.

## Estados críticos y granularidad

- El [LEL v3.2](Documentaci%C3%B3n%20de%20requerimientos/Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/LEL_Laboratorio_Exoma_Clinico_v3.2.md) conserva **19 símbolos tipo Estado**, E01–E19, con entidades y transiciones separadas.
- **Normalización documental N-01:** `En viaje a la Facility de secuenciación`, `Siendo procesado en la Facility de secuenciación`, `Datos crudos recibidos desde la Facility de secuenciación`, `En análisis de un bioinformático`. D-14 confirma el participante genérico; la redacción completa de las etiquetas es normalización, sin cambio de IDs ni migraciones.
- No confundir estado del **Sample set**, de la **Muestra** y del **Estudio de exoma clínico**; su trazabilidad está relacionada, pero no es un único objeto.
- Un **Estudio** ocupa un estado de trazabilidad a la vez; **Pompe urgente** funciona como condición especial documentada sin borrar la ruta general.

## Alternativas, retrocesos y condiciones destacadas

- **Remuestreo:** volumen insuficiente o muestra inválida, mismo estudio, nuevo turno y sin nuevo pago.
- **Reanálisis:** se reutiliza exoma y datos crudos, sin nueva extracción; no asignar costo no definido.
- **Rechazo de obra social — Firme D-20:** reclamo directo del Paciente, distinto de autorización inicial administrativa; canal y documento P-25. Reclamar no equivale a autorización favorable.
- **Cancelación e inasistencia — Firme D-16:** cancelación sin penalidad, distinta de inasistencia. `cantidad de inasistencias > 5` devuelve el Estudio a pago y bloquea continuar por habilitación previa; cinco no dispara, sexta sí. No borrar el pago ni inventar devolución. Contador, actor, reinicio, obra social y tratamiento económico P-10.
- **Pompe urgente:** criterio de edad y patología, lote sin completar, prioridad para bioinformáticos; no se salta controles ni retiro ordinario.
- Cada alternativa excepcional debe documentarse como **escenario propio** si se generan escenarios, por decisión expresa del proyecto.

## No funcionales, deseables y fuera de alcance

**Firme de trabajo:** seguridad prioritaria, responsive, registros económicos/temporales y fechas de creación y actualización en las tablas principales para auditoría (D-21, PO-20261101). **Decisión del equipo D-22:** los tipos de usuario son valores de Rol; el modelo de datos debe estar al menos en tercera forma normal y simplificado para el ORM. **Deseable:** voz, 2FA por correo, recordatorios, avisos internos, mapa, QR y optimización según confirmación. **Fuera de alcance actual:** pagos reales, WhatsApp, tablero gerencial implementado, turnero médico, procesamiento interno de Facility, pipeline y trabajo interno de centros. **Fuera de alcance confirmado D-18:** pérdida de muestras por Transportista. **Criterios técnicos derivados:** backend de Genes CT-02; exclusividad/capacidad de lotes CT-04/05; disponibilidad/exclusividad concurrente de Cupones CT-06/07. No fijan tecnología del PO.

## Fuente y alcance de este resumen

Referencias heredadas: entrevista segmentada 30/09/2026, destilación 03/10/2026, kernel v2 08/10/2026 y A1–A3; originales ausentes en esta revisión. Fuentes accesibles: PDF LEL v3.1, análisis, 64 escenarios y PO-20261021. Revisiones completas vigentes en el índice. v1.3 integra D-10–D-20 y conserva D-09; detalle de sustituciones y pendientes en DECISIONES. Los treinta interrogantes del análisis anterior permanecen trazados en Análisis v1.1 §5.
