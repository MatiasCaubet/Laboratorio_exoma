# AGENTS.md — Estudio TTPS / Laboratorio de exoma clínico

**Versión:** 1.11 · **Fecha:** 2026-12-15 · v1.11 anota en §7 la excepción temporal D-54 (Turnos de extracción hasta las 20:00 solo en la demo del 2026-12-15; la regla permanente sigue siendo 9–18). Se conserva [v1.10](historial/AGENTS_v1.10_2026-12-12.md).

**Versión:** 1.10 · **Fecha:** 2026-12-12 · **Estado:** instrucciones propuestas; reglas actualizadas por aclaraciones posteriores del PO. v1.10 registra la corrección del profesor sobre Patologías: Alta Paciente autoincluye CDSS y admite manuales D-01 sin Apigen; Alta Estudio consulta Apigen para todas las Patologías precargadas y nuevas. Se conserva v1.9. v1.9 registra D-47 en §7: el Administrativo da de alta Gerentes médicos, Transportistas, Bioinformáticos y Directores/as, no Administrativos (aclaración del proyecto). v1.8 registra D-33: alta de Transportista por Administrativo con Provincia única y contraseña inicial de primer acceso. v1.7 amplía D-32: búsquedas independientes por nombre/apellido/nombre completo y por DNI, sin ID visible y limitadas a Pacientes propios. v1.5 registra D-31: intersección V01 local ∩ CDSS ∩ D-01 y autoinclusión de todas las coincidencias en Alta Paciente. v1.4 registra D-30: SNOMED/CDSS/Apigen en Alta Paciente y precarga de Patologías/Genes en Alta Estudio, según instrucción del profesor comunicada por el usuario. [v1.3](historial/AGENTS_v1.3_2026-11-07.md). v1.3 registra la tecnología del frontend (React + Vite, instrucción del usuario del 2026-11-07) y la fuente de la cátedra «TTPS 2026 - Módulos adicionales.pdf» (DECISIONES D-23–D-25); actualiza en §7 los resúmenes de P-19 y FedEx según D-23/D-24, sin agregar reglas nuevas. [v1.2](historial/AGENTS_v1.2_2026-11-07.md). v1.2 agrega la jerarquía de instrucciones (§10), actualiza el árbol de §2, fija la consulta previa a `analista-requerimientos` en tareas del backend (§10) y reubica `Estructura_Repositorio_Exoma.md` en `sistema/` (instrucción del usuario del 2026-11-07); no cambia reglas de dominio. Historial: [v1.1](historial/AGENTS_v1.1_2026-10-21.md), [v1.0](historial/AGENTS_v1.0_2026-10-08.md).

**Documento padre de instrucciones.** Este archivo rige el dominio y la documentación de requerimientos. `app/AGENTS.md` es su documento hijo técnico y se subordina a él; ver §10.

## 1. Misión y alcance
Asistir en la ingeniería de requerimientos del **sistema core del laboratorio central de exoma clínico de La Plata**, desde el alta del paciente y estudio por un médico tratante hasta la publicación del informe individual. Modelar el **macrosistema**, incluyendo interacciones externas relevantes, sin atribuir al core la implementación de operaciones físicas o procesos internos tercerizados. No confundir necesidades del dominio con funcionalidades implementables del core.

## 2. Documentos obligatorios
Rutas relativas a `sistema/`, según la estructura del repositorio del 07/11/2026 (ver [Estructura del repositorio](Estructura_Repositorio_Exoma.md)):

```text
sistema/
├── AGENTS.md, CONTEXTO_DOMINIO.md, DECISIONES.md      # documentos operativos (AGENTS.md = padre, §10)
├── CLAUDE.md                                          # puntero de Claude Code hacia este archivo
├── Estructura_Repositorio_Exoma.md                    # organización del repositorio
├── Documentación de requerimientos/
│   ├── Fuentes/                                       # fuentes primarias y metodológicas
│   ├── Productos de especificación de requerimientos/ # LEL, escenarios, análisis, aclaraciones, WBS
│   └── Prototipo/                                     # maquetas .dc.html, README, guion y videos
├── app/                                               # backend Django + Ninja
│   ├── AGENTS.md, CLAUDE.md                           # documento hijo técnico (§10) y su puntero
│   ├── docs/integraciones/snomed/                     # Contrato e instructivo de la API SNOMED externa, D-09. Código en tag archivo-api-snomed
│   └── docs/guias/, plans/                            # guías y planes del backend. Skills en .claude/skills/
├── frontend/                                          # React + Vite + TypeScript, inicializado con páginas, componentes y servicios
└── historial/                                         # versiones anteriores de documentos operativos y WBS
```

En la raíz del repositorio (fuera de `sistema/`): `CLAUDE.md` (puente a `sistema/AGENTS.md` y `sistema/app/AGENTS.md`), `.claude/agents/` y `.opencode/agents/` (subagentes, copias sincronizadas) y `.opencode/config.jsonc` (carga instrucciones en orden padre → hija).

Leer los documentos disponibles **antes** de crear o modificar artefactos. `PROD/` abrevia `Documentación de requerimientos/Productos de especificación de requerimientos/` y `FUENTES/` abrevia `Documentación de requerimientos/Fuentes/`:

- `PROD/ESPECIFICACION_VIGENTE.md`: índice de revisión actual, antecedentes conservados y fuentes disponibles.
- `PROD/ACLARACIONES_PO_2026-10-21.md`: once aclaraciones posteriores del PO aportadas por el usuario, fuente PO-20261021 §§1–11. Sustituyen reglas incompatibles. Fecha de registro, no fecha confirmada de reunión.
- `PROD/LEL_Laboratorio_Exoma_Clinico_v3.2.md`, `PROD/Escenarios_Leite_v1.1.md` y `PROD/Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md`: revisiones completas de trabajo. PDF anteriores preservados como antecedentes en la misma carpeta.
- `PROD/TRAZABILIDAD_CAMBIOS_2026-10-21.md`: vínculos, cobertura, inventarios y verificaciones.
- `DECISIONES.md`: aclaraciones y acuerdos vigentes, distinguiendo su procedencia y grado de certeza.
- `CONTEXTO_DOMINIO.md`: mapa de conceptos, flujo y alcance; documento derivado de consulta rápida.

Fuentes primarias y metodológicas. Su lugar es `FUENTES/`; hoy están `TTPS 2026 - Módulos adicionales.pdf` (material de la cátedra con los diez módulos externos; no es aclaración del PO; ver DECISIONES D-23–D-25), el audio de la entrevista (`Entrevista_Product Owner.m4a`), su transcripción automática sin revisar en `Transcripcion_entrevista/` (WhisperX: .txt/.srt/.vtt/.tsv/.json y versiones `_roles` con hablantes renombrados; incorporada el 2026-10-23, no es la entrevista etiquetada F3) y el artículo de WBS. Las seis siguientes **no están en el repositorio**:

- `FUENTES/download.pdf`: fuente metodológica proporcionada para **escenarios de Leite**; consultar directamente formato, definiciones y restricciones antes de redactar escenarios. No presumir que este AGENTS.md transcribe toda su gramática.
- `FUENTES/EBNF LEL (2).pdf`: artículo Roldán Valdiviezo y Antonelli (2024), gramática para símbolos del LEL (sujeto, objeto, verbo y estado).
- `FUENTES/Entrevista_Product_Owner_etiquetada_segunda_pasada (1).docx`: entrevista segmentada con citas de evidencia, incluyendo decisiones y dudas originales.
- `FUENTES/Destilacion_Entrevista_Laboratorio_Exoma.pdf`: síntesis contrastada de firme/deseable/abierto; útil como índice, no como reemplazo de la entrevista.
- `FUENTES/Resumen_etiquetas_entrevista.xlsx`: índice de trazabilidad temática; consultar segmentos relevantes.
- `FUENTES/LEL_Laboratorio_Exoma_Clinico_Kernel_v2.docx`: **línea base histórica citada del LEL**, ausente en esta revisión y no prueba de validación definitiva del PO. v3.2 deriva del PDF v3.1 accesible, sin sobrescribir antecedentes.

Si falta alguna fuente necesaria, reportarlo antes de afirmar conformidad metodológica. Cuando se consigan, guardarlas en `FUENTES/` con estos nombres.

El WBS de trabajo es la versión compartida en claude.ai (https://claude.ai/artifact/88rDUvbdJ2Wj6KfiVuyd1R), editada en vivo por el equipo. `PROD/WBS.html` es una copia estática del 21/10/2026 y puede quedar desactualizada.

## 3. Precedencia y contradicciones
1. Instrucción explícita más reciente del equipo/usuario, siempre que se identifique como decisión del proyecto (registrarla y su fecha).
2. Aclaraciones posteriores del PO D-10–D-20; luego aclaraciones consolidadas del proyecto: cinco patologías **Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD**; estados diferenciados de la Facility de secuenciación; excepciones independientes; impactos kernel sin simplificar funcionalidad. N-01 normaliza etiquetas completas, sin atribuir su redacción literal al PO.
3. Entrevista original al Product Owner para hechos y requisitos del dominio.
4. Destilación e índice de etiquetas, como auxiliares contrastables con entrevista.
5. LEL v3.2 como revisión de trabajo vigente, con PDF v3.1 y kernel v2 como antecedentes; sometida a comprobación contra las evidencias superiores.
6. `CONTEXTO_DOMINIO.md` y demás resúmenes derivados, solo como ayudas.

Para reglas de **formato y notación**, las fuentes metodológicas respectivas mandan sobre los resúmenes: artículo EBNF para LEL y documento de Leite para escenarios. Si aparece una contradicción real, **NO** resolverla silenciosamente: señalarla y, si impide avanzar, solicitar definición. No convertir inferencias en decisiones del PO.

## 4. Disciplina de evidencia
- Etiquetar cada afirmación de requerimientos como **Firme**, **Deseable**, **Pendiente**, **Fuera de alcance** o **Aclaración del proyecto**.
- Separar **Criterio técnico derivado** de confirmaciones del PO; no atribuirle decisiones tecnológicas. Los cambios posteriores se citan como PO-20261021, no como segmentos inventados de entrevista.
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
- No atribuir funcionalidad interna al core si pertenece a Centro de extracción, Transportista, FedEx, Ministerio, Facility de secuenciación o pipeline externo. D-09 dispone desarrollo de API SNOMED por el equipo; no confirma que sugiera Patologías.
- Controlar el inventario del **LEL kernel v2**: 20 sujetos, 41 objetos, 20 verbos, 19 estados (100 símbolos); 373 impactos según el documento. Tratar estas cifras como control de conservación, no como objetivo inmutable ante correcciones justificadas.
- Diferenciar inventarios: PDF v3.1 declara 105 símbolos y 579 impactos; v3.2 conserva sus IDs y agrega S22/O46/O47, total 108 símbolos (22 S, 47 O, 20 V, 19 E). No trasladar cifras de una versión a otra.

## 6. Escenarios de Leite: requisitos formales
- Consultar primero `download.pdf` y respetar **estrictamente** la sintaxis/organización de escenarios de Leite allí documentada.
- Identificar y redactar los componentes exigidos por la fuente: **Título, Objetivo, Contexto, Recursos, Actores y Episodios**; incorporar restricciones cuando corresponda según su gramática, sin redefinir el formato.
- Derivar episodios de acciones e impactos respaldados por el LEL y la entrevista; identificar actores y recursos realmente presentes en cada episodio.
- **Decisión expresa del equipo: las excepciones se especifican como escenarios independientes, NO como ítems internos del escenario principal.** Vincular el escenario excepcional al disparador/escenario base de modo trazable, sin forzar al documento metodológico una sintaxis inventada.
- No confundir situaciones excepcionales con pasos ordinarios ni con requisitos pendientes de decisión.
- Respetar el alcance del macrosistema y la distinción entre una acción del mundo real y una automatización del software.
- Instrucción del usuario del 21/10/2026: episodios secuenciales sin condicionales, alternativas separadas y denominación **El sistema**. Precondiciones y pendientes fuera de episodios. La revisión 1.1 corrige el documento existente, sin certificar conformidad metodológica mientras falten `download.pdf` y F2; `Escenarios_Leite.pdf` contiene especificación, no metodología.

## 7. Reglas de dominio que no pueden perderse
- Médico tratante es el único que da de alta un estudio. Paciente puede tener varios estudios, cada uno en un solo estado a la vez.
- El Administrativo del laboratorio central da de alta Transportistas con una única Provincia libre y contraseña inicial que debe cambiarse en el primer acceso. No se envían credenciales a Transportistas por correo (D-33). **D-47 (2026-12-08, aclaración del proyecto, P-09 provisorio):** también da de alta Gerentes médicos, Bioinformáticos y Directores/as con la misma regla; no da de alta Administrativos. Baja y edición: P-69; cantidad de Gerentes: P-70; datos propios del Gerente: P-71.
- En Alta Paciente, Médico registra Síntomas con SNOMED; El sistema evalúa V01 por Patología en el catálogo local, lo intersecta con CDSS y autoincluye todas las coincidencias de las cinco de D-01 (D-31), sin consultar Apigen. El Médico puede sumar manualmente otras Patologías de D-01, sin duplicados. No es diagnóstico definitivo. En Alta Estudio se precargan todas las Patologías y se obtienen sus Genes obligatorios con Apigen; al agregar otras también se consulta Apigen, sin repetir CDSS. El selector no ofrece Patologías ya incluidas. Intersección vacía, respuesta «no compatible» y demás cuestiones de Alta Paciente no resueltas: P-19.
- Todos los Genes de Patologías incluidas son obligatorios mientras alguna los requiera; Genes adicionales opcionales. Hallazgos secundarios como solicitud global del conjunto completo, distinta de resultados encontrados. Retiro de Patología P-21; catálogo P-22 y costo P-04. Integridad backend CT-02.
- Información familiar distinta del Familiograma: cambiar el origen desactualiza la representación; obtener una actual antes de mostrarla como tal. Momento P-20; marca/versiones es CT-01, no tecnología fijada.
- Validación descrita: síntoma cardinal o al menos dos síntomas secundarios; **tensión abierta** para sospecha familiar asintomática.
- Particular: pago **simulado** y único; obra social: administrativo tramita externamente y registra autorizado/rechazado. Autorizado habilita el turno. Con cobertura parcial el Paciente paga el saldo (D-36, D-38); una Autorizada de cobertura total habilita sin pago.
- Cada Pago particular se realiza en una operación; D-16 confirma nueva instancia de pago por > 5 inasistencias. No borrar operación anterior ni inventar devolución. Detalles P-10.
- Reclamo tras rechazo a cargo directo del Paciente ante Obra social, sin intermediario Administrativo. Canal, documento, endpoint y gestión dentro/fuera de aplicación P-25. Autorización inicial conserva Administrativo.
- Turnos de extracción cada 15 minutos, lunes a viernes 9–18, sin feriados (**excepción temporal D-54: solo en la demo del 2026-12-15 el sistema ofrece hasta las 20:00; después se restablece 9–18**); centros tercerizados sin usuarios del core. Consentimiento firmado en papel, no almacenado.
- Muestra de menos de **2 ml** requiere remuestreo sin cobrar otro estudio; actor que carga mililitros por definir.
- Transportista tiene orden diaria fija por provincia, registra recogida y llegada al central.
- Sistema arma sample sets normalmente de 10; incompletos esperan, salvo **Pompe urgente** (paciente menor de 4 meses), donde se envía el lote tal como esté, respetando pago y retiro ordinario de FedEx.
- Llegada registrada dispara armado/completado automático con Muestras de distintos Transportistas, conservando origen. Administrativo ve lotes generados; no dispara el armado con un botón. Orden/varios incompletos P-24; no asumir único abierto. Pérdida por Transportista fuera de alcance.
- Bandeja inicial del Administrativo por actividades/cantidades, acceso a elementos/detalle; catálogo, compartida/asignada e intervención ministerial P-23. Ministerio conserva integración automática; Administrador general pendiente.
- Cupones: Gerente crea conjuntamente cantidad con porcentaje y asigna por grupo/cantidad a Médico registrado interno sin Ministerio. Médico asigna digitalmente una unidad al Paciente y reduce disponibilidad; asignar no es aplicar al Pago. Límites/fijo adicional/obra social/vigencias P-07.
- Acceso médico: **Estudios de mis pacientes**, sin cambio de entidad ni permisos.
- En Alta Estudio coexisten búsquedas por nombre, apellido o nombre y apellido juntos, y por DNI, sin ID visible. Al editar una se limpia la otra; seleccionar completa ambos y precarga D-30. Resultados limitados a Pacientes propios (D-32). La etiqueta redundante «Obligatorio» no se muestra en Patologías incluidas.
- CSV al Ministerio y PDF de autorización; El sistema programa el retiro y consulta la URL de estado que devuelve FedEx (D-24); lote sellado no se reabre.
- Mantener diferenciados **En viaje a la Facility de secuenciación → Siendo procesado en la Facility de secuenciación → Datos crudos recibidos desde la Facility de secuenciación → En análisis de un bioinformático**. Señal de recepción/inicio P-03. Nombre genérico confirmado D-14; etiquetas completas normalizadas N-01.
- Datos crudos por estudio; bioinformático toma el estudio, procesa fuera del core y carga variantes; PDF de informe individual y avisos.
- Reanálisis del exoma sin nueva extracción, costo/inicio pendientes. Formulación histórica de quinta inasistencia sustituida por D-16: **cantidad de inasistencias > 5**, retorno a pago confirmado; cinco no dispara, sexta sí. Cancelación distinta. Contador, actor, reinicio, obra social y tratamiento económico P-10.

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

## 10. Jerarquía de instrucciones
Instrucción del usuario del 2026-11-07 (decisión del proyecto, §3.1): la documentación de dominio es padre y `app/AGENTS.md` es hija técnica; la API SNOMED es un servicio externo desarrollado por nuestro equipo (decisión D-09) y su código ya no está en este repositorio. El código completo está en el tag git `archivo-api-snomed` y su contrato e instructivo se conservan en `sistema/app/docs/integraciones/snomed/`; `Estructura_Repositorio_Exoma.md` pasa a `sistema/`. Las reglas de convivencia y los flujos de lectura de esta sección son **criterio derivado propuesto** para aplicar esa instrucción, no dictados literalmente por el usuario, salvo dos puntos del flujo del backend que el usuario aprobó el mismo día: la consulta a `analista-requerimientos` antes de implementar y la aprobación final de `revisor-calidad` después del ciclo técnico.

```text
Nivel 0 · padre (dominio)   sistema/AGENTS.md
                            ├── DECISIONES.md, CONTEXTO_DOMINIO.md
                            ├── Documentación de requerimientos/ (índice: PROD/ESPECIFICACION_VIGENTE.md)
                            └── Estructura_Repositorio_Exoma.md
Nivel 1 · hija (técnica)    sistema/app/AGENTS.md
                            └── app/docs/guias/, app/plans/  # Skills en .claude/skills/
Fuera del repositorio        Código de la API SNOMED. Contrato conservado en sistema/app/docs/integraciones/snomed/. Código completo en tag archivo-api-snomed
```

`CLAUDE.md` de cada nivel solo importa su `AGENTS.md` (`@AGENTS.md`) para que Claude Code lo cargue; no agrega reglas. El padre llega a las tareas del backend por `sistema/CLAUDE.md`, que se carga junto con el de la hija.

Reglas de convivencia:
1. **Qué y cómo.** El padre define el dominio, los requisitos y la precedencia de fuentes (§3). La hija define stack, convenciones, comandos y flujo de revisión técnica. La hija no reescribe reglas de dominio: las referencia por identificador (D-xx, P-xx, CT-xx, N-xx, símbolo LEL, ESC-xx).
2. **Conflictos.** Ante una contradicción entre hija y padre prevalece el padre. No se resuelve en silencio: se señala y, si impide avanzar, se pide definición, como indica §3.
3. **Decisiones técnicas.** Las decisiones propias de la app que no son de dominio se registran en la hija como *Criterio técnico derivado* (§4), sin atribuirlas al PO. Si una decisión técnica revela un vacío de dominio, se registra como pendiente en `DECISIONES.md`, no en la hija.
4. **Dependencia en un solo sentido.** El padre no depende de documentos de la hija; la hija cita al padre.

Flujo de lectura:
- **Tarea de requerimientos** (LEL, escenarios, análisis, DECISIONES/CONTEXTO, prototipos): este archivo → `PROD/ESPECIFICACION_VIGENTE.md` → `PROD/ACLARACIONES_PO_2026-10-21.md` → `DECISIONES.md` y `CONTEXTO_DOMINIO.md` → productos vigentes. No requiere leer la hija.
- **Tarea del backend:** este archivo (§3 precedencia, §4 evidencia, §5 vocabulario, §7 reglas de dominio) → `DECISIONES.md` (D/P/CT aplicables) → `app/AGENTS.md` → guía o plan del backend que corresponda. Antes de implementar se consulta al subagente `analista-requerimientos`, que recorre el resto de la documentación de requerimientos; el ciclo técnico de revisión y corrección lo define `app/AGENTS.md` y termina, como todo artefacto, en la aprobación de `revisor-calidad`.
