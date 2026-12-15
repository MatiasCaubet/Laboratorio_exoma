# Informe del tablero de la Dirección y del almacén de datos

**Fecha:** 2026-12-12 · **Alcance:** app `almacen` (almacén de datos), app `metricas` (API del tablero) y pantalla `frontend/src/pages/director/Tablero.tsx`. Criterio técnico derivado (no es decisión del PO); reglas de dominio en `sistema/DECISIONES.md`, D-41.

Este informe responde a la crítica del profesor: (1) el warehouse debe estar explicado y cada tabla y campo justificados, y (2) roll-up y drill-down deben estar en todas las visualizaciones.

## 1. Arquitectura en una mirada

```text
Base operativa (core)  ──ETL (almacen/etl.py, carga completa)──▶  dw_*  (esquema estrella)
                                                                    │  almacen/consultas.py (agrega, no escribe)
                                                                    ▼
                              metricas/ (API de solo lectura + supresión de valores chicos)
                                                                    ▼
                                   SPA: pages/director/Tablero.tsx (charts de shadcn)
```

- El tablero **nunca lee la base operativa**: solo las tablas `dw_*`. Nada del core escribe en ellas.
- La carga es **completa y atómica**: el ETL reemplaza todas las tablas `dw_*` en una transacción y deja constancia en `dw_carga`. Se dispara con el comando `actualizar_almacen`, con el botón «Actualizar datos» del tablero o en el primer uso. La pantalla muestra «Datos al …».
- Las tablas pueden vivir en la misma base o en otra (`ALMACEN_DATABASE_URL`, `almacen/router.py`).

## 2. Dónde verlo

### En el backend (archivos)

| Qué                                                                                                                                    | Dónde                                                                                                                                     |
| -------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Modelo físico del almacén (tablas y campos)                                                                                            | `app/almacen/models.py` y migraciones `app/almacen/migrations/` (`0002_jerarquias_rollup` es la de jerarquías)                            |
| Clasificaciones de referencia de las jerarquías (regiones INDEC, grupos bioquímicos, fases del circuito, rangos etarios, ACMG, cuotas) | `app/almacen/jerarquias.py`                                                                                                               |
| ETL (de la base operativa a `dw_*`)                                                                                                    | `app/almacen/etl.py` y `app/almacen/extraccion.py`                                                                                        |
| Consultas de tiempo (día → semana → mes → trimestre → semestre → año → todo el período)                                                | `app/almacen/consultas.py`                                                                                                                |
| Motor de jerarquías de categorías (niveles, selección, filtros del clic)                                                               | `app/metricas/jerarquias.py`                                                                                                              |
| Gráficos (qué jerarquías admite cada uno)                                                                                              | `app/metricas/pestanas.py` (`GRAFICOS`)                                                                                                   |
| Indicadores/tarjetas (desglose por jerarquía)                                                                                          | `app/metricas/desglose.py` (`DESGLOSES`) y `app/metricas/tarjetas.py` (tarjetas propias)                                                  |
| Privacidad (supresión de menos de 5 casos)                                                                                             | `app/metricas/privacidad.py`                                                                                                              |
| Endpoints                                                                                                                              | `app/metricas/controller.py`; schemas en `app/metricas/schemas.py`                                                                        |
| Tests                                                                                                                                  | `app/metricas/tests.py` (incluye los del ETL del almacén), `tests_jerarquias.py`, `tests_privacidad_jerarquias.py` y `tests_contratos.py` |

### En la API (Swagger en `/api/docs`, rol Director/a)

| Endpoint                                                                                            | Para qué                                                                                    |
| --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| `GET /api/metricas/pestanas/{pestana}`                                                              | Una pestaña completa (indicadores y gráficos)                                               |
| `GET /api/metricas/graficos/{clave}?jerarquia=&nivel_cat=&filtro=nivel:valor&tiempo=&desde=&hasta=` | Un gráfico navegado (subir, bajar, clic en un miembro, período acotado). **No guarda nada** |
| `PUT /api/metricas/graficos/{clave}/nivel`                                                          | Guarda el nivel elegido de un gráfico (preferencia del Director/a)                          |
| `GET /api/metricas/indicadores/{clave}/desglose?jerarquia=&nivel_cat=&filtro=`                      | Roll-up y drill-down de un indicador (tarjeta)                                              |
| `GET /api/metricas/tarjetas/{id}` y `.../desglose`                                                  | Lo mismo para las tarjetas propias                                                          |
| `POST /api/metricas/almacen/actualizar`                                                             | Recarga el almacén                                                                          |

### En la pantalla

Inicio de sesión como Director/a → «Tablero de métricas». En los gráficos con categorías: botones **▲ Agrupar más** y **▼ Ver más detalle**, miga de pan (Todos › Región: Pampeana › Por provincia), selector «Ver por» cuando hay varias jerarquías, y clic en una barra, porción o serie para bajar dentro de ella. En los de tiempo: «Agrupar por» y clic en un período. En las tarjetas: «Ver el detalle». Sin navegación: los tres gráficos no medibles y las tarjetas propias filtradas por patología (D-41); los gráficos solo de tiempo no tienen ▲ ▼.

### En la base de datos

Las tablas se llaman `dw_*` (32 tablas: 9 dimensiones y puentes, 18 hechos, 4 agregados diarios y `dw_carga`).

```bash
cd sistema/app
poetry run python manage.py actualizar_almacen          # carga o recarga
poetry run python manage.py dbshell                     # SQLite local: db.sqlite3
```

```sql
.tables dw_%
-- (en PostgreSQL: \dt dw_*)
SELECT * FROM dw_carga ORDER BY id DESC LIMIT 1;           -- última carga

-- Roll-up de geografía: por región → por provincia (mismo hecho, otra columna de la dimensión)
SELECT c.region, COUNT(*) FROM dw_hecho_estudio e JOIN dw_dim_centro c ON c.id_centro = e.centro_id GROUP BY c.region;
SELECT c.region, c.provincia, COUNT(*) FROM dw_hecho_estudio e JOIN dw_dim_centro c ON c.id_centro = e.centro_id GROUP BY c.region, c.provincia;
```

(Los nombres exactos de columnas están en el diccionario de la sección 4 o con `.schema dw_dim_centro`.)

## 3. Diseño del almacén y su justificación

Criterio de diseño: **esquema estrella de Kimball**.

| Decisión                                                                                                                                                                                            | Por qué                                                                                                                                                                                                                  |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Grano declarado** en cada hecho (una fila por Estudio, por Pago, por Turno, por Muestra, por Lote…)                                                                                               | Evita contar dos veces y permite sumar sin ambigüedad. El grano está en el docstring de cada modelo                                                                                                                      |
| **Jerarquías desnormalizadas en la dimensión** (estrella, no copo de nieve)                                                                                                                         | Subir de nivel es un `GROUP BY` sobre otra columna de la misma tabla, sin joins extra. Los niveles superiores cambian poco y ocupan poco                                                                                 |
| **Dimensiones conformadas** (fecha, patología, centro, personal, edad, rol) compartidas por varios hechos                                                                                           | Los hechos que comparten una dimensión se pueden comparar por las mismas categorías                                                                                                                                      |
| **Tabla propia** para lo que comparten varios hechos; excepción: `dw_dim_estado`, que la usa un solo hecho y conserva su tabla. El resto queda como columna del hecho, aunque tenga niveles u orden | Evita tablas de una sola columna. Medio de pago → vía y cuotas → plazo → modalidad viven en `dw_hecho_pago`                                                                                                              |
| **Puentes** para N:M (Estudio ↔ Patología, Médico ↔ Especialidad)                                                                                                                                   | El de patologías permite contar un Estudio en cada una sin duplicar el hecho. El de especialidades conserva el dato, pero **hoy ningún gráfico lo consulta**: el nivel «Especialidad» usa la primera en orden alfabético |
| **Medidas aditivas y no aditivas diferenciadas**                                                                                                                                                    | Conteos e importes se suman en cualquier nivel. Medianas, p90 y porcentajes **no**: se recalculan desde el hecho en cada nivel, nunca se promedian los niveles de abajo                                                  |
| **Agregados diarios** (`dw_agg_*`) solo para series de tiempo de conteos e importes                                                                                                                 | Rapidez; cualquier nivel superior de tiempo se obtiene sumando sobre `dw_dim_fecha`                                                                                                                                      |
| **Carga completa en una transacción**                                                                                                                                                               | Es simple, idempotente y no deja el almacén a medias; el volumen del laboratorio lo permite                                                                                                                              |
| **Sin datos identificatorios de Pacientes**                                                                                                                                                         | Los hechos no guardan la clave del Estudio ni del Paciente y la edad es un **rango**. Las dimensiones de personal, centro y patología sí usan la clave del sistema. Reduce el riesgo de cruce, no lo elimina             |
| **Supresión de menos de 5 casos después de agregar**                                                                                                                                                | Un nivel más fino expone más celdas chicas; se oculta lo que identificaría a alguien (`metricas/privacidad.py`)                                                                                                          |

### Clasificaciones de referencia (criterio técnico, no del PO)

Las define `almacen/jerarquias.py` y se pueden cambiar en un solo lugar:

- **Región:** regiones del INDEC (CABA se asigna a «Gran Buenos Aires»; la provincia de Buenos Aires, a «Pampeana»; una provincia desconocida queda «Sin clasificar»).
- **Patología → grupo → familia:** Fabry, Gaucher y ASMD → esfingolipidosis; Pompe → glucogenosis; Mucopolisacaridosis I → mucopolisacaridosis; todas → enfermedades de depósito lisosomal.
- **Estado → etapa → fase:** las fases siguen el vocabulario de calidad de laboratorio (preanalítica, analítica y postanalítica). No redefine los estados del dominio (N-01).
- **Rango etario:** menor de 4 meses (corte de Pompe urgente), 4 meses a 1 año, 2 a 11, 12 a 17 (pediátrico); 18 a 39, 40 a 64, 65 o más (adulto). Edad a la fecha de alta del Estudio.
- **Cuotas:** contado; financiado corto (hasta 3 cuotas); financiado largo (6 o más).
- **Variantes:** agrupadas según ACMG (patogénicas y probablemente patogénicas, de significado incierto, benignas, sin clasificación).
- **Pacientes por provincia:** el core no guarda el domicilio, así que se usa el centro de extracción del primer turno, y así se rotula en pantalla.

## 4. Diccionario de tablas y campos

Generado desde `almacen/models.py` (32 tablas, 211 campos). La misma información, navegable, está en `almacen_explicado.html`.

### `dw_dim_fecha` — DimFecha

Un día. Clave «aaaammdd». Cubre desde el primer dato del core hasta 180 días después de hoy.

| Campo             | Tipo         | Nulo | Clave | Qué contiene                                                                           | Por qué está                                                                          |
| ----------------- | ------------ | ---- | ----- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `id_fecha`        | entero       | no   | PK    | El día escrito como número aaaammdd (20261212). Es la clave que usan todos los hechos. | Clave legible y ordenable: se compara por rango sin unir con la dimensión.            |
| `fecha`           | fecha        | no   |       | La fecha calendario.                                                                   | Permite filtrar el período y es el nivel «día».                                       |
| `anio`            | entero corto | no   |       | Año.                                                                                   | Niveles de la jerarquía de tiempo, ya calculados para agrupar sin funciones de fecha. |
| `semestre`        | entero corto | no   |       | 1 o 2.                                                                                 | Niveles de la jerarquía de tiempo, ya calculados para agrupar sin funciones de fecha. |
| `trimestre`       | entero corto | no   |       | 1 a 4.                                                                                 | Niveles de la jerarquía de tiempo, ya calculados para agrupar sin funciones de fecha. |
| `mes`             | entero corto | no   |       | 1 a 12.                                                                                | Niveles de la jerarquía de tiempo, ya calculados para agrupar sin funciones de fecha. |
| `clave_semestre`  | texto (8)    | no   |       | Año y semestre («2026-S2»). Agrupa sin mezclar años y ordena como texto.               | Evita sumar el mismo mes o trimestre de años distintos.                               |
| `clave_trimestre` | texto (8)    | no   |       | Año y trimestre («2026-T4»).                                                           | Evita sumar el mismo mes o trimestre de años distintos.                               |
| `clave_mes`       | texto (8)    | no   |       | Año y mes («2026-12»).                                                                 | Evita sumar el mismo mes o trimestre de años distintos.                               |
| `semana_inicio`   | fecha        | no   |       | Lunes de la semana a la que pertenece el día.                                          | La semana no es una parte exacta del mes; se identifica por su lunes.                 |
| `dia_semana`      | entero corto | no   |       | 0 (lunes) a 6 (domingo).                                                               | Permite analizar la demanda por día de la semana.                                     |
| `es_habil`        | sí / no      | no   |       | Verdadero de lunes a viernes sin feriado; define la capacidad de la agenda.            | Los turnos solo existen en días hábiles: sin esto la ocupación se calcularía mal.     |
| `es_feriado`      | sí / no      | no   |       | Verdadero si es feriado según el calendario oficial.                                   | Hoy ningún gráfico lo usa. Deja explícito por qué un día de semana no es hábil.       |

### `dw_dim_patologia` — DimPatologia

Patología → grupo bioquímico → familia (clasificación de referencia, almacen/jerarquias.py).

| Campo          | Tipo        | Nulo | Clave | Qué contiene                                                            | Por qué está                                                                             |
| -------------- | ----------- | ---- | ----- | ----------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `id_patologia` | entero      | no   | PK    | Identificador de la patología.                                          | La del catálogo: con carga completa no hace falta generar otra clave.                    |
| `nombre`       | texto (255) | no   |       | Nombre de la patología (nivel más detallado).                           | Etiqueta del nivel más detallado.                                                        |
| `grupo`        | texto (100) | no   |       | Grupo bioquímico: esfingolipidosis, glucogenosis o mucopolisacaridosis. | Primer roll-up con sentido clínico: enfermedades con el mismo mecanismo bioquímico.      |
| `familia`      | texto (100) | no   |       | Familia: enfermedades de depósito lisosomal (nivel más agregado).       | Nivel superior común a las patologías del laboratorio; permite compararlas como un todo. |

### `dw_dim_centro` — DimCentro

Un centro de extracción. Centro → provincia → región.

| Campo       | Tipo        | Nulo | Clave | Qué contiene                            | Por qué está                                                                 |
| ----------- | ----------- | ---- | ----- | --------------------------------------- | ---------------------------------------------------------------------------- |
| `id_centro` | entero      | no   | PK    | Identificador del centro de extracción. | La del centro en el sistema.                                                 |
| `nombre`    | texto (255) | no   |       | Nombre corto del centro, sin dirección. | Etiqueta del nivel más detallado.                                            |
| `provincia` | texto (150) | no   |       | Provincia del centro.                   | La logística se organiza por provincia (una orden diaria por transportista). |
| `region`    | texto (60)  | no   |       | Región INDEC de esa provincia.          | Agrupación estándar del INDEC para ver el país en pocas categorías.          |

### `dw_dim_personal` — DimPersonal

Personal del laboratorio con rol operativo (no Pacientes). especialidad es la primera por orden alfabético; todas están en PuenteMedicoEspecialidad.

| Campo           | Tipo          | Nulo | Clave               | Qué contiene                                                                               | Por qué está                                                                          |
| --------------- | ------------- | ---- | ------------------- | ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------- |
| `id_personal`   | entero        | no   | PK                  | Identificador de la persona del laboratorio (médico, transportista, bioinformático…).      | La del usuario en el sistema.                                                         |
| `nombre`        | texto (310)   | no   |                     | «Apellido, Nombre». Solo personal, nunca Pacientes.                                        | Los rankings necesitan mostrar quién es; solo personal, nunca pacientes.              |
| `rol`           | texto (100)   | no   |                     | Rol en el sistema.                                                                         | Distingue médicos, transportistas y bioinformáticos dentro de una misma dimensión.    |
| `especialidad`  | texto (150)   | no   |                     | De las especialidades del médico, la primera por orden alfabético; vacía para otros roles. | Nivel superior del médico. Una sola por persona para que los totales no se dupliquen. |
| `provincia`     | texto (150)   | no   |                     | Solo transportistas: la provincia que cubren.                                              | Roll-up geográfico del transportista según la provincia que cubre.                    |
| `region`        | texto (60)    | no   |                     | Solo transportistas: región de esa provincia.                                              | Roll-up geográfico del transportista según la provincia que cubre.                    |
| `fecha_alta_id` | clave foránea | no   | FK → `dw_dim_fecha` | Día en que se creó su cuenta.                                                              | Permite contar altas de médicos en el período.                                        |

### `dw_puente_medico_especialidad` — PuenteMedicoEspecialidad

Una fila por cada especialidad de un médico (relación N a N).

| Campo          | Tipo          | Nulo | Clave                  | Qué contiene                                                                              | Por qué está                                                                                                                                               |
| -------------- | ------------- | ---- | ---------------------- | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`           | autonumérico  | no   | PK                     | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                                                                                                     |
| `personal_id`  | clave foránea | no   | FK → `dw_dim_personal` | El médico.                                                                                | Hoy ningún gráfico lo usa. Conserva todas las especialidades de un médico para no perder el dato; los gráficos agrupan por la primera en orden alfabético. |
| `especialidad` | texto (150)   | no   |                        | Una de sus especialidades (una fila por cada una).                                        | Hoy ningún gráfico lo usa. Conserva todas las especialidades de un médico para no perder el dato; los gráficos agrupan por la primera en orden alfabético. |

### `dw_dim_estado` — DimEstado

Estado del Estudio (valores exactos de EstadoEstudio, N-01) → etapa del circuito → fase del laboratorio.

| Campo    | Tipo         | Nulo | Clave | Qué contiene                                                                           | Por qué está                                                               |
| -------- | ------------ | ---- | ----- | -------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `estado` | texto (100)  | no   | PK    | Estado del estudio, con el nombre exacto del sistema.                                  | El nombre del estado es su propia clave: es único y estable en el dominio. |
| `etapa`  | texto (50)   | no   |       | Etapa del circuito que agrupa estados (administración y pago, extracción, logística…). | Roll-up por tramo del circuito: dice en qué área está detenido el estudio. |
| `fase`   | texto (30)   | no   |       | Fase de laboratorio: preanalítica, analítica o postanalítica.                          | Nivel superior con el vocabulario de calidad de laboratorio.               |
| `orden`  | entero corto | no   |       | Posición en el circuito, para ordenar los gráficos.                                    | Los estados tienen secuencia; el orden alfabético la rompería.             |

### `dw_dim_edad` — DimEdad

Rango etario → grupo (pediátrico / adulto). La edad se calcula al cargar y nunca se guarda la fecha de nacimiento: solo el rango, para no agregar un dato identificatorio.

| Campo   | Tipo         | Nulo | Clave | Qué contiene                                  | Por qué está                                                                                                       |
| ------- | ------------ | ---- | ----- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `rango` | texto (40)   | no   | PK    | Rango etario («Menor de 4 meses», «2 a 11»…). | Se guarda el rango en lugar de la fecha de nacimiento, por privacidad. El corte de 4 meses es el de Pompe urgente. |
| `grupo` | texto (20)   | no   |       | Pediátrico o adulto.                          | Roll-up pediátrico / adulto.                                                                                       |
| `orden` | entero corto | no   |       | Orden de menor a mayor edad.                  | Para mostrar los rangos de menor a mayor.                                                                          |

### `dw_dim_rol` — DimRol

Rol del usuario → tipo (Pacientes, Médicos tratantes, Personal del laboratorio).

| Campo  | Tipo        | Nulo | Clave | Qué contiene                                             | Por qué está                                               |
| ------ | ----------- | ---- | ----- | -------------------------------------------------------- | ---------------------------------------------------------- |
| `rol`  | texto (100) | no   | PK    | Nombre del rol.                                          | Comparten la dimensión los hechos de avisos y de usuarios. |
| `tipo` | texto (40)  | no   |       | Pacientes, médicos tratantes o personal del laboratorio. | Roll-up: pacientes, médicos o personal del laboratorio.    |

### `dw_hecho_estudio` — HechoEstudio

Grano: un Estudio (snapshot acumulativo). Cada hito tiene su fecha; las duraciones ya vienen calculadas.

| Campo                     | Tipo          | Nulo | Clave                  | Qué contiene                                                                              | Por qué está                                                                                                      |
| ------------------------- | ------------- | ---- | ---------------------- | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `id`                      | autonumérico  | no   | PK                     | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                                                            |
| `fecha_alta_id`           | clave foránea | no   | FK → `dw_dim_fecha`    | Día en que se solicitó el estudio.                                                        | Fecha por la que se cuentan los estudios solicitados y se miran en el tiempo.                                     |
| `fecha_presupuesto_id`    | clave foránea | sí   | FK → `dw_dim_fecha`    | Día del primer presupuesto emitido.                                                       | Hoy ningún gráfico lo usa. Hito del circuito: el grano es acumulativo (una fila que junta los hitos del estudio). |
| `fecha_primer_turno_id`   | clave foránea | sí   | FK → `dw_dim_fecha`    | Día en que se reservó el primer turno no cancelado.                                       | Hoy ningún gráfico lo usa. Hito del circuito: el grano es acumulativo (una fila que junta los hitos del estudio). |
| `fecha_muestra_id`        | clave foránea | sí   | FK → `dw_dim_fecha`    | Día de la primera muestra.                                                                | Hoy ningún gráfico lo usa. Hito del circuito: el grano es acumulativo (una fila que junta los hitos del estudio). |
| `fecha_envio_facility_id` | clave foránea | sí   | FK → `dw_dim_fecha`    | Día en que salió hacia la Facility de secuenciación.                                      | Hoy ningún gráfico lo usa. Hito del circuito: el grano es acumulativo (una fila que junta los hitos del estudio). |
| `fecha_datos_crudos_id`   | clave foránea | sí   | FK → `dw_dim_fecha`    | Día en que llegaron los datos crudos.                                                     | Marca cuándo quedó disponible para bioinformática.                                                                |
| `fecha_toma_id`           | clave foránea | sí   | FK → `dw_dim_fecha`    | Día en que un bioinformático tomó el estudio.                                             | Hoy ningún gráfico lo usa. Marca cuándo dejó de estar sin tomar; la demora ya está en las columnas de días.       |
| `fecha_informe_id`        | clave foránea | sí   | FK → `dw_dim_fecha`    | Día en que se publicó el informe.                                                         | Cuenta los estudios informados en el período.                                                                     |
| `estado_id`               | clave foránea | no   | FK → `dw_dim_estado`   | Estado actual, a la fecha de la carga.                                                    | Muestra dónde está cada estudio y en qué fase se acumulan.                                                        |
| `medico_id`               | clave foránea | sí   | FK → `dw_dim_personal` | Médico tratante que lo solicitó.                                                          | Actividad por médico y especialidad.                                                                              |
| `bioinformatico_id`       | clave foránea | sí   | FK → `dw_dim_personal` | Bioinformático que lo tomó, si alguno.                                                    | Carga de trabajo por bioinformático.                                                                              |
| `centro_id`               | clave foránea | sí   | FK → `dw_dim_centro`   | Centro de su último turno no cancelado.                                                   | Roll-up geográfico del estudio.                                                                                   |
| `edad_id`                 | clave foránea | no   | FK → `dw_dim_edad`     | Rango etario del paciente a la fecha de alta del estudio.                                 | Análisis por grupo etario sin guardar la fecha de nacimiento.                                                     |
| `resultado`               | texto (20)    | no   |                        | Positivo, negativo o vacío si todavía no hay.                                             | Base de la tasa de resultado positivo.                                                                            |
| `modalidad`               | texto (50)    | no   |                        | Modalidad económica (particular u obra social).                                           | Hoy ningún gráfico lo usa. Separaría particular de obra social.                                                   |
| `tipo_sospecha`           | texto (50)    | no   |                        | Sospecha clínica o familiar.                                                              | Hoy ningún gráfico lo usa. Los gráficos de sospecha leen dw_hecho_paciente.                                       |
| `pompe_urgente_alta`      | sí / no       | no   |                        | Era Pompe urgente (menor de 4 meses) al solicitarlo.                                      | Cuántos casos urgentes entraron (regla de menores de 4 meses).                                                    |
| `pompe_urgente_hoy`       | sí / no       | no   |                        | Sigue siendo Pompe urgente a la fecha de la carga y no está informado.                    | Cuántos urgentes siguen pendientes. Se guarda aparte porque la edad cambia.                                       |
| `dias_alta_turno`         | decimal       | sí   |                        | Días entre la solicitud y la reserva del primer turno.                                    | Hoy ningún gráfico lo usa. Demora precalculada; el tablero mide este tramo desde dw_hecho_tramo.                  |
| `dias_alta_informe`       | decimal       | sí   |                        | Días entre la solicitud y el informe (espera total del paciente).                         | La espera total del paciente, precalculada para no restar fechas en cada consulta.                                |
| `dias_envio_datos`        | decimal       | sí   |                        | Días entre el envío a la Facility y los datos crudos.                                     | Hoy ningún gráfico lo usa. Demora precalculada; el tablero la mide desde dw_hecho_tramo.                          |
| `dias_datos_toma`         | decimal       | sí   |                        | Días entre los datos crudos y la toma por un bioinformático.                              | Hoy ningún gráfico lo usa. Demora precalculada; el tablero la mide desde dw_hecho_tramo.                          |
| `dias_toma_informe`       | decimal       | sí   |                        | Días entre la toma y el informe.                                                          | Tiempo de análisis del bioinformático.                                                                            |
| `dias_en_estado`          | decimal       | sí   |                        | Días que lleva en el estado actual (vacío si está informado).                             | Detecta estudios estancados.                                                                                      |
| `retornos_a_pago`         | entero corto  | no   |                        | Veces que volvió a «Por pagar» después de tener turno.                                    | Hoy ningún gráfico lo usa. Los hitos guardan la primera vez; este contador evita perder que hubo una vuelta.      |
| `remuestreos`             | entero corto  | no   |                        | Muestras tomadas además de la primera.                                                    | Hoy ningún gráfico lo usa. Registra las extracciones repetidas, que una sola fecha de muestra no muestra.         |
| `accion`                  | texto (120)   | no   |                        | Qué falta para que avance. Se deduce al cargar; no es un estado.                          | Convierte el estado en una tarea pendiente.                                                                       |
| `responsable`             | texto (120)   | no   |                        | Quién tiene que hacer esa acción.                                                         | Roll-up de la acción: quién debe destrabarla.                                                                     |

### `dw_puente_estudio_patologia` — PuenteEstudioPatologia

Patologías investigadas por cada Estudio (un Estudio con varias cuenta en cada una).

| Campo          | Tipo          | Nulo | Clave                   | Qué contiene                                                                              | Por qué está                                                  |
| -------------- | ------------- | ---- | ----------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| `id`           | autonumérico  | no   | PK                      | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.        |
| `estudio_id`   | clave foránea | no   | FK → `dw_hecho_estudio` | El estudio.                                                                               | Un estudio investiga varias patologías.                       |
| `patologia_id` | clave foránea | no   | FK → `dw_dim_patologia` | Una de las patologías investigadas (una fila por cada una).                               | Permite agrupar estudios por patología sin duplicar el hecho. |

### `dw_hecho_tramo` — HechoTramo

Grano: un tramo terminado del circuito para un Estudio, Muestra o lote (§3.1.2 de la propuesta).

| Campo          | Tipo          | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                                                  |
| -------------- | ------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `id`           | autonumérico  | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                        |
| `tramo`        | texto (80)    | no   |                     | Nombre del tramo («Datos crudos → Toma»).                                                 | Un hecho por tramo permite comparar demoras entre etapas con la misma medida. |
| `orden`        | entero corto  | no   |                     | Posición del tramo en el circuito.                                                        | Muestra los tramos en la secuencia del circuito.                              |
| `fase`         | texto (30)    | no   |                     | Fase de laboratorio en la que termina.                                                    | Roll-up de los tramos.                                                        |
| `fecha_fin_id` | clave foránea | no   | FK → `dw_dim_fecha` | Día en que terminó el tramo.                                                              | La demora se atribuye al período en que el tramo terminó.                     |
| `dias`         | decimal       | no   |                     | Duración en días.                                                                         | La medida; no es aditiva, se resume con la mediana.                           |

### `dw_hecho_paciente` — HechoPaciente

Grano: un Paciente dado de alta (sin datos identificatorios).

| Campo            | Tipo          | Nulo | Clave                  | Qué contiene                                                                              | Por qué está                                               |
| ---------------- | ------------- | ---- | ---------------------- | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| `id`             | autonumérico  | no   | PK                     | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.     |
| `fecha_alta_id`  | clave foránea | no   | FK → `dw_dim_fecha`    | Día del alta del paciente.                                                                | Pacientes nuevos por período.                              |
| `medico_alta_id` | clave foránea | sí   | FK → `dw_dim_personal` | Médico que lo dio de alta.                                                                | Pacientes nuevos por médico.                               |
| `edad_id`        | clave foránea | no   | FK → `dw_dim_edad`     | Rango etario a la fecha del alta.                                                         | Pacientes por grupo etario.                                |
| `centro_id`      | clave foránea | sí   | FK → `dw_dim_centro`   | Centro de su primer turno. El sistema no guarda el domicilio.                             | Aproxima la procedencia, ya que no se guarda el domicilio. |
| `tipo_sospecha`  | texto (50)    | no   |                        | Sospecha clínica o familiar.                                                              | Perfil de ingreso de los pacientes.                        |

### `dw_hecho_presuntivo` — HechoPresuntivo

Grano: un diagnóstico presuntivo registrado en el alta de un Paciente. Sin clave del Paciente: solo cuenta por fecha de alta y Patología (no se reconstruye qué Paciente tuvo qué sospecha).

| Campo           | Tipo          | Nulo | Clave                   | Qué contiene                                                                              | Por qué está                                                                       |
| --------------- | ------------- | ---- | ----------------------- | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `id`            | autonumérico  | no   | PK                      | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                             |
| `fecha_alta_id` | clave foránea | no   | FK → `dw_dim_fecha`     | Día del alta en que se registró la sospecha.                                              | Evolución de las sospechas.                                                        |
| `patologia_id`  | clave foránea | no   | FK → `dw_dim_patologia` | Patología sospechada.                                                                     | Compara lo sospechado con lo investigado. Sin paciente, para no reconstruir quién. |

### `dw_hecho_sintoma` — HechoSintoma

Grano: un Síntoma registrado en el alta de un Paciente. Sin clave del Paciente (zona 25, P-43).

| Campo           | Tipo          | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                                           |
| --------------- | ------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `id`            | autonumérico  | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                 |
| `fecha_alta_id` | clave foránea | no   | FK → `dw_dim_fecha` | Día del alta en que se registró el síntoma.                                               | Permite filtrar por período.                                           |
| `sintoma`       | texto (255)   | no   |                     | Término preferido de SNOMED.                                                              | Cuáles se registran más. Sin paciente, por privacidad.                 |
| `tipo_catalogo` | texto (40)    | no   |                     | Cardinal de alguna patología, solo secundario o fuera del catálogo.                       | Muestra cuánto de lo registrado está cubierto por el catálogo clínico. |

### `dw_hecho_presupuesto` — HechoPresupuesto

Grano: un Presupuesto emitido. en_pipeline: sin Pago vigente (corte D-28/D-16) y fuera de la vía obra social.

| Campo                     | Tipo           | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                                         |
| ------------------------- | -------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `id`                      | autonumérico   | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.               |
| `fecha_id`                | clave foránea  | no   | FK → `dw_dim_fecha` | Día de emisión.                                                                           | Presupuestos emitidos en el período.                                 |
| `importe`                 | decimal exacto | no   |                     | Importe en USD.                                                                           | Base del ingreso potencial.                                          |
| `habilitado`              | sí / no        | no   |                     | Si ya fue pagado o autorizado.                                                            | Numerador de la conversión de presupuestos.                          |
| `dias_hasta_habilitacion` | decimal        | sí   |                     | Días entre la emisión y el pago o la autorización.                                        | Hoy ningún gráfico lo usa. Mide cuánto tarda en habilitarse el pago. |
| `en_pipeline`             | sí / no        | no   |                     | Ingreso todavía posible: sin pago vigente y sin vía obra social.                          | Separa lo que todavía se puede cobrar.                               |

### `dw_hecho_pago` — HechoPago

Grano: un Pago. importe_neto en USD (el particular con cupón se descuenta; Mercado Pago ya es neto).

| Campo             | Tipo           | Nulo | Clave                  | Qué contiene                                                                              | Por qué está                                                                       |
| ----------------- | -------------- | ---- | ---------------------- | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `id`              | autonumérico   | no   | PK                     | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                             |
| `fecha_id`        | clave foránea  | no   | FK → `dw_dim_fecha`    | Día del pago.                                                                             | Recaudación en el tiempo.                                                          |
| `medico_id`       | clave foránea  | sí   | FK → `dw_dim_personal` | Médico del estudio pagado.                                                                | Recaudación por médico y especialidad.                                             |
| `medio`           | texto (50)     | no   |                        | Mercado Pago, tarjeta o pago directo.                                                     | Nivel detallado de la forma de pago.                                               |
| `via`             | texto (30)     | no   |                        | Vía de cobro (nivel superior del medio).                                                  | Roll-up del medio.                                                                 |
| `importe_neto`    | decimal exacto | no   |                        | USD netos de cupones.                                                                     | Lo que efectivamente entra; aditivo en cualquier nivel.                            |
| `cuotas`          | entero corto   | no   |                        | Cantidad de cuotas.                                                                       | Hoy ningún gráfico lo usa. Número exacto de cuotas; los gráficos usan la etiqueta. |
| `cuotas_etiqueta` | texto (20)     | no   |                        | Texto de las cuotas («3 cuotas»).                                                         | Niveles de la jerarquía de cuotas, guardados en el hecho porque solo lo usa él.    |
| `plazo`           | texto (60)     | no   |                        | Contado, financiado corto o financiado largo.                                             | Niveles de la jerarquía de cuotas, guardados en el hecho porque solo lo usa él.    |
| `modalidad`       | texto (20)     | no   |                        | Contado o financiado.                                                                     | Niveles de la jerarquía de cuotas, guardados en el hecho porque solo lo usa él.    |
| `con_cupon`       | sí / no        | no   |                        | Si se aplicó un cupón.                                                                    | Hoy ningún gráfico lo usa. Permitiría comparar pagos con y sin descuento.          |

### `dw_hecho_autorizacion` — HechoAutorizacion

Grano: una decisión de obra social. es_ultima: la última decisión del Estudio.

| Campo       | Tipo          | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                             |
| ----------- | ------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| `id`        | autonumérico  | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.   |
| `fecha_id`  | clave foránea | no   | FK → `dw_dim_fecha` | Día de la decisión de la obra social.                                                     | Decisiones en el período.                                |
| `resultado` | texto (20)    | no   |                     | Autorizada o rechazada.                                                                   | Base de la tasa de autorización.                         |
| `es_ultima` | sí / no       | no   |                     | Si es la última decisión de ese estudio (la que vale).                                    | Evita contar dos veces un estudio con varias decisiones. |

### `dw_hecho_turno` — HechoTurno

Grano: un Turno de extracción.

| Campo              | Tipo          | Nulo | Clave                | Qué contiene                                                                              | Por qué está                                                                  |
| ------------------ | ------------- | ---- | -------------------- | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `id`               | autonumérico  | no   | PK                   | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                        |
| `fecha_id`         | clave foránea | no   | FK → `dw_dim_fecha`  | Día del turno.                                                                            | Ocupación y ausentismo por día del turno.                                     |
| `fecha_reserva_id` | clave foránea | no   | FK → `dw_dim_fecha`  | Día en que se reservó.                                                                    | Hoy ningún gráfico lo usa. Permitiría ver la demanda según cuándo se reserva. |
| `centro_id`        | clave foránea | no   | FK → `dw_dim_centro` | Centro del turno.                                                                         | Ocupación por centro, provincia y región.                                     |
| `hora`             | entero corto  | no   |                      | Hora (9 a 17).                                                                            | Demanda por hora.                                                             |
| `franja`           | texto (30)    | no   |                      | Mañana o tarde.                                                                           | Roll-up de la hora.                                                           |
| `cancelado`        | sí / no       | no   |                      | Si fue cancelado.                                                                         | Los cancelados no ocupan agenda.                                              |
| `inasistencia`     | sí / no       | no   |                      | Si el paciente no asistió.                                                                | Numerador del ausentismo.                                                     |
| `dias_espera`      | decimal       | sí   |                      | Días entre la reserva y el turno.                                                         | Hoy ningún gráfico lo usa. Mide la espera entre la reserva y el turno.        |

### `dw_hecho_muestra` — HechoMuestra

Grano: una Muestra.

| Campo                 | Tipo           | Nulo | Clave                  | Qué contiene                                                                              | Por qué está                                                                             |
| --------------------- | -------------- | ---- | ---------------------- | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `id`                  | autonumérico   | no   | PK                     | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                                   |
| `fecha_toma_id`       | clave foránea  | no   | FK → `dw_dim_fecha`    | Día de la extracción.                                                                     | Muestras por período.                                                                    |
| `fecha_llegada_id`    | clave foránea  | sí   | FK → `dw_dim_fecha`    | Día de llegada al laboratorio central.                                                    | Filtra el período del traslado y da el ritmo de llegadas que usa la proyección de lotes. |
| `centro_id`           | clave foránea  | no   | FK → `dw_dim_centro`   | Centro donde se tomó.                                                                     | Muestras por lugar.                                                                      |
| `transportista_id`    | clave foránea  | sí   | FK → `dw_dim_personal` | Quién la trasladó.                                                                        | Traslado por transportista.                                                              |
| `estado_logistico`    | texto (100)    | no   |                        | Estado logístico actual.                                                                  | Dónde está cada muestra.                                                                 |
| `ubicacion`           | texto (60)     | no   |                        | Dónde está físicamente (nivel superior del estado).                                       | Roll-up del estado logístico.                                                            |
| `orden_estado`        | entero corto   | no   |                        | Orden para mostrar los estados.                                                           | Hoy ningún gráfico lo usa. Orden físico de los estados, disponible para ordenar.         |
| `volumen_ml`          | decimal exacto | sí   |                        | Mililitros extraídos.                                                                     | Hoy ningún gráfico lo usa. El tablero usa la bandera de insuficiente.                    |
| `insuficiente`        | sí / no        | sí   |                        | Menos de 2 ml (requiere remuestreo). Vacío si no se cargó el volumen.                     | Regla de los 2 ml; vacío distingue «sin medir» de «suficiente».                          |
| `dias_traslado`       | decimal        | sí   |                        | Días entre la recogida y la llegada.                                                      | Calidad de la logística.                                                                 |
| `dias_turno_recogida` | decimal        | sí   |                        | Días entre el turno y la recogida.                                                        | Hoy ningún gráfico lo usa. Mide cuánto espera la muestra en el centro.                   |

### `dw_hecho_lote` — HechoLote

Grano: un Sample set, con su etapa a la fecha de la carga.

| Campo                  | Tipo          | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                           |
| ---------------------- | ------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `id`                   | autonumérico  | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema. |
| `fecha_creacion_id`    | clave foránea | no   | FK → `dw_dim_fecha` | Día en que se abrió el lote.                                                              | Lotes en el tiempo.                                    |
| `fecha_listo_id`       | clave foránea | sí   | FK → `dw_dim_fecha` | Día en que quedó listo para enviar.                                                       | Cuándo terminó de armarse.                             |
| `cantidad`             | entero corto  | no   |                     | Muestras que contiene.                                                                    | Avance hacia las 10 muestras.                          |
| `abierto`              | sí / no       | no   |                     | Todavía se está llenando.                                                                 | Separa lo que se está llenando.                        |
| `completo`             | sí / no       | no   |                     | Llegó a 10 muestras.                                                                      | Distingue lotes completos de los enviados incompletos. |
| `etapa`                | texto (60)    | no   |                     | Etapa actual del envío.                                                                   | Dónde está detenido el envío.                          |
| `fase`                 | texto (40)    | no   |                     | Armado, autorización o despacho.                                                          | Roll-up de la etapa.                                   |
| `dias_abierto`         | decimal       | sí   |                     | Antigüedad de un lote abierto.                                                            | Antigüedad de lo que espera completarse.               |
| `conciliar_fedex`      | sí / no       | no   |                     | Se pidió el retiro y no quedó confirmado: hay que revisarlo.                              | Alerta de efectos externos sin confirmar.              |
| `conciliar_ministerio` | sí / no       | no   |                     | Se envió al Ministerio y falta registrar la autorización.                                 | Alerta de efectos externos sin confirmar.              |

### `dw_hecho_orden` — HechoOrden

Grano: una Orden del día de un Transportista.

| Campo              | Tipo          | Nulo | Clave                  | Qué contiene                                                                              | Por qué está                                                            |
| ------------------ | ------------- | ---- | ---------------------- | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `id`               | autonumérico  | no   | PK                     | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                  |
| `fecha_id`         | clave foránea | no   | FK → `dw_dim_fecha`    | Día del recorrido.                                                                        | Recorridos por día.                                                     |
| `transportista_id` | clave foránea | sí   | FK → `dw_dim_personal` | Transportista asignado.                                                                   | Avance por transportista.                                               |
| `centros`          | entero corto  | no   |                        | Centros del recorrido.                                                                    | Tamaño del recorrido.                                                   |
| `recogidas`        | entero corto  | no   |                        | Muestras recogidas ese día.                                                               | Lo hecho del recorrido.                                                 |
| `entregadas`       | entero corto  | no   |                        | De esas, las que llegaron al central.                                                     | Lo que llegó; su diferencia con las recogidas es lo que sigue en viaje. |

### `dw_hecho_variante` — HechoVariante

Grano: una Variante registrada. Sin clave del Estudio: el rol no puede reconstruir variantes por Estudio (D-26, D-41); solo cuenta por clasificación y fecha del informe.

| Campo           | Tipo          | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                                                      |
| --------------- | ------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `id`            | autonumérico  | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                            |
| `fecha_id`      | clave foránea | sí   | FK → `dw_dim_fecha` | Día del informe, si existe.                                                               | Variantes por período.                                                            |
| `clasificacion` | texto (100)   | no   |                     | Clasificación ACMG.                                                                       | Categoría estándar en genética.                                                   |
| `grupo`         | texto (40)    | no   |                     | Patogénicas, significado incierto o benignas.                                             | Roll-up ACMG. No se guarda el estudio, para no reconstruir variantes por persona. |

### `dw_hecho_aviso` — HechoAviso

Grano: un Aviso aceptado por el módulo de avisos (sin texto ni destinatario).

| Campo      | Tipo          | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                           |
| ---------- | ------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `id`       | autonumérico  | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema. |
| `fecha_id` | clave foránea | no   | FK → `dw_dim_fecha` | Día del envío.                                                                            | Avisos en el tiempo.                                   |
| `evento`   | texto (100)   | no   |                     | Qué se avisó.                                                                             | Qué se comunica.                                       |
| `proceso`  | texto (40)    | no   |                     | Proceso del circuito al que pertenece el evento.                                          | Roll-up del evento.                                    |
| `canal`    | texto (50)    | no   |                     | Canal de envío.                                                                           | Por dónde salió.                                       |
| `rol_id`   | clave foránea | no   | FK → `dw_dim_rol`   | Rol del destinatario (sin identificarlo).                                                 | A qué tipo de usuario, sin identificarlo.              |

### `dw_hecho_usuario` — HechoUsuario

Grano: una cuenta de usuario (sin identificarla): rol y actividad a la fecha de la carga.

| Campo                      | Tipo          | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                           |
| -------------------------- | ------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `id`                       | autonumérico  | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema. |
| `rol_id`                   | clave foránea | no   | FK → `dw_dim_rol`   | Rol de la cuenta.                                                                         | Cuentas por rol.                                       |
| `fecha_alta_id`            | clave foránea | no   | FK → `dw_dim_fecha` | Día de creación de la cuenta.                                                             | Altas de cuentas.                                      |
| `dias_desde_ultimo_acceso` | decimal       | sí   |                     | Días desde el último ingreso.                                                             | Actividad reciente.                                    |
| `sin_primer_acceso`        | sí / no       | no   |                     | Todavía no cambió la contraseña inicial.                                                  | Cuentas que nunca activaron su contraseña.             |

### `dw_hecho_cupon` — HechoCupon

Grano: un cupón del Módulo de cupones (reflejo local), en su situación a la fecha de la carga.

| Campo               | Tipo           | Nulo | Clave                  | Qué contiene                                                                              | Por qué está                                                                       |
| ------------------- | -------------- | ---- | ---------------------- | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `id`                | autonumérico   | no   | PK                     | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                             |
| `fecha_creacion_id` | clave foránea  | no   | FK → `dw_dim_fecha`    | Día de creación del cupón.                                                                | Cupones por período.                                                               |
| `estado`            | texto (40)     | no   |                        | Estado del cupón.                                                                         | Nivel detallado.                                                                   |
| `situacion`         | texto (30)     | no   |                        | Vigente sin usar, vencido sin usar o usado.                                               | Roll-up del estado.                                                                |
| `medico_id`         | clave foránea  | sí   | FK → `dw_dim_personal` | Médico que lo tiene asignado.                                                             | Uso de cupones por médico.                                                         |
| `vencido`           | sí / no        | no   |                        | Si pasó su vencimiento.                                                                   | Hoy ningún gráfico lo usa. La situación ya separa los vencidos sin usar.           |
| `porcentaje`        | decimal exacto | no   |                        | Porcentaje de descuento.                                                                  | Hoy ningún gráfico lo usa. Valor exacto del descuento; los gráficos usan la banda. |
| `banda`             | texto (20)     | no   |                        | Rango del descuento.                                                                      | Agrupa porcentajes para poder compararlos.                                         |

### `dw_hecho_catalogo` — HechoCatalogo

Grano: una Patología del catálogo, con su cobertura (cardinal, secundarios y genes).

| Campo          | Tipo          | Nulo | Clave                   | Qué contiene                                                                              | Por qué está                                                   |
| -------------- | ------------- | ---- | ----------------------- | ----------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| `id`           | autonumérico  | no   | PK                      | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.         |
| `patologia_id` | clave foránea | no   | FK → `dw_dim_patologia` | La patología del catálogo.                                                                | Cobertura por patología.                                       |
| `cardinales`   | entero corto  | no   |                         | Síntomas cardinales configurados.                                                         | Sin cardinal la patología está mal configurada.                |
| `secundarios`  | entero corto  | no   |                         | Síntomas secundarios configurados.                                                        | La regla clínica admite dos secundarios en lugar del cardinal. |
| `genes`        | entero corto  | no   |                         | Genes asociados.                                                                          | Tamaño del panel a estudiar.                                   |

### `dw_hecho_bandeja` — HechoBandeja

Grano: un grupo de la bandeja del Administrativo (foto de la carga).

| Campo      | Tipo         | Nulo | Clave | Qué contiene                                                                              | Por qué está                                           |
| ---------- | ------------ | ---- | ----- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `id`       | autonumérico | no   | PK    | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema. |
| `grupo`    | texto (150)  | no   |       | Grupo de pendientes del Administrativo.                                                   | Trabajo pendiente tal como lo ve el Administrativo.    |
| `area`     | texto (40)   | no   |       | Área de trabajo del grupo.                                                                | Roll-up del grupo.                                     |
| `cantidad` | entero       | no   |       | Pendientes en ese grupo al cargar.                                                        | La medida. Es una foto: no se suma entre cargas.       |

### `dw_agg_estudios_dia` — AgregadoEstudiosDia

Sumas diarias de estudios solicitados, informados y con datos crudos.

| Campo          | Tipo          | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                           |
| -------------- | ------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `id`           | autonumérico  | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema. |
| `fecha_id`     | clave foránea | no   | FK → `dw_dim_fecha` | El día.                                                                                   | Grano diario: los niveles superiores salen de sumar.   |
| `solicitados`  | entero        | no   |                     | Estudios solicitados ese día.                                                             | Conteo aditivo precalculado para las series.           |
| `informados`   | entero        | no   |                     | Estudios informados ese día.                                                              | Conteo aditivo precalculado para las series.           |
| `datos_crudos` | entero        | no   |                     | Datos crudos recibidos ese día.                                                           | Conteo aditivo precalculado para las series.           |

### `dw_agg_ingresos_dia` — AgregadoIngresosDia

Sumas diarias de pagos y montos por medio.

| Campo      | Tipo           | Nulo | Clave               | Qué contiene                                                                              | Por qué está                                                         |
| ---------- | -------------- | ---- | ------------------- | ----------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `id`       | autonumérico   | no   | PK                  | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.               |
| `fecha_id` | clave foránea  | no   | FK → `dw_dim_fecha` | El día.                                                                                   | Grano diario.                                                        |
| `medio`    | texto (50)     | no   |                     | Medio de pago.                                                                            | Permite partir la serie sin volver al hecho.                         |
| `via`      | texto (30)     | no   |                     | Vía de cobro.                                                                             | Permite partir la serie sin volver al hecho.                         |
| `pagos`    | entero         | no   |                     | Cantidad de pagos.                                                                        | Hoy ningún gráfico lo usa. Conteo aditivo disponible junto al monto. |
| `monto`    | decimal exacto | no   |                     | Total en USD.                                                                             | Medida aditiva.                                                      |

### `dw_agg_muestras_dia` — AgregadoMuestrasDia

Sumas diarias de muestras por centro.

| Campo           | Tipo          | Nulo | Clave                | Qué contiene                                                                              | Por qué está                                                            |
| --------------- | ------------- | ---- | -------------------- | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `id`            | autonumérico  | no   | PK                   | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                  |
| `fecha_id`      | clave foránea | no   | FK → `dw_dim_fecha`  | El día.                                                                                   | Grano diario.                                                           |
| `centro_id`     | clave foránea | no   | FK → `dw_dim_centro` | El centro.                                                                                | Permite el roll-up geográfico de la serie.                              |
| `muestras`      | entero        | no   |                      | Muestras tomadas.                                                                         | Medida aditiva.                                                         |
| `con_volumen`   | entero        | no   |                      | Con volumen cargado.                                                                      | Se guardan numerador y denominador, no el porcentaje, para poder sumar. |
| `insuficientes` | entero        | no   |                      | Con menos de 2 ml.                                                                        | Se guardan numerador y denominador, no el porcentaje, para poder sumar. |

### `dw_agg_turnos_dia` — AgregadoTurnosDia

Sumas diarias de turnos por centro.

| Campo           | Tipo          | Nulo | Clave                | Qué contiene                                                                              | Por qué está                                           |
| --------------- | ------------- | ---- | -------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `id`            | autonumérico  | no   | PK                   | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema. |
| `fecha_id`      | clave foránea | no   | FK → `dw_dim_fecha`  | El día.                                                                                   | Grano diario.                                          |
| `centro_id`     | clave foránea | no   | FK → `dw_dim_centro` | El centro.                                                                                | Roll-up geográfico.                                    |
| `turnos`        | entero        | no   |                      | Turnos no cancelados.                                                                     | Conteos aditivos; las tasas se calculan al consultar.  |
| `cancelados`    | entero        | no   |                      | Turnos cancelados.                                                                        | Conteos aditivos; las tasas se calculan al consultar.  |
| `inasistencias` | entero        | no   |                      | Turnos con inasistencia.                                                                  | Conteos aditivos; las tasas se calculan al consultar.  |

### `dw_carga` — Carga

Una ejecución del ETL: cuándo, cómo terminó y cuántas filas cargó por tabla.

| Campo     | Tipo         | Nulo | Clave | Qué contiene                                                                              | Por qué está                                                                      |
| --------- | ------------ | ---- | ----- | ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `id`      | autonumérico | no   | PK    | Número interno de la fila del almacén. No se relaciona con ningún identificador del core. | Clave propia del almacén, sin relación con el sistema.                            |
| `inicio`  | fecha y hora | no   |       | Cuándo empezó la carga.                                                                   | Muestra a qué momento corresponden los datos.                                     |
| `fin`     | fecha y hora | sí   |       | Cuándo terminó.                                                                           | La aplicación no lo lee. Permite saber cuánto tardó la carga.                     |
| `exitosa` | sí / no      | no   |       | Si terminó bien.                                                                          | Distingue una carga fallida.                                                      |
| `filas`   | JSON         | no   |       | Filas cargadas por tabla.                                                                 | La aplicación no lo lee. Permite controlar a mano que la carga trajo lo esperado. |
| `error`   | texto (500)  | no   |       | Mensaje si falló.                                                                         | La aplicación no lo lee. Guarda el motivo de una carga fallida.                   |

## 5. Roll-up y drill-down en cada visualización

- **Tiempo:** día → semana → mes → trimestre → semestre → año → todo el período, sobre `dw_dim_fecha`. Cada gráfico de tiempo tiene su selector «Agrupar por» y clic en un período para bajar a su detalle (acota el período). Las proyecciones admiten semana o mes.
- **Categorías:** cada gráfico y cada indicador declara una o más jerarquías (tabla de abajo). El Director/a sube (▲) o baja (▼) un nivel, elige otra jerarquía con «Ver por», o hace clic en un miembro para bajar solo dentro de él (la ruta queda en la miga de pan).
- **Qué se guarda:** subir y bajar sin elegir un miembro ni acotar el período se guarda como preferencia (entre sesiones). La exploración con clic o período acotado es pasajera.
- **Conservación del total:** en conteos de categorías excluyentes, sin recorte ni supresión, el total es el mismo en todos los niveles (`tests_jerarquias.py` lo verifica para estudios por estado según geografía). No vale para patología (un Estudio cuenta una vez en cada nivel de grupo o familia), ni para medianas y porcentajes, ni cuando se muestran solo los principales.
- **No medibles por ahora** (rotulados en pantalla, sin jerarquía): flujo entre estados, tasa por obra social y fallos de integración.

Jerarquías disponibles: geografía, patología, circuito del estudio (estado/etapa/fase), edad, médico, transportista, forma de pago, cuotas, clasificación de variantes, muestra, lote, hora, tramos, bandeja, avisos, cupones y otras. La lista completa, con sus niveles, y el catálogo gráfico por gráfico están a continuación (generados desde el código).

### Gráficos

| Gráfico                              | Tiempo | Jerarquías de categorías (de lo más fino a Total)                                                                                                                                                                            |
| ------------------------------------ | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `estudios.serie`                     | sí     | Patología: Patología → Grupo bioquímico → Familia → Total<br>Geografía: Centro → Provincia → Región → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total      |
| `estudios.por_estado`                | —      | Circuito del estudio: Estado → Etapa → Fase → Total<br>Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total |
| `estudios.por_etapa`                 | —      | Circuito del estudio: Estado → Etapa → Fase → Total                                                                                                                                                                          |
| `estudios.proxima_accion`            | —      | Próxima acción: Acción → Responsable → Total                                                                                                                                                                                 |
| `estudios.pendiente_mas_antiguo`     | —      | Próxima acción: Acción → Responsable → Total                                                                                                                                                                                 |
| `estudios.tramos`                    | —      | Tramo del circuito: Tramo → Fase → Total                                                                                                                                                                                     |
| `estudios.flujo`                     | —      | —  (no medible por ahora)                                                                                                                                                                                                    |
| `ingresos.serie`                     | sí     | Forma de pago: Medio de pago → Vía → Total<br>Cuotas: Cuotas → Plazo → Modalidad → Total<br>Médico tratante: Médico → Especialidad → Total                                                                                   |
| `ingresos.medios_pago`               | —      | Forma de pago: Medio de pago → Vía → Total<br>Cuotas: Cuotas → Plazo → Modalidad → Total                                                                                                                                     |
| `ingresos.decisiones_os`             | —      | Decisión: Decisión → Total                                                                                                                                                                                                   |
| `ingresos.conversion`                | —      | Presupuesto: Situación → Total                                                                                                                                                                                               |
| `ingresos.cuotas`                    | —      | Cuotas: Cuotas → Plazo → Modalidad → Total<br>Forma de pago: Medio de pago → Vía → Total                                                                                                                                     |
| `ingresos.tasa_por_os`               | —      | —  (no medible por ahora)                                                                                                                                                                                                    |
| `clinica.por_patologia`              | —      | Patología: Patología → Grupo bioquímico → Familia → Total                                                                                                                                                                    |
| `clinica.evolucion`                  | sí     | Patología: Patología → Grupo bioquímico → Familia → Total<br>Patología sospechada: Patología → Grupo bioquímico → Familia → Total                                                                                            |
| `clinica.positivos_por_patologia`    | —      | Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total                                                                                                          |
| `clinica.clasificacion_variantes`    | —      | Clasificación de variantes: Clasificación → Grupo → Total                                                                                                                                                                    |
| `clinica.tipo_sospecha`              | —      | Tipo de sospecha: Tipo de sospecha → Total<br>Edad del paciente: Rango etario → Grupo etario → Total                                                                                                                         |
| `clinica.sintomas`                   | —      | Síntoma: Síntoma → Rol en el catálogo → Total                                                                                                                                                                                |
| `extracciones.muestras_por_centro`   | sí     | Geografía: Centro → Provincia → Región → Total                                                                                                                                                                               |
| `extracciones.turnos_proximos`       | —      | Geografía: Centro → Provincia → Región → Total<br>Horario: Hora → Franja → Total                                                                                                                                             |
| `extracciones.menos_2ml_por_centro`  | —      | Geografía: Centro → Provincia → Región → Total                                                                                                                                                                               |
| `extracciones.ocupacion_por_centro`  | —      | Geografía: Centro → Provincia → Región → Total                                                                                                                                                                               |
| `extracciones.ausentismo_por_centro` | —      | Geografía: Centro → Provincia → Región → Total<br>Horario: Hora → Franja → Total                                                                                                                                             |
| `extracciones.demanda_dia`           | —      | Geografía: Centro → Provincia → Región → Total                                                                                                                                                                               |
| `extracciones.demanda_hora`          | —      | Horario: Hora → Franja → Total<br>Geografía: Centro → Provincia → Región → Total                                                                                                                                             |
| `logistica.muestras_por_estado`      | —      | Situación de la muestra: Estado logístico → Ubicación → Total<br>Geografía: Centro → Provincia → Región → Total<br>Transportista: Transportista → Provincia → Región → Total                                                 |
| `logistica.lotes_por_etapa`          | —      | Etapa del lote: Etapa → Fase del envío → Total                                                                                                                                                                               |
| `logistica.completos`                | —      | Completitud del lote: Completitud → Total                                                                                                                                                                                    |
| `logistica.lotes_en_el_tiempo`       | sí     | Completitud del lote: Completitud → Total                                                                                                                                                                                    |
| `logistica.avance_ordenes`           | —      | Transportista: Transportista → Provincia → Región → Total                                                                                                                                                                    |
| `logistica.traslado`                 | —      | Geografía: Centro → Provincia → Región → Total<br>Transportista: Transportista → Provincia → Región → Total                                                                                                                  |
| `bioinformatica.antiguedad_backlog`  | —      | Antigüedad: Rango de días → Respecto del umbral → Total                                                                                                                                                                      |
| `bioinformatica.carga`               | —      | Bioinformático: Bioinformático → Total                                                                                                                                                                                       |
| `bioinformatica.flujo_semanal`       | sí     | solo tiempo                                                                                                                                                                                                                  |
| `medicos.pacientes_nuevos`           | sí     | Edad del paciente: Rango etario → Grupo etario → Total<br>Geografía: Centro → Provincia → Región → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tipo de sospecha: Tipo de sospecha → Total                     |
| `medicos.ranking`                    | —      | Médico tratante: Médico → Especialidad → Total                                                                                                                                                                               |
| `medicos.catalogo`                   | —      | Patología: Patología → Grupo bioquímico → Familia → Total                                                                                                                                                                    |
| `medicos.cupones`                    | —      | Situación del cupón: Estado → Situación → Total<br>Descuento del cupón: Banda de descuento → Total<br>Médico tratante: Médico → Especialidad → Total                                                                         |
| `sistema.usuarios_por_rol`           | —      | Usuarios: Rol → Tipo de usuario → Total                                                                                                                                                                                      |
| `sistema.bandeja`                    | —      | Bandeja: Grupo → Área → Total                                                                                                                                                                                                |
| `sistema.avisos`                     | sí     | Avisos: Evento → Proceso → Total<br>Usuarios: Rol → Tipo de usuario → Total<br>Canal: Canal → Total                                                                                                                          |
| `sistema.fallos_integracion`         | —      | —  (no medible por ahora)                                                                                                                                                                                                    |
| `proyecciones.ingresos`              | sí     | solo tiempo                                                                                                                                                                                                                  |
| `proyecciones.informados`            | sí     | solo tiempo                                                                                                                                                                                                                  |
| `proyecciones.altas`                 | sí     | solo tiempo                                                                                                                                                                                                                  |
| `proyecciones.turnos`                | sí     | solo tiempo                                                                                                                                                                                                                  |
| `proyecciones.lotes`                 | —      | Lote abierto: Lote → Total                                                                                                                                                                                                   |

### Indicadores (tarjetas)

| Indicador                                                              | Se desglosa por                                                                                                                                                                                                                                                             |
| ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `estudios.altas` — Estudios solicitados                                | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `estudios.informados` — Estudios informados                            | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `estudios.pct_informados` — Porcentaje de estudios informados          | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `estudios.alta_a_informe` — Tiempo de alta a informado                 | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `estudios.estancados` — Estudios estancados                            | Circuito del estudio: Estado → Etapa → Fase → Total<br>Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Próxima acción: Acción → Responsable → Total                                                          |
| `ingresos.recaudado` — Dinero recaudado                                | Forma de pago: Medio de pago → Vía → Total<br>Cuotas: Cuotas → Plazo → Modalidad → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                              |
| `ingresos.ticket_promedio` — Ticket promedio                           | Forma de pago: Medio de pago → Vía → Total<br>Cuotas: Cuotas → Plazo → Modalidad → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                              |
| `ingresos.tasa_autorizacion` — Tasa de autorización de obras sociales  | Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                                                                            |
| `clinica.tasa_positivos` — Tasa de resultado positivo                  | Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Geografía: Centro → Provincia → Región → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                   |
| `clinica.pompe_urgente` — Pompe urgente                                | Geografía: Centro → Provincia → Región → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                        |
| `extracciones.menos_2ml` — Muestras con menos de 2 ml                  | Geografía: Centro → Provincia → Región → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                          |
| `extracciones.ocupacion` — Ocupación de la agenda                      | Geografía: Centro → Provincia → Región → Total                                                                                                                                                                                                                              |
| `extracciones.inasistencia` — Tasa de inasistencia                     | Geografía: Centro → Provincia → Región → Total<br>Horario: Hora → Franja → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                        |
| `logistica.lotes_abiertos` — Lotes abiertos                            | Completitud del lote: Completitud → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                               |
| `logistica.lote_mas_antiguo` — Antigüedad del lote abierto más viejo   | Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                                                                            |
| `bioinformatica.backlog` — Estudios sin tomar                          | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                           |
| `bioinformatica.pompe_pendiente` — Pompe urgente pendiente             | Geografía: Centro → Provincia → Región → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                        |
| `bioinformatica.toma_a_informe` — Tiempo de toma a informe             | Bioinformático: Bioinformático → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                     |
| `medicos.activos` — Médicos activos                                    | Médico tratante: Médico → Especialidad → Total<br>Geografía: Centro → Provincia → Región → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                        |
| `medicos.nuevos` — Médicos nuevos                                      | Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                          |
| `medicos.pct_cupones_usados` — Uso de cupones                          | Descuento del cupón: Banda de descuento → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                       |
| `sistema.conciliacion_fedex` — Retiros de FedEx por conciliar          | Etapa del lote: Etapa → Fase del envío → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                          |
| `sistema.conciliacion_ministerio` — Envíos al Ministerio por conciliar | Etapa del lote: Etapa → Fase del envío → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                          |
| `sistema.sin_primer_acceso` — Cuentas sin primer acceso                | Usuarios: Rol → Tipo de usuario → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                                 |
| `proyecciones.ingresos_proximo` — Recaudación estimada del próximo mes | Forma de pago: Medio de pago → Vía → Total                                                                                                                                                                                                                                  |
| `proyecciones.pipeline` — Ingreso potencial de presupuestos sin pagar  | Tiempo: Mes → Trimestre → Semestre → Año → Total                                                                                                                                                                                                                            |
| `proyecciones.dias_backlog` — Días estimados para vaciar el backlog    | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total                                                                                                                                                                 |

### Jerarquías

- **Geografía** (`geografia`): Centro → Provincia → Región → Total
- **Patología** (`patologia`): Patología → Grupo bioquímico → Familia → Total
- **Patología sospechada** (`presuntivo`): Patología → Grupo bioquímico → Familia → Total
- **Circuito del estudio** (`circuito`): Estado → Etapa → Fase → Total
- **Médico tratante** (`medico`): Médico → Especialidad → Total
- **Transportista** (`transportista`): Transportista → Provincia → Región → Total
- **Bioinformático** (`bioinformatico`): Bioinformático → Total
- **Edad del paciente** (`edad`): Rango etario → Grupo etario → Total
- **Usuarios** (`rol`): Rol → Tipo de usuario → Total
- **Forma de pago** (`medio`): Medio de pago → Vía → Total
- **Cuotas** (`cuotas`): Cuotas → Plazo → Modalidad → Total
- **Clasificación de variantes** (`variante`): Clasificación → Grupo → Total
- **Situación de la muestra** (`muestra`): Estado logístico → Ubicación → Total
- **Etapa del lote** (`lote`): Etapa → Fase del envío → Total
- **Horario** (`hora`): Hora → Franja → Total
- **Próxima acción** (`accion`): Acción → Responsable → Total
- **Tramo del circuito** (`tramo`): Tramo → Fase → Total
- **Bandeja** (`bandeja`): Grupo → Área → Total
- **Avisos** (`aviso`): Evento → Proceso → Total
- **Canal** (`canal`): Canal → Total
- **Situación del cupón** (`cupon`): Estado → Situación → Total
- **Descuento del cupón** (`descuento`): Banda de descuento → Total
- **Tipo de sospecha** (`sospecha`): Tipo de sospecha → Total
- **Síntoma** (`sintoma`): Síntoma → Rol en el catálogo → Total
- **Decisión** (`decision`): Decisión → Total
- **Completitud del lote** (`completitud`): Completitud → Total
- **Antigüedad** (`antiguedad`): Rango de días → Respecto del umbral → Total
- **Lote abierto** (`lote_abierto`): Lote → Total
- **Presupuesto** (`presupuesto`): Situación → Total
- **Tiempo** (`tiempo`): Mes → Trimestre → Semestre → Año → Total

## 6. Privacidad

- La supresión de valores chicos (menos de 5) se calcula **una sola vez sobre toda la jerarquía** (y sus períodos) con `privacidad.proteger_jerarquia`; cada vista (nivel, miembro elegido con un clic o serie) es un recorte de ese resultado. Así no se puede despejar un valor oculto restando entre niveles: si bajo un padre queda un solo hijo oculto, se oculta también un hermano o el padre.
- La serie en el tiempo y la vista sin tiempo del mismo período no se pueden cruzar: primero se protegen los totales del período (los de la vista sin tiempo) y después se ocultan celdas de la serie hasta que ningún valor de 1 a 4 se pueda despejar combinando celdas, totales por miembro y totales por fecha. La comprobación es una eliminación algebraica exacta, no una regla aproximada. Si no hay con qué complementar (por ejemplo, un único miembro arriba con pocos casos), no se publica ningún valor de esa jerarquía.
- En importes y porcentajes la decisión se toma por la cantidad de casos; el importe publicado no se redondea.
- La patología no se cruza con otro atributo: una tarjeta propia filtrada por patología no tiene detalle, y una filtrada por centro o provincia no se abre por patología (D-41).
- Límites conocidos: no está cubierto comparar rangos de fechas distintos ni la misma serie con dos niveles de tiempo distintos (mes contra trimestre). Tampoco la deducción por cotas: si dos celdas ocultas suman 2 u 8, se infiere que valen 1 y 1 o 4 y 4.
- Los conteos cruzados con un atributo clínico, demográfico o con el médico (patología, edad, médico, sospecha, síntoma, variante, resultado) se protegen en cualquier nivel. Las tasas clínicas también se ocultan si el numerador o su complemento tiene de 1 a 4 casos; las medianas y p90, con menos de 5 casos.
- No hay nombres ni identificadores de Pacientes en las respuestas; el rol Director/a no accede a Informes, variantes por Estudio, datos crudos ni Familiogramas (D-26).

## 7. Cómo verificarlo

```bash
cd sistema/app
poetry run python manage.py test almacen metricas --settings=config.test_settings
poetry run python manage.py makemigrations --check
poetry run python manage.py cargar_demo --base-local     # solo sobre una base local vacía; carga datos de demostración
poetry run python manage.py actualizar_almacen
cd ../frontend && npm run lint && npx vite build
```
