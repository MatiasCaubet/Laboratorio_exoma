# Almacén de datos del tablero de la Dirección (esquema estrella)

> **Antecedente (diseño anterior a las jerarquías, 2026-12-06).** No refleja el almacén actual. El diseño vigente está en [INFORME_TABLERO_ALMACEN.md](INFORME_TABLERO_ALMACEN.md) y en `almacen_explicado.html`.

**Versión:** 1.0 · **Fecha:** 2026-12-06 · **Estado:** implementado en la rama `feature/tablero-director`.

**Origen:**
- Instrucción del usuario del 2026-12-06, decisión del proyecto: el apartado de visualizaciones se arma sobre una arquitectura estrella y un almacén de datos que consume de la base original, para que la lectura y el armado de las pantallas sean más eficientes. El usuario dio libertad de criterio para el armado, siempre que permita **niveles de agregación** por pestaña y, cuando aplique, por gráfico.
- Todo el diseño es **criterio técnico derivado** (no es una decisión del PO) que implementa D-41.
- Código: `sistema/app/almacen/`. Plan: `app/plans/features/metricas/plan-tablero-director.md`.

---

## 1. Arquitectura

```mermaid
flowchart LR
    subgraph Operativa["Base operativa del core (solo lectura para el ETL)"]
        E[Estudio · CambioDeEstado · Informe]
        P[Paciente · Diagnóstico presuntivo · Síntomas]
        G[Presupuesto · Pago · Autorización · Cupón]
        X[Turno · Muestra · Centro · Provincia]
        L[Sample set · Orden del día · Recorre]
        U[Usuario · Aviso · Bandeja]
    end
    ETL["ETL · almacen/etl.py<br/>extraer → transformar → cargar<br/>(una transacción, reemplazo completo)"]
    subgraph DW["Almacén de datos · tablas dw_*<br/>(misma base o ALMACEN_DATABASE_URL)"]
        D[Dimensiones]
        H[Hechos]
        A[Agregados diarios]
        C[Registro de cargas]
    end
    API["API /api/metricas<br/>(solo Director/a, solo agregados,<br/>supresión &lt; 5)"]
    UI["Tablero · React + charts de shadcn<br/>niveles por pestaña y por gráfico"]
    E & P & G & X & L & U --> ETL --> D & H & A & C
    D & H & A --> API --> UI
    T1([Comando actualizar_almacen<br/>tarea programada]) --> ETL
    T2([Botón «Actualizar datos»]) --> ETL
    T3([Primer uso: almacén vacío]) --> ETL
```

**Cómo funciona:**
- **Una sola dirección.** El ETL lee la base operativa y escribe solo en las tablas `dw_*`. El tablero lee solo el almacén. Ninguna pantalla operativa ni la bandeja del Administrativo (D-17) leen del almacén.
- **Carga completa con reemplazo, en una transacción:** se vacían las tablas y se vuelven a llenar. Así una corrección o un borrado en la base operativa llega al almacén en la carga siguiente y no quedan filas huérfanas. Si la carga falla, el almacén queda como estaba y la falla se registra en `dw_carga`. Con el volumen de demo (180 estudios) carga unas 5.000 filas en 0,4 s.
- **Cuándo se carga:**
  - con el comando `poetry run python manage.py actualizar_almacen`, pensado para una tarea programada;
  - con el botón «Actualizar datos» del tablero, que solo reemplaza tablas `dw_*` y no toca entidades del dominio (interpretación del equipo, ver D-41);
  - automáticamente, la primera vez que se usa con el almacén vacío.
- **Frescura:** cada pestaña muestra «Datos al dd/mm/aaaa hh:mm». Si la carga tiene más de `ALMACEN_VIGENCIA_MINUTOS` (60 por defecto), aparece el aviso «Puede estar desactualizado». La «próxima acción», las antigüedades y Pompe urgente (hoy) se calculan respecto del momento de la carga, no de «ahora».
- **Base aparte, opcional:** con `ALMACEN_DATABASE_URL`, el router `almacen/router.py` manda las tablas `dw_*` a esa base, que se migra con `migrate --database=almacen`; sin la variable, quedan en la base por defecto. Con base aparte, la transacción cubre solo el almacén: las lecturas de la base operativa no comparten una misma instantánea y pueden mezclar momentos si hay escrituras durante la carga (aceptable para un tablero).
- **Cargas serializadas:** un advisory lock de PostgreSQL dentro de la transacción impide dos cargas a la vez (primer uso con varias pestañas, botón y tarea programada). En el primer uso, las consultas simultáneas esperan y reutilizan la carga recién hecha.

---

## 2. Modelo estrella

### 2.1 Estrella central: Estudio

```mermaid
erDiagram
    DIM_FECHA ||--o{ HECHO_ESTUDIO : "fecha_alta, fecha_presupuesto, fecha_primer_turno, fecha_muestra, fecha_envio_facility, fecha_datos_crudos, fecha_toma, fecha_informe"
    DIM_ESTADO ||--o{ HECHO_ESTUDIO : estado
    DIM_PERSONAL ||--o{ HECHO_ESTUDIO : "medico, bioinformatico"
    DIM_CENTRO ||--o{ HECHO_ESTUDIO : centro
    HECHO_ESTUDIO ||--o{ PUENTE_ESTUDIO_PATOLOGIA : investiga
    DIM_PATOLOGIA ||--o{ PUENTE_ESTUDIO_PATOLOGIA : patologia
    DIM_PERSONAL ||--o{ PUENTE_MEDICO_ESPECIALIDAD : declara

    DIM_FECHA {
        int id_fecha PK "aaaammdd"
        date fecha
        int anio
        int trimestre
        int mes
        date semana_inicio
        int dia_semana
        bool es_habil
        bool es_feriado
    }
    DIM_ESTADO {
        string estado PK "valores exactos de EstadoEstudio"
        string etapa "Administración y pago … Informado"
        int orden
    }
    DIM_PERSONAL {
        int id_personal PK
        string nombre "Apellido, Nombre (solo personal)"
        string rol
        string especialidad "primera declarada"
        int fecha_alta FK
    }
    DIM_CENTRO {
        int id_centro PK
        string nombre "corto, sin dirección"
        string provincia
    }
    DIM_PATOLOGIA {
        int id_patologia PK
        string nombre
    }
    HECHO_ESTUDIO {
        string resultado
        string modalidad
        string tipo_sospecha
        bool pompe_urgente_alta
        bool pompe_urgente_hoy
        float dias_alta_turno
        float dias_alta_informe
        float dias_envio_datos
        float dias_datos_toma
        float dias_toma_informe
        float dias_en_estado
        int retornos_a_pago
        int remuestreos
        string accion "próxima acción derivada"
        string responsable
    }
    PUENTE_ESTUDIO_PATOLOGIA {
        int estudio FK
        int patologia FK
    }
    PUENTE_MEDICO_ESPECIALIDAD {
        int personal FK
        string especialidad
    }
```

`HECHO_ESTUDIO` es un **snapshot acumulativo**: una fila por Estudio, con la fecha de cada hito y las duraciones ya calculadas. Cada hito guarda su **primera** ocurrencia. Los reingresos (retornos a pago por D-16 y remuestreos de P-14) quedan en `retornos_a_pago` y `remuestreos`, y se apoyan en criterios provisorios.

### 2.2 Estrellas de economía, extracciones y logística

```mermaid
erDiagram
    DIM_FECHA ||--o{ HECHO_PAGO : fecha
    DIM_PERSONAL ||--o{ HECHO_PAGO : medico
    DIM_FECHA ||--o{ HECHO_AUTORIZACION : fecha
    DIM_FECHA ||--o{ HECHO_PRESUPUESTO : fecha
    DIM_FECHA ||--o{ HECHO_TURNO : "fecha, fecha_reserva"
    DIM_CENTRO ||--o{ HECHO_TURNO : centro
    DIM_FECHA ||--o{ HECHO_MUESTRA : "fecha_toma, fecha_llegada"
    DIM_CENTRO ||--o{ HECHO_MUESTRA : centro
    DIM_PERSONAL ||--o{ HECHO_MUESTRA : transportista
    DIM_FECHA ||--o{ HECHO_LOTE : "fecha_creacion, fecha_listo"
    DIM_FECHA ||--o{ HECHO_ORDEN : fecha
    DIM_PERSONAL ||--o{ HECHO_ORDEN : transportista
    DIM_FECHA ||--o{ HECHO_TRAMO : fecha_fin
    DIM_PERSONAL ||--o{ HECHO_CUPON : medico

    HECHO_PAGO {
        string medio
        decimal importe_neto "USD, neto de cupón"
        int cuotas
        bool con_cupon
    }
    HECHO_AUTORIZACION {
        string resultado
        bool es_ultima
    }
    HECHO_PRESUPUESTO {
        decimal importe
        bool habilitado
        float dias_hasta_habilitacion
        bool en_pipeline
    }
    HECHO_TURNO {
        int hora
        bool cancelado
        bool inasistencia
        float dias_espera
    }
    HECHO_MUESTRA {
        string estado_logistico
        decimal volumen_ml
        bool insuficiente
        float dias_traslado
        float dias_turno_recogida
    }
    HECHO_LOTE {
        int cantidad
        bool abierto
        bool completo
        string etapa
        float dias_abierto
        bool conciliar_fedex
        bool conciliar_ministerio
    }
    HECHO_ORDEN {
        int centros
        int recogidas
        int entregadas
    }
    HECHO_TRAMO {
        string tramo
        int orden
        float dias
    }
    HECHO_CUPON {
        string estado
        bool vencido
    }
```

### 2.3 Clínica, sistema y agregados diarios

```mermaid
erDiagram
    DIM_FECHA ||--o{ HECHO_PACIENTE : fecha_alta
    DIM_PERSONAL ||--o{ HECHO_PACIENTE : medico_alta
    DIM_FECHA ||--o{ HECHO_PRESUNTIVO : fecha_alta
    DIM_PATOLOGIA ||--o{ HECHO_PRESUNTIVO : patologia
    DIM_FECHA ||--o{ HECHO_SINTOMA : fecha_alta
    DIM_FECHA ||--o{ HECHO_VARIANTE : "fecha del informe"
    DIM_PATOLOGIA ||--o{ HECHO_CATALOGO : patologia
    DIM_FECHA ||--o{ HECHO_AVISO : fecha
    DIM_FECHA ||--o{ HECHO_USUARIO : fecha_alta
    DIM_FECHA ||--o{ AGG_ESTUDIOS_DIA : fecha
    DIM_FECHA ||--o{ AGG_INGRESOS_DIA : fecha
    DIM_FECHA ||--o{ AGG_MUESTRAS_DIA : fecha
    DIM_CENTRO ||--o{ AGG_MUESTRAS_DIA : centro
    DIM_FECHA ||--o{ AGG_TURNOS_DIA : fecha
    DIM_CENTRO ||--o{ AGG_TURNOS_DIA : centro

    HECHO_PACIENTE {
        string tipo_sospecha
    }
    HECHO_PRESUNTIVO {
        int patologia FK "sin clave del Paciente"
    }
    HECHO_SINTOMA {
        string sintoma "sin clave del Paciente"
    }
    HECHO_VARIANTE {
        string clasificacion "sin clave del Estudio"
    }
    HECHO_CATALOGO {
        int cardinales
        int secundarios
        int genes
    }
    HECHO_AVISO {
        string evento
        string canal
        string rol_destinatario
    }
    HECHO_USUARIO {
        string rol
        float dias_desde_ultimo_acceso
        bool sin_primer_acceso
    }
    HECHO_BANDEJA {
        string grupo
        int cantidad
    }
    AGG_ESTUDIOS_DIA {
        int solicitados
        int informados
        int datos_crudos
    }
    AGG_INGRESOS_DIA {
        string medio
        int pagos
        decimal monto
    }
    AGG_MUESTRAS_DIA {
        int muestras
        int con_volumen
        int insuficientes
    }
    AGG_TURNOS_DIA {
        int turnos
        int cancelados
        int inasistencias
    }
    CARGA {
        datetime inicio
        datetime fin
        bool exitosa
        json filas
    }
```

### 2.4 Catálogo de tablas

| Tabla | Tipo | Grano (una fila por…) | Uso principal |
|---|---|---|---|
| `dw_dim_fecha` | Dimensión | día; desde el primer dato o 730 días atrás hasta 180 días adelante | Jerarquía de tiempo: día → semana → mes → trimestre → año; días hábiles |
| `dw_dim_patologia` | Dimensión | Patología | Cortes clínicos |
| `dw_dim_centro` | Dimensión | Centro de extracción | Jerarquía centro → provincia |
| `dw_dim_personal` + `dw_puente_medico_especialidad` | Dimensión + puente | Usuario que no es Paciente; especialidad declarada | Jerarquía médico → especialidad (se usa la primera especialidad declarada) |
| `dw_dim_estado` | Dimensión | estado del Estudio | Jerarquía estado → etapa (las etapas no son estados de dominio) |
| `dw_hecho_estudio` + `dw_puente_estudio_patologia` | Hecho (snapshot acumulativo) | Estudio | Circuito, tiempos, próxima acción, resultado |
| `dw_hecho_tramo` | Hecho | tramo terminado del circuito | Mediana y p90 por tramo |
| `dw_hecho_paciente`, `dw_hecho_presuntivo`, `dw_hecho_sintoma` | Hechos | Paciente / diagnóstico presuntivo / síntoma registrado | Altas, sospechas y síntomas |
| `dw_hecho_presupuesto`, `dw_hecho_pago`, `dw_hecho_autorizacion`, `dw_hecho_cupon` | Hechos | Presupuesto / Pago / decisión / Cupón | Ingresos, conversión, ingreso potencial y autorizaciones |
| `dw_hecho_turno`, `dw_hecho_muestra` | Hechos | Turno / Muestra | Agenda, ausentismo, volumen y traslado |
| `dw_hecho_lote`, `dw_hecho_orden` | Hechos | Sample set / Orden del día | Lotes, etapas, conciliación y avance de recorridos |
| `dw_hecho_variante`, `dw_hecho_catalogo` | Hechos | Variante registrada / Patología del catálogo | Clasificación y cobertura del catálogo |
| `dw_hecho_aviso`, `dw_hecho_usuario`, `dw_hecho_bandeja` | Hechos | Aviso / cuenta / grupo de la bandeja | Uso del sistema |
| `dw_agg_estudios_dia`, `dw_agg_ingresos_dia`, `dw_agg_muestras_dia`, `dw_agg_turnos_dia` | Agregados | día (× medio de pago o × centro) | Series de tiempo de cualquier nivel, ya sumadas |
| `dw_carga` | Control | ejecución del ETL | Frescura, auditoría de cargas y errores |

---

## 3. Niveles de agregación

### 3.1 Cómo se calculan

- **Tiempo:** cada hecho y cada agregado se une a `dw_dim_fecha` y se agrupa por los atributos del nivel:

  | Nivel | Agrupa por |
  |---|---|
  | Día | `fecha` |
  | Semana | `semana_inicio` |
  | Mes | `anio`, `mes` |
  | Trimestre | `anio`, `trimestre` |
  | Año | `anio` |

  Las cubetas sin datos igual aparecen, con cero. Las series usan los **agregados diarios**, así que subir de nivel es solo sumar (`almacen/consultas.py::serie`).
- **Niveles válidos:** se ofrecen solo los que dan entre 1 y 400 períodos para el rango elegido (`niveles_validos`); pedir otro devuelve 422. Sin elegir, el nivel es automático: hasta 31 días, día; hasta 184, semana; hasta 731, mes; más, trimestre.
- **Categoría:** se sube por la jerarquía de cada dimensión: centro → provincia, estado → etapa, médico → especialidad, total → medio de pago.
- **Privacidad:** la supresión de valores chicos (menos de 5) y la complementaria se aplican **después** de agregar y del lado del servidor (`metricas/privacidad.py`), en cada nivel, a los conteos cruzados con un atributo clínico, demográfico o con el médico (por ejemplo patología × período). Las series sin atributo clínico (solicitados, informados, pacientes nuevos, recaudación) no se suprimen, igual que en el criterio técnico de D-41. La supresión complementaria se calcula sobre toda la jerarquía y sus períodos (`privacidad.proteger_jerarquia`), para que no se pueda despejar un valor restando entre niveles ni cruzando la serie en el tiempo con la vista sin tiempo. Si no hay con qué complementar, se retiene todo, ceros incluidos. El detalle y los límites conocidos están en `INFORME_TABLERO_ALMACEN.md` §6.
- **Riesgo conocido:** comparar el mismo cruce a distintos niveles (por ejemplo un trimestre contra sus meses) puede acotar valores ocultos. Para reducirlo, `clinica.evolucion` solo admite mes, trimestre y año. El riesgo residual queda registrado junto con la zona 23.

### 3.2 Por pestaña y por gráfico

- **Nivel de la pestaña:** «Agrupar la pestaña por» es un control segmentado (Día, Semana, Mes, Trimestre, Año) y afecta a todos los gráficos de tiempo de esa pestaña.
- **Nivel propio de un gráfico:** cada gráfico que lo admite tiene sus selectores «Agrupar por», con la opción «Igual que la pestaña», y «Ver por».
  - El nivel propio se guarda en la preferencia del Director/a (`PreferenciaTablero.niveles`) con `PUT /api/metricas/graficos/{clave}/nivel`.
  - Ese endpoint devuelve solo el gráfico recalculado, sin recargar la pestaña.

| Pestaña | Nivel de pestaña (tiempo) | Gráficos con nivel propio |
|---|---|---|
| Estudios | Día a año | «Estudios realizados en el tiempo» (tiempo); «Estudios por estado» (estado / etapa) |
| Ingresos | Día a año | «Recaudación en el tiempo» (tiempo; total / medio de pago) |
| Clínica | Mes, trimestre o año | «Estudios por patología en el tiempo» (tiempo; investigados / presuntivos, con supresión en filas y columnas) |
| Extracciones | Día a año | «Muestras tomadas por centro» (tiempo; centro / provincia); «Muestras con menos de 2 ml», «Ocupación de la agenda» e «Inasistencias y cancelaciones» (centro / provincia) |
| Logística | Día a año | «Lotes enviados en el tiempo» (tiempo); «Tiempo de traslado» (provincia / centro) |
| Bioinformática | Día a año | «Datos crudos recibidos e informes publicados» (tiempo) |
| Médicos y catálogo | Día a año | «Pacientes nuevos» (tiempo); «Estudios por médico o especialidad» (médico / especialidad) |
| Sistema | Día a año | «Avisos enviados» (tiempo; evento / canal / rol destinatario) |
| Proyecciones | Semana o mes (historial de 12 períodos y horizonte de 4 semanas o 3 meses) | «Proyección de recaudación», «de estudios informados» y «de estudios solicitados» (semana / mes); «Demanda de turnos» fija por semana |

- Todas las pestañas ofrecen un nivel de tiempo. Las métricas que son foto de la última carga (estados actuales, lotes por etapa, usuarios, bandeja) lo aclaran en su propia nota y no dependen del nivel.
- El nivel de la pestaña es propio de cada período: al cambiar el período vuelve al automático, para que un nivel que ya no vale para el rango nuevo no deje la pestaña sin datos. Si una consulta falla por el nivel, el tablero ofrece «Volver al nivel automático».

---

## 3.3 Tipo de gráfico, visibilidad y tarjetas propias (2026-12-06)

- **Tipo de gráfico (lo decide el servidor):** lo temporal (eje período, día de la semana u hora del día) va en línea de tiempo. Dona, torta y treemap solo se usan cuando las categorías son partes excluyentes de un total; los conteos donde un caso entra en varias categorías (síntomas, médicos por especialidad) o que mezclan universos (decisiones de obra social) quedan en barras. Las distribuciones con hasta 5 categorías van en dona o torta, y el Director/a elige la forma en el propio gráfico. Con más de 5 categorías van en treemap. Una categoría oculta por privacidad cuenta como categoría, pero no se dibuja ni se deduce del total.
- **Visibilidad y preferencias:** `PreferenciaTablero.ocultos` guarda las métricas desactivadas y `niveles_pestana` el nivel de tiempo de cada pestaña. Ocultar una métrica no la quita de Inicio.
- **Tarjetas propias de Inicio:** son una medida del almacén (Estudios solicitados o informados, recaudación, pagos, muestras, muestras con menos de 2 ml, turnos, inasistencias, Pacientes nuevos o lotes enviados), con un filtro opcional (patología, centro, provincia o medio de pago, según la medida).
  - Se calculan con las mismas tablas de hechos. No hacen falta claves nuevas de Paciente ni de Estudio.
  - Con filtro por patología rigen las reglas de §3.1 y las de la anotación de D-41: un solo filtro, el período del tablero, la línea por mes, trimestre o año, y el número y la variación ocultos con 1 a 4 casos.

## 4. Qué no se copia y qué sigue pendiente

- **No se copian:** nombres, DNI, fecha de nacimiento ni datos de contacto de Pacientes; Informes, datos crudos, Familiogramas, Información familiar, texto de los Avisos y audio del dictado.
- **Sin clave del Paciente o del Estudio:** síntomas, diagnósticos presuntivos y variantes se guardan sin ella, para que no se puedan reconstruir variantes por Estudio (D-26, D-41) ni sospechas por Paciente (zona 25, P-43).
- **Sin claves del core:** los hechos no guardan la clave natural del Estudio ni del Paciente; el puente de patologías se arma en memoria durante la carga.
- **Nombres del personal:** se guardan los de médicos, bioinformáticos y transportistas para los rankings con supresión. No se muestran tiempos por persona; mostrar desempeño individual queda para que el equipo lo decida.
- **Pendientes:**
  - Retención de las cargas y uso secundario de los datos de salud: **zona 23**. Hoy cada carga reemplaza la anterior y `dw_carga` solo guarda metadatos.
  - Granularidad y métricas ante el PO: **P-15**. Los niveles y umbrales son criterio del equipo.
  - Sin señal entre «En viaje» y «Siendo procesado» (**P-03**): ese tramo no se mide.
  - El paso a «Pendiente de autorización» no deja historial: los tramos administrativos y el flujo entre estados no se miden.

## 5. Verificación

- Tests de `almacen` dentro de `metricas/tests.py` (`AlmacenTests`):
  - carga de dimensiones, hechos y agregados;
  - recarga sin duplicar;
  - ausencia de datos identificatorios de Pacientes en todas las tablas `dw_*`;
  - los cinco niveles de tiempo y el 422 por exceso de períodos;
  - nivel propio por gráfico (persistencia, 422 y 404);
  - recarga solo para el Director/a;
  - PUT de Inicio que conserva los umbrales no enviados.
- Suite completa: 735 tests OK (`metricas`: 48). Concurrencia de cargas verificada en PostgreSQL local (tres cargas simultáneas). Frontend: tsc, lint y build OK.
- Recorrido en Chrome:
  - «Datos al …» y «Actualizar datos»;
  - «Agrupar la pestaña por Mes» en Extracciones;
  - «Ver por Provincia» en «Muestras tomadas por centro», que recalcula solo ese gráfico.
