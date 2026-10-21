# Guion de video: bioinformático y gerente médico

**Versión:** 1.2 · **Fecha:** 21/10/2026. Actualiza terminología y cupones por D-14/D-19; conserva el guion v1.1 como antecedente en Git. [Especificación vigente](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ESPECIFICACION_VIGENTE.md).

**Duración objetivo:** aproximadamente 1 minuto y medio. **Máximo:** 2 minutos.

**Prototipo histórico:** [Prototipo_Laboratorio_Exoma_v2.html](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Prototipo_Laboratorio_Exoma_v2.html). Sus pantallas todavía requieren adecuación a [PO-20261021](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ACLARACIONES_PO_2026-10-21.md); la narración actual no afirma que los nuevos controles estén implementados. Las indicaciones de pantalla se refieren al material histórico para preparar esa adecuación.

Leé solamente los párrafos de narración. Las indicaciones de pantalla y las notas documentales sirven para preparar la grabación.

## Recorrido y narración

### 0:00-0:08 · Presentación

**En pantalla:** filtro **Bioinformático**, encabezado S-27 y pestaña **Bandeja**.

> Este prototipo presenta el flujo del bioinformático y del gerente médico en el laboratorio de exoma clínico.

### 0:08-0:27 · S-27: bandeja y toma del estudio

**En pantalla:** señalá los estudios disponibles y la prioridad Pompe urgente. Cambiá a **Estudio tomado** al mencionar la toma.

> El bioinformático consulta los estudios con datos crudos recibidos desde la Facility de secuenciación. Pompe urgente aparece primero. Al tomar un estudio, queda registrado como responsable y pasa a En análisis de un bioinformático.

### 0:27-0:49 · S-28: variantes e informe

**En pantalla:** desplazate hasta S-28, pestaña **Con variantes**. Mostrá el listado y después el resultado, el PDF y la confirmación de publicación.

> El análisis se realiza mediante un pipeline externo. Aquí se registran las variantes encontradas y su clasificación, consultada mediante Bioinformática API. Luego se consigna el resultado y se publica el informe PDF, incluso si no se encontraron variantes. El estudio pasa a Informado y se notifica al médico y al paciente.

### 0:49-0:59 · S-29: reanálisis

**En pantalla:** desplazate hasta S-29. Señalá el exoma existente y los resultados.

> El reanálisis permite estudiar otros genes utilizando los datos del exoma existente, sin una nueva extracción, y registrar los resultados obtenidos.

### 0:59-1:16 · S-30: patologías y síntomas

**En pantalla:** seleccioná el filtro **Gerente** y ubicá S-30, pestaña **Alta de patología**. Señalá el cardinal y los secundarios; cambiá a **Modificar cardinal y secundarios** al mencionar la actualización.

> El gerente administra patologías y síntomas cardinales y secundarios. El médico registra síntomas y El sistema obtiene la patología sospechada mediante una API. La validación clínica se conserva; la sugerencia no es un diagnóstico definitivo.

### 1:16-1:33 · S-31: creación y asignación de cupones

**En pantalla:** desplazate hasta S-31. Mostrá **Crear Cupón** y después **Asignar a Médico tratante**. Terminá con la confirmación visible.

> El gerente crea varios cupones indicando cantidad y porcentaje. Los asigna por grupo y cantidad a médicos registrados. Cada médico asigna digitalmente una unidad al paciente y reduce su disponibilidad. Aplicarla al pago es otra operación.

## Preparación para respetar la duración

- Los tiempos son orientativos: ensayá con cronómetro y apuntá a terminar entre **1:30 y 1:45**, dejando margen hasta el máximo de 2 minutos.
- Navegá mientras hablás. Mostrá las cinco pantallas y solamente las pestañas indicadas; el registro de usuarios y los avisos internos quedan fuera de este recorrido breve.
- Los filtros y las pestañas funcionan. Los botones **Tomar**, **Guardar** y **Generar y publicar Informe** representan acciones: señalalos, sin esperar una ejecución real.
- S-27 y S-28 muestran distintos estudios de ejemplo. Presentá la secuencia como el flujo del rol, sin afirmar que es el mismo paciente.
- El porcentaje de descuento y los genes de reanálisis son ejemplos de la maqueta. No agregues políticas ni decisiones pendientes a la narración.

## Notas de revisión documental: no se leen en el video

### Fuentes consultadas y alcance

- [AGENTS.md](../../AGENTS.md) en la raíz de `sistema/`: instrucciones, precedencia de fuentes, reglas y pendientes.
- [DECISIONES.md](../../DECISIONES.md) y [CONTEXTO_DOMINIO.md](../../CONTEXTO_DOMINIO.md): decisiones consolidadas, alcance y cuestiones abiertas.
- [LEL v3.2](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/LEL_Laboratorio_Exoma_Clinico_v3.2.md), [Análisis v1.1](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md) y [Escenarios v1.1](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Escenarios_Leite_v1.1.md): referencias actuales. Las páginas del PDF v3.1 de la tabla siguiente son antecedentes; los IDs se conservan.
- [Analisis_Requerimientos_Laboratorio_Exoma (1).pdf](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Analisis_Requerimientos_Laboratorio_Exoma%20(1).pdf): §§2.1, 2.3, 2.4, 2.8 y 2.9; reglas de negocio y zonas grises, pp. 1-6.
- [Prototipo_Laboratorio_Exoma_v2.html](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Prototipo_Laboratorio_Exoma_v2.html): maqueta histórica; la verificación de filtros y pestañas corresponde al guion anterior, no a una comprobación nueva de las funciones del PO.
- [README del prototipo](README.md), en esta carpeta: contexto de la maqueta; el guion sigue el HTML v2 solicitado, cuyos nombres y pantallas difieren de esa versión.

Las fuentes metodológicas, la entrevista etiquetada, la destilación, el índice de etiquetas y el LEL kernel v2 que AGENTS.md ubica en «Documentación de requerimientos/Fuentes/» no están en el repositorio. El audio de la entrevista está disponible en esa carpeta, pero no fue transcrito ni utilizado como evidencia directa. La revisión original del guion no modificaba LEL ni escenarios. Esta revisión documental sí enlaza sus nuevas versiones v3.2/v1.1 y las aclaraciones posteriores PO-20261021. Los PDF anteriores se conservan; no se afirma una aprobación integral ni conformidad metodológica con las fuentes ausentes.

### Trazabilidad y grado de certeza

Los identificadores ESC se contrastaron en esta revisión con el PDF accesible de 64 escenarios y se conservan en la revisión 1.1. La validación formal contra la metodología original sigue pendiente. La matriz de cambios vigente prevalece sobre referencias históricas a páginas de la tabla siguiente.

| Función o regla | Clasificación de la evidencia | Pantalla / escenario del prototipo | Respaldo accesible |
|---|---|---|---|
| Datos crudos individuales, aviso y toma del estudio | Firme; separación de recepción y toma: Aclaración del proyecto | S-27 / ESC-25 | LEL S06, O37, V15, V16 y E15-E16, pp. 8, 30, 39 y 49; D-02 |
| Pompe urgente al principio de la bandeja, paciente menor de cuatro meses | Firme en el LEL; alcance precisado por Aclaración del proyecto | S-27 / ESC-25 | LEL E19, p. 51; D-08; entrevista referida por el LEL: F3, seg. 109-120 |
| Análisis mediante pipeline externo | Firme en el macrosistema; implementación del pipeline: Fuera de alcance del core | S-28 / ESC-26, ESC-27; S-29 / ESC-47 | LEL S06 y V20, pp. 8 y 41; AGENTS.md §7 |
| Registro de variantes, consulta y clasificación vía API | Firme; conjunto definitivo de categorías: Pendiente | S-28 / ESC-26 | LEL S12, O08-O10 y V17, pp. 10, 17-18 y 40; P-08 |
| Resultado e informe individual con o sin variantes; estado Informado y correos | Firme | S-28 / ESC-26, ESC-27 | LEL O38-O39, V18 y E17, pp. 31, 40 y 50 |
| Reutilización del exoma sin nueva extracción | Firme; inicio, selección de genes, costo, estados y tratamiento del resultado: Pendiente | S-29 / ESC-47 | LEL V20, p. 41; P-05 y P-14, p. 52 |
| Mantenimiento de patologías, cardinal y secundarios | Firme; cinco patologías: Aclaración del proyecto | S-30 / ESC-08, ESC-09, ESC-56 | LEL S08, O11 y O17-O19, pp. 9, 18 y 20-21; D-01 |
| Cardinal o dos secundarios para validar la Patología sospechada obtenida por API | Firme conservado y D-10; familiar asintomático P-01, contrato P-19: Pendiente | S-30, con efecto sobre alta de paciente | LEL O17-O20, pp. 20-21; P-01 |
| Creación conjunta por cantidad/porcentaje y asignación por grupo/cantidad a médico interno; distribución digital de unidad al paciente | Firme D-19; límites, importe fijo adicional, vigencias y obra social: Pendiente | S-31 / ESC-30–32; pago posterior ESC-33 | LEL v3.2 S08, S15 y O29; PO-20261021 §10; P-07 |
| Validación de vigencia y uso previo; vencimiento al utilizar el cupón | Firme; QR: Deseable | S-31, continuación en S-07 y S-09 | LEL S15 y O29, pp. 11 y 25 |
| Registro del gerente en la maqueta | Propuesta visible del prototipo; política de alta del rol: Pendiente | S-01 / ESC-07 | LEL O43 y P-09, pp. 32 y 52; DECISIONES.md P-09 |
| Lista interna de avisos | Deseable | S-15 / ESC-48 | LEL O41 y P-12, pp. 32 y 52; etiqueta expresa del prototipo |

### Diferencias y límites que se preservaron en el guion

1. **Cambio de caso entre pantallas.** S-27 muestra EST-0021 y S-28 muestra EST-0016. El guion anuncia otro ejemplo para evitar narrarlos como un único estudio.
2. **Prioridad de Pompe.** S-27 advierte que no encuentra la referencia RT-03 en su documento de escenarios. La prioridad sí aparece en D-08 y en el LEL E19, p. 51. Se explica la regla con ese respaldo, sin afirmar haber verificado RT-03.
3. **Selección de genes del reanálisis.** S-29 atribuye esos datos al bioinformático, pero P-05 conserva pendiente quién inicia o selecciona los genes. El guion presenta los valores de la maqueta y explica el reanálisis, sin convertir esa atribución en una decisión firme.
4. **Informe del reanálisis.** No se afirma que el reanálisis cree otro estudio, reemplace el informe anterior o utilice una transición específica: P-14 sigue abierto.
5. **Cupones.** Se confirma porcentaje y creación conjunta/distribución digital por D-19. El 20 %, el 30 % y las vigencias de la maqueta son ejemplos; límites, importe fijo adicional, obra social y reglas de vigencia continúan pendientes P-07. Asignar una unidad al paciente no equivale a aplicarla al pago. QR sigue deseable.
6. **Alta del gerente.** S-01 muestra registro con datos similares a los de un médico, pero la política de alta de ese rol continúa pendiente en P-09. No se incluye en el recorrido breve.
7. **Resultado clínico.** Los ejemplos de síntomas, genes y variantes se describen como contenido de la maqueta. El guion no certifica su validez médica ni atribuye a El sistema un diagnóstico definitivo. D-10 sí confirma obtener la Patología sospechada a partir de Síntomas mediante API, distinta de la validación clínica conservada.
8. **Sin variantes.** Se explica que puede finalizarse y publicarse el estudio sin hallazgos, sin equiparar automáticamente esa ausencia con descartar una patología.
9. **Alcance del gerente.** No se presentan aprobación o firma de informes, baja de patologías, modificaciones retroactivas sobre estudios ni un tablero gerencial: esas acciones no están representadas en las pantallas principales solicitadas.
10. **Facility de secuenciación.** D-14 reemplaza la denominación Corea y N-01 normaliza las etiquetas completas, conservando viaje, procesamiento, datos recibidos y toma por separado. El rótulo simplificado de la maqueta no sustituye esos hitos. Señal externa de recepción/inicio: P-03.

## Historial de esta revisión

21/10/2026, v1.2: actualiza narración por D-10/D-14/D-19, referencias vigentes y condición histórica de la maqueta. Los intervalos originales son orientativos; volver a ensayar el texto revisado para el máximo de dos minutos. No se modifica la lógica ni las pantallas del prototipo en esta tarea documental.
