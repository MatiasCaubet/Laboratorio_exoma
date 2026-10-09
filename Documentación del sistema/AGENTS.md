# AGENTS.md — Estudio TTPS / Laboratorio de exoma clínico

**Versión:** 1.0 · **Fecha:** 2026-10-08 · **Estado:** instrucciones operativas propuestas; validar con el equipo.

## 1. Misión y alcance
Asistir en la ingeniería de requerimientos del **sistema core del laboratorio central de exoma clínico de La Plata**, desde el alta del paciente y estudio por un médico tratante hasta la publicación del informe individual. Modelar el **macrosistema**, incluyendo interacciones externas relevantes, sin atribuir al core la implementación de operaciones físicas o procesos internos tercerizados. No confundir necesidades del dominio con funcionalidades implementables del core.

## 2. Documentos obligatorios
Leer los documentos disponibles **antes** de crear o modificar artefactos:

- `fuentes/download.pdf`: fuente metodológica proporcionada para **escenarios de Leite**; consultar directamente formato, definiciones y restricciones antes de redactar escenarios. No presumir que este AGENTS.md transcribe toda su gramática.
- `fuentes/EBNF LEL (2).pdf`: artículo Roldán Valdiviezo y Antonelli (2024), gramática para símbolos del LEL (sujeto, objeto, verbo y estado).
- `fuentes/Entrevista_Product_Owner_etiquetada_segunda_pasada (1).docx`: entrevista segmentada con citas de evidencia, incluyendo decisiones y dudas originales.
- `fuentes/Destilacion_Entrevista_Laboratorio_Exoma.pdf`: síntesis contrastada de firme/deseable/abierto; útil como índice, no como reemplazo de la entrevista.
- `fuentes/Resumen_etiquetas_entrevista.xlsx`: índice de trazabilidad temática; consultar segmentos relevantes.
- `fuentes/LEL_Laboratorio_Exoma_Clinico_Kernel_v2.docx`: **línea base vigente del LEL**, no prueba de validación definitiva por el Product Owner.
- `DECISIONES.md`: aclaraciones y acuerdos vigentes, distinguiendo su procedencia y grado de certeza.
- `CONTEXTO_DOMINIO.md`: mapa de conceptos, flujo y alcance; documento derivado de consulta rápida.

Los archivos de las fuentes no se incluyen automáticamente en este paquete: deben adjuntarse o quedar accesibles al agente en la misma ejecución. Si falta alguna fuente necesaria, reportarlo antes de afirmar conformidad metodológica.

## 3. Precedencia y contradicciones
1. Instrucción explícita más reciente del equipo/usuario, siempre que se identifique como decisión del proyecto (registrarla y su fecha).
2. Aclaraciones expresas consolidadas del proyecto: cinco patologías **Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD**; estados diferenciados de Corea; excepciones como escenarios independientes; impactos kernel sin simplificar funcionalidad.
3. Entrevista original al Product Owner para hechos y requisitos del dominio.
4. Destilación e índice de etiquetas, como auxiliares contrastables con entrevista.
5. LEL kernel v2, como especificación de trabajo vigente, sometida a comprobación contra las evidencias anteriores.
6. `CONTEXTO_DOMINIO.md` y demás resúmenes derivados, solo como ayudas.

Para reglas de **formato y notación**, las fuentes metodológicas respectivas mandan sobre los resúmenes: artículo EBNF para LEL y documento de Leite para escenarios. Si aparece una contradicción real, **NO** resolverla silenciosamente: señalarla y, si impide avanzar, solicitar definición. No convertir inferencias en decisiones del PO.

## 4. Disciplina de evidencia
- Etiquetar cada afirmación de requerimientos como **Firme**, **Deseable**, **Pendiente**, **Fuera de alcance** o **Aclaración del proyecto**.
- Mantener referencias a archivo, sección/página y, cuando sea posible, segmento de entrevista. Preservar las referencias F1–F5 y A1–A3 del LEL v2.
- No inventar roles humanos, eventos de sistemas externos, umbrales, secuencias, costes, políticas ni interfaces no confirmadas.
- La falta de definición es información de primer orden; conservarla como pendiente visible.
- Evitar simplificar la complejidad por reducir cantidad de símbolos, impactos, pasos o escenarios.

## 5. LEL: requisitos formales
- Mantener categorías **Sujeto / Objeto / Verbo / Estado**, con denominación, noción, impactos y atributos aplicables según el documento EBNF.
- Respetar circularidad, vocabulario mínimo, homonimia, sinonimia y jerarquías, según corresponda.
- Escribir impactos como **oraciones kernel**: `Sujeto (actor que ejecuta) + verbo concreto en presente, tercera persona + objeto/recurso`; adicionar propósito si aporta claridad y está respaldado. Dividir acciones compuestas sin eliminar actividad.
- Mantener consistencia bidireccional: las acciones presentes en impactos de sujeto y objeto deben corresponder cuando la gramática así lo exige.
- Los símbolos tipo verbo desarrollan sus pasos en secuencia; los estados explicitan condiciones y transiciones verificables. No forzar que una transición carezca de actor explícito.
- No atribuir funcionalidad interna al core si pertenece a Centro de extracción, Transportista, FedEx, Ministerio, Corea o pipeline bioinformático externo.
- Controlar el inventario del **LEL kernel v2**: 20 sujetos, 41 objetos, 20 verbos, 19 estados (100 símbolos); 373 impactos según el documento. Tratar estas cifras como control de conservación, no como objetivo inmutable ante correcciones justificadas.

## 6. Escenarios de Leite: requisitos formales
- Consultar primero `download.pdf` y respetar **estrictamente** la sintaxis/organización de escenarios de Leite allí documentada.
- Identificar y redactar los componentes exigidos por la fuente: **Título, Objetivo, Contexto, Recursos, Actores y Episodios**; incorporar restricciones cuando corresponda según su gramática, sin redefinir el formato.
- Derivar episodios de acciones e impactos respaldados por el LEL y la entrevista; identificar actores y recursos realmente presentes en cada episodio.
- **Decisión expresa del equipo: las excepciones se especifican como escenarios independientes, NO como ítems internos del escenario principal.** Vincular el escenario excepcional al disparador/escenario base de modo trazable, sin forzar al documento metodológico una sintaxis inventada.
- No confundir situaciones excepcionales con pasos ordinarios ni con requisitos pendientes de decisión.
- Respetar el alcance del macrosistema y la distinción entre una acción del mundo real y una automatización del software.

## 7. Reglas de dominio que no pueden perderse
- Médico tratante es el único que da de alta un estudio. Paciente puede tener varios estudios, cada uno en un solo estado a la vez.
- Estudio vinculado con patologías sospechadas, genes de Bioinformática API, genes adicionales opcionales y hallazgos secundarios opcionales.
- Validación descrita: síntoma cardinal o al menos dos síntomas secundarios; **tensión abierta** para sospecha familiar asintomática.
- Particular: pago **simulado** y único; obra social: administrativo tramita externamente y registra autorizado/rechazado. Autorizado habilita el turno. No inventar cobertura parcial.
- Turnos de extracción cada 15 minutos, lunes a viernes 9–18, sin feriados; centros tercerizados sin usuarios del core. Consentimiento firmado en papel, no almacenado.
- Muestra de menos de **2 ml** requiere remuestreo sin cobrar otro estudio; actor que carga mililitros por definir.
- Transportista tiene orden diaria fija por provincia, registra recogida y llegada al central.
- Sistema arma sample sets normalmente de 10; incompletos esperan, salvo **Pompe urgente** (paciente menor de 4 meses), donde se envía el lote tal como esté, respetando pago y retiro ordinario de FedEx.
- CSV al Ministerio y PDF de autorización; FedEx retira mediante URL programada; lote sellado no se reabre.
- Mantener diferenciados **En viaje a Corea → Siendo procesado en Corea → Datos crudos recibidos desde Corea → En análisis de un bioinformático**. No inventar mecanismo que anuncie recepción/procesamiento en Corea: está pendiente.
- Datos crudos por estudio; bioinformático toma el estudio, procesa fuera del core y carga variantes; PDF de informe individual y avisos.
- Reanálisis del exoma existente sin nueva extracción, costo/actor iniciador pendientes. Quinta inasistencia y pérdida del pago: **propuesta del PO pendiente de confirmación**, no tratar como regla irrevocable.

## 8. Validación antes de entregar
1. Confirmar qué fuentes estaban disponibles y cuáles fueron utilizadas.
2. Enumerar cobertura funcional, escenarios de excepción y restricciones sin recortar etapas.
3. Verificar formato contra la fuente metodológica original, no contra ejemplos recordados.
4. Inspeccionar trazabilidad entre episodio ⇄ verbo/impacto del LEL ⇄ segmento de entrevista/aclaración.
5. Identificar explícitamente discrepancias, inferencias, ambigüedades y decisiones aún abiertas.
6. Si se producen documentos, respetar versión, fecha, cambios y nombres legibles; no sustituir la línea base sin consentimiento.

## 9. Protocolo para comenzar una nueva sesión de Work / Astra
Solicitar al agente: «Leé `AGENTS.md`, `DECISIONES.md`, `CONTEXTO_DOMINIO.md` y todas las fuentes referenciadas. Primero enumerá documentos accesibles, reglas metodológicas obligatorias, divergencias y puntos abiertos. No generes ni reescribas LEL o escenarios hasta confirmar que consultaste las fuentes metodológicas. Mantené trazabilidad de las decisiones».

**Este archivo es una instrucción de uso:** no reemplaza el contexto interno de una conversación anterior ni garantiza por sí solo su lectura automática por cualquier plataforma.
