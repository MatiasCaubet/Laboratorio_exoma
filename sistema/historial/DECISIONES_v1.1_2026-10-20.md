# DECISIONES.md — Registro de decisiones y cuestiones abiertas

**Versión 1.1 · 2026-10-20** (agrega D-09; v1.0 del 2026-10-08). Registro portable a partir de aclaraciones del proyecto y LEL kernel v2. No equivale a aprobación del Product Owner.

## Decisiones consolidadas del proyecto
| ID | Decisión vigente | Procedencia / evidencia | Efecto |
|---|---|---|---|
| D-01 | Cinco patologías: **Fabry, Pompe, Mucopolisacaridosis I, Gaucher, ASMD** | A1 del LEL kernel v2; aclaración del equipo posterior a entrevista | Sustituye nombres incompletos/ambiguos de la transcripción; no inventar otras enfermedades. |
| D-02 | Cuatro situaciones de Corea separadas: **En viaje a Corea; Siendo procesado en Corea; Datos crudos recibidos desde Corea; En análisis de un bioinformático** | A2 del LEL kernel v2 y conversación del proyecto | No fusionar llegada de datos crudos con asignación del estudio. |
| D-03 | Los impactos se redactan como **oraciones kernel** con sujeto ejecutor, acción concreta y objeto/recurso | A3; LEL kernel v2, §§1–3; artículo EBNF | Atomizar sin perder pasos, roles, integraciones ni complejidad. |
| D-04 | **Las excepciones se modelan como escenarios separados**, no como ítems de escenarios principales | Acuerdo explícito posterior del proyecto recogido en LEL kernel v2 §3 | Hacer escenario excepcional autónomo y conectarlo por trazabilidad al escenario base. |
| D-05 | Se respeta **estrictamente** el formato metodológico de escenarios de Leite suministrado | Acuerdo explícito del equipo; fuente `download.pdf` | Revisar la fuente antes de producir escenas; no improvisar estructura. |
| D-06 | El LEL describe el **macrosistema**, no solamente la interfaz del core | LEL kernel v2 §1; entrevista y destilación | Incorporar mundo externo sin asumir implementación de terceros. |
| D-07 | La versión de referencia es **LEL Kernel v2**: 100 símbolos (20 S, 41 O, 20 V, 19 E) y 373 impactos según inventario | LEL kernel v2 §§2–3 | Baseline de conservación; corregible con justificación, no congelado como verdad absoluta. |
| D-08 | **Pompe urgente**: paciente menor de 4 meses; sale lote como esté, con todas las muestras disponibles; no elimina pago ni espera/retiro ordinario de FedEx | Entrevista segmentos 109–120; destilación §4 y §8; LEL kernel v2 | Excepción al lote de 10, no excepción a la gestión económica y logística restante. |
| D-09 | **El equipo desarrolla la API SNOMED** a partir de la release RF2 de SNOMED CT Argentina Edition 20260820; se entrega antes que el sistema core (≈ 2 semanas la API, ≈ poco más de un mes el sistema, fechas a confirmar) | Instrucción del equipo (Matías Caubet), 2026-10-20 | Cambia el tratamiento de S13 SNOMED: deja de ser solo un sistema externo a simular. El contrato de la API sigue sin definir en las fuentes (zona gris 26): queda a definir por el equipo. La noción de S13 en el LEL v3.1 («Sistema externo», p. 10) y el Análisis §1 y §3 («APIs externos desarrollados por otros equipos») quedan para revisar en la próxima versión del LEL, sin reemplazar la línea base. Ver `WBS.html`. |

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
| P-03 | Señal/evento mediante el cual el core sabe que comenzó procesamiento en Corea | LEL kernel v2 §§8–9 |
| P-04 | Costo de hallazgos secundarios | Destilación §7; LEL kernel v2 §9 |
| P-05 | Precio y actor que solicita/selecciona nuevos genes para reanálisis | LEL kernel v2 §9 |
| P-06 | Tratamiento de cobertura parcial por obra social | Destilación §7; LEL kernel v2 §9 |
| P-07 | Tope de cupones, valor fijo/porcentaje y compatibilidad con obra social | Destilación §7; LEL kernel v2 §9 |
| P-08 | Si variantes benignas e inocuas son categorías distintas | Destilación §7; LEL kernel v2 §9 |
| P-09 | Quién da de alta transportistas, bioinformáticos y gerentes médicos; seguridad del autoregistro de administrativos | Destilación §7; LEL kernel v2 §9 |
| P-10 | Quinta inasistencia: pérdida del pago y retorno a por pagar; fue improvisado en la entrevista | Entrevista segmento 060; destilación §8 |
| P-11 | Inclusión definitiva del administrador general, optimización de rutas y mejoras deseables | Destilación §§5–7; LEL kernel v2 §9 |
| P-12 | Lista de avisos internos: evidencia con diferente firmeza entre entrevista y destilación | Entrevista y LEL kernel v2, símbolo Aviso |

## Procedimiento de cambio
Al recibir una corrección: (1) citar origen, fecha y responsable; (2) marcar decisión sustituida si corresponde; (3) actualizar este registro y `CONTEXTO_DOMINIO.md`; (4) revisar impactos, estados y escenarios afectados; (5) anotar cambios sin borrar decisiones históricas. Si solo existe una inferencia, registrarla como **hipótesis**, nunca como decisión confirmada.

## Advertencia de portabilidad
Este registro documenta decisiones evidenciadas en el material del proyecto disponible y contexto conversacional accesible; **no certifica que todas las conversaciones históricas hayan sido volcadas exhaustivamente**. Contrastarlo con actas y nuevos acuerdos del equipo.
