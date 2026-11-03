# Modelo conceptual de datos del sistema core (ER), versión 1.1

**Versión:** 1.1 · **Fecha:** 2026-11-01
**Estado:** borrador de trabajo. No es una validación del PO.
**Antecedente:** [v1.0](Modelo_Conceptual_Core_v1.0.md), que se conserva.
**Texto fuente:** [Especificacion_Core_CasER_v1.1.md](Especificacion_Core_CasER_v1.1.md).

**Convenciones de v1.0** (se mantienen):
- Notación de Chen. PK = identificador.
- Cardinalidades en dos columnas: "Cada A con B" y "Cada B con A", en formato `mín..máx`.
- Etiquetas: F = firme, A = aclaración del proyecto, CT = criterio técnico derivado, P = pendiente, D = deseable.
- L = línea de la transcripción automática sin revisar.

**Identificadores:** son CT (CT-03), salvo el sctid, que viene de SNOMED, y el id_gen y el id_variante, que vienen de la Bioinformática API (CA-03).

## 0. Cambios respecto de v1.0 y su justificación

| # | Cambio | Motivo |
|---|---|---|
| C1 | La jerarquía USUARIO ⊃ {médico, paciente, administrativo, bioinformático, transportista, gerente} se reemplaza por USUARIO N:1 ROL. | D-22, decisión del equipo. Los roles S02, S03 y S05–S08 son valores de ROL. El Tutor (S04) no es un valor de ROL mientras siga pendiente. |
| C2 | Los datos del paciente quedan en PACIENTE, vinculado 1:1 con su USUARIO. Nombre, apellido, teléfono y correo están solo en USUARIO. | 3NF: evita repetir los datos personales. El paciente tiene cuenta (L80–82, S03 I8). |
| C3 | La matrícula pasa a USUARIO como atributo opcional. Las especialidades se relacionan con USUARIO. | D-22. Solo aplican al rol médico tratante (restricción §4). |
| C4 | Se agregan fecha_creación y fecha_actualización a las tablas principales (§1, columna "Aud."). | D-21, cambio de requerimiento del PO (PO-20261101). |
| C5 | Se quitan los atributos derivados edad, pompe_urgente, insuficiente y completo. Pasan a ser reglas de cálculo (§3). | 3NF: dependen de otros atributos, no de la clave. |
| C6 | Se quitan las fechas de negocio que coinciden con fecha_creación: estudio.fecha_alta, presupuesto.fecha_emisión, pago.fecha, reanálisis.fecha, autorización.fecha_registro y cambio.estado_anterior. | Redundancia con D-21. El estado anterior se deduce del registro previo. |
| C7 | DATOS CRUDOS se integra a ESTUDIO como los atributos archivo_datos_crudos y fecha_recepción_datos_crudos. | Relación 1:1 (O37). Es la simplificación para el ORM que pide D-22, sin pérdida de información. |
| C8 | VARIANTE pasa a ser un catálogo (id_variante, clasificación) N:1 GEN, y se relaciona N:M con ESTUDIO. | 3NF: la clasificación depende de la variante (O09, S12 I3), no del estudio en que se registró. |
| C9 | Se quita la relación MUESTRA–ESTUDIO (v1.0 R30). | Es redundante: el estudio se deriva por R28 + R25 y el centro por R28 + R26. |
| C10 | R15 incluye: el atributo multivaluado "motivos" se reemplaza por el booleano agregado_por_médico. | 1NF/3NF: el motivo "por patología" se deduce de R13 ∩ R14 y el motivo "por hallazgos secundarios" se deduce de solicita_hallazgos_secundarios. El agregado manual no se puede deducir (D-12). Conserva CT-02. |
| C11 | Se quitan las relaciones de autoría: da_de_alta, emite, registra_autorización y programa_retiro. | Simplificación para el ORM (D-22). La autoría queda como pendiente propio, relacionado con P-15 y D-21. Los hechos de dominio (V01, V03, O27, V14) no cambian. Efecto: un paciente sin estudios no queda vinculado a ningún médico, lo que afecta el alcance de D-15. |
| C12 | TUTOR se quita del diagrama y queda como pendiente. | Decisión del equipo (D-22). S04 es firme, pero sus atributos, su cuenta y el umbral de edad no están documentados. |

## 1. Entidades

En la columna **Aud.**, ✔ indica que la entidad lleva fecha_creación y fecha_actualización (D-21). Cuáles son las "tablas principales" lo definió el equipo (CT): las transaccionales y los catálogos que se mantienen dentro del sistema. Los catálogos que solo copian datos externos (SÍNTOMA, GEN, VARIANTE, OBRA SOCIAL) y los registros de solo inserción (AVISO, CAMBIO DE ESTADO) no la llevan.

| # | Entidad | Atributos | Aud. | Evidencia |
|---|---|---|---|---|
| 1 | ROL | **id_rol**, nombre | ✔ | D-22. Los valores son los roles S02, S03 y S05–S08; el Tutor (S04) no es un valor de ROL. Administrador general: P-11. |
| 2 | USUARIO | **id_usuario**, nombre, apellido, teléfono, correo, contraseña, debe_cambiar_contraseña, matrícula | ✔ | O43; L331–340, L367; contraseña y cambio obligatorio: L80–82 y S03 I8 (Paciente), CT para el resto de los roles; matrícula: S02 y L331–338 (solo médico). Datos personales del Transportista: CT. Gerente: tensión entre L646–647 y P-09. |
| 3 | ESPECIALIDAD | **id_especialidad**, nombre | ✔ | O42 |
| 4 | PROVINCIA | **id_provincia**, nombre | ✔ | S07; L464–466 |
| 5 | PACIENTE | **id_paciente**, DNI, fecha_nacimiento, resumen_historia_clínica, tipo_sospecha {clínica, familiar} | ✔ | S03, O21; L174–177, L438–441 |
| 6 | SÍNTOMA | **sctid**, término_preferido, publicación | — | O17, D-09, CONTRATO_API. Copia local (CT). |
| 7 | PATOLOGÍA | **id_patología**, nombre | ✔ | D-01, O11, L659–662 |
| 8 | FAMILIAR | **id_familiar**, parentesco, nombre | ✔ | O46, D-11 |
| 9 | FAMILIOGRAMA | **id_familiograma**, archivo_pdf, fecha_generación, desactualizado | ✔ | O22, D-11, CT-01, P-20 |
| 10 | ESTUDIO | **id_estudio**, estado, solicita_hallazgos_secundarios, modalidad_económica {particular, obra social}, resultado {positivo, negativo}, archivo_datos_crudos, fecha_recepción_datos_crudos | ✔ | O01, O37, O38, D-13, E01–E17. Ver C7. |
| 11 | GEN | **id_gen** | — | O05, CA-03, P-22 |
| 12 | VARIANTE | **id_variante**, clasificación | — | O08, O09, V17. Dominio de la clasificación: P-08. |
| 13 | PRESUPUESTO | **id_presupuesto**, importe | ✔ | O24, V03. Moneda: P (zona 14). Máximo de presupuestos por estudio: P-05/P-10. |
| 14 | PAGO | **id_pago**, importe | ✔ | O25, D-16, P-10 |
| 15 | CUPÓN | **id_cupón**, porcentaje_descuento | ✔ | O29, D-19, CT-06/07, P-07 |
| 16 | OBRA SOCIAL | **id_obra_social**, nombre, porcentaje_cobertura | — | S21; P-06 |
| 17 | AUTORIZACIÓN OS | **id_autorización**, resultado {Autorizada, Rechazada} | ✔ | O27, E04, E05 |
| 18 | CENTRO DE EXTRACCIÓN | **id_centro**, ubicación | ✔ | S10; L165. Nombre: P. Dirección: D (L474). |
| 19 | TURNO | **id_turno**, fecha_hora, indicaciones, cancelado, inasistencia | ✔ | O30, O31, D-16, P-10 |
| 20 | MUESTRA | **id_muestra**, volumen_ml, estado_logístico, fecha_recogida, fecha_llegada_central | ✔ | O33, E07–E09, D-18; P-02, P-16, P-17 |
| 21 | ORDEN DEL DÍA | **id_orden**, fecha | ✔ | O34, V10 |
| 22 | SAMPLE SET | **id_sample_set**, sellado, localización, archivo_csv, pdf_autorización_ministerio, fecha_hora_retiro_fedex, url_retiro_fedex | ✔ | O35, O36, O45, E10–E13, V12–V14; P-18, P-24 |
| 23 | INFORME | **id_informe**, archivo_pdf, fecha_publicación | ✔ | O39, V18; zona 20 |
| 24 | REANÁLISIS | **id_reanálisis** | ✔ | V20; P-05, P-14 |
| 25 | AVISO | **id_aviso**, evento, canal, fecha_envío | — | O41. Que se persista es CT. P-12. |
| 26 | CAMBIO DE ESTADO | **id_cambio**, estado, fecha_hora | — | O44, P-15 |

**Atributos sensibles** (L531–534):
- datos clínicos de PACIENTE, FAMILIAR y SÍNTOMA;
- VARIANTE en el estudio, archivo_datos_crudos e INFORME;
- contraseña.

## 2. Relaciones

| # | Relación (nombre en CasER) | A | B | Cada A con B | Cada B con A | Atrib. | Evidencia |
|---|---|---|---|---|---|---|---|
| R1 | tiene asignado | USUARIO | ROL | 1..1 | 0..N | — | D-22. CT: un rol por usuario. Si una persona necesitara varios roles, pasaría a N:M. |
| R2 | declara | USUARIO | ESPECIALIDAD | 0..N | 0..N | — | O42. Solo rol médico (§4). |
| R3 | cubre | USUARIO | PROVINCIA | 0..1 | 1..1 | — | S07; L464. Solo rol transportista (§4). |
| R4 | accede | PACIENTE | USUARIO | 1..1 | 0..1 | — | S03 I8; L80–82 |
| R5 | presentar | PACIENTE | SÍNTOMA | 0..N | 0..N | — | O17; P-01 |
| R6 | se caracteriza | PATOLOGÍA | SÍNTOMA | 1..N | 0..N | tipo {cardinal, secundario} | O11, O18, O19 |
| R7 | diagnóstico presuntivo | PACIENTE | PATOLOGÍA | 1..N | 0..N | — | O20, D-10. El máximo es P-19. |
| R8 | se compone | PACIENTE | FAMILIAR | 0..N | 1..1 | — | O46 |
| R9 | manifiesta | FAMILIAR | SÍNTOMA | 0..N | 0..N | — | O46 |
| R10 | diagnóstico conocido | FAMILIAR | PATOLOGÍA | 0..N | 0..N | — | O46 (CT) |
| R11 | contar con | PACIENTE | FAMILIOGRAMA | 0..1 | 1..1 | — | O22, CT-01 |
| R12 | solicita | USUARIO | ESTUDIO | 0..N | 1..1 | — | S02, R-01. Solo rol médico. |
| R13 | investiga | ESTUDIO | PATOLOGÍA | 1..N | 0..N | — | O01, V02; P-21 |
| R14 | se asocia | PATOLOGÍA | GEN | 1..N | 0..N | — | S12 I1; L635–637. Copia (CT). |
| R15 | incluye | ESTUDIO | GEN | 1..N | 0..N | agregado_por_médico | O01, D-12, D-13, CT-02; ver C10 |
| R16 | corresponde | PACIENTE | ESTUDIO | 0..N | 1..1 | — | O01 |
| R17 | se cotiza | ESTUDIO | PRESUPUESTO | 0..1 | 1..1 | — | O24, V03. El máximo es CT (P-05, P-10). |
| R18 | acumular | ESTUDIO | PAGO | 0..N | 1..1 | — | D-16 |
| R19 | crea | USUARIO | CUPÓN | 0..N | 1..1 | — | D-19. Solo rol gerente. |
| R20 | asigna una cantidad | USUARIO | CUPÓN | 0..N | 0..1 | — | D-19, S08 I6, CT-06. Solo rol médico. |
| R21 | asigna digitalmente | PACIENTE | CUPÓN | 0..N | 0..1 | — | D-19, S02 I7, CT-07 |
| R22 | aplicar | PAGO | CUPÓN | 0..1 | 0..1 | — | V04; P-07 (lado del pago), CT-07 (lado del cupón) |
| R23 | queda asociado | ESTUDIO | OBRA SOCIAL | 0..1 | 0..N | — | CT. Solo para la modalidad obra social. |
| R24 | habilita | ESTUDIO | AUTORIZACIÓN OS | 0..1 | 1..1 | — | O27, E05 I2; P-10 |
| R25 | se reserva | ESTUDIO | TURNO | 0..N | 1..1 | — | O30, V07, V19 |
| R26 | se realiza en | CENTRO | TURNO | 0..N | 1..1 | — | O30 |
| R27 | pertenece | CENTRO | PROVINCIA | 1..1 | 0..N | — | L466 |
| R28 | se obtiene | TURNO | MUESTRA | 0..1 | 1..1 | — | D-18. A través de esta relación, MUESTRA obtiene el estudio y el centro de origen (C9). |
| R29 | traslada | USUARIO | MUESTRA | 0..N | 0..1 | — | D-18. Solo rol transportista. |
| R30 | agrupa | SAMPLE SET | MUESTRA | 1..N | 0..1 | — | O35, CT-04, CT-05 |
| R31 | recibe | USUARIO | ORDEN DEL DÍA | 0..N | 1..1 | — | O34. Solo rol transportista. |
| R32 | recorre | ORDEN DEL DÍA | CENTRO | 1..N | 0..N | posición | O34; L475–479 |
| R33 | toma | USUARIO | ESTUDIO | 0..N | 0..1 | — | V16. Solo rol bioinformático. Posible otro bioinformático en el reanálisis: P-05/P-14. |
| R34 | se registran | ESTUDIO | VARIANTE | 0..N | 0..N | — | V17; L370–371, L508 |
| R35 | se ubica en | GEN | VARIANTE | 0..N | 1..1 | — | V17; L700 |
| R36 | documenta | ESTUDIO | INFORME | 0..1 | 1..1 | — | O39; P-14 |
| R37 | queda vinculado | ESTUDIO | REANÁLISIS | 0..N | 1..1 | — | V20 |
| R38 | se envía | USUARIO | AVISO | 0..N | 1..1 | — | O41 |
| R39 | relacionado | ESTUDIO | AVISO | 0..N | 0..1 | — | CT |
| R40 | conserva | ESTUDIO | CAMBIO DE ESTADO | 0..N | 1..1 | — | O44; P-15 |

## 3. Dominios y reglas de cálculo

**ESTUDIO.estado.** Toma los diez estados de O01/N-01: Creado · Por pagar · Pendiente de autorización · Turno sacado · Listo para retirar · En viaje a la Facility de secuenciación · Siendo procesado en la Facility de secuenciación · Datos crudos recibidos desde la Facility de secuenciación · En análisis de un bioinformático · Informado.
- Pendientes: P-13, P-14, P-03.
- CAMBIO DE ESTADO.estado usa el mismo dominio.

**MUESTRA.estado_logístico.** Toma los valores E07–E09, E13 y E14.

**SAMPLE SET.** Sus dimensiones son independientes (O35):
- la cantidad se deriva;
- sellado;
- localización.

**Valores derivados.** No se almacenan; se calculan:

| Valor | Cálculo | Evidencia |
|---|---|---|
| edad | Fecha actual − PACIENTE.fecha_nacimiento | — |
| pompe_urgente | El estudio investiga Pompe y el paciente tiene menos de 4 meses. | D-08, E19. Momento de evaluación de la edad: P. |
| insuficiente | MUESTRA.volumen_ml < 2 | R-03, E18 |
| completo | El sample set agrupa 10 muestras. | E10/E11 |
| Gen requerido | El gen se asocia (R14) a alguna patología que el estudio investiga (R13). | D-12, CT-02 |
| Gen de hallazgos secundarios | solicita_hallazgos_secundarios = verdadero y el gen pertenece al catálogo de hallazgos secundarios. | D-13. Catálogo: P-22. |
| Estudio y centro de la muestra | Se obtienen del TURNO en que se obtuvo la muestra (R28 → R25 / R26). | — |
| Estado anterior | Se obtiene del CAMBIO DE ESTADO previo. | — |

## 4. Restricciones que el diagrama no expresa

1. **Por rol** (D-22). Las relaciones R2, R12 y R20 solo admiten usuarios con rol médico tratante. Además:
   - R3, R29 y R31: solo transportista;
   - R33: solo bioinformático;
   - R19: solo gerente médico;
   - R4: solo paciente.
   - La matrícula es obligatoria para el médico tratante y no aplica a los demás roles.
   - El médico tratante declara al menos una especialidad (O42, O43; v1.0 R1 1..N).
   - El transportista cubre exactamente una provincia (S07).
   - Un usuario con rol paciente tiene obligatoriamente su PACIENTE (R4).
2. Solo el médico tratante crea un estudio, y cada estudio tiene un único estado a la vez (R-01, O01).
3. El diagnóstico presuntivo requiere el síntoma cardinal o al menos dos síntomas secundarios. P-01.
   - Cada patología tiene exactamente un síntoma cardinal en R6 (O11, O18, S08 I3).
4. No se retira del estudio un gen requerido (D-12, CT-02).
5. Hallazgos secundarios (D-13, CA-04):
   - si se solicitan, se incluye el conjunto completo;
   - si se dejan de solicitar, se conservan los genes requeridos por las patologías (D-13, CA-04);
   - que también se conserven los agregados por el médico es CT (CT-02, D-12).
6. **Modalidad.** R23 y R24 existen solo si la modalidad es obra social. R18 corresponde a la modalidad particular.
7. Sin pago ni autorización favorable no hay turno (R-02).
8. **Turnos:**
   - bloques de 15 minutos, de lunes a viernes de 9 a 18, sin feriados;
   - un mismo centro no puede tener dos turnos en la misma fecha y hora (O30).
9. Con más de 5 inasistencias (es decir, en la sexta), el estudio vuelve a Por pagar. Las cancelaciones no cuentan (D-16, P-10).
10. Una muestra de menos de 2 ml exige un nuevo turno y una nueva muestra, sin un nuevo presupuesto (R-03).
11. **Sample set:**
    - lleva normalmente 10 muestras y no se reabre una vez sellado (R-04);
    - si tiene un estudio Pompe urgente, se envía tal como esté, sin eximirse del pago ni del retiro ordinario de FedEx (D-08).
12. El retiro de FedEx se programa entre las 9 y las 18 (V14).
13. **Cupones** (CT-06, CT-07):
    - una unidad no se asigna a dos destinatarios;
    - no se asignan más unidades de las disponibles.
14. Un cambio en la información familiar desactualiza el familiograma (D-11, CT-01).
15. Una variante registrada en un estudio debe ubicarse en un gen incluido en ese estudio (V17).
16. **Auditoría (D-21):**
    - fecha_creación se asigna al insertar y no cambia;
    - fecha_actualización se renueva en cada modificación.

## 5. Normalización (tercera forma normal)

- **1NF.** No quedan atributos multivaluados ni compuestos. "motivos" se resolvió con C10. Las listas de síntomas, genes, patologías y variantes son relaciones N:M.
- **2NF.** Todas las claves son simples (un identificador por entidad). Las N:M con atributos (R6 tipo, R15 agregado_por_médico, R32 posición) dependen del par completo.
- **3NF.** No hay dependencias transitivas, salvo las excepciones conscientes que se listan después:
  - Los datos personales están solo en USUARIO (C2).
  - La clasificación está en VARIANTE (C8).
  - El estudio de la muestra se obtiene del turno (C9).
  - Los derivados se calculan (§3).
- **Excepciones conscientes:**
  - **ESTUDIO.estado** duplica el último CAMBIO DE ESTADO.estado. Es una desnormalización aceptada para consultar sin recorrer el historial (CT). Se puede eliminar si el equipo lo prefiere.
  - **PRESUPUESTO.importe y PAGO.importe** se guardan como valores históricos. No son derivados, porque el precio y la cobertura pueden cambiar.
  - **MUESTRA.estado_logístico** se puede deducir de fecha_recogida, de fecha_llegada_central y de la localización del SAMPLE SET. Se conserva por la misma razón que ESTUDIO.estado (CT).
  - **Filas de R15 para genes requeridos.** Se pueden deducir de R13 ∩ R14. Se guardan como copia instantánea de los genes analizados, porque R14 es una copia de un dato externo que puede cambiar (CT).

**Observaciones de diseño:**
- **VARIANTE.clasificación** es un catálogo global (O09 I1). Si la Bioinformática API reclasifica una variante, los estudios anteriores pierden la clasificación vigente al momento de su informe. A evaluar como valor histórico en R34 (CT).
- **Catálogo de hallazgos secundarios.** No está modelado; su origen es P-22.
- **AUTORIZACIÓN OS.** Si pasa de Rechazada a Autorizada en el mismo registro, la fecha de la decisión favorable solo queda en fecha_actualización, que cualquier edición posterior sobrescribe. A evaluar (CT).

## 6. Discrepancias y pendientes

- **Discrepancias:** son las mismas de v1.0 §5.
- **Pendientes que afectan el modelo:** los de v1.0 §6, más los siguientes:
  - **Tutor** (C12): atributos, cuenta y umbral de edad.
  - **Autoría** (C11): si se registra el usuario que crea o modifica cada registro. Es un pendiente propio, relacionado con P-15 y D-21.
  - **Alcance de "Estudios de mis pacientes"** (D-15): después de C11, la relación médico–paciente sale solo de R12 + R16.
  - **R1, cantidad de roles por usuario:** la decisión de un único rol es CT y queda a confirmar por el equipo.

## 7. Adaptación a CasER

Proyecto: "Modelo conceptual - Core Exoma v1.1". El proyecto v1.0 se conserva.

- **Nombres de las entidades:** en singular y en minúscula, tal como aparecen en el texto.
- **Nombres de las relaciones:** son los de la columna "Relación" del §2.
- **Atributos de auditoría:** se cargan como atributos comunes en cada entidad marcada en el §1. CasER no tiene herencia de atributos sin jerarquía. En el ORM corresponden a una clase base abstracta (CT).
- **Atributos derivados:** no se dibujan.

## Registro de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-11-01 | Versión inicial ([v1.0](Modelo_Conceptual_Core_v1.0.md)) |
| 1.1 | 2026-11-01 | D-21 (auditoría), D-22 (rol, 3NF, ORM), simplificación y cambios C1–C12. Correcciones de la revisión de calidad, iteración 1. |
