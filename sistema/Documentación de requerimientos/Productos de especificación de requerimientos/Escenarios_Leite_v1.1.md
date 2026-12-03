# Escenarios del laboratorio de exoma clínico

**Versión 1.1 · 2026-10-21.** Revisión completa del [PDF de 64 escenarios](Escenarios_Leite.pdf), conservado como antecedente sin sobrescribirlo. Mantiene ESC-01–ESC-64 y agrega ESC-65–ESC-74. Los episodios son secuenciales y las alternativas se documentan por separado; condiciones de entrada y pendientes se ubican fuera de los episodios. El actor automatizado se denomina **El sistema**.

Se conserva la estructura observada en el documento existente: Título, Objetivo, Contexto, Actores, Recursos y Episodios, con restricciones. Faltan download.pdf y el artículo metodológico original: esta revisión aplica las correcciones solicitadas, pero **no certifica conformidad metodológica completa con Leite**. No se presenta el PDF de escenarios como fuente metodológica.

Los episodios modificados por las aclaraciones son **Firme** según [PO-20261021](ACLARACIONES_PO_2026-10-21.md). ESC-68 y ESC-74 explicitan **criterios técnicos derivados**. ESC-38 conserva una captura parcial y una decisión **Pendiente**; ESC-48 y ESC-64 son **Deseables**. Las políticas de alta de ESC-07 continúan **Pendientes** (P-09); la secuencia heredada es una propuesta, no una confirmación del PO.

Los escenarios no afectados conservan la especificación anterior y sus límites de evidencia. La tabla de trazabilidad identifica la página de origen y los vínculos LEL. Reglas y pendientes vigentes: [DECISIONES.md](../../DECISIONES.md). Cobertura, sustituciones y criterios: [matriz de cambios](TRAZABILIDAD_CAMBIOS_2026-10-21.md).

## ESC-01 · TÍTULO: Médico tratante se registra en el sistema

OBJETIVO: Médico tratante registra sus datos para disponer de un usuario con su rol

CONTEXTO: Médico tratante todavía no tiene usuario registrado

Restricción: La matrícula declarada se acepta sin consultar un servicio externo de verificación

ACTORES: Médico tratante; El sistema

RECURSOS: Datos de usuario del Médico tratante; catálogo de Especialidades médicas


**EPISODIOS**

1. Médico tratante ingresa su matrícula
2. Médico tratante selecciona sus Especialidades médicas del catálogo estandarizado
3. Médico tratante registra su nombre, apellido, teléfono y correo electrónico
4. El sistema registra los datos del Médico tratante

Trazabilidad: PDF anterior p. 2. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-02 · TÍTULO: Administrativo del laboratorio central se registra en el sistema

OBJETIVO: Administrativo del laboratorio central registra su información para operar en el sistema

CONTEXTO:  Administrativo del laboratorio central no dispone de un usuario registrado

ACTORES: Administrativo del laboratorio central; El sistema

RECURSOS: Datos de usuario del Administrativo del laboratorio central.


**EPISODIOS**

1. Administrativo del laboratorio central ingresa sus datos.
2. El sistema registra los datos del Administrativo del laboratorio central

Trazabilidad: PDF anterior p. 2. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-03 · TÍTULO: Médico tratante da de alta Paciente con información familiar y Síntoma cardinal

OBJETIVO: Registrar al Paciente con Patología sospechada autocompletada y validación clínica documentada.

CONTEXTO: Paciente aún no registrado. Médico tratante dispone de los datos obligatorios. La API informa una Patología sospechada para los Síntomas registrados y se cumple Síntoma cardinal. Paciente proporciona información familiar.

Restricción: El Familiograma es opcional. Su obtención se desarrolla en ESC-04.

Restricción: No se exige ingresar manualmente la Patología. El resultado es presuntivo, no diagnóstico definitivo.

Restricción: Cero o varias coincidencias, confirmación o descarte: P-19. Caso familiar asintomático: ESC-38; P-01.

ACTORES: Médico tratante; Paciente; SNOMED; API de patologías a partir de síntomas; El sistema

RECURSOS: Datos personales; Resumen de historia clínica; Síntomas; Patología sospechada; Diagnóstico presuntivo; Tipo de sospecha; Información familiar


**EPISODIOS**

1. Médico tratante registra el DNI, nombre, apellido, fecha de nacimiento, teléfono y correo electrónico del Paciente.
2. Médico tratante registra el resumen de historia clínica del Paciente.
3. Médico tratante consulta los Síntomas estandarizados provistos por SNOMED.
4. Médico tratante registra los Síntomas del Paciente.
5. El sistema consulta la API de patologías a partir de los Síntomas registrados.
6. API de patologías a partir de síntomas devuelve la Patología sospechada.
7. El sistema autocompleta el Diagnóstico presuntivo con la Patología sospechada recibida.
8. Médico tratante registra el Tipo de sospecha del Paciente.
9. Médico tratante registra la Información familiar del Paciente.
10. El sistema valida la completitud de los datos obligatorios.
11. El sistema verifica la presencia de Síntoma cardinal para la Patología sospechada.
12. El sistema registra al Paciente.
13. El sistema envía las credenciales iniciales al correo electrónico del Paciente.

Trazabilidad: PDF anterior p. 2. D-10; PO-20261021 §1; LEL S02.I12, O17, O20, S22.I1–I2 y V01; las referencias históricas F3 de esos símbolos no acreditan la aclaración posterior.

## ESC-04 · TÍTULO: Médico tratante obtiene Familiograma inicial

OBJETIVO: Generar la representación de la Información familiar del Paciente.

CONTEXTO: Se dispone de Información familiar y se solicita su representación inicial.

Restricción: La modificación posterior y la actualización son ESC-65 y ESC-66. El archivo por sí solo no acredita actualidad.

ACTORES: Médico tratante; Módulo de familiograma; El sistema

RECURSOS: Paciente; Información familiar con parentesco, nombre, Síntomas y diagnóstico conocido; Familiograma PDF


**EPISODIOS**

1. Médico tratante registra los datos de los familiares disponibles.
2. El sistema envía la Información familiar al Módulo de familiograma.
3. Módulo de familiograma genera el Familiograma PDF.
4. Módulo de familiograma devuelve el Familiograma a El sistema.
5. El sistema asocia el Familiograma al Paciente.

Trazabilidad: PDF anterior p. 3. D-11; PO-20261021 §2; LEL S14.I1–I3, O22 y O46.

## ESC-05 · TÍTULO: Paciente accede por primera vez al sistema

OBJETIVO: Paciente activa el acceso a su perfil mediante el cambio de contraseña inicial

CONTEXTO:  Médico tratante ya dio de alta al Paciente y El sistema envió sus credenciales iniciales

ACTORES: Paciente; El sistema

RECURSOS: Correo electrónico con las credenciales iniciales; Contraseña inicial.


**EPISODIOS**

1. Paciente recibe las credenciales iniciales por correo electrónico
2. Paciente accede a la plataforma con sus credenciales
3. El sistema solicita al Paciente el cambio de contraseña inicial
4. Paciente cambia la contraseña inicial
5. El sistema permite al Paciente acceder a su perfil con la nueva contraseña

Trazabilidad: PDF anterior p. 3. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-06 · TÍTULO: Médico tratante da de alta Estudio sin Genes adicionales y sin Hallazgos secundarios

OBJETIVO: Registrar un Estudio con todos los Genes requeridos y las opciones solicitadas.

CONTEXTO: Paciente registrado. Las Patologías sospechadas fueron obtenidas mediante la API a partir de Síntomas. El pedido excluye Genes adicionales y excluye análisis de Hallazgos secundarios.

Restricción: Solo Médico tratante da de alta el Estudio. Un Gen compartido permanece requerido mientras alguna Patología incluida lo requiera.

Restricción: El análisis de Hallazgos secundarios es una opción completa y no equivale a hallazgos encontrados.

Restricción: Retiro de Patologías: P-21. Catálogo de Hallazgos secundarios y costo: P-22 y P-04. Integridad del guardado en backend: CT-02; alternativa ESC-68.

ACTORES: Médico tratante; Bioinformática API; El sistema

RECURSOS: Paciente; Estudio; Patologías sospechadas; Genes obligatorios; Genes adicionales; solicitud global de Hallazgos secundarios


**EPISODIOS**

1. Médico tratante selecciona al Paciente.
2. El sistema incorpora al Estudio las Patologías sospechadas informadas por la API a partir de los Síntomas.
3. El sistema consulta a Bioinformática API los Genes de todas las Patologías incluidas.
4. Bioinformática API devuelve los Genes asociados a las Patologías incluidas.
5. El sistema incorpora todos los Genes obligatorios por Patología.
6. El sistema impide desmarcar los Genes requeridos por las Patologías incluidas.
7. El sistema comprueba la presencia de todos los Genes obligatorios.
8. El sistema registra el Estudio de exoma clínico.
9. El sistema actualiza el Estudio a Creado.

Trazabilidad: PDF anterior p. 3. D-10, D-12 y D-13; PO-20261021 §§1, 3 y 4; LEL V02 pasos 1–9, S01/O01/O05/O11 y O23; S12.I1–I2.

## ESC-07 · TÍTULO: Gerente médico se da de alta en el sistema

OBJETIVO: Gerente médico crea una cuenta para utilizar el sistema

CONTEXTO:  Gerente médico no se encuentra registrado en el sistema

Restricción: Gerente médico debe registrarse con los mismos datos que un Médico tratante

ACTORES: Gerente médico; El sistema

RECURSOS: Datos de usuario del Gerente médico; catálogo de Especialidades médicas


**EPISODIOS**

1. Gerente médico ingresa su matrícula
2. Gerente médico selecciona sus Especialidades médicas del catálogo estandarizado
3. Gerente médico registra su nombre, apellido, teléfono y correo electrónico
4. El sistema registra los datos del Gerente médico

Trazabilidad: PDF anterior p. 4. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-08 · TÍTULO: Gerente médico da de alta Patología lisosomal

OBJETIVO: Gerente médico incorpora una Patología lisosomal y define sus Síntomas para la validación del Diagnóstico presuntivo

CONTEXTO:  Gerente médico administra las Patologías lisosomales atendidas

ACTORES: Gerente médico; El sistema

RECURSOS: Patología lisosomal; Síntoma cardinal; Síntomas secundarios.


**EPISODIOS**

1. Gerente médico registra la Patología lisosomal
2. Gerente médico define el Síntoma cardinal de la Patología lisosomal
3. Gerente médico define los Síntomas secundarios de la Patología lisosomal
4. El sistema registra la Patología lisosomal y los Síntomas asociados

Trazabilidad: PDF anterior p. 4. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-09 · TÍTULO: Gerente médico modifica el Síntoma cardinal de una Patología lisosomal

OBJETIVO: Gerente médico actualiza el Síntoma cardinal de una Patología lisosomal

CONTEXTO:  La Patología lisosomal ya está registrada

ACTORES: Gerente médico; El sistema

RECURSOS: Patología lisosomal; Síntoma cardinal.


**EPISODIOS**

1. Gerente médico selecciona la Patología lisosomal
2. Gerente médico modifica el Síntoma cardinal de la Patología lisosomal
3. El sistema registra la actualización de la Patología lisosomal

Trazabilidad: PDF anterior p. 4. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-10 · TÍTULO: Administrativo emite Presupuesto de hasta cinco Genes

OBJETIVO: Administrativo del laboratorio central establece el importe del Estudio de exoma clínico para su consulta por el Paciente

CONTEXTO: En el Laboratorio central El Estudio de exoma clínico fue dado de alta y está Creado. No se solicitaron Hallazgos secundarios. El Estudio comprende hasta cinco Genes

Restricción: El precio es de USD 500 para hasta cinco Genes y USD 30 por cada Gen adicional

Restricción: El precio base no es modificable

ACTORES: Administrativo del laboratorio central; El sistema

RECURSOS: Estudio de exoma clínico; Genes solicitados; Presupuesto.


**EPISODIOS**

1. Administrativo del laboratorio central consulta el Estudio de exoma clínico
2. Administrativo del laboratorio central identifica la cantidad de Genes solicitados
3. Administrativo del laboratorio central calcula el Presupuesto de USD 500
4. Administrativo del laboratorio central emite el Presupuesto
5. El sistema presenta el Presupuesto al Paciente

Trazabilidad: PDF anterior p. 4. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-11 · TÍTULO: Paciente consulta Presupuesto y elige Pago particular

OBJETIVO: Paciente consulta el Presupuesto y establece la modalidad particular

CONTEXTO:  Administrativo del laboratorio central ya emitió el Presupuesto del Estudio de exoma clínico. Paciente opta por Pago particular

ACTORES: Paciente; El sistema

RECURSOS: Presupuesto; Estudio de exoma clínico.


**EPISODIOS**

1. Paciente selecciona el Estudio de exoma clínico
2. El sistema muestra el Presupuesto asociado
3. Paciente consulta el importe del Presupuesto
4. Paciente elige la modalidad de Pago particular
5. El sistema actualiza el Estudio de exoma clínico a Por pagar

Trazabilidad: PDF anterior p. 5. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-12 · TÍTULO: Paciente paga Estudio de manera particular sin Cupón

OBJETIVO: Paciente paga el importe particular sin descuento de Cupón

CONTEXTO:  Estudio de exoma clínico dispone de Presupuesto y está en estado Por pagar. Paciente realiza el Pago sin Cupón

Restricción: El Pago particular se simula; no se implementa una pasarela real de pagos

Restricción: El Pago se realiza en una única operación

ACTORES: Paciente; El sistema

RECURSOS: Presupuesto; Pago; Registro financiero; Estudio de exoma clínico.


**EPISODIOS**

1. Paciente consulta el Presupuesto del Estudio de exoma clínico
2. Paciente confirma el Pago particular (simulado en una única operación)
3. El sistema registra el Pago particular en el Registro financiero
4. El sistema conserva los datos financieros del Pago para la gestión gerencial futura
5. El sistema habilita la reserva del Turno de extracción

Trazabilidad: PDF anterior p. 5. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-13 · TÍTULO: Paciente consulta Presupuesto y elige Obra social

OBJETIVO: Paciente consulta el Presupuesto y establece la modalidad de Obra social

CONTEXTO:  Administrativo del laboratorio central ya emitió el Presupuesto del Estudio de exoma clínico Paciente opta por cobertura de Obra social

ACTORES: Paciente; El sistema

RECURSOS: Presupuesto; Estudio de exoma clínico.


**EPISODIOS**

1. Paciente selecciona el Estudio de exoma clínico
2. El sistema muestra el Presupuesto asociado
3. Paciente consulta el importe del Presupuesto
4. Paciente elige la cobertura de Obra social
5. El sistema actualiza el Estudio de exoma clínico a Pendiente de autorización

Trazabilidad: PDF anterior p. 6. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-14 · TÍTULO: Administrativo del laboratorio central gestiona Autorización de obra social

OBJETIVO: Administrativo del laboratorio central obtiene y registra una Autorización de obra social favorable para el Estudio de exoma clínico

CONTEXTO: El Paciente creó la solicitud de cobertura de obra social (obra social + número de afiliado, referencia_externa = id del Estudio) y el Estudio de exoma clínico está Pendiente de autorización. El Administrativo registra la decisión Autorizada tras la solicitud del Paciente.

Restricción: Una Autorización de obra social Autorizada se considera autorizada y pagada.

Restricción: El Administrativo no puede registrar una Autorizada si el Estudio ya tiene un Pago registrado (exclusividad Pago XOR Autorizada, D-35).

Restricción: El rechazo de la cobertura lleva motivo (D-25).

ACTORES: Paciente; Administrativo del laboratorio central; Obra social; El sistema

RECURSOS: Estudio de exoma clínico; Solicitud de obra social; Autorización de obra social; Registro financiero.


**EPISODIOS**

1. Paciente crea la solicitud de cobertura de obra social (obra social + número de afiliado, referencia_externa = id del Estudio; se guardan id y URLs de simulación; el PDF no es parte de la solicitud inicial) (D-31)
2. Obra social comunica la decisión Autorizada a través de la URL de simulación de la solicitud
3. Administrativo del laboratorio central registra la decisión Autorizada tras la solicitud del Paciente
4. El sistema registra la Autorización de obra social del Estudio de exoma clínico
5. El sistema registra la información financiera correspondiente (cobertura)
6. El sistema conserva los datos financieros de la cobertura para la gestión gerencial futura
7. El sistema habilita la reserva del Turno de extracción
8. El sistema notifica al Paciente la Autorización de obra social favorable

Trazabilidad: PDF anterior p. 6. D-25, D-31, D-35. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados.

## ESC-15 · TÍTULO: Paciente saca Turno de extracción

OBJETIVO: Paciente reserva un Turno de extracción en un Centro de extracción para obtener la Muestra de su Estudio de exoma clínico

CONTEXTO:  El Estudio de exoma clínico está pagado o posee Autorización de obra social Autorizada

Restricción: Los Turnos de extracción duran 15 minutos y admiten a una persona por turno en cada Centro de extracción

Restricción: Los horarios son de lunes a viernes de 9 a 18, sin feriados

Restricción: No se puede reservar el Turno de extracción sin Pago o Autorización de obra social Autorizada

ACTORES: Paciente; El sistema

RECURSOS: Estudio de exoma clínico; Mapa de Centros de extracción; Turno de extracción; Orden de extracción; Consentimiento informado.


**EPISODIOS**

1. Paciente consulta el mapa de Centros de extracción
2. Paciente selecciona un Centro de extracción
3. El sistema presenta los Turnos de extracción disponibles del Centro de extracción
4. Paciente selecciona un Turno de extracción disponible
5. El sistema registra el Turno de extracción
6. El sistema actualiza el estado del Estudio de exoma clínico a Turno sacado
7. El sistema genera la Orden de extracción
8. El sistema pone a disposición el Consentimiento informado

Trazabilidad: PDF anterior p. 7. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-16 · TÍTULO: Paciente descarga documentación del Turno de extracción

OBJETIVO: Paciente obtiene la Orden de extracción y el Consentimiento informado correspondientes a su Turno de extracción

CONTEXTO:  El Paciente ya reservó el Turno de extracción

Restricción: La Orden de extracción indica que no es necesaria preparación especial

Restricción: El Consentimiento informado debe imprimirse, completarse y firmarse en papel; no se almacena escaneado en El sistema

ACTORES: Paciente; El sistema

RECURSOS: Orden de extracción; Consentimiento informado; Turno de extracción.


**EPISODIOS**

1. Paciente solicita la documentación de su Turno de extracción
2. El sistema muestra la Orden de extracción con fecha, hora y las indicaciones para la Muestra
3. Paciente descarga la Orden de extracción
4. El sistema muestra el Consentimiento informado correspondiente
5. Paciente descarga el Consentimiento informado

Trazabilidad: PDF anterior p. 7. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-17 · TÍTULO: El sistema conserva el volumen registrado de la Muestra

OBJETIVO: Conservar la cantidad de mililitros del tubo sin atribuir su carga a un rol no confirmado.

CONTEXTO: Centro de extracción obtuvo la Muestra. Se dispone del volumen registrado; el actor y el canal de suministro están pendientes.

Restricción: P-02: no se confirma acceso del personal del centro al core. Extracción externa conservada en LEL S10 y V09. Menos de 2 ml deriva a ESC-43.

ACTORES: El sistema

RECURSOS: Muestra; volumen en mililitros


**EPISODIOS**

1. El sistema conserva la cantidad de mililitros registrada de la Muestra.

Trazabilidad: PDF anterior p. 8. LEL V09 paso 2 y O33; P-02. Corrección de contradicción previa, no nueva decisión del PO.

## ESC-18 · TÍTULO: Personal de centro de extracción comunica Muestra lista para retirar

OBJETIVO: Personal de centro de extracción informa que la Muestra está disponible para el Transportista

CONTEXTO: Existe una Muestra registrada y válida

ACTORES: Personal de centro de extracción; Bot de mensajería del laboratorio; El sistema

RECURSOS: Muestra; Aviso de extracción; Estudio de exoma clínico.


**EPISODIOS**

1. Personal de centro de extracción comunica automáticamente la disponibilidad de la Muestra mediante el Bot de mensajería del laboratorio
2. Bot de mensajería del laboratorio recibe el Aviso de extracción
3. Bot de mensajería del laboratorio transmite automáticamente el aviso de disponibilidad a El sistema
4. El sistema actualiza el Estudio de exoma clínico a Listo para retirar
5. El sistema actualiza la Muestra a Listo para retirar

Trazabilidad: PDF anterior p. 8. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-19 · TÍTULO: Transportista consulta Orden del día y recoge Muestras

OBJETIVO: Transportista retira las Muestras indicadas en su Orden del día para trasladarlas al Laboratorio central

CONTEXTO: Durante el recorrido provincial La Orden del día ya está disponible según LEL O34 y V10 y hay Muestras Listas para retirar en los Centros indicados

Restricción: El Transportista no altera el orden fijado de la Orden del día

Restricción: Existe un Transportista por provincia

Restricción: La Orden del día no puede ser modificada por el Transportista una vez fijada

Restricción: La Orden del día se emite de lunes a viernes; no se emite en feriados

ACTORES: Transportista; Centro de extracción; El sistema

RECURSOS: Orden del día; Muestras; Centro de extracción.


**EPISODIOS**

1. Transportista consulta la Orden del día
2. El sistema presenta los Centros de extracción en el orden establecido
3. Transportista sigue el orden de los Centros de extracción indicado en la Orden del día
4. Transportista recoge las Muestras disponibles en un Centro de extracción
5. Transportista registra la recogida de las Muestras
6. El sistema actualiza las Muestras a En transporte al laboratorio central
7. Transportista continúa el recorrido establecido para los restantes Centros de extracción

Trazabilidad: PDF anterior p. 8. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-20 · TÍTULO: Transportista registra llegada de Muestras que completan un Sample set

OBJETIVO: Transportista registra la entrega de Muestras y obtiene su incorporación a un lote completo con autorización de envío

CONTEXTO: En el Laboratorio central de La Plata Transportista llega con Muestras En transporte al laboratorio central Las Muestras entregadas y las disponibles permiten completar diez en un Sample set no sellado

Restricción: El lote normal se completa con diez Muestras

Restricción: La autorización del Ministerio precede al envío

Restricción: La llegada registrada dispara el armado sin acción del Administrativo. Se admiten distintos Transportistas y se conserva el origen de cada Muestra. Política entre lotes incompletos: P-24. Integridad de asignación y capacidad: CT-04 y CT-05.

ACTORES: Transportista; Ministerio de Salud; El sistema

RECURSOS: Muestras; Laboratorio central; Sample set; Estudios de exoma clínico incluidos; CSV del Sample set; Autorización del Ministerio en PDF.


**EPISODIOS**

1. Transportista registra la llegada de todas las Muestras transportadas
2. El sistema actualiza el estado de las Muestras a Recibida en laboratorio central
3. El sistema forma o completa automáticamente un Sample set de diez con Muestras recibidas y disponibles
4. El sistema registra el estado Sample set completo
5. El sistema genera el CSV con los Pacientes correspondientes al Sample set
6. El sistema envía el CSV al Ministerio de Salud
7. Ministerio de Salud recibe el CSV del Sample set
8. Ministerio de Salud devuelve la Autorización del Ministerio en PDF
9. El sistema asocia la Autorización del Ministerio al Sample set
10. El sistema asocia la Autorización del Ministerio a los Estudios de exoma clínico incluidos
11. El sistema asocia el CSV del Sample set a los Estudios de exoma clínico incluidos

Trazabilidad: PDF anterior p. 9. D-18; PO-20261021 §9; LEL V11–V13, O33 y O35; Pompe urgente conserva D-08 y E19.

## ESC-21 · TÍTULO: Administrativo del laboratorio central programa retiro de FedEx

OBJETIVO: Administrativo del laboratorio central coordina el retiro de un Sample set sellado para su envío a la Facility de secuenciación

CONTEXTO: En el Laboratorio central Sample set cuenta con Autorización del Ministerio y fue sellado

Restricción: Cada Sample set constituye un paquete de envío independiente

ACTORES: Administrativo del laboratorio central; FedEx

RECURSOS: Sample set; Autorización del Ministerio; Fecha de retiro; Hora de retiro; URL del Sample set


**EPISODIOS**

1. Administrativo del laboratorio central selecciona el Sample set preparado para envío
2. Administrativo del laboratorio central indica la fecha de retiro a FedEx
3. Administrativo del laboratorio central indica una hora de retiro entre las 9 y las 18
4. Administrativo del laboratorio central entrega a FedEx la URL correspondiente al Sample set
5. FedEx registra la programación de retiro del Sample set

Trazabilidad: PDF anterior p. 9. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-22 · TÍTULO: FedEx retira Sample set

OBJETIVO: FedEx retira el Sample set y El sistema registra el comienzo de su viaje hacia la Facility de secuenciación

CONTEXTO: En el Laboratorio central, durante la fecha y hora acordadas con FedEx Sample set está sellado

Restricción: El retiro se efectúa en el horario programado; Pompe urgente no omite esta espera

ACTORES: FedEx; El sistema

RECURSOS: Sample set; Muestras; Estudios de exoma clínico incluidos; URL de retiro.


**EPISODIOS**

1. FedEx impacta la URL acordada para el Sample set
2. El sistema recibe el evento de retiro del Sample set
3. El sistema actualiza el Sample set a En viaje a la Facility de secuenciación
4. El sistema actualiza las Muestras del Sample set a En viaje a la Facility de secuenciación
5. El sistema actualiza los Estudios de exoma clínico incluidos a En viaje a la Facility de secuenciación

Trazabilidad: PDF anterior p. 10. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-23 · TÍTULO: Facility de secuenciación recibe y procesa Muestras

OBJETIVO: Representar la recepción y procesamiento externos sin inventar una notificación al core.

CONTEXTO: FedEx transportó el Sample set. El dominio atraviesa viaje y procesamiento externo; la señal observable por El sistema está pendiente.

Restricción: La señal que permitiría registrar recepción o inicio de procesamiento en El sistema no está definida (P-03).

Restricción: Se distingue En viaje a la Facility de secuenciación de Siendo procesado en la Facility de secuenciación. No se crea un estado único Facility de secuenciación.

Restricción: La recepción de Datos crudos corresponde a ESC-24; la toma por Bioinformático a ESC-25.

ACTORES: Facility de secuenciación

RECURSOS: Sample set; Muestras; Datos crudos


**EPISODIOS**

1. Facility de secuenciación recibe las Muestras del Sample set.
2. Facility de secuenciación procesa las Muestras del Sample set.

Trazabilidad: PDF anterior p. 10. D-02, D-14 y normalización N-01; PO-20261021 §5; LEL S18.I1–I2, E13 y E14. Se retiran los dos episodios históricos que inventaban notificación y estado En Corea.

## ESC-24 · TÍTULO: Facility de secuenciación entrega Datos crudos del Estudio al laboratorio central

OBJETIVO: Facility de secuenciación entrega los Datos crudos individuales para su asociación al Estudio y disponibilidad para Bioinformática

CONTEXTO: En el Laboratorio central Facility de secuenciación procesó las Muestras del Estudio de exoma clínico y devuelve sus Datos crudos

Restricción: Los Datos crudos pueden simularse como texto con bases A, C, T y G

Restricción: La recepción de Datos crudos no implica que un Bioinformático haya tomado el Estudio de exoma clínico

ACTORES: Facility de secuenciación; El sistema

RECURSOS: Datos crudos; Estudio de exoma clínico; Aviso.


**EPISODIOS**

1. Facility de secuenciación entrega los Datos crudos individuales del Estudio de exoma clínico
2. El sistema recibe los Datos crudos correspondientes
3. El sistema asocia los Datos crudos al Estudio de exoma clínico
4. El sistema actualiza el Estudio de exoma clínico a Datos crudos recibidos desde la Facility de secuenciación
5. El sistema envía un Aviso a todos los Bioinformáticos

Trazabilidad: PDF anterior p. 10. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-25 · TÍTULO: Bioinformático toma Estudio de exoma clínico para análisis

OBJETIVO: Bioinformático toma un Estudio de exoma clínico con Datos crudos disponibles para comenzar su análisis

CONTEXTO:  Estudio de exoma clínico está en estado Datos crudos recibidos desde la Facility de secuenciación y todavía no fue tomado por un Bioinformático

Restricción: La presentación aplica D-08 y LEL E19: los Estudios de Pompe urgente aparecen primero

ACTORES: Bioinformático; El sistema

RECURSOS: Estudio de exoma clínico; Datos crudos; Lista de estudios pendientes.


**EPISODIOS**

1. Bioinformático consulta la lista de Estudios pendientes de análisis
2. El sistema presenta los Estudios disponibles en el orden de prioridad establecido
3. Bioinformático selecciona un Estudio de exoma clínico con Datos crudos recibidos desde la Facility de secuenciación
4. El sistema registra la toma del Estudio de exoma clínico por el Bioinformático
5. El sistema actualiza el Estudio de exoma clínico a En análisis de un bioinformático

Trazabilidad: PDF anterior p. 11. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-26 · TÍTULO: Bioinformático registra Variantes genéticas encontradas en el análisis

OBJETIVO: Bioinformático consigna el resultado del análisis y deja disponible el Informe individual con las Variantes encontradas

CONTEXTO:  El Estudio de exoma clínico está en estado En análisis de un bioinformático y el Bioinformático finalizó el análisis externo El análisis produjo Variantes genéticas para registrar

Restricción: La ausencia de Variantes genéticas encontradas no impide finalizar el análisis. El sistema no infiere por sí mismo un diagnóstico

ACTORES: Bioinformático; Bioinformática API; Médico tratante; Paciente; El sistema

RECURSOS: Estudio de exoma clínico; Gen; Variante genética; Clasificación de variante; Resultado del estudio Informe en PDF; Plantilla de Informe; Aviso.


**EPISODIOS**

1. Bioinformático selecciona el Gen del Estudio de exoma clínico
2. El sistema consulta a Bioinformática API las Variantes genéticas del Gen
3. Bioinformática API informa las Variantes genéticas asociadas al Gen
4. Bioinformático selecciona las Variantes genéticas encontradas
5. Bioinformática API informa la Clasificación de variante correspondiente
6. Bioinformático consigna el Resultado del estudio
7. El sistema genera el Informe en PDF utilizando la plantilla disponible
8. El sistema incorpora el Resultado del estudio al Informe
9. El sistema incorpora las Variantes genéticas registradas al Informe
10. El sistema publica el Informe en la plataforma
11. El sistema actualiza el Estudio de exoma clínico a Informado
12. El sistema envía un Aviso por correo electrónico al Médico tratante
13. El sistema envía un Aviso por correo electrónico al Paciente

Trazabilidad: PDF anterior p. 11. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-27 · TÍTULO: Bioinformático finaliza el análisis sin Variantes genéticas encontradas

OBJETIVO: Bioinformático consigna el resultado del análisis y deja disponible el Informe individual sin Variantes encontradas

CONTEXTO:  El Estudio está En análisis de un bioinformático; el análisis externo finalizó sin Variantes genéticas encontradas en los Genes analizados

Restricción: La ausencia de Variantes genéticas encontradas no impide finalizar el análisis El sistema no infiere por sí mismo un diagnóstico

Restricción: El Informe corresponde a un Estudio de exoma clínico individual aun si su Muestra integró un Sample set

ACTORES: Bioinformático; Médico tratante; Paciente; El sistema

RECURSOS: Estudio de exoma clínico; Genes analizados; Resultado del estudio Informe en PDF; Plantilla de Informe; Aviso.


**EPISODIOS**

1. Bioinformático consigna el Resultado del estudio
2. El sistema genera el Informe en PDF utilizando la plantilla disponible
3. El sistema incorpora el Resultado del estudio al Informe
4. El sistema publica el Informe en la plataforma
5. El sistema actualiza el Estudio de exoma clínico a Informado
6. El sistema envía un Aviso por correo electrónico al Médico tratante
7. El sistema envía un Aviso por correo electrónico al Paciente

Trazabilidad: PDF anterior p. 12. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-28 · TÍTULO: Paciente descarga Informe del Estudio

OBJETIVO: Paciente obtiene el Informe publicado para su Estudio de exoma clínico

CONTEXTO:  El Estudio de exoma clínico está Informado

ACTORES: Paciente; El sistema

RECURSOS: Estudio de exoma clínico; Informe en PDF.


**EPISODIOS**

1. Paciente consulta el Estudio de exoma clínico Informado
2. El sistema presenta el Informe disponible en la plataforma
3. Paciente descarga el Informe en PDF

Trazabilidad: PDF anterior p. 13. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-29 · TÍTULO: Paciente consulta Historial de estudios

OBJETIVO: Paciente consulta los Estudios de exoma clínico asociados a su perfil

CONTEXTO:  El Paciente tiene al menos un Estudio de exoma clínico registrado

ACTORES: Paciente; El sistema

RECURSOS: Historial de estudios; Estudios de exoma clínico.


**EPISODIOS**

1. Paciente accede al Historial de estudios
2. El sistema presenta los Estudios de exoma clínico asociados al Paciente

Trazabilidad: PDF anterior p. 13. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-30 · TÍTULO: Gerente médico crea múltiples Cupones

OBJETIVO: Crear conjuntamente la cantidad de unidades indicada con descuento porcentual.

CONTEXTO: Gerente médico dispone de la función de creación de Cupones.

Restricción: Treinta unidades al 30 % es un ejemplo. Límites, importe fijo adicional y vigencias: P-07. No se modela un único código reutilizable.

ACTORES: Gerente médico; El sistema; Módulo de cupones

RECURSOS: Cantidad; descuento porcentual; unidades de Cupón


**EPISODIOS**

1. Gerente médico indica la cantidad de Cupones.
2. Gerente médico indica el descuento porcentual.
3. Gerente médico solicita la creación conjunta.
4. El sistema solicita al Módulo de cupones la cantidad de unidades indicada con ese descuento.
5. Módulo de cupones genera conjuntamente las unidades solicitadas.
6. El sistema recibe la información de los Cupones generados.

Trazabilidad: PDF anterior p. 13. D-19; PO-20261021 §10; LEL S08, S15 y O29.

## ESC-31 · TÍTULO: Gerente médico asigna una cantidad de Cupones a Médico tratante

OBJETIVO: Distribuir unidades disponibles de un grupo por descuento a un médico registrado.

CONTEXTO: Hay Cupones disponibles y un Médico tratante registrado. La cantidad solicitada está disponible.

Restricción: No se consulta al Ministerio para seleccionar o validar al médico. Igual descuento con distintas vigencias: P-07.

Restricción: Integridad de disponibilidad y concurrencia: CT-06 y CT-07; alternativa ESC-74.

ACTORES: Gerente médico; El sistema

RECURSOS: Lista interna de Médicos tratantes; grupos de Cupones por descuento; cantidad; disponibilidad


**EPISODIOS**

1. Gerente médico selecciona al Médico tratante de la lista interna.
2. El sistema muestra agrupaciones de Cupones disponibles por descuento.
3. Gerente médico elige un grupo.
4. Gerente médico indica la cantidad a asignar.
5. El sistema comprueba la disponibilidad de unidades.
6. El sistema registra la asignación de esa cantidad al Médico tratante.
7. El sistema actualiza la disponibilidad de las unidades asignadas.

Trazabilidad: PDF anterior p. 13. D-19; PO-20261021 §10; LEL S08 y O29.

## ESC-32 · TÍTULO: Médico tratante asigna digitalmente Cupón a Paciente

OBJETIVO: Dejar una unidad de Cupón disponible para un Paciente y descontarla de la disponibilidad del médico.

CONTEXTO: Médico tratante dispone de unidades de Cupón y selecciona un Paciente destinatario.

Restricción: Diez unidades previas dejan nueve después de asignar una. La asignación no aplica ni consume el Cupón en un Pago.

Restricción: Aplicación posterior ESC-33; integridad CT-06/CT-07; alternativa ESC-74.

ACTORES: Médico tratante; El sistema

RECURSOS: Cupón como unidad disponible; Paciente; disponibilidad del médico


**EPISODIOS**

1. Médico tratante selecciona una unidad de Cupón de su disponibilidad.
2. Médico tratante selecciona al Paciente destinatario.
3. Médico tratante confirma la asignación digital.
4. El sistema comprueba la disponibilidad de la unidad.
5. El sistema registra la asignación al Paciente.
6. El sistema deja la unidad disponible para ese Paciente.
7. El sistema reduce en una unidad la disponibilidad del Médico tratante.

Trazabilidad: PDF anterior p. 14. D-19; PO-20261021 §10; LEL S02.I7, S01 y O29.

## ESC-33 · TÍTULO: Paciente paga Estudio con Cupón válido

OBJETIVO: Aplicar el descuento y registrar una única operación de Pago con consumo posterior del Cupón.

CONTEXTO: Estudio Por pagar con Presupuesto. Paciente dispone de una unidad de Cupón asignada digitalmente, vigente, sin uso y considerada válida por el Módulo.

Restricción: Asignación al Paciente y aplicación al Pago son operaciones distintas. Cupón no válido: ESC-58. QR deseable; código numérico como alternativa histórica.

Restricción: Se corrige la referencia histórica a ESC-69, inexistente en el PDF. Esta secuencia contiene la confirmación y el consumo una sola vez.

ACTORES: Paciente; El sistema; Módulo de cupones

RECURSOS: Estudio; Cupón; Presupuesto; Pago; Registro financiero


**EPISODIOS**

1. Paciente presenta el Cupón durante el Pago particular.
2. El sistema consulta al Módulo de cupones la vigencia y el uso previo del Cupón.
3. Módulo de cupones informa la vigencia y la ausencia de uso previo.
4. El sistema aplica el descuento del Cupón.
5. Paciente confirma el Pago particular simulado en una única operación.
6. El sistema registra el Pago en el Registro financiero.
7. El sistema conserva los datos financieros del Pago.
8. El sistema comunica la utilización del Cupón al Módulo de cupones.
9. Módulo de cupones vence el Cupón utilizado.
10. El sistema habilita la reserva del Turno.

Trazabilidad: PDF anterior p. 14. D-19; PO-20261021 §10; LEL V04, O25 y O29; corrección documental de referencia sin cambiar la regla económica.

## ESC-34 · TÍTULO: Paciente consulta Chatbot de pacientes

OBJETIVO: Paciente obtiene una respuesta a una consulta sobre Patologías lisosomales

CONTEXTO:  Paciente desea formular una pregunta sobre las Patologías lisosomales atendidas

Restricción: El Chatbot de pacientes no deriva la consulta a una persona

ACTORES: Paciente; Chatbot de pacientes; El sistema

RECURSOS: Pregunta del Paciente; Respuesta del Chatbot de pacientes.


**EPISODIOS**

1. Paciente introduce una pregunta sobre una Patología lisosomal
2. El sistema envía la pregunta al Chatbot de pacientes
3. Chatbot de pacientes devuelve una respuesta a la pregunta
4. El sistema muestra la respuesta al Paciente

Trazabilidad: PDF anterior p. 14. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-35 · TÍTULO: Médico tratante da de alta Paciente sin información familiar y Síntoma cardinal

OBJETIVO: Registrar al Paciente con Patología sospechada autocompletada y validación clínica documentada.

CONTEXTO: Paciente aún no registrado. Médico tratante dispone de los datos obligatorios. La API informa una Patología sospechada para los Síntomas registrados y se cumple Síntoma cardinal. Paciente no proporciona información familiar.

Restricción: El Familiograma es opcional. Su obtención se desarrolla en ESC-04.

Restricción: No se exige ingresar manualmente la Patología. El resultado es presuntivo, no diagnóstico definitivo.

Restricción: Cero o varias coincidencias, confirmación o descarte: P-19. Caso familiar asintomático: ESC-38; P-01.

ACTORES: Médico tratante; Paciente; SNOMED; API de patologías a partir de síntomas; El sistema

RECURSOS: Datos personales; Resumen de historia clínica; Síntomas; Patología sospechada; Diagnóstico presuntivo; Tipo de sospecha


**EPISODIOS**

1. Médico tratante registra el DNI, nombre, apellido, fecha de nacimiento, teléfono y correo electrónico del Paciente.
2. Médico tratante registra el resumen de historia clínica del Paciente.
3. Médico tratante consulta los Síntomas estandarizados provistos por SNOMED.
4. Médico tratante registra los Síntomas del Paciente.
5. El sistema consulta la API de patologías a partir de los Síntomas registrados.
6. API de patologías a partir de síntomas devuelve la Patología sospechada.
7. El sistema autocompleta el Diagnóstico presuntivo con la Patología sospechada recibida.
8. Médico tratante registra el Tipo de sospecha del Paciente.
9. El sistema valida la completitud de los datos obligatorios.
10. El sistema verifica la presencia de Síntoma cardinal para la Patología sospechada.
11. El sistema registra al Paciente.
12. El sistema envía las credenciales iniciales al correo electrónico del Paciente.

Trazabilidad: PDF anterior p. 15. D-10; PO-20261021 §1; LEL S02.I12, O17, O20, S22.I1–I2 y V01; las referencias históricas F3 de esos símbolos no acreditan la aclaración posterior.

## ESC-36 · TÍTULO: Médico tratante intenta dar de alta Paciente con datos obligatorios incompletos

OBJETIVO: El sistema impide registrar un Paciente cuando no están presentes sus datos obligatorios

CONTEXTO: Durante el alta de Paciente en la plataforma Médico tratante aún no completó alguno de los datos personales o clínicos obligatorios

Restricción: El Familiograma no forma parte de los datos cuya ausencia impide el alta

ACTORES: Médico tratante; El sistema

RECURSOS: Paciente; Datos obligatorios del Paciente.


**EPISODIOS**

1. Médico tratante intenta completar el alta del Paciente
2. El sistema valida la completitud de los datos obligatorios
3. El sistema detecta la ausencia de al menos un dato obligatorio
4. El sistema no registra al Paciente

Trazabilidad: PDF anterior p. 15. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-37 · TÍTULO: Médico tratante intenta dar de alta Paciente con Diagnóstico presuntivo incompatible

OBJETIVO: El sistema impide el alta de un Paciente cuyo Diagnóstico presuntivo no satisface la regla documentada de Síntomas

CONTEXTO: Durante el alta de Paciente Médico tratante registró Síntomas y El sistema autocompletó la Patología sospechada informada por la API. Los Síntomas no incluyen el cardinal ni al menos dos secundarios de la patología sospechada. Se excluye el caso familiar asintomático abierto de ESC-38

ACTORES: Médico tratante; El sistema

RECURSOS: Diagnóstico presuntivo; Síntoma cardinal; Síntomas secundarios.


**EPISODIOS**

1. Médico tratante solicita registrar al Paciente
2. El sistema comprueba el Síntoma cardinal de la Patología lisosomal
3. El sistema comprueba los Síntomas secundarios de la Patología lisosomal
4. El sistema identifica que no hay Síntoma cardinal ni dos Síntomas secundarios
5. El sistema impide el alta del Paciente

Trazabilidad: PDF anterior p. 16. D-10; LEL O17–O20 y V01; P-01. No resuelve la respuesta de la API en casos no definidos.

## ESC-38 · TÍTULO: Médico tratante registra datos de sospecha familiar asintomática

OBJETIVO: Conservar la información del caso sin decidir su aceptación o rechazo.

CONTEXTO: Paciente refiere un familiar con Patología y no presenta Síntomas. La regla clínica y la obtención de Patología por API no tienen resolución confirmada para este caso.

Restricción: Pendiente: P-01 y P-19. Escenario parcial de captura de datos; no describe un alta autorizada ni un rechazo. No se impone ingreso manual de Patología como solución.

ACTORES: Paciente; Médico tratante

RECURSOS: Tipo de sospecha; información familiar; ausencia de Síntomas


**EPISODIOS**

1. Médico tratante registra el Tipo de sospecha familiar.
2. Médico tratante registra la Información familiar disponible.
3. Médico tratante registra la ausencia de Síntomas.

Trazabilidad: PDF anterior p. 16. P-01; D-10; PO-20261021 §1; LEL O21 y O46. La decisión del flujo permanece abierta.

## ESC-39 · TÍTULO: Administrativo del laboratorio central registra rechazo de Autorización de obra social

OBJETIVO: Administrativo del laboratorio central registra el rechazo de cobertura comunicado por Obra social

CONTEXTO: El Paciente creó la solicitud de cobertura de obra social (D-31) y el Estudio de exoma clínico está Pendiente de autorización y la Obra social emitió una decisión desfavorable

Restricción: La modalidad de Obra social requiere Autorización de obra social Autorizada para obtener turno

Restricción: El rechazo de la cobertura lleva motivo (D-25).

ACTORES: Paciente; Obra social; Administrativo del laboratorio central; El sistema

RECURSOS: Estudio de exoma clínico; Solicitud de obra social; Autorización de obra social.


**EPISODIOS**

1. Paciente creó la solicitud de cobertura de obra social (obra social + número de afiliado, referencia_externa = id del Estudio) (D-31)
2. Obra social comunica el rechazo de la solicitud de autorización a través de la URL de simulación de la solicitud
3. Administrativo del laboratorio central registra la decisión Rechazada con motivo
4. El sistema asocia la decisión Rechazada al Estudio de exoma clínico
5. El sistema mantiene bloqueada la reserva del Turno de extracción

Trazabilidad: PDF anterior p. 16. D-25, D-31. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados.

## ESC-40 · TÍTULO: Paciente gestiona directamente Reclamo de obra social

OBJETIVO: Reclamar ante Obra social después del rechazo de la autorización inicial.

CONTEXTO: Obra social rechazó la autorización del Estudio. Paciente decide reclamar cargando un PDF (hasta 5 MB). El Administrativo del laboratorio central presenta el reclamo ante Obra social (POST /solicitudes/{id}/demanda).

Restricción: Autorización inicial: ESC-14 y ESC-39. El Administrativo recibe y presenta el reclamo ante la Obra social (D-20).

Restricción: Canal, endpoint y formato documental definidos por D-20 (cierra P-25). Carga de PDF (hasta 5 MB) solo en el reclamo, no en la solicitud inicial. El reclamo puede repetirse, de a uno. El reclamo no habilita el turno por sí solo; el turno se habilita cuando el Administrativo registra una nueva decisión Autorizada.

Restricción: Tras un rechazo sin reclamo, se habilita pagar o volver a reclamar (D-34). Después de desistir, las acciones del Administrativo sobre una solicitud desistida se bloquean (P-56 pendiente del PO).

ACTORES: Paciente; Administrativo del laboratorio central; Obra social

RECURSOS: Reclamo; decisión rechazada; Estudio; Solicitud de obra social; PDF del reclamo.


**EPISODIOS**

1. Paciente carga un PDF (hasta 5 MB) en el reclamo ante la Obra social
2. Paciente gestiona directamente el Reclamo ante Obra social (de a uno)
3. Administrativo del laboratorio central presenta el reclamo ante Obra social (POST /solicitudes/{id}/demanda)

Trazabilidad: PDF anterior p. 17. D-20 (cierra P-25), D-31, D-34, P-56 (pendiente).

## ESC-41 · TÍTULO: Paciente cancela Turno de extracción

OBJETIVO: Paciente deja sin efecto un Turno de extracción reservado sin perder el Pago del Estudio de exoma clínico

CONTEXTO:  Paciente tiene un Turno de extracción reservado El Estudio conserva un Pago particular

Restricción: La cancelación del Turno de extracción no tiene penalidad

ACTORES: Paciente; El sistema

RECURSOS: Turno de extracción; Pago; Estudio de exoma clínico.


**EPISODIOS**

1. Paciente selecciona el Turno de extracción que desea cancelar
2. Paciente cancela el Turno de extracción
3. El sistema registra la cancelación

Trazabilidad: PDF anterior p. 17. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-42 · TÍTULO: Paciente vuelve a sacar Turno de extracción después de inasistencia

OBJETIVO: Paciente obtiene otro Turno de extracción después de no haber concurrido al anterior

CONTEXTO:  Paciente no asistió al Turno de extracción anterior y el Estudio de exoma clínico mantiene su habilitación económica. La cantidad de inasistencias es <= 5

Restricción: La sexta inasistencia se desarrolla en ESC-69. Cinco no activa el retorno; cancelación no equivale a inasistencia. Actor de registro y alcance del contador: P-10.

ACTORES: Paciente; El sistema

RECURSOS: Turno de extracción; Estudio de exoma clínico; Pago.


**EPISODIOS**

1. Paciente accede al Estudio de exoma clínico
2. Paciente consulta nuevos Turnos de extracción disponibles
3. Paciente selecciona un Turno de extracción
4. El sistema registra el nuevo Turno de extracción
5. El sistema actualiza el Estudio de exoma clínico a Turno sacado

Trazabilidad: PDF anterior p. 17. D-16; PO-20261021 §7; LEL E06.I3, O30 y V07; P-10.

## ESC-43 · TÍTULO: Paciente gestiona Remuestreo por Muestra insuficiente

OBJETIVO: Paciente obtiene una nueva Muestra para el mismo Estudio sin realizar otro pago

CONTEXTO: En el circuito de Muestras El volumen registrado de una Muestra es inferior a 2 ml. El Paciente y el Médico tratante ya recibieron los Avisos de Remuestreo y está habilitada una nueva reserva según LEL V19 y E18

Restricción: El Remuestreo no origina un nuevo Estudio de exoma clínico ni un nuevo cobro.

Restricción: Luego de este escenario, se conserva el volumen conforme a ESC-17.

ACTORES: Paciente; Centro de extracción; El sistema

RECURSOS: Muestra; Estudio de exoma clínico; Turno de extracción; Pago o Autorización de obra social; Aviso.


**EPISODIOS**

1. Paciente reserva el nuevo Turno de extracción
2. El sistema actualiza el Estudio de exoma clínico a Turno sacado
3. Centro de extracción obtiene una nueva Muestra del Paciente
4. El sistema asocia la nueva Muestra al mismo Estudio de exoma clínico

Trazabilidad: PDF anterior p. 18. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-44 · TÍTULO: Transportista registra llegada de Muestras que dejan un Sample set incompleto

OBJETIVO: Transportista registra la entrega y deja las Muestras incorporadas a un lote incompleto en espera

CONTEXTO: En el Laboratorio central de La Plata Transportista llega con Muestras En transporte al laboratorio central. Las Muestras disponibles no alcanzan diez en el lote no sellado y no incluyen Pompe urgente

Restricción: El lote incompleto sin Pompe urgente permanece en espera hasta el día siguiente; no se envía por cantidad insuficiente

Restricción: La llegada registrada dispara el armado sin acción del Administrativo. Se admiten distintos Transportistas y se conserva el origen de cada Muestra. Política entre lotes incompletos: P-24. Integridad de asignación y capacidad: CT-04 y CT-05.

ACTORES: Transportista; El sistema

RECURSOS: Muestras; Laboratorio central; Sample set; Estudios de exoma clínico incluidos.


**EPISODIOS**

1. Transportista registra la llegada de todas las Muestras transportadas
2. El sistema actualiza el estado de las Muestras a Recibida en laboratorio central
3. El sistema incorpora automáticamente las Muestras recibidas y disponibles al Sample set no sellado
4. El sistema registra el estado Sample set incompleto
5. El sistema mantiene el Sample set pendiente de completar

Trazabilidad: PDF anterior p. 18. D-18; PO-20261021 §9; LEL V11–V13, O33 y O35; Pompe urgente conserva D-08 y E19.

## ESC-45 · TÍTULO: Transportista registra llegada de Muestras con Pompe urgente en un lote incompleto

OBJETIVO: Transportista registra la entrega y habilita la preparación del lote incompleto con Pompe urgente para su envío

CONTEXTO: En el Laboratorio central de La Plata Transportista llega con Muestras En transporte al laboratorio central. El lote no sellado resultante contiene menos de diez Muestras e incluye un Estudio de Pompe en un Paciente menor de cuatro meses

Restricción: Se envían todas las Muestras del Sample set, no únicamente la Muestra de Pompe urgente

Restricción: Pompe urgente no omite el Pago o la Autorización de obra social ni la espera de FedEx

Restricción: La condición Pompe urgente no altera el precio del Estudio de exoma clínico

Restricción: La llegada registrada dispara el armado sin acción del Administrativo. Se admiten distintos Transportistas y se conserva el origen de cada Muestra. Política entre lotes incompletos: P-24. Integridad de asignación y capacidad: CT-04 y CT-05.

ACTORES: Transportista; Ministerio de Salud; El sistema

RECURSOS: Muestras; Laboratorio central; Sample set; Estudios de exoma clínico incluidos; CSV del Sample set; Autorización del Ministerio en PDF.


**EPISODIOS**

1. Transportista registra la llegada de todas las Muestras transportadas
2. El sistema actualiza el estado de las Muestras a Recibida en laboratorio central
3. El sistema agrupa automáticamente las Muestras recibidas y disponibles en el Sample set no sellado
4. El sistema identifica la condición Pompe urgente por la patología y la edad del Paciente
5. El sistema prepara el Sample set con todas las Muestras que contiene
6. El sistema genera el CSV con los Pacientes correspondientes al Sample set
7. El sistema envía el CSV al Ministerio de Salud
8. Ministerio de Salud recibe el CSV del Sample set
9. Ministerio de Salud devuelve la Autorización del Ministerio en PDF
10. El sistema asocia la Autorización del Ministerio al Sample set
11. El sistema asocia la Autorización del Ministerio a los Estudios de exoma clínico incluidos
12. El sistema asocia el CSV del Sample set a los Estudios de exoma clínico incluidos

Trazabilidad: PDF anterior p. 19. D-18; PO-20261021 §9; LEL V11–V13, O33 y O35; Pompe urgente conserva D-08 y E19.

## ESC-46 · TÍTULO: Tutor consulta Presupuesto del Paciente menor

OBJETIVO: Tutor conoce el Presupuesto del Estudio del Paciente menor

CONTEXTO:  Paciente menor de edad posee un Estudio con Presupuesto emitido

Restricción: Todas las operaciones corresponden al Estudio de exoma clínico del Paciente menor

ACTORES: Tutor; El sistema

RECURSOS: Paciente menor de edad; Estudio de exoma clínico; Presupuesto.


**EPISODIOS**

1. Tutor selecciona el Estudio de exoma clínico del Paciente menor
2. El sistema muestra el Presupuesto asociado

Trazabilidad: PDF anterior p. 19. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-47 · TÍTULO: Bioinformático reanaliza Genes sobre el Exoma existente

OBJETIVO: Bioinformático reanaliza nuevos Genes utilizando los Datos crudos del Exoma de un Estudio de exoma clínico anterior

CONTEXTO: Después de un Estudio de exoma clínico previamente realizado. Se requiere analizar otros Genes sin volver a tomar una Muestra

ACTORES: Bioinformático; El sistema

RECURSOS: Exoma; Datos crudos; Genes adicionales; Estudio de exoma clínico.


**EPISODIOS**

1. Bioinformático recupera los Datos crudos del Exoma previamente obtenido
2. Bioinformático ingresa los resultados del nuevo análisis de los Genes
3. El sistema registra los resultados del nuevo análisis

Trazabilidad: PDF anterior p. 20. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-48 · TÍTULO: Usuario destinatario consulta Avisos internos disponibles

OBJETIVO: Usuario destinatario consulta los Avisos asociados a sus eventos y tareas pendientes

CONTEXTO:  El usuario posee eventos del dominio que generaron Avisos. La lista interna de Avisos fue solicitada como deseable.

ACTORES: Usuario del sistema (cualquier rol) como destinatario de sus Avisos; El sistema

RECURSOS: Aviso; Lista de Avisos internos.


**EPISODIOS**

1. Usuario destinatario solicita consultar sus Avisos internos.
2. El sistema muestra los Avisos internos disponibles.
3. Usuario destinatario consulta sus Avisos.

Trazabilidad: PDF anterior p. 20. Deseable; LEL O41.I3 y P-12. Se completa la secuencia omitida en el PDF sin convertir la modalidad en firme.

## ESC-49 · TÍTULO: Paciente consulta Obras sociales y porcentajes de cobertura

OBJETIVO: Paciente conoce las Obras sociales disponibles y la cobertura informada por el módulo externo

CONTEXTO:  Paciente consulta las opciones económicas de un Estudio con Presupuesto emitido

Restricción: La consulta no equivale a una autorización favorable ni habilita por sí sola el Turno

ACTORES: Paciente; Módulo de obras sociales; El sistema

RECURSOS: Obras sociales; porcentajes de cobertura; Presupuesto; Estudio de exoma clínico.


**EPISODIOS**

1. Paciente solicita consultar las Obras sociales disponibles
2. El sistema consulta las Obras sociales al Módulo de obras sociales
3. Módulo de obras sociales informa las Obras sociales disponibles
4. Módulo de obras sociales informa los porcentajes de cobertura
5. El sistema muestra las Obras sociales y sus porcentajes al Paciente

Trazabilidad: PDF anterior p. 20. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-50 · TÍTULO: Paciente gestiona Remuestreo por Muestra inutilizable

OBJETIVO: Paciente obtiene una nueva Muestra para el mismo Estudio sin realizar otro pago

CONTEXTO: Se conoce que una Muestra es inutilizable para el análisis por mal mantenimiento o desnaturalización; no se describe su detección interna en la Facility de secuenciación. El Paciente y el Médico tratante ya recibieron los Avisos de Remuestreo y está habilitada una nueva reserva.

Restricción: El Remuestreo conserva el mismo Estudio y la habilitación económica.

ACTORES: Paciente; Centro de extracción; El sistema

RECURSOS: Muestra; Estudio de exoma clínico; Pago o Autorización de obra social; Turno de extracción; Aviso.


**EPISODIOS**

1. Paciente reserva el nuevo Turno de extracción
2. El sistema actualiza el Estudio a Turno sacado

Trazabilidad: PDF anterior p. 20. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-51 · TÍTULO: Médico tratante da de alta Paciente con información familiar y Síntomas secundarios

OBJETIVO: Registrar al Paciente con Patología sospechada autocompletada y validación clínica documentada.

CONTEXTO: Paciente aún no registrado. Médico tratante dispone de los datos obligatorios. La API informa una Patología sospechada para los Síntomas registrados y se cumple al menos dos Síntomas secundarios y ausencia de Síntoma cardinal. Paciente proporciona información familiar.

Restricción: El Familiograma es opcional. Su obtención se desarrolla en ESC-04.

Restricción: No se exige ingresar manualmente la Patología. El resultado es presuntivo, no diagnóstico definitivo.

Restricción: Cero o varias coincidencias, confirmación o descarte: P-19. Caso familiar asintomático: ESC-38; P-01.

ACTORES: Médico tratante; Paciente; SNOMED; API de patologías a partir de síntomas; El sistema

RECURSOS: Datos personales; Resumen de historia clínica; Síntomas; Patología sospechada; Diagnóstico presuntivo; Tipo de sospecha; Información familiar


**EPISODIOS**

1. Médico tratante registra el DNI, nombre, apellido, fecha de nacimiento, teléfono y correo electrónico del Paciente.
2. Médico tratante registra el resumen de historia clínica del Paciente.
3. Médico tratante consulta los Síntomas estandarizados provistos por SNOMED.
4. Médico tratante registra los Síntomas del Paciente.
5. El sistema consulta la API de patologías a partir de los Síntomas registrados.
6. API de patologías a partir de síntomas devuelve la Patología sospechada.
7. El sistema autocompleta el Diagnóstico presuntivo con la Patología sospechada recibida.
8. Médico tratante registra el Tipo de sospecha del Paciente.
9. Médico tratante registra la Información familiar del Paciente.
10. El sistema valida la completitud de los datos obligatorios.
11. El sistema verifica la presencia de al menos dos Síntomas secundarios y ausencia de Síntoma cardinal para la Patología sospechada.
12. El sistema registra al Paciente.
13. El sistema envía las credenciales iniciales al correo electrónico del Paciente.

Trazabilidad: PDF anterior p. 21. D-10; PO-20261021 §1; LEL S02.I12, O17, O20, S22.I1–I2 y V01; las referencias históricas F3 de esos símbolos no acreditan la aclaración posterior.

## ESC-52 · TÍTULO: Médico tratante da de alta Paciente sin información familiar y Síntomas secundarios

OBJETIVO: Registrar al Paciente con Patología sospechada autocompletada y validación clínica documentada.

CONTEXTO: Paciente aún no registrado. Médico tratante dispone de los datos obligatorios. La API informa una Patología sospechada para los Síntomas registrados y se cumple al menos dos Síntomas secundarios y ausencia de Síntoma cardinal. Paciente no proporciona información familiar.

Restricción: El Familiograma es opcional. Su obtención se desarrolla en ESC-04.

Restricción: No se exige ingresar manualmente la Patología. El resultado es presuntivo, no diagnóstico definitivo.

Restricción: Cero o varias coincidencias, confirmación o descarte: P-19. Caso familiar asintomático: ESC-38; P-01.

ACTORES: Médico tratante; Paciente; SNOMED; API de patologías a partir de síntomas; El sistema

RECURSOS: Datos personales; Resumen de historia clínica; Síntomas; Patología sospechada; Diagnóstico presuntivo; Tipo de sospecha


**EPISODIOS**

1. Médico tratante registra el DNI, nombre, apellido, fecha de nacimiento, teléfono y correo electrónico del Paciente.
2. Médico tratante registra el resumen de historia clínica del Paciente.
3. Médico tratante consulta los Síntomas estandarizados provistos por SNOMED.
4. Médico tratante registra los Síntomas del Paciente.
5. El sistema consulta la API de patologías a partir de los Síntomas registrados.
6. API de patologías a partir de síntomas devuelve la Patología sospechada.
7. El sistema autocompleta el Diagnóstico presuntivo con la Patología sospechada recibida.
8. Médico tratante registra el Tipo de sospecha del Paciente.
9. El sistema valida la completitud de los datos obligatorios.
10. El sistema verifica la presencia de al menos dos Síntomas secundarios y ausencia de Síntoma cardinal para la Patología sospechada.
11. El sistema registra al Paciente.
12. El sistema envía las credenciales iniciales al correo electrónico del Paciente.

Trazabilidad: PDF anterior p. 22. D-10; PO-20261021 §1; LEL S02.I12, O17, O20, S22.I1–I2 y V01; las referencias históricas F3 de esos símbolos no acreditan la aclaración posterior.

## ESC-53 · TÍTULO: Médico tratante da de alta Estudio con Genes adicionales y sin Hallazgos secundarios

OBJETIVO: Registrar un Estudio con todos los Genes requeridos y las opciones solicitadas.

CONTEXTO: Paciente registrado. Las Patologías sospechadas fueron obtenidas mediante la API a partir de Síntomas. El pedido incluye Genes adicionales y excluye análisis de Hallazgos secundarios.

Restricción: Solo Médico tratante da de alta el Estudio. Un Gen compartido permanece requerido mientras alguna Patología incluida lo requiera.

Restricción: El análisis de Hallazgos secundarios es una opción completa y no equivale a hallazgos encontrados.

Restricción: Retiro de Patologías: P-21. Catálogo de Hallazgos secundarios y costo: P-22 y P-04. Integridad del guardado en backend: CT-02; alternativa ESC-68.

ACTORES: Médico tratante; Bioinformática API; El sistema

RECURSOS: Paciente; Estudio; Patologías sospechadas; Genes obligatorios; Genes adicionales; solicitud global de Hallazgos secundarios


**EPISODIOS**

1. Médico tratante selecciona al Paciente.
2. El sistema incorpora al Estudio las Patologías sospechadas informadas por la API a partir de los Síntomas.
3. El sistema consulta a Bioinformática API los Genes de todas las Patologías incluidas.
4. Bioinformática API devuelve los Genes asociados a las Patologías incluidas.
5. El sistema incorpora todos los Genes obligatorios por Patología.
6. El sistema impide desmarcar los Genes requeridos por las Patologías incluidas.
7. Médico tratante agrega Genes adicionales al Estudio.
8. El sistema comprueba la presencia de todos los Genes obligatorios.
9. El sistema registra el Estudio de exoma clínico.
10. El sistema actualiza el Estudio a Creado.

Trazabilidad: PDF anterior p. 22. D-10, D-12 y D-13; PO-20261021 §§1, 3 y 4; LEL V02 pasos 1–9, S01/O01/O05/O11 y O23; S12.I1–I2.

## ESC-54 · TÍTULO: Médico tratante da de alta Estudio sin Genes adicionales y con Hallazgos secundarios

OBJETIVO: Registrar un Estudio con todos los Genes requeridos y las opciones solicitadas.

CONTEXTO: Paciente registrado. Las Patologías sospechadas fueron obtenidas mediante la API a partir de Síntomas. El pedido excluye Genes adicionales y incluye globalmente análisis de Hallazgos secundarios.

Restricción: Solo Médico tratante da de alta el Estudio. Un Gen compartido permanece requerido mientras alguna Patología incluida lo requiera.

Restricción: El análisis de Hallazgos secundarios es una opción completa y no equivale a hallazgos encontrados.

Restricción: Retiro de Patologías: P-21. Catálogo de Hallazgos secundarios y costo: P-22 y P-04. Integridad del guardado en backend: CT-02; alternativa ESC-68.

ACTORES: Médico tratante; Bioinformática API; El sistema

RECURSOS: Paciente; Estudio; Patologías sospechadas; Genes obligatorios; Genes adicionales; solicitud global de Hallazgos secundarios


**EPISODIOS**

1. Médico tratante selecciona al Paciente.
2. El sistema incorpora al Estudio las Patologías sospechadas informadas por la API a partir de los Síntomas.
3. El sistema consulta a Bioinformática API los Genes de todas las Patologías incluidas.
4. Bioinformática API devuelve los Genes asociados a las Patologías incluidas.
5. El sistema incorpora todos los Genes obligatorios por Patología.
6. El sistema impide desmarcar los Genes requeridos por las Patologías incluidas.
7. Médico tratante activa la opción global de análisis de Hallazgos secundarios.
8. El sistema consulta a Bioinformática API el conjunto de Genes de Hallazgos secundarios.
9. Bioinformática API informa el conjunto completo de Genes de Hallazgos secundarios.
10. El sistema incorpora el conjunto completo de Genes de Hallazgos secundarios.
11. El sistema comprueba la presencia de todos los Genes obligatorios.
12. El sistema registra el Estudio de exoma clínico.
13. El sistema actualiza el Estudio a Creado.

Trazabilidad: PDF anterior p. 23. D-10, D-12 y D-13; PO-20261021 §§1, 3 y 4; LEL V02 pasos 1–9, S01/O01/O05/O11 y O23; S12.I1–I2.

## ESC-55 · TÍTULO: Médico tratante da de alta Estudio con Genes adicionales y con Hallazgos secundarios

OBJETIVO: Registrar un Estudio con todos los Genes requeridos y las opciones solicitadas.

CONTEXTO: Paciente registrado. Las Patologías sospechadas fueron obtenidas mediante la API a partir de Síntomas. El pedido incluye Genes adicionales y incluye globalmente análisis de Hallazgos secundarios.

Restricción: Solo Médico tratante da de alta el Estudio. Un Gen compartido permanece requerido mientras alguna Patología incluida lo requiera.

Restricción: El análisis de Hallazgos secundarios es una opción completa y no equivale a hallazgos encontrados.

Restricción: Retiro de Patologías: P-21. Catálogo de Hallazgos secundarios y costo: P-22 y P-04. Integridad del guardado en backend: CT-02; alternativa ESC-68.

ACTORES: Médico tratante; Bioinformática API; El sistema

RECURSOS: Paciente; Estudio; Patologías sospechadas; Genes obligatorios; Genes adicionales; solicitud global de Hallazgos secundarios


**EPISODIOS**

1. Médico tratante selecciona al Paciente.
2. El sistema incorpora al Estudio las Patologías sospechadas informadas por la API a partir de los Síntomas.
3. El sistema consulta a Bioinformática API los Genes de todas las Patologías incluidas.
4. Bioinformática API devuelve los Genes asociados a las Patologías incluidas.
5. El sistema incorpora todos los Genes obligatorios por Patología.
6. El sistema impide desmarcar los Genes requeridos por las Patologías incluidas.
7. Médico tratante agrega Genes adicionales al Estudio.
8. Médico tratante activa la opción global de análisis de Hallazgos secundarios.
9. El sistema consulta a Bioinformática API el conjunto de Genes de Hallazgos secundarios.
10. Bioinformática API informa el conjunto completo de Genes de Hallazgos secundarios.
11. El sistema incorpora el conjunto completo de Genes de Hallazgos secundarios.
12. El sistema comprueba la presencia de todos los Genes obligatorios.
13. El sistema registra el Estudio de exoma clínico.
14. El sistema actualiza el Estudio a Creado.

Trazabilidad: PDF anterior p. 23. D-10, D-12 y D-13; PO-20261021 §§1, 3 y 4; LEL V02 pasos 1–9, S01/O01/O05/O11 y O23; S12.I1–I2.

## ESC-56 · TÍTULO: Gerente médico modifica Síntoma cardinal y Síntomas secundarios

OBJETIVO: Gerente médico actualiza el Síntoma cardinal y los Síntomas secundarios de una Patología lisosomal

CONTEXTO:  La Patología lisosomal ya está registrada

ACTORES: Gerente médico; El sistema

RECURSOS: Patología lisosomal; Síntoma cardinal; Síntomas secundarios.


**EPISODIOS**

1. Gerente médico selecciona la Patología lisosomal
2. Gerente médico modifica el Síntoma cardinal de la Patología lisosomal
3. Gerente médico modifica los Síntomas secundarios de la Patología lisosomal
4. El sistema registra la actualización de la Patología lisosomal

Trazabilidad: PDF anterior p. 24. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-57 · TÍTULO: Administrativo emite Presupuesto de más de cinco Genes

OBJETIVO: Administrativo del laboratorio central establece el importe del Estudio de exoma clínico para su consulta por el Paciente

CONTEXTO: En el Laboratorio central El Estudio de exoma clínico fue dado de alta y está Creado. No se solicitaron Hallazgos secundarios. El Estudio comprende más de cinco Genes

Restricción: El precio es de USD 500 para hasta cinco Genes y USD 30 por cada Gen adicional

Restricción: El precio base no es modificable

ACTORES: Administrativo del laboratorio central; El sistema

RECURSOS: Estudio de exoma clínico; Genes solicitados; Presupuesto.


**EPISODIOS**

1. Administrativo del laboratorio central consulta el Estudio de exoma clínico
2. Administrativo del laboratorio central identifica la cantidad de Genes solicitados
3. Administrativo del laboratorio central calcula USD 500 más USD 30 por cada Gen que excede los cinco Genes incluidos
4. Administrativo del laboratorio central emite el Presupuesto
5. El sistema presenta el Presupuesto al Paciente

Trazabilidad: PDF anterior p. 24. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-58 · TÍTULO: Módulo de cupones informa Cupón no válido

OBJETIVO: El sistema obtiene la evaluación desfavorable del Cupón presentado

CONTEXTO: El Cupón presentado no es válido según el Módulo de cupones

ACTORES: Paciente; Módulo de cupones; El sistema

RECURSOS: Cupón; Pago; Presupuesto.


**EPISODIOS**

1. Paciente presenta el Cupón durante el Pago particular
2. El sistema consulta al Módulo de cupones la vigencia del Cupón
3. Módulo de cupones informa que el Cupón no es válido
4. El sistema informa resultado obtenido de Módulo de cupones

Trazabilidad: PDF anterior p. 24. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-59 · TÍTULO: Tutor paga sin Cupón el Estudio del Paciente menor

OBJETIVO: Tutor paga el importe particular sin descuento de Cupón La gestión corresponde al Estudio del Paciente menor

CONTEXTO:  Estudio de exoma clínico dispone de Presupuesto y está Por pagar Tutor realiza el Pago sin Cupón El Paciente es menor de edad y el Tutor realiza esta gestión en su representación

Restricción: Los datos y el Estudio pertenecen al Paciente menor

ACTORES: Tutor; El sistema

RECURSOS: Presupuesto; Pago; Registro financiero; Estudio de exoma clínico.


**EPISODIOS**

1. Tutor consulta el Presupuesto del Estudio de exoma clínico
2. Tutor confirma el Pago particular
3. El sistema registra el Pago particular en el Registro financiero
4. El sistema conserva los datos financieros del Pago para la gestión gerencial futura
5. El sistema habilita la reserva del Turno de extracción

Trazabilidad: PDF anterior p. 25. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-60 · TÍTULO: Tutor paga con Cupón válido el Estudio del Paciente menor

OBJETIVO: Tutor realiza un único Pago particular con el descuento de un Cupón válido La gestión corresponde al Estudio del Paciente menor

CONTEXTO:  Estudio de exoma clínico dispone de Presupuesto y está Por pagar Tutor presenta un Cupón vigente y no utilizado que el Módulo de cupones considera válido El Paciente es menor de edad y el Tutor realiza esta gestión en su representación

Restricción: Los datos y el Estudio pertenecen al Paciente menor

Restricción: La validación del cupón se realiza en ESC-63

ACTORES: Tutor; Módulo de cupones; El sistema

RECURSOS: Presupuesto; Pago; Registro financiero; Cupón; Estudio de exoma clínico.


**EPISODIOS**

1. Tutor consulta el Presupuesto del Estudio de exoma clínico
2. Tutor aplica Cupón válido al Pago particular
3. Tutor confirma el Pago particular
4. El sistema registra el Pago particular en el Registro financiero
5. El sistema conserva los datos financieros del Pago para la gestión gerencial futura
6. El sistema comunica la utilización del Cupón al Módulo de cupones
7. Módulo de cupones vence el Cupón utilizado
8. El sistema habilita la reserva del Turno de extracción

Trazabilidad: PDF anterior p. 25. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-61 · TÍTULO: Tutor saca Turno de extracción del Paciente menor

OBJETIVO: Tutor reserva un Turno de extracción en un Centro de extracción para obtener la Muestra de su Estudio de exoma clínico La gestión corresponde al Estudio del Paciente menor

CONTEXTO:  El Estudio de exoma clínico está pagado o posee Autorización de obra social Autorizada

Restricción: Los Turnos de extracción duran 15 minutos y admiten a una persona por turno en cada Centro de extracción

Restricción: Los horarios son de lunes a viernes de 9 a 18, sin feriados

Restricción: No se puede reservar el Turno de extracción sin Pago o Autorización de obra social Autorizada

Restricción: Los datos y el Estudio pertenecen al Paciente menor

ACTORES: Tutor; El sistema

RECURSOS: Estudio de exoma clínico; Mapa de Centros de extracción; Turno de extracción; Orden de extracción; Consentimiento informado; Paciente menor de edad.


**EPISODIOS**

1. Tutor consulta el mapa de Centros de extracción
2. Tutor selecciona un Centro de extracción
3. El sistema presenta los Turnos de extracción disponibles del Centro de extracción
4. Tutor selecciona un Turno de extracción disponible
5. El sistema registra el Turno de extracción
6. El sistema actualiza el estado del Estudio de exoma clínico a Turno sacado
7. El sistema genera la Orden de extracción
8. El sistema pone a disposición el Consentimiento informado

Trazabilidad: PDF anterior p. 26. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-62 · TÍTULO: Tutor descarga Informe del Estudio del Paciente menor

OBJETIVO: Tutor obtiene el Informe publicado para su Estudio de exoma clínico La gestión corresponde al Estudio del Paciente menor

CONTEXTO:  El Estudio de exoma clínico está Informado El Paciente es menor de edad y el Tutor realiza esta gestión en su representación

Restricción: Los datos y el Estudio pertenecen al Paciente menor

ACTORES: Tutor; El sistema

RECURSOS: Estudio de exoma clínico; Informe en PDF; Paciente menor de edad.


**EPISODIOS**

1. Tutor consulta el Estudio de exoma clínico Informado
2. El sistema presenta el Informe disponible en la plataforma
3. Tutor descarga el Informe en PDF

Trazabilidad: PDF anterior p. 26. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-63 · TÍTULO: Tutor aplica Cupón válido al Pago particular

OBJETIVO: Tutor obtiene la aplicación del descuento de un Cupón válido al Estudio del Paciente menor

CONTEXTO: Tutor presenta un Cupón vigente, no utilizado y válido según el Módulo de cupones

Restricción: Este subescenario valida y aplica el descuento La confirmación del Pago y el vencimiento del Cupón se realizan una sola vez en ESC-60

ACTORES: Tutor; Módulo de cupones; El sistema

RECURSOS: Paciente menor; Estudio de exoma clínico; Cupón; Pago; Presupuesto.


**EPISODIOS**

1. Tutor presenta el Cupón durante el Pago particular
2. El sistema consulta al Módulo de cupones la vigencia del Cupón
3. Módulo de cupones informa que el Cupón está vigente
4. Módulo de cupones informa que el Cupón no fue utilizado
5. El sistema aplica el descuento del Cupón

Trazabilidad: PDF anterior p. 27. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-64 · TÍTULO: Médico tratante graba el resumen de historia clínica del Paciente

OBJETIVO: Médico tratante registra el resumen de historia clínica del Paciente mediante una grabación de voz que El sistema transcribe a texto

CONTEXTO: Durante el alta del Paciente, el Médico tratante prefiere hablar a escribir

Restricción: La grabación de voz es una alternativa deseable y no reemplaza la escritura manual del resumen de historia clínica

ACTORES: Médico tratante; El sistema

RECURSOS: Resumen de historia clínica; Grabación de voz; Texto transcripto.


**EPISODIOS**

1. Médico tratante inicia la grabación del resumen de historia clínica del Paciente
2. Médico tratante relata el resumen de historia clínica del Paciente
3. Médico tratante finaliza la grabación
4. El sistema transcribe la grabación a texto
5. El sistema registra el texto transcripto como resumen de historia clínica del Paciente

Trazabilidad: PDF anterior p. 27. Contenido heredado; consultar los símbolos LEL de los actores, recursos y acciones nombrados. No se agrega una atribución a segmentos F3 no consultados.

## ESC-65 · TÍTULO: Médico tratante modifica Información familiar

OBJETIVO: Detectar que el Familiograma conservado dejó de representar la Información familiar actual.

CONTEXTO: Existe Información familiar y un Familiograma obtenido con esos datos. Médico tratante agrega un pariente.

Restricción: La existencia del PDF no acredita actualidad. La nueva consulta inmediata o diferida sigue abierta (P-20). Actualización antes de presentación como actual: ESC-66.

ACTORES: Médico tratante; El sistema

RECURSOS: Paciente; Información familiar; Familiograma conservado


**EPISODIOS**

1. Médico tratante agrega el pariente a la Información familiar del Paciente.
2. El sistema registra la Información familiar modificada.
3. El sistema detecta la desactualización del Familiograma conservado.

Trazabilidad: Nuevo escenario de esta revisión. D-11; PO-20261021 §2; LEL O46.I1–I4, O22 y S01; CT-01.

## ESC-66 · TÍTULO: El sistema obtiene Familiograma actualizado

OBJETIVO: Obtener una representación de los datos familiares actuales antes de presentarla como actual.

CONTEXTO: El Familiograma conservado está desactualizado y corresponde obtener su versión actual para la visualización. No se fija el momento de disparo de la consulta.

Restricción: Alternativa posterior a ESC-65; no se especifica un disparador inmediato ni diferido hasta resolver P-20.

ACTORES: El sistema; Módulo de familiograma

RECURSOS: Información familiar actual; Familiograma PDF; Paciente


**EPISODIOS**

1. El sistema envía la Información familiar actual al Módulo de familiograma.
2. Módulo de familiograma genera el Familiograma con la Información familiar actual.
3. Módulo de familiograma devuelve el nuevo Familiograma.
4. El sistema asocia al Paciente el Familiograma obtenido para los datos actuales.
5. El sistema presenta ese Familiograma como correspondiente a la Información familiar actual.

Trazabilidad: Nuevo escenario de esta revisión. D-11; PO-20261021 §2; LEL S14, O22 y O46; CT-01.

## ESC-67 · TÍTULO: Médico tratante excluye la solicitud de Hallazgos secundarios

OBJETIVO: Retirar la solicitud adicional completa conservando los Genes requeridos por Patologías.

CONTEXTO: Estudio con solicitud global de Hallazgos secundarios activa y con Genes que también son requeridos por Patologías incluidas.

Restricción: Alternativa a ESC-54 y ESC-55. No elimina por esa acción Genes adicionales solicitados por otro motivo. No se seleccionan hallazgos individuales.

ACTORES: Médico tratante; El sistema

RECURSOS: Estudio; solicitud de análisis de Hallazgos secundarios; Genes por Patología


**EPISODIOS**

1. Médico tratante desactiva la opción global de Hallazgos secundarios.
2. El sistema retira la solicitud adicional completa.
3. El sistema conserva los Genes requeridos por las Patologías incluidas.

Trazabilidad: Nuevo escenario de esta revisión. D-12 y D-13; PO-20261021 §§3–4; LEL O01, O05 y O23.

## ESC-68 · TÍTULO: El sistema rechaza guardar Estudio sin Genes obligatorios

OBJETIVO: Impedir el guardado incompleto también por solicitud directa a la API.

CONTEXTO: El Estudio incluye Pompe y la solicitud de guardado omite un Gen obligatorio informado por Bioinformática API.

Restricción: Alternativa de integridad a ESC-06 y ESC-53–55. CT-02 exige control en backend, además del bloqueo de desmarcado. Gen compartido sigue obligatorio mientras otra Patología lo requiera.

ACTORES: Médico tratante; El sistema

RECURSOS: Solicitud de guardado; Estudio; Patología Pompe; Genes obligatorios


**EPISODIOS**

1. Médico tratante solicita guardar el Estudio sin el Gen obligatorio.
2. El sistema comprueba los Genes obligatorios de las Patologías incluidas.
3. El sistema detecta la ausencia del Gen requerido.
4. El sistema rechaza el guardado incompleto.

Trazabilidad: Nuevo escenario de esta revisión. D-12; PO-20261021 §3; criterio técnico derivado CT-02; LEL S01/O01/O05/O11 y V02 paso 7.

## ESC-69 · TÍTULO: El sistema devuelve Estudio a pago por sexta inasistencia

OBJETIVO: Aplicar el umbral confirmado de más de cinco inasistencias.

CONTEXTO: El contador aplicable alcanzó seis inasistencias. El Estudio tenía habilitación económica previa. Se parte del hecho conocido, sin fijar quién lo determina ni el alcance del contador.

Restricción: Alternativa a ESC-42; cinco no activa este retorno. Cancelar un turno no se equipara con inasistir.

Restricción: P-10: contador por Paciente o Estudio, actor, reinicio, obra social, registro del pago anterior e importe nuevo. No se borra la operación financiera previa ni se inventa devolución.

ACTORES: El sistema

RECURSOS: Estudio; cantidad de inasistencias; habilitación económica previa; Registro financiero


**EPISODIOS**

1. El sistema constata cantidad de inasistencias > 5.
2. El sistema actualiza el Estudio a Por pagar.
3. El sistema bloquea la continuación del circuito por la habilitación económica anterior.

Trazabilidad: Nuevo escenario de esta revisión. D-16; PO-20261021 §7; LEL E02, E06, O01, O25 y O30.

## ESC-70 · TÍTULO: Administrativo consulta Bandeja de actividades pendientes

OBJETIVO: Acceder a los elementos de trabajo desde grupos de actividades con cantidades.

CONTEXTO: Administrativo del laboratorio central inicia su trabajo y dispone de actividades pendientes. El ejemplo usa generación de presupuesto, tarea ya confirmada.

Restricción: P-23: catálogo, bandeja compartida o individual e intervención sobre autorizaciones ministeriales. Treinta Estudios y quince Sample sets son ejemplos, no valores fijos.

Restricción: No transforma CSV/PDF automático en trámite manual ni incorpora reparto, prioridades o vencimientos. No corresponde al Administrador general.

ACTORES: Administrativo del laboratorio central; El sistema

RECURSOS: Bandeja; tipos de actividad; cantidades; Estudios; detalle y circuito del Estudio


**EPISODIOS**

1. Administrativo del laboratorio central accede a su pantalla inicial.
2. El sistema muestra los grupos de actividades pendientes con sus cantidades.
3. Administrativo del laboratorio central abre el grupo de generación de presupuestos.
4. El sistema muestra los Estudios pendientes de esa actividad.
5. Administrativo del laboratorio central selecciona un Estudio.
6. El sistema presenta el detalle del Estudio y su circuito.

Trazabilidad: Nuevo escenario de esta revisión. D-17; PO-20261021 §8; LEL S05, O47, V03 y V13.

## ESC-71 · TÍTULO: El sistema forma Sample sets a partir de treinta y dos Muestras

OBJETIVO: Obtener tres lotes completos y un lote de dos sin intervención administrativa.

CONTEXTO: Llegan 32 Muestras disponibles en el circuito normal. No hay otros lotes que completar ni Pompe urgente.

Restricción: Alternativa concreta de ESC-20 y ESC-44. No establece un único lote abierto ni orden de selección. Autorización de los completos conserva V13.

ACTORES: Transportista; El sistema

RECURSOS: 32 Muestras; Sample sets; origen de las Muestras


**EPISODIOS**

1. Transportista registra la llegada de las 32 Muestras.
2. El sistema registra las Muestras como Recibidas en laboratorio central.
3. El sistema forma automáticamente tres Sample sets de diez Muestras.
4. El sistema forma automáticamente un Sample set de dos Muestras.
5. El sistema conserva el origen de cada Muestra.
6. El sistema mantiene el lote de dos pendiente de completar.

Trazabilidad: Nuevo escenario de esta revisión. D-18; PO-20261021 §9; LEL V11, V12, O33, O35, E10 y E11; CT-04/CT-05.

## ESC-72 · TÍTULO: El sistema completa Sample set con Muestras de otro Transportista

OBJETIVO: Completar un lote abierto conservando el origen de las diez Muestras.

CONTEXTO: Un lote no sellado contiene tres Muestras de un Transportista. Llegan siete Muestras disponibles de otro, elegibles para completar ese lote. Circuito normal.

Restricción: Alternativa de completado de ESC-20/44. No se reabre un lote sellado. La elección entre varios lotes incompletos permanece pendiente (P-24).

ACTORES: Transportista de la nueva entrega; El sistema

RECURSOS: Sample set abierto; tres Muestras previas; siete Muestras nuevas; origen de cada Muestra


**EPISODIOS**

1. Transportista de la nueva entrega registra la llegada de las siete Muestras.
2. El sistema registra las siete Muestras como Recibidas en laboratorio central.
3. El sistema incorpora automáticamente las siete Muestras al lote abierto de tres.
4. El sistema conserva el origen de las diez Muestras.
5. El sistema registra el Sample set completo.

Trazabilidad: Nuevo escenario de esta revisión. D-18; PO-20261021 §9; LEL V11–V12, O33 y O35; CT-04/CT-05.

## ESC-73 · TÍTULO: Médico tratante consulta Estudios de mis pacientes

OBJETIVO: Acceder a los estudios desde la etiqueta de presentación confirmada.

CONTEXTO: Médico tratante tiene acceso a los estudios conforme a las reglas de acceso existentes.

Restricción: D-15 cambia la presentación. No renombra la entidad Estudio ni modifica los permisos.

ACTORES: Médico tratante; El sistema

RECURSOS: Acceso Estudios de mis pacientes; Estudios


**EPISODIOS**

1. Médico tratante accede a Estudios de mis pacientes.
2. El sistema presenta los Estudios accesibles con el título Estudios de mis pacientes.

Trazabilidad: Nuevo escenario de esta revisión. D-15; PO-20261021 §6; LEL S02 y O40.

## ESC-74 · TÍTULO: El sistema rechaza asignación de Cupones sin disponibilidad

OBJETIVO: Preservar la integridad de las unidades de Cupón frente a asignaciones incompatibles.

CONTEXTO: Una solicitud de asignación supera la disponibilidad actual; incluye el caso en que otra asignación ya utilizó la misma unidad.

Restricción: Alternativa técnica derivada a ESC-31/32: CT-06 y CT-07. No define reparto ni políticas de vencimiento.

ACTORES: El sistema

RECURSOS: Solicitud de asignación; unidades de Cupón; disponibilidad


**EPISODIOS**

1. El sistema comprueba la disponibilidad actual de las unidades solicitadas.
2. El sistema detecta disponibilidad insuficiente para esa asignación.
3. El sistema rechaza la asignación incompatible.

Trazabilidad: Nuevo escenario de esta revisión. D-19; PO-20261021 §10; CT-06/CT-07; LEL O29 y S01.

## ESC-75 · TÍTULO: Paciente confirma código de verificación 2FA para dispositivo nuevo

OBJETIVO: Paciente valida su identidad mediante código de 6 dígitos enviado por correo para acceder desde un dispositivo no reconocido.

CONTEXTO: Paciente inició sesión con credenciales válidas desde un dispositivo no reconocido; El sistema generó un código de verificación de 6 dígitos y lo envió al correo del Paciente; el Paciente no tiene dispositivos de confianza registrados para esta sesión.

Restricción: El código viaja solo por correo electrónico; no se expone en la respuesta JSON ni en ningún canal alternativo. La cookie `dispositivo_token` es HttpOnly y nunca viaja en el cuerpo de la respuesta.

Restricción: El segundo factor aplica solo al rol Paciente y cuando la característica está habilitada (`SEGUNDO_FACTOR_HABILITADO=True`).

ACTORES: Paciente; El sistema

RECURSOS: Código de verificación de 6 dígitos; correo electrónico del Paciente; cookie HttpOnly `dispositivo_token`; Intento2FA


**EPISODIOS**

1. Paciente recibe el código de verificación por correo electrónico.
2. Paciente ingresa el código de 6 dígitos en el sistema.
3. El sistema verifica el código contra el Intento2FA asociado al dispositivo (token_hash de la cookie).
4. El sistema registra el dispositivo como de confianza.
5. El sistema inicia la sesión del Paciente.
6. El sistema renueva la vigencia deslizante del dispositivo de confianza.

Trazabilidad: Nuevo escenario de esta revisión. t-3-12-5; DECISIONES P-44 a P-49; LEL O29 y S01.

## ESC-76 · TÍTULO: Código 2FA inválido, vencido o intentos agotados

OBJETIVO: El sistema rechaza el acceso cuando el código de verificación es incorrecto, vencido o se agotan los intentos permitidos.

CONTEXTO: Paciente tiene un Intento2FA activo para un dispositivo no reconocido; introduce un código inválido, un código vencido o agota los 5 intentos de validación.

Restricción: El bloqueo temporal no afecta a dispositivos de confianza ya registrados para el mismo Paciente.

Restricción: Cada código incorrecto incrementa los intentos de validación; al llegar al 5to error se activa un bloqueo temporal de 15 minutos.

Restricción: El código vencido no incrementa intentos de validación; el Paciente debe solicitar reenvío.

ACTORES: Paciente; El sistema

RECURSOS: Código de verificación; Intento2FA; bloqueo temporal; reenvío de código


**EPISODIOS**

1. Paciente ingresa un código de verificación incorrecto.
2. El sistema incrementa los intentos de validación del Intento2FA.
3. El sistema rechaza el código incorrecto.
4. [Alternativa] Paciente agota los 5 intentos permitidos: El sistema activa un bloqueo temporal de 15 minutos.
5. [Alternativa] Código vencido: El sistema rechaza el acceso y solicita reenvío del código.
6. [Alternativa] Paciente solicita reenvío: El sistema genera un nuevo código, renueva la expiración y lo envía por correo.
7. [Alternativa] Paciente valida el nuevo código recibido: El sistema valida contra el Intento2FA actualizado y, si es correcto, registra el dispositivo de confianza e inicia la sesión.

Trazabilidad: Nuevo escenario de esta revisión. t-3-12-5; DECISIONES P-44 a P-49; LEL O29 y S01.

## Historial de correcciones documentales

Se conservan todos los escenarios originales. Se corrigen la referencia inexistente a ESC-69 en el antiguo ESC-33, la remisión a ESC-44 en vez de ESC-38, la numeración discontinua de ESC-35 y el actor «Sistema» de ESC-58. Las referencias RT-01/03/04 no definidas en el PDF se sustituyen por los símbolos LEL o D-08 que documentan las reglas. ESC-48 recupera episodios omitidos conforme al impacto existente O41.I3, manteniendo su carácter deseable. ESC-17 retira la atribución no respaldada de la carga de mililitros a un usuario del centro (P-02); ESC-43 conserva la extracción externa sin otorgar acceso al core. Estas correcciones no son nuevas decisiones del PO.

ESC-23 retira la señal externa inventada y conserva P-03. ESC-38 conserva P-01/P-19 sin ingreso manual de patología como solución. No se crean escenarios operativos para errores de API, momento de refresco, retiro de patología, política entre lotes o canal de reclamo porque sus comportamientos no están definidos.
