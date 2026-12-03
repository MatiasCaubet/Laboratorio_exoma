# Léxico extendido del lenguaje del laboratorio de exoma clínico

**Versión 3.2 · 2026-10-21 · Revisión documental vigente.** Deriva del [LEL v3.1](LEL_Laboratorio_Exoma_Clinico_v3.1.pdf), conservado íntegro como antecedente. Integra [PO-20261021](ACLARACIONES_PO_2026-10-21.md), D-09 y D-10–D-20. No afirma validación integral del PO ni conformidad EBNF verificada: F1 y la línea base kernel v2 no están disponibles.

Conserva los 105 identificadores de v3.1 y agrega S22, O46 y O47 por las nuevas funciones y distinciones. Inventario: **108 símbolos: 22 Sujetos, 47 Objetos, 20 Verbos y 19 Estados; 675 impactos/pasos** (acciones A de apoyo contadas aparte). Los impactos existentes mantienen su identificador; las ampliaciones se agregan al final de cada símbolo. V01, V02, V06 y V12 tienen secuencias revisadas. El conteo histórico de 579 es el declarado por v3.1; no se usa como objetivo de simplificación.

Los estados E13–E16 siguen separados. S01 se denomina **El sistema**; «Sistema core» queda como denominación histórica. S18 conserva identidad funcional con el nombre genérico Facility de secuenciación. Las etiquetas completas E13–E15 son normalización documental N-01.

Las clasificaciones originales se conservan en cada símbolo. Los cambios confirmados son **Firme** según D-10–D-20; CT-01–CT-07 son **criterios técnicos derivados**, separados en [aclaraciones](ACLARACIONES_PO_2026-10-21.md). Pendientes: [DECISIONES.md](../../DECISIONES.md). Correspondencias de episodios e impactos: [TRAZABILIDAD_CAMBIOS_2026-10-21.md](TRAZABILIDAD_CAMBIOS_2026-10-21.md). No se atribuyen decisiones tecnológicas al PO.

## Inventario

- S01 El sistema
- S02 Médico tratante
- S03 Paciente
- S04 Tutor
- S05 Administrativo del laboratorio central
- S06 Bioinformático
- S07 Transportista
- S08 Gerente médico
- S09 Administrador general
- S10 Centro de extracción
- S11 Obra social
- S12 Bioinformática API
- S13 SNOMED
- S14 Módulo de familiograma
- S15 Módulo de cupones
- S16 Ministerio de Salud
- S17 FedEx
- S18 Facility de secuenciación
- S19 Bot de mensajería del laboratorio
- S20 Chatbot de pacientes
- S21 Módulo de obras sociales
- S22 API de patologías a partir de síntomas
- O01 Estudio de exoma clínico
- O02 Laboratorio central
- O03 ADN
- O04 Exoma
- O05 Gen
- O06 Proteína
- O07 Genoma de referencia
- O08 Variante genética
- O09 Clasificación de variante
- O10 VUS
- O11 Patología lisosomal
- O12 Fabry
- O13 Pompe
- O14 Mucopolisacaridosis I
- O15 Gaucher
- O16 ASMD
- O17 Síntoma
- O18 Síntoma cardinal
- O19 Síntoma secundario
- O20 Diagnóstico presuntivo
- O21 Tipo de sospecha
- O22 Familiograma
- O23 Hallazgo secundario
- O24 Presupuesto
- O25 Pago
- O26 Registro financiero
- O27 Autorización de obra social
- O28 Reclamo de obra social
- O29 Cupón
- O30 Turno de extracción
- O31 Orden de extracción
- O32 Consentimiento informado
- O33 Muestra
- O34 Orden del día
- O35 Sample set
- O36 Autorización del Ministerio
- O37 Datos crudos
- O38 Resultado del estudio
- O39 Informe
- O40 Historial de estudios
- O41 Aviso
- O42 Especialidad médica
- O43 Datos de usuario
- O44 Registro temporal
- O45 CSV del Sample set
- O46 Información familiar
- O47 Bandeja de actividades pendientes
- V01 Dar de alta Paciente
- V02 Dar de alta Estudio de exoma clínico
- V03 Emitir Presupuesto
- V04 Pagar Estudio de exoma clínico
- V05 Gestionar Autorización de obra social
- V06 Presentar Reclamo de obra social
- V07 Sacar Turno de extracción
- V08 Cancelar Turno de extracción
- V09 Tomar Muestra
- V10 Recoger Muestra
- V11 Registrar llegada de Muestras
- V12 Armar Sample set
- V13 Obtener Autorización del Ministerio
- V14 Programar retiro de FedEx
- V15 Recibir Datos crudos
- V16 Tomar Estudio para análisis
- V17 Registrar Variantes genéticas
- V18 Informar Estudio
- V19 Remuestrear
- V20 Reanalizar
- E01 Creado
- E02 Por pagar
- E03 Pendiente de autorización
- E04 Autorizada
- E05 Rechazada
- E06 Turno sacado
- E07 Listo para retirar
- E08 En transporte al laboratorio central
- E09 Recibida en laboratorio central
- E10 Sample set incompleto
- E11 Sample set completo
- E12 Sample set sellado
- E13 En viaje a la Facility de secuenciación
- E14 Siendo procesado en la Facility de secuenciación
- E15 Datos crudos recibidos desde la Facility de secuenciación
- E16 En análisis de un bioinformático
- E17 Informado
- E18 Muestra insuficiente
- E19 Pompe urgente

## Símbolos tipo Sujeto

### S01 El sistema

Tipo: Sujeto | Contexto: Laboratorio central | Estado de consolidación: Firme como actor funcional para automatizaciones documentadas

**Noción**

Sistema del Laboratorio central que conserva la información de Pacientes, Estudios de exoma clínico, Muestras y Sample sets. Coordina el registro de actividades del dominio, las interacciones con sistemas externos, las transiciones de estado y los Avisos. No reemplaza las operaciones físicas de los Centros de extracción, los Transportistas, FedEx ni la Facility de secuenciación.


**Impactos**

- I1. El sistema valida el Diagnóstico presuntivo contra los Síntomas registrados.
- I2. El sistema registra los Turnos de extracción.
- I3. El sistema recibe el evento de retiro del Sample set desde FedEx.
- I4. El sistema asocia los Datos crudos al Estudio de exoma clínico.
- I5. El sistema publica el Informe en la plataforma.
- I6. El sistema envía los Avisos asociados a eventos del dominio.
- I7. El sistema registra al Paciente.
- I8. El sistema registra el Estudio de exoma clínico.
- I9. El sistema conserva el Pago.
- I10. El sistema conserva el Registro financiero.
- I11. El sistema actualiza el estado del Estudio de exoma clínico ante un evento definido.
- I12. El sistema actualiza el estado de la Muestra ante un evento definido.
- I13. El sistema actualiza el estado del Sample set ante un evento definido.
- I14. El sistema recibe la Autorización del Ministerio.
- I15. El sistema muestra la respuesta del Chatbot de pacientes al Paciente.
- I16. El sistema asocia el Informe individual al Estudio de exoma clínico.
- I17. El sistema establece Por pagar cuando el Paciente elige la modalidad particular con Presupuesto emitido.
- I18. El sistema establece Pendiente de autorización cuando el Paciente elige Obra social con Presupuesto emitido.
- I19. El sistema actualiza el Estudio de exoma clínico a En viaje a la Facility de secuenciación cuando FedEx confirma el retiro de su Sample set.
- I20. El sistema forma o completa automáticamente Sample sets con las Muestras recibidas y disponibles al registrarse su llegada al Laboratorio central.
- I21. El sistema incorpora las Variantes genéticas consignadas al Informe.
- I22. El sistema identifica la condición Pompe urgente del Estudio de exoma clínico correspondiente a un Paciente menor de cuatro meses.
- I23. El sistema comprueba la presencia del Síntoma cardinal para validar el Diagnóstico presuntivo.
- I24. El sistema comprueba la presencia de al menos dos Síntomas secundarios para validar el Diagnóstico presuntivo.
- I25. El sistema valida el Diagnóstico presuntivo mediante el Síntoma cardinal o al menos dos Síntomas secundarios.
- I26. El sistema asocia el Familiograma al Paciente.
- I27. El sistema habilita la reserva del Turno de extracción después del Pago.
- I28. El sistema registra el Pago particular del Estudio de exoma clínico en el Registro financiero.
- I29. El sistema registra la información financiera de la cobertura por Obra social en el Registro financiero.
- I30. El sistema conserva los datos financieros necesarios para la gestión gerencial futura.
- I31. El sistema habilita la reserva del Turno de extracción cuando la Autorización de obra social está Autorizada.
- I32. El sistema conserva la decisión de autorización inicial registrada por el Administrativo; el reclamo directo del Paciente no crea una obligación de intermediación administrativa.
- I33. El sistema entrega la Orden de extracción después de la reserva del Turno de extracción.
- I34. El sistema entrega el Consentimiento informado después de la reserva del Turno de extracción.
- I35. El sistema conserva el volumen registrado de la Muestra.
- I36. El sistema actualiza la Muestra a Listo para retirar al recibir el aviso automático de extracción.
- I37. El sistema pone a disposición del Transportista la Orden del día.
- I38. El sistema genera el CSV para el Ministerio de Salud cuando el Sample set está en condiciones de envío.
- I39. El sistema prepara el Sample set con las Muestras disponibles cuando corresponde a Pompe urgente.
- I40. El sistema impide la incorporación de nuevas Muestras al Sample set sellado.
- I41. El sistema asocia la Autorización del Ministerio al Sample set.
- I42. El sistema asocia la Autorización del Ministerio a los Estudios de exoma clínico incluidos.
- I43. El sistema actualiza el estado del Estudio de exoma clínico a Datos crudos recibidos desde la Facility de secuenciación.
- I44. El sistema incorpora el Resultado del estudio al Informe.
- I45. El sistema genera el Informe PDF con la plantilla disponible.
- I46. El sistema envía un Aviso de disponibilidad del Informe al Médico tratante.
- I47. El sistema envía un Aviso de disponibilidad del Informe al Paciente.
- I48. El sistema asocia cada Estudio de exoma clínico al Historial de estudios del Paciente.
- I49. El sistema genera el Aviso de disponibilidad del Informe.
- I50. El sistema genera el Aviso de recepción de Datos crudos para los Bioinformáticos.
- I51. El sistema muestra los Avisos internos disponibles en la plataforma cuando se incorpora esa modalidad.
- I52. El sistema conserva los Datos de usuario.
- I53. El sistema conserva el Registro temporal de los eventos del proceso.
- I54. El sistema genera el CSV del Sample set.
- I55. El sistema envía el CSV del Sample set al Ministerio de Salud.
- I56. El sistema asocia el CSV del Sample set a los Estudios de exoma clínico incluidos.
- I57. El sistema notifica al Paciente la Autorización de obra social favorable.
- I58. El sistema consulta las Obras sociales al Módulo de obras sociales.
- I59. El sistema muestra las Obras sociales y sus porcentajes informados por el Módulo de obras sociales al Paciente.
- I60. El sistema consulta la API de patologías con los Síntomas registrados por Médico tratante.
- I61. El sistema recibe la Patología sospechada informada por la API de patologías.
- I62. El sistema detecta la desactualización del Familiograma después de modificar la Información familiar.
- I63. El sistema solicita al Módulo de familiograma un nuevo Familiograma a partir de la Información familiar actual.
- I64. El sistema presenta como actual el Familiograma obtenido para la Información familiar vigente.
- I65. El sistema comprueba la presencia de todos los Genes obligatorios antes de guardar el Estudio de exoma clínico.
- I66. El sistema conserva un Gen compartido mientras alguna Patología incluida lo requiera.
- I67. El sistema incorpora el conjunto completo de Genes de Hallazgos secundarios al activar la solicitud global.
- I68. El sistema retira la solicitud adicional de Hallazgos secundarios al desactivar la opción global.
- I69. El sistema conserva los Genes requeridos por las Patologías al retirar la solicitud de Hallazgos secundarios.
- I70. El sistema devuelve el Estudio de exoma clínico a Por pagar al constatar cantidad de inasistencias > 5.
- I71. El sistema bloquea la continuación del circuito por la habilitación económica anterior al devolver el Estudio a pago.
- I72. El sistema muestra las actividades pendientes del Administrativo agrupadas por tipo con sus cantidades.
- I73. El sistema permite al Administrativo acceder a los elementos de cada grupo de actividades pendientes.
- I74. El sistema conserva el origen de cada Muestra incorporada a un Sample set.
- I75. El sistema combina Muestras recibidas de distintos Transportistas en un Sample set.
- I76. El sistema presenta al Administrativo los Sample sets generados automáticamente.
- I77. El sistema solicita al Módulo de cupones la creación conjunta de la cantidad de unidades indicada por Gerente médico.
- I78. El sistema muestra los grupos de Cupones disponibles por descuento porcentual.
- I79. El sistema registra la cantidad de Cupones asignada a un Médico tratante elegido de la lista interna.
- I80. El sistema deja disponible al Paciente la unidad de Cupón asignada digitalmente.
- I81. El sistema reduce en una unidad la disponibilidad de Cupones del Médico tratante al asignar esa unidad al Paciente.
- I82. El sistema autocompleta la Patología lisosomal sospechada informada por la API a partir de los Síntomas registrados.
- I83. El sistema incorpora al Estudio de exoma clínico las Patologías lisosomales sospechadas informadas por la API a partir de los Síntomas.
- I84. El sistema autocompleta el Diagnóstico presuntivo del Paciente con la Patología sospechada informada por la API a partir de los Síntomas.
- I85. El sistema incluye todos los Genes obligatorios informados por Bioinformática API para las Patologías del Estudio.
- I86. El sistema impide excluir los Genes requeridos por una Patología lisosomal incluida en el Estudio.

- I87. El sistema autocompleta Fabry como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
- I88. El sistema autocompleta Pompe como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
- I89. El sistema autocompleta Mucopolisacaridosis I como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
- I90. El sistema autocompleta Gaucher como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
- I91. El sistema autocompleta ASMD como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.

Trazabilidad: [F3: seg. 014-019, 033-035, 072-079, 085-089, 117-121] [F4: §§1,3,5] [A2] [F3: seg. 010-019, 034, 038, 053-055, 076] [F4: §§1,3-4] [F3: seg. 035, 058, 071-073] [F4: §§1-3,8] [F3: seg. 020, 079, 096, 106-107] [F4: §§7-8] [F3: seg. 029, 109-114] [F4: §§4,8] [A1] [F3: seg. 027, 103-104] [F4: §§3-4] [F3: seg. 100-104] [F3: seg. 027, 032, 067, 103-104] [F4: §§3,7] [F3: seg. 030-032, 067] [F4: §3] [F3: seg. 021-023, 045-046, 078, 091] [F3: seg. 022, 056, 091] [F4: §6] [F3: seg. 045, 047-048, 078] [F3: seg. 045, 047-048] [F3: seg. 023-025, 042, 045, 064, 125] [F3: seg. 064] [F3: seg. 064, 112] [F4: §§3,8] [F3: seg. 033, 040-044, 059, 072-074, 117] [F3: seg. 072-073, 125] [F3: seg. 035, 038, 073, 109-120] [F4: §§3-4,8] [F3: seg. 085-089] [F3: seg. 053-055] [F3: seg. 019-020] [F3: seg. 053-055, 070, 079] [F3: seg. 019-020, 039] [F3: seg. 016, 029-030] [F4: §§2,4] [F3: seg. 015, 019, 039, 054, 127] [F4: §§3-4,6] [F3: seg. 048-051, 054, 070, 097-099] [F3: seg. 056] [CONTEXTO_DOMINIO: No funcionales]

Trazabilidad de la revisión: D-10; PO-20261021 §1; P-19.

Trazabilidad de la revisión: D-11; PO-20261021 §2; P-20; CT-01.

Trazabilidad de la revisión: D-12; PO-20261021 §3; CT-02; P-21.

Trazabilidad de la revisión: D-13; PO-20261021 §4; P-04; P-22.

Trazabilidad de la revisión: D-16; PO-20261021 §7; P-10.

Trazabilidad de la revisión: D-17; PO-20261021 §8; P-23.

Trazabilidad de la revisión: D-18; PO-20261021 §9; P-24; CT-04 y CT-05.

Trazabilidad de la revisión: D-19; PO-20261021 §10; CT-06 y CT-07; P-07.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.



Correspondencias S01↔O01/O05/O11/O20, D-10/D-12; PO-20261021 §§1 y 3. Mantienen las oraciones completas y los identificadores previos de los objetos.


Correspondencias S01↔O12–O16; D-10, PO-20261021 §1. Cada oración describe la patología devuelta por la API, no una respuesta fija para cualquier síntoma.

### S02 Médico tratante

Tipo: Sujeto | Contexto: Laboratorio de exoma clínico | Estado de consolidación: Firme

**Noción**

Médico que registra los Síntomas del Paciente y solicita el Estudio. El sistema obtiene la Patología sospechada de la API correspondiente; la confirmación o el descarte de la sugerencia por el médico está pendiente (P-19). Es el único rol que puede dar de alta un Estudio de exoma clínico.


**Impactos**

- I1. Médico tratante da de alta al Paciente.
- I2. Médico tratante da de alta el Estudio de exoma clínico.
- I3. El sistema autocompleta la Patología lisosomal sospechada informada por la API a partir de los Síntomas registrados.
- I4. El sistema incluye todos los Genes obligatorios informados por Bioinformática API para las Patologías del Estudio.
- I5. Médico tratante agrega Genes adicionales al Estudio de exoma clínico.
- I6. Médico tratante solicita globalmente el análisis del conjunto completo de Genes de Hallazgos secundarios en el Estudio de exoma clínico.
- I7. Médico tratante asigna digitalmente una unidad de Cupón disponible al Paciente.
- I8. Médico tratante registra sus Datos de usuario.
- I9. El sistema impide excluir los Genes requeridos por una Patología lisosomal incluida en el Estudio.
- I10. Médico tratante relaciona la Patología lisosomal sospechada con los Genes vinculados a su Proteína.
- I11. El sistema incorpora al Estudio de exoma clínico las Patologías lisosomales sospechadas informadas por la API a partir de los Síntomas.
- I12. Médico tratante registra los Síntomas del Paciente con denominaciones de SNOMED.
- I13. El sistema autocompleta el Diagnóstico presuntivo del Paciente con la Patología sospechada informada por la API a partir de los Síntomas.
- I14. Médico tratante registra el Tipo de sospecha clínica o familiar del Paciente.
- I15. Médico tratante registra la información familiar del Paciente cuando está disponible.
- I16. Médico tratante selecciona sus Especialidades médicas del catálogo estandarizado.
- I17. Médico tratante consulta el acceso denominado Estudios de mis pacientes.
- I18. Médico tratante modifica la Información familiar del Paciente.

Trazabilidad: [F3: seg. 008-010, 014, 029, 032, 100-104] [F4: §§2-4] [F3: seg. 010-019, 034, 038, 053-055, 076] [F4: §§1,3-4] [A2] [F3: seg. 009, 014, 032, 079, 096, 105-106] [F4: §3] [F3: seg. 009, 014, 028-029, 096] [F3: seg. 028-029, 096, 100-104] [F4: §§3-4,8] [A1] [F3: seg. 029] [F3: seg. 029, 109-114] [F4: §§4,8] [F3: seg. 029, transcripción original ambigua] [F3: seg. 027, 103-104] [F4: §§3-4] [F3: seg. 027, 032, 067, 103-104] [F4: §§3,7] [F3: seg. 032, 067] [F3: seg. 030-032, 067] [F3: seg. 014, 017] [F3: seg. 091-092] [F4: §§5-7] [F3: seg. 092, línea 601] [F3: seg. 049-050] [F3: seg. 048-051, 054, 070, 097-099]

Trazabilidad de la revisión: D-15; PO-20261021 §6; sin cambio de permisos.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.



Correspondencia S02↔O46; D-11; PO-20261021 §2.

### S03 Paciente

Tipo: Sujeto | Contexto: Laboratorio de exoma clínico | Estado de consolidación: Firme

**Noción**

Persona para la cual el Médico tratante solicita uno o más Estudios de exoma clínico. Posee información personal y clínica, un Diagnóstico presuntivo, Síntomas y un Tipo de sospecha. Puede tener varios Estudios de exoma clínico y consultar su Historial de estudios.


**Impactos**

- I1. Paciente consulta el Presupuesto del Estudio de exoma clínico.
- I2. Paciente registra el Pago particular del Estudio de exoma clínico.
- I3. Paciente aplica el Cupón disponible durante el Pago particular.
- I4. Paciente reserva el Turno de extracción después del Pago o de la Autorización de obra social.
- I5. Paciente gestiona directamente el Reclamo de obra social ante Obra social.
- I6. Paciente descarga el Informe.
- I7. Paciente consulta el Historial de estudios.
- I8. Paciente cambia la contraseña inicial al acceder al sistema por primera vez.
- I9. Paciente reserva el Turno de extracción del Estudio de exoma clínico.
- I10. Paciente selecciona la modalidad de Pago o de cobertura por Obra social después de consultar el Presupuesto.
- I11. Paciente selecciona la modalidad particular o de Obra social para el Estudio de exoma clínico.
- I12. Paciente aplica el Cupón al Pago particular cuando dispone de uno.
- I13. Paciente gestiona directamente el Reclamo de obra social ante Obra social después del rechazo de la Autorización.
- I14. Paciente presenta directamente el Reclamo de obra social ante Obra social.
- I15. Paciente reserva el Turno de extracción.
- I16. Paciente cancela el Turno de extracción sin penalidad.
- I17. Paciente descarga la Orden de extracción desde la plataforma.
- I18. Paciente firma el Consentimiento informado en papel cuando es mayor de edad.
- I19. Paciente descarga el Informe desde la plataforma.
- I20. Paciente gestiona directamente el Reclamo de obra social del Estudio ante Obra social.

Trazabilidad: [F3: seg. 015-016, 019, 022-024, 045-048, 091-092] [F4: §§2-4] [F3: seg. 010-019, 034, 038, 053-055, 076] [F4: §§1,3-4] [A2] [F3: seg. 014, 021-022, 080-081] [F4: §§3,7] [F3: seg. 021-023, 045-046, 078, 091] [F4: §3] [F3: seg. 045, 047-048, 078] [F3: seg. 045, 047-048] [F3: seg. 091-092] [F4: §§5-7] [F3: seg. 092, línea 601] [F3: seg. 023-025, 042, 045, 064, 125] [F3: seg. 064] [F3: seg. 064, 112] [F4: §§3,8] [F3: seg. 019-020, 039] [F3: seg. 016, 029-030] [F4: §§2,4]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.



Correspondencia S03↔O01/O28; D-20; PO-20261021 §11.

### S04 Tutor

Tipo: Sujeto | Contexto: Paciente menor de edad | Estado de consolidación: Firme

**Noción**

Persona que realiza las acciones operativas correspondientes al Paciente cuando el Paciente es menor. Los datos personales y clínicos continúan siendo los del Paciente menor.


**Impactos**

- I1. Tutor consulta el Presupuesto del Estudio de exoma clínico del Paciente menor.
- I2. Tutor realiza el Pago del Estudio de exoma clínico del Paciente menor.
- I3. Tutor reserva el Turno de extracción del Paciente menor.
- I4. Tutor consulta el Informe del Paciente menor.
- I5. Tutor firma el Consentimiento informado del Paciente menor en papel.
- I6. Tutor firma el Consentimiento informado en papel cuando el Paciente es menor.
Trazabilidad: [F3: seg. 112] [F4: §§2,4] [F3: seg. 064, 112] [F4: §§3,8]


### S05 Administrativo del laboratorio central

Tipo: Sujeto | Contexto: Laboratorio central | Estado de consolidación: Firme

Sinónimos: Administrativo del central

**Noción**

Persona que realiza tareas administrativas asociadas a los Estudios de exoma clínico desde el Laboratorio central.


**Impactos**

- I1. Administrativo del laboratorio central emite el Presupuesto del Estudio de exoma clínico.
- I2. Administrativo del laboratorio central gestiona la Autorización de obra social por teléfono.
- I3. Administrativo del laboratorio central registra la decisión de Autorización de obra social.
- I4. Administrativo del laboratorio central programa el retiro de FedEx del Sample set.
- I5. Administrativo del laboratorio central registra sus Datos de usuario.
- I6. Administrativo del laboratorio central registra la Autorización de obra social del Estudio de exoma clínico.
- I7. Administrativo del laboratorio central consulta su bandeja inicial de actividades pendientes.
- I8. Administrativo del laboratorio central accede desde un grupo pendiente al detalle del Estudio y su circuito.
- I9. Administrativo del laboratorio central consulta los Sample sets generados automáticamente.
Trazabilidad: [F3: seg. 014, 036-037, 045, 086, 117-121] [F4: §§2-3] [F3: seg. 010-019, 034, 038, 053-055, 076] [F4: §§1,3-4] [A2] [F3: seg. 014, 021-022, 080-081] [F4: §§3,7] [F3: seg. 045, 047-048, 078] [F4: §3] [F3: seg. 035, 038, 073, 109-120] [F4: §§3-4,8] [F3: seg. 048-051, 054, 070, 097-099]

Trazabilidad de la revisión: D-17 y D-18; PO-20261021 §§8–9.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### S06 Bioinformático

Tipo: Sujeto | Contexto: Equipo de bioinformática | Estado de consolidación: Firme

**Noción**

Persona que analiza los Datos crudos recibidos desde la Facility de secuenciación. El pipeline utilizado para realizar el análisis bioinformático se encuentra fuera de El sistema.


**Impactos**

- I1. Bioinformático toma el Estudio de exoma clínico pendiente para su análisis.
- I2. Bioinformático selecciona el Gen del Estudio de exoma clínico.
- I3. Bioinformático consulta las Variantes genéticas del Gen mediante Bioinformática API.
- I4. Bioinformático analiza los Datos crudos mediante el pipeline externo a El sistema.
- I5. Bioinformático registra las Variantes genéticas encontradas para los Genes solicitados.
- I6. Bioinformático analiza los Datos crudos del ADN del Paciente mediante su pipeline externo.
- I7. Bioinformático reutiliza los Datos crudos del Exoma para el Reanálisis de otros Genes.
- I8. Bioinformático selecciona el Gen para consultar sus Variantes genéticas.
- I9. Bioinformático compara los Datos crudos del ADN con el Genoma de referencia mediante su pipeline externo.
- I10. Bioinformático registra las Variantes genéticas encontradas.
- I11. Bioinformático registra la Clasificación de variante informada por Bioinformática API.
- I12. Bioinformático registra las Variantes genéticas encontradas después del análisis de los Datos crudos.
- I13. Bioinformático consigna el Resultado del estudio al finalizar su análisis, incluso cuando no encuentra Variantes genéticas en los Genes analizados.
Trazabilidad: [F3: seg. 053-055, 075-079, 106-107] [F4: §§2-3] [F3: seg. 010-019, 034, 038, 053-055, 076] [F4: §§1,3-4] [A2] [F3: seg. 009, 016-017, 029, 053] [F3: seg. 009, 029] [F4: §3] [F3: seg. 009, 014, 032, 079, 096, 105-106] [F3: seg. 020, 105] [F3: seg. 020, 079, 096, 106-107] [F4: §§7-8] [F3: seg. 020, 107] [F3: seg. 053-055] [F3: seg. 019-020] [F3: seg. 053-055, 070, 079]


### S07 Transportista

Tipo: Sujeto | Contexto: Logística provincial | Estado de consolidación: Firme

**Noción**

Persona encargada de transportar Muestras desde Centros de extracción hasta el Laboratorio central. Existe un Transportista por provincia.


**Impactos**

- I1. Transportista recibe la Orden del día.
- I2. Transportista recoge las Muestras en los Centros de extracción de la Orden del día.
- I3. Transportista registra la recogida de las Muestras.
- I4. Transportista transporta las Muestras hacia el Laboratorio central.
- I5. Transportista entrega las Muestras en el Laboratorio central.
- I6. Transportista registra la llegada de las Muestras al Laboratorio central.
- I7. Transportista recoge la Muestra del Centro de extracción.
- I8. Transportista sigue el recorrido fijo de la Orden del día.
Trazabilidad: [F3: seg. 072-077] [F4: §§2-3] [F3: seg. 035, 058, 071-073] [F4: §§1-3,8] [F3: seg. 033, 040-044, 059, 072-074, 117] [F4: §§3,7] [F3: seg. 072-073, 125] [F4: §3]


### S08 Gerente médico

Tipo: Sujeto | Contexto: Laboratorio de exoma clínico | Estado de consolidación: Firme

**Noción**

Persona que administra las Patologías lisosomales atendidas y participa en la gestión de Cupones.


**Impactos**

- I1. Gerente médico crea la Patología lisosomal.
- I2. Gerente médico modifica la Patología lisosomal.
- I3. Gerente médico define el Síntoma cardinal de la Patología lisosomal.
- I4. Gerente médico define los Síntomas secundarios de la Patología lisosomal.
- I5. Gerente médico solicita la creación conjunta de la cantidad de Cupones indicada con el descuento porcentual definido.
- I6. Gerente médico asigna una cantidad disponible del grupo de Cupones por descuento a un Médico tratante registrado.
- I7. Gerente médico define el descuento porcentual de los Cupones.
- I8. Gerente médico indica la cantidad de Cupones que genera conjuntamente.
- I9. Gerente médico selecciona al Médico tratante registrado de la lista interna.
- I10. Gerente médico elige el grupo por descuento y la cantidad disponible que asigna al Médico tratante.
Trazabilidad: [F3: seg. 092, 097-103] [F4: §§2,5] [F3: seg. 028-029, 096, 100-104] [F4: §§3-4,8] [A1] [F3: seg. 100-104] [F4: §§3-4] [F3: seg. 091-092] [F4: §§5-7] [F3: seg. 092, línea 601]

Trazabilidad de la revisión: D-19; PO-20261021 §10; sin consulta al Ministerio.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### S09 Administrador general

Tipo: Sujeto | Contexto: Gestión de usuarios | Estado de consolidación: Opcional / no cerrado

Sinónimos: Admin general

**Noción**

Rol opcional propuesto para gestionar usuarios del sistema. Su existencia definitiva y las altas que administraría no quedaron cerradas.


**Impactos**

- I1. Administrador general administra las altas de usuarios si se adopta ese rol.
Pendiente: Se conserva como rol opcional: no se ha definido si se implementará ni sus atribuciones exactas.

Trazabilidad: [F3: seg. 099, 103] [F4: §§2,7]


### S10 Centro de extracción

Tipo: Sujeto | Contexto: Red tercerizada de extracción | Estado de consolidación: Firme

**Noción**

Laboratorio tercerizado en el que se realiza la extracción de sangre del Paciente. No opera directamente El sistema. Los Centros de extracción se encuentran distribuidos en el país.


**Impactos**

- I1. Centro de extracción toma la Muestra de sangre del Paciente.
- I2. Centro de extracción comunica automáticamente la disponibilidad de la Muestra para su retiro mediante el Bot de mensajería del laboratorio.
Trazabilidad: [F3: seg. 007, 058-059, 064, 071-074] [F4: §§1-3] [F3: seg. 074, 130] [F3: seg. 033, 040-044, 059, 072-074, 117] [F4: §§3,7]


### S11 Obra social

Tipo: Sujeto | Contexto: Cobertura de Estudio de exoma clínico | Estado de consolidación: Firme con aspecto pendiente

**Noción**

Entidad que puede cubrir un Estudio de exoma clínico. La autorización es gestionada por el Administrativo del laboratorio central por fuera del sistema y luego registrada.


**Impactos**

- I1. Obra social autoriza el Estudio de exoma clínico.
- I2. Obra social rechaza la solicitud de autorización del Estudio de exoma clínico.
Pendiente: La cobertura parcial quedó abierta y no se fija como regla del LEL.

Trazabilidad: [F3: seg. 022, 045-048, 078] [F4: §§3,5,7]


### S12 Bioinformática API

Tipo: Sujeto | Contexto: Sistema externo | Estado de consolidación: Firme

**Noción**

Sistema externo que provee conocimiento bioinformático utilizado por El sistema. Se asume existente y su implementación interna está fuera del alcance.


**Impactos**

- I1. Bioinformática API informa los Genes relacionados con una Patología lisosomal.
- I2. Bioinformática API informa los Genes correspondientes a Hallazgos secundarios.
- I3. Bioinformática API informa la Clasificación de variante correspondiente a una Variante genética.
- I4. Bioinformática API informa los Genes asociados a la Patología lisosomal relacionada con la Proteína.
- I5. Bioinformática API informa las Variantes genéticas asociadas a un Gen.
- I6. Bioinformática API informa la Clasificación de variante VUS cuando corresponde a una Variante genética.
Trazabilidad: [F3: seg. 017-018, 079, 096, 106-107] [F4: §5] [F3: seg. 009, 014, 028-029, 096] [F3: seg. 020, 079, 096, 106-107] [F4: §§7-8] [F3: seg. 020, 107] [F3: seg. 020] [F3: seg. 028-029, 096, 100-104] [F4: §§3-4,8] [A1] [F3: seg. 014, 017] [F4: §§3,7]


### S13 SNOMED

Tipo: Sujeto | Contexto: Sistema externo de terminología médica | Estado de consolidación: Firme

**Noción**

API de terminología de Síntomas, separada de El sistema. El equipo desarrolla esta API a partir de RF2 SNOMED CT Argentina Edition 20260820 y la entrega antes del core (D-09). **Aclaración del proyecto, 28/10/2026:** el equipo y la cátedra, no el PO, definieron su contrato. Es un endpoint único de búsqueda que, a partir del texto que escribe Médico tratante, devuelve el Síntoma exacto o los Síntomas más cercanos con su identificador SNOMED. Son candidatos, no un diagnóstico, y Médico tratante elige entre ellos. Está desplegado en Supabase (`API - SNOMED/API_SNOMED/docs/CONTRATO_API.md`, DECISIONES D-09). D-10 no confirma que esta API sea la encargada de informar Patologías sospechadas.


**Impactos**

- I1. SNOMED proporciona los Síntomas estandarizados al Médico tratante.
- I2. SNOMED proporciona las denominaciones normalizadas de los Síntomas.
Trazabilidad: [F3: seg. 027, 094-095] [F4: §5]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### S14 Módulo de familiograma

Tipo: Sujeto | Contexto: Sistema externo | Estado de consolidación: Firme

**Noción**

Sistema externo encargado de construir el Familiograma a partir de información familiar.


**Impactos**

- I1. Módulo de familiograma recibe la información familiar del Paciente.
- I2. Módulo de familiograma genera el Familiograma en PDF.
- I3. Módulo de familiograma devuelve el Familiograma a El sistema.
Trazabilidad: [F3: seg. 030-032] [F4: §5] [F3: seg. 030-032, 067] [F4: §3]


### S15 Módulo de cupones

Tipo: Sujeto | Contexto: Sistema externo | Estado de consolidación: Firme con reglas pendientes

**Noción**

Sistema externo encargado de crear, validar y vencer Cupones.


**Impactos**

- I1. Módulo de cupones crea el Cupón solicitado por el Gerente médico.
- I2. Módulo de cupones valida la vigencia del Cupón.
- I3. Módulo de cupones valida la condición de uso previo del Cupón.
- I4. Módulo de cupones vence el Cupón utilizado.
- I5. Módulo de cupones genera el Cupón.
- I6. Módulo de cupones genera conjuntamente la cantidad de unidades de Cupón solicitada.
Pendiente: P-07: porcentajes confirmados; límites, soporte adicional de importe fijo, combinación con Obra social y reglas de vigencia pendientes.

Trazabilidad: [F3: seg. 091-092] [F4: §§5,7] [F4: §§5-7] [F3: seg. 092, línea 601]

Trazabilidad de la revisión: D-19; PO-20261021 §10.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### S16 Ministerio de Salud

Tipo: Sujeto | Contexto: Autorización para envío internacional | Estado de consolidación: Firme

**Noción**

Organismo externo que autoriza el envío de las Muestras de un Sample set hacia la Facility de secuenciación. No decide si un Paciente puede realizar el Estudio de exoma clínico.


**Impactos**

- I1. Ministerio de Salud recibe el CSV del Sample set.
- I2. Ministerio de Salud devuelve la Autorización del Ministerio en PDF.
Trazabilidad: [F3: seg. 085-089] [F4: §§3,5,8] [F4: §3]


### S17 FedEx

Tipo: Sujeto | Contexto: Envío internacional | Estado de consolidación: Firme

**Noción**

Entidad externa encargada de retirar cada Sample set que será enviado a la Facility de secuenciación.


**Impactos**

- I1. FedEx recibe la programación del retiro del Sample set.
- I2. FedEx impacta la URL proporcionada para confirmar el retiro del Sample set.
- I3. FedEx retira el Sample set del Laboratorio central.
- I4. FedEx transporta las Muestras del Sample set hacia la Facility de secuenciación.
Trazabilidad: [F3: seg. 117-123] [F4: §§3,5] [A2] [F3: seg. 033, 040-044, 059, 072-074, 117] [F4: §§3,7] [F3: seg. 035, 038, 073, 109-120] [F4: §§3-4,8]


### S18 Facility de secuenciación

Tipo: Sujeto | Contexto: Procesamiento externo de Muestras | Estado de consolidación: Firme en su interfaz; proceso interno fuera de alcance

**Noción**

Participante externo al que se envían los Sample sets para realizar el procesamiento necesario para obtener los Datos crudos. Lo que ocurre internamente en la Facility de secuenciación está fuera del alcance de El sistema.


**Impactos**

- I1. Facility de secuenciación recibe las Muestras del Sample set.
- I2. Facility de secuenciación procesa las Muestras del Sample set.
- I3. Facility de secuenciación devuelve los Datos crudos individuales de cada Estudio de exoma clínico.
- I4. Facility de secuenciación obtiene los Datos crudos del ADN del Paciente durante su procesamiento.
- I5. Facility de secuenciación devuelve los Datos crudos del Exoma del Paciente.
Trazabilidad: [F3: seg. 035, 038, 053-054, 090] [F4: §§3,6] [A2] [F3: seg. 009, 016-017, 029, 053] [F3: seg. 009, 029] [F4: §3] [F3: seg. 053-055]


### S19 Bot de mensajería del laboratorio

Tipo: Sujeto | Contexto: Comunicación de extracción | Estado de consolidación: Firme como integración externa

**Noción**

Mecanismo externo utilizado para automatizar el aviso de que una Muestra fue tomada en un Centro de extracción.


**Impactos**

- I1. Bot de mensajería del laboratorio recibe el aviso de extracción del Centro de extracción.
- I2. Bot de mensajería del laboratorio transmite automáticamente el aviso de disponibilidad de la Muestra a El sistema.
Pendiente: P-16: Debe precisarse la señal externa que dispara el aviso automático; no se introduce un usuario del Centro de extracción en el core ni una carga manual del aviso.

Trazabilidad: [F3: seg. 033, 074, 130] [F4: §§3,5] [F3: seg. 074, 130]


### S20 Chatbot de pacientes

Tipo: Sujeto | Contexto: Asistencia al Paciente | Estado de consolidación: Integración externa; desarrollo interno fuera de alcance

**Noción**

Sistema externo preparado para responder preguntas sobre las cinco Patologías lisosomales.


**Impactos**

- I1. Chatbot de pacientes recibe la consulta del Paciente a través de El sistema.
- I2. Chatbot de pacientes devuelve la respuesta a la consulta del Paciente.
Trazabilidad: [F3: seg. 124, 126] [F4: §§5-6]


### S21 Módulo de obras sociales

Tipo: Sujeto | Estado de consolidación: Propuesto (pendiente de confirmación específica del PO en D-31 a D-37; depende de P-54, P-55 y P-56)

**Noción**

Servicio externo que informa las Obras sociales y sus porcentajes de cobertura, expone URLs de simulación para autorizar o rechazar una solicitud, y recibe la presentación de demandas de reclamo en PDF. El Paciente crea la solicitud de cobertura (obra social + número de afiliado, referencia_externa = id del Estudio); el Administrativo del laboratorio central registra la decisión Autorizada o Rechazada (el rechazo lleva motivo) y presenta el reclamo con PDF (hasta 5 MB) ante la Obra social. El % de cobertura informado por el módulo se aplica al cobro: primero el % de la obra social sobre el importe, y sobre el resto se aplica el cupón (D-36).

**Impactos**

- I1. Módulo de obras sociales informa las Obras sociales disponibles.
- I2. Módulo de obras sociales informa los porcentajes de cobertura de las Obras sociales.
- I3. Módulo de obras sociales expone URLs de simulación (autorizar/rechazar) para cada solicitud creada por el Paciente.
- I4. Módulo de obras sociales recibe la presentación de la demanda de reclamo con PDF (hasta 5 MB) por parte del Administrativo del laboratorio central.
- I5. El % de cobertura informado se aplica al cobro según D-36: primero % de obra social, luego cupón sobre el resto.

Trazabilidad: [F3: seg. 022, 045, 078] [D-20, D-25, D-31, D-36]


### S22 API de patologías a partir de síntomas

Tipo: Sujeto | Contexto: Integración funcional de identidad pendiente | Estado de consolidación: Firme en su función; contrato pendiente


**Noción**

API consultada por El sistema para obtener la Patología sospechada a partir de los Síntomas. Su denominación describe la función sin identificar un proveedor ni atribuirla a SNOMED.


**Impactos**

- I1. API de patologías a partir de síntomas recibe la consulta con los Síntomas del Paciente.
- I2. API de patologías a partir de síntomas devuelve la Patología sospechada.
Pendiente: P-19; no se fijan endpoint, formato ni respuesta ante cero o varias coincidencias.

Trazabilidad: [PO-20261021 §1] [D-10]


## Símbolos tipo Objeto

### O01 Estudio de exoma clínico

Tipo: Objeto | Contexto: Objeto central del proceso | Estado de consolidación: Firme

Sinónimos: Estudio, Exoma clínico (cuando el contexto no genera ambigüedad)

Estados asociados: Creado, Por pagar, Pendiente de autorización, Turno sacado, Listo para retirar, En viaje a la Facility de secuenciación, Siendo procesado en la Facility de secuenciación, Datos crudos recibidos desde la Facility de secuenciación, En análisis de un bioinformático, Informado

Estados y condiciones: Condición coexistente: Pompe urgente.

**Noción**

Estudio solicitado por un Médico tratante para analizar información genética de un Paciente. Está asociado a una o más Patologías lisosomales, a Genes a analizar y opcionalmente a Hallazgos secundarios. Un Paciente puede tener varios Estudios de exoma clínico. Un Estudio de exoma clínico está siempre en un único estado de trazabilidad a la vez. El resultado del Estudio de exoma clínico es individual aunque su Muestra viaje dentro de un Sample set.


**Impactos**

- I1. Médico tratante da de alta el Estudio de exoma clínico.
- I2. Administrativo del laboratorio central emite el Presupuesto del Estudio de exoma clínico.
- I3. Paciente registra el Pago particular del Estudio de exoma clínico.
- I4. Administrativo del laboratorio central registra la Autorización de obra social del Estudio de exoma clínico.
- I5. Paciente reserva el Turno de extracción del Estudio de exoma clínico.
- I6. Bioinformático toma el Estudio de exoma clínico pendiente para su análisis.
- I7. El sistema asocia el Informe individual al Estudio de exoma clínico.
- I8. El sistema establece Por pagar cuando el Paciente elige la modalidad particular con Presupuesto emitido.
- I9. El sistema establece Pendiente de autorización cuando el Paciente elige Obra social con Presupuesto emitido.
- I10. El sistema actualiza el Estudio de exoma clínico a En viaje a la Facility de secuenciación cuando FedEx confirma el retiro de su Sample set.
- I11. Médico tratante agrega Genes adicionales al Estudio de exoma clínico.
- I12. Médico tratante solicita globalmente el análisis del conjunto completo de Genes de Hallazgos secundarios en el Estudio de exoma clínico.
- I13. El sistema incorpora al Estudio de exoma clínico las Patologías lisosomales sospechadas informadas por la API a partir de los Síntomas.
- I14. Bioinformático selecciona el Gen del Estudio de exoma clínico.
- I15. El sistema asocia los Datos crudos al Estudio de exoma clínico.
- I16. El sistema registra el Estudio de exoma clínico.
- I17. El sistema actualiza el estado del Estudio de exoma clínico ante un evento definido.
- I18. El sistema identifica la condición Pompe urgente del Estudio de exoma clínico correspondiente a un Paciente menor de cuatro meses.
- I19. El sistema registra el Pago particular del Estudio de exoma clínico en el Registro financiero.
- I20. Paciente gestiona directamente el Reclamo de obra social del Estudio ante Obra social.
- I21. El sistema asocia la Autorización del Ministerio a los Estudios de exoma clínico incluidos.
- I22. El sistema actualiza el estado del Estudio de exoma clínico a Datos crudos recibidos desde la Facility de secuenciación.
- I23. El sistema asocia cada Estudio de exoma clínico al Historial de estudios del Paciente.
- I24. El sistema asocia el CSV del Sample set a los Estudios de exoma clínico incluidos.
- I25. Obra social autoriza el Estudio de exoma clínico.
- I26. Obra social rechaza la solicitud de autorización del Estudio de exoma clínico.
- I27. Paciente consulta el Presupuesto del Estudio de exoma clínico.
- I28. Paciente selecciona la modalidad particular o de Obra social para el Estudio de exoma clínico.
- I29. Tutor consulta el Presupuesto del Estudio de exoma clínico del Paciente menor.
- I30. Tutor realiza el Pago del Estudio de exoma clínico del Paciente menor.
- I31. Facility de secuenciación devuelve los Datos crudos individuales de cada Estudio de exoma clínico.
- I32. El sistema comprueba la presencia de todos los Genes obligatorios antes de guardar el Estudio de exoma clínico.
- I33. El sistema conserva un Gen compartido mientras alguna Patología incluida lo requiera.
- I34. El sistema incorpora el conjunto completo de Genes de Hallazgos secundarios al activar la solicitud global.
- I35. El sistema retira la solicitud adicional de Hallazgos secundarios al desactivar la opción global.
- I36. El sistema conserva los Genes requeridos por las Patologías al retirar la solicitud de Hallazgos secundarios.
- I37. El sistema devuelve el Estudio de exoma clínico a Por pagar al constatar cantidad de inasistencias > 5.
- I38. El sistema bloquea la continuación del circuito por la habilitación económica anterior al devolver el Estudio a pago.
Pendiente: P-13: Denominación del estado entre Pago o Autorización favorable y reserva de Turno pendiente de validación; la habilitación económica sí está confirmada.

Pendiente: P-14: Completar la trazabilidad del Estudio después de cancelación, inasistencia y durante logística, Remuestreo y Reanálisis; no se asignan nombres de estado nuevos.

Trazabilidad: [F3: seg. 010-019, 034, 038, 053-055, 076] [F4: §§1,3-4] [A2]

Trazabilidad de la revisión: D-12; PO-20261021 §3; CT-02; P-21.

Trazabilidad de la revisión: D-13; PO-20261021 §4; P-04; P-22.

Trazabilidad de la revisión: D-16; PO-20261021 §7; P-10.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O02 Laboratorio central

Tipo: Objeto | Contexto: La Plata | Estado de consolidación: Firme

**Noción**

Laboratorio en el que opera El sistema y al que llegan las Muestras provenientes de los Centros de extracción. Desde el Laboratorio central se consolidan los Sample sets que serán enviados a la Facility de secuenciación.


**Impactos**

- I1. Transportista entrega las Muestras en el Laboratorio central.
- I2. Transportista registra la llegada de las Muestras al Laboratorio central.
- I3. El sistema forma o completa automáticamente Sample sets con las Muestras recibidas y disponibles al registrarse su llegada al Laboratorio central.
- I4. Transportista transporta las Muestras hacia el Laboratorio central.
- I5. FedEx retira el Sample set del Laboratorio central.
Trazabilidad: [F3: seg. 035, 058, 071-073] [F4: §§1-3,8]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O03 ADN

Tipo: Objeto | Contexto: Información genética del Paciente | Estado de consolidación: Firme

**Noción**

Información genética del Paciente representada mediante las bases A, C, T y G. Contiene regiones denominadas Genes.


**Impactos**

- I1. Facility de secuenciación obtiene los Datos crudos del ADN del Paciente durante su procesamiento.
- I2. Bioinformático analiza los Datos crudos del ADN del Paciente mediante su pipeline externo.
- I3. Bioinformático compara los Datos crudos del ADN con el Genoma de referencia mediante su pipeline externo.
Trazabilidad: [F3: seg. 009, 016-017, 029, 053]


### O04 Exoma

Tipo: Objeto | Contexto: Información reutilizable del Estudio | Estado de consolidación: Firme

**Noción**

Información obtenida en el Estudio de exoma clínico que permite analizar Genes del Paciente. Puede reutilizarse para Reanalizar otros Genes sin realizar una nueva extracción.


**Impactos**

- I1. Facility de secuenciación devuelve los Datos crudos del Exoma del Paciente.
- I2. Bioinformático reutiliza los Datos crudos del Exoma para el Reanálisis de otros Genes.
Trazabilidad: [F3: seg. 009, 029] [F4: §3]


### O05 Gen

Tipo: Objeto | Contexto: ADN | Estado de consolidación: Firme

**Noción**

Región del ADN formada por una secuencia de bases. Contiene instrucciones relacionadas con la generación de una Proteína. Los Genes relevantes para una Patología lisosomal son informados por Bioinformática API. Todos los asociados a las Patologías incluidas son obligatorios. Los Genes adicionales son opcionales. Un Gen compartido permanece obligatorio mientras alguna Patología incluida lo requiera. Retirar una Patología no ordena borrar sus Genes automáticamente (D-12; CT-02; P-21).


**Impactos**

- I1. El sistema impide excluir los Genes requeridos por una Patología lisosomal incluida en el Estudio.
- I2. Médico tratante agrega Genes adicionales al Estudio de exoma clínico.
- I3. Bioinformático selecciona el Gen para consultar sus Variantes genéticas.
- I4. Bioinformática API informa los Genes relacionados con una Patología lisosomal.
- I5. Bioinformática API informa los Genes correspondientes a Hallazgos secundarios.
- I6. Bioinformática API informa los Genes asociados a la Patología lisosomal relacionada con la Proteína.
- I7. Bioinformática API informa las Variantes genéticas asociadas a un Gen.
- I8. El sistema incluye todos los Genes obligatorios informados por Bioinformática API para las Patologías del Estudio.
- I9. Médico tratante relaciona la Patología lisosomal sospechada con los Genes vinculados a su Proteína.
- I10. Bioinformático selecciona el Gen del Estudio de exoma clínico.
- I11. Bioinformático consulta las Variantes genéticas del Gen mediante Bioinformática API.
- I12. Bioinformático registra las Variantes genéticas encontradas para los Genes solicitados.
- I13. Bioinformático reutiliza los Datos crudos del Exoma para el Reanálisis de otros Genes.
- I14. Bioinformático consigna el Resultado del estudio al finalizar su análisis, incluso cuando no encuentra Variantes genéticas en los Genes analizados.
- I15. El sistema comprueba la presencia de todos los Genes obligatorios antes de guardar el Estudio de exoma clínico.
- I16. El sistema conserva un Gen compartido mientras alguna Patología incluida lo requiera.
- I17. El sistema incorpora el conjunto completo de Genes de Hallazgos secundarios al activar la solicitud global.
- I18. El sistema retira la solicitud adicional de Hallazgos secundarios al desactivar la opción global.
- I19. El sistema conserva los Genes requeridos por las Patologías al retirar la solicitud de Hallazgos secundarios.
Trazabilidad: [F3: seg. 009, 014, 032, 079, 096, 105-106] [F4: §3]

Trazabilidad de la revisión: D-12; PO-20261021 §3; CT-02; P-21.

Trazabilidad de la revisión: D-13; PO-20261021 §4; P-04; P-22.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O06 Proteína

Tipo: Objeto | Contexto: Relación gen-patología | Estado de consolidación: Firme

**Noción**

Producto cuya información está codificada en un Gen. El Product Owner vincula el mal funcionamiento de una Proteína con la Patología lisosomal sospechada y con el Gen que debe analizarse.


**Impactos**

- I1. Médico tratante relaciona la Patología lisosomal sospechada con los Genes vinculados a su Proteína.
- I2. Bioinformática API informa los Genes asociados a la Patología lisosomal relacionada con la Proteína.
Trazabilidad: [F3: seg. 009, 014, 028-029, 096]


### O07 Genoma de referencia

Tipo: Objeto | Contexto: Comparación de ADN | Estado de consolidación: Firme

**Noción**

Referencia que indica, para cada posición del genoma, la base representativa utilizada para comparar el ADN del Paciente.


**Impactos**

- I1. Bioinformático compara los Datos crudos del ADN con el Genoma de referencia mediante su pipeline externo.
Trazabilidad: [F3: seg. 020, 105]


### O08 Variante genética

Tipo: Objeto | Contexto: Gen | Estado de consolidación: Firme con clasificación parcialmente abierta

**Noción**

Diferencia entre una posición del ADN del Paciente y la posición correspondiente del Genoma de referencia. Está asociada a un Gen.


**Impactos**

- I1. Bioinformática API informa las Variantes genéticas asociadas a un Gen.
- I2. Bioinformático registra las Variantes genéticas encontradas.
- I3. El sistema incorpora las Variantes genéticas consignadas al Informe.
- I4. Bioinformática API informa la Clasificación de variante correspondiente a una Variante genética.
- I5. Bioinformática API informa la Clasificación de variante VUS cuando corresponde a una Variante genética.
- I6. Bioinformático consulta las Variantes genéticas del Gen mediante Bioinformática API.
- I7. Bioinformático registra las Variantes genéticas encontradas para los Genes solicitados.
- I8. Bioinformático selecciona el Gen para consultar sus Variantes genéticas.
- I9. Bioinformático registra las Variantes genéticas encontradas después del análisis de los Datos crudos.
- I10. Bioinformático consigna el Resultado del estudio al finalizar su análisis, incluso cuando no encuentra Variantes genéticas en los Genes analizados.
Pendiente: Las fuentes no cierran si benigna e inocua son categorías diferentes o equivalentes.

Trazabilidad: [F3: seg. 020, 079, 096, 106-107] [F4: §§7-8]


### O09 Clasificación de variante

Tipo: Objeto | Contexto: Variante genética | Estado de consolidación: Parcialmente abierta

**Noción**

Categoría utilizada para caracterizar una Variante genética. Las fuentes mencionan patogénica, benigna, VUS y también inocua, pero no cierran la relación entre benigna e inocua.


**Impactos**

- I1. Bioinformática API informa la Clasificación de variante correspondiente a una Variante genética.
- I2. Bioinformático registra la Clasificación de variante informada por Bioinformática API.
- I3. Bioinformática API informa la Clasificación de variante VUS cuando corresponde a una Variante genética.
Pendiente: Confirmar si benigna e inocua son la misma categoría y cerrar el conjunto definitivo de categorías.

Trazabilidad: [F3: seg. 020, 107] [F4: §§7-8]


### O10 VUS

Tipo: Objeto | Contexto: Clasificación de variante | Estado de consolidación: Firme como término; clasificación global abierta

Sinónimos: Variante de significado incierto

**Noción**

Variante genética para la que no existe evidencia médica y científica suficiente para afirmar que es patogénica o benigna.


**Impactos**

- I1. Bioinformática API informa la Clasificación de variante VUS cuando corresponde a una Variante genética.
Trazabilidad: [F3: seg. 020]


### O11 Patología lisosomal

Tipo: Objeto | Contexto: Patologías atendidas por el laboratorio | Estado de consolidación: Firme

Especializaciones / valores: Fabry, Pompe, Mucopolisacaridosis I, Gaucher, ASMD

**Noción**

Patología genética incluida entre las cinco atendidas por el laboratorio. Cada Patología lisosomal tiene un Síntoma cardinal y Síntomas secundarios. La relación entre una Patología lisosomal y sus Genes relevantes es informada por Bioinformática API.


**Impactos**

- I1. El sistema incorpora al Estudio de exoma clínico las Patologías lisosomales sospechadas informadas por la API a partir de los Síntomas.
- I2. Gerente médico crea la Patología lisosomal.
- I3. Gerente médico modifica la Patología lisosomal.
- I4. Gerente médico define el Síntoma cardinal de la Patología lisosomal.
- I5. Gerente médico define los Síntomas secundarios de la Patología lisosomal.
- I6. Bioinformática API informa los Genes relacionados con una Patología lisosomal.
- I7. Bioinformática API informa los Genes asociados a la Patología lisosomal relacionada con la Proteína.
- I8. El sistema autocompleta la Patología lisosomal sospechada informada por la API a partir de los Síntomas registrados.
- I9. El sistema impide excluir los Genes requeridos por una Patología lisosomal incluida en el Estudio.
- I10. Médico tratante relaciona la Patología lisosomal sospechada con los Genes vinculados a su Proteína.
- I11. El sistema comprueba la presencia de todos los Genes obligatorios antes de guardar el Estudio de exoma clínico.
- I12. El sistema conserva un Gen compartido mientras alguna Patología incluida lo requiera.
Trazabilidad: [F3: seg. 028-029, 096, 100-104] [F4: §§3-4,8] [A1]

Trazabilidad de la revisión: D-12; PO-20261021 §3; CT-02; P-21.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O12 Fabry

Tipo: Objeto | Contexto: Patología lisosomal | Estado de consolidación: Firme | Tipo de: Patología lisosomal

**Noción**

Una de las cinco Patologías lisosomales atendidas por el laboratorio.


**Impactos**

- I1. El sistema autocompleta Fabry como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
Trazabilidad: [F3: seg. 029] [A1]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O13 Pompe

Tipo: Objeto | Contexto: Patología lisosomal | Estado de consolidación: Firme | Tipo de: Patología lisosomal

**Noción**

Una de las cinco Patologías lisosomales atendidas por el laboratorio. Puede originar la condición Pompe urgente cuando el Paciente es menor de cuatro meses.


**Impactos**

- I1. El sistema autocompleta Pompe como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
- I2. El sistema identifica la condición Pompe urgente del Estudio de exoma clínico correspondiente a un Paciente menor de cuatro meses.
- I3. El sistema prepara el Sample set con las Muestras disponibles cuando corresponde a Pompe urgente.
Trazabilidad: [F3: seg. 029, 109-114] [F4: §§4,8] [A1]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O14 Mucopolisacaridosis I

Tipo: Objeto | Contexto: Patología lisosomal | Estado de consolidación: Firme | Tipo de: Patología lisosomal

**Noción**

Una de las cinco Patologías lisosomales atendidas por el laboratorio.


**Impactos**

- I1. El sistema autocompleta Mucopolisacaridosis I como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
Trazabilidad: [F3: seg. 029] [A1]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O15 Gaucher

Tipo: Objeto | Contexto: Patología lisosomal | Estado de consolidación: Firme por aclaración del proyecto | Tipo de: Patología lisosomal

**Noción**

Una de las cinco Patologías lisosomales atendidas por el laboratorio.


**Impactos**

- I1. El sistema autocompleta Gaucher como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
Trazabilidad: [A1]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O16 ASMD

Tipo: Objeto | Contexto: Patología lisosomal | Estado de consolidación: Firme por aclaración del proyecto | Tipo de: Patología lisosomal

**Noción**

Una de las cinco Patologías lisosomales atendidas por el laboratorio.


**Impactos**

- I1. El sistema autocompleta ASMD como Patología lisosomal sospechada a partir de la respuesta de la API para los Síntomas registrados.
Trazabilidad: [F3: seg. 029, transcripción original ambigua] [A1]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O17 Síntoma

Tipo: Objeto | Contexto: Información clínica del Paciente | Estado de consolidación: Firme

**Noción**

Manifestación clínica registrada para un Paciente. Se selecciona utilizando terminología provista por SNOMED.


**Impactos**

- I1. Médico tratante registra los Síntomas del Paciente con denominaciones de SNOMED.
- I2. Gerente médico define el Síntoma cardinal de la Patología lisosomal.
- I3. Gerente médico define los Síntomas secundarios de la Patología lisosomal.
- I4. El sistema valida el Diagnóstico presuntivo contra los Síntomas registrados.
- I5. El sistema comprueba la presencia del Síntoma cardinal para validar el Diagnóstico presuntivo.
- I6. El sistema comprueba la presencia de al menos dos Síntomas secundarios para validar el Diagnóstico presuntivo.
- I7. El sistema valida el Diagnóstico presuntivo mediante el Síntoma cardinal o al menos dos Síntomas secundarios.
- I8. SNOMED proporciona los Síntomas estandarizados al Médico tratante.
- I9. SNOMED proporciona las denominaciones normalizadas de los Síntomas.
- I10. El sistema consulta la API de patologías con los Síntomas registrados por Médico tratante.
- I11. El sistema recibe la Patología sospechada informada por la API de patologías.
- I12. API de patologías a partir de síntomas recibe la consulta con los Síntomas del Paciente.
- I13. API de patologías a partir de síntomas devuelve la Patología sospechada.

Trazabilidad: [F3: seg. 027, 103-104] [F4: §§3-4]

Trazabilidad de la revisión: D-10; PO-20261021 §1; P-19.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.



Correspondencias S22↔O17; D-10; PO-20261021 §1.

### O18 Síntoma cardinal

Tipo: Objeto | Contexto: Patología lisosomal | Estado de consolidación: Firme | Tipo de: Síntoma

**Noción**

Síntoma principal definido para una Patología lisosomal.


**Impactos**

- I1. Gerente médico define el Síntoma cardinal de la Patología lisosomal.
- I2. El sistema comprueba la presencia del Síntoma cardinal para validar el Diagnóstico presuntivo.
- I3. El sistema valida el Diagnóstico presuntivo mediante el Síntoma cardinal o al menos dos Síntomas secundarios.
Trazabilidad: [F3: seg. 100-104] [F4: §§3-4]


### O19 Síntoma secundario

Tipo: Objeto | Contexto: Patología lisosomal | Estado de consolidación: Firme | Tipo de: Síntoma

**Noción**

Síntoma asociado a una Patología lisosomal que no es su Síntoma cardinal.


**Impactos**

- I1. Gerente médico define los Síntomas secundarios de la Patología lisosomal.
- I2. El sistema comprueba la presencia de al menos dos Síntomas secundarios para validar el Diagnóstico presuntivo.
- I3. El sistema valida el Diagnóstico presuntivo mediante el Síntoma cardinal o al menos dos Síntomas secundarios.
Trazabilidad: [F3: seg. 100-104] [F4: §§3-4]


### O20 Diagnóstico presuntivo

Tipo: Objeto | Contexto: Alta de Paciente | Estado de consolidación: Firme

**Noción**

Patología lisosomal sospechada informada por la API a partir de los Síntomas registrados por Médico tratante y autocompletada por El sistema. No constituye diagnóstico definitivo. Es un dato obligatorio del Paciente.


**Impactos**

- I1. El sistema autocompleta el Diagnóstico presuntivo del Paciente con la Patología sospechada informada por la API a partir de los Síntomas.
- I2. El sistema valida el Diagnóstico presuntivo mediante el Síntoma cardinal o al menos dos Síntomas secundarios.
- I3. El sistema valida el Diagnóstico presuntivo contra los Síntomas registrados.
- I4. El sistema comprueba la presencia del Síntoma cardinal para validar el Diagnóstico presuntivo.
- I5. El sistema comprueba la presencia de al menos dos Síntomas secundarios para validar el Diagnóstico presuntivo.
- I6. El sistema consulta la API de patologías con los Síntomas registrados por Médico tratante.
- I7. El sistema recibe la Patología sospechada informada por la API de patologías.
Pendiente: Existe una tensión con el ejemplo de Sospecha familiar sin síntomas; la aplicación de esta validación a ese caso debe confirmarse.

- I8. API de patologías a partir de síntomas devuelve la Patología sospechada.

Trazabilidad: [F3: seg. 027, 032, 067, 103-104] [F4: §§3,7]

Trazabilidad de la revisión: D-10; PO-20261021 §1; P-19.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.



Correspondencia S22↔O20; D-10; PO-20261021 §1.

### O21 Tipo de sospecha

Tipo: Objeto | Contexto: Alta de Paciente | Estado de consolidación: Firme

**Noción**

Clasificación obligatoria de la sospecha registrada para el Paciente. Puede ser clínica o familiar.


**Impactos**

- I1. Médico tratante registra el Tipo de sospecha clínica o familiar del Paciente.
Trazabilidad: [F3: seg. 032, 067] [F4: §3]


### O22 Familiograma

Tipo: Objeto | Contexto: Información familiar del Paciente | Estado de consolidación: Firme y opcional

Sinónimos: Genograma

**Noción**

Representación de la información familiar relevante para las patologías genéticas. Puede quedar vacío cuando el Paciente no proporciona información familiar. Es generado como PDF por el Módulo de familiograma a partir de la Información familiar (O46). El PDF conservado puede estar desactualizado aunque exista. El sistema detecta los cambios de origen y obtiene de nuevo el Familiograma antes de presentarlo como actual; el momento de consulta queda pendiente (P-20).


**Impactos**

- I1. Médico tratante registra la información familiar del Paciente cuando está disponible.
- I2. Módulo de familiograma genera el Familiograma en PDF.
- I3. El sistema asocia el Familiograma al Paciente.
- I4. Módulo de familiograma devuelve el Familiograma a El sistema.
- I5. El sistema detecta la desactualización del Familiograma después de modificar la Información familiar.
- I6. El sistema solicita al Módulo de familiograma un nuevo Familiograma a partir de la Información familiar actual.
- I7. El sistema presenta como actual el Familiograma obtenido para la Información familiar vigente.
Trazabilidad: [F3: seg. 030-032, 067] [F4: §3]

Trazabilidad de la revisión: D-11; PO-20261021 §2; P-20; CT-01.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O23 Hallazgo secundario

Tipo: Objeto | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme como opción; costo pendiente

**Noción**

Hallazgo efectivamente encontrado durante el análisis, distinto de la solicitud opcional de analizar el conjunto de Genes correspondiente. Médico tratante elige globalmente incluir o excluir ese análisis. El sistema incluye el conjunto completo informado por Bioinformática API, sin selección individual. Al retirar la solicitud conserva los Genes requeridos por las Patologías del Estudio. Costo y versión de catálogo siguen pendientes (P-04, P-22).


**Impactos**

- I1. Bioinformática API informa los Genes correspondientes a Hallazgos secundarios.
- I2. Médico tratante solicita globalmente el análisis del conjunto completo de Genes de Hallazgos secundarios en el Estudio de exoma clínico.
- I3. El sistema incorpora el conjunto completo de Genes de Hallazgos secundarios al activar la solicitud global.
- I4. El sistema retira la solicitud adicional de Hallazgos secundarios al desactivar la opción global.
- I5. El sistema conserva los Genes requeridos por las Patologías al retirar la solicitud de Hallazgos secundarios.
Pendiente: El costo de los Hallazgos secundarios no está definido.

Trazabilidad: [F3: seg. 014, 017] [F4: §§3,7]

Trazabilidad de la revisión: D-13; PO-20261021 §4; P-04; P-22.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O24 Presupuesto

Tipo: Objeto | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Importe emitido para un Estudio de exoma clínico. El precio documentado es USD 500 hasta cinco Genes y USD 30 por cada Gen adicional.


**Impactos**

- I1. Administrativo del laboratorio central emite el Presupuesto del Estudio de exoma clínico.
- I2. Paciente consulta el Presupuesto del Estudio de exoma clínico.
- I3. Paciente selecciona la modalidad de Pago o de cobertura por Obra social después de consultar el Presupuesto.
- I4. Paciente selecciona la modalidad particular o de Obra social para el Estudio de exoma clínico.
- I5. El sistema establece Por pagar cuando el Paciente elige la modalidad particular con Presupuesto emitido.
- I6. El sistema establece Pendiente de autorización cuando el Paciente elige Obra social con Presupuesto emitido.
- I7. Tutor consulta el Presupuesto del Estudio de exoma clínico del Paciente menor.
Pendiente: El costo de Hallazgos secundarios y el cobro del Reanálisis no están definidos.

Trazabilidad: [F3: seg. 014, 021-022, 080-081] [F4: §§3,7]


### O25 Pago

Tipo: Objeto | Contexto: Habilitación de Turno de extracción | Estado de consolidación: Firme

**Noción**

Cumplimiento económico requerido antes de que el Paciente pueda sacar Turno de extracción. En modalidad particular cada pago se simula en una única operación. D-16 confirma una nueva instancia de pago al superar cinco inasistencias; no autoriza borrar el pago anterior ni define el nuevo importe (P-10). Una Autorización de obra social autorizada se considera también pagada.


**Impactos**

- I1. Paciente registra el Pago particular del Estudio de exoma clínico.
- I2. Paciente aplica el Cupón al Pago particular cuando dispone de uno.
- I3. El sistema habilita la reserva del Turno de extracción después del Pago.
- I4. El sistema conserva el Pago.
- I5. El sistema registra el Pago particular del Estudio de exoma clínico en el Registro financiero.
- I6. Paciente aplica el Cupón disponible durante el Pago particular.
- I7. Paciente reserva el Turno de extracción después del Pago o de la Autorización de obra social.
- I8. Paciente selecciona la modalidad de Pago o de cobertura por Obra social después de consultar el Presupuesto.
- I9. Tutor realiza el Pago del Estudio de exoma clínico del Paciente menor.
- I10. El sistema devuelve el Estudio de exoma clínico a Por pagar al constatar cantidad de inasistencias > 5.
- I11. El sistema bloquea la continuación del circuito por la habilitación económica anterior al devolver el Estudio a pago.
Trazabilidad: [F3: seg. 021-023, 045-046, 078, 091] [F4: §3]

Trazabilidad de la revisión: D-16; PO-20261021 §7; P-10.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O26 Registro financiero

Tipo: Objeto | Contexto: Información para gestión futura | Estado de consolidación: Firme

**Noción**

Registro de las operaciones económicas vinculadas a los Estudios de exoma clínico. Debe conservarse aunque el tablero gerencial esté fuera del alcance actual.


**Impactos**

- I1. El sistema registra el Pago particular del Estudio de exoma clínico en el Registro financiero.
- I2. El sistema registra la información financiera de la cobertura por Obra social en el Registro financiero.
- I3. El sistema conserva los datos financieros necesarios para la gestión gerencial futura.
- I4. El sistema conserva el Registro financiero.
Trazabilidad: [F3: seg. 022, 056, 091] [F4: §6]


### O27 Autorización de obra social

Tipo: Objeto | Contexto: Cobertura del Estudio de exoma clínico | Estado de consolidación: Firme

Estados y condiciones: Autorizada; Rechazada.

**Noción**

Resultado de la gestión realizada por el Administrativo del laboratorio central ante una Obra social. Puede quedar Autorizada o Rechazada. Cuando está Autorizada se considera también Pagada.


**Impactos**

- I1. Administrativo del laboratorio central registra la Autorización de obra social del Estudio de exoma clínico.
- I2. El sistema habilita la reserva del Turno de extracción cuando la Autorización de obra social está Autorizada.
- I3. Paciente gestiona directamente el Reclamo de obra social ante Obra social después del rechazo de la Autorización.
- I4. Administrativo del laboratorio central gestiona la Autorización de obra social por teléfono.
- I5. Administrativo del laboratorio central registra la decisión de Autorización de obra social.
- I6. Paciente reserva el Turno de extracción después del Pago o de la Autorización de obra social.
- I7. El sistema notifica al Paciente la Autorización de obra social favorable.
Trazabilidad: [F3: seg. 045, 047-048, 078] [F4: §3]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O28 Reclamo de obra social

Tipo: Objeto | Contexto: Autorización de obra social rechazada | Estado de consolidación: Firme

**Noción**

Gestión realizada directamente por Paciente ante Obra social después del rechazo de la autorización inicial. La carga de un PDF judicial en El sistema era la descripción anterior y queda sustituida como interfaz obligatoria. Canal, endpoint, documento y gestión dentro o fuera de la aplicación continúan pendientes (P-25). El administrativo no recibe ni remite este reclamo.


**Impactos**

- I1. Paciente presenta directamente el Reclamo de obra social ante Obra social.
- I2. Paciente gestiona directamente el Reclamo de obra social del Estudio ante Obra social.
- I3. Paciente gestiona directamente el Reclamo de obra social ante Obra social.
- I4. Paciente gestiona directamente el Reclamo de obra social ante Obra social después del rechazo de la Autorización.
Trazabilidad: [F3: seg. 045, 047-048] [F4: §3]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O29 Cupón

Tipo: Objeto | Contexto: Pago particular | Estado de consolidación: Firme con reglas pendientes

**Noción**

Elemento de descuento creado mediante el Módulo de cupones. El Gerente médico lo asigna a un Médico tratante y el Médico tratante puede asignarlo a un Paciente. Su vigencia y utilización son controladas por el Módulo de cupones.


**Impactos**

- I1. Módulo de cupones genera el Cupón.
- I2. Paciente aplica el Cupón disponible durante el Pago particular.
- I3. Módulo de cupones vence el Cupón utilizado.
- I4. Gerente médico define el descuento porcentual de los Cupones.
- I5. Módulo de cupones crea el Cupón solicitado por el Gerente médico.
- I6. Módulo de cupones valida la vigencia del Cupón.
- I7. Módulo de cupones valida la condición de uso previo del Cupón.
- I8. Médico tratante asigna digitalmente una unidad de Cupón disponible al Paciente.
- I9. Gerente médico solicita la creación conjunta de la cantidad de Cupones indicada con el descuento porcentual definido.
- I10. Gerente médico asigna una cantidad disponible del grupo de Cupones por descuento a un Médico tratante registrado.
- I11. Paciente aplica el Cupón al Pago particular cuando dispone de uno.
- I12. El sistema solicita al Módulo de cupones la creación conjunta de la cantidad de unidades indicada por Gerente médico.
- I13. El sistema muestra los grupos de Cupones disponibles por descuento porcentual.
- I14. El sistema registra la cantidad de Cupones asignada a un Médico tratante elegido de la lista interna.
- I15. El sistema deja disponible al Paciente la unidad de Cupón asignada digitalmente.
- I16. El sistema reduce en una unidad la disponibilidad de Cupones del Médico tratante al asignar esa unidad al Paciente.
- I17. Gerente médico indica la cantidad de Cupones que genera conjuntamente.
- I18. Gerente médico selecciona al Médico tratante registrado de la lista interna.
- I19. Gerente médico elige el grupo por descuento y la cantidad disponible que asigna al Médico tratante.
- I20. Módulo de cupones genera conjuntamente la cantidad de unidades de Cupón solicitada.
Pendiente: P-07: definir límites de generación y asignación, soporte adicional de importe fijo, combinación con Obra social y agrupación con igual descuento y distintas vigencias. El descuento porcentual está confirmado. El QR sigue siendo deseable.

Trazabilidad: [F3: seg. 091-092] [F4: §§5-7] [F3: seg. 092, línea 601]

Trazabilidad de la revisión: D-19; PO-20261021 §10; CT-06 y CT-07; P-07.

Trazabilidad de la revisión: D-19; PO-20261021 §10; sin consulta al Ministerio.

Trazabilidad de la revisión: D-19; PO-20261021 §10.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O30 Turno de extracción

Tipo: Objeto | Contexto: Centro de extracción | Estado de consolidación: Firme

**Noción**

Reserva para realizar la extracción de una Muestra en un Centro de extracción. Solo se habilita después del Pago o de una Autorización de obra social Autorizada. Se ofrece en intervalos de 15 minutos, de lunes a viernes entre las 9 y las 18, sin feriados. En cada Centro de extracción se atiende a una persona por Turno de extracción. [F3: seg. 025]


**Impactos**

- I1. Paciente reserva el Turno de extracción.
- I2. El sistema entrega la Orden de extracción después de la reserva del Turno de extracción.
- I3. El sistema entrega el Consentimiento informado después de la reserva del Turno de extracción.
- I4. Paciente cancela el Turno de extracción sin penalidad.
- I5. El sistema habilita la reserva del Turno de extracción después del Pago.
- I6. El sistema habilita la reserva del Turno de extracción cuando la Autorización de obra social está Autorizada.
- I7. Paciente reserva el Turno de extracción después del Pago o de la Autorización de obra social.
- I8. Paciente reserva el Turno de extracción del Estudio de exoma clínico.
- I9. Tutor reserva el Turno de extracción del Paciente menor.
- I10. El sistema devuelve el Estudio de exoma clínico a Por pagar al constatar cantidad de inasistencias > 5.
- I11. El sistema bloquea la continuación del circuito por la habilitación económica anterior al devolver el Estudio a pago.
Trazabilidad: [F3: seg. 023-025, 042, 045, 064, 125] [F4: §3]

Trazabilidad de la revisión: D-16; PO-20261021 §7; P-10.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O31 Orden de extracción

Tipo: Objeto | Contexto: Turno de extracción | Estado de consolidación: Firme

**Noción**

Documento disponible para el Paciente después de obtener un Turno de extracción. Incluye fecha, hora e indicación de que no se requiere preparación especial.


**Impactos**

- I1. Paciente descarga la Orden de extracción desde la plataforma.
- I2. El sistema entrega la Orden de extracción después de la reserva del Turno de extracción.
Trazabilidad: [F3: seg. 064] [F4: §3]


### O32 Consentimiento informado

Tipo: Objeto | Contexto: Extracción de Muestra | Estado de consolidación: Firme

**Noción**

Documento en papel que debe imprimirse, completarse y firmarse. No queda almacenado en El sistema. Cuando el Paciente es menor lo firma el Tutor.


**Impactos**

- I1. Paciente firma el Consentimiento informado en papel cuando es mayor de edad.
- I2. Tutor firma el Consentimiento informado en papel cuando el Paciente es menor.
- I3. El sistema entrega el Consentimiento informado después de la reserva del Turno de extracción.
- I4. Tutor firma el Consentimiento informado del Paciente menor en papel.
Trazabilidad: [F3: seg. 064, 112] [F4: §§3,8]


### O33 Muestra

Tipo: Objeto | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

Estados y condiciones: Listo para retirar; En transporte al laboratorio central; Recibida en laboratorio central; En viaje a la Facility de secuenciación; Siendo procesado en la Facility de secuenciación. Condición de aptitud: Muestra insuficiente.

**Noción**

Muestra de sangre extraída al Paciente para realizar el Estudio de exoma clínico. Se registra la cantidad de mililitros del tubo. Una Muestra con menos de 2 ml requiere Remuestrear.


**Impactos**

- I1. Centro de extracción toma la Muestra de sangre del Paciente.
- I2. Transportista recoge la Muestra del Centro de extracción.
- I3. FedEx transporta las Muestras del Sample set hacia la Facility de secuenciación.
- I4. El sistema conserva el volumen registrado de la Muestra.
- I5. El sistema actualiza la Muestra a Listo para retirar al recibir el aviso automático de extracción.
- I6. Bot de mensajería del laboratorio transmite automáticamente el aviso de disponibilidad de la Muestra a El sistema.
- I7. Centro de extracción comunica automáticamente la disponibilidad de la Muestra para su retiro mediante el Bot de mensajería del laboratorio.
- I8. Transportista recoge las Muestras en los Centros de extracción de la Orden del día.
- I9. Transportista registra la recogida de las Muestras.
- I10. Transportista transporta las Muestras hacia el Laboratorio central.
- I11. Transportista entrega las Muestras en el Laboratorio central.
- I12. Transportista registra la llegada de las Muestras al Laboratorio central.
- I13. El sistema actualiza el estado de la Muestra ante un evento definido.
- I14. El sistema forma o completa automáticamente Sample sets con las Muestras recibidas y disponibles al registrarse su llegada al Laboratorio central.
- I15. El sistema prepara el Sample set con las Muestras disponibles cuando corresponde a Pompe urgente.
- I16. El sistema impide la incorporación de nuevas Muestras al Sample set sellado.
- I17. Facility de secuenciación recibe las Muestras del Sample set.
- I18. Facility de secuenciación procesa las Muestras del Sample set.
- I19. El sistema conserva el origen de cada Muestra incorporada a un Sample set.
- I20. El sistema combina Muestras recibidas de distintos Transportistas en un Sample set.
- I21. El sistema presenta al Administrativo los Sample sets generados automáticamente.
Pendiente: Se desconoce el actor que consigna la cantidad de mililitros de la Muestra. El sistema conserva el valor registrado sin atribuir la carga.

Trazabilidad: [F3: seg. 033, 040-044, 059, 072-074, 117] [F4: §§3,7]

Trazabilidad de la revisión: D-18; PO-20261021 §9; P-24; CT-04 y CT-05.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O34 Orden del día

Tipo: Objeto | Contexto: Transportista | Estado de consolidación: Firme

**Noción**

Recorrido diario asignado a un Transportista. Contiene los Centros de extracción por los que debe pasar dentro de su provincia. Su orden queda fijo una vez establecido.


**Impactos**

- I1. Transportista recibe la Orden del día.
- I2. Transportista sigue el recorrido fijo de la Orden del día.
- I3. El sistema pone a disposición del Transportista la Orden del día.
- I4. Transportista recoge las Muestras en los Centros de extracción de la Orden del día.
Trazabilidad: [F3: seg. 072-073, 125] [F4: §3]


### O35 Sample set

Tipo: Objeto | Contexto: Envío de Muestras | Estado de consolidación: Firme

Sinónimos: Lote

Estados y condiciones: Sample set incompleto; Sample set completo; Sample set sellado; En viaje a la Facility de secuenciación. Cantidad, cierre y localización son dimensiones diferenciadas.

**Noción**

Agrupación logística de Muestras que serán enviadas juntas a la Facility de secuenciación. Normalmente se completa con diez Muestras. La llegada registrada dispara su formación o completado sin intervención del Administrativo. Puede reunir Muestras de distintos Transportistas y conserva el origen de cada una. El sistema presenta al Administrativo los lotes ya generados. El orden de asignación y la elección entre varios lotes incompletos son pendientes (P-24); no se impone un único lote abierto. Si no se completa y no contiene un Estudio con condición Pompe urgente, espera al día siguiente. Un Sample set sellado no se vuelve a abrir para agregar nuevas Muestras. Los resultados continúan siendo individuales por Estudio de exoma clínico.


**Impactos**

- I1. El sistema forma o completa automáticamente Sample sets con las Muestras recibidas y disponibles al registrarse su llegada al Laboratorio central.
- I2. El sistema genera el CSV para el Ministerio de Salud cuando el Sample set está en condiciones de envío.
- I3. Administrativo del laboratorio central programa el retiro de FedEx del Sample set.
- I4. FedEx retira el Sample set del Laboratorio central.
- I5. El sistema prepara el Sample set con las Muestras disponibles cuando corresponde a Pompe urgente.
- I6. El sistema impide la incorporación de nuevas Muestras al Sample set sellado.
- I7. Ministerio de Salud recibe el CSV del Sample set.
- I8. El sistema recibe el evento de retiro del Sample set desde FedEx.
- I9. El sistema actualiza el estado del Sample set ante un evento definido.
- I10. El sistema actualiza el Estudio de exoma clínico a En viaje a la Facility de secuenciación cuando FedEx confirma el retiro de su Sample set.
- I11. El sistema asocia la Autorización del Ministerio al Sample set.
- I12. El sistema genera el CSV del Sample set.
- I13. El sistema envía el CSV del Sample set al Ministerio de Salud.
- I14. El sistema asocia el CSV del Sample set a los Estudios de exoma clínico incluidos.
- I15. FedEx recibe la programación del retiro del Sample set.
- I16. FedEx impacta la URL proporcionada para confirmar el retiro del Sample set.
- I17. FedEx transporta las Muestras del Sample set hacia la Facility de secuenciación.
- I18. Facility de secuenciación recibe las Muestras del Sample set.
- I19. Facility de secuenciación procesa las Muestras del Sample set.
- I20. El sistema conserva el origen de cada Muestra incorporada a un Sample set.
- I21. El sistema combina Muestras recibidas de distintos Transportistas en un Sample set.
- I22. El sistema presenta al Administrativo los Sample sets generados automáticamente.
Trazabilidad: [F3: seg. 035, 038, 073, 109-120] [F4: §§3-4,8]

Trazabilidad de la revisión: D-18; PO-20261021 §9; P-24; CT-04 y CT-05.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O36 Autorización del Ministerio

Tipo: Objeto | Contexto: Sample set | Estado de consolidación: Firme

**Noción**

PDF devuelto por el Ministerio de Salud para respaldar el envío de las Muestras de un Sample set a la Facility de secuenciación.


**Impactos**

- I1. El sistema asocia la Autorización del Ministerio al Sample set.
- I2. El sistema asocia la Autorización del Ministerio a los Estudios de exoma clínico incluidos.
- I3. Ministerio de Salud devuelve la Autorización del Ministerio en PDF.
- I4. El sistema recibe la Autorización del Ministerio.
Trazabilidad: [F3: seg. 085-089] [F4: §3]


### O37 Datos crudos

Tipo: Objeto | Contexto: Resultado del procesamiento en la Facility de secuenciación | Estado de consolidación: Firme

**Noción**

Información devuelta por Facility de secuenciación después del procesamiento de las Muestras. Para el desarrollo puede simularse como texto compuesto por A, C, T y G.


**Impactos**

- I1. El sistema actualiza el estado del Estudio de exoma clínico a Datos crudos recibidos desde la Facility de secuenciación.
- I2. Bioinformático registra las Variantes genéticas encontradas después del análisis de los Datos crudos.
- I3. Bioinformático analiza los Datos crudos mediante el pipeline externo a El sistema.
- I4. Bioinformático analiza los Datos crudos del ADN del Paciente mediante su pipeline externo.
- I5. Bioinformático reutiliza los Datos crudos del Exoma para el Reanálisis de otros Genes.
- I6. Bioinformático compara los Datos crudos del ADN con el Genoma de referencia mediante su pipeline externo.
- I7. El sistema asocia los Datos crudos al Estudio de exoma clínico.
- I8. El sistema genera el Aviso de recepción de Datos crudos para los Bioinformáticos.
- I9. Facility de secuenciación devuelve los Datos crudos individuales de cada Estudio de exoma clínico.
- I10. Facility de secuenciación obtiene los Datos crudos del ADN del Paciente durante su procesamiento.
- I11. Facility de secuenciación devuelve los Datos crudos del Exoma del Paciente.
Trazabilidad: [F3: seg. 053-055] [F4: §3] [A2]


### O38 Resultado del estudio

Tipo: Objeto | Contexto: Informe | Estado de consolidación: Firme

**Noción**

Resultado consignado en el Informe del Estudio de exoma clínico. La fuente indica que puede ser positivo o negativo y que el Informe puede identificar la Variante genética encontrada. La ausencia de Variantes genéticas encontradas no impide finalizar el análisis ni disponer del Informe; no se define una inferencia automática de diagnóstico en el core.


**Impactos**

- I1. El sistema incorpora el Resultado del estudio al Informe.
- I2. Bioinformático consigna el Resultado del estudio al finalizar su análisis, incluso cuando no encuentra Variantes genéticas en los Genes analizados.
Trazabilidad: [F3: seg. 019-020] [F3: seg. 053-055, 070, 079]


### O39 Informe

Tipo: Objeto | Contexto: Finalización del Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Documento PDF generado con una plantilla y disponible en la plataforma. Contiene el Resultado del estudio y la Variante genética encontrada cuando corresponde.


**Impactos**

- I1. El sistema genera el Informe PDF con la plantilla disponible.
- I2. El sistema publica el Informe en la plataforma.
- I3. El sistema envía un Aviso de disponibilidad del Informe al Médico tratante.
- I4. El sistema envía un Aviso de disponibilidad del Informe al Paciente.
- I5. Paciente descarga el Informe desde la plataforma.
- I6. El sistema asocia el Informe individual al Estudio de exoma clínico.
- I7. El sistema incorpora las Variantes genéticas consignadas al Informe.
- I8. El sistema incorpora el Resultado del estudio al Informe.
- I9. El sistema genera el Aviso de disponibilidad del Informe.
- I10. Paciente descarga el Informe.
- I11. Tutor consulta el Informe del Paciente menor.
Trazabilidad: [F3: seg. 019-020, 039] [F4: §3]


### O40 Historial de estudios

Tipo: Objeto | Contexto: Paciente | Estado de consolidación: Firme

**Noción**

Conjunto de Estudios de exoma clínico realizados o solicitados para un Paciente.


**Impactos**

- I1. Paciente consulta el Historial de estudios.
- I2. El sistema asocia cada Estudio de exoma clínico al Historial de estudios del Paciente.
- I3. Médico tratante consulta el acceso denominado Estudios de mis pacientes.
Trazabilidad: [F3: seg. 016, 029-030] [F4: §§2,4]

Trazabilidad de la revisión: D-15; PO-20261021 §6; sin cambio de permisos.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### O41 Aviso

Tipo: Objeto | Contexto: Notificaciones del sistema | Estado de consolidación: Firme en mail; lista interna solicitada

**Noción**

Comunicación generada para informar a un usuario sobre un evento o tarea relevante. Las fuentes establecen el correo electrónico como canal y contemplan una lista de avisos dentro del sistema.


**Impactos**

- I1. El sistema genera el Aviso de disponibilidad del Informe.
- I2. El sistema genera el Aviso de recepción de Datos crudos para los Bioinformáticos.
- I3. El sistema muestra los Avisos internos disponibles en la plataforma cuando se incorpora esa modalidad.
- I4. El sistema envía un Aviso de disponibilidad del Informe al Médico tratante.
- I5. El sistema envía un Aviso de disponibilidad del Informe al Paciente.
- I6. El sistema notifica al Paciente la Autorización de obra social favorable.
Pendiente: Los correos electrónicos son firmes; la lista de avisos internos aparece como deseable en la entrevista, aunque la destilación la contempla.

Trazabilidad: [F3: seg. 015, 019, 039, 054, 127] [F4: §§3-4,6]


### O42 Especialidad médica

Tipo: Objeto | Estado de consolidación: Firme

**Noción**

Área de ejercicio profesional declarada por el Médico tratante. Un Médico tratante puede declarar varias Especialidades médicas seleccionadas de un catálogo estandarizado.


**Impactos**

- I1. Médico tratante selecciona sus Especialidades médicas del catálogo estandarizado.
Trazabilidad: [F3: seg. 049-050]


### O43 Datos de usuario

Tipo: Objeto | Estado de consolidación: Firme en datos; altas de otros roles pendientes

**Noción**

Datos identificatorios y de contacto registrados para un usuario. Para el Médico tratante comprenden matrícula, especialidades, nombre, apellido, teléfono y correo electrónico. Para el Administrativo del laboratorio central y el Bioinformático comprenden nombre, apellido, teléfono y correo electrónico.


**Impactos**

- I1. Médico tratante registra sus Datos de usuario.
- I2. Administrativo del laboratorio central registra sus Datos de usuario.
- I3. El sistema conserva los Datos de usuario.
Pendiente: P-09: La definición de quién da de alta los restantes roles continúa abierta.

Trazabilidad: [F3: seg. 048-051, 054, 070, 097-099]


### O44 Registro temporal

Tipo: Objeto | Estado de consolidación: Firme en la necesidad; detalle pendiente

**Noción**

Información sobre los tiempos del proceso necesaria para analizar demoras y cuellos de botella. El tablero gerencial está fuera del alcance actual.


**Impactos**

- I1. El sistema conserva el Registro temporal de los eventos del proceso.
Pendiente: P-15: Deben precisarse los eventos temporales, las métricas y su granularidad con el Product Owner; no se fijan umbrales ni plazos nuevos.

Trazabilidad: [F3: seg. 056] [CONTEXTO_DOMINIO: No funcionales]


### O45 CSV del Sample set

Tipo: Objeto | Estado de consolidación: Firme

**Noción**

Archivo con la lista de Pacientes cuyas Muestras integran el Sample set para la autorización de envío.


**Impactos**

- I1. El sistema genera el CSV del Sample set.
- I2. El sistema envía el CSV del Sample set al Ministerio de Salud.
- I3. Ministerio de Salud recibe el CSV del Sample set.
- I4. El sistema asocia el CSV del Sample set a los Estudios de exoma clínico incluidos.
Trazabilidad: [F3: seg. 085-089]


### O46 Información familiar

Tipo: Objeto | Contexto: Datos de origen del Familiograma | Estado de consolidación: Firme y opcional


**Noción**

Información de familiares del Paciente, con parentesco, nombre, Síntomas y diagnóstico conocido. Es distinta del PDF generado. Agregar un pariente modifica el origen del Familiograma.


**Impactos**

- I1. Médico tratante modifica la Información familiar del Paciente.
- I2. El sistema detecta la desactualización del Familiograma después de modificar la Información familiar.
- I3. El sistema solicita al Módulo de familiograma un nuevo Familiograma a partir de la Información familiar actual.
- I4. El sistema presenta como actual el Familiograma obtenido para la Información familiar vigente.
Pendiente: P-20; consulta inmediata o al solicitar visualización. Marca o versiones es CT-01, no tecnología obligatoria.

Trazabilidad: [PO-20261021 §2] [D-11] [LEL v3.1 O22, p. 22]


### O47 Bandeja de actividades pendientes

Tipo: Objeto | Contexto: Pantalla inicial del Administrativo del laboratorio central | Estado de consolidación: Firme; catálogo pendiente


**Noción**

Vista de las acciones pendientes agrupadas por tipo con cantidades y acceso a sus elementos, al detalle del Estudio y su circuito. No corresponde al Administrador general. No modifica la automatización del Ministerio ni del armado de lotes.


**Impactos**

- I1. El sistema muestra las actividades pendientes del Administrativo agrupadas por tipo con sus cantidades.
- I2. El sistema permite al Administrativo acceder a los elementos de cada grupo de actividades pendientes.
- I3. Administrativo del laboratorio central consulta su bandeja inicial de actividades pendientes.
- I4. Administrativo del laboratorio central accede desde un grupo pendiente al detalle del Estudio y su circuito.
Pendiente: P-23; catálogo, compartida o individual e intervención ministerial. Sin reparto, prioridades ni vencimientos supuestos.

Trazabilidad: [PO-20261021 §8] [D-17]


## Símbolos tipo Verbo

### V01 Dar de alta Paciente

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Registrar un Paciente para permitir posteriormente la solicitud de un Estudio de exoma clínico.


**Impactos**

- Paso 1: Médico tratante registra el DNI, nombre, apellido, fecha de nacimiento, teléfono y correo electrónico del Paciente.
- Paso 2: Médico tratante registra el resumen de historia clínica del Paciente.
- Paso 3: Médico tratante registra los Síntomas del Paciente con terminología SNOMED.
- Paso 4: El sistema consulta la API de patologías a partir de los Síntomas registrados.
- Paso 5: API de patologías a partir de síntomas devuelve la Patología sospechada.
- Paso 6: El sistema autocompleta el Diagnóstico presuntivo con la Patología sospechada recibida.
- Paso 7: Médico tratante registra el Tipo de sospecha del Paciente.
- Paso 8: El sistema valida la completitud de los datos obligatorios del Paciente.
- Paso 9: El sistema valida el Diagnóstico presuntivo mediante el Síntoma cardinal o al menos dos Síntomas secundarios.
- Paso 10: El sistema registra al Paciente.
- Paso 11: El sistema envía las credenciales iniciales del Paciente por correo electrónico.
- Paso 12: Paciente cambia la contraseña inicial en su primer acceso.
Alternativas: información familiar y Familiograma en ESC-04, ESC-65 y ESC-66; validaciones separadas en ESC-03, ESC-35, ESC-51 y ESC-52. No se fija el comportamiento del caso familiar asintomático (ESC-38; P-01, P-19).

Pendiente: Confirmar cómo se aplica la validación de síntomas a una Sospecha familiar sin síntomas.

Trazabilidad: [F3: seg. 027, 030-032, 067, 103-104] [F4: §3]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### V02 Dar de alta Estudio de exoma clínico

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Registrar un Estudio de exoma clínico solicitado por un Médico tratante.


**Impactos**

- Paso 1: Médico tratante selecciona al Paciente.
- Paso 2: El sistema incorpora las Patologías sospechadas obtenidas mediante la API a partir de los Síntomas.
- Paso 3: El sistema consulta a Bioinformática API los Genes de todas las Patologías incluidas.
- Paso 4: Bioinformática API informa los Genes asociados a las Patologías incluidas.
- Paso 5: El sistema incluye todos los Genes obligatorios por Patología.
- Paso 6: El sistema impide desmarcar los Genes requeridos por las Patologías incluidas.
- Paso 7: El sistema comprueba la integridad de los Genes obligatorios antes de guardar el Estudio.
- Paso 8: El sistema registra el Estudio de exoma clínico.
- Paso 9: El sistema establece el estado Creado.
Alternativas: Genes adicionales en ESC-53 y ESC-55; solicitud global completa de Hallazgos secundarios en ESC-54 y ESC-55; exclusión en ESC-67; integridad derivada CT-02 en ESC-68. Cambios de Patologías: operación pendiente P-21.

Trazabilidad: [F3: seg. 014, 017, 029, 032] [F4: §3]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### V03 Emitir Presupuesto

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Determinar y registrar el importe de un Estudio de exoma clínico.


**Impactos**

- Paso 1: Administrativo del laboratorio central consulta el Estudio de exoma clínico.
- Paso 2: Administrativo del laboratorio central calcula el Presupuesto de USD 500 para hasta cinco Genes y USD 30 por cada Gen adicional.
- Paso 3: Administrativo del laboratorio central emite el Presupuesto.
- Paso 4: El sistema presenta el Presupuesto al Paciente.
Trazabilidad: [F3: seg. 014, 021-022, 080-081] [F4: §3]


### V04 Pagar Estudio de exoma clínico

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Registrar el Pago particular de un Estudio de exoma clínico para habilitar el Turno de extracción.


**Impactos**

- Paso 1: Paciente consulta el Presupuesto del Estudio de exoma clínico.
- Paso 2: Paciente presenta el Cupón durante el Pago particular cuando dispone de uno.
- Paso 3: El sistema consulta al Módulo de cupones la vigencia del Cupón presentado.
- Paso 4: Módulo de cupones informa la vigencia del Cupón presentado.
- Paso 5: Módulo de cupones informa la condición de uso previo del Cupón presentado.
- Paso 6: El sistema aplica el descuento del Cupón cuando el Módulo de cupones lo considera válido.
- Paso 7: Paciente confirma el Pago particular simulado en una única operación.
- Paso 8: El sistema registra el Pago particular en el Registro financiero.
- Paso 9: El sistema comunica al Módulo de cupones la utilización del Cupón después del Pago, cuando corresponde.
- Paso 10: Módulo de cupones vence el Cupón utilizado después del Pago, cuando corresponde.
- Paso 11: El sistema habilita la reserva del Turno de extracción después del Pago.
Pendiente: P-13: Falta definir la denominación del estado del Estudio ya pagado que todavía no tiene Turno; no debe continuar describiéndose como pendiente de Pago.

Trazabilidad: [F3: seg. 021-023, 045-046, 091-092] [F4: §3]


### V05 Gestionar Autorización de obra social

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Obtener y registrar la decisión de una Obra social sobre la cobertura de un Estudio de exoma clínico.


**Impactos**

- Paso 1: Administrativo del laboratorio central gestiona la autorización del Estudio de exoma clínico por teléfono ante la Obra social.
- Paso 2: Obra social comunica la decisión sobre la solicitud de autorización del Estudio de exoma clínico.
- Paso 3: Administrativo del laboratorio central registra la decisión de Autorización de obra social.
- Paso 4: El sistema reconoce la Autorización de obra social Autorizada como autorizada y pagada.
- Paso 5: El sistema habilita la reserva del Turno de extracción cuando la Autorización de obra social está Autorizada.
Trazabilidad: [F3: seg. 045, 078] [F4: §3]


### V06 Presentar Reclamo de obra social

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Continuar la gestión de cobertura después del rechazo de una Autorización de obra social.


**Impactos**

- Paso 1: Paciente gestiona directamente el Reclamo de obra social ante Obra social.
Alcance confirmado D-20. No se especifican intermediación administrativa, canal, carga de PDF, endpoint ni respuesta de reautorización (P-25). La autorización inicial conserva V05.

Trazabilidad: [F3: seg. 045, 047-048] [F4: §3]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### V07 Sacar Turno de extracción

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Reservar una fecha y hora para obtener una Muestra.


**Impactos**

- Paso 1: Paciente consulta el mapa de Centros de extracción.
- Paso 2: Paciente selecciona un Centro de extracción.
- Paso 3: Paciente selecciona un horario disponible de 15 minutos dentro de lunes a viernes de 9 a 18, excluidos los feriados.
- Paso 4: El sistema registra el Turno de extracción.
- Paso 5: El sistema genera la Orden de extracción.
- Paso 6: El sistema pone a disposición el Consentimiento informado.
Trazabilidad: [F3: seg. 023-025, 064, 125] [F4: §3]


### V08 Cancelar Turno de extracción

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Dejar sin efecto un Turno de extracción sin penalidad.


**Impactos**

- Paso 1: Paciente cancela el Turno de extracción.
- Paso 2: El sistema registra la cancelación del Turno de extracción.
- Paso 3: El sistema mantiene el Pago del Estudio de exoma clínico sin penalidad por la cancelación.
Pendiente: P-14: Completar la trazabilidad del Estudio después de cancelación, inasistencia y durante logística, Remuestreo y Reanálisis; no se asignan nombres de estado nuevos.

Trazabilidad: [F3: seg. 042] [F4: §3]


### V09 Tomar Muestra

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Obtener la Muestra de sangre necesaria para el Estudio de exoma clínico.


**Impactos**

- Paso 1: Centro de extracción obtiene la Muestra de sangre del Paciente.
- Paso 2: El sistema conserva la cantidad de mililitros registrada de la Muestra.
- Paso 3: Centro de extracción comunica automáticamente la disponibilidad de la Muestra mediante el Bot de mensajería del laboratorio.
- Paso 4: Bot de mensajería del laboratorio transmite automáticamente el aviso de disponibilidad de la Muestra.
- Paso 5: El sistema actualiza el estado del Estudio de exoma clínico a Listo para retirar.
- Paso 6: El sistema actualiza la Muestra a Listo para retirar al recibir el aviso automático de extracción.
Pendiente: No se identifica quién suministra o registra el dato de mililitros; solo está confirmado que debe quedar registrado.

Trazabilidad: [F3: seg. 033, 059, 064, 074] [F4: §§3,7] [F3: seg. 074, 130]


### V10 Recoger Muestra

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Retirar una Muestra del Centro de extracción para trasladarla al Laboratorio central.


**Impactos**

- Paso 1: Transportista consulta la Orden del día.
- Paso 2: Transportista recorre los Centros de extracción en el orden indicado por la Orden del día.
- Paso 3: Transportista recoge las Muestras del Centro de extracción.
- Paso 4: Transportista registra la recogida de las Muestras.
- Paso 5: El sistema actualiza el estado de las Muestras a En transporte al laboratorio central.
Trazabilidad: [F3: seg. 072-074] [F4: §3]


### V11 Registrar llegada de Muestras

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Registrar que las Muestras transportadas llegaron al Laboratorio central.


**Impactos**

- Paso 1: Transportista entrega las Muestras en el Laboratorio central.
- Paso 2: Transportista registra la llegada de las Muestras.
- Paso 3: El sistema actualiza el estado de las Muestras a Recibida en laboratorio central.
- Paso 4: El sistema inicia el armado de Sample sets con las Muestras recibidas.
Trazabilidad: [F3: seg. 072-073] [F4: §3]


### V12 Armar Sample set

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Agrupar Muestras recibidas en el Laboratorio central para su envío conjunto a la Facility de secuenciación.


**Impactos**

- Paso 1: Transportista registra la llegada de las Muestras al Laboratorio central.
- Paso 2: El sistema identifica las Muestras recibidas y disponibles para formar o completar Sample sets.
- Paso 3: El sistema agrupa automáticamente las Muestras en Sample sets no sellados con capacidad normal de diez.
- Paso 4: El sistema conserva el origen de cada Muestra del Sample set.
- Paso 5: El sistema presenta al Administrativo los Sample sets ya generados.
Alternativas: completo ESC-20; incompleto ESC-44; Pompe urgente ESC-45; 32 Muestras ESC-71; distintos Transportistas ESC-72. No se exige abrir la pantalla para disparar el armado. Selección entre lotes: P-24. Integridad derivada: CT-04 y CT-05.

Trazabilidad: [F3: seg. 035, 073, 109-114] [F4: §§3-4]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### V13 Obtener Autorización del Ministerio

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Obtener la autorización requerida para enviar un Sample set a la Facility de secuenciación.


**Impactos**

- Paso 1: El sistema genera el archivo CSV con los Pacientes del Sample set apto para envío.
- Paso 2: El sistema envía el CSV al Ministerio de Salud.
- Paso 3: Ministerio de Salud devuelve la Autorización del Ministerio en formato PDF.
- Paso 4: El sistema asocia la Autorización del Ministerio al Sample set.
- Paso 5: El sistema asocia la Autorización del Ministerio a los Estudios de exoma clínico comprendidos en el Sample set.
- Paso 6: El sistema asocia el CSV del Sample set a los Estudios de exoma clínico incluidos.
Trazabilidad: [F3: seg. 085-089] [F4: §3]


### V14 Programar retiro de FedEx

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Coordinar el retiro de un Sample set que será enviado a la Facility de secuenciación.


**Impactos**

- Paso 1: Administrativo del laboratorio central registra la fecha de retiro del Sample set.
- Paso 2: Administrativo del laboratorio central registra la hora de retiro del Sample set entre las 9 y las 18.
- Paso 3: Administrativo del laboratorio central proporciona la URL del Sample set a FedEx.
- Paso 4: FedEx impacta la URL del Sample set al efectuar el retiro.
- Paso 5: El sistema actualiza el estado del Sample set a En viaje a la Facility de secuenciación.
- Paso 6: El sistema actualiza el estado de las Muestras del Sample set a En viaje a la Facility de secuenciación.
- Paso 7: El sistema actualiza el Estudio de exoma clínico a En viaje a la Facility de secuenciación cuando FedEx confirma el retiro de su Sample set.
Trazabilidad: [F3: seg. 117-123] [F4: §3] [A2]


### V15 Recibir Datos crudos

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Registrar que Facility de secuenciación devolvió la información necesaria para iniciar el análisis bioinformático.


**Impactos**

- Paso 1: Facility de secuenciación devuelve los Datos crudos individuales de cada Estudio de exoma clínico.
- Paso 2: El sistema asocia los Datos crudos al Estudio de exoma clínico correspondiente.
- Paso 3: El sistema actualiza el estado del Estudio de exoma clínico a Datos crudos recibidos desde la Facility de secuenciación.
- Paso 4: El sistema envía un Aviso de disponibilidad de Datos crudos a los Bioinformáticos.
Trazabilidad: [F3: seg. 053-055, 075-076] [F4: §3] [A2]


### V16 Tomar Estudio para análisis

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Asignar de hecho un Estudio de exoma clínico pendiente a un Bioinformático.


**Impactos**

- Paso 1: Bioinformático consulta la lista de Estudios de exoma clínico con Datos crudos recibidos desde la Facility de secuenciación.
- Paso 2: Bioinformático selecciona el Estudio de exoma clínico pendiente.
- Paso 3: El sistema registra la asignación del Estudio de exoma clínico al Bioinformático.
- Paso 4: El sistema actualiza el estado del Estudio de exoma clínico a En análisis de un bioinformático.
- Paso 5: Bioinformático registra las Variantes genéticas encontradas después del análisis externo, cuando encuentra alguna.
Trazabilidad: [F3: seg. 054-055, 075-076] [F4: §3] [A2]


### V17 Registrar Variantes genéticas

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Registrar las Variantes genéticas encontradas por el Bioinformático para los Genes solicitados.


**Impactos**

- Paso 1: Bioinformático selecciona el Gen del Estudio de exoma clínico.
- Paso 2: Bioinformática API informa las Variantes genéticas correspondientes al Gen seleccionado.
- Paso 3: Bioinformático selecciona las Variantes genéticas encontradas.
- Paso 4: Bioinformático registra las Variantes genéticas encontradas en el Estudio de exoma clínico.
- Paso 5: Bioinformática API informa la Clasificación de variante correspondiente.
Trazabilidad: [F3: seg. 053-055, 079, 106-107] [F4: §3]


### V18 Informar Estudio

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Publicar el resultado final del Estudio de exoma clínico para el Médico tratante y el Paciente.


**Impactos**

- Paso 1: El sistema genera el Informe PDF sobre la plantilla disponible.
- Paso 2: El sistema publica el Informe en la plataforma.
- Paso 3: El sistema envía el Aviso de disponibilidad del Informe al Médico tratante.
- Paso 4: El sistema envía el Aviso de disponibilidad del Informe al Paciente.
- Paso 5: El sistema actualiza el estado del Estudio de exoma clínico a Informado.
Trazabilidad: [F3: seg. 019-020, 039] [F4: §3]


### V19 Remuestrear

Tipo: Verbo | Estado de consolidación: Firme


**Noción**

Objetivo: Obtener una nueva Muestra para el mismo Estudio de exoma clínico. Se requiere por volumen menor de 2 ml o por una Muestra inutilizable, conforme a los segmentos 040-044 y 059. La detección y los procesos internos de la Facility de secuenciación no se modelan.


**Impactos**

- Paso 1: El sistema habilita un nuevo Turno de extracción para el mismo Estudio de exoma clínico.
- Paso 2: El sistema envía el Aviso de Remuestreo al Paciente.
- Paso 3: El sistema envía el Aviso de Remuestreo al Médico tratante.
- Paso 4: Paciente reserva el nuevo Turno de extracción.
- Paso 5: Centro de extracción obtiene una nueva Muestra del Paciente.
- Paso 6: El sistema asocia la nueva Muestra al mismo Estudio de exoma clínico.
- Paso 7: El sistema conserva el Pago original sin cobrar nuevamente el Remuestreo.
Pendiente: P-17: Debe precisarse quién comunica la invalidez de una Muestra y en qué punto del circuito; el segmento 038 excluye modelar problemas internos de la Facility de secuenciación.

Trazabilidad: [F3: seg. 040-044, 059] [F4: §3]


### V20 Reanalizar

Tipo: Verbo | Estado de consolidación: Firme como funcionalidad; costo pendiente


**Noción**

Objetivo: Analizar otros Genes utilizando la información del Exoma ya obtenida, sin realizar una nueva extracción.


**Impactos**

- Paso 1: Bioinformático reutiliza los Datos crudos previamente obtenidos del Estudio de exoma clínico.
- Paso 2: Bioinformático analiza nuevos Genes del mismo Exoma mediante el pipeline externo.
- Paso 3: El sistema conserva el vínculo del Reanálisis con el Estudio de exoma clínico existente.
- Paso 4: El sistema mantiene la reutilización de Datos crudos sin solicitar una nueva Muestra.
Pendiente: El cobro del Reanálisis no está definido.

Pendiente: La fuente confirma nuevos Genes y reutilización del Exoma; no fija quién inicia o selecciona los Genes del Reanálisis ni su costo.

Pendiente: P-14: Falta definir el estado del Estudio durante el Reanálisis y el tratamiento del nuevo resultado; no se presupone un nuevo Estudio ni el reemplazo del Informe anterior.

Trazabilidad: [F3: seg. 029] [F4: §§3,7]


## Símbolos tipo Estado

### E01 Creado

Tipo: Estado | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado del Estudio de exoma clínico inmediatamente después de su alta. Entrada: alta registrada por el Médico tratante. Salida: elección de modalidad económica con Presupuesto emitido.


**Impactos y transiciones**

- I1. Desde este estado, Paciente elige modalidad particular con Presupuesto emitido; El sistema actualiza el Estudio, lleva a estado Por pagar.
- I2. Desde este estado, Paciente elige cobertura de Obra social con Presupuesto emitido; El sistema actualiza el Estudio, lleva a estado Pendiente de autorización.

**Acciones de entrada y apoyo**

- A1. Médico tratante da de alta el Estudio de exoma clínico.
- A2. El sistema actualiza el estado del Estudio de exoma clínico a Creado.
- A3. Administrativo del laboratorio central emite el Presupuesto del Estudio de exoma clínico.
Trazabilidad: [F3: seg. 034] [F4: §3]


### E02 Por pagar

Tipo: Estado | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado del Estudio de exoma clínico que requiere Pago, inicialmente por modalidad particular o por retorno confirmado tras cantidad de inasistencias > 5 (D-16). La aplicación económica a estudios con Obra social permanece pendiente (P-10). Entrada: modalidad particular elegida con Presupuesto emitido y sin Pago; también retorno a la instancia de pago por cantidad de inasistencias > 5. El historial financiero previo no se borra. Salida: Pago registrado; el estado siguiente antes del Turno está pendiente (P-13).


**Impactos y transiciones**

- I1. Desde este estado, Paciente confirma el Pago particular; El sistema conserva el Pago y habilita el Turno. El destino de trazabilidad previo a la reserva está pendiente (P-13).

**Acciones de entrada y apoyo**

- A1. El sistema actualiza el estado del Estudio de exoma clínico a Por pagar cuando corresponde a la modalidad particular.
- A2. Paciente realiza el Pago particular del Estudio de exoma clínico.
- A3. El sistema habilita la reserva del Turno de extracción después del Pago.
Pendiente: P-13: Denominación del estado entre Pago o Autorización favorable y reserva de Turno pendiente de validación; la habilitación económica sí está confirmada.

Trazabilidad: [F3: seg. 045, 062] [F4: §3]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### E03 Pendiente de autorización

Tipo: Estado | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado del Estudio de exoma clínico que utiliza cobertura de Obra social y todavía no posee una autorización favorable. Entrada: modalidad de Obra social elegida sin autorización favorable. Salida: autorización favorable registrada; denominación del estado siguiente pendiente (P-13).


**Impactos y transiciones**

- I1. Desde este estado, Administrativo del laboratorio central registra la decisión sobre la Autorización de obra social. Si es Autorizada, El sistema habilita el Turno; el destino del Estudio antes de reservar está pendiente (P-13).
- I2. Desde este estado, Administrativo del laboratorio central registra una decisión Rechazada; el Estudio continúa sin autorización favorable y sin habilitación de Turno.

**Acciones de entrada y apoyo**

- A1. El sistema actualiza el estado del Estudio de exoma clínico a Pendiente de autorización cuando corresponde a Obra social.
- A2. Administrativo del laboratorio central registra la decisión sobre la Autorización de obra social.
Pendiente: P-13: Denominación del estado entre Pago o Autorización favorable y reserva de Turno pendiente de validación; la habilitación económica sí está confirmada.

Trazabilidad: [F3: seg. 045, 078] [F4: §3]


### E04 Autorizada

Tipo: Estado | Contexto: Autorización de obra social | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado de la Autorización de obra social cuando la Obra social aprobó el Estudio de exoma clínico. Se considera equivalente a autorizado y pagado para el avance del proceso. Entrada: decisión favorable registrada. No se han definido transiciones posteriores de esta autorización.


**Impactos y transiciones**

- I1. Desde este estado, El sistema habilita el Turno de extracción del Estudio asociado. No se define otra transición de la Autorización en las fuentes.

**Acciones de entrada y apoyo**

- A1. Administrativo del laboratorio central registra la decisión Autorizada de la Autorización de obra social.
- A2. El sistema reconoce la Autorización de obra social Autorizada como autorizada y pagada.
- A3. El sistema habilita la reserva del Turno de extracción.
Trazabilidad: [F3: seg. 045, 078] [F4: §3]


### E05 Rechazada

Tipo: Estado | Contexto: Autorización de obra social | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado de la Autorización de obra social cuando la Obra social no aprobó el Estudio de exoma clínico. Entrada: decisión desfavorable registrada. Salida hacia Autorizada: nueva decisión favorable registrada, no la sola presentación del reclamo. El canal y el tratamiento del reclamo siguen pendientes (P-25).


**Impactos y transiciones**

- I1. Desde este estado, Paciente gestiona directamente el Reclamo de obra social ante Obra social; la presentación no cambia la autorización a Autorizada.
- I2. Desde este estado, Administrativo del laboratorio central registra una nueva decisión favorable de Obra social cuando la obtiene, lleva a estado Autorizada.

**Acciones de entrada y apoyo**

- A1. Administrativo del laboratorio central registra la decisión Rechazada de la Autorización de obra social.
- A2. Paciente gestiona directamente el Reclamo de obra social ante Obra social.
Trazabilidad: [F3: seg. 045, 047-048] [F4: §3]

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### E06 Turno sacado

Tipo: Estado | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado del Estudio de exoma clínico cuando el Paciente ya posee un Turno de extracción. Entrada: reserva vigente del Turno. Salida ordinaria: aviso automático de Muestra disponible. Cancelación y período posterior a inasistencia: P-14.


**Impactos y transiciones**

- I1. Desde este estado, Centro de extracción comunica automáticamente la disponibilidad de la Muestra; El sistema actualiza el Estudio, lleva a estado Listo para retirar.
- I2. Desde este estado, Paciente cancela el Turno sin penalidad; el destino del Estudio sin Turno vigente está pendiente (P-14).
- I3. Con cantidad de inasistencias <= 5 y habilitación económica vigente, Paciente reserva otro Turno; El sistema registra el nuevo Turno y establece Turno sacado.

**Acciones de entrada y apoyo**

- A1. Paciente reserva el Turno de extracción.
- A2. El sistema actualiza el estado del Estudio de exoma clínico a Turno sacado.
- A3. Centro de extracción obtiene la Muestra de sangre del Paciente.
- I4. El sistema devuelve el Estudio de exoma clínico a Por pagar al constatar cantidad de inasistencias > 5.
- I5. El sistema bloquea la continuación del circuito por la habilitación económica anterior al devolver el Estudio a pago.
Pendiente: P-14: Completar la trazabilidad del Estudio después de cancelación, inasistencia y durante logística, Remuestreo y Reanálisis; no se asignan nombres de estado nuevos.

Trazabilidad: [F3: seg. 034] [F4: §3]

Trazabilidad de la revisión: D-16; PO-20261021 §7; P-10.

Revisión 3.2: la matriz identifica la fuente de cada modificación. D-09 procede del equipo; D-10–D-20 del PO según PO-20261021. Las referencias F se conservan como antecedentes, no como evidencia de la aclaración posterior.


### E07 Listo para retirar

Tipo: Estado | Contexto: Estudio de exoma clínico / Muestra | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado registrado después de que el Centro de extracción informa que la Muestra fue obtenida y está disponible para ser recogida. Entrada: aviso automático de extracción recibido. Se actualizan Muestra y Estudio. Salida logística de la Muestra: recogida registrada; reflejo intermedio del Estudio pendiente (P-14).


**Impactos y transiciones**

- I1. Desde este estado de la Muestra, Transportista registra la recogida; El sistema actualiza la Muestra, lleva a estado En transporte al laboratorio central.

**Acciones de entrada y apoyo**

- A1. Centro de extracción comunica automáticamente la disponibilidad de la Muestra mediante el Bot de mensajería del laboratorio.
- A2. El sistema actualiza el estado del Estudio de exoma clínico a Listo para retirar.
- A3. Transportista recoge las Muestras disponibles en el Centro de extracción.
Pendiente: P-14: Completar la trazabilidad del Estudio después de cancelación, inasistencia y durante logística, Remuestreo y Reanálisis; no se asignan nombres de estado nuevos.

Trazabilidad: [F3: seg. 033-034, 074] [F4: §3]


### E08 En transporte al laboratorio central

Tipo: Estado | Contexto: Muestra | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado de una Muestra que fue recogida por el Transportista y todavía no fue entregada en el Laboratorio central. Entrada: recogida registrada. Salida: llegada al central registrada.


**Impactos y transiciones**

- I1. Desde este estado, Transportista registra la llegada; El sistema actualiza la Muestra, lleva a estado Recibida en laboratorio central.

**Acciones de entrada y apoyo**

- A1. Transportista registra la recogida de las Muestras.
- A2. El sistema actualiza el estado de las Muestras a En transporte al laboratorio central.
- A3. Transportista registra la llegada de las Muestras al Laboratorio central.
Trazabilidad: [F3: seg. 072-073] [F4: §3]


### E09 Recibida en laboratorio central

Tipo: Estado | Contexto: Muestra | Estado de consolidación: Denominación normalizada a partir de un evento firme

**Noción**

Situación que representa: Condición de una Muestra cuya llegada al Laboratorio central fue registrada por el Transportista. Entrada: llegada registrada por Transportista. Salida logística: retiro de FedEx confirmado para el lote que contiene la Muestra.


**Impactos y transiciones**

- I1. Desde este estado, El sistema incorpora la Muestra a un Sample set. La pertenencia al lote no cambia por sí sola su localización.
- I2. Desde este estado, FedEx confirma el retiro del Sample set autorizado y sellado; El sistema actualiza las Muestras incluidas, lleva a estado En viaje a la Facility de secuenciación.

**Acciones de entrada y apoyo**

- A1. Transportista registra la llegada de las Muestras al Laboratorio central.
- A2. El sistema actualiza el estado de las Muestras a Recibida en laboratorio central.
- A3. El sistema agrupa las Muestras recibidas en Sample sets.
Trazabilidad: [F3: seg. 072-073] [F4: §3]


### E10 Sample set incompleto

Tipo: Estado | Contexto: Sample set | Estado de consolidación: Firme como condición

**Noción**

Situación que representa: Condición de un Sample set que todavía no alcanzó diez Muestras. Entrada: lote con menos de diez Muestras. Salida de preparación: completar diez o cerrar por Pompe urgente con autorización. La cantidad y el cierre son dimensiones distintas.


**Impactos y transiciones**

- I1. Desde este estado, El sistema incorpora nuevas Muestras al lote no sellado hasta reunir diez, lleva a estado Sample set completo.
- I2. Desde este estado, El sistema prepara el lote con todas sus Muestras si contiene Pompe urgente. Tras obtener la autorización y producirse el cierre físico, El sistema registra el cierre, lleva a estado Sample set sellado.

**Acciones de entrada y apoyo**

- A1. El sistema mantiene el Sample set incompleto cuando contiene menos de diez Muestras.
- A2. El sistema incorpora las nuevas Muestras recibidas al Sample set no sellado.
- A3. El sistema prepara el Sample set incompleto con las Muestras disponibles cuando corresponde a Pompe urgente.
Trazabilidad: [F3: seg. 035, 109-114] [F4: §§3-4]


### E11 Sample set completo

Tipo: Estado | Contexto: Sample set | Estado de consolidación: Firme como condición

**Noción**

Situación que representa: Condición de un Sample set que alcanzó las diez Muestras requeridas para el flujo estándar. Entrada: lote con diez Muestras. Salida de preparación: cierre del paquete autorizado.


**Impactos y transiciones**

- I1. Desde este estado, El sistema obtiene la Autorización del Ministerio. Tras el cierre físico del paquete, El sistema registra el cierre, lleva a estado Sample set sellado.

**Acciones de entrada y apoyo**

- A1. El sistema registra el Sample set completo cuando reúne diez Muestras.
- A2. El sistema genera el CSV del Sample set completo para el Ministerio de Salud.
- A3. El sistema solicita la Autorización del Ministerio para el Sample set completo.
Trazabilidad: [F3: seg. 035, 085-089, 114] [F4: §3]


### E12 Sample set sellado

Tipo: Estado | Contexto: Sample set | Estado de consolidación: Firme como condición física y de negocio

**Noción**

Situación que representa: Condición de un Sample set que fue cerrado para el envío y ya no admite nuevas Muestras. El cierre no altera la cantidad de Muestras del lote: un lote urgente puede estar sellado con menos de diez. La prohibición de agregar Muestras continúa durante el envío. Entrada: cierre físico del paquete con autorización. Salida logística: retiro confirmado. El sellado se mantiene como condición física.


**Impactos y transiciones**

- I1. Desde este estado, FedEx confirma el retiro programado; El sistema actualiza el lote, lleva a estado En viaje a la Facility de secuenciación.

**Acciones de entrada y apoyo**

- A1. El sistema registra la condición de Sample set sellado.
- A2. El sistema impide la incorporación de nuevas Muestras al Sample set sellado.
- A3. Administrativo del laboratorio central programa el retiro de FedEx del Sample set sellado.
Trazabilidad: [F3: seg. 120-121] [F4: §3]


### E13 En viaje a la Facility de secuenciación

Tipo: Estado | Contexto: Muestra / Sample set / trazabilidad del Estudio | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado posterior al retiro de FedEx en el que las Muestras y el Sample set están siendo trasladados hacia la Facility de secuenciación. Se refleja como estado de trazabilidad del Estudio de exoma clínico asociado. Entrada: confirmación de retiro de FedEx; afecta lote, Muestras y Estudios incluidos. Salida funcional: procesamiento en la Facility de secuenciación; señal externa pendiente.


**Impactos y transiciones**

- I1. Desde este estado, Facility de secuenciación inicia el procesamiento de las Muestras recibidas, lleva a estado Siendo procesado en la Facility de secuenciación en el dominio. El evento observable para registrarlo en el core está pendiente (P-03).

**Acciones de entrada y apoyo**

- A1. FedEx impacta la URL del Sample set cuando efectúa el retiro.
- A2. El sistema actualiza el estado del Sample set a En viaje a la Facility de secuenciación.
- A3. El sistema actualiza el estado de las Muestras del Sample set a En viaje a la Facility de secuenciación.
- A4. Facility de secuenciación recibe las Muestras del Sample set.
Pendiente: La llegada a la Facility de secuenciación forma parte del dominio, pero no está definido cómo se notifica a El sistema.

Trazabilidad: [F3: seg. 117, 120] [F4: §3] [A2]


### E14 Siendo procesado en la Facility de secuenciación

Tipo: Estado | Contexto: Muestra / trazabilidad del Estudio | Estado de consolidación: Incorporado por aclaración de trazabilidad

**Noción**

Situación que representa: Estado en el que las Muestras ya se encuentran en la Facility de secuenciación y están siendo procesadas para obtener los Datos crudos. Entrada funcional: comienzo del procesamiento externo; señal al core pendiente. Salida del Estudio asociado: recepción de sus Datos crudos.


**Impactos y transiciones**

- I1. Desde este estado, Facility de secuenciación devuelve los Datos crudos individuales; El sistema recibe los datos del Estudio, lleva a estado Datos crudos recibidos desde la Facility de secuenciación en el Estudio asociado.

**Acciones de entrada y apoyo**

- A1. Facility de secuenciación recibe las Muestras del Sample set.
- A2. Facility de secuenciación procesa las Muestras del Sample set.
- A3. Facility de secuenciación devuelve los Datos crudos individuales de los Estudios de exoma clínico.
- A4. El sistema actualiza el estado del Estudio de exoma clínico a Datos crudos recibidos desde la Facility de secuenciación tras recibirlos.
Pendiente: La transición a este estado es un hito funcional aclarado por el proyecto, pero sigue sin definirse un evento observable para el core.

Trazabilidad: [F3: seg. 035, 053] [F4: §§3,6] [A2]


### E15 Datos crudos recibidos desde la Facility de secuenciación

Tipo: Estado | Contexto: Estudio de exoma clínico | Estado de consolidación: Incorporado por aclaración de trazabilidad

**Noción**

Situación que representa: Estado del Estudio de exoma clínico cuyos Datos crudos ya fueron recibidos desde la Facility de secuenciación, pero que todavía no fue tomado por un Bioinformático. Entrada: recepción y asociación de los Datos crudos individuales. Salida: toma del Estudio por un Bioinformático.


**Impactos y transiciones**

- I1. Desde este estado, Bioinformático toma el Estudio disponible; El sistema registra la asignación, lleva a estado En análisis de un bioinformático.

**Acciones de entrada y apoyo**

- A1. Facility de secuenciación devuelve los Datos crudos individuales de los Estudios de exoma clínico.
- A2. El sistema actualiza el estado del Estudio de exoma clínico a Datos crudos recibidos desde la Facility de secuenciación.
- A3. El sistema envía un Aviso de disponibilidad de Datos crudos a los Bioinformáticos.
- A4. Bioinformático toma el Estudio de exoma clínico pendiente.
- A5. El sistema actualiza el estado del Estudio de exoma clínico a En análisis de un bioinformático.
Trazabilidad: [F3: seg. 053-055, 075-076] [F4: §3] [A2]


### E16 En análisis de un bioinformático

Tipo: Estado | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado del Estudio de exoma clínico después de que un Bioinformático tomó el trabajo para analizar sus Datos crudos. Entrada: toma registrada por un Bioinformático. Salida: análisis finalizado e Informe publicado, con o sin Variantes encontradas.


**Impactos y transiciones**

- I1. Desde este estado, Bioinformático finaliza el análisis y consigna el resultado; El sistema publica el Informe individual, lleva a estado Informado.

**Acciones de entrada y apoyo**

- A1. Bioinformático toma el Estudio de exoma clínico pendiente.
- A2. El sistema actualiza el estado del Estudio de exoma clínico a En análisis de un bioinformático.
- A3. Bioinformático registra las Variantes genéticas encontradas.
- A4. El sistema genera el Informe con el Resultado del estudio y las Variantes genéticas cuando existen.
Trazabilidad: [F3: seg. 076] [F4: §3]


### E17 Informado

Tipo: Estado | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado del Estudio de exoma clínico cuando su Informe está disponible para el Médico tratante y el Paciente. Entrada: Informe individual publicado. La descarga no cambia el estado. Transición de Reanálisis pendiente (P- 14).


**Impactos y transiciones**

- I1. Desde este estado, Paciente descarga el Informe; el Estudio permanece Informado.
- I2. Desde este estado, Bioinformático reanaliza otros Genes del Exoma cuando existe una solicitud; el iniciador, los nuevos Genes y la transición de trazabilidad están pendientes (P-05 y P-14).

**Acciones de entrada y apoyo**

- A1. El sistema publica el Informe PDF del Estudio de exoma clínico.
- A2. El sistema actualiza el estado del Estudio de exoma clínico a Informado.
- A3. Paciente descarga el Informe de la plataforma.
Trazabilidad: [F3: seg. 019, 039] [F4: §3]


### E18 Muestra insuficiente

Tipo: Estado | Contexto: Muestra | Estado de consolidación: Firme

**Noción**

Situación que representa: Estado de una Muestra cuyo tubo contiene menos de 2 ml. Es una condición de aptitud de la Muestra; puede coexistir con su localización logística. El Remuestreo genera otra Muestra del mismo Estudio. Entrada: volumen registrado inferior a 2 ml. La obtención de una nueva Muestra no convierte la Muestra insuficiente en suficiente.


**Impactos y transiciones**

- I1. Desde esta condición, El sistema habilita el Remuestreo del mismo Estudio sin nuevo cobro.
- I2. Desde esta condición, Paciente reserva un nuevo Turno; El sistema actualiza el Estudio asociado, lleva a estado Turno sacado. La nueva Muestra es distinta de la insuficiente.

**Acciones de entrada y apoyo**

- A1. El sistema identifica la Muestra con menos de 2 ml a partir del volumen registrado.
- A2. El sistema habilita un nuevo Turno de extracción para el mismo Estudio de exoma clínico.
- A3. Paciente reserva el nuevo Turno de extracción.
- A4. Centro de extracción toma una nueva Muestra del Paciente.
- A5. El sistema conserva el Pago original del Estudio de exoma clínico.
Pendiente: La condición de insuficiencia es menor de 2 ml. No está confirmado qué actor registra los mililitros.

Trazabilidad: [F3: seg. 059] [F4: §3]


### E19 Pompe urgente

Tipo: Estado | Contexto: Estudio de exoma clínico | Estado de consolidación: Firme

**Noción**

Situación que representa: Condición de un Estudio de exoma clínico correspondiente a Pompe cuando el Paciente es menor de cuatro meses. La condición Pompe urgente conserva el costo del Estudio de exoma clínico sin un recargo por la urgencia, según la entrevista. [F3: seg. 110] Es una condición de prioridad coexistente con el único estado de trazabilidad del Estudio; no constituye una etapa alternativa del circuito. Entrada: Estudio correspondiente a Pompe en Paciente menor de cuatro meses. No se ha definido una regla de reevaluación temporal o salida de la prioridad; no se inventa.


**Impactos y transiciones**

- I1. Desde esta condición, El sistema prepara el lote con todas las Muestras disponibles sin esperar diez. La condición permanece mientras el Estudio recorre sus estados de trazabilidad.
- I2. Desde esta condición, El sistema presenta el Estudio primero en la lista bioinformática al recibir los Datos crudos. No reemplaza el estado Datos crudos recibidos desde la Facility de secuenciación.

**Acciones de entrada y apoyo**

- A1. El sistema identifica la condición Pompe urgente del Estudio de exoma clínico de un Paciente menor de cuatro meses.
- A2. El sistema prepara el Sample set con todas las Muestras disponibles sin esperar diez.
- A3. Administrativo del laboratorio central programa el retiro habitual de FedEx del Sample set.
- A4. El sistema presenta el Estudio de exoma clínico Pompe urgente al principio de la lista de tareas bioinformáticas.
Trazabilidad: [F3: seg. 109-120] [F4: §§4,8]


## Pendientes de validación

Se conserva la identidad de P-01–P-18 y se amplía el registro con P-19–P-25. El registro vigente y el historial de P-07 y P-10 se encuentran en [DECISIONES.md](../../DECISIONES.md). P-10 ya no cuestiona el umbral ni el retorno a pago: solo sus aspectos operativos y económicos no resueltos.

## Fuentes y conservación del historial

Las referencias siguientes son las heredadas de v3.1; no implican acceso actual a sus archivos:

Fuentes y decisiones de referencia
[F1] Roldán Valdiviezo y Antonelli (2024). Definición de una gramática para el Léxico Extendido del Lenguaje.
EBNF LEL (2) (1).pdf, §§3.1-3.4, figuras 1, 3, 5 y 7.
[F2] Leite et al. (1997). Enhancing a Requirements Baseline with Scenarios. Scenarios articulo.pdf, §2.3, pp.
impresas 47-48; §§2.4-2.5 sobre vínculos y configuración.
[F3] Entrevista al Product Owner, segunda pasada de etiquetado. 132 segmentos, transcripción de la entrevista
del 30/09/2026. Las referencias indican segmentos.
[F4] Destilación de la entrevista al Product Owner, versión del 03/10/2026. Documento auxiliar; prevalecen F3 y
las decisiones consolidadas.
[F5] Resumen de etiquetas de la entrevista. Referencia heredada de v2; no disponible para el contraste de esta
revisión.
[A1 / D-01] Aclaración consolidada: Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD.
[A2 / D-02] Aclaración consolidada: En viaje a Corea, Siendo procesado en Corea, Datos crudos recibidos desde
Corea y En análisis de un bioinformático son situaciones diferenciadas.
[A3 / D-03] Impactos kernel con actor explícito y acciones concretas, sin suprimir funcionalidad.
[D-04 / D-05] Excepciones en escenarios independientes, vinculados al escenario base; estructura de Leite
suministrada.
[D-06 / D-08] Alcance del macrosistema; prioridad de Pompe en menor de cuatro meses sin omitir pago,
Ministerio ni retiro ordinario de FedEx.
[PJT] AGENTS.md, CONTEXTO_DOMINIO.md y DECISIONES.md, versión 1.0 del 08/10/2026. Las decisiones no
equivalen a aprobación integral del PO.


[PO-20261021] Instrucción del usuario incorporada el 21/10/2026, apartados 1–11; evidencia reproducida y clasificada en ACLARACIONES_PO_2026-10-21.md. [D-09] Decisión del equipo del 20/10/2026.

## Registro de cambios

- 08/10/2026, v3.0 y v3.1: registros completos conservados en el PDF v3.1, pp. 54–58. No se reescribe retroactivamente su terminología ni sus cifras.
- 21/10/2026, v3.2: D-09 y once aclaraciones posteriores D-10–D-20. Conserva identificadores previos, reemplaza selección manual de patologías y genes requeridos, separa solicitud global de hallazgos y resultado, actualiza familiograma, terminología, inasistencias, bandeja, lotes, cupones y reclamo. Detalle de sustituciones y criterios en PO-20261021; detalle de símbolos y episodios en la matriz.
- 28/10/2026, v3.2 (actualización de la noción de S13): la noción reemplaza «Su contrato está pendiente» por el contrato definido por el equipo y la cátedra (D-09, DECISIONES v1.3). Es una aclaración del proyecto, no del PO. No cambian identificadores, impactos ni inventario (108 símbolos; 675 impactos/pasos). S22 y P-19, la API de patologías, siguen pendientes.
