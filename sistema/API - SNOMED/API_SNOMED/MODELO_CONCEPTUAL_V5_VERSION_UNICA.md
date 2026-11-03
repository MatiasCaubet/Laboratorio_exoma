# Modelo conceptual V5 — versión única

Microservicio de terminología SNOMED CT (Edición Argentina).

**Archivo de CasER:** "API Terminologia SNOMED". Esta versión se guardó en el historial como **"V5 — Versión única (sin versionado)"**. Las versiones V4, v3, v2 y v1 siguen disponibles en el historial.

**Decisión:** en la primera etapa la base contiene **una sola publicación** de SNOMED CT (Snapshot). No se modelan versiones ni historial de cambios de los componentes.

---

## 1. Qué cambia respecto de la V4

| V4 (con versionado) | V5 (versión única) | Motivo |
|---|---|---|
| Entidad **versión** | Eliminada | Hay una sola publicación; no hay nada que seleccionar. |
| 4 entidades de **estado** (concepto, descripción, miembro, relación) | Eliminadas. Sus atributos vuelven a la entidad del componente. | Con una sola publicación, cada componente tiene un único estado. Separar identidad y estado no aporta información. |
| 4 relaciones **historial de …** y 4 **vigencia de …** | Eliminadas | Dependían de los estados y de la versión. |
| **evaluada en** (clasificación ↔ versión), con *fecha de evaluación* y *aplicable* | Eliminada | No hay versiones a las que asociar la clasificación. |
| Clasificación aplicable por versión | **Clasificación vigente = la validada más reciente** del concepto | Es la regla más simple que evita decisiones contradictorias. No necesita un atributo extra. |

**Se mantiene igual:**
- Las relaciones **posee**, **referencia**, **origen**, **destino**, **tipifica** y **califica**, con sus cardinalidades de la V4.
- Los identificadores RF2.
- Los atributos derivados término normalizado y es FSN.
- La clasificación con estados aprobado, rechazado y pendiente.

**Resumen:** de 10 entidades y 15 relaciones se pasa a **5 entidades y 6 relaciones**, con 32 atributos.

---

## 2. Diagrama

```
                (1,1) origen (0,N)
relación   ───── (1,1) destino (0,N) ───── concepto ──(0,N) califica (1,1)── clasificación de síntoma
entre           (1,1) tipifica (0,N)          │
conceptos                                   (0,N)
                                            posee
                                            (1,1)
                                              │
                                         descripción
                                            (0,N)
                                          referencia
                                            (1,1)
                                              │
                                 miembro de refset de idioma
```

---

## 3. Diccionario de datos

**Origen de cada atributo:** RF2 = campo original del archivo; Derivado = calculado a partir de RF2; Dominio = propio del sistema.

### 3.1 concepto

Una idea clínica de SNOMED CT.

| Atributo | Origen | Card. | Descripción |
|---|---|---|---|
| **sctid** (ID) | RF2 `id` | (1,1) | Identificador. Se guarda y expone como texto. |
| fecha efectiva | RF2 `effectiveTime` | (1,1) | Fecha del estado del concepto en la publicación cargada. |
| activo | RF2 `active` | (1,1) | Si está vigente en la publicación. |
| módulo | RF2 `moduleId` | (1,1) | Módulo que lo publicó. |
| estado de definición | RF2 `definitionStatusId` | (1,1) | Primitivo o definido. |

| Relación | Concepto | Otra entidad | Lectura |
|---|---|---|---|
| posee | (0,N) | descripción (1,1) | Un concepto auxiliar puede no tener descripciones guardadas. |
| origen | (0,N) | relación entre conceptos (1,1) | `sourceId` |
| destino | (0,N) | relación entre conceptos (1,1) | `destinationId` |
| tipifica | (0,N) | relación entre conceptos (1,1) | `typeId`, por ejemplo "es un" |
| califica | (0,N) | clasificación de síntoma (1,1) | 0 = nunca propuesto como síntoma |

### 3.2 descripción

Un texto que nombra a un concepto.

| Atributo | Origen | Descripción |
|---|---|---|
| **id descripción** (ID) | RF2 `id` | Identificador. |
| fecha efectiva | RF2 `effectiveTime` | |
| activa | RF2 `active` | |
| módulo | RF2 `moduleId` | |
| código de idioma | RF2 `languageCode` | No decide preferencias (RN08). |
| tipo | RF2 `typeId` | FSN o sinónimo. |
| término | RF2 `term` | El texto. |
| sensibilidad a mayúsculas | RF2 `caseSignificanceId` | |
| término normalizado | **Derivado** | En minúsculas y sin tildes. Se usa en la búsqueda. |
| es FSN | **Derivado** | Se calcula a partir del tipo. |

**Relaciones:** posee, donde la descripción participa (1,1); y referencia, donde participa (0,N).

### 3.3 miembro de refset de idioma

Indica si una descripción es preferida o aceptable en un refset de idioma.

| Atributo | Origen | Descripción |
|---|---|---|
| **uuid** (ID) | RF2 `id` | Es un UUID, no un SCTID. |
| fecha efectiva | RF2 | |
| activo | RF2 | |
| módulo | RF2 | |
| refset | RF2 `refsetId` | Refset de idioma o dialecto. |
| aceptabilidad | RF2 `acceptabilityId` | Preferida o aceptable. |

**Relación:** referencia, donde el miembro participa (1,1). `referencedComponentId` apunta a una descripción, no a un concepto.

### 3.4 relación entre conceptos

| Atributo | Origen |
|---|---|
| **id relación** (ID) | RF2 `id` |
| fecha efectiva, activa, módulo | RF2 |
| grupo de relación | RF2 `relationshipGroup` |
| tipo de característica | RF2 `characteristicTypeId` |
| modificador | RF2 `modifierId` |

**Relaciones:** origen, destino y tipifica con concepto, cada una con participación (1,1). No todas las relaciones son "es un".

### 3.5 clasificación de síntoma

Una decisión del equipo sobre si un concepto se ofrece como síntoma. Es independiente de SNOMED CT.

| Atributo | Origen | Card. | Descripción |
|---|---|---|---|
| **fecha de registro** (ID, junto con concepto) | Dominio | (1,1) | Cuándo se dio de alta la clasificación. |
| estado de habilitación | Dominio | (1,1) | Aprobado, rechazado o pendiente. |
| criterio de selección | Dominio | (1,1) | Regla terminológica o clínica aplicada. |
| fecha de validación | Dominio | **(0,1)** | Vacía mientras la clasificación está pendiente. |

- **Identificador:** fecha de registro + sctid del concepto, a través de *califica*.
- **Clasificación vigente:** la validada (aprobada o rechazada) más reciente del concepto. Un concepto se ofrece solo si es activo y su clasificación vigente está aprobada.

---

## 4. Reglas de negocio V5

| Regla | Texto |
|---|---|
| RN01 | La API solo devuelve conceptos activos cuya clasificación vigente está aprobada. |
| RN02 | El profesional médico confirma la selección. |
| RN03 | La API no realiza diagnósticos. |
| RN04 | Los SCTID se almacenan y exponen como texto. |
| RN05 | La base contiene una única publicación de SNOMED CT; no hay selección de versión. |
| RN06 | Los componentes inactivos se conservan, pero no se ofrecen. |
| RN07 | El término que se muestra es la descripción activa preferida en el refset configurado. La búsqueda usa las descripciones activas preferidas o aceptables. Sin término preferido, el concepto no se ofrece y la importación lo informa. |
| RN08 | El refset es configuración; el código de idioma no decide preferencias. |
| RN09 | La clasificación es una decisión del dominio, independiente de SNOMED CT. |
| RN10 | Pendiente ⇔ sin fecha de validación. |
| RN11 | Las clasificaciones no se eliminan; una vez validadas no se modifican; si cambia el resultado, se registra una nueva. |
| RN12 | La clasificación vigente es la validada más reciente; una pendiente no la cambia. |
| RN13 | La similitud textual o semántica no implica equivalencia clínica. |
| RN14 | Solo se guardan los síntomas curados y los componentes auxiliares necesarios; las relaciones, solo si su origen, destino y tipo están guardados. |
| RN15 | La importación es reproducible, idempotente y transaccional: si falla, los datos en uso no cambian. |

**Reglas de la V4 que se eliminan:** las de versión vigente, selector y ventana de diez años, vigencias, un estado por versión y versiones publicadas inalterables (RN05–RN08, RN14–RN19 y RN21–RN25 de la V4).

---

## 5. Cómo escalar a varias versiones más adelante

El diseño V4 quedó guardado en el historial de CasER y se puede retomar sin rehacer el análisis:

1. Separar cada componente en **identidad** y **estado**. El estado se lleva fecha efectiva, activo, módulo y los atributos mutables según RF2: término, sensibilidad a mayúsculas, estado de definición, aceptabilidad, grupo de relación, tipo de característica y modificador.
2. Agregar **versión** y las cuatro relaciones de **vigencia**.
3. Reemplazar la regla de "clasificación vigente" por **evaluada en**, con los atributos *fecha de evaluación* y *aplicable*.

Como la V5 ya guarda fecha efectiva, activo y módulo, la migración de datos consiste en convertir cada fila actual en el primer estado de su componente y asociarla a una versión inicial.

---

## 6. Modelo lógico y físico V5

Se regeneraron en CasER desde el conceptual V5 y se guardaron en el historial como **"V5 — Conceptual + lógico + físico (versión única)"**.

Al pasar al modelo lógico, CasER avisa de un posible ciclo entre *concepto* y *relación entre conceptos*. No es redundancia: origen, destino y tipifica son tres roles distintos de `sourceId`, `destinationId` y `typeId`.

### 6.1 Tablas (modelo físico en CasER)

```
concepto = (id, sctid, fecha_efectiva, activo, modulo, estado_de_definicion)
descripcion = (id, sctid_descripcion, id_concepto (fk), fecha_efectiva, activa, modulo, codigo_de_idioma,
               tipo, termino, sensibilidad_a_mayusculas, termino_normalizado, es_fsn)
miembro_de_refset_de_idioma = (id, uuid, id_descripcion (fk), fecha_efectiva, activo, modulo, refset, aceptabilidad)
relacion_entre_conceptos = (id, sctid_relacion, id_concepto_origen (fk), id_concepto_destino (fk), id_concepto_tipo (fk),
                            fecha_efectiva, activa, modulo, grupo_de_relacion, tipo_de_caracteristica, modificador)
clasificacion_de_sintoma = (id, id_concepto (fk), fecha_de_registro, estado_de_habilitacion, criterio_de_seleccion,
                            fecha_de_validacion?)
```

**Ajustes sobre lo que generó CasER automáticamente:**
- **Nombres sin tildes**, para PostgreSQL y Django.
- **Identificadores RF2 renombrados:** `sctid_descripcion` y `sctid_relacion`. Así no se confunden con las claves foráneas `id_descripcion` e `id_concepto`.
- **Claves foráneas de la relación:** `id_concepto_2` e `id_concepto_3` pasan a llamarse `id_concepto_destino` e `id_concepto_tipo`, y la FK de origen pasa a `id_concepto_origen`.
- Cada tabla tiene un `id` interno (BIGINT IDENTITY, que en Django es `BigAutoField`). Los identificadores RF2 se conservan con UNIQUE.

### 6.2 Restricciones (script `snomed_v5_postgresql.sql`)

CasER no representa tipos, UNIQUE, CHECK, índices ni triggers, así que se definen en el script.

| Restricción | Implementación |
|---|---|
| SCTID como texto | Dominio `sctid` = `VARCHAR(18)` con el patrón `^[1-9][0-9]{5,17}$` |
| Identificadores RF2 únicos | `UNIQUE` en `sctid`, `sctid_descripcion`, `uuid` y `sctid_relacion` |
| Campos inmutables según RF2 | Trigger `rechazar_cambio_inmutable`. Protege `sctid`, `conceptId`, `languageCode`, `typeId`, `refsetId`, `referencedComponentId`, `sourceId`, `destinationId` y `typeId` de la relación. Las columnas mutables sí se actualizan al cargar una publicación nueva. |
| Derivados | Columnas generadas: `termino_normalizado` (minúsculas y sin tildes, conserva la ñ) y `es_fsn` (a partir de `tipo`). |
| Aceptabilidad válida | `CHECK` sobre preferida (`…548007`) o aceptable (`…549004`) |
| Clasificación | `CHECK` de los tres estados y de "pendiente ⇔ sin fecha de validación". `UNIQUE(id_concepto, fecha_de_registro)`. Índice único parcial `(id_concepto, fecha_de_validacion)`, para que la vigente sea siempre una sola. Trigger: no se borra y una validada no se modifica. |
| Integridad referencial | FK con `ON DELETE RESTRICT`. No se puede borrar un concepto, por ejemplo "es un", si una relación lo usa. |
| Índices | `descripcion(termino_normalizado text_pattern_ops)` para búsquedas exactas y por prefijo. Además, `descripcion(id_concepto)`, `miembro(id_descripcion, refset)` y los índices de origen, destino y tipo. El índice `pg_trgm` queda comentado para la capa 2. |

**Consultas de referencia incluidas en el script:**
- Vista `clasificacion_vigente`.
- Función `sintomas_disponibles(refset)`: SCTID y término preferido.
- Función `advertencias_sintomas(refset)`: síntomas aprobados que no se ofrecen, y el motivo.

### 6.3 Pruebas (`snomed_v5_pruebas.sql`)

Se ejecutaron sobre PostgreSQL 16:
- **Escenario válido:**
  - "Fiébre" se normaliza a "fiebre", y "fiebre" se ofrece con su término preferido.
  - "dolor", sin término preferido, aparece en las advertencias.
  - Una clasificación pendiente nueva no cambia la vigente; un rechazo posterior sí, y se conserva la aprobación anterior.
  - Una publicación nueva actualiza el término mediante upsert, sin duplicar filas.
- **17 casos inválidos:** todos rechazados. Entre ellos: duplicados, SCTID mal formado, FK inexistentes, cambios de campos inmutables, borrado de un concepto en uso y las reglas de la clasificación.

### 6.4 Documentos de la V4

`snomed_v4_postgresql.sql` y `MODELO_DATOS_SNOMED_V4_DEFINITIVO.md` quedan como referencia para cuando se escale a varias versiones. **No corresponden a la V5.**

## 7. Pendientes

- **SCTID del refset de idioma por defecto:** sale del paquete de agosto de 2026.
- **Criterio clínico de curaduría** y responsable de validación.
- **Cambio de publicación sin versionado:** definir cómo se pasa a una publicación nueva. Por ejemplo, un reemplazo completo en una transacción, conservando las clasificaciones porque se vinculan al concepto por su SCTID.
