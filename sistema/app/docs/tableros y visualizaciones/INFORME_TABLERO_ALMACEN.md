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

| Qué | Dónde |
|---|---|
| Modelo físico del almacén (tablas y campos) | `app/almacen/models.py` y migraciones `app/almacen/migrations/` (`0002_jerarquias_rollup` es la de jerarquías) |
| Clasificaciones de referencia de las jerarquías (regiones INDEC, grupos bioquímicos, fases del circuito, rangos etarios, ACMG, cuotas) | `app/almacen/jerarquias.py` |
| ETL (de la base operativa a `dw_*`) | `app/almacen/etl.py` y `app/almacen/extraccion.py` |
| Consultas de tiempo (día → semana → mes → trimestre → semestre → año → todo el período) | `app/almacen/consultas.py` |
| Motor de jerarquías de categorías (niveles, selección, filtros del clic) | `app/metricas/jerarquias.py` |
| Gráficos (qué jerarquías admite cada uno) | `app/metricas/pestanas.py` (`GRAFICOS`) |
| Indicadores/tarjetas (desglose por jerarquía) | `app/metricas/desglose.py` (`DESGLOSES`) y `app/metricas/tarjetas.py` (tarjetas propias) |
| Privacidad (supresión de menos de 5 casos) | `app/metricas/privacidad.py` |
| Endpoints | `app/metricas/controller.py`; schemas en `app/metricas/schemas.py` |
| Tests | `app/metricas/tests.py`, `app/metricas/tests_jerarquias.py` y los de `app/almacen/` |

### En la API (Swagger en `/api/docs`, rol Director/a)

| Endpoint | Para qué |
|---|---|
| `GET /api/metricas/pestanas/{pestana}` | Una pestaña completa (indicadores y gráficos) |
| `GET /api/metricas/graficos/{clave}?jerarquia=&nivel_cat=&filtro=nivel:valor&tiempo=&desde=&hasta=` | Un gráfico navegado (subir, bajar, clic en un miembro, período acotado). **No guarda nada** |
| `PUT /api/metricas/graficos/{clave}/nivel` | Guarda el nivel elegido de un gráfico (preferencia del Director/a) |
| `GET /api/metricas/indicadores/{clave}/desglose?jerarquia=&nivel_cat=&filtro=` | Roll-up y drill-down de un indicador (tarjeta) |
| `GET /api/metricas/tarjetas/{id}` y `.../desglose` | Lo mismo para las tarjetas propias |
| `POST /api/metricas/almacen/actualizar` | Recarga el almacén |

### En la pantalla

Inicio de sesión como Director/a → «Tablero de métricas». En cada gráfico: botones **▲ Agrupar más** y **▼ Ver más detalle**, miga de pan (Todos › Región: Pampeana › Por provincia), selector «Ver por» cuando hay varias jerarquías, y clic en una barra, porción, serie o período para bajar dentro de ella. En cada tarjeta: «Ver el detalle».

### En la base de datos

Las tablas se llaman `dw_*` (32 tablas: 8 dimensiones y puentes, 17 hechos, 4 agregados diarios y `dw_carga`).

```bash
cd sistema/app
poetry run python manage.py actualizar_almacen          # carga o recarga
poetry run python manage.py dbshell                     # SQLite local: db.sqlite3
```
```sql
.tables dw_%                                -- en SQLite; en PostgreSQL: \dt dw_*
SELECT * FROM dw_carga ORDER BY id DESC LIMIT 1;           -- última carga

-- Roll-up de geografía: por región → por provincia (mismo hecho, otra columna de la dimensión)
SELECT c.region, COUNT(*) FROM dw_hecho_estudio e JOIN dw_dim_centro c ON c.id_centro = e.centro_id GROUP BY c.region;
SELECT c.region, c.provincia, COUNT(*) FROM dw_hecho_estudio e JOIN dw_dim_centro c ON c.id_centro = e.centro_id GROUP BY c.region, c.provincia;
```
(Los nombres exactos de columnas están en el diccionario de la sección 4 o con `.schema dw_dim_centro`.)

## 3. Diseño del almacén y su justificación

Criterio de diseño: **esquema estrella de Kimball**.

| Decisión | Por qué |
|---|---|
| **Grano declarado** en cada hecho (una fila por Estudio, por Pago, por Turno, por Muestra, por Lote…) | Evita contar dos veces y permite sumar sin ambigüedad. El grano está en el docstring de cada modelo |
| **Jerarquías desnormalizadas en la dimensión** (estrella, no copo de nieve) | Subir de nivel es un `GROUP BY` sobre otra columna de la misma tabla, sin joins extra. Los niveles superiores cambian poco y ocupan poco |
| **Dimensiones conformadas** (fecha, patología, centro, personal, estado, edad, rol) compartidas por varios hechos | Todos los hechos se pueden cruzar por las mismas categorías y las cifras de dos gráficos coinciden |
| **Tabla propia solo si la comparten dos o más hechos**; si no, atributo del hecho (dimensión degenerada) | Evita tablas de una sola columna. P. ej. medio de pago → vía y cuotas → plazo → modalidad viven en `dw_hecho_pago` |
| **Puentes** para N:M (Estudio ↔ Patología, Médico ↔ Especialidad) | Un Estudio puede investigar varias patologías y un médico tener varias especialidades; el puente lo permite sin duplicar el hecho |
| **Medidas aditivas y no aditivas diferenciadas** | Conteos e importes se suman en cualquier nivel. Medianas, p90 y porcentajes **no**: se recalculan desde el hecho en cada nivel, nunca se promedian los niveles de abajo |
| **Agregados diarios** (`dw_agg_*`) solo para series de tiempo de conteos e importes | Rapidez; cualquier nivel superior de tiempo se obtiene sumando sobre `dw_dim_fecha` |
| **Carga completa en una transacción** | Es simple, idempotente y no deja el almacén a medias; el volumen del laboratorio lo permite |
| **Sin claves naturales del core ni datos personales de Pacientes** | Con la carga completa no hacen falta, y la fila del almacén no se puede cruzar con la base operativa. La edad se guarda como **rango** (nunca la fecha de nacimiento) |
| **Supresión de menos de 5 casos después de agregar** | Un nivel más fino expone más celdas chicas; se oculta lo que identificaría a alguien (`metricas/privacidad.py`) |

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

Generado desde `almacen/models.py` (32 tablas, 211 campos). Las claves foráneas apuntan a la dimensión indicada. La explicación de cada tabla (grano y para qué sirve) está en el docstring del modelo.

### `dw_dim_fecha` — DimFecha

Un día. Clave «aaaammdd». Cubre desde el primer dato del core hasta 180 días después de hoy.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id_fecha` | IntegerField | no | PK |  |
| `fecha` | DateField | no |  |  |
| `anio` | SmallIntegerField | no |  |  |
| `semestre` | SmallIntegerField | no |  |  |
| `trimestre` | SmallIntegerField | no |  |  |
| `mes` | SmallIntegerField | no |  |  |
| `clave_semestre` | CharField(8) | no |  |  |
| `clave_trimestre` | CharField(8) | no |  |  |
| `clave_mes` | CharField(8) | no |  |  |
| `semana_inicio` | DateField | no |  |  |
| `dia_semana` | SmallIntegerField | no |  |  |
| `es_habil` | BooleanField | no |  |  |
| `es_feriado` | BooleanField | no |  |  |

### `dw_dim_patologia` — DimPatologia

Patología → grupo bioquímico → familia (clasificación de referencia, `almacen/jerarquias.py`).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id_patologia` | IntegerField | no | PK |  |
| `nombre` | CharField(255) | no |  |  |
| `grupo` | CharField(100) | no |  |  |
| `familia` | CharField(100) | no |  |  |

### `dw_dim_centro` — DimCentro

DimCentro(id_centro, nombre, provincia, region)

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id_centro` | IntegerField | no | PK |  |
| `nombre` | CharField(255) | no |  |  |
| `provincia` | CharField(150) | no |  |  |
| `region` | CharField(60) | no |  |  |

### `dw_dim_personal` — DimPersonal

Personal del laboratorio con rol operativo (no Pacientes). `especialidad` es la primera declarada; todas

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id_personal` | IntegerField | no | PK |  |
| `nombre` | CharField(310) | no |  |  |
| `rol` | CharField(100) | no |  |  |
| `especialidad` | CharField(150) | no |  |  |
| `provincia` | CharField(150) | no |  |  |
| `region` | CharField(60) | no |  |  |
| `fecha_alta` | ForeignKey | no | FK | `dw_dim_fecha` |

### `dw_puente_medico_especialidad` — PuenteMedicoEspecialidad

PuenteMedicoEspecialidad(id, personal, especialidad)

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `personal` | ForeignKey | no | FK | `dw_dim_personal` |
| `especialidad` | CharField(150) | no |  |  |

### `dw_dim_estado` — DimEstado

Estado del Estudio (valores exactos de EstadoEstudio, N-01) → etapa del circuito → fase del laboratorio.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `estado` | CharField(100) | no | PK |  |
| `etapa` | CharField(50) | no |  |  |
| `fase` | CharField(30) | no |  |  |
| `orden` | SmallIntegerField | no |  |  |

### `dw_dim_edad` — DimEdad

Rango etario → grupo (pediátrico / adulto). La edad se calcula al cargar y nunca se guarda la fecha de

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `rango` | CharField(40) | no | PK |  |
| `grupo` | CharField(20) | no |  |  |
| `orden` | SmallIntegerField | no |  |  |

### `dw_dim_rol` — DimRol

Rol del usuario → tipo (Pacientes, Médicos tratantes, Personal del laboratorio).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `rol` | CharField(100) | no | PK |  |
| `tipo` | CharField(40) | no |  |  |

### `dw_hecho_estudio` — HechoEstudio

Grano: un Estudio (snapshot acumulativo). Cada hito tiene su fecha; las duraciones ya vienen calculadas.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha_alta` | ForeignKey | no | FK | `dw_dim_fecha` |
| `fecha_presupuesto` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `fecha_primer_turno` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `fecha_muestra` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `fecha_envio_facility` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `fecha_datos_crudos` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `fecha_toma` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `fecha_informe` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `estado` | ForeignKey | no | FK | `dw_dim_estado` |
| `medico` | ForeignKey | sí | FK | `dw_dim_personal` |
| `bioinformatico` | ForeignKey | sí | FK | `dw_dim_personal` |
| `centro` | ForeignKey | sí | FK | `dw_dim_centro` |
| `edad` | ForeignKey | no | FK | `dw_dim_edad` |
| `resultado` | CharField(20) | no |  |  |
| `modalidad` | CharField(50) | no |  |  |
| `tipo_sospecha` | CharField(50) | no |  |  |
| `pompe_urgente_alta` | BooleanField | no |  |  |
| `pompe_urgente_hoy` | BooleanField | no |  |  |
| `dias_alta_turno` | FloatField | sí |  |  |
| `dias_alta_informe` | FloatField | sí |  |  |
| `dias_envio_datos` | FloatField | sí |  |  |
| `dias_datos_toma` | FloatField | sí |  |  |
| `dias_toma_informe` | FloatField | sí |  |  |
| `dias_en_estado` | FloatField | sí |  |  |
| `retornos_a_pago` | SmallIntegerField | no |  |  |
| `remuestreos` | SmallIntegerField | no |  |  |
| `accion` | CharField(120) | no |  |  |
| `responsable` | CharField(120) | no |  |  |

### `dw_puente_estudio_patologia` — PuenteEstudioPatologia

Patologías investigadas por cada Estudio (un Estudio con varias cuenta en cada una).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `estudio` | ForeignKey | no | FK | `dw_hecho_estudio` |
| `patologia` | ForeignKey | no | FK | `dw_dim_patologia` |

### `dw_hecho_tramo` — HechoTramo

Grano: un tramo terminado del circuito para un Estudio, Muestra o lote (§3.1.2 de la propuesta).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `tramo` | CharField(80) | no |  |  |
| `orden` | SmallIntegerField | no |  |  |
| `fase` | CharField(30) | no |  |  |
| `fecha_fin` | ForeignKey | no | FK | `dw_dim_fecha` |
| `dias` | FloatField | no |  |  |

### `dw_hecho_paciente` — HechoPaciente

Grano: un Paciente dado de alta (sin datos identificatorios).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha_alta` | ForeignKey | no | FK | `dw_dim_fecha` |
| `medico_alta` | ForeignKey | sí | FK | `dw_dim_personal` |
| `edad` | ForeignKey | no | FK | `dw_dim_edad` |
| `centro` | ForeignKey | sí | FK | `dw_dim_centro` |
| `tipo_sospecha` | CharField(50) | no |  |  |

### `dw_hecho_presuntivo` — HechoPresuntivo

Grano: un diagnóstico presuntivo registrado en el alta de un Paciente. Sin clave del Paciente: solo cuenta

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha_alta` | ForeignKey | no | FK | `dw_dim_fecha` |
| `patologia` | ForeignKey | no | FK | `dw_dim_patologia` |

### `dw_hecho_sintoma` — HechoSintoma

Grano: un Síntoma registrado en el alta de un Paciente. Sin clave del Paciente (zona 25, P-43).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha_alta` | ForeignKey | no | FK | `dw_dim_fecha` |
| `sintoma` | CharField(255) | no |  |  |
| `tipo_catalogo` | CharField(40) | no |  |  |

### `dw_hecho_presupuesto` — HechoPresupuesto

Grano: un Presupuesto emitido. `en_pipeline`: sin Pago vigente (corte D-28/D-16) y fuera de la vía obra social.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `importe` | DecimalField | no |  |  |
| `habilitado` | BooleanField | no |  |  |
| `dias_hasta_habilitacion` | FloatField | sí |  |  |
| `en_pipeline` | BooleanField | no |  |  |

### `dw_hecho_pago` — HechoPago

Grano: un Pago. `importe_neto` en USD (el particular con cupón se descuenta; Mercado Pago ya es neto).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `medico` | ForeignKey | sí | FK | `dw_dim_personal` |
| `medio` | CharField(50) | no |  |  |
| `via` | CharField(30) | no |  |  |
| `importe_neto` | DecimalField | no |  |  |
| `cuotas` | SmallIntegerField | no |  |  |
| `cuotas_etiqueta` | CharField(20) | no |  |  |
| `plazo` | CharField(60) | no |  |  |
| `modalidad` | CharField(20) | no |  |  |
| `con_cupon` | BooleanField | no |  |  |

### `dw_hecho_autorizacion` — HechoAutorizacion

Grano: una decisión de obra social. `es_ultima`: la última decisión del Estudio.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `resultado` | CharField(20) | no |  |  |
| `es_ultima` | BooleanField | no |  |  |

### `dw_hecho_turno` — HechoTurno

Grano: un Turno de extracción.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `fecha_reserva` | ForeignKey | no | FK | `dw_dim_fecha` |
| `centro` | ForeignKey | no | FK | `dw_dim_centro` |
| `hora` | SmallIntegerField | no |  |  |
| `franja` | CharField(30) | no |  |  |
| `cancelado` | BooleanField | no |  |  |
| `inasistencia` | BooleanField | no |  |  |
| `dias_espera` | FloatField | sí |  |  |

### `dw_hecho_muestra` — HechoMuestra

Grano: una Muestra.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha_toma` | ForeignKey | no | FK | `dw_dim_fecha` |
| `fecha_llegada` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `centro` | ForeignKey | no | FK | `dw_dim_centro` |
| `transportista` | ForeignKey | sí | FK | `dw_dim_personal` |
| `estado_logistico` | CharField(100) | no |  |  |
| `ubicacion` | CharField(60) | no |  |  |
| `orden_estado` | SmallIntegerField | no |  |  |
| `volumen_ml` | DecimalField | sí |  |  |
| `insuficiente` | BooleanField | sí |  |  |
| `dias_traslado` | FloatField | sí |  |  |
| `dias_turno_recogida` | FloatField | sí |  |  |

### `dw_hecho_lote` — HechoLote

Grano: un Sample set, con su etapa a la fecha de la carga.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha_creacion` | ForeignKey | no | FK | `dw_dim_fecha` |
| `fecha_listo` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `cantidad` | SmallIntegerField | no |  |  |
| `abierto` | BooleanField | no |  |  |
| `completo` | BooleanField | no |  |  |
| `etapa` | CharField(60) | no |  |  |
| `fase` | CharField(40) | no |  |  |
| `dias_abierto` | FloatField | sí |  |  |
| `conciliar_fedex` | BooleanField | no |  |  |
| `conciliar_ministerio` | BooleanField | no |  |  |

### `dw_hecho_orden` — HechoOrden

Grano: una Orden del día de un Transportista.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `transportista` | ForeignKey | sí | FK | `dw_dim_personal` |
| `centros` | SmallIntegerField | no |  |  |
| `recogidas` | SmallIntegerField | no |  |  |
| `entregadas` | SmallIntegerField | no |  |  |

### `dw_hecho_variante` — HechoVariante

Grano: una Variante registrada. Sin clave del Estudio: el rol no puede reconstruir variantes por Estudio

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | sí | FK | `dw_dim_fecha` |
| `clasificacion` | CharField(100) | no |  |  |
| `grupo` | CharField(40) | no |  |  |

### `dw_hecho_aviso` — HechoAviso

Grano: un Aviso aceptado por el módulo de avisos (sin texto ni destinatario).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `evento` | CharField(100) | no |  |  |
| `proceso` | CharField(40) | no |  |  |
| `canal` | CharField(50) | no |  |  |
| `rol` | ForeignKey | no | FK | `dw_dim_rol` |

### `dw_hecho_usuario` — HechoUsuario

Grano: una cuenta de usuario (sin identificarla): rol y actividad a la fecha de la carga.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `rol` | ForeignKey | no | FK | `dw_dim_rol` |
| `fecha_alta` | ForeignKey | no | FK | `dw_dim_fecha` |
| `dias_desde_ultimo_acceso` | FloatField | sí |  |  |
| `sin_primer_acceso` | BooleanField | no |  |  |

### `dw_hecho_cupon` — HechoCupon

Grano: un cupón del Módulo de cupones (reflejo local), en su situación a la fecha de la carga.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha_creacion` | ForeignKey | no | FK | `dw_dim_fecha` |
| `estado` | CharField(40) | no |  |  |
| `situacion` | CharField(30) | no |  |  |
| `medico` | ForeignKey | sí | FK | `dw_dim_personal` |
| `vencido` | BooleanField | no |  |  |
| `porcentaje` | DecimalField | no |  |  |
| `banda` | CharField(20) | no |  |  |

### `dw_hecho_catalogo` — HechoCatalogo

Grano: una Patología del catálogo, con su cobertura (cardinal, secundarios y genes).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `patologia` | ForeignKey | no | FK | `dw_dim_patologia` |
| `cardinales` | SmallIntegerField | no |  |  |
| `secundarios` | SmallIntegerField | no |  |  |
| `genes` | SmallIntegerField | no |  |  |

### `dw_hecho_bandeja` — HechoBandeja

Grano: un grupo de la bandeja del Administrativo (foto de la carga).

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `grupo` | CharField(150) | no |  |  |
| `area` | CharField(40) | no |  |  |
| `cantidad` | IntegerField | no |  |  |

### `dw_agg_estudios_dia` — AgregadoEstudiosDia

AgregadoEstudiosDia(id, fecha, solicitados, informados, datos_crudos)

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `solicitados` | IntegerField | no |  |  |
| `informados` | IntegerField | no |  |  |
| `datos_crudos` | IntegerField | no |  |  |

### `dw_agg_ingresos_dia` — AgregadoIngresosDia

AgregadoIngresosDia(id, fecha, medio, via, pagos, monto)

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `medio` | CharField(50) | no |  |  |
| `via` | CharField(30) | no |  |  |
| `pagos` | IntegerField | no |  |  |
| `monto` | DecimalField | no |  |  |

### `dw_agg_muestras_dia` — AgregadoMuestrasDia

AgregadoMuestrasDia(id, fecha, centro, muestras, con_volumen, insuficientes)

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `centro` | ForeignKey | no | FK | `dw_dim_centro` |
| `muestras` | IntegerField | no |  |  |
| `con_volumen` | IntegerField | no |  |  |
| `insuficientes` | IntegerField | no |  |  |

### `dw_agg_turnos_dia` — AgregadoTurnosDia

AgregadoTurnosDia(id, fecha, centro, turnos, cancelados, inasistencias)

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `fecha` | ForeignKey | no | FK | `dw_dim_fecha` |
| `centro` | ForeignKey | no | FK | `dw_dim_centro` |
| `turnos` | IntegerField | no |  |  |
| `cancelados` | IntegerField | no |  |  |
| `inasistencias` | IntegerField | no |  |  |

### `dw_carga` — Carga

Una ejecución del ETL: cuándo, cómo terminó y cuántas filas cargó por tabla.

| Campo | Tipo | Nulo | Clave | Referencia |
|---|---|---|---|---|
| `id` | BigAutoField | no | PK |  |
| `inicio` | DateTimeField | no |  |  |
| `fin` | DateTimeField | sí |  |  |
| `exitosa` | BooleanField | no |  |  |
| `filas` | JSONField | no |  |  |
| `error` | CharField(500) | no |  |  |

## 5. Roll-up y drill-down en cada visualización

- **Tiempo:** día → semana → mes → trimestre → semestre → año → todo el período, sobre `dw_dim_fecha`. Cada gráfico de tiempo tiene su selector «Agrupar por» y clic en un período para bajar a su detalle (acota el período). Las proyecciones admiten semana o mes.
- **Categorías:** cada gráfico y cada indicador declara una o más jerarquías (tabla de abajo). El Director/a sube (▲) o baja (▼) un nivel, elige otra jerarquía con «Ver por», o hace clic en un miembro para bajar solo dentro de él (la ruta queda en la miga de pan).
- **Qué se guarda:** subir y bajar sin elegir un miembro ni acotar el período se guarda como preferencia (entre sesiones). La exploración con clic o período acotado es pasajera.
- **Conservación del total:** al subir o bajar de nivel el total no cambia (un test lo verifica); lo único que cambia es qué celdas se ocultan por tener menos de 5 casos.
- **No medibles por ahora** (rotulados en pantalla, sin jerarquía): flujo entre estados, tasa por obra social y fallos de integración.

Jerarquías disponibles: geografía, patología, circuito del estudio (estado/etapa/fase), edad, médico, transportista, forma de pago, cuotas, clasificación de variantes, muestra, lote, hora, tramos, bandeja, avisos, cupones y otras. La lista completa, con sus niveles, y el catálogo gráfico por gráfico están a continuación (generados desde el código).

### Gráficos

| Gráfico | Tiempo | Jerarquías de categorías (de lo más fino a Total) |
|---|---|---|
| `estudios.serie` | sí | Patología: Patología → Grupo bioquímico → Familia → Total<br>Geografía: Centro → Provincia → Región → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total |
| `estudios.por_estado` | — | Circuito del estudio: Estado → Etapa → Fase → Total<br>Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total |
| `estudios.por_etapa` | — | Circuito del estudio: Estado → Etapa → Fase → Total |
| `estudios.proxima_accion` | — | Próxima acción: Acción → Responsable → Total |
| `estudios.pendiente_mas_antiguo` | — | Próxima acción: Acción → Responsable → Total |
| `estudios.tramos` | — | Tramo del circuito: Tramo → Fase → Total |
| `estudios.flujo` | — | —  (no medible por ahora) |
| `ingresos.serie` | sí | Forma de pago: Medio de pago → Vía → Total<br>Cuotas: Cuotas → Plazo → Modalidad → Total<br>Médico tratante: Médico → Especialidad → Total |
| `ingresos.medios_pago` | — | Forma de pago: Medio de pago → Vía → Total<br>Cuotas: Cuotas → Plazo → Modalidad → Total |
| `ingresos.decisiones_os` | — | Decisión: Decisión → Total |
| `ingresos.conversion` | — | Presupuesto: Situación → Total |
| `ingresos.cuotas` | — | Cuotas: Cuotas → Plazo → Modalidad → Total<br>Forma de pago: Medio de pago → Vía → Total |
| `ingresos.tasa_por_os` | — | —  (no medible por ahora) |
| `clinica.por_patologia` | — | Patología: Patología → Grupo bioquímico → Familia → Total |
| `clinica.evolucion` | sí | Patología: Patología → Grupo bioquímico → Familia → Total<br>Patología sospechada: Patología → Grupo bioquímico → Familia → Total |
| `clinica.positivos_por_patologia` | — | Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total |
| `clinica.clasificacion_variantes` | — | Clasificación de variantes: Clasificación → Grupo → Total |
| `clinica.tipo_sospecha` | — | Tipo de sospecha: Tipo de sospecha → Total<br>Edad del paciente: Rango etario → Grupo etario → Total |
| `clinica.sintomas` | — | Síntoma: Síntoma → Rol en el catálogo → Total |
| `extracciones.muestras_por_centro` | sí | Geografía: Centro → Provincia → Región → Total |
| `extracciones.turnos_proximos` | — | Geografía: Centro → Provincia → Región → Total<br>Horario: Hora → Franja → Total |
| `extracciones.menos_2ml_por_centro` | — | Geografía: Centro → Provincia → Región → Total |
| `extracciones.ocupacion_por_centro` | — | Geografía: Centro → Provincia → Región → Total |
| `extracciones.ausentismo_por_centro` | — | Geografía: Centro → Provincia → Región → Total<br>Horario: Hora → Franja → Total |
| `extracciones.demanda_dia` | — | Geografía: Centro → Provincia → Región → Total |
| `extracciones.demanda_hora` | — | Horario: Hora → Franja → Total<br>Geografía: Centro → Provincia → Región → Total |
| `logistica.muestras_por_estado` | — | Situación de la muestra: Estado logístico → Ubicación → Total<br>Geografía: Centro → Provincia → Región → Total<br>Transportista: Transportista → Provincia → Región → Total |
| `logistica.lotes_por_etapa` | — | Etapa del lote: Etapa → Fase del envío → Total |
| `logistica.completos` | — | Completitud del lote: Completitud → Total |
| `logistica.lotes_en_el_tiempo` | sí | Completitud del lote: Completitud → Total |
| `logistica.avance_ordenes` | — | Transportista: Transportista → Provincia → Región → Total |
| `logistica.traslado` | — | Geografía: Centro → Provincia → Región → Total<br>Transportista: Transportista → Provincia → Región → Total |
| `bioinformatica.antiguedad_backlog` | — | Antigüedad: Rango de días → Respecto del umbral → Total |
| `bioinformatica.carga` | — | Bioinformático: Bioinformático → Total |
| `bioinformatica.flujo_semanal` | sí | solo tiempo |
| `medicos.pacientes_nuevos` | sí | Edad del paciente: Rango etario → Grupo etario → Total<br>Geografía: Centro → Provincia → Región → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tipo de sospecha: Tipo de sospecha → Total |
| `medicos.ranking` | — | Médico tratante: Médico → Especialidad → Total |
| `medicos.catalogo` | — | Patología: Patología → Grupo bioquímico → Familia → Total |
| `medicos.cupones` | — | Situación del cupón: Estado → Situación → Total<br>Descuento del cupón: Banda de descuento → Total<br>Médico tratante: Médico → Especialidad → Total |
| `sistema.usuarios_por_rol` | — | Usuarios: Rol → Tipo de usuario → Total |
| `sistema.bandeja` | — | Bandeja: Grupo → Área → Total |
| `sistema.avisos` | sí | Avisos: Evento → Proceso → Total<br>Usuarios: Rol → Tipo de usuario → Total<br>Canal: Canal → Total |
| `sistema.fallos_integracion` | — | —  (no medible por ahora) |
| `proyecciones.ingresos` | sí | solo tiempo |
| `proyecciones.informados` | sí | solo tiempo |
| `proyecciones.altas` | sí | solo tiempo |
| `proyecciones.turnos` | sí | solo tiempo |
| `proyecciones.lotes` | — | Lote abierto: Lote → Total |

### Indicadores (tarjetas)

| Indicador | Se desglosa por |
|---|---|
| `estudios.altas` — Estudios solicitados | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `estudios.informados` — Estudios informados | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `estudios.pct_informados` — Porcentaje de estudios informados | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `estudios.alta_a_informe` — Tiempo de alta a informado | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `estudios.estancados` — Estudios estancados | Circuito del estudio: Estado → Etapa → Fase → Total<br>Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Próxima acción: Acción → Responsable → Total |
| `ingresos.recaudado` — Dinero recaudado | Forma de pago: Medio de pago → Vía → Total<br>Cuotas: Cuotas → Plazo → Modalidad → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `ingresos.ticket_promedio` — Ticket promedio | Forma de pago: Medio de pago → Vía → Total<br>Cuotas: Cuotas → Plazo → Modalidad → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `ingresos.tasa_autorizacion` — Tasa de autorización de obras sociales | Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `clinica.tasa_positivos` — Tasa de resultado positivo | Patología: Patología → Grupo bioquímico → Familia → Total<br>Edad del paciente: Rango etario → Grupo etario → Total<br>Geografía: Centro → Provincia → Región → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `clinica.pompe_urgente` — Pompe urgente | Geografía: Centro → Provincia → Región → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `extracciones.menos_2ml` — Muestras con menos de 2 ml | Geografía: Centro → Provincia → Región → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `extracciones.ocupacion` — Ocupación de la agenda | Geografía: Centro → Provincia → Región → Total |
| `extracciones.inasistencia` — Tasa de inasistencia | Geografía: Centro → Provincia → Región → Total<br>Horario: Hora → Franja → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `logistica.lotes_abiertos` — Lotes abiertos | Completitud del lote: Completitud → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `logistica.lote_mas_antiguo` — Antigüedad del lote abierto más viejo | Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `bioinformatica.backlog` — Estudios sin tomar | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `bioinformatica.pompe_pendiente` — Pompe urgente pendiente | Geografía: Centro → Provincia → Región → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `bioinformatica.toma_a_informe` — Tiempo de toma a informe | Bioinformático: Bioinformático → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `medicos.activos` — Médicos activos | Médico tratante: Médico → Especialidad → Total<br>Geografía: Centro → Provincia → Región → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `medicos.nuevos` — Médicos nuevos | Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `medicos.pct_cupones_usados` — Uso de cupones | Descuento del cupón: Banda de descuento → Total<br>Médico tratante: Médico → Especialidad → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `sistema.conciliacion_fedex` — Retiros de FedEx por conciliar | Etapa del lote: Etapa → Fase del envío → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `sistema.conciliacion_ministerio` — Envíos al Ministerio por conciliar | Etapa del lote: Etapa → Fase del envío → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `sistema.sin_primer_acceso` — Cuentas sin primer acceso | Usuarios: Rol → Tipo de usuario → Total<br>Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `proyecciones.ingresos_proximo` — Recaudación estimada del próximo mes | Forma de pago: Medio de pago → Vía → Total |
| `proyecciones.pipeline` — Ingreso potencial de presupuestos sin pagar | Tiempo: Mes → Trimestre → Semestre → Año → Total |
| `proyecciones.dias_backlog` — Días estimados para vaciar el backlog | Geografía: Centro → Provincia → Región → Total<br>Patología: Patología → Grupo bioquímico → Familia → Total |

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
- **Resultado** (`resultado`): Resultado → Total
- **Decisión** (`decision`): Decisión → Total
- **Completitud del lote** (`completitud`): Completitud → Total
- **Antigüedad** (`antiguedad`): Rango de días → Respecto del umbral → Total
- **Lote abierto** (`lote_abierto`): Lote → Total
- **Presupuesto** (`presupuesto`): Situación → Total
- **Tiempo** (`tiempo`): Mes → Trimestre → Semestre → Año → Total

## 6. Privacidad

- La supresión de valores chicos (menos de 5) se aplica **después** de agregar en cada nivel, con supresión complementaria para que no se pueda despejar una celda oculta.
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
