# Guía — Modelo de datos del backend (v1.3 conciliado con el nivel 0)

**Versión 1.0 · 2026-11-07.** Documento técnico del nivel 1, subordinado a `sistema/AGENTS.md` y `sistema/DECISIONES.md`. Surge de la consulta de Fase 0 a `analista-requerimientos` (plan `plans/fases/00-conciliacion.md`).

**Fuente del modelo:** imágenes `sistema/app/modelo_conceptual_-_core_exoma_v1_3_{conceptual,logico,fisico}.jpg`, dibujadas por el equipo. El modelo v1.3 **no figura en el nivel 0**, donde el vigente es v1.1. Antecedente de nivel 0: `Documentación de requerimientos/Productos de especificación de requerimientos/Modelo de datos/Modelo_Conceptual_Core_v1.1.md`.

**Regla:** si el modelo v1.3 contradice el nivel 0, prevalece el nivel 0 (instrucción del usuario, 2026-11-07). Cada ajuste está trazado. Los ajustes técnicos sin respaldo de dominio se marcan **CT** (*Criterio técnico derivado*).

**Estado:** el equipo está armando el modelado básico en la base. Esta guía es el insumo para escribir los models de Django. No se generan migraciones ni tablas hasta que el equipo lo indique.

## 1. Ajustes al modelo v1.3

| # | Elemento v1.3 | Ajuste | Referencia |
|---|---|---|---|
| 1 | `pago.porcentaje_cobertura?` | Se quita: aplica una cobertura parcial no definida. | P-06, R-02, D-25 |
| 2 | `obra_social.porcentaje_cobertura` | Se conserva como dato del catálogo del módulo 6, **sin lógica de cobro**. | D-25, S21 I2, ESC-49 |
| 3 | `pago.origen` | Hay que definir su significado. No representa la cobertura de obra social: una Autorizada se considera pagada (E04) y no genera un Pago. Pago es 0..N por Estudio y nunca se borra. | O25, E04, D-16, P-10 |
| 3b | Registro financiero (O26) | Es Firme registrar la información financiera del Pago particular (O26 I1) y de la cobertura por Obra social (O26 I2, ESC-14 ep. 5–6). El v1.3 cubre el primero con `pago`, pero **no tiene dónde registrar la cobertura de obra social**. La primera conciliación lo dejó sin modelar. **Actualización estructural al pie:** RegistroFinanciero cubre operación/procedencia, manteniendo importes de cobertura pendientes (P-06). | O26, ESC-12 ep. 3–4, ESC-14 ep. 5–6 |
| 4 | `autorización.pdf_decisión_judicial?` | Se quita. El reclamo lo gestiona el Paciente; su canal es P-25. | D-20, O28, V06, ESC-40 |
| 5 | `autorización` única por estudio | 0..N por Estudio (CT), para no perder la historia Rechazada → Autorizada. `resultado` ∈ {Autorizada, Rechazada}. «Pendiente de autorización» es estado del Estudio. | E03–E05, ESC-39 |
| 6 | `cupón` | Cada fila es **una unidad** (D-19); el grupo se deriva por porcentaje. Falta un identificador de la unidad para validarla y marcarla como usada en el módulo 3 (CT); el PDF no define su formato. La vigencia la valida el módulo; las reglas son P-07. | D-19, S15, O29, ESC-30/31/33 |
| 7 | `asigna_una_cantidad`, `asigna_digitalmente` (N:M) | Se reemplazan por FK nulas en cupón: `medico` y `paciente`. Cada unidad tiene 0..1 médico y 0..1 paciente. Asignar no es aplicar. | CT-06, CT-07, ESC-74 |
| 8 | `aplicar` (N:M pago–cupón) | Cada cupón se aplica a lo sumo una vez: UNIQUE sobre el cupón (CT-07). Solo para Pago particular (O29). Que un Pago admita un solo cupón es una **hipótesis** (Modelo v1.1 R22), no una decisión: P-07 no lo trata. | V04, ESC-33, CT-07 |
| 9 | `traslada` (N:M muestra–transportista) | FK `muestra.transportista`, obligatoria al registrar la recogida. El centro de origen se deriva por turno → centro (CT). | D-18, ESC-72 |
| 10 | `muestra.estado_logístico` | El dominio es exactamente O33 (ver §2). «Insuficiente» es una condición derivada de `volumen_ml < 2`. `volumen_ml` es nulo hasta que se carga (P-02). Falta una marca de muestra inutilizable; quién la comunica es P-17. | O33, E07–E09, E13, E14, E18, V19, ESC-50 |
| 11 | Inasistencias | No se persiste un contador: se cuenta `turno.inasistencia`. `cancelado` e `inasistencia` son excluyentes; la cancelación no cuenta. El alcance (paciente o estudio) y el actor son P-10. | D-16, P-10, ESC-69 |
| 12 | Tutor | No se modela la entidad (D-22), pero el modelo no debe impedir asociar un correo de tutor al paciente menor. Umbral de edad: P-29. **2026-12-08 (fase 06, feature 10):** `paciente.correo_tutor` (nulo, no único), obligatorio para el menor de 18 años (criterio provisorio sobre P-29). | S04, D-22, P-29 |
| 13 | `toma`, `queda_asociado`, `relacionado` (N:M) | FK nulas en estudio (`bioinformatico`, `obra_social`) y en aviso (`estudio`). La cardinalidad es 0..1. | Modelo v1.1 R23, R33, R39; V16; O41 |
| 14 | `paciente.id_persona` | Se quita: repite `paciente.usuario → usuario.persona` (dependencia transitiva, 3FN, D-22). | D-22 |
| 15 | `familiar.nombre` | Se usa `persona.nombre` del familiar. DNI y correo admiten nulo para familiares, porque O46 no los pide (CT). La política de privacidad familiar sigue pendiente (zona 25). | O46, Análisis zona 25 |
| 16 | `telefono` (N por persona) | Sin respaldo para varios teléfonos: se guarda un `telefono` en persona. | O43, V01 p. 1 |
| 17 | `cambio_de_estado.fecha_hora` | Se quita: repite `fecha_creacion`. | D-21 |
| 18 | `usuario.matrícula?` y especialidades | Son obligatorias para el Médico tratante, por validación de servicio según el rol. No se exigen al Gerente sin decisión. | O43, ESC-01, ESC-07, P-09 |
| 19 | `se_caracteriza.tipo` | Exactamente un síntoma Cardinal por Patología (restricción). Los demás son Secundarios. | O11, O18, S08 I3 |
| 20 | `se_registran.clasificación` | Texto libre, no lista cerrada: P-08. Restricción: el gen de la variante debe estar incluido en el estudio. | O09, V17, P-08 |
| 21 | `provincia.id_usuario` | Nulo hasta que el Administrativo asigna una Provincia libre en el alta del Transportista (D-33). Un Transportista por provincia (S07). Que un Transportista cubra a lo sumo una provincia (UNIQUE) es CT, no dominio. | S07, D-33 |
| 22 | `orden_del_día` | UNIQUE (transportista, fecha). Solo de lunes a viernes, sin feriados. Los centros deben ser de la provincia del transportista. El orden queda fijo una vez establecido. Quién la arma: P-26. | O34, ESC-19 |
| 23 | Centros de extracción | Alta, mantenimiento y dirección: P-27. | O30, P-27 |
| 24 | Sample set | Estados derivados en dimensiones independientes: cantidad (incompleto/completo), `sellado` y `localización`. Pompe urgente se deriva: paciente menor de 4 meses (E19, D-08). El momento de evaluar la edad está pendiente (Análisis §2.7, zona 10). | O35, E10–E13, E19, D-08, P-18, P-24 |
| 25 | CSV y PDF por estudio | Se derivan por estudio → turno → muestra → sample_set (CT). Que una muestra insuficiente viaje en un lote no está documentado. | ESC-20 ep. 10–11, O36, O45 |
| 26 | Sin modelar | Hallazgos secundarios encontrados (O23, P-31), resultados del reanálisis (P-05, P-14), catálogo versionado de hallazgos secundarios (P-22) e historial de estados de muestra y lote (P-15; representación técnica incorporada en la actualización estructural al pie). | — |
| 27 | Auditoría | Las tablas principales tienen `fecha_creacion` y `fecha_actualizacion`. | D-21 |
| 28 | `rol` | 6 valores: Médico tratante, Paciente, Administrativo, Bioinformático, Transportista y Gerente médico. Ni Tutor ni Administrador general. | D-22, P-11 |

## 2. Estados (etiquetas N-01, LEL v3.2)

**Estudio** (`estudio.estado`, orden de O01):
1. Creado (E01)
2. Por pagar (E02)
3. Pendiente de autorización (E03)
4. Turno sacado (E06)
5. Listo para retirar (E07)
6. En viaje a la Facility de secuenciación (E13)
7. Siendo procesado en la Facility de secuenciación (E14)
8. Datos crudos recibidos desde la Facility de secuenciación (E15)
9. En análisis de un bioinformático (E16)
10. Informado (E17)

Pompe urgente (E19) es una condición, no un estado. Autorizada y Rechazada (E04/E05) son valores de la autorización.

**Bloqueante: P-13.** No hay estado nombrado entre la habilitación económica y el turno. No se implementa esa transición hasta tener una decisión. **Actualización 2026-11-18:** D-28 (decisión del usuario) resuelve P-13 sin estado nuevo: con habilitación vigente la reserva pasa de Por pagar / Pendiente de autorización a Turno sacado.

**Transiciones pendientes:**
- Destino tras una cancelación o una inasistencia ≤ 5 (P-14).
- Estados durante la logística (P-14).
- Reanálisis desde Informado (P-05/P-14).
- Señal de inicio del procesamiento en la Facility (P-03).

**Transiciones con respaldo** (no es una lista exhaustiva: las ordinarias E01→E02/E03, E06→E07, V15, V16 e Informado están en la tabla de O01 del LEL v3.2 y en la consulta de Fase 0):
- Más de 5 inasistencias → Por pagar (D-16).
- Reserva de un nuevo Turno tras una Muestra inutilizable → Turno sacado (ESC-50 ep. 1–2). No hay transición automática al marcar la muestra: el estado intermedio es P-14 y quién comunica la inutilidad es P-17.
- Rechazada mantiene el Estudio en Pendiente de autorización (E03 I2, ESC-39).
- FedEx: el paso a En viaje se obtiene del estado de la URL de retiro (D-24).

**Muestra** (O33):
1. Listo para retirar (aviso del Bot, P-16)
2. En transporte al laboratorio central (recogida del Transportista)
3. Recibida en laboratorio central (llegada; dispara el armado automático, D-18)
4. En viaje a la Facility de secuenciación (retiro de FedEx, D-24)
5. Siendo procesado en la Facility de secuenciación (P-03)

Condición aparte: Muestra insuficiente (E18), cuando el volumen es menor de 2 ml.

**Sample set** (O35):
- Sample set incompleto (E10): se forma automáticamente al registrar la llegada, sin botón (D-18, ESC-44).
- Sample set completo (E11): con 10 muestras.
- CSV → Ministerio → PDF (V13).
- Sample set sellado (E12): actor y señal en P-18.
- En viaje (E13): cuando FedEx confirma.

Pompe urgente: el lote sale tal como esté, con el mismo camino de pago y retiro (D-08). Política entre varios lotes incompletos: P-24. CT-04 y CT-05: una muestra en un solo lote; capacidad controlada ante concurrencia.

## 3. Valores de negocio documentados (Firme)

Tabla de consulta para implementar. Rigen los documentos de nivel 0 citados: ante cualquier diferencia, prevalecen ellos.

| Regla | Valor | Ref. |
|---|---|---|
| Presupuesto | USD 500 hasta 5 genes + USD 30 por gen adicional; precio base no modificable; lo emite el Administrativo | O24, V03, ESC-10/57 |
| Turnos | Bloques de 15 minutos, lunes a viernes de 9 a 18, sin feriados, una persona por turno y centro; solo con pago o Autorizada | O30, V07, ESC-15/61, R-02 |
| Cancelación | Sin penalidad; no cuenta como inasistencia | V08, ESC-41, D-16 |
| Inasistencias | > 5 vuelve a Por pagar (5 no dispara, la 6.ª sí) | D-16, ESC-69 |
| Remuestreo | < 2 ml: nuevo turno y nueva muestra del mismo estudio, sin nuevo cobro | E18, V19, ESC-43, R-03 |
| Lotes | 10 normales; Pompe urgente = paciente menor de 4 meses | R-04, D-08 |
| Retiro de FedEx | Entre las 9 y las 18 | V14, ESC-21 |

Sin valor documentado: costo de hallazgos secundarios (P-04), reanálisis (P-05), moneda y tipo de cambio (zona 14), nuevo importe tras > 5 inasistencias (P-10), fuente de feriados y último bloque horario.

## 4. Distribución por módulo (propuesta, `Estructura_Repositorio_Exoma.md`)

| Módulo | Entidades |
|---|---|
| `usuarios` | Persona, Usuario (`AUTH_USER_MODEL`), Rol, Especialidad |
| `pacientes` | Paciente, Familiar, Familiograma, Síntoma, relaciones presenta/manifiesta/diagnóstico |
| `estudios` | Estudio, Patología, Gen, se_caracteriza, se_asocia, investiga, incluye, CambioDeEstado, Reanálisis |
| `gestion_economica` | Presupuesto, Pago, Cupón, ObraSocial, Autorización |
| `extracciones` | CentroDeExtracción, Provincia, Turno, Muestra |
| `logistica` | OrdenDelDía, recorre, SampleSet |
| `resultados` | Variante, se_registran, Informe |
| `notificaciones` | Aviso |

## 5. Actores sin documentar (no inventarlos)
- Registro de inasistencias: P-10.
- Carga de mililitros: P-02.
- Sellado del lote: P-18.
- Armado de la Orden del día: P-26.
- Mantenimiento de centros y provincias: P-27.
- Configuración de la estrategia del CDSS: P-28.
- Alta de Bioinformáticos y Gerentes, y seguridad del autoregistro administrativo: P-09. El alta de Transportista por Administrativo está resuelta por D-33. **2026-12-08:** D-47 extiende el alta del Administrativo a Gerentes médicos, Bioinformáticos y Directores/as (sin tablas nuevas; criterio provisorio sobre P-09). Los Administrativos los crea el superusuario. Baja y edición: P-69.


## Actualización estructural 2026-11-15 — cierre fase 02
Pedido explícito del usuario de completar fase02. Criterios técnicos derivados:
- Ajuste3b: RegistroFinanciero representa O26 con una única fuente Pago o Autorización, enlaces únicos PROTECT y obra social de cobertura conservada. Estudio/importe particular derivados de fuente; no importe de cobertura ni porcentaje aplicado. No resuelve P-06.
- Ajuste26: se incorpora historia de Muestra y SampleSet. Reemplaza expresamente la limitación técnica previa «solo Estudio». RegistroInmutable impide edición/borrado por instancia; primitivas de dominio registran cada mutación conocida en su transacción. ORM directo/queryset no constituye API de mutación del dominio.
- Muestra.es_insuficiente conserva desconocido para volumen nulo. es_pompe_urgente exige fecha_referencia explícita; no decide el momento operativo (zona10).
- SampleSet.estado_cantidad deriva completo/incompleto sin mezclar sellado ni localización.
- Turno se persiste mediante extracciones.integridad._persistir_turno, validación de calendario inyectado y bloqueo por centro. Es infraestructura interna: fase09 valida habilitación/actor y resuelve la transición P-13. **Corrección 2026-11-18:** la transición la resuelve D-28 (decisión del usuario), no la fase por sí misma.
- No se amplía el catálogo de estados ni se inventan señales de la Facility. Las primitivas de recogida/llegada son internas; la integración con armado automático sigue fase10.

Estas ampliaciones completan los cinco entregables estructurales t-3-2, sin declarar terminados los módulos de negocio. Los pendientes de hallazgos/reanálisis/catálogo versionado subsisten y no se sustituyen por entidades inventadas.

## Nota fase 11 (2026-11-17)

- `Informe`: un solo Informe por Estudio (`UniqueConstraint id_estudio`) y `fecha_publicacion` por defecto `timezone.now`. Corrección o reemisión: zona 20.
- `Variante.nombre` guarda el identificador completo `GEN:c.…` que informa Apigen; unicidad `(nombre, id_gen)`. `SeRegistran.clasificacion` es la clasificación que informa la API (S06 I11); si falta, no se registra (P-35).
- `Estudio.resultado`: choices «Positivo» / «Negativo» (O38; Modelo conceptual v1.1, entidad 10), `estudios.estados.ResultadoEstudio`.
- Pompe urgente a nivel Estudio: `estudios/reglas.py::es_pompe_urgente` (la fecha de evaluación la elige el llamador, zona 10).
- Archivos (datos crudos e informes) bajo `MEDIA_ROOT`, sin servirse públicamente.

## Nota fase 03 (2026-11-17)

`Sintoma` usa `sctid` como clave primaria y `SeCaracteriza` la referencia con `to_field='sctid'`. Eso supone que el catálogo de síntomas del Gerente médico usa SCTID de SNOMED, identidad que P-33 deja abierta (DECISIONES v1.6). Si P-33 se resuelve de otra forma, esta clave cambia.

## Nota fase 10 (2026-11-21)

**Campos nuevos de `logistica.SampleSet`:**

| Migración | Campo | Uso |
|---|---|---|
| `logistica/0003` | `fecha_autorizacion_ministerio` | Autorización del Ministerio recibida |
| `logistica/0003` | `fecha_listo_envio` | Momento en que el lote quedó en condiciones de envío (completo o Pompe urgente, V13/E19). Desde entonces está congelado y no admite Muestras. La edad para Pompe se evalúa en esa fecha (CT, zona 10) |
| `logistica/0003` | `id_retiro_fedex` | Identificador del retiro que devuelve FedEx |
| `logistica/0004` | `retiro_fedex_simulado` | Booleano, default `False`. Conserva la marca `simulado` del stub de FedEx (CT, skill §11) |

**Transiciones de D-24:**
- Muestra: RECIBIDA → EN_VIAJE_FACILITY (`extracciones/integridad.py::_transicionar_muestra`).
- Estudio: LISTO_PARA_RETIRAR → EN_VIAJE (`estudios/services.py::_TRANSICIONES`).
- ~~No se agrega EN_VIAJE → PROCESANDO (P-03).~~ **Actualización 2026-12-08 (D-44, P-03 provisorio):** EN_VIAJE → PROCESANDO (Estudio) y EN_VIAJE_FACILITY → PROCESANDO_FACILITY (Muestra), registrados por el Administrativo. D-46 agrega PROCESANDO → TURNO_SACADO al reservar el turno de remuestreo, y la marca `Muestra.fecha_inutilizable`. D-45 agrega `CentroDeExtraccion.nombre`.

**Reglas y consultas:**
- La URL de estado de FedEx se guarda solo si es https.
- El motivo «Pompe urgente» de un lote ya en condiciones de envío se deriva de `fecha_listo_envio` con menos de 10 Muestras (`logistica/reglas.py`).
- Las etapas de lectura del lote (`queries.FILTROS_ETAPA`) son CT. Derivan de dimensiones independientes (ajuste 24) y no son estados nuevos.

## Nota fase 06, feature 3 (2026-11-30)

Sin migraciones: el Diagnóstico presuntivo usa `estudios.DiagnosticoPresuntivo` (`id_paciente`, `id_patologia`, única por par) y el catálogo `estudios.Patologia`, que ya existen.

- **Escritura:** el alta de Paciente guarda una fila de `DiagnosticoPresuntivo` por Patología elegida, en la misma transacción que Persona, Usuario, Paciente y `Presentar`. Un Paciente existente no se modifica.
- **Sin código del CDSS en `Patologia`:** el modelo físico v1.3 solo tiene `nombre`. El CDSS informa un código (p. ej. `FABRY`) y a veces un nombre; `pacientes.services._patologia_local` lo relaciona con `Patologia.nombre` (sin tildes ni mayúsculas; el código como palabra del nombre; alias `mps1` → «Mucopolisacaridosis I»). Es un criterio técnico derivado, a verificar con los nombres sembrados (D-01) y los códigos reales del CDSS. Agregar una columna de código sería un ajuste al modelo y requiere una decisión del equipo.
- **Familiar:** `TieneUnDiagnosticoConocidoDe` (Información familiar, feature 7) no se toca.

## Nota D-30 (2026-12-02)

- `DiagnosticoPresuntivoGen` (`diagnostico_presuntivo_gen`) relaciona cada `DiagnosticoPresuntivo` con sus Genes obligatorios, únicos por par. Es un criterio técnico para conservar la instantánea registrada en Alta Paciente que exige D-30; no crea una relación clínica nueva entre Paciente y cualquier Gen.
- Alta Estudio lee esa instantánea mediante `prefetch_related("genes__id_gen")`, sin reconsultar Apigen para el conjunto previo. Solo las Patologías nuevas y los adicionales usan Apigen.
- **Sustituido el 2026-12-12 (D-30):** la instantánea queda solo como dato histórico; Alta Paciente no consulta Apigen y Alta Estudio obtiene de Apigen los Genes de todas las Patologías.
- Los símbolos devueltos por Apigen se guardan en `Gen.nombre`; no se inventa un identificador remoto numérico. `_registrar_genes_en_catalogo` sincroniza R14 en `SeAsocia` para conservar los controles existentes de integridad y hallazgos.
- `Paciente.id_medico_alta` (migración `pacientes/0003`) registra quién dio el alta para autorizar la primera precarga clínica. Después, el acceso también lo habilita haber solicitado un Estudio del Paciente. Es CT para D-30/P-43, no una regla general de titularidad ni una solución del padrón.
- Migraciones `estudios/0011_diagnosticopresuntivogen` y `pacientes/0003_paciente_id_medico_alta`. Se aplicaron a la SQLite local para resolver el 500 por esquema desactualizado; no se ejecutaron contra PostgreSQL compartido. Pacientes anteriores a D-30 sin instantánea no se completan por suposición.

## Nota fase 06, feature 4 (2026-12-02)

- **Sin migración.** La carga del catálogo clínico inicial (`cargar_catalogo_clinico`) escribe en `sintoma` y `se_caracteriza`, que ya existen. No cambia el modelo físico v1.3.
- **Ajuste 19 y P-28.** Decisión del usuario del 2026-12-02 (del proyecto, no del PO): a lo sumo un Síntoma Cardinal por Patología, porque el ajuste 19 es más reciente que P-28. Coincide con la restricción de base `se_caracteriza_un_solo_cardinal_por_patologia`, que impide un segundo Cardinal pero no exige que exista uno. «Exactamente uno» lo exigen los servicios (`configurar_sintomas_patologia` y `validar_catalogo_clinico`). La carga inicial acepta una Patología sin Cardinal, con una advertencia: no pasaría `validar_catalogo_clinico`. P-28 sigue abierto.
- **Una Patología habilitada exige Síntomas y Genes.** `validar_catalogo_clinico` pide un Cardinal y al menos un Gen en `se_asocia`. La carga del catálogo no registra Genes: los registra el Alta de Estudio con Apigen (D-30, corrección del 2026-12-12, `_registrar_genes_en_catalogo`).
- **Los nombres sembrados son parte del contrato.** `Patologia.nombre` se relaciona por nombre con el código del CDSS (`pacientes.services._patologia_local`, alias `mps1`) y con el de Apigen (`estudios.services._CODIGOS_APIGEN`). Renombrar una de las cinco Patologías de D-01 rompe ambos mapeos; `estudios/tests_catalogo_clinico.py` lo comprueba con la semilla real. Agregar una columna de código a `Patologia` (migración) lo reemplazaría por una búsqueda exacta y requiere una decisión del equipo.
- **P-33.** Los Síntomas cargados usan el SCTID de SNOMED como clave (`Sintoma.sctid`). Por defecto se confirman en SNOMED y se guardan el término y la publicación que devuelve; la equivalencia con el catálogo del CDSS sigue abierta (GenLab P04).
- Guía de uso y formato del archivo: `docs/guias/catalogo_clinico.md`.

## Nota fase 06, feature 10 (2026-12-08)

- `paciente.correo_tutor`: EmailField de 254, nulo, no único (migración `pacientes/0004_paciente_correo_tutor`). Cumple el ajuste 12.
- Es obligatorio si el Paciente es menor de 18 años en la fecha del alta y se rechaza para el mayor. La regla vive en el servicio (`pacientes/tutor.py`), no en la base, porque depende de la fecha actual.
- No hay entidad Tutor, `Persona` ni Rol (D-22). Dos hermanos pueden compartir el mismo correo.
- `aviso` no cambia: la copia de las credenciales al Tutor no tiene fila propia, porque `aviso.id_usuario` es obligatorio.
- Criterio provisorio del proyecto, no del PO; P-29 sigue abierto. Detalle: `plans/features/pacientes/plan-tutor.md`.
