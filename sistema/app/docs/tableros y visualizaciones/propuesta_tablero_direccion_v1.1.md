# Propuesta: tablero de métricas y analítica de la Dirección del laboratorio

**Versión:** 1.1 · **Fecha:** 2026-12-05 · **Estado:** propuesta para discutir en el equipo; todavía no hay implementación.

**Cambios de la v1.1:**
- Suma dos listas de ideas del equipo que el usuario aportó en el chat el 2026-12-05:
  - ideas por área;
  - cuatro métricas núcleo: estudios realizados en el tiempo, muestras por centro, diagnósticos por patología y dinero recaudado.
- Corrige la v1.0 según la revisión de `revisor-calidad` (iteración 1):
  - Próxima acción por condición y no solo por estado.
  - Tramos que no se pueden medir.
  - Fuente única para el dinero recaudado.
  - Supresión de valores chicos en todas las salidas.
  - Pendientes citados y etiquetas completas de los estados.
  - Apéndice A, que cubre todos los ítems de la fuente.

La v1.0 no llegó a versionarse.

**Fuentes integradas:**
- `propuestas de metricasmd.md` (misma carpeta): métricas transversales, MVP de diez medidas, catálogo por atributo y métricas por rol.
- Ideas del equipo aportadas en el chat (2026-12-05): ideas por área, tipos de gráfico, librerías y métricas núcleo.
- Decisiones del usuario del 2026-12-05: libertad creativa de la cátedra, un rol nuevo «Director/a del laboratorio», pestañas por tema y una pestaña de Inicio que el Director/a arma con métricas de las demás pestañas.

**Encuadre de dominio:**
- El tablero gerencial figuraba fuera del alcance implementado. Sus métricas, eventos y granularidad estaban pendientes en P-15 (LEL v3.1 p. 52, O44; Análisis v1.1 zona 28).
- Esta propuesta es una **decisión del proyecto, no del PO**. Hay que registrarla como D-33 en `sistema/DECISIONES.md` antes de implementar.
  - D-33 no resuelve P-15 ni O44 I1 ante el PO: los deja con un criterio del equipo.
  - El Director/a es un **actor nuevo decidido por el proyecto**. No es un sujeto del LEL v3.2 ni un valor de Rol previsto en D-22, así que el LEL queda señalado para revisión.
- Los umbrales (días de demora, porcentajes de alerta) son **configurables** y no son reglas de dominio.
- Los nombres de estado se escriben con los valores exactos de `EstadoEstudio` y `Muestra.EstadoLogistico`. N-01 normaliza las cuatro etiquetas de la Facility.

---

## 1. Idea general

El tablero es una pantalla única del rol **Director/a del laboratorio**, que es de solo lectura:
- No tiene acciones operativas.
- No es el Administrativo, que conserva su bandeja (D-17).
- No es el Gerente médico, que conserva el catálogo y los cupones.
- No es S09 «Administrador general», que sigue pendiente (P-11).

Se organiza en **pestañas por tema**. La primera, **Inicio**, es configurable: el Director/a elige qué indicadores de las demás pestañas quiere ver ahí.

```text
┌ Inicio ┬ Estudios ┬ Ingresos ┬ Clínica ┬ Extracciones ┬ Logística ┬ Bioinformática ┬ Médicos y catálogo ┬ Sistema ┐
│  Filtros globales: período · comparar con período anterior · provincia · patología · modalidad económica          │
│  [Resumen del período en 2 o 3 frases]                                                                            │
│  [Alertas]  [KPI] [KPI] [KPI] [KPI]                                                                               │
│  [Gráfico fijado]            [Gráfico fijado]                                                                     │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Principios:**

1. **Solo agregados, con supresión de valores chicos.**
   - Nunca se muestran nombres, DNI, IDs internos, listas de pacientes ni puntos que correspondan a un solo estudio.
   - **Supresión:** todo conteo o tiempo de estudios o pacientes que se cruza con un atributo clínico (patología, resultado, síntomas, genes, variantes), demográfico (edad, provincia) o con el médico, y que se calcula sobre menos de 5 casos, se muestra como «< 5» o «sin datos suficientes».
     - Vale para todas las salidas: tarjetas, Inicio, alertas, resumen generado, CSV y PDF.
     - Los conteos logísticos de lotes, órdenes y turnos por centro quedan fuera de esta regla porque no identifican personas.
   - **Supresión complementaria:** cuando ocultar una celda no alcanza porque se podría despejar de los totales o comparando períodos, también se oculta otra celda o el total.
   - La misma regla vale para los indicadores sensibles: Pompe urgente, rangos de edad, y rankings que crucen médico con resultado o con patología.
2. **Cada indicador responde una pregunta de gestión.** La pregunta aparece como subtítulo de la tarjeta.
3. **Dinámico y estático.**
   - Dinámico: gráficos interactivos con tooltip, filtros y comparación con el período anterior.
   - Estático: cada vista se exporta como CSV (el dato agregado) y como PDF (el reporte del período).
4. **Tiempos con mediana y p90**, no solo con el promedio, para que un solo estudio demorado no esconda cómo funciona el circuito.
5. **Solo datos registrados.** Todo sale de lo que el sistema ya guarda. Lo que falta o es incompleto está en la §5. Un indicador cuya fuente está incompleta se marca **«no medible»** hasta que se corrija, en lugar de mostrarse como confiable.

---

## 2. Pestaña Inicio (configurable)

### 2.1 Cómo se configura

- Cada tarjeta de cualquier pestaña tiene **«Fijar en Inicio»** (ícono de alfiler).
- En Inicio, cada tarjeta tiene **«Quitar»** y se puede **reordenar** arrastrando o con «Subir» y «Bajar» (también con teclado).
- Cada métrica tiene una **clave estable** en un catálogo de métricas del backend, por ejemplo `estudios.por_estado`. Lo que se guarda es la lista ordenada de claves de cada Director/a, no el gráfico.
- **Tamaño:** cada tarjeta se muestra como indicador (número grande con su variación) o como gráfico, según lo que el catálogo permita para esa métrica.
- **Límite:** 16 tarjetas, para que Inicio siga siendo un resumen.
- **«Restablecer»** vuelve al conjunto inicial de la §2.2.
- Los filtros globales también se aplican a Inicio. El período que se ve por defecto también es configurable.

### 2.2 Conjunto inicial (14 tarjetas)

Son las cuatro métricas núcleo del equipo (N1–N4) más el MVP de diez de la fuente (1–10), con la pestaña de origen:

| # | Indicador | Pestaña | Visualización |
|---|---|---|---|
| N1 | Estudios realizados en el tiempo: solicitados (alta) e informados por día, semana o mes, con los días de más actividad | Estudios | Línea doble y calendario de calor por día |
| N2 | Muestras tomadas por centro de extracción («laboratorio» se interpreta como centro; a confirmar en §8) | Extracciones | Mapa de calor centro × semana (alternativa: barras) |
| N3 | Estudios por patología: presuntivos, investigados y con resultado positivo | Clínica | Barras agrupadas |
| N4 | Dinero recaudado en el período, con su variación | Ingresos | Indicador y barras mensuales |
| 1 | Estudios por estado | Estudios | Barras con los 10 estados de `EstadoEstudio` |
| 2 | Pendientes por tipo de acción | Estudios | Barras horizontales |
| 3 | Pendiente más antiguo por actividad | Estudios | Tabla: actividad, días, cantidad |
| 4 | Porcentaje de estudios informados | Estudios | Indicador con variación |
| 5 | Tiempo de alta a informado (mediana y p90) | Estudios | Indicador con variación |
| 6 | Turnos próximos por centro | Extracciones | Barras por centro (7 días) |
| 7 | Muestras con menos de 2 ml | Extracciones | Indicador y tasa por centro |
| 8 | Lotes pendientes de Ministerio o FedEx | Logística | Indicador por etapa |
| 9 | Backlog de bioinformática y su antigüedad | Bioinformática | Indicador e histograma de días |
| 10 | Avance del transportista en la Orden del día (muestras recogidas y con llegada) | Logística | Barra de progreso por orden |

### 2.3 Bloques fijos de Inicio

Estos dos bloques no se configuran:

- **Resumen del período:** 2 o 3 frases generadas con reglas a partir de los datos, sin IA externa. Ejemplo: «En noviembre se informaron 42 estudios (12 % más que en octubre). El tramo más lento fue la autorización del Ministerio: mediana de 6 días». Respeta la supresión del principio 1.
- **Alertas:** lo que superó un umbral configurable. Por ejemplo:
  - estudios estancados más de N días en una condición;
  - lotes incompletos que esperan más de N días;
  - una suba de la inasistencia en un centro;
  - recursos pendientes de conciliación.

  Cada alerta lleva a la pestaña que la explica.

---

## 3. Pestañas temáticas

Prioridad: **MVP** = primera versión, **v2** = segunda iteración, **Exp.** = exploratoria. Correspondencia con la prioridad de la fuente: A = MVP, B = v2, C = Exp. La tabla completa está en el Apéndice A.

### 3.1 Estudios y circuito

¿Dónde está cada estudio y dónde se traba el circuito?

| Indicador | Fuente | Visualización | Prioridad |
|---|---|---|---|
| Estudios realizados en el tiempo (N1): altas e informes por día, semana o mes; días más activos | `Estudio.fecha_creacion`, `Informe.fecha_publicacion` | Línea y calendario de calor | MVP |
| Estudios por estado actual: vista detallada con los 10 estados, con los cuatro estados N-01 de la Facility separados (D-02), y vista agrupada en etapas (§3.1.3) | `Estudio.estado` | Barras; selector detallada / agrupada | MVP |
| Estudios por próxima acción requerida y responsable (§3.1.1) | Condiciones de §3.1.1 | Barras | MVP |
| Antigüedad del trabajo pendiente por actividad; pendiente más antiguo | Fecha de la condición de §3.1.1 | Histograma y tabla | MVP |
| % de estudios informados por período | `Informe.fecha_publicacion`, `Estudio` | Indicador y línea | MVP |
| Tiempo de alta a informado (mediana y p90) | `Estudio.fecha_creacion`, `Informe.fecha_publicacion` (no depende del historial incompleto) | Indicador y línea mensual | MVP |
| Tiempo por tramo del circuito (§3.1.2) | Fechas de Turno, Muestra, SampleSet, Informe y `CambioDeEstado` donde esté completo | Barras apiladas tipo «viaje del estudio» | MVP |
| Estudios estancados (más de N días en la misma condición) | Condiciones de §3.1.1 | Indicador y tabla agregada | MVP |
| Estudios por médico, centro y provincia; estudios autorizados por obra social | `Estudio.id_usuario`, `Turno` → `CentroDeExtraccion` → `Provincia`, `Estudio.id_obra_social` | Barras horizontales y mapa | v2 |
| Cohortes por mes de alta: % informados a 30, 60 y 90 días | `Estudio.fecha_creacion`, `Informe` | Matriz de cohortes | v2 |
| Flujo entre estados, incluidos los retornos (D-16, ESC-43) | `CambioDeEstado`: **no medible** hasta completar el historial (§5) | Sankey | v2 |
| Reanálisis por período; % de estudios reanalizados | `Reanalisis`: da cero mientras no haya servicio que lo cree (P-05) | Línea | Exp. |

#### 3.1.1 Próxima acción requerida

La próxima acción se deriva de **condiciones** que combinan el estado del Estudio con datos de presupuesto, pago, autorización, turno, muestra y lote. Las condiciones son disjuntas. Reutilizan las de los grupos de la bandeja del Administrativo (`notificaciones/queries.py`, criterio provisorio de P-23) y las reglas de `logistica/reglas.py` cuando existen.

Esta tabla es **criterio técnico derivado**: no crea estados ni reglas nuevas. La revisa `analista-requerimientos` antes de implementarla.

| Condición | Próxima acción | Responsable |
|---|---|---|
| Creado sin Presupuesto emitido | Emitir el presupuesto | Administrativo |
| Creado o Por pagar con Presupuesto, sin Pago vigente (D-28; incluye el retorno a Por pagar por D-16) y sin ninguna `Autorizacion` | Pagar, o gestionar la autorización si es de obra social. La vía no se puede distinguir antes de la primera decisión (§5), así que la fila se muestra como «Pago o autorización pendiente» | Paciente o Administrativo (sin determinar) |
| Pendiente de autorización sin ninguna `Autorizacion` registrada (derivado del criterio de la bandeja, `notificaciones/queries.py`, sin las rechazadas de la fila siguiente). Hoy no tiene casos: el estudio solo llega a ese estado después de un rechazo | Registrar la decisión de la obra social | Administrativo |
| Última `Autorizacion` Rechazada | Reclamar ante la obra social (D-20); el canal es P-25. Se aparta a propósito de la bandeja, que conserva estos estudios en el grupo del Administrativo porque puede registrar una nueva decisión | Paciente |
| Habilitación económica vigente (Pago registrado o última Autorización Autorizada, D-28) y sin Turno activo, en Creado, Por pagar o Pendiente de autorización | Reservar el turno. Hoy el código no permite reservar desde Creado (§5) | Paciente |
| Turno sacado con Turno activo futuro | Asistir a la extracción | Paciente y centro |
| Turno sacado sin Turno activo (después de una cancelación o de 5 inasistencias o menos, P-14) | Reservar un turno nuevo | Paciente |
| **Precedencia sobre las filas de Listo para retirar:** Listo para retirar con la última Muestra de menos de 2 ml (`remuestreo_habilitado`) | Reservar un turno nuevo sin costo (ESC-43, P-14). Esa Muestra no entra en ningún lote (P-37) | Paciente |
| Listo para retirar, Muestra en «Listo para retirar» | Recoger la muestra | Transportista |
| Listo para retirar, Muestra en «En transporte al laboratorio central» | Entregar en el laboratorio central | Transportista |
| Listo para retirar, Muestra en «Recibida en laboratorio central» y lote incompleto sin Pompe urgente | Esperar a que se complete el lote (D-18) | El sistema |
| Lote listo para envío sin `fecha_autorizacion_ministerio` | Esperar la autorización del Ministerio (automática) | Ministerio (externo) |
| Lote autorizado y sin sellar | Sellar el lote (D-27) | Administrativo |
| Lote sellado y sin solicitud de retiro | Programar el retiro (ESC-21, D-24) | Administrativo |
| Retiro solicitado y Estudio todavía en Listo para retirar | Esperar el retiro | FedEx (externo) |
| «En viaje a la Facility de secuenciación» o «Siendo procesado en la Facility de secuenciación» | Esperar a la Facility; la señal de recepción e inicio es P-03 | Facility (externo) |
| «Datos crudos recibidos desde la Facility de secuenciación» | Tomar el estudio | Bioinformático |
| «En análisis de un bioinformático» | Cargar las variantes y publicar el informe | Bioinformático |

**Casos especiales:**
- Una Muestra sin volumen cargado sigue en la fila de su estado logístico, igual que el armado de lotes la trata como apta por criterio técnico (P-02).
- Si una condición no se puede determinar con los datos, el estudio se cuenta como «Sin determinar»; no se fuerza en una fila.

#### 3.1.2 Tramos del circuito

Para cada tramo se muestran la mediana y el p90 en días:

| # | Tramo | Fuente | Se puede medir |
|---|---|---|---|
| 1 | Alta → Turno reservado | `Estudio.fecha_creacion` → `Turno.fecha_creacion` (primer turno no cancelado) | Sí |
| 2 | Turno → Muestra lista para retirar | `Turno.fecha_hora` → `CambioEstadoMuestra` a «Listo para retirar» | Sí |
| 3 | Recogida → Llegada al central | `Muestra.fecha_recogida` → `fecha_llegada_central` | Sí |
| 4 | Llegada al central → Lote listo para envío | `fecha_llegada_central` → `SampleSet.fecha_listo_envio` | Sí |
| 5 | Lote listo → Autorización del Ministerio | `fecha_listo_envio` → `fecha_autorizacion_ministerio` | Sí |
| 6 | Autorización → Sellado | `fecha_autorizacion_ministerio` → `CambioEstadoSampleSet` con `sellado=True` | Sí |
| 7 | Sellado → Retiro efectivo de FedEx | Sellado → `CambioDeEstado` a «En viaje a la Facility de secuenciación». No se usa `fecha_hora_retiro_fedex`: es la fecha solicitada y una marca técnica previa a la llamada | Sí |
| 8 | «En viaje a la Facility de secuenciación» → «Siendo procesado en la Facility de secuenciación» | No hay transición registrada | **No medible (P-03).** Solo se muestra cuántos estudios hay en cada uno |
| 9 | Envío a la Facility → Datos crudos recibidos | `CambioDeEstado` a En viaje → `fecha_recepcion_datos_crudos` | Sí, sin separar el tramo 8. Hoy solo hay datos en la demo: sin la transición de P-03, los estudios llegan a datos crudos únicamente con el comando `simular_entrega_facility` |
| 10 | Datos crudos → Toma por el bioinformático | `fecha_recepcion_datos_crudos` → `CambioDeEstado` a «En análisis de un bioinformático» | Sí |
| 11 | Toma → Informado | `CambioDeEstado` a En análisis → `Informe.fecha_publicacion` | Sí |

Los tramos de la parte administrativa (Creado → Por pagar → Pendiente de autorización) **no se miden** mientras el historial de `CambioDeEstado` no registre esas transiciones (§5).

#### 3.1.3 Etapas de la vista agrupada

| Etapa | Estados |
|---|---|
| Administración y pago | Creado, Por pagar, Pendiente de autorización |
| Extracción | Turno sacado |
| Logística | Listo para retirar |
| Facility | En viaje a la Facility de secuenciación, Siendo procesado en la Facility de secuenciación |
| Análisis | Datos crudos recibidos desde la Facility de secuenciación, En análisis de un bioinformático |
| Informado | Informado |

### 3.2 Ingresos

¿Cuánto entra, por qué vía y dónde se pierde la conversión?

| Indicador | Fuente | Visualización | Prioridad |
|---|---|---|---|
| Dinero recaudado por período (N4), neto de cupones (ver «Qué se suma») | `RegistroFinanciero` con Pago (O26) → `Pago.importe`, en la moneda del Presupuesto (USD) | Indicador y barras mensuales | MVP |
| Medios de pago: Mercado Pago, otros pagos particulares y obras sociales autorizadas | `Pago.origen` (`mercadopago` frente al resto, criterio técnico de P-38), `Autorizacion` | Dona | MVP |
| Decisiones de obra social: autorizadas y rechazadas, más los estudios en Pendiente de autorización sin decisión | `Autorizacion.resultado`, `Estudio.estado` (derivado del criterio de la bandeja) | Barras apiladas | MVP |
| Conversión: presupuestos emitidos → pagados o autorizados | `Presupuesto`, `Pago`, `Autorizacion` | Embudo | MVP |
| Tasa de autorización global; rechazos que después pasaron a autorizados | `Autorizacion` por estudio | Indicador | MVP |
| Tasa de autorización por obra social | **No medible:** una decisión Rechazada no guarda la obra social (§5) | Barras | v2 |
| Presupuestos emitidos por mes e importe medio | `Presupuesto` | Línea | v2 |
| Tiempo del presupuesto al pago o a la autorización | `Presupuesto.fecha_creacion` → `Pago` / `Autorizacion` | Indicador y gráfico de caja | v2 |
| Ticket promedio (neto) y distribución de cuotas | `Pago.importe` con el mismo ajuste de N4, `cuotas_totales` | Indicador e histograma | v2 |
| % de pagos con cupón y descuento otorgado | `Pago.id_cupon`, `Cupon.porcentaje_descuento` | Indicador | v2 |
| Checkouts de Mercado Pago iniciados y no completados | `MPPreference.estado` | Indicador | v2 |
| Cuotas elegidas en Mercado Pago y % de checkouts con cupón | `MPPreference.cuotas`, `cupon_codigo` | Histograma e indicador | Exp. |
| Equivalente en ARS de los cobros por Mercado Pago, y cotización aplicada | `MPPreference.importe_neto_ars`, `cotizacion_usd_ars` (solo informativo, no se suma a N4) | Línea | Exp. |
| Facturación ARCA: emitidos, rechazados y pendientes; demora desde el pago; CAE por vencer | `ComprobanteARCA`, `FacturaEmitida` | Barras | Exp. |

**Qué se suma y qué no:**
- El dinero recaudado tiene **una sola fuente**: los Pagos registrados, que son la fuente financiera protegida (O26). Así se evita contar dos veces un cobro de Mercado Pago, que también crea un `Pago`.
- **Neto de cupones:** `Pago.importe` no significa lo mismo en todos los pagos. El de Mercado Pago guarda el neto; el particular con cupón guarda el bruto del Presupuesto (§5).
  - La propuesta es calcular el neto como bruto × (1 − `porcentaje_descuento`/100) cuando hay cupón y `origen` no es `mercadopago`.
  - La tarjeta lo aclara. La alternativa es que el backend guarde el neto, y se decide en la §8.
- No se estima lo que paga la obra social, porque ese monto no está modelado (P-06). De las obras sociales solo se cuentan las autorizaciones. `ObraSocial.porcentaje_cobertura` se muestra solo como dato informativo.

### 3.3 Clínica y genómica

¿Qué se estudia y qué se encuentra?

| Indicador | Fuente | Visualización | Prioridad |
|---|---|---|---|
| Estudios por patología (N3), para las cinco de D-01: presuntivos, investigados, y estudios con resultado positivo que investigaban esa patología | `DiagnosticoPresuntivo`, `Investiga`, `Estudio.resultado` | Barras agrupadas | MVP |
| Tasa de resultado positivo, global y por patología investigada | `Estudio.resultado`, `Investiga` | Barras | MVP |
| Patologías sospechadas en el tiempo | `DiagnosticoPresuntivo`, `Paciente.fecha_creacion` | Línea por patología | v2 |
| Patologías y genes por estudio (promedio y distribución) | `Investiga`, `Incluye` | Histograma | v2 |
| Coincidencia entre la patología presuntiva y la investigada | `DiagnosticoPresuntivo`, `Investiga` | Indicador | v2 |
| Variantes registradas por clasificación, incluida «sin clasificación» (P-35; benignas e inocuas, P-08) | `SeRegistran.clasificacion` | Barras | v2 |
| Variantes por estudio; genes con más variantes; variantes recurrentes en varios estudios | `SeRegistran`, `Variante.id_gen` | Ranking (con supresión) | v2 |
| Síntomas más registrados, globales y por patología; síntomas por paciente | `Presentar`, `SeCaracteriza` | Ranking e histograma | v2 |
| V01: % de altas por síntoma Cardinal y % por dos o más Secundarios | `Presentar`, `SeCaracteriza` | Dona | v2 |
| Tipo de sospecha: Clínica o Familiar; tasa de resultado positivo en cada una | `Paciente.tipo_sospecha`, `Estudio.resultado` | Barras | v2 |
| Genes más analizados; % de genes adicionales; % que solicita hallazgos secundarios | `Incluye.agregado_por_medico`, `Estudio.solicita_hallazgos_secundarios` | Ranking | v2 |
| Pompe urgente: casos y tiempo hasta el informe (ver nota) | `Paciente.fecha_nacimiento`, `Investiga`, `estudios/reglas.py::es_pompe_urgente` | Indicador | v2 |
| Edad al alta por rangos; tasa de resultado positivo por rango | `Paciente.fecha_nacimiento` | Histograma | Exp. |
| Antecedentes familiares de la patología investigada | `TieneUnDiagnosticoConocidoDe` | Indicador | Exp. |
| Síntomas del catálogo que nunca se registran; síntomas por versión de SNOMED | `SeCaracteriza`, `Presentar`, `Sintoma.publicacion` | Tabla | Exp. |

**Notas:**
- **Resultado positivo y patología.** `Estudio.resultado` es Positivo o Negativo por estudio, no por patología. Un estudio con varias patologías cuenta en cada una. El core no infiere un diagnóstico definitivo (O38, PO-20261021 §1, P-31), así que no se habla de «diagnósticos confirmados».
- **Pompe urgente.** La edad de referencia no está decidida (zona 10). Como criterio técnico:
  - los pendientes usan la fecha de hoy, igual que `logistica/reglas.py` y `resultados/services.py`;
  - el histórico usa la fecha de alta del estudio.

### 3.4 Extracciones

¿Alcanza la agenda y cómo salen las muestras?

| Indicador | Fuente | Visualización | Prioridad |
|---|---|---|---|
| Muestras tomadas por centro de extracción (N2) | `Muestra` → `Turno.id_centro_de_extraccion` | Mapa de calor centro × semana (alternativa: barras) | MVP |
| Turnos próximos por centro (7 días) | `Turno.fecha_hora`, no cancelados | Barras | MVP |
| Muestras con menos de 2 ml (remuestreo, E18): cantidad y tasa por centro. Las muestras sin volumen cargado (P-02) no entran en el denominador | `Muestra.volumen_ml` | Indicador y barras | MVP |
| Ocupación de la agenda: turnos tomados sobre los posibles (L–V, 9 a 18, cada 15 min, sin feriados) | `Turno`, `extracciones/calendario.py`, `settings.FERIADOS` | Barras por centro y día | MVP |
| Tasa de inasistencia y de cancelación por centro | `Turno.inasistencia`, `cancelado` | Barras | MVP |
| Inasistencias en el tiempo | `Turno.inasistencia`, `fecha_hora` | Línea | v2 |
| Estudios cerca del límite de inasistencias (4 o 5), con el contador por estudio y sin reinicio del criterio provisorio de P-10 | `Turno` agregado por estudio | Indicador | v2 |
| Demanda por bloque de 15 minutos y por día de la semana | `Turno.fecha_hora` | Mapa de calor día × bloque | v2 |
| Días de espera desde la reserva hasta el turno | `Turno.fecha_creacion` → `fecha_hora` | Gráfico de caja | v2 |
| Turnos por estudio (reprogramaciones) | `Turno` agregado por estudio | Histograma | v2 |
| Distribución del volumen de muestra, con la línea de 2 ml marcada | `Muestra.volumen_ml` | Histograma | v2 |
| Volumen medio por centro; centros por provincia | `Muestra.volumen_ml`, `CentroDeExtraccion` | Barras | Exp. |

### 3.5 Logística

¿Fluyen las muestras del centro a la Facility?

| Indicador | Fuente | Visualización | Prioridad |
|---|---|---|---|
| Avance de las Órdenes del día: muestras recogidas y con llegada registrada, por Orden | Cruce de `Muestra.fecha_recogida` con los centros de la Orden, como en `logistica/queries.py` | Barras de progreso | MVP |
| Muestras por estado logístico: «Listo para retirar», «En transporte al laboratorio central», «Recibida en laboratorio central», «En viaje a la Facility de secuenciación», «Siendo procesado en la Facility de secuenciación» | `Muestra.estado_logistico` | Barras | MVP |
| Lotes pendientes por etapa: sin autorización del Ministerio, sin sellar, sin solicitud de retiro, retiro solicitado | `SampleSet` (fechas y marcas) | Indicador por etapa | MVP |
| Lotes completos (10) frente a incompletos; antigüedad de los incompletos | `SampleSet`, `CambioEstadoSampleSet.cantidad` | Barras e histograma | MVP |
| Lotes abiertos frente a sellados; tamaño medio; tiempo hasta completar el lote | `SampleSet.sellado`, `CambioEstadoSampleSet` | Barras e indicador | v2 |
| Composición de los lotes: muestras por lote y etapa de cada uno | `Muestra.id_sample_set`, `SampleSet` | Barras apiladas por lote | v2 |
| Tiempo de traslado (recogida → llegada) por transportista y por provincia | `Muestra.fecha_recogida`, `fecha_llegada_central`, `id_transportista` | Gráfico de caja | v2 |
| Tiempo del turno a la recogida | `Turno.fecha_hora` → `Muestra.fecha_recogida` | Gráfico de caja | v2 |
| Recorridos por transportista y por mes; centros por recorrido; % de recorridos optimizados | `OrdenDelDia`, `Recorre`, `optimizacion_simulada` | Barras | v2 |
| Lotes de Pompe urgente enviados incompletos | `SampleSet`, `logistica/reglas.py` | Indicador | v2 |
| Recogidas por centro y provincia | `Muestra`, `CentroDeExtraccion` | Mapa (Leaflet, ya instalado) | v2 |
| Tiempo en cada estado logístico; tiempo entre cambios de estado del lote | `CambioEstadoMuestra`, `CambioEstadoSampleSet` | Barras | Exp. |

### 3.6 Bioinformática

¿Hay capacidad para el volumen de datos que llega?

| Indicador | Fuente | Visualización | Prioridad |
|---|---|---|---|
| Backlog: estudios en «Datos crudos recibidos desde la Facility de secuenciación» sin tomar, y su antigüedad | `Estudio.estado`, `fecha_recepcion_datos_crudos` | Indicador e histograma | MVP |
| Estudios en análisis por bioinformático | `Estudio.id_bioinformatico` | Barras | MVP |
| Pompe urgente pendiente y su antigüedad | `Estudio`, `Investiga`, `Paciente` (nota de §3.3) | Indicador (con supresión) | MVP |
| Datos crudos recibidos de la Facility por mes | `Estudio.fecha_recepcion_datos_crudos` | Barras | v2 |
| Tiempo de datos crudos a toma, de toma a informe, y de datos crudos a publicación del informe | `fecha_recepcion_datos_crudos`, `CambioDeEstado`, `Informe` | Gráfico de caja e histograma, agregados | v2 |
| Informes publicados por semana | `Informe.fecha_publicacion` | Línea | v2 |

### 3.7 Médicos y catálogo

¿Quién deriva y está completo el catálogo?

| Indicador | Fuente | Visualización | Prioridad |
|---|---|---|---|
| Médicos activos (con un alta en el período) y médicos nuevos | `Usuario`, `Estudio.id_usuario` | Indicador | MVP |
| Pacientes nuevos por período | `Paciente.fecha_creacion` | Línea | MVP |
| Estudios por médico y por especialidad; pacientes por médico del alta | `Estudio`, `Declara`, `Paciente.id_medico_alta` | Ranking | v2 |
| Tasa de resultado positivo por médico y por especialidad | `Estudio.resultado` | Barras (con supresión) | Exp. |
| Cobertura del catálogo: patologías con Cardinal, Secundarios y genes; patologías incompletas; síntomas por tipo | `SeCaracteriza`, `SeAsocia` | Tabla de completitud | v2 |
| Cupones por estado (disponible, médico, paciente, usado), por médico y % de uso | `Cupon.estado` | Barras | v2 |
| Cupones vencidos y por vencer en 30 días: se derivan de `fecha_vencimiento`; las reglas de vigencia son P-07 | `Cupon.fecha_vencimiento` | Indicador | Exp. |

### 3.8 Sistema e integraciones

¿El sistema y sus proveedores responden?

| Indicador | Fuente | Visualización | Prioridad |
|---|---|---|---|
| Retiros de FedEx pendientes de conciliación: solicitud iniciada (`fecha_hora_retiro_fedex`) y sin `id_retiro_fedex` | `SampleSet` (marca de `app/AGENTS.md`, Logística) | Indicador y alerta | MVP |
| Envíos al Ministerio pendientes de conciliación: CSV generado, con respuesta guardada sin registrar o con resultado incierto. Se separan de la espera normal de la autorización automática | `SampleSet.archivo_csv`, `fecha_autorizacion_ministerio`, respuesta en storage | Indicador y alerta | MVP |
| Fallos de integración por proveedor (SNOMED, CDSS, Apigen, Ministerio, FedEx, Mercado Pago, familiograma, cupones, chatbot) | **Falta el dato** (§5) | Barras y línea | v2 |
| Distribución de usuarios por rol; altas por rol y por mes; médicos con matrícula | `Usuario.id_rol`, `fecha_creacion`, `matricula` | Barras | v2 |
| Usuarios activos por rol (7 y 30 días) y cuentas que no completaron el primer acceso | `Usuario.last_login`, `debe_cambiar_contrasena` | Barras | v2 |
| Elementos de la bandeja del Administrativo por grupo | Grupos de `notificaciones/queries.py` | Barras | v2 |
| Avisos enviados por rol del destinatario, evento, canal y día; avisos por estudio | `Aviso` | Barras apiladas e histograma | v2 |
| 2FA: intentos hasta validar, reenvíos, % de códigos usados frente a vencidos, fallas de envío y bloqueos | `Intento2FA` | Indicador | Exp. |
| Dispositivos de confianza activos por rol y sin uso hace más de N días | `DispositivoConfianza.activo`, `fecha_ultimo_uso` | Indicador | Exp. |

### 3.9 Tipos de gráfico

| Tipo | Para qué | Ejemplos |
|---|---|---|
| Indicador (número grande con variación) | Un valor y su cambio contra el período anterior | Dinero recaudado, % informados |
| Barras / columnas | Comparar cantidades entre categorías | Estudios por estado, por médico, muestras por estado logístico |
| Barras apiladas o agrupadas | Partes de un total por categoría | Estudios presuntivos, investigados y con resultado positivo por patología |
| Dona | Proporción de pocas categorías (hasta 5) | Medios de pago |
| Línea / área | Evolución en el tiempo | Altas por mes, inasistencias |
| Calendario de calor | Días más activos del año | Estudios realizados (N1) |
| Mapa de calor | Dos dimensiones de tiempo o lugar | Turnos día × bloque, muestras centro × semana |
| Gráfico de caja | Distribución de tiempos con mediana, cuartiles y extremos, sin puntos individuales | Traslado por transportista, entrega del informe |
| Histograma | Distribución de un valor | Volumen de muestra, antigüedad del backlog |
| Embudo | Pérdidas en una secuencia que sí es lineal | Conversión del presupuesto |
| Sankey | Flujo con bifurcaciones y retornos | Estados del estudio (cuando el historial esté completo) |
| Mapa geográfico | Actividad por provincia o centro | Recogidas y estudios por provincia |
| Tabla | Detalle agregado para leer o exportar | Pendiente más antiguo por actividad |

Todos los gráficos tienen tooltip con el valor exacto, leyenda con texto (no solo color) y una tabla equivalente accesible para lectores de pantalla. **No se usan gráficos de dispersión** con un punto por estudio, porque contradicen el principio 1.

---

## 4. Indicadores en la pantalla de cada rol (fase posterior)

La fuente propone también métricas por rol. Se integran así:
- El tablero de la Dirección ya las contiene **agregadas para todo el laboratorio**.
- Además, cada rol podría ver una franja de 3 o 4 indicadores **de su propio trabajo** en su pantalla de inicio. Su alcance es el mismo que ya tienen sus listados; no amplía el acceso.

Esta fase va después del tablero y aprovecha el mismo catálogo de métricas.

| Rol | Indicadores propuestos | Qué existe hoy |
|---|---|---|
| Médico tratante | Sus estudios por estado; estudios que esperan una acción suya; altas por semana o mes; días de alta a turno y de alta a informe; % informados; pendientes por antigüedad; patologías y genes por estudio, solo como agregado | «Estudios de mis pacientes» tiene el listado, sin agregados |
| Paciente | Estado actual, próxima acción, próximo turno, documentos disponibles, días desde el último cambio y avisos recientes | Ya está en Turno, Presupuesto e Historial: **no son métricas sino información del estudio**. Solo se propone ordenarla como una tarjeta «Tu próximo paso» |
| Administrativo | Pendientes por actividad y el más antiguo; turnos ocupados o disponibles por centro; lotes completos o incompletos; muestras con menos de 2 ml; Ministerio y FedEx pendientes o con error; estudios en las cuatro etapas de la Facility (N-01) | La bandeja (D-17) y el seguimiento de la Facility ya cubren parte |
| Bioinformático | Disponibles para tomar; en análisis; antigüedad del más viejo; tiempos de recepción a toma y de toma a informe; informados por período; Pompe urgente; variantes por clasificación, incluida «sin clasificación» | La bandeja lista los estudios, sin tiempos |
| Transportista | Paradas de la Orden; muestras recogidas, entregadas y pendientes; % de avance (muestras, no paradas visitadas, §5); recogidas por centro y fecha; historial con su avance (P-54) | La Orden del día y el historial ya muestran parte |
| Gerente médico | Cobertura del catálogo y patologías incompletas; síntomas por tipo; disponibilidad de las cinco patologías para el alta; cupones por estado y por médico; % de uso | El catálogo y los cupones listan, sin agregados |

---

## 5. Datos que faltan o que hay que derivar

| Necesidad | Situación | Propuesta |
|---|---|---|
| Vía económica de un estudio antes de la primera decisión | `emitir_presupuesto` pone siempre `modalidad_economica = "particular"`. La vía obra social y `id_obra_social` se asignan solo con una decisión Autorizada; `Autorizacion` no guarda la obra social y `RegistroFinanciero` solo se crea para las Autorizadas (`gestion_economica/services.py`) | La vía se identifica por la existencia de alguna `Autorizacion` o por el estado Pendiente de autorización. La tasa por obra social queda **no medible** hasta que se registre la obra social de las decisiones Rechazadas (§8) |
| Importe de un pago con cupón | El pago particular con cupón guarda el bruto del Presupuesto; el de Mercado Pago guarda el neto (`services_mercadopago.py`) | Se ajusta con el porcentaje del cupón (§3.2), o el backend pasa a guardar el neto (§8) |
| Historial completo de estados del Estudio | `gestion_economica/services.py` pasa a «Pendiente de autorización» asignando el campo, sin `CambioDeEstado`. Ningún servicio ejecuta Creado → Por pagar (solo D-16 lleva a Por pagar). Tampoco existe Creado → Turno sacado: un estudio pagado en Creado no puede reservar turno (`extracciones/services.py`), aunque D-28 lo prevé | Decidir en el equipo si se corrige el backend (con su plan y revisión). Mientras tanto, los tramos administrativos, el Sankey y las antigüedades basadas en el historial quedan como **no medibles**; los demás tiempos usan fechas propias de cada entidad |
| Transición «En viaje» → «Siendo procesado» | No existe en el backend (P-03) | Solo se cuentan los estudios en cada estado, sin tiempo entre los dos |
| Parada visitada por el transportista | `Recorre` solo tiene orden, centro y posición; `Muestra` no está vinculada a la Orden; no hay «recorrido completado» (P-54) | El avance se mide con las muestras recogidas o con llegada, cruzando `fecha_recogida` con los centros de la Orden |
| Fallos de integración por proveedor | Hoy solo quedan en el log | Tabla de eventos de integración (proveedor, operación, resultado, código y latencia, **sin datos clínicos**). Es un cambio de backend con su propio plan y revisión |
| Cobros de Mercado Pago sobre estudios ya pagados y canjes de cupón fallidos | Solo quedan en el log (`app/AGENTS.md`, Mercado Pago) | Entran en la misma tabla de eventos si se agrega |
| Provincia del paciente | `Paciente` no la guarda | Se usa la provincia del centro de extracción del turno, y se aclara en la tarjeta |
| Sexo del paciente | No se guarda; solo existe el de los familiares | No se mide |
| Remuestreo | No hay marca: se deriva de `volumen_ml < 2` (E18). Si el volumen es nulo (P-02), se considera desconocido | Se usa la derivación sin contar los nulos; si el remuestreo se registra después, se cambia la fuente |
| Turnos posibles por centro | No hay agenda guardada | Se calculan con `extracciones/calendario.py` y `settings.FERIADOS` |
| Elementos de la bandeja «atendidos» frente a «sin atender» | La bandeja no guarda quién atendió ni cuándo, y los avisos no tienen estado leído / no leído (P-12, P-23) | Solo se cuentan los pendientes actuales por grupo |
| Quién creó cada registro (actividad por usuario) | D-21 registra fechas, no el usuario creador (pendiente relacionado con P-15) | Solo se mide lo que tiene actor explícito: estudios por médico, pacientes por médico del alta, muestras por transportista y estudios por bioinformático |
| Monto cubierto por la obra social | No está modelado (P-06) | El dinero recaudado solo suma pagos |
| Reanálisis | No hay servicio que lo cree (P-05) | El indicador queda en cero hasta que exista |
| Conversación del chatbot | No se guarda (zona 23) | No se mide |
| Procesos internos de la Facility y de los centros | Fuera del alcance del core | No se miden |

---

## 6. Rol Director/a del laboratorio

- Es un valor nuevo de `Rol`. Se registra en D-33 como actor nuevo decidido por el proyecto (D-22 no lo prevé) y se crea con la semilla `cargar_datos_iniciales`.
- Quién da de alta la cuenta sigue abierto (P-09). Mientras tanto se crea con un comando o con la semilla, como los demás roles internos.
- Como tiene login real, le aplica el 2FA para todos los roles con login (P-44).
- Su inicio (`INICIO_POR_ROL`) es el tablero y su menú tiene solo las pestañas, los reportes y su perfil.
- Los endpoints del tablero son de solo lectura, se protegen con `requiere_rol(DIRECTOR)` y devuelven solo agregados, ya con la supresión aplicada.
- La configuración de Inicio (lista ordenada de claves y período por defecto) se guarda por usuario.

---

## 7. Implementación (a planificar después)

Solo para orientar el próximo plan:
- **Backend:**
  - App `metricas` de solo lectura, con un catálogo de métricas: clave → consulta agregada → forma de la respuesta.
  - Agregaciones del ORM; la supresión, incluida la complementaria, se aplica en el servidor antes de responder o exportar.
- **Endpoints propios de agregación:** el tablero no reutiliza los listados existentes de la API, porque traen filas con datos personales y paginadas.
- **Frontend:**
  - Los charts de shadcn, que usan Recharts, coherentes con la UI actual y los tokens de GenomIT, con temas claro, oscuro y de contraste alto.
  - El gráfico de caja, el calendario de calor y el Sankey no vienen en los charts de shadcn: hay que armarlos con Recharts o con un componente chico propio.
  - Las tablas agregadas usan la `Table` del sistema, y TanStack Table solo si hace falta ordenar o filtrar del lado del cliente.
  - Chart.js se descarta, para no mezclar dos librerías de gráficos.
- **Exportación:** CSV desde el endpoint y PDF con la vista de impresión o con `config/pdf.py`, siempre con la supresión aplicada.
- **Datos de demostración** para ver el tablero con contenido, cargados por comando y nunca mostrados como datos reales.
- **Flujo de `app/AGENTS.md`:** `analista-requerimientos` (incluida la tabla de §3.1.1), plan, `revisor-backend` y `revisor-calidad`.

## 8. Puntos para decidir en el equipo

1. Confirmar las ocho pestañas y su orden.
2. Confirmar el conjunto inicial de Inicio (14 tarjetas: las cuatro núcleo y el MVP de diez) y el límite de 16.
3. Qué cuenta como «estudio realizado» en N1. Proponemos mostrar dos líneas: solicitados (alta) e informados.
4. Si «laboratorios» en N2 significa los centros de extracción, que es la interpretación de esta propuesta.
5. Umbrales por defecto de las alertas, por ejemplo cuántos días cuentan como «estancado».
6. Si los indicadores por rol de la §4 entran en esta entrega o en una posterior.
7. Si se corrige el historial de estados del Estudio (§5), necesario para los tramos administrativos y el Sankey. Esto incluye el vacío de Creado → Turno sacado.
8. Si se registra la obra social de las decisiones Rechazadas, para medir la tasa de autorización por obra social.
9. Para el dinero recaudado (N4): ajustar el neto en el tablero o que el backend guarde el importe neto de los pagos con cupón.
10. Si se agrega el registro de eventos de integración de la §5, necesario para medir los fallos por proveedor.

---

## Apéndice A. Destino de cada ítem de la fuente

Cubre la línea 37 de `propuestas de metricasmd.md` (catálogo por atributo). Las métricas transversales (líneas 1–18), el MVP (19–30) y las métricas por rol (39–45) están en las §2.2, §3 y §4. «Excluido» indica que el ítem no entra en el tablero y por qué.

| Ítem de la fuente | Destino |
|---|---|
| Usuario: id_rol, altas por rol y mes, matrícula, debe_cambiar_contrasena, last_login | §3.8 (v2) |
| Especialidad / Declara: médicos y estudios por especialidad; positivos por especialidad | §3.7 (v2; positivos, Exp. con supresión) |
| DispositivoConfianza: activos, sin uso | §3.8 (Exp.) |
| Intento2FA: intentos, reenvíos, bloqueos, usados, envío fallido, vencidos | §3.8 (Exp.) |
| Paciente: edad, menores de 4 meses, tipo_sospecha, médico del alta | §3.3, §3.7 |
| Paciente: version_informacion_familiar | Excluido: es un dato técnico de CT-01, sin pregunta de gestión |
| Familiar: parentesco, sexo, edad, fallecido | Excluido: son datos de terceros sensibles; con pocos casos permiten reidentificar |
| Familiograma: desactualizado, fecha de generación, advertencias, simulado | Excluido: son datos técnicos de la integración. Si se quiere medir el módulo, entra en los fallos de integración (§3.8) |
| Síntomas frecuentes en pacientes (`Presentar`) y por paciente | §3.3 (v2) |
| Síntomas frecuentes en familiares (`Manifiesta`) | Excluido por el mismo motivo que Familiar |
| Síntomas por versión de SNOMED; síntomas del catálogo que nunca se registran | §3.3 (Exp.) |
| SeCaracteriza: Cardinal frente a Secundarios | §3.3 (v2) |
| Estudios y diagnósticos presuntivos por patología; patologías por estudio; coincidencia presuntiva frente a investigada | §3.3 (MVP / v2) |
| TieneUnDiagnosticoConocidoDe | §3.3 (Exp.) |
| Genes por estudio, más analizados, adicionales, hallazgos secundarios | §3.3 (v2) |
| Variantes por estudio, genes con más variantes, recurrentes, clasificación | §3.3 (v2) |
| Estudio: estado, backlog, resultado (global, por patología, por médico, por edad), hallazgos, modalidad, datos crudos, médico, bioinformático, obra social | §3.1, §3.2, §3.3, §3.6, §3.7 |
| CambioDeEstado: tiempos, retornos, estancados, cohortes, Sankey | §3.1; las partes con historial incompleto son no medibles (§5) |
| Reanalisis | §3.1 (Exp.; cero hasta que exista, P-05) |
| ObraSocial.porcentaje_cobertura | §3.2, solo informativo (P-06) |
| Presupuesto: importe, emitidos por mes, conversión, tiempo hasta el pago | §3.2 |
| Pago: importe, cuotas, origen, cupón | §3.2 (`origen` según el criterio de P-38) |
| Autorizacion: tasa, rechazos que pasaron a autorizados, tiempo | §3.2 (tasa global; por obra social, no medible, §5) |
| Cupon: estado, descuento, vencimiento, por médico | §3.2, §3.7 (P-07) |
| MPPreference: estado, cuotas, ARS/USD, cotización, cupón | §3.2 (v2 / Exp.; el ARS solo es informativo) |
| FacturaEmitida / ComprobanteARCA | §3.2 (Exp.) |
| Provincia / CentroDeExtraccion: centros por provincia, turnos y estudios, mapa | §3.1, §3.4, §3.5 |
| Turno: ocupación, mapa de calor, días de espera, cancelación, inasistencia, cerca de 5, turnos por estudio | §3.4 |
| Muestra: volumen, estado logístico, turno → recogida, recogida → llegada, por transportista | §3.4, §3.5 |
| CambioEstadoMuestra | §3.5 (Exp.) |
| OrdenDelDia / Recorre: recorridos, centros por recorrido, optimizados | §3.5 (v2) |
| Recorre: muestras por parada | Se mide como recogidas por centro de la Orden (§3.5), no por parada (§5) |
| SampleSet: sellado, tamaño, completos, tiempo hasta completar, antigüedad, Ministerio, FedEx, localización | §3.5; la demora de FedEx se mide hasta el retiro efectivo (§3.1.2, tramo 7) |
| SampleSet: retiro_fedex_simulado | Excluido: es una marca técnica del stub |
| SampleSet: localizacion (lotes por ubicación) | Excluido: es texto libre sin valores definidos; las etapas del lote ya se miden con las fechas y marcas (§3.5) |
| CambioEstadoSampleSet: llenado del lote, tiempo entre cambios | §3.5 |
| Informe: por semana, toma → informe, alta → informe | §3.1, §3.6 |
| Aviso: por evento, canal, día, estudio y rol | §3.8 (v2) |
