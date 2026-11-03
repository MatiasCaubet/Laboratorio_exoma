# Texto de especificación del sistema core para CasER

**Versión:** 1.0 · **Fecha:** 2026-11-01 · **Estado:** borrador de trabajo para el modelado conceptual de datos; no es validación del PO.
**Producto asociado:** [Modelo_Conceptual_Core_v1.0.md](Modelo_Conceptual_Core_v1.0.md), con la trazabilidad, las etiquetas de evidencia y los pendientes de cada elemento.

## Fuentes

| Fuente | Uso |
|---|---|
| `Fuentes/Transcripcion_entrevista/Entrevista_Product Owner_roles.txt` (automática WhisperX, sin revisar; no es F3) | Atributos y relaciones mencionados por el PO; se cita por línea (L) en el modelo conceptual |
| `PROD/LEL_Laboratorio_Exoma_Clinico_v3.2.md` | Objetos O01–O47 y estados E01–E19 |
| `PROD/ACLARACIONES_PO_2026-10-21.md`, `DECISIONES.md` | D-01–D-20, CT-xx y pendientes P-xx |
| `PROD/Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md` | Reglas y zonas abiertas |
| `API - SNOMED/API_SNOMED/docs/CONTRATO_API.md` v2.2 | Datos del síntoma que devuelve la API |

No estaban disponibles: la entrevista etiquetada (F3), la destilación, el LEL kernel v2, el artículo EBNF y `download.pdf`. Ninguna fuente del proyecto documenta la notación de CasER.

## Criterios de redacción

- El texto describe solo los **datos que el sistema core conserva**. No describe operaciones físicas, sistemas externos ni procesos tercerizados, salvo la referencia que el core guarda de ellos.
- Incluye solo afirmaciones **Firmes** o **Aclaraciones del proyecto**. Lo que está sin definir se nombra como pendiente, sin inventar valores.
- Lo que el texto agrega por diseño está marcado como *(criterio técnico)*.

---

## Texto para cargar en CasER

> Inicio del texto

El laboratorio central de exoma clínico de La Plata necesita un sistema que registre los estudios de exoma clínico, desde el alta del paciente hasta la publicación del informe individual.

**Usuarios.** Cada usuario del sistema tiene un rol. Del médico tratante, el administrativo, el bioinformático y el paciente se registran nombre, apellido, teléfono y correo electrónico. En el transportista y el gerente médico, esos datos son un criterio técnico; sus datos están pendientes de definición.
- Los roles son médico tratante, paciente, administrativo del laboratorio central, bioinformático, transportista y gerente médico.
- Del médico tratante se registra además la matrícula y una o varias especialidades médicas. Las especialidades salen de un catálogo estandarizado y una misma especialidad corresponde a muchos médicos.
- El transportista está a cargo de una única provincia, y cada provincia tiene un único transportista.

**Pacientes.**
- El médico tratante da de alta al paciente. Del paciente se registra:
  - DNI, nombre, apellido, fecha de nacimiento, teléfono y correo electrónico;
  - un resumen de historia clínica;
  - el tipo de sospecha, que puede ser clínica o familiar.
- El paciente recibe un usuario y una contraseña que debe cambiar en su primer ingreso.
- Un paciente menor de edad puede tener un tutor que actúa en su nombre; los datos clínicos siguen siendo los del paciente.

**Síntomas.**
- El paciente puede presentar síntomas. Cada síntoma es un término normalizado de SNOMED CT.
- Del síntoma se conserva, como criterio técnico, una copia del identificador (sctid), del término preferido y de la publicación.
- Un mismo síntoma puede presentarse en muchos pacientes.
- La cantidad mínima de síntomas en una sospecha familiar asintomática está pendiente.

**Patologías.**
- El sistema trabaja con un catálogo de patologías lisosomales que mantiene el gerente médico: Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD.
- Cada patología se caracteriza por un único síntoma cardinal y por varios síntomas secundarios.
- El sistema autocompleta el diagnóstico presuntivo del paciente, que es obligatorio. Lo hace con la patología sospechada que informa la API de patologías, un servicio externo, a partir de los síntomas.
- El diagnóstico presuntivo no es un diagnóstico definitivo.
- Cuántas patologías puede tener un diagnóstico presuntivo está pendiente.

**Información familiar.**
- El paciente puede tener información familiar formada por familiares.
- De cada familiar se registra el parentesco, el nombre, sus síntomas y, si lo tiene, el diagnóstico conocido de alguna patología del catálogo.
- El paciente puede tener un familiograma: un archivo PDF generado por un módulo externo, con su fecha de generación. Cuando cambia la información familiar, el familiograma deja de estar actualizado. Esto se registra con una marca de desactualizado, que es un criterio técnico.

**Estudios.**
- Solo el médico tratante solicita un estudio, siempre para un paciente. Un paciente puede tener varios estudios y cada estudio corresponde a un solo paciente y a un solo médico solicitante.
- Del estudio se registra:
  - la fecha de alta;
  - el estado actual, que es uno solo a la vez;
  - si solicita o no los hallazgos secundarios;
  - la modalidad económica, que puede ser particular u obra social.
- Los estados del estudio son: Creado, Por pagar, Pendiente de autorización, Turno sacado, Listo para retirar, En viaje a la Facility de secuenciación, Siendo procesado en la Facility de secuenciación, Datos crudos recibidos desde la Facility de secuenciación, En análisis de un bioinformático e Informado.
- Un estudio de Pompe en un paciente menor de 4 meses tiene la condición de Pompe urgente, que se calcula y no reemplaza al estado.

**Genes.**
- Cada estudio se refiere a una o varias patologías sospechadas e incluye uno o varios genes. El identificador de cada gen lo provee la Bioinformática API.
- La relación entre patologías y genes la informa la Bioinformática API: cada patología se asocia a varios genes y un mismo gen puede corresponder a varias patologías. El core guarda solo una copia de esa relación, como criterio técnico.
- Para cada gen incluido en un estudio se registran los motivos de inclusión, como criterio técnico: una patología sospechada, un agregado manual del médico o el conjunto de hallazgos secundarios.
- Mientras alguna patología incluida requiera un gen, ese gen es obligatorio.
- Si se solicitan los hallazgos secundarios, se incorpora el conjunto completo de esos genes, sin elegir genes individuales.

**Presupuesto, pago y cobertura.**
- El administrativo emite el presupuesto del estudio, con su importe y su fecha de emisión.
  - El importe es de 500 USD hasta 5 genes, más 30 USD por cada gen adicional.
  - El estudio recién creado todavía no tiene presupuesto.
  - Está pendiente si el reanálisis o el reingreso a pago generan otro presupuesto.
- **Modalidad particular:** el paciente realiza el pago, que es simulado y se hace en una sola operación. Se registra la fecha y el importe. Un estudio puede acumular varios pagos, porque cuando las inasistencias superan cinco vuelve a requerir pago, y el pago anterior se conserva.
- **Modalidad obra social:** el estudio queda asociado a una obra social; este vínculo es un criterio técnico. De la obra social se conserva el identificador, el nombre y el porcentaje de cobertura que informa un módulo externo. El administrativo registra la autorización de la obra social con resultado Autorizada o Rechazada y su fecha. Una autorización rechazada puede pasar a Autorizada con una nueva decisión favorable.

**Cupones.**
- El gerente médico crea cupones de descuento por unidad, con un porcentaje de descuento, y asigna una cantidad de unidades a un médico tratante.
- El médico asigna cada unidad a un único paciente.
- Un pago puede aplicar una unidad de cupón asignada al paciente. Una misma unidad no se aplica a más de un pago. Si un pago admite más de un cupón está pendiente.
- La vigencia y el uso del cupón los controla un módulo externo.

**Turnos.**
- Con el pago o la autorización, el paciente reserva un turno de extracción en un centro de extracción.
- Cada turno tiene fecha y hora, en bloques de 15 minutos, de lunes a viernes de 9 a 18, para una sola persona. También tiene las indicaciones de la orden de extracción.
- Un estudio puede tener varios turnos a lo largo del tiempo. Del turno se registra si fue cancelado o si hubo inasistencia.

**Centros de extracción.** Son tercerizados y no tienen usuarios en el sistema. De cada centro se registra su ubicación, para mostrarlo en un mapa, y la provincia a la que pertenece.

**Muestras.**
- En el turno se obtiene una muestra del estudio. De ella se registra:
  - el volumen en mililitros;
  - su estado logístico: Listo para retirar, En transporte al laboratorio central, Recibida en laboratorio central, En viaje a la Facility de secuenciación o Siendo procesado en la Facility de secuenciación;
  - la fecha de recogida y la fecha de llegada al laboratorio central.
- Una muestra de menos de 2 ml es insuficiente y requiere una nueva muestra del mismo estudio, sin cobrar otro estudio. Por eso un estudio puede tener varias muestras.

**Transporte.**
- Cada día, el transportista tiene una orden del día con la lista de centros de su provincia en un orden fijo; un centro puede aparecer en muchas órdenes del día.
- El transportista recoge la muestra y registra su llegada al laboratorio central. De cada muestra se conserva qué transportista la trasladó.

**Lotes (sample sets).**
- Al registrarse la llegada, el sistema agrupa las muestras en lotes llamados sample sets, normalmente de 10 muestras.
- Una muestra pertenece a un solo sample set, y un sample set puede reunir muestras de distintos transportistas.
- Del sample set se registra la fecha de creación y si está completo o incompleto. Un sample set sellado ya no se reabre.
- Si incluye un estudio con Pompe urgente, el sample set se envía tal como esté, aunque esté incompleto. Igual se respetan el pago y el retiro ordinario de FedEx.
- También se registra su localización, el CSV con la lista de pacientes que se envía al Ministerio, el PDF de autorización del Ministerio, y la fecha, la hora y la URL del retiro de FedEx que programa el administrativo.

**Análisis y resultados.**
- Para cada estudio se reciben datos crudos de la Facility de secuenciación, con su fecha de recepción.
- Un bioinformático toma el estudio; cada estudio tiene a lo sumo un bioinformático asignado.
- El bioinformático registra en el estudio las variantes genéticas encontradas. Cada variante pertenece a un gen incluido en el estudio y tiene la clasificación que informa la Bioinformática API.
- El estudio registra un resultado positivo o negativo, aun cuando no haya variantes.
- Cada estudio tiene un informe individual en PDF, con su fecha de publicación.

**Reanálisis.** Un estudio puede tener reanálisis posteriores del mismo exoma, sin nueva extracción. Cada reanálisis queda vinculado al estudio original.

**Avisos.** El sistema envía avisos por correo electrónico a los usuarios. Como criterio técnico, de cada aviso se registran el evento, el canal, la fecha de envío, el destinatario y el estudio relacionado.

**Historial de estados.** El sistema conserva el registro temporal de los cambios de estado de cada estudio, con fecha y hora.

**Vínculos entre los datos.** Este párrafo repite vínculos ya descritos más arriba, con un verbo explícito, para que CasER pueda nombrar cada relación.
- Un familiar, si los tiene, manifiesta síntomas.
- Cada estudio concierne a un único paciente.
- Si corresponde, un paciente recibe unidades de cupón asignadas por un médico tratante.
- La autorización de la obra social autoriza el estudio.
- Cada turno se realiza en un centro de extracción.
- Cada muestra proviene de un estudio.
- Cada orden del día está asignada a un transportista.
- Cada orden del día recorre centros de extracción en una posición fija.
- Cada estudio contiene las variantes registradas.
- Cada variante se ubica en un gen.
- El informe documenta el estudio.

> Fin del texto

---

## Elementos que el texto no incluye y por qué

| Elemento | Motivo |
|---|---|
| Consentimiento firmado | No se almacena (R-06). La plantilla se entrega, pero no se persiste como dato del modelo. |
| ADN, Exoma, Proteína, Genoma de referencia, pipeline | Conceptos de dominio o procesos externos (O03, O04, O06, O07) |
| Bandeja de actividades pendientes, Historial de estudios | Vistas derivadas (O47, O40) |
| Registro financiero | Se obtiene de Presupuesto, Pago, Cupón y Autorización (O26). Sus atributos propios están sin definir. |
| Reclamo de obra social | Lo gestiona directamente el Paciente (D-20). Canal y documento pendientes (P-25). |
| Hallazgo secundario encontrado | No está documentado cómo se registra (O23). Solo se modela la solicitud global (D-13). |
| Pérdida de muestras en transporte | Fuera de alcance |
| Datos del Tutor, nombre del Centro, datos del Transportista, número de afiliado | No están documentados. Ver los pendientes del modelo conceptual. |
| Dirección del Centro | Deseable: la usa el módulo de rutas (L474). |
| Datos del Gerente médico | L646–647 dice "con lo mismo, sí" ante "los mismos datos que los médicos", pero el Análisis v1.1 no lo confirma como requisito (P-09). Queda como tensión abierta. |
