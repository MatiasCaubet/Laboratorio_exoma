# CONTEXTO_DOMINIO.md — Sistema core de laboratorio de exoma clínico

**Versión 1.2 · 2026-10-20** (agrega D-09; v1.1 del 2026-10-08). Derivado de la entrevista etiquetada, destilación del 03/10/2026 y LEL kernel v2. Este mapa no sustituye las fuentes originales.

## Dominio y frontera

Laboratorio central en **La Plata** que coordina estudios de exoma clínico relacionados con **Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD**. Los ~100 centros de extracción operan tercerizados y sin ingreso al sistema; la logística provincial y el trabajo de Corea son componentes externos del macrosistema. El core gestiona altas, estudio, presupuesto, pago/autorización, turno, trazabilidad de muestras, lotes, integraciones, recepción de datos crudos, carga de variantes e informes.

## Actores del sistema

- **Médico tratante**: autoregistro; único habilitado para dar de alta pacientes/estudios; selección de patologías, genes y hallazgos secundarios.
- **Paciente**, o **Tutor** si es menor: presupuesto, pago, reclamo de obra social, turno, historial, informe, consentimiento firmado en papel.
- **Administrativo del laboratorio central**: presupuesto, trámite telefónico y carga de decisión de obra social, retiro FedEx; autoregistro, cuya protección no está definida.
- **Transportista** (uno por provincia): orden fija, marcas de recogida y entrega.
- **Bioinformático**: toma estudio disponible, análisis fuera del core y registro de variantes.
- **Gerente médico**: mantenimiento de patologías/síntomas y cupones.
- **Administrador general**: rol optativo no cerrado.
- **Sistemas externos:** apis de sistemas externos que no se implementan en el sistema a desarrollar (api del ministerio de salud, apis de familiogramas, bioinformática api, modulo de obras sociales, api de bot de mensajería, api para identificación de rutas más cortas -transportista-, api para cupones.)
- **API SNOMED:** por decisión del equipo (D-09, 2026-10-20), la desarrolla el propio equipo a partir de la release RF2 de SNOMED CT Argentina Edition 20260820 y se entrega antes que el sistema core. El core la consume para el autocompletado de síntomas; su contrato está a definir por el equipo.

## Recorrido operativo de extremo a extremo

1. **Alta de paciente:** DNI, nombre, apellido, fecha de nacimiento, teléfono, email, diagnóstico presuntivo, resumen clínico, síntomas SNOMED y sospecha clínica/familiar. Familiograma opcional. Regla de síntomas: cardinal o dos secundarios, con tensión abierta para asintomáticos por antecedentes familiares.
2. **Alta del estudio:** solamente médico; una o varias patologías; genes sugeridos por API, genes adicionales y posibilidad de hallazgos secundarios. Estado **Creado**.
3. **Presupuesto:** administrativo. USD 500 hasta 5 genes, USD 30 por gen adicional; extras de hallazgos secundarios pendientes.
4. **Habilitación económica:** pago particular simulado en una operación y cupón opcional, o autorización por obra social gestionada por fuera y registrada. Rechazo permite reclamar con PDF de decisión judicial favorable; cobertura parcial sin política cerrada.
5. **Turno:** pago/autorización previa; mapa de centros, franjas de 15 minutos, lunes a viernes de 9 a 18, excluidos feriados; una persona por turno en cada centro; cancelación sin penalidad. Orden y consentimiento se ponen a disposición; papel firmado no se guarda en el core.
6. **Extracción:** centro externo obtiene muestra, comunica al bot que está disponible; el core refleja **Listo para retirar** y guarda el volumen disponible; menos de 2 ml deriva a remuestreo gratuito.
7. **Logística al central:** orden diaria fija por transportista y provincia; marca recogida y llegada. Estado de muestras: transporte al central, recepción en el central.
8. **Sample set:** agrupación automática normalmente de 10 muestras; incompleto espera al día siguiente. Pompe urgente menor de cuatro meses activa salida del lote incompleto con todas sus muestras disponibles, sin omitir pago, Ministerio ni FedEx.
9. **Ministerio:** CSV con información del lote y PDF de autorización asociado a lotes/estudios.
10. **FedEx y Corea:** administrativo programa día, hora 9–18 y URL de retiro. FedEx la impacta. Lote sellado no se reabre. Trazar estados de viaje y procesamiento externo sin suponer notificaciones desconocidas.
11. **Datos crudos y análisis:** Corea devuelve datos por estudio (pueden simularse con ACTG). Recepción de datos crudos ≠ toma por bioinformático. Avisar a todos los bioinformáticos; uno toma el estudio, usa pipeline externo, selecciona genes/variantes vía API y registra los hallazgos.
12. **Informe:** PDF individual, resultado y variantes según correspondan, aviso al médico y paciente, descarga del informe e historial; estado **Informado**.

## Estados críticos y granularidad

- El LEL vigente conserva **19 símbolos tipo Estado**. Para enumeración exhaustiva y transiciones consultar su sección 7.
- Las **cuatro situaciones de Corea** deben conservarse separadas: `En viaje a Corea`, `Siendo procesado en Corea`, `Datos crudos recibidos desde Corea`, `En análisis de un bioinformático`.
- No confundir estado del **Sample set**, de la **Muestra** y del **Estudio de exoma clínico**; su trazabilidad está relacionada, pero no es un único objeto.
- Un **Estudio** ocupa un estado de trazabilidad a la vez; **Pompe urgente** funciona como condición especial documentada sin borrar la ruta general.

## Alternativas, retrocesos y condiciones destacadas

- **Remuestreo:** volumen insuficiente o muestra inválida, mismo estudio, nuevo turno y sin nuevo pago.
- **Reanálisis:** se reutiliza exoma y datos crudos, sin nueva extracción; no asignar costo no definido.
- **Rechazo de obra social:** documentación de reclamo y eventual autorización posterior.
- **Cancelación e inasistencia:** cancelación sin penalidad; quinta inasistencia con pérdida del pago es propuesta no confirmada.
- **Pompe urgente:** criterio de edad y patología, lote sin completar, prioridad para bioinformáticos; no se salta controles ni retiro ordinario.
- Cada alternativa excepcional debe documentarse como **escenario propio** si se generan escenarios, por decisión expresa del proyecto.

## No funcionales, deseables y fuera de alcance

**Firme:** prioridad de seguridad, interfaz responsive, registros económicos y temporales necesarios para análisis futuro. **Deseables:** dictado por voz, segundo factor por email, recordatorios, avisos internos (la destilación los presenta con cierta ambigüedad), seguimiento en mapa, QR alternativo al código, optimización de rutas según confirmación. **Fuera de alcance actual:** pagos reales, WhatsApp, tablero gerencial implementado, turnero médico, implementación del procesamiento en Corea o pipeline bioinformático, trabajo interno de centros tercerizados.

## Fuente y alcance de este resumen

Entrevista 30/09/2026 segmentada; destilación 03/10/2026 §§1–8; LEL kernel v2 08/10/2026 §§2–9; aclaraciones A1–A3 consignadas en el propio LEL. Ante duda consultar fuentes íntegras, no extrapolar desde este mapa.
