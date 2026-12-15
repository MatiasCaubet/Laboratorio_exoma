# Machete: almacén de datos y modelo estrella

Resumen del almacén del tablero de la Dirección (app `almacen`). Detalle campo por campo: `INFORME_TABLERO_ALMACEN.md` y `almacen_explicado.html`. Es criterio técnico del equipo, no una decisión del PO.

---

## 1. En 30 segundos

```text
Base operativa ──ETL (carga completa)──▶ tablas dw_* (estrella) ──▶ API /api/metricas ──▶ Tablero (React)
```

- El tablero **nunca lee la base operativa**, solo las `dw_*`. El core no escribe en ellas.
- **32 tablas:** 7 dimensiones, 2 puentes, 18 hechos, 4 agregados diarios y 1 registro de cargas (`dw_carga`).
- **ETL:** `almacen/etl.py`. Reemplaza todo en una transacción. Se dispara con `actualizar_almacen`, el botón «Actualizar datos» o el primer uso.
- Vive en la misma base, o en otra con `ALMACEN_DATABASE_URL` (`almacen/router.py`).

| Concepto | Qué es | Ejemplo |
|---|---|---|
| **Hecho** | Lo que se mide; una fila por evento o entidad | un Pago, un Turno |
| **Dimensión** | Por qué se agrupa o filtra | fecha, centro, patología |
| **Medida** | El número del hecho | importe neto, días hasta el informe |
| **Grano** | Qué representa exactamente una fila | «un Estudio» |
| **Estrella** | Hecho al centro, dimensiones desnormalizadas alrededor | |
| **Constelación** | Varios hechos que comparten dimensiones | es nuestro caso |

---

## 2. Justificación general del diseño

**Por qué un almacén aparte y no consultar la base operativa**
- El modelo operativo está normalizado para registrar el circuito; el tablero necesita agregar muchos meses por muchas categorías.
- Las condiciones derivadas (próxima acción, antigüedad, duraciones) se calculan **una vez** en la carga y son iguales para todos los gráficos.
- **Privacidad:** el almacén no guarda datos identificatorios de Pacientes, así que el rol Director/a no puede llegar a ellos aunque falle un filtro de la API.
- No compite con la operación del laboratorio y puede moverse a otra base.

**Por qué estrella (Kimball) y no copo de nieve ni modelo normalizado**

| Decisión | Motivo |
|---|---|
| Grano declarado en cada hecho | Evita contar dos veces |
| Jerarquías desnormalizadas en la dimensión | Subir de nivel es un `GROUP BY` sobre otra columna, sin joins extra |
| Dimensiones conformadas (compartidas) | Hechos distintos se comparan por las mismas categorías |
| Dimensión propia solo si la comparten ≥ 2 hechos | Evita tablas de una columna. Excepción: `dw_dim_estado` (tres niveles y orden propio) |
| Dimensiones degeneradas en el hecho | `medio → vía`, `cuotas → plazo → modalidad` viven en `dw_hecho_pago` |
| Puentes para N:M | Un Estudio con dos Patologías cuenta en ambas sin duplicar el hecho |
| Carga completa con reemplazo | Simple, idempotente, sin filas huérfanas; el volumen lo permite |
| Agregados diarios | Series de tiempo rápidas para conteos e importes |
| Medianas, p90 y porcentajes se recalculan desde el hecho | No son aditivos: promediar promedios da mal |

**Lo que se resigna:** no hay historia de cambios de las dimensiones (no hay SCD: cada carga muestra la foto actual) y los datos tienen la antigüedad de la última carga («Datos al …»).

---

## 3. Modelo estrella general

```mermaid
flowchart LR
  subgraph DIM[Dimensiones]
    F[(dim_fecha)]
    C[(dim_centro)]
    P[(dim_personal)]
    PA[(dim_patologia)]
    E[(dim_estado)]
    ED[(dim_edad)]
    R[(dim_rol)]
  end

  subgraph CIR[Circuito del estudio]
    HE[hecho_estudio]
    HTR[hecho_tramo]
  end
  subgraph CLI[Clínica]
    HPA[hecho_paciente]
    HPR[hecho_presuntivo]
    HSI[hecho_sintoma]
    HVA[hecho_variante]
    HCA[hecho_catalogo]
  end
  subgraph ECO[Economía]
    HPS[hecho_presupuesto]
    HPG[hecho_pago]
    HAU[hecho_autorizacion]
    HCU[hecho_cupon]
  end
  subgraph LOG[Extracción y logística]
    HTU[hecho_turno]
    HMU[hecho_muestra]
    HLO[hecho_lote]
    HOR[hecho_orden]
  end
  subgraph SIS[Sistema]
    HAV[hecho_aviso]
    HUS[hecho_usuario]
    HBA[hecho_bandeja]
  end

  F --- CIR & CLI & ECO & LOG & SIS
  C --- HE & HPA & HTU & HMU
  P --- HE & HPA & HPG & HCU & HMU & HOR
  E --- HE
  ED --- HE & HPA
  R --- HAV & HUS
  PA --- HPR & HCA
  PA --- PTE{{puente_estudio_patologia}} --- HE
```

Cada línea a un bloque entero es `dim_fecha`, que usan casi todos; `hecho_catalogo` y `hecho_bandeja` son fotos sin fecha. El cruce exacto está en la matriz siguiente.

### Matriz hechos × dimensiones

| Hecho (grano: una fila por…) | Fecha | Centro | Personal | Patol. | Estado | Edad | Rol |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Estudio | ● (8) | ● | ● (2) | puente | ● | ● | |
| Tramo terminado del circuito | ● | | | | | | |
| Paciente dado de alta | ● | ● | ● | | | ● | |
| Diagnóstico presuntivo | ● | | | ● | | | |
| Síntoma registrado | ● | | | | | | |
| Variante registrada | ● | | | | | | |
| Patología del catálogo | | | | ● | | | |
| Presupuesto | ● | | | | | | |
| Pago | ● | | ● | | | | |
| Decisión de obra social | ● | | | | | | |
| Cupón | ● | | ● | | | | |
| Turno | ● (2) | ● | | | | | |
| Muestra | ● (2) | ● | ● | | | | |
| Sample set (lote) | ● (2) | | | | | | |
| Orden del día | ● | | ● | | | | |
| Aviso aceptado | ● | | | | | | ● |
| Cuenta de usuario | ● | | | | | | ● |
| Grupo de la bandeja | | | | | | | |

● (n) = la dimensión cumple n roles (p. ej. alta, turno, informe).

---

## 4. Dimensiones

| Dimensión | Atributos / jerarquía |
|---|---|
| `dim_fecha` | día → semana → mes → trimestre → semestre → año; día de semana, hábil, feriado |
| `dim_centro` | centro → provincia → región (INDEC) |
| `dim_personal` | nombre, rol; médico → especialidad; transportista → provincia → región; fecha de alta |
| `dim_patologia` | patología → grupo bioquímico → familia (lisosomales) |
| `dim_estado` | estado (valores exactos del dominio) → etapa → fase; orden |
| `dim_edad` | rango → pediátrico/adulto. **No** guarda fecha de nacimiento |
| `dim_rol` | rol → tipo (Pacientes, Médicos, Personal) |
| `puente_medico_especialidad` | médico ↔ especialidades (hoy ningún gráfico lo consulta) |
| `puente_estudio_patologia` | estudio ↔ patologías investigadas |

---

## 5. Las estrellas, una por una

### Circuito
- **`hecho_estudio`** (foto acumulativa). Dim: fecha × 8 (alta, presupuesto, primer turno, muestra, envío, datos crudos, toma, informe), estado, médico, bioinformático, centro, edad, patologías (puente). Degeneradas: resultado, modalidad, tipo de sospecha, próxima acción → responsable. Medidas: días entre hitos, días en el estado, retornos a pago, remuestreos, Pompe urgente (al alta y hoy).
- **`hecho_tramo`**. Dim: fecha de fin. Tramo → fase. Medida: días. Es la base de medianas y cuellos de botella.

### Clínica
- **`hecho_paciente`**: fecha de alta, médico, edad, centro del primer turno (no se guarda domicilio), tipo de sospecha.
- **`hecho_presuntivo`**: fecha, patología. Sin clave del Paciente.
- **`hecho_sintoma`**: fecha, síntoma → rol en el catálogo (cardinal, secundario, fuera). Sin clave del Paciente.
- **`hecho_variante`**: fecha del informe, clasificación ACMG → grupo. Sin clave del Estudio.
- **`hecho_catalogo`**: patología; cardinales, secundarios y genes.

### Economía
- **`hecho_presupuesto`**: fecha; importe, habilitado, días hasta habilitar, en pipeline.
- **`hecho_pago`**: fecha, médico; medio → vía, cuotas → plazo → modalidad, con cupón; **importe neto USD**.
- **`hecho_autorizacion`**: fecha; resultado, si es la última decisión.
- **`hecho_cupon`**: fecha, médico; estado → situación, vencido, porcentaje → banda.

### Extracción y logística
- **`hecho_turno`**: fecha del turno y de reserva, centro; hora → franja, cancelado, inasistencia, días de espera.
- **`hecho_muestra`**: fecha de toma y llegada, centro, transportista; estado → ubicación, volumen, insuficiente, días de traslado.
- **`hecho_lote`**: creación y listo; etapa → fase del envío, cantidad, completo, días abierto, pendientes de conciliar (FedEx, Ministerio).
- **`hecho_orden`**: fecha, transportista; centros, recogidas, entregadas.

### Sistema
- **`hecho_aviso`**: fecha, rol; evento → proceso, canal. Sin texto ni destinatario.
- **`hecho_usuario`**: fecha de alta, rol; días sin acceso, sin primer acceso.
- **`hecho_bandeja`**: grupo → área, cantidad (foto de la carga).

### Agregados diarios
| Tabla | Dimensiones | Medidas |
|---|---|---|
| `agg_estudios_dia` | fecha | solicitados, informados, datos crudos |
| `agg_ingresos_dia` | fecha, medio/vía | pagos, monto |
| `agg_muestras_dia` | fecha, centro | muestras, con volumen, insuficientes |
| `agg_turnos_dia` | fecha, centro | turnos, cancelados, inasistencias |

---

## 6. Roll-up, drill-down y privacidad

- **Roll-up** (subir): Centro → Provincia → Región. **Drill-down** (bajar): clic en una barra o porción. Es la misma tabla agrupada por otra columna:

```sql
SELECT c.region, COUNT(*) FROM dw_hecho_estudio e JOIN dw_dim_centro c ON c.id_centro = e.centro_id GROUP BY c.region;
SELECT c.region, c.provincia, COUNT(*) FROM dw_hecho_estudio e JOIN dw_dim_centro c ON c.id_centro = e.centro_id GROUP BY c.region, c.provincia;
```

- **Supresión:** se ocultan las celdas con menos de 5 casos **después de agregar**, con supresión complementaria para que no se despejen restando.
- Los hechos no guardan nombres, DNI, contacto ni claves de Estudio o Paciente; la edad es un rango. Reduce el riesgo de cruce, no lo elimina.
- El Director/a no accede a informes, datos crudos, familiogramas ni variantes por Estudio.

---

## 7. Preguntas típicas

| Pregunta | Respuesta corta |
|---|---|
| ¿Estrella o copo de nieve? | Estrella: las jerarquías están dentro de la dimensión |
| ¿Es una sola estrella? | No, una constelación: 18 hechos comparten dimensiones conformadas |
| ¿Qué es una dimensión degenerada? | Un atributo que usa un solo hecho y queda como columna suya |
| ¿Para qué los puentes? | Relaciones muchos a muchos sin duplicar el hecho |
| ¿Carga incremental o completa? | Completa y atómica |
| ¿Hay SCD? | No: foto actual en cada carga |
| ¿Por qué no promediar medianas? | No son aditivas; se recalculan desde el hecho |
| ¿Cómo lo verifico? | `manage.py actualizar_almacen` y `test almacen metricas --settings=config.test_settings` |
