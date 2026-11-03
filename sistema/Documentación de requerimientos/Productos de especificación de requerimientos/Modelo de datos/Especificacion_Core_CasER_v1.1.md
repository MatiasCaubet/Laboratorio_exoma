# Texto de especificación del sistema core para CasER

**Versión:** 1.1 · **Fecha:** 2026-11-01 · **Estado:** borrador de trabajo para el modelado conceptual de datos. No es una validación del PO.

**Antecedente:** [v1.0](Especificacion_Core_CasER_v1.0.md), que se conserva sin cambios.

**Producto asociado:** [Modelo_Conceptual_Core_v1.1.md](Modelo_Conceptual_Core_v1.1.md), con la trazabilidad y los pendientes.

## Cambios respecto de v1.0

1. **Roles de usuario (D-22, decisión del equipo).** Los tipos de usuario pasan a ser valores de una entidad **rol** asociada a usuario. Ya no hay una entidad por tipo. Los datos propios del paciente quedan en la entidad **paciente**, vinculada a su cuenta de usuario.
2. **Fechas de auditoría (D-21, cambio de requerimiento del PO, PO-20261101).** Las tablas principales registran fecha de creación y fecha de actualización.
3. **Normalización a tercera forma normal (D-22).**
   - **Atributos derivados.** Se quitan los que se pueden calcular: edad, Pompe urgente, muestra insuficiente y sample set completo. Se documentan como reglas de cálculo.
   - **Fechas duplicadas.** Se quitan las fechas de negocio que coinciden con la fecha de creación: alta del estudio, emisión del presupuesto, fecha del pago, fecha del reanálisis, registro de la autorización y creación del sample set.
   - **Datos crudos.** Pasan a ser atributos del estudio, porque la relación es 1 a 1 (O37).
   - **Clasificación de variantes.** Depende de la variante, no del estudio. Por eso la variante pasa a ser un catálogo y el estudio se relaciona con las variantes encontradas.
   - **Estudio de la muestra.** Se deriva del turno en el que se obtuvo la muestra, así que deja de ser una relación propia.
4. **Nombres de relación.** Cada relación tiene en el texto una palabra o frase propia, que no comparte con otra relación. Ya no hace falta el párrafo agregado de v1.0.

## Fuentes

Son las mismas de v1.0, más D-21 y D-22 de `DECISIONES.md` v1.4.

No estaban disponibles: F3 etiquetada, la destilación, el kernel v2, el artículo EBNF ni `download.pdf`.

## Texto para cargar en CasER

> Inicio del texto

El laboratorio central de exoma clínico de La Plata necesita un sistema que registre los estudios de exoma clínico, desde el alta del paciente hasta la publicación del informe individual. Para auditoría, las tablas principales registran la fecha de creación y la fecha de actualización de cada registro.

**Usuarios y roles.**
- Como criterio técnico, cada usuario del sistema tiene asignado un único rol: médico tratante, paciente, administrativo del laboratorio central, bioinformático, transportista o gerente médico. Las funciones a las que accede cada usuario dependen de su rol.
- Del usuario se registran nombre, apellido, teléfono, correo electrónico y contraseña, y si debe cambiar la contraseña en su primer ingreso.
- El usuario con rol médico tratante registra además su matrícula y declara una o varias especialidades médicas. Cada especialidad sale de un catálogo estandarizado.
- El usuario con rol transportista cubre una única provincia, y cada provincia tiene un único transportista.

**Pacientes.**
- El médico tratante da de alta al paciente. Cada paciente accede al sistema con su propia cuenta de usuario.
- Del paciente se registran el DNI, la fecha de nacimiento, un resumen de historia clínica y el tipo de sospecha, que puede ser clínica o familiar.
- Un paciente menor de edad puede tener un tutor que actúa en su nombre; sus datos están pendientes de definición.

**Síntomas y patologías.**
- El paciente puede presentar síntomas. Cada síntoma es un término normalizado de SNOMED CT. Como criterio técnico, se conserva una copia de su identificador (sctid), de su término preferido y de la publicación.
- La cantidad mínima de síntomas en una sospecha familiar asintomática está pendiente.
- El gerente médico mantiene el catálogo de patologías lisosomales: Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD. Cada patología se caracteriza por un único síntoma cardinal y por varios síntomas secundarios.
- El sistema autocompleta el diagnóstico presuntivo del paciente, que es obligatorio, con la patología sospechada que informa la API de patologías (un servicio externo) a partir de los síntomas.
  - El diagnóstico presuntivo no es un diagnóstico definitivo.
  - Cuántas patologías puede incluir está pendiente.

**Información familiar.**
- La información familiar del paciente se compone de familiares.
- De cada familiar se registran el parentesco y el nombre.
- Un familiar, si los tiene, manifiesta síntomas.
- De un familiar también se puede registrar el diagnóstico conocido de alguna patología del catálogo.
- El paciente puede contar con un familiograma. Es un archivo PDF generado por un módulo externo, del que se registra la fecha de generación.
- Cuando cambia la información familiar, el familiograma deja de estar actualizado. Como criterio técnico, esto se registra con una marca de desactualizado.

**Estudios.**
- Solo un usuario con rol médico tratante solicita un estudio. Un paciente puede tener varios estudios, y cada estudio corresponde a un solo paciente.
- Del estudio se registran:
  - el estado actual, que es uno solo a la vez;
  - si solicita o no los hallazgos secundarios;
  - la modalidad económica, que puede ser particular u obra social;
  - el resultado, positivo o negativo.
- Los estados del estudio son: Creado, Por pagar, Pendiente de autorización, Turno sacado, Listo para retirar, En viaje a la Facility de secuenciación, Siendo procesado en la Facility de secuenciación, Datos crudos recibidos desde la Facility de secuenciación, En análisis de un bioinformático e Informado.
- Un estudio de Pompe en un paciente menor de 4 meses es Pompe urgente. Esa condición se calcula y no reemplaza al estado.
- El sistema conserva el registro temporal de cada cambio de estado del estudio, con el estado y su fecha y hora.

**Genes.**
- Cada estudio investiga una o varias patologías sospechadas e incluye uno o varios genes. El identificador de cada gen lo provee la Bioinformática API.
- La relación entre patologías y genes la informa la Bioinformática API: cada patología se asocia a varios genes, y un mismo gen puede corresponder a varias patologías. El core guarda solo una copia de esa relación, como criterio técnico.
- De cada gen incluido en un estudio se registra si lo agregó el médico. Que un gen sea requerido por una patología, o que forme parte de los hallazgos secundarios, se deduce de las patologías del estudio y de su solicitud de hallazgos secundarios.
- Mientras alguna patología incluida requiera un gen, ese gen es obligatorio.
- Si se solicitan los hallazgos secundarios, se incorpora el conjunto completo de esos genes, sin elegir genes individuales.

**Presupuesto, pago y cobertura.**
- Cada estudio se cotiza en un presupuesto que emite el administrativo, con su importe: 500 USD hasta 5 genes, más 30 USD por cada gen adicional.
  - El estudio recién creado todavía no tiene presupuesto.
  - Está pendiente si el reanálisis o el reingreso a pago generan otro presupuesto.
- **Modalidad particular:** el paciente realiza el pago, que es simulado y se hace en una sola operación, con su importe.
  - Un estudio puede acumular varios pagos, porque cuando las inasistencias superan cinco vuelve a requerir pago.
  - El pago anterior se conserva.
- **Modalidad obra social:**
  - El estudio queda asociado a una obra social; este vínculo es un criterio técnico.
  - De la obra social se conservan el identificador, el nombre y el porcentaje de cobertura que informa un módulo externo.
  - El administrativo registra la autorización de la obra social, con resultado Autorizada o Rechazada. La autorización habilita el estudio cuando es favorable.
  - Una autorización rechazada puede pasar a Autorizada con una nueva decisión favorable.

**Cupones.**
- El gerente médico crea cupones de descuento por unidad, con un porcentaje de descuento, y asigna una cantidad de esas unidades a un médico tratante registrado.
- El médico asigna digitalmente cada unidad a un único paciente.
- Un pago puede aplicar una unidad de cupón asignada al paciente. Una misma unidad no se aplica a más de un pago. Si un pago admite más de un cupón está pendiente.
- La vigencia y el uso del cupón los controla un módulo externo.

**Turnos y muestras.**
- Con el pago o la autorización, para el estudio se reserva un turno de extracción.
- Cada turno se realiza en un centro de extracción y tiene:
  - fecha y hora, en bloques de 15 minutos, de lunes a viernes de 9 a 18, para una sola persona;
  - las indicaciones de la orden de extracción;
  - el registro de si fue cancelado o si hubo inasistencia.
- Los centros de extracción son tercerizados y no tienen usuarios en el sistema. De cada centro se registra su ubicación para mostrarlo en un mapa. Cada centro pertenece a una provincia.
- En un turno se obtiene a lo sumo una muestra. De ella se registran:
  - el volumen en mililitros;
  - el estado logístico: Listo para retirar, En transporte al laboratorio central, Recibida en laboratorio central, En viaje a la Facility de secuenciación o Siendo procesado en la Facility de secuenciación;
  - la fecha de recogida y la fecha de llegada al laboratorio central.
- El estudio de la muestra es el del turno.
- Una muestra de menos de 2 ml es insuficiente y requiere un nuevo turno y una nueva muestra del mismo estudio, sin cobrar otro estudio.

**Transporte y lotes.**
- Cada día, el transportista recibe una orden del día, que recorre los centros de extracción de su provincia en un orden fijo.
- El transportista traslada la muestra y registra su llegada al laboratorio central.
- Al registrarse la llegada, el sistema arma lotes llamados sample sets; cada sample set agrupa normalmente 10 muestras.
  - Una muestra pertenece a un solo sample set, y un sample set puede reunir muestras de distintos transportistas.
  - Un sample set sellado ya no se reabre.
  - Si incluye un estudio con Pompe urgente, se envía tal como esté, aunque esté incompleto. Igual se respetan el pago y el retiro ordinario de FedEx.
- Del sample set se registran:
  - si está sellado;
  - su localización;
  - el CSV con la lista de pacientes que se envía al Ministerio;
  - el PDF de autorización del Ministerio;
  - la fecha, la hora y la URL del retiro de FedEx que programa el administrativo.

**Análisis y resultados.**
- Del estudio se registran los datos crudos que llegan de la Facility de secuenciación y su fecha de recepción.
- Un bioinformático toma el estudio; cada estudio tiene a lo sumo un bioinformático asignado.
- En el estudio se registran las variantes genéticas encontradas. Cada variante se ubica en un gen incluido en el estudio y tiene la clasificación que informa la Bioinformática API.
- El estudio registra un resultado positivo o negativo, aun cuando no haya variantes.
- El informe documenta el estudio. Es un PDF individual, con su fecha de publicación.
- Un estudio puede tener reanálisis posteriores del mismo exoma, sin nueva extracción; cada reanálisis queda vinculado al estudio original.

**Avisos.**
- El sistema envía avisos por correo electrónico.
- Cada aviso se envía a un usuario y puede estar relacionado con un estudio.
- Como criterio técnico, de cada aviso se registran el evento, el canal y la fecha de envío.

> Fin del texto

## Elementos que no incluye el texto

Son los mismos que en v1.0, más estos tres cambios:

| Elemento | Motivo |
|---|---|
| Subtipos de usuario como entidades | Se sustituyen por rol (D-22). |
| Tutor como entidad | No tiene atributos ni cuenta documentados (S04). Queda pendiente y no se modela una entidad sin datos. |
| Autoría de las operaciones: quién emite, registra o programa | No se modela como relación. Es un pendiente propio, relacionado con P-15 y D-21. D-21 solo pide fechas. |
