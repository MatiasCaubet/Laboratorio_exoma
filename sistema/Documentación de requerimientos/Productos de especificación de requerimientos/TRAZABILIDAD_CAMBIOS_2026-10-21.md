# Trazabilidad de la revisión de requerimientos

**Versión 1.0 · 2026-10-21.** Referencia de trabajo: [índice vigente](ESPECIFICACION_VIGENTE.md). Fuente posterior: [PO-20261021](ACLARACIONES_PO_2026-10-21.md), apartados 1–11 suministrados por el usuario. No se inventan segmentos de la reunión. Las referencias F3 y páginas anteriores se conservan como antecedentes; no acreditan por sí solas estas aclaraciones posteriores.

## Cambios confirmados y cobertura

En las columnas de episodios, «ep.» refiere a numeración de [Escenarios v1.1](Escenarios_Leite_v1.1.md); I y Paso refieren al [LEL v3.2](LEL_Laboratorio_Exoma_Clinico_v3.2.md). Los once requisitos son **Firme**, salvo la redacción completa de etiquetas N-01, que es **Aclaración del proyecto**. Los controles CT se distinguen en la tabla siguiente.

| Fuente y decisión | Análisis v1.1 | Episodios afectados | Verbo o impactos LEL | Conservación y pendientes |
|---|---|---|---|---|
| §1 / D-10 · Síntomas → API → Patología sospechada | §§2.2–2.3 | ESC-03/35/51/52 ep. 3–7; ESC-06/53/54/55 ep. 2; ESC-37 contexto; ESC-38 ep. 1–3 solo captura parcial | V01 pasos 3–6; V02 paso 2; S01.I60–I61; S22.I1–I2; O17/O20; S02 | Cardinal/dos secundarios conservado; P-01 y P-19 abiertos; no atribuir función a S13. Sustituye selección manual. |
| §2 / D-11 · Familiograma actual | §2.2 | ESC-04 ep. 1–5; ESC-65 ep. 1–3; ESC-66 ep. 1–5 | S01.I62–I64; S14.I1–I3; O22.I5–I7; O46.I1–I4 | O46 distingue datos de origen. P-20 momento de consulta. PDF guardado no basta. |
| §3 / D-12 · Genes obligatorios | §2.3 | ESC-06/53/54/55 ep. 3–6 y control anterior al guardado; ESC-68 ep. 1–4 | V02 pasos 3–7; O05.I1/I8; S01.I65–I66; O01/O05/O11 | Adicionales opcionales; compartidos conservados por CT-02; retiro de Patología P-21. |
| §4 / D-13 · Hallazgos secundarios globales | §2.3 | ESC-54 ep. 7–10; ESC-55 ep. 8–11; ESC-67 ep. 1–3 | S01.I67–I69; O23.I2–I5; O01/O05; S12.I2 | Solicitud distinta de resultado; costo P-04, catálogo P-22. |
| §5 / D-14 y N-01 · Facility de secuenciación | §§1, 2.7–2.8, 2.10 | ESC-21/22/24/25, con los mismos episodios y nuevo nombre; ESC-23 ep. 1–2 externos | S18.I1–I5; V14–V16; E13–E16; referencias de O01/O33/O35/O37 | No se fusionan estados. ESC-23 elimina notificación inventada; P-03. IDs técnicos sin cambio. |
| §6 / D-15 · Estudios de mis pacientes | §2.1 | ESC-73 ep. 1–2 | S02 y O40, impacto de acceso con etiqueta confirmada | Entidad y reglas de acceso conservadas. Maquetas históricas requieren adecuación. |
| §7 / D-16 · Inasistencias > 5 | §§2.5, 2.10 | ESC-42 ep. 1–5 bajo contexto <= 5; ESC-69 ep. 1–3 bajo contexto seis | E02 entrada; E06.I3–I5; S01.I70–I71; O01/O25/O30 | Quinta no dispara; sexta sí. Cancelación distinta. P-10 detalles operativos/financieros; P-14 restante. |
| §8 / D-17 · Bandeja administrativa | §2.9 | ESC-70 ep. 1–6 | S01.I72–I73; S05.I7–I8; O47.I1–I4; V03 conserva actividad | P-23 catálogo, compartida/asignada e intervención ministerial. V13 sigue automático. |
| §9 / D-18 · Lotes automáticos mixtos | §§2.6–2.7 | ESC-20/44/45 ep. 1–3 y restricciones; ESC-71 ep. 1–6; ESC-72 ep. 1–5 | V11 paso 4; V12 pasos 1–5; S01.I20/I74–I76; O33.I14/I19–I21; O35.I1/I20–I22 | P-24 selección y varios incompletos; sin único abierto. Sellado y Pompe conservados; pérdida por Transportista fuera de alcance. |
| §10 / D-19 · Cupones | §§2.4, 2.9 | ESC-30 ep. 1–6; ESC-31 ep. 1–7; ESC-32 ep. 1–7; ESC-33 ep. 1–10; ESC-74 ep. 1–3 derivados | S08.I5–I10; S15.I6; O29; S01.I77–I81; V04 conserva aplicación/consumo | P-07 límites, fijo adicional, obra social y vigencias. Sin Ministerio para médico; unidades, no código reutilizable. Asignar distinto de pagar. |
| §11 / D-20 · Reclamo directo | §2.4 | ESC-40 ep. 1 | V06 paso 1; S03.I5/I13/I14; O28.I1–I4; E05.I1/A2 | Administrativo conserva V05 inicial, sin intermediación del reclamo. Canal/endpoint/documento P-25. |

## Criterios técnicos derivados y aceptación

No son tecnologías fijadas por el PO. CA refiere a [las comprobaciones documentadas en PO-20261021](ACLARACIONES_PO_2026-10-21.md). Esta tarea comprueba su especificación; no ejecuta la aplicación.

| Criterio | Consecuencia verificable | Vínculo de escenario y aceptación |
|---|---|---|
| CT-01 | Detectar que representación familiar ya no corresponde al origen; marca o versiones como opciones | ESC-65/66; CA-02 |
| CT-02 | Backend impide guardar sin Genes requeridos; Gen compartido obligatorio mientras alguna Patología lo requiera | ESC-68 ep. 2–4 y V02 paso 7; CA-03; ESC-67 conserva Genes requeridos en CA-04 |
| CT-03 | Revisar etiquetas, enumeraciones y contratos antes de un futuro renombre técnico; sin migración en esta tarea | D-14/N-01, CA-05 |
| CT-04 | Una Muestra no queda asignada a dos Sample sets | V12/O33/O35; ESC-20/44/45/71/72; CA-09a/09b |
| CT-05 | Entregas simultáneas no exceden diez en un lote normal | V12/O35; ESC-71/72; CA-09a/09b |
| CT-06 | Asignación no supera unidades disponibles | ESC-31/32; alternativa ESC-74; CA-10a/10b |
| CT-07 | Una unidad no se asigna concurrentemente a dos destinatarios | ESC-74 ep. 1–3; CA-10b |

CA-01 cubre autocompletado sin escritura manual; CA-06 cubre la etiqueta médica; CA-07 el límite cinco/seis; CA-08 grupos/cantidades y acceso administrativo; CA-11 responsabilidad del reclamo sin canal supuesto. Las once aclaraciones tienen criterio de comprobación explícito.

## Cobertura del circuito conservado

| Etapa | Escenarios vigentes |
|---|---|
| Registro y credenciales | ESC-01/02/05; ESC-07 conserva política pendiente P-09 |
| Datos clínicos, validación y familiares | ESC-03/04/35–38/51/52/64–66; ESC-38 parcial/Pendiente, ESC-64 Deseable |
| Estudio, Genes y solicitud secundaria | ESC-06/53–55/67/68 |
| Catálogo del gerente | ESC-08/09/56 |
| Presupuesto, particular, cobertura y reclamo | ESC-10–14/30–33/39/40/46/49/57–60/63/74 |
| Turnos, documentación, cancelación e inasistencias | ESC-15/16/41/42/61/69 |
| Extracción externa, aviso y remuestreo | ESC-17–19/43/50; P-02/P-16/P-17 preservados |
| Llegada, lotes, Pompe, Ministerio, FedEx y Facility | ESC-20–24/44/45/71/72 |
| Bioinformática, resultado con/sin variantes e informe | ESC-25–29/47/62; reanálisis P-05/P-14 |
| Chatbot y avisos | ESC-34/48; avisos internos Deseable; derivación chatbot aún pendiente |
| Acceso médico y bandeja administrativa | ESC-70/73 |

Las excepciones/alternativas se mantienen autónomas: datos incompletos ESC-36; validación clínica no satisfecha ESC-37; familiar asintomático ESC-38 como caso pendiente; rechazo y reclamo ESC-39/40; cancelación ESC-41; reprogramación <= 5 ESC-42 y retorno > 5 ESC-69; remuestreo ESC-43/50; lote incompleto y Pompe ESC-44/45; Cupón inválido ESC-58; guardado sin Genes ESC-68 y asignación incompatible ESC-74 como criterios derivados. Cero/múltiples patologías de API, retiro de Patología y canal de reclamo no reciben ramas inventadas.

## Conservación e inventario

- PDF LEL v3.1: 105 símbolos (21 S, 45 O, 20 V, 19 E). Todos sus IDs se conservan. LEL v3.2 agrega S22/O46/O47: 108 símbolos (22 S, 47 O, 20 V, 19 E), 675 impactos/pasos y acciones A contadas aparte. Los impactos existentes conservan ID; cuatro verbos tienen nueva secuencia. La matriz es por ID vigente, no por posición visual de una página.
- PDF escenarios: 64 IDs conservados. Revisión v1.1: 74; ESC-65–74 son nuevos y sus antecedentes están indicados individualmente. No se recortan etapas para reducir escenarios.
- Kernel v2: inventario 100/373 citado históricamente, archivo ausente. No se afirma cotejo ni se intenta igualar sus cifras.
- F1–F5 y A1–A3 se mantienen como referencias históricas del LEL. PO-20261021 se identifica por apartados del usuario; D-09 mantiene origen en el equipo, no en el PO.
- PDF anteriores y maquetas se conservan como antecedentes. Copias de AGENTS/CONTEXTO/DECISIONES previas en `historial/` conservan también D-09 y los cambios que ya estaban presentes al comenzar.

## Discrepancias y validación de entrega

Faltan las fuentes metodológicas originales y la entrevista etiquetada: no se certifica conformidad EBNF/Leite ni validación clínica. Las revisiones siguen la estructura del material accesible y las instrucciones explícitas del usuario. Las maquetas conservan diferencias visuales registradas en su README y no son fuente normativa actual. Las cuestiones P-01–P-25 y las treinta zonas grises siguen visibles en DECISIONES/Análisis v1.1 §5.

Se verifican enlaces locales de documentos vigentes, inventarios e IDs, referencias a escenarios existentes, numeración de episodios, ausencia de condicionales dentro de episodios, denominación El sistema y sintaxis del contenido documental JSON del WBS. Se revisan símbolos y episodios de los once cambios contra PO-20261021 y se separan CT y pendientes. Esta verificación documental no demuestra funcionamiento del backend ni de la interfaz. El código de `app/`, `frontend/` y los HTML de maquetas queda sin cambios.

Resultado del control del 21/10/2026: once documentos Markdown vigentes y contenido documental del WBS revisados; 105 IDs LEL originales conservados, 108 vigentes y 675 impactos/pasos; 74 escenarios y 417 episodios con numeración continua y sin condicionales internos. Referencias locales y JSON del WBS válidos; sin cambios de aplicación ni diferencias de contenido en los PDF históricos versionados. La comprobación de espacios y conflictos de Git no informó errores. Las fuentes metodológicas ausentes y la adecuación visual de maquetas siguen como límites explícitos de la entrega.

## Nota posterior · adecuación de maquetas (21/10/2026)

Con posterioridad al control anterior, las maquetas de «Documentación de requerimientos/Prototipo/» (`*.dc.html`) se adecuaron a D-10–D-20 y N-01, con dos pantallas nuevas (`Admin_Bandeja`, D-17; `Medico_Cupones`, D-19). Las menciones anteriores de esta matriz a maquetas «sin cambios» o con «adecuación pendiente» describen el estado al momento del control y se conservan como registro. El detalle por pantalla está en [el README del prototipo](../Prototipo/README.md). `Prototipo_Laboratorio_Exoma_v2.html` y el lienzo publicado siguen sin adecuar. El código de `app/` y `frontend/` sigue sin cambios.
