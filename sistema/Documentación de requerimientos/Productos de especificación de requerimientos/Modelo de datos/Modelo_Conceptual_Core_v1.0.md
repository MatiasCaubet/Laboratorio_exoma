# Modelo conceptual inicial de datos del sistema core (ER)

**Versión:** 1.0 · **Fecha:** 2026-11-01 · **Estado:** borrador inicial para construir en CasER 4.0. No es validación del PO y no reemplaza al LEL.
**Texto fuente:** [Especificacion_Core_CasER_v1.0.md](Especificacion_Core_CasER_v1.0.md).

## Convenciones

**Notación:** entidad-relación de Chen.
- En atributos: *(der.)* derivado, *(mv)* multivaluado y **PK** identificador.
- Los identificadores son criterio técnico (CT), con la recomendación de usar identificadores estables de CT-03. Hay dos excepciones: el sctid de SÍNTOMA lo asigna SNOMED (CONTRATO_API) y el id_gen de GEN lo fija la Bioinformática API (CA-03).

**Lectura de cardinalidades.** Cada relación tiene dos columnas, "Cada A con B" y "Cada B con A". Cada columna dice con cuántas instancias de la otra entidad se vincula **una** instancia de la entidad nombrada primero, en formato `mín..máx`. No hay otra convención en el documento.

**Etiquetas:**

| Etiqueta | Significado |
|---|---|
| F | Firme |
| A | Aclaración del proyecto |
| CT | Criterio técnico derivado |
| P | Pendiente |
| D | Deseable |

Una cardinalidad sin respaldo explícito figura como CT.

**Citas L:** remiten a líneas de `Fuentes/Transcripcion_entrevista/Entrevista_Product Owner_roles.txt`. Es una transcripción automática que nadie revisó.

**Correspondencia de nombres con el LEL:**
- VARIANTE REGISTRADA = O08 Variante genética, registrada en un Estudio.
- CAMBIO DE ESTADO = O44 Registro temporal, aplicado a cambios de estado.

## 1. Entidades

| # | Entidad | Atributos | Etiqueta y evidencia |
|---|---|---|---|
| 1 | USUARIO | **id_usuario**, nombre, apellido, teléfono, correo, contraseña | **Datos personales:** F para Médico, Administrativo, Bioinformático y Paciente (O43; L331–340, L367, L174–177). CT para el Transportista, del que no hay datos documentados. Gerente médico: el PO dijo "con lo mismo, sí" ante "los mismos datos que los médicos" (L646–647). El Análisis v1.1 aclara que eso no confirma requisitos iguales (P-09). La tensión queda abierta. **Contraseña:** F para el Paciente (L80–82, S03 I8). Para los demás roles es CT, porque la autenticación por contraseña es general (L533–534). |
| 1a | MÉDICO TRATANTE ⊂ USUARIO | matrícula | F: S02; L331–338. La matrícula no se valida (L566). |
| 1b | PACIENTE ⊂ USUARIO | DNI, fecha_nacimiento, resumen_historia_clínica, tipo_sospecha {clínica, familiar}, debe_cambiar_contraseña, edad *(der.)* | F: S03, O21, V01 pasos 1–12; L174–177, L438–441, L80–82 |
| 1c | ADMINISTRATIVO ⊂ USUARIO | — | F: S05 |
| 1d | BIOINFORMÁTICO ⊂ USUARIO | — | F: S06 |
| 1e | TRANSPORTISTA ⊂ USUARIO | — | F: S07; L457–464 |
| 1f | GERENTE MÉDICO ⊂ USUARIO | — | F: S08; L593. Alta: P-09 (L645–653). |
| — | Jerarquía de USUARIO | Total y disjunta | CT. Administrador general: P-11. |
| 2 | ESPECIALIDAD | **id_especialidad**, nombre | F: O42; L334–338 |
| 3 | TUTOR | **id_tutor** | F: existe (S04; L723–726). P: sus atributos, si tiene usuario y el umbral de edad. |
| 4 | SÍNTOMA | **sctid**, término_preferido, publicación | F: O17. A: D-09, CONTRATO_API v2.2. CT: la copia local, porque el contrato no tiene consulta por sctid; la publicación se guarda para trazabilidad. |
| 5 | PATOLOGÍA | **id_patología**, nombre | A: D-01 (Fabry, Pompe, MPS I, Gaucher, ASMD). F: O11, ABM del Gerente (L659–662). CT-03: identificador estable porque el nombre es modificable. |
| 6 | FAMILIAR | **id_familiar**, parentesco, nombre | F: O46, D-11; L219–222. Opcional. |
| 7 | FAMILIOGRAMA | **id_familiograma**, archivo_pdf, fecha_generación, desactualizado | F: O22, D-11. CT-01: marca de desactualización. P-20: momento de regeneración. |
| 8 | ESTUDIO | **id_estudio**, fecha_alta, estado, solicita_hallazgos_secundarios, modalidad_económica {particular, obra social}, resultado {positivo, negativo}, pompe_urgente *(der.)* | F: O01, O38, D-13, E19, D-08. Ver §3. |
| 9 | GEN | **id_gen** (identificador de la Bioinformática API) | F: O05. CA-03. P-22: catálogo de genes de hallazgos secundarios. |
| 10 | PRESUPUESTO | **id_presupuesto**, importe, fecha_emisión | F: O24, V03 (USD 500 hasta 5 genes, USD 30 por gen adicional; L523–528). P: moneda y tipo de cambio (zona 14). |
| 11 | PAGO | **id_pago**, fecha, importe | F: O25, D-16. Simulado, en una sola operación y sin cuotas (L153–155, L324). P-10. |
| 12 | CUPÓN | **id_cupón**, porcentaje_descuento | F: O29, D-19. CT-06/07: se modela por unidad. P-07: vigencia, límites, importe fijo. El módulo externo controla vigencia y uso (S15). D: código QR. |
| 13 | OBRA SOCIAL | **id_obra_social** (referencia externa), nombre, porcentaje_cobertura | F: S21; L149–150. P-06. El número de afiliado no está documentado. Observación de diseño: guardar solo el porcentaje vigente puede impedir reconstruir la historia de la deuda (O26; L154). |
| 14 | AUTORIZACIÓN OBRA SOCIAL | **id_autorización**, resultado {Autorizada, Rechazada}, fecha_registro | F: O27, E04, E05 (puede pasar de Rechazada a Autorizada). |
| 15 | PROVINCIA | **id_provincia**, nombre | F: S07; L464–466 |
| 16 | CENTRO DE EXTRACCIÓN | **id_centro**, ubicación | F: S10; L165. D: dirección, para el módulo de rutas (L474). P: nombre y administración del catálogo. |
| 17 | TURNO | **id_turno**, fecha_hora, indicaciones, cancelado, inasistencia | F: O30, O31 (indicaciones), D-16 (la cancelación es distinta de la inasistencia). P-10: quién registra la inasistencia. El LEL no define estados de Turno. |
| 18 | MUESTRA | **id_muestra**, volumen_ml, estado_logístico, fecha_recogida, fecha_llegada_central, insuficiente *(der.: < 2 ml)* | F: O33, E07–E09, E18, R-03, D-18. P-02, P-16, P-17. |
| 19 | ORDEN DEL DÍA | **id_orden**, fecha | F: O34, V10; L462–481 |
| 20 | SAMPLE SET | **id_sample_set**, fecha_creación, completo *(der.)*, sellado, localización, archivo_csv, pdf_autorización_ministerio, fecha_hora_retiro_fedex, url_retiro_fedex | F: O35, O36, O45, E10–E13, V12–V14; L483–484, L549–561, L748–752. P-18, P-24. |
| 21 | DATOS CRUDOS | **id_datos_crudos**, archivo, fecha_recepción | F: O37, V15; L357. P: formato y retención (zona 19). |
| 22 | VARIANTE REGISTRADA | **id_variante**, identificador_variante, clasificación | F: O08, O09, V17; L700. P-08: no hay dominio fijo; se guarda lo que informa la Bioinformática API. |
| 23 | INFORME | **id_informe**, archivo_pdf, fecha_publicación | F: O39, V18. P: firma y validación (zona 20). |
| 24 | REANÁLISIS | **id_reanálisis**, fecha | F: existe y está vinculado al estudio (V20; L198–205). P-05, P-14. |
| 25 | AVISO | **id_aviso**, evento, canal, fecha_envío | F: O41, correo. D: lista interna de avisos (P-12). CT: que el aviso se persista. |
| 26 | CAMBIO DE ESTADO | **id_cambio**, estado_anterior, estado_nuevo, fecha_hora | F: O44, como necesidad. P-15. |

Atributos sensibles (L531–534: los datos genéticos son críticos y se pide máxima seguridad):
- datos clínicos del Paciente, Síntomas y Familiares;
- Variantes, Datos crudos e Informe;
- contraseña.

## 2. Relaciones

| # | Relación | A | B | Cada A con B | Cada B con A | Atributos | Etiqueta y evidencia |
|---|---|---|---|---|---|---|---|
| R1 | tiene_especialidad | MÉDICO | ESPECIALIDAD | 1..N | 0..N | — | F: O42 |
| R2 | da_de_alta | MÉDICO | PACIENTE | 0..N | 1..1 | — | F: V01. P: alcance de "Estudios de mis pacientes" (D-15). |
| R3 | representa | TUTOR | PACIENTE | 1..N | 0..1 | — | F: S04. CT: lado del Tutor. |
| R4 | presenta | PACIENTE | SÍNTOMA | 0..N | 0..N | — | F: O17, V01 paso 3. P-01: mínimo de síntomas en la sospecha familiar asintomática (L233). P: síntomas en un segundo estudio. |
| R5 | caracteriza | PATOLOGÍA | SÍNTOMA | 1..N | 0..N | tipo {cardinal, secundario} | F: O11, O18, O19; L660. Restricción: exactamente un cardinal por patología. |
| R6 | diagnóstico_presuntivo | PACIENTE | PATOLOGÍA | 1..? | 0..N | — | F: O20 (obligatorio) y D-10/S22 (lo informa la API de patologías). P-19: el máximo (O20 en singular, L197 admite varias) y qué pasa con cero o varias coincidencias. |
| R7 | tiene_familiar | PACIENTE | FAMILIAR | 0..N | 1..1 | — | F: O46 |
| R8 | familiar_presenta | FAMILIAR | SÍNTOMA | 0..N | 0..N | — | F: O46; L219–222 |
| R9 | familiar_diagnosticado | FAMILIAR | PATOLOGÍA | 0..N | 0..N | — | F: O46. CT: cardinalidad. |
| R10 | tiene_familiograma | PACIENTE | FAMILIOGRAMA | 0..1 | 1..1 | — | F: O22, D-11. CT-01: si se versiona, pasa a 0..N. |
| R11 | solicita | MÉDICO | ESTUDIO | 0..N | 1..1 | — | F: S02, R-01 |
| R12 | corresponde_a | PACIENTE | ESTUDIO | 0..N | 1..1 | — | F: O01. CT: el mínimo 0 cubre el lapso entre el alta del paciente (V01) y la del estudio (V02). |
| R13 | sospecha | ESTUDIO | PATOLOGÍA | 1..N | 0..N | — | F: O01 ("una o más"), V02; L197. P-21. |
| R14 | asociado_a | PATOLOGÍA | GEN | 1..N | 0..N | — | F: el dato lo informa la Bioinformática API (S12 I1, V02 paso 4, O05). L635–637: "desde el core no se tienen que preocupar". CT: el core solo guarda una copia o caché, no es dueño del dato. |
| R15 | incluye | ESTUDIO | GEN | 1..N | 0..N | motivos *(mv)* {patología, agregado del médico, hallazgos secundarios} | F: O01, D-12, D-13. CT: derivado propio del modelo para cumplir CT-02. |
| R16 | presupuestado_en | ESTUDIO | PRESUPUESTO | 0..1 | 1..1 | — | F: O24, V03. El mínimo 0 cubre el estado Creado (E01). CT: el máximo 1 queda sujeto a P-05 (reanálisis) y P-10 (nuevo importe). |
| R17 | emite | ADMINISTRATIVO | PRESUPUESTO | 0..N | 1..1 | — | F: V03; L74–75 |
| R18 | abona | ESTUDIO | PAGO | 0..N | 1..1 | — | F: D-16. P-10. |
| R19 | crea | GERENTE MÉDICO | CUPÓN | 0..N | 1..1 | — | F: D-19 |
| R20 | asigna_a_médico | MÉDICO | CUPÓN | 0..N | 0..1 | — | F: D-19, CT-06 |
| R21 | asigna_a_paciente | PACIENTE | CUPÓN | 0..N | 0..1 | — | F: D-19, CT-07 |
| R22 | aplica | PAGO | CUPÓN | 0..1 | 0..1 | — | Lado del Pago: P-07 (inferencia). Lado del Cupón: CT-07, S15 I4, V04 paso 10 (la unidad no se reutiliza). |
| R23 | cubierto_por | ESTUDIO | OBRA SOCIAL | 0..1 | 0..N | — | CT: el vínculo no está documentado explícitamente. Aplica solo a la modalidad obra social. |
| R24 | autoriza | ESTUDIO | AUTORIZACIÓN OS | 0..1 | 1..1 | — | F: O27, E05 I2. P-10: reautorización. |
| R25 | registra_autorización | ADMINISTRATIVO | AUTORIZACIÓN OS | 0..N | 1..1 | — | F: S05, O27 |
| R26 | reserva | ESTUDIO | TURNO | 0..N | 1..1 | — | F: O30, V07, V08, V19 |
| R27 | se_realiza_en | CENTRO | TURNO | 0..N | 1..1 | — | F: O30 |
| R28 | ubicado_en | CENTRO | PROVINCIA | 1..1 | 0..N | — | F: L466 |
| R29 | a_cargo_de | TRANSPORTISTA | PROVINCIA | 1..1 | 1..1 | — | F: S07; L464 |
| R30 | pertenece_a | ESTUDIO | MUESTRA | 0..N | 1..1 | — | F: O33, V19 |
| R31 | obtenida_en | TURNO | MUESTRA | 0..1 | 1..1 | — | F: D-18 (se conserva el origen). CT: el centro se deriva del turno. P-16. |
| R32 | transporta | TRANSPORTISTA | MUESTRA | 0..N | 0..1 | — | F: D-18 |
| R33 | asignada_a | SAMPLE SET | MUESTRA | 1..N | 0..1 | — | F: O35, CT-04, D-18. Normalmente 10 muestras (CT-05). |
| R34 | tiene_orden | TRANSPORTISTA | ORDEN DEL DÍA | 0..N | 1..1 | — | F: O34 |
| R35 | recorre | ORDEN DEL DÍA | CENTRO | 1..N | 0..N | posición | F: O34; L475–479 |
| R36 | programa_retiro | ADMINISTRATIVO | SAMPLE SET | 0..N | 0..1 | — | F: V14; L746–757 |
| R37 | recibe_datos | ESTUDIO | DATOS CRUDOS | 0..1 | 1..1 | — | F: O37 |
| R38 | analiza | BIOINFORMÁTICO | ESTUDIO | 0..N | 0..1 | — | F: V16 paso 3. P-05/P-14: el reanálisis podría implicar otro bioinformático. |
| R39 | registra_variante | ESTUDIO | VARIANTE | 0..N | 1..1 | — | F: V17; L370–371, L508 |
| R40 | variante_de | GEN | VARIANTE | 0..N | 1..1 | — | F: V17; L700 |
| R41 | informa | ESTUDIO | INFORME | 0..1 | 1..1 | — | F: O39. P-14. |
| R42 | reanaliza | ESTUDIO | REANÁLISIS | 0..N | 1..1 | — | F: V20 paso 3 |
| R43 | destinatario | USUARIO | AVISO | 0..N | 1..1 | — | F: O41 |
| R44 | refiere_a | ESTUDIO | AVISO | 0..N | 0..1 | — | CT |
| R45 | historial | ESTUDIO | CAMBIO DE ESTADO | 0..N | 1..1 | — | F: O44. P-15. |

## 3. Dominios de estado

**ESTUDIO.estado**: los diez estados de O01 y N-01.
1. Creado
2. Por pagar
3. Pendiente de autorización
4. Turno sacado
5. Listo para retirar
6. En viaje a la Facility de secuenciación
7. Siendo procesado en la Facility de secuenciación
8. Datos crudos recibidos desde la Facility de secuenciación
9. En análisis de un bioinformático
10. Informado

Pendientes que afectan este dominio: P-13 (estado entre la habilitación económica y el turno), P-14 (destinos posibles) y P-03 (señal de "Siendo procesado"). CT-03 recomienda códigos estables.

**Condiciones, no estados:**

| Condición | Regla | Evidencia |
|---|---|---|
| pompe_urgente *(der.)* | Pompe y paciente menor de 4 meses | D-08, E19. P: cuándo se evalúa la edad. |
| MUESTRA.insuficiente | Menos de 2 ml | E18, R-03 |
| SAMPLE SET.completo | 10 muestras | E10/E11 |

**MUESTRA.estado_logístico:** Listo para retirar · En transporte al laboratorio central · Recibida en laboratorio central · En viaje a la Facility de secuenciación · Siendo procesado en la Facility de secuenciación (E07–E09, E13, E14).

**SAMPLE SET:** tres dimensiones independientes: cantidad (completo o incompleto), cierre (sellado) y localización (O35, E10–E13).

**AUTORIZACIÓN OS.resultado:** Autorizada o Rechazada (E04, E05).

## 4. Restricciones no expresables en el diagrama de Chen

1. **Alta de estudios.** Solo el médico tratante crea un estudio, y el estudio tiene un único estado a la vez (R-01, O01).
2. **Diagnóstico presuntivo.** Requiere el síntoma cardinal o al menos dos secundarios. La sospecha familiar asintomática está abierta (P-01).
3. **Genes requeridos.** No se retira un gen que alguna patología incluida requiere (D-12, CT-02).
4. **Hallazgos secundarios** (D-13, CA-04, O23, O01 I34–I36):
   - Si se activan, se incorpora el conjunto completo de genes, sin selección individual.
   - Si se desactivan, se retira esa solicitud y se conservan los genes requeridos por las patologías.
   - Pendientes: P-04 y P-22.
5. **Habilitación del turno.** Sin pago o autorización favorable no hay turno (R-02).
6. **Turnos.** Duran 15 minutos, de lunes a viernes de 9 a 18, sin feriados. No se puede repetir centro y fecha_hora (O30).
7. **Inasistencias.** Con más de 5 (la sexta) el estudio vuelve a Por pagar. Las cancelaciones no cuentan (D-16). P-10.
8. **Muestra insuficiente.** Con menos de 2 ml se toma una nueva muestra del mismo estudio, sin nuevo cobro (R-03).
9. **Sample set.** Normalmente lleva 10 muestras y, una vez sellado, no se reabre (R-04). En Pompe urgente se envía tal como esté, sin eximirse del pago ni del retiro ordinario de FedEx (D-08).
10. **Retiro de FedEx.** Se programa entre las 9 y las 18 (V14).
11. **Cupones.** Una unidad no va a dos destinatarios y no se asignan más unidades de las disponibles (CT-06, CT-07).
12. **Familiograma.** Un cambio en la información familiar lo desactualiza (D-11). La marca es CT-01.
13. **Variantes.** La variante debe pertenecer a un gen incluido en el estudio (V17, CT).

## 5. Discrepancias señaladas

| Tema | Transcripción | Documentación vigente | Resolución en el modelo |
|---|---|---|---|
| Quinta patología | Cortada (L195) | Gaucher (D-01) | Rige D-01 |
| Clasificación de variante | 3 valores en L127 y otros 3 en L703 | P-08; la informa la API | Atributo sin dominio fijo |
| Patología–Gen | "Un gen puntual" (L635, L239). Relación en el módulo de bioinformática (L636–637) | Plural en S12/V02/O05; CT-02 | N:M, como copia de un dato externo (CT) |
| Límite de inasistencias | "La quinta vez" (L408) | Más de 5 (D-16) | Rige D-16 |
| Informe | Llega por mail (L274–277) | Datos crudos, luego bioinformático, luego PDF (L351–360, D-02, D-14, V15–V18) | Rige la modalidad nueva |
| Reclamo a la obra social | PDF judicial (L320–331) | El paciente gestiona el reclamo directamente (D-20), P-25 | No se modela |
| Recepción y análisis | Juntos (L358) | Separados (D-02) | Dos estados |
| Datos del Gerente médico | "Con lo mismo, sí" (L646–647) | No se confirman requisitos iguales (Análisis v1.1, P-09) | Tensión abierta |

## 6. Pendientes que afectan el modelo

| Pendiente | Qué queda abierto en el modelo |
|---|---|
| P-01 | Mínimo de síntomas en la sospecha familiar |
| P-02 | Quién carga los ml |
| P-03 | Señal de "Siendo procesado" |
| P-04, P-22 | Costo y catálogo de hallazgos secundarios |
| P-05, P-14 | Reanálisis: costo, estado, informe y bioinformático |
| P-06 | Cobertura parcial |
| P-07 | Cupones, incluido "un cupón por pago" |
| P-08 | Clasificación de variantes |
| P-09, P-11 | Alta de roles, Administrador general y datos del Gerente |
| P-10 | Contador de inasistencias, reautorización, vínculo entre pagos y nuevo importe |
| P-12 | Lista interna de avisos |
| P-13 | Estado posterior a la habilitación económica |
| P-15 | Eventos del registro temporal |
| P-16 | Identificación del aviso de extracción por bot (qué muestra o turno se vincula) |
| P-17, P-18 | Muestra inutilizable; quién sella el lote |
| P-19 | Contrato y cardinalidad del diagnóstico presuntivo |
| P-20 | Regeneración del familiograma |
| P-21 | Retiro de patologías |
| P-24 | Varios lotes incompletos |
| P-25 | Reclamo a la obra social |

**Pendientes sin ID:**
- Datos y usuario del Tutor.
- Síntomas en un segundo estudio.
- Atributos del Centro (nombre) y datos del Transportista.
- Moneda del presupuesto.
- Registro de los hallazgos secundarios encontrados.
- Alcance de "Estudios de mis pacientes" (D-15, R2).

## 7. Adaptación a CasER

Proyecto: **"Modelo conceptual - Core Exoma v1.0"**, construido en CasER 4.0 el 2026-11-01.
- Contenido: 32 entidades (26 + 6 subtipos), 98 atributos, 45 relaciones y una jerarquía.
- Verifiqué cada relación y cada cardinalidad contra el §2 leyendo el estado del proyecto.

**Cómo construye el diagrama CasER.** CasER arma el diagrama marcando palabras del texto de especificación. Eso trae tres consecuencias:
- **Nombres de elementos.** Cada entidad y cada relación toma su nombre de la palabra marcada en el texto. Renombrar un elemento reescribe esa palabra en el texto, así que se conservaron los nombres tomados del texto.
- **Nombres duplicados.** CasER no admite dos elementos con el mismo nombre.
- **Párrafo agregado al texto.** Al final se agregó el párrafo "Vínculos entre los datos", que solo repite vínculos ya descritos con un verbo explícito para once relaciones.

**Atributos en la copia del texto.** CasER escribe los atributos que se cargan desde el diálogo de edición entre paréntesis, junto a su elemento, en la copia del texto que guarda el proyecto. El texto fuente es el de este repositorio.

**Correspondencia de entidades:**

| En CasER | En este modelo |
|---|---|
| síntomas | SÍNTOMA |
| patologías | PATOLOGÍA |
| familiares | FAMILIAR |
| genes | GEN |
| cupones | CUPÓN |
| autorización | AUTORIZACIÓN OBRA SOCIAL |
| sample sets | SAMPLE SET |
| variantes genéticas | VARIANTE REGISTRADA |
| avisos | AVISO |
| cambios de estado | CAMBIO DE ESTADO |
| especialidades médicas | ESPECIALIDAD |

**Correspondencia de relaciones** (relación en CasER → relación del §2):

| Relación en CasER | Relación del §2 |
|---|---|
| corresponde | R1 tiene_especialidad |
| da de alta | R2 |
| actúa | R3 representa |
| presentar | R4 presenta |
| caracteriza | R5 |
| diagnóstico presuntivo | R6 |
| formada | R7 tiene_familiar |
| manifiesta | R8 familiar_presenta |
| diagnóstico conocido | R9 familiar_diagnosticado |
| tener | R10 tiene_familiograma |
| solicita | R11 |
| concierne | R12 corresponde_a |
| se refiere | R13 sospecha |
| se asocia | R14 asociado_a |
| incluye | R15 |
| tiene | R16 presupuestado_en |
| emite | R17 |
| acumular | R18 abona |
| crea | R19 |
| asigna | R20 asigna_a_médico |
| recibe | R21 asigna_a_paciente |
| aplicar | R22 aplica |
| queda asociado | R23 cubierto_por |
| autoriza | R24 |
| registra | R25 registra_autorización |
| reserva | R26 |
| se realiza en | R27 |
| pertenece | R28 ubicado_en |
| está a cargo | R29 a_cargo_de |
| proviene | R30 pertenece_a |
| se obtiene | R31 obtenida_en |
| trasladó | R32 transporta |
| agrupa | R33 asignada_a |
| está asignada | R34 tiene_orden |
| recorre | R35 |
| programa | R36 programa_retiro |
| se reciben | R37 recibe_datos |
| toma | R38 analiza |
| contiene | R39 registra_variante |
| se ubica en | R40 variante_de |
| documenta | R41 informa |
| queda vinculado | R42 reanaliza |
| destinatario | R43 |
| relacionado | R44 refiere_a |
| conserva | R45 historial |

**Limitaciones de la herramienta y cómo se resolvieron:**

| Elemento | Limitación de CasER | Solución en el diagrama |
|---|---|---|
| R15.motivos | No admite atributos multivaluados en relaciones: el máximo solo puede ser 1 | Queda como atributo simple de "incluye". El carácter multivaluado vale según este documento (§2). Alternativa si hiciera falta en el diagrama: reificar Estudio–Gen como entidad. |
| R6 | La cardinalidad máxima del paciente en "diagnóstico presuntivo" es pendiente ("1..?") | Se cargó (1,N), el valor menos restrictivo. Sigue sujeta a P-19. |
| Jerarquía | — | Se representa con la jerarquía nativa de CasER: usuario es padre, con cobertura (T,E), e hijos médico tratante, paciente, administrativo, bioinformático, transportista y gerente médico. |
| Atributos derivados | CasER no tiene marca de atributo derivado | edad, pompe_urgente, insuficiente y completo figuran como atributos simples. Su carácter derivado se documenta en §1. |
| Dominios de estado y restricciones | No se pueden expresar en el diagrama | Quedan solo en §3 y §4. |

## Registro de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-11-01 | Versión inicial basada en la transcripción, el LEL v3.2, D-01–D-20 y la consulta a analista-requerimientos. En la iteración 1 de revisor-calidad: convención única de cardinalidades, R22 0..1/0..1, R16 0..1, correcciones de citas (L646–647, L635–637), D-13 y D-08 en §4, P-12/P-16 en §6. Construcción en CasER: §7 pasa a describir lo constatado, con correspondencias y limitaciones. Al texto se agrega el párrafo "Vínculos entre los datos" y, a partir de la revisión de la iteración 3, se corrigen R8 y R21 para que sean opcionales (aprobado en la iteración 4). |
