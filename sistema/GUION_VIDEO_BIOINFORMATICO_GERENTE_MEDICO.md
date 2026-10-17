# Guion de video: bioinformático y gerente médico

**Versión:** 1.1 · **Fecha:** 11/10/2026

**Duración objetivo:** aproximadamente 1 minuto y medio. **Máximo:** 2 minutos.

**Prototipo:** [Prototipo_Laboratorio_Exoma_v2.html](Prototipo_Laboratorio_Exoma_v2.html).

Leé solamente los párrafos de narración. Las indicaciones de pantalla y las notas documentales sirven para preparar la grabación.

## Recorrido y narración

### 0:00-0:08 · Presentación

**En pantalla:** filtro **Bioinformático**, encabezado S-27 y pestaña **Bandeja**.

> Este prototipo presenta el flujo del bioinformático y del gerente médico en el laboratorio de exoma clínico.

### 0:08-0:27 · S-27: bandeja y toma del estudio

**En pantalla:** señalá los estudios disponibles y la prioridad Pompe urgente. Cambiá a **Estudio tomado** al mencionar la toma.

> El bioinformático consulta los estudios con datos crudos recibidos desde Corea. Los casos de Pompe urgente aparecen primero. Al tomar un estudio, queda registrado como responsable y el estado cambia a En análisis de un bioinformático.

### 0:27-0:49 · S-28: variantes e informe

**En pantalla:** desplazate hasta S-28, pestaña **Con variantes**. Mostrá el listado y después el resultado, el PDF y la confirmación de publicación.

> El análisis se realiza mediante un pipeline externo. Aquí se registran las variantes encontradas y su clasificación, consultada mediante Bioinformática API. Luego se consigna el resultado y se publica el informe PDF, incluso si no se encontraron variantes. El estudio pasa a Informado y se notifica al médico y al paciente.

### 0:49-0:59 · S-29: reanálisis

**En pantalla:** desplazate hasta S-29. Señalá el exoma existente y los resultados.

> El reanálisis permite estudiar otros genes utilizando los datos del exoma existente, sin una nueva extracción, y registrar los resultados obtenidos.

### 0:59-1:16 · S-30: patologías y síntomas

**En pantalla:** seleccioná el filtro **Gerente** y ubicá S-30, pestaña **Alta de patología**. Señalá el cardinal y los secundarios; cambiá a **Modificar cardinal y secundarios** al mencionar la actualización.

> El gerente médico administra las patologías y sus síntomas cardinales y secundarios, utilizando terminología SNOMED. Puede registrar o actualizar estas asociaciones, que el sistema utiliza para validar la coherencia del diagnóstico presuntivo ingresado por el médico tratante.

### 1:16-1:33 · S-31: creación y asignación de cupones

**En pantalla:** desplazate hasta S-31. Mostrá **Crear Cupón** y después **Asignar a Médico tratante**. Terminá con la confirmación visible.

> También define descuentos y solicita la creación de cupones al módulo externo. Después los asigna a médicos tratantes, quienes pueden entregarlos a sus pacientes para aplicarlos durante el pago particular.

## Preparación para respetar la duración

- Los tiempos son orientativos: ensayá con cronómetro y apuntá a terminar entre **1:30 y 1:45**, dejando margen hasta el máximo de 2 minutos.
- Navegá mientras hablás. Mostrá las cinco pantallas y solamente las pestañas indicadas; el registro de usuarios y los avisos internos quedan fuera de este recorrido breve.
- Los filtros y las pestañas funcionan. Los botones **Tomar**, **Guardar** y **Generar y publicar Informe** representan acciones: señalalos, sin esperar una ejecución real.
- S-27 y S-28 muestran distintos estudios de ejemplo. Presentá la secuencia como el flujo del rol, sin afirmar que es el mismo paciente.
- El porcentaje de descuento y los genes de reanálisis son ejemplos de la maqueta. No agregues políticas ni decisiones pendientes a la narración.

## Notas de revisión documental: no se leen en el video

### Fuentes consultadas y alcance

- `AGENTS.md` de la raíz: disponible, vacío.
- [AGENTS.md](AGENTS.md) de `Documentación del sistema`: instrucciones operativas, precedencia de fuentes, reglas de dominio y tratamiento de pendientes.
- [DECISIONES.md](DECISIONES.md) y [CONTEXTO_DOMINIO.md](CONTEXTO_DOMINIO.md): decisiones consolidadas, alcance y cuestiones abiertas.
- [LEL_Laboratorio_Exoma_Clinico_v3.1.pdf](LEL_Laboratorio_Exoma_Clinico_v3.1.pdf): símbolos y reglas relevantes para ambos roles; referencias por página en la tabla siguiente.
- [Analisis_Requerimientos_Laboratorio_Exoma (1).pdf](Analisis_Requerimientos_Laboratorio_Exoma%20(1).pdf): §§2.1, 2.3, 2.4, 2.8 y 2.9; reglas de negocio y zonas grises, pp. 1-6.
- [Prototipo_Laboratorio_Exoma_v2.html](Prototipo_Laboratorio_Exoma_v2.html): interfaz solicitada; se verificaron en navegador los filtros y las pestañas de las cinco pantallas principales.
- [README del prototipo anterior](Prototipo/README.md): contexto de la maqueta; el guion sigue el HTML v2 solicitado, cuyos nombres y pantallas difieren de esa versión.

Las fuentes metodológicas, la entrevista etiquetada, la destilación, el índice de etiquetas y el LEL kernel v2 enumerados bajo `fuentes/` en AGENTS.md no están en el repositorio. El audio de la entrevista está disponible, pero no fue transcrito ni utilizado como evidencia directa. Este trabajo prepara un guion de presentación a partir de la documentación accesible: no crea ni modifica símbolos LEL o escenarios de Leite y no certifica conformidad con las fuentes metodológicas ausentes. La documentación operativa cita una línea base kernel v2 y el repositorio contiene un LEL v3.1; aquí se consulta este último sin declararlo una nueva línea base aprobada.

### Trazabilidad y grado de certeza

Los identificadores ESC provienen de las etiquetas del prototipo. No se afirma haber contrastado sus episodios con un documento completo de escenarios, que no está disponible en el repositorio.

| Función o regla | Clasificación de la evidencia | Pantalla / escenario del prototipo | Respaldo accesible |
|---|---|---|---|
| Datos crudos individuales, aviso y toma del estudio | Firme; separación de recepción y toma: Aclaración del proyecto | S-27 / ESC-25 | LEL S06, O37, V15, V16 y E15-E16, pp. 8, 30, 39 y 49; D-02 |
| Pompe urgente al principio de la bandeja, paciente menor de cuatro meses | Firme en el LEL; alcance precisado por Aclaración del proyecto | S-27 / ESC-25 | LEL E19, p. 51; D-08; entrevista referida por el LEL: F3, seg. 109-120 |
| Análisis mediante pipeline externo | Firme en el macrosistema; implementación del pipeline: Fuera de alcance del core | S-28 / ESC-26, ESC-27; S-29 / ESC-47 | LEL S06 y V20, pp. 8 y 41; AGENTS.md §7 |
| Registro de variantes, consulta y clasificación vía API | Firme; conjunto definitivo de categorías: Pendiente | S-28 / ESC-26 | LEL S12, O08-O10 y V17, pp. 10, 17-18 y 40; P-08 |
| Resultado e informe individual con o sin variantes; estado Informado y correos | Firme | S-28 / ESC-26, ESC-27 | LEL O38-O39, V18 y E17, pp. 31, 40 y 50 |
| Reutilización del exoma sin nueva extracción | Firme; inicio, selección de genes, costo, estados y tratamiento del resultado: Pendiente | S-29 / ESC-47 | LEL V20, p. 41; P-05 y P-14, p. 52 |
| Mantenimiento de patologías, cardinal y secundarios | Firme; cinco patologías: Aclaración del proyecto | S-30 / ESC-08, ESC-09, ESC-56 | LEL S08, O11 y O17-O19, pp. 9, 18 y 20-21; D-01 |
| Cardinal o dos secundarios para validar el diagnóstico presuntivo | Firme; sospecha familiar asintomática: Pendiente | S-30, con efecto sobre alta de paciente | LEL O17-O20, pp. 20-21; P-01 |
| Descuento definido por gerente, creación externa y asignación al médico | Firme; tipo de descuento, topes y combinación con obra social: Pendiente | S-31 / ESC-30, ESC-31 | LEL S08, S15 y O29, pp. 9, 11 y 25; P-07 |
| Validación de vigencia y uso previo; vencimiento al utilizar el cupón | Firme; QR: Deseable | S-31, continuación en S-07 y S-09 | LEL S15 y O29, pp. 11 y 25 |
| Registro del gerente en la maqueta | Propuesta visible del prototipo; política de alta del rol: Pendiente | S-01 / ESC-07 | LEL O43 y P-09, pp. 32 y 52; DECISIONES.md P-09 |
| Lista interna de avisos | Deseable | S-15 / ESC-48 | LEL O41 y P-12, pp. 32 y 52; etiqueta expresa del prototipo |

### Diferencias y límites que se preservaron en el guion

1. **Cambio de caso entre pantallas.** S-27 muestra EST-0021 y S-28 muestra EST-0016. El guion anuncia otro ejemplo para evitar narrarlos como un único estudio.
2. **Prioridad de Pompe.** S-27 advierte que no encuentra la referencia RT-03 en su documento de escenarios. La prioridad sí aparece en D-08 y en el LEL E19, p. 51. Se explica la regla con ese respaldo, sin afirmar haber verificado RT-03.
3. **Selección de genes del reanálisis.** S-29 atribuye esos datos al bioinformático, pero P-05 conserva pendiente quién inicia o selecciona los genes. El guion presenta los valores de la maqueta y explica el reanálisis, sin convertir esa atribución en una decisión firme.
4. **Informe del reanálisis.** No se afirma que el reanálisis cree otro estudio, reemplace el informe anterior o utilice una transición específica: P-14 sigue abierto.
5. **Cupones.** El 20 %, el 30 %, la vigencia mostrada y la imagen de QR son ejemplos de interfaz. No se establecen porcentajes obligatorios, límites de descuento, fechas generales, topes por médico ni compatibilidad con obra social. El QR no es una exigencia confirmada.
6. **Alta del gerente.** S-01 muestra registro con datos similares a los de un médico, pero la política de alta de ese rol continúa pendiente en P-09. No se incluye en el recorrido breve.
7. **Resultado clínico.** Los ejemplos de síntomas, genes y variantes se describen como contenido de la maqueta. El guion no certifica su validez médica ni atribuye al core una inferencia diagnóstica automática.
8. **Sin variantes.** Se explica que puede finalizarse y publicarse el estudio sin hallazgos, sin equiparar automáticamente esa ausencia con descartar una patología.
9. **Alcance del gerente.** No se presentan aprobación o firma de informes, baja de patologías, modificaciones retroactivas sobre estudios ni un tablero gerencial: esas acciones no están representadas en las pantallas principales solicitadas.
10. **Estados de Corea.** El recorrido conserva la diferencia entre datos recibidos y estudio tomado. No adopta el rótulo simplificado En Corea del índice como reemplazo de Siendo procesado en Corea, ni inventa una notificación externa de procesamiento.
