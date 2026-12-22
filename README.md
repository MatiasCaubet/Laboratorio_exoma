# Sistema Core del Laboratorio de Exoma Clínico — GenomIT

> Sistema de gestión integral para un laboratorio clínico de exoma de La Plata: abarca el alta de pacientes y estudios, la gestión económica, la extracción y logística de muestras, el análisis bioinformático, la emisión de informes y el tablero de métricas de la Dirección.

Trabajo práctico de **TTPS — Opción E: Taller de Desarrollo de Software Guiado por Requerimientos** (Grupo 4).

El proyecto se compone de un **backend** en Django + Django Ninja (`sistema/app/`) que concentra las reglas de dominio, los siete roles de usuario, las integraciones externas y el almacén de datos; y un **frontend** en React + Vite + TypeScript (`sistema/frontend/`) que consume la API con sesión Django y CSRF.

## Tabla de contenido

- [Descripción](#descripcion)
- [Roles de usuario](#roles-de-usuario)
- [Ciclo de vida del estudio](#ciclo-de-vida-del-estudio)
- [Almacén y tablero de Dirección](#almacen-y-tablero-de-direccion)
- [Mapas y logística](#mapas-y-logistica)
- [Tecnologías](#tecnologias)
- [Requisitos previos](#requisitos-previos)
- [Instalación de dependencias](#instalacion-de-dependencias)
- [Configuración](#configuracion)
- [Ejecución del proyecto](#ejecucion-del-proyecto)
- [Uso](#uso)
- [Estructura del Proyecto](#estructura-del-proyecto)
- [Herramientas de desarrollo](#herramientas-de-desarrollo)
- [Testing](#testing)
- [Autores](#autores)

<a id="descripcion"></a>

## Descripción

**GenomIT** modela el circuito completo de un estudio de exoma clínico: el médico tratante da de alta al paciente y al estudio; el paciente gestiona su presupuesto, su cobertura de obra social y su turno de extracción; el administrativo del laboratorio coordina muestras, lotes, autorizaciones y envíos; el transportista recorre los centros de extracción; el bioinformático analiza los datos crudos y emite el informe; el gerente médico administra el catálogo clínico y los cupones; y el director del laboratorio consulta un tablero de métricas agregadas y anonimizadas.

El sistema no es un prototipo aislado de pantallas: las transiciones de estado, los permisos por rol, las validaciones clínicas, la facturación, la logística de lotes y la privacidad del tablero están implementadas como reglas de dominio en el backend, con tests automatizados. Cada módulo externo de la cátedra (SNOMED, CDSS, Bioinformática API, Familiograma, Cupones, Obras sociales, Avisos, Chatbot, Recorridos, FedEx, Feriados) está integrado mediante adaptadores que pueden funcionar en modo **STUB** (simulado, sin red) o **HTTP** (API real).

| Módulo (app Django) | Qué resuelve |
|---|---|
| `usuarios` | Cuentas, los 7 roles, registro de médicos, cambio de contraseña y segundo factor (2FA por correo). |
| `pacientes` | Alta de pacientes, tutores, familiograma, síntomas cardinales/secundarios y patologías investigadas. |
| `estudios` | Alta y seguimiento del estudio, catálogo clínico, estados, reglas clínicas y genes requeridos. |
| `gestion_economica` | Presupuestos, cupones, pagos (Mercado Pago), cobertura y reclamos de obra social, facturación ARCA y plazos. |
| `extracciones` | Centros de extracción, turnos en bloques de 15 minutos, feriados, muestras, inasistencias, aviso del bot y remuestreo. |
| `logistica` | Órdenes del día y recorrido del transportista, recepción de muestras, armado de lotes (`SampleSet`), autorización del Ministerio, sellado, retiro FedEx y tránsito por la Facility. |
| `resultados` | Recepción de datos crudos, análisis bioinformático, variantes, informe PDF y entrega desde la Facility. |
| `notificaciones` | Avisos por correo con reintentos y chatbot de consultas. |
| `metricas` | API del tablero de la Dirección: catálogo de métricas, jerarquías, supresión de datos chicos y proyecciones. |
| `almacen` | Data warehouse en modelo estrella (32 tablas `dw_*`) y proceso ETL desde la base operativa. |
| `simulaciones` | Endpoints de botones de simulación para la demo (aviso de centro, inasistencias, FedEx, Ministerio, plazos, feriados, avisos). |
| `seed` | Comando `cargar_seed` que carga los 46 casos de prueba del laboratorio en una base local vacía. |
| `integraciones` | Adaptadores `protocolo` / `cliente_http` / `stub` para los módulos externos y simuladores internos. |

<a id="roles-de-usuario"></a>

## Roles de usuario

| Rol | Alcance principal |
|---|---|
| **Médico tratante** | Alta de pacientes y estudios, seguimiento de sus estudios, información familiar, cupones. |
| **Paciente** (y tutor) | Presupuesto, solicitud y reclamo de obra social, pago, elección de centro y turno, historial, perfil. |
| **Administrativo** | Bandeja de tareas, presupuestos, muestras recibidas, lotes/envíos, órdenes del día, centros de extracción, tareas del sistema y alta de usuarios. |
| **Bioinformático** | Toma estudios con datos crudos, analiza variantes y emite informes. |
| **Transportista** | Recorrido del día por centro de extracción, registro de recogidas, historial y perfil (layout móvil con navegación inferior). |
| **Gerente médico** | Catálogo clínico (síntomas por patología) y gestión del Módulo de cupones. |
| **Director/a del laboratorio** | Consulta de solo lectura del tablero de métricas; no accede a datos identificatorios. |


<a id="ciclo-de-vida-del-estudio"></a>

## Ciclo de vida del estudio

| # | Estado | Quién actúa | Qué ocurre con el estudio, la muestra y el lote |
|---|---|---|---|
| 1 | **Creado** | Médico tratante | Da de alta el estudio con patologías investigadas, genes requeridos, genes adicionales y síntomas. El estudio queda en `Creado`; todavía no hay muestra ni lote. |
| 2 | **Por pagar** | Médico / Paciente | Si se elige pago particular o queda un saldo a cargo, el estudio pasa a `Por pagar` y se emite presupuesto (USD 500 hasta 5 genes + USD 30 por gen adicional). El paciente paga en línea (Mercado Pago) o presenta obra social. Sin muestra ni lote. |
| 3 | **Pendiente de autorización** | Paciente / obra social | El paciente emite la solicitud a la obra social y el estudio queda `Pendiente de autorización` hasta la decisión. Si la cobertura se rechaza o requiere reclamo, se puede generar un reclamo con PDF. Sin muestra ni lote. |
| 4 | **Turno sacado** | Paciente | Con el pago aprobado o la autorización vigente, el paciente elige centro de extracción y turno (bloques de 15 minutos, días hábiles sin feriados). El estudio pasa a `Turno sacado`. Aún no hay muestra. |
| 5 | **Listo para retirar** | Administrativo / centro de extracción | Se registra la extracción con el volumen obtenido (en desarrollo se simula el aviso del bot). Se crea la `Muestra` en estado logístico `Listo para retirar` y el estudio pasa a `Listo para retirar`. Si el volumen es menor a 2 ml, la muestra se considera insuficiente y se habilita el remuestreo (ver paso 13). |
| 6 | **En transporte al laboratorio central** | Transportista | En la parada de su Orden del día registra la recogida: la muestra pasa a `En transporte al laboratorio central` y se guardan transportista y fecha de recogida. El estudio permanece en `Listo para retirar`. Todavía no hay lote asignado. |
| 7 | **Recibida y armado / autorización del lote** | Administrativo / core | Al registrarse la llegada, la muestra pasa a `Recibida en laboratorio central` y se asigna al lote abierto más antiguo hasta completar 10 muestras; una muestra con **Pompe urgente** (menor de 4 meses a la fecha de llegada) se envía de inmediato. El lote nace `Abierto (llenándose)` y pasa a `Sin autorización del Ministerio`. El Administrativo reintenta la autorización del Ministerio (simulado internamente); al autorizarse se generan el PDF de autorización y el CSV, y el lote pasa a `Autorizado sin sellar`. |
| 8 | **Lote sellado** | Administrativo | Registra el sellado del lote: pasa a `Sellado sin retiro` (fase Despacho). El lote queda congelado y ya no admite nuevas muestras. |
| 9 | **Retiro programado** | Administrativo (FedEx) | Programa el retiro del lote con FedEx: el lote pasa a `Retiro programado`. El estudio y la muestra aún no cambian de estado ni de ubicación. |
| 10 | **En viaje a la Facility de secuenciación** | Administrativo / FedEx | Al registrarse el retiro («Muestra en viaje» o cuando FedEx informa el retiro), el lote pasa a `En viaje a la Facility`, las muestras a `En viaje a la Facility de secuenciación` y los estudios a `En viaje a la Facility de secuenciación`. |
| 11 | **Siendo procesado en la Facility de secuenciación** | Administrativo | Registra el inicio de la secuenciación («Secuenciación»): lote, muestras y estudios pasan a `Siendo procesado en la Facility de secuenciación`. Las muestras marcadas como inutilizables no avanzan (ver paso 13). |
| 12 | **Datos crudos recibidos desde la Facility de secuenciación** | Administrativo / simulador de Facility | Registra la llegada de los datos crudos del estudio: el estudio pasa a `Datos crudos recibidos desde la Facility de secuenciación`, se guarda el archivo y se avisa a los bioinformáticos. El estudio aparece en la bandeja del bioinformático. |
| 13 | **(Rama) Remuestreo** | Administrativo / Paciente | Aplica en dos situaciones: **(a) insuficiente** (< 2 ml al extraer, con el estudio en `Listo para retirar`) o **(b) inutilizable** informada por la Facility mientras el estudio está `Siendo procesado…` (el Administrativo marca la muestra; es una marca en la `Muestra`, no un estado logístico). Se avisa al paciente y al médico para un remuestreo **sin nuevo cobro**; el paciente reserva un nuevo turno y se genera una nueva muestra, con lo que el estudio pasa (o vuelve) a `Turno sacado`. En el caso de muestra inutilizable el estudio permanece en `Siendo procesado…` hasta la reserva y el lote no se reabre. |
| 14 | **En análisis de un bioinformático** | Bioinformático | Toma el estudio de su bandeja y pasa a `En análisis de un bioinformático`. Consulta variantes con la Bioinformática API (por gen e identificador del grupo), registra variantes y hallazgos, y puede apoyarse en el CDSS y el familiograma. |
| 15 | **Informado** | Bioinformático | Emite el informe con resultado `Positivo` o `Negativo` y las variantes: el estudio pasa a `Informado`, se genera el PDF del informe y se avisa al médico y al paciente. El estudio queda disponible en «Informados» y se refleja en el tablero de la Dirección. |


<a id="almacen-y-tablero-de-direccion"></a>

## Almacén y tablero de Dirección

El tablero de la Dirección (`/director/tablero`, rol **Director/a del laboratorio**) no consulta las tablas operativas del sistema. Lee un **data warehouse** en modelo estrella, poblado por un proceso ETL, y expuesto mediante una API con supresión estadística.

```text
Base operativa ──ETL (carga completa)──▶ tablas dw_* (modelo estrella) ──▶ API /api/metricas ──▶ Tablero (React)
```

- El tablero **nunca lee la base operativa**: solo las tablas `dw_*`.
- El core **no escribe** en las tablas del almacén: únicamente lo hace el ETL.
- La documentación de referencia es `sistema/app/docs/tableros y visualizaciones/MACHETE_ALMACEN.md`, `INFORME_TABLERO_ALMACEN.md`, `almacen_de_datos.md` y `almacen_explicado.html`.

### Esquema estrella: 32 tablas

El almacén se define en `almacen/models.py` y consta de **32 tablas**: 7 dimensiones, 2 puentes, 18 tablas de hechos, 4 agregados diarios y 1 registro de cargas (`dw_carga`).

**Dimensiones (7).** Son las perspectivas conformadas que comparten los hechos y sobre las que se agrupa, filtra y navega:

| Dimensión | Qué representa | Jerarquía / clasificación que incorpora |
|---|---|---|
| `DimFecha` | Un día (clave `aaaammdd`). | Cubre desde el primer dato del core hasta 180 días hacia adelante, para permitir proyecciones y series. |
| `DimPatologia` | Patología investigada. | Patología → grupo bioquímico → familia (enfermedades de depósito lisosomal). |
| `DimCentro` | Centro de extracción. | Provincia → región estadística INDEC; datos del centro y si tiene punto en el mapa. |
| `DimPersonal` | Personal del laboratorio y médicos (no pacientes). | Especialidad principal y relación de especialidades mediante puente. |
| `DimEstado` | Estado del estudio. | Estado (`EstadoEstudio`) → etapa del circuito → fase del laboratorio (ISO 15189). |
| `DimEdad` | Rango etario calculado al momento de la carga. | Rango etario → grupo pediátrico / adulto. **Nunca guarda la fecha de nacimiento.** |
| `DimRol` | Rol de usuario. | Rol → tipo (Pacientes, Médicos tratantes, Personal del laboratorio). |

**Puentes (2).** Resuelven relaciones de muchos a muchos sin duplicar filas en los hechos:

- `PuenteMedicoEspecialidad`: especialidades de cada persona del laboratorio.
- `PuenteEstudioPatologia`: patologías investigadas por cada estudio (un estudio con varias patologías cuenta en cada una).

**Hechos (18).** Cada tabla registra una fila por evento o entidad, con las métricas y claves de dimensión que correspondan. Los granos son:

| Hecho | Grano / qué mide |
|---|---|
| `HechoEstudio` | Un estudio (snapshot acumulativo) con las fechas de cada hito y duraciones ya calculadas. |
| `HechoTramo` | Un tramo terminado del circuito para un estudio, muestra o lote. |
| `HechoPaciente` | Un paciente dado de alta, sin datos identificatorios. |
| `HechoPresuntivo` | Un diagnóstico presuntivo del alta, **sin clave de paciente**. |
| `HechoSintoma` | Un síntoma registrado en el alta, **sin clave de paciente**. |
| `HechoPresupuesto` | Un presupuesto emitido (incluye si está en pipeline). |
| `HechoPago` | Un pago, con importe neto en USD. |
| `HechoAutorizacion` | Una decisión de obra social (marca si es la última del estudio). |
| `HechoTurno` | Un turno de extracción. |
| `HechoMuestra` | Una muestra. |
| `HechoLote` | Un `SampleSet` con su etapa a la fecha de la carga. |
| `HechoOrden` | Una orden del día de un transportista. |
| `HechoVariante` | Una variante registrada, **sin clave de estudio**. |
| `HechoAviso` | Un aviso aceptado por el módulo de avisos, sin texto ni destinatario. |
| `HechoUsuario` | Una cuenta de usuario sin identificarla: rol y actividad a la fecha de carga. |
| `HechoCupon` | Un cupón del Módulo de cupones, reflejo local en su situación actual. |
| `HechoCatalogo` | Una patología del catálogo con su cobertura (cardinal, secundarios y genes). |
| `HechoBandeja` | Un grupo de la bandeja del administrativo (foto de la carga). |

**Agregados diarios (4).** Tablas pre-agregadas por día para acelerar las series y tarjetas más consultadas:

- `AgregadoEstudiosDia`
- `AgregadoIngresosDia`
- `AgregadoMuestrasDia`
- `AgregadoTurnosDia`

**Registro de cargas (1).** `Carga` (tabla `dw_carga`) guarda cada ejecución del ETL: inicio, fin, detalle de filas por tabla y resultado. La API lo usa para informar la última actualización y decidir si los datos están desactualizados.

### Proceso ETL

El ETL vive en `almacen/etl.py` y se dispara de tres formas: con el comando `actualizar_almacen`, con el botón **«Actualizar datos»** del tablero (`POST /api/metricas/almacen/actualizar`) o automáticamente en el primer uso si el almacén no tiene carga.

- **Carga completa de reemplazo total**: dentro de una única transacción reemplaza el contenido de todas las tablas del almacén usando inserciones masivas (`bulk_create`). Si algo falla, no deja el almacén a medio poblar.
- **Extracción y transformación**: `almacen/extraccion.py` lee la base operativa, `almacen/consultas.py` y `almacen/jerarquias.py` clasifican y arman las filas, y `almacen/proxima_accion.py` calcula la próxima acción de los estudios.
- **Vigencia**: `ALMACEN_VIGENCIA_MINUTOS` (60 por defecto) define tras cuántos minutos el tablero avisa que la última carga puede estar desactualizada.
- **Base separada opcional**: por defecto las tablas `dw_*` viven en la misma base que el core. Si se define `ALMACEN_DATABASE_URL`, `almacen/router.py` enruta las escrituras y lecturas del almacén a esa base; en ese caso hay que migrarla con `poetry run python manage.py migrate --database=almacen`.

### Jerarquías, métricas y navegación

Las jerarquías de negocio se construyen en `almacen/jerarquias.py` (clasificaciones de referencia derivadas, con fuente externa y sin cambiar reglas de dominio) y se exponen en `metricas/jerarquias.py` para permitir **roll-up** (subir de nivel) y **drill-down** (bajar al detalle) en todos los gráficos:

- **Geografía (INDEC)**: provincia → región estadística (Gran Buenos Aires, Pampeana, Noroeste, Noreste, Cuyo, Patagonia).
- **Patologías**: patología → grupo bioquímico (esfingolipidosis, glucogenosis, mucopolisacaridosis) → familia de enfermedades de depósito lisosomal.
- **Circuito del estudio**: estado → etapa del circuito → fase preanalítica, analítica o postanalítica (vocabulario de la norma **ISO 15189**).
- **Variantes**: categorías **ACMG/AMP** agrupadas en patogénicas, inciertas y benignas.
- **Edad**: rangos etarios con corte en 4 meses (Pompe urgente, D-08) y 18 años (Tutor).
- **Lotes**: etapa del lote → fase operativa (Armado del lote, Autorización, Despacho).
- Cualquier valor desconocido cae en «Sin clasificar»: la carga nunca falla por una clasificación faltante.

El catálogo de métricas (`metricas/catalogo.py`) se organiza en 9 pestañas: **Estudios**, **Ingresos**, **Clínica**, **Extracciones**, **Logística**, **Bioinformática**, **Médicos**, **Sistema** y **Proyecciones**. El director puede configurar sus propias tarjetas (hasta 8), guardar preferencias, filtrar por los ejes disponibles, exportar lo que muestra la pantalla y ver **proyecciones lineales** cuando hay al menos 4 períodos de historia.


<a id="mapas-y-logistica"></a>

## Mapas y logística

Los mapas se implementan con **Leaflet 1.9** y  **OpenStreetMap**, sin proveedor de geocodificación ni clave de mapas:

| Componente | Dónde se usa | Qué hace |
|---|---|---|
| `components/extracciones/MapaCentros.tsx` | Turno del paciente (`/paciente/turno`) | Muestra los centros de extracción con coordenadas y permite elegir uno haciendo clic en el mapa o en la lista. |
| `components/extracciones/MapaElegirPunto.tsx` | Centros del administrativo (`/admin/centros`) | Permite fijar el punto de un centro haciendo clic en el mapa o escribiendo latitud y longitud. No geocodifica direcciones. |
| `components/logistica/MapaRecorrido.tsx` | Recorrido del transportista (`/transportista/recorrido`) y órdenes del día del administrativo (`/admin/ordenes-del-dia`) | Dibuja las paradas de la orden, el laboratorio central como inicio/fin y avisa si la optimización fue simulada o si el orden se calculó por cercanía. |

Reglas logísticas asociadas:

- **Orden del día**: un transportista tiene como máximo una orden sin cerrar; las órdenes duran hasta varios días, se arman de lunes a viernes (sin feriados) y solo incluyen centros de la provincia del transportista.
- **Optimización**: el orden de las paradas puede venir del servicio de **Recorridos** (`INTEGRACION_RECORRIDOS_MODO=http`) o calcularse localmente por cercanía al laboratorio central (`logistica/recorrido.py`, vecino más cercano con distancia haversine). La orden estimada localmente queda marcada con `orden_por_cercania`.
- **Edición**: el administrativo puede reordenar, agregar o quitar centros de una orden aún no fija con motivo obligatorio; queda auditado en `CambioOrdenDelDia` .
- **Laboratorio central**: su posición se configura con `DJANGO_LABORATORIO_LAT` y `DJANGO_LABORATORIO_LON` (por defecto, La Plata: `-34.921704`, `-57.941012`).
- **FedEx**: programa el retiro de los lotes sellados y permite consultar su seguimiento, pero no aporta geometría ni rutas al mapa. Las llamadas se hacen desde el backend.

<a id="tecnologias"></a>

## Tecnologías

### Backend (`sistema/app/`)

| Tecnología | Versión / uso |
|---|---|
| **Python** | `>=3.12` (definido en `pyproject.toml`). |
| **Django** | `>=6.1.2,<7.0` (ORM, migraciones, admin, sesiones, CSRF, comandos de management). |
| **Django Ninja** | `>=1.7.1,<2.0` (API REST tipada con Pydantic y documentación OpenAPI/Swagger). |
| **PostgreSQL** (`psycopg[binary]`) | `>=3.1,<4.0`, base de producción o desarrollo compartido. |
| **SQLite** | Base local por defecto si `DATABASE_URL` está vacía (`db.sqlite3`). |
| **dj-database-url** | `>=2.0,<3.0`, interpreta `DATABASE_URL` y `ALMACEN_DATABASE_URL`. |
| **python-dotenv** | `>=1.2.4,<2.0`, carga `.env.local` y `.env`. |
| **httpx** | `>=0.27,<1.0`, cliente HTTP para las integraciones reales. |
| **cryptography** | `>=50.0.2,<51.0.0`, firma/criptografía para la facturación ARCA. |
| **APScheduler** | `>=3.10,<4.0`, tareas programadas de logística. |
| **Poetry** | `poetry-core >=2.0`, gestor de dependencias y entorno virtual. |
| **pytest + pytest-django** | `pytest-django >=4.14,<5`, pruebas automatizadas (grupo `dev`). |
| **Generador de PDF propio** (`config/pdf.py`, `resultados/pdf.py`) | Generación de PDFs de presupuestos, reclamos, autorizaciones e informes sin dependencias externas (PDF 1.4 de texto plano). |

### Frontend (`sistema/frontend/`)

| Tecnología | Versión / uso |
|---|---|
| **React** | `19.3` + `react-dom`. |
| **Vite** | `8.3` con `@vitejs/plugin-react` y proxy `/api` hacia el backend. |
| **TypeScript** | `5.6` (scripts `typecheck` y build con `tsc -b`). |
| **React Router** | `7.18` (`react-router-dom`) con guards por rol. |
| **TanStack Query** | `5.108` para estado del servidor, caché y mutaciones. |
| **Tailwind CSS** | `4.3` con `@tailwindcss/vite`. |
| **shadcn/ui + Radix UI** | Primitivos del sistema en `src/components/ui/` y paquete `radix-ui`; tokens de diseño GenomIT en `src/styles/tokens.css`. |
| **Recharts** | `3.8` para gráficos del tablero. |
| **Leaflet** | `1.9.4` + `@types/leaflet` para mapas de centros y recorridos. |
| **date-fns** | `4.4` para fechas. |
| **react-day-picker** | `10.0` para el calendario de turnos. |
| **cmdk** | `1.1` para comboboxes y búsquedas. |
| **qrcode** | `1.5` para generar códigos QR. |
| **Sonner** | `2.0` para notificaciones toast. |
| **Lucide React** | `1.87` para iconografía. |
| **class-variance-authority, clsx, tailwind-merge, tw-animate-css** | Composición de clases y variantes de los componentes UI. |
| **ESLint** | `9.x` con `typescript-eslint`, `eslint-plugin-react`, `react-hooks`, `react-refresh` y `eslint-config-prettier`. |
| **Prettier** | `3.10` para formato de código (`.prettierrc` y `.oxlintrc.json`). |
| **Jest + Testing Library** | `jest 30`, `@testing-library/react 16`, `@testing-library/jest-dom` para pruebas de componentes. |
| **Node test runner** | `node --test` para las pruebas de utilidades del script `npm run test`. |
| **npm** | Gestor de paquetes (`package-lock.json` versionado). |

<a id="requisitos-previos"></a>

## Requisitos previos

- **Python 3.12 o superior** (el backend exige `>=3.12`).
- **Poetry 2.x** (el `pyproject.toml` usa `poetry-core >=2.0`).
- **Node.js `^20.19.0` o `>=22.12.0`** (requisito de Vite 8) y **npm**.
- **Git**.
- **PostgreSQL** es opcional: sin `DATABASE_URL` el backend usa SQLite local (`db.sqlite3`), suficiente para desarrollo y pruebas.
- Un navegador moderno para el frontend.
- No se requiere conexión a internet para los módulos externos si se trabaja con las integraciones en modo **STUB** (ver [Configuración](#configuracion)); sí se necesita para instalar dependencias y para el seed completo con integraciones reales.

<a id="instalacion-de-dependencias"></a>

## Instalación de dependencias

La instalación se hace por separado para el backend y el frontend. Todos los comandos se ejecutan desde la raíz del repositorio.

### Backend (Django + Django Ninja)

```bash
cd sistema/app

# 1. Instalar dependencias y crear el entorno virtual administrado por Poetry
poetry install

# 2. Copiar la plantilla de variables de entorno (no contiene secretos)
cp .env.example .env

# 3. Aplicar migraciones sobre la base local (SQLite por defecto)
poetry run python manage.py migrate

# 4a. Carga mínima: roles, 5 patologías base y catálogos opcionales
poetry run python manage.py cargar_datos_iniciales

# 4b. (Alternativa recomendada para probar el sistema completo) Seed del laboratorio
poetry run python manage.py cargar_seed --base-local
```

> En Windows/PowerShell, `cp` equivale a `Copy-Item .env.example .env`.

Notas sobre la carga de datos:

- `cargar_datos_iniciales` crea los 7 roles y las 5 patologías base (Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD). Con `--catalogos ruta.json` agrega especialidades y provincias desde un JSON con las listas `especialidades` y `provincias` (cada ítem `{"nombre": "..."}`). No habilita un catálogo clínico completo.
- `cargar_seed --base-local` carga los **46 casos de prueba** (E01–E46) con las reglas reales del core: catálogos, centros con coordenadas, cuentas, estudios, solicitudes de obra social, cupones, órdenes del día, recogidas, retiros de FedEx y avisos. Requiere `DEBUG=True`, una base local **vacía y sin pacientes**, y tarda alrededor de **3 minutos**. Para recargarlo hay que recrear la base (borrar `db.sqlite3` y volver a migrar).
- El seed necesita las integraciones en modo **HTTP** (SNOMED, Apigen, Obras sociales, Cupones, Recorridos y FedEx); Ministerio, Facility y el bot usan el simulador interno. Además crea registros en los módulos externos y envía correos a la casilla de prueba del grupo. Conviene cargarlo el mismo día en que se va a usar, porque plazos y órdenes se calculan a la fecha de la carga.
- Si en lugar del seed preferís una base mínima, después de `cargar_datos_iniciales` podés crear un superusuario con `poetry run python manage.py createsuperuser` o registrar un médico desde la pantalla de registro del frontend.

### Frontend (React + Vite + TypeScript)

```bash
cd sistema/frontend

# 1. Instalar dependencias
npm install

# 2. Copiar la configuración del frontend
cp .env.example .env
```

El único valor de `.env.example` es `VITE_API_BASE=/api`; el proxy de desarrollo de Vite redirige `/api` a `http://127.0.0.1:8000` para conservar cookies de sesión y CSRF sin CORS.

<a id="configuracion"></a>

## Configuración

### Backend: variables de entorno

El backend lee la configuración con `python-dotenv` en este orden: primero **`.env.local`** y luego **`.env`**. Los valores definidos en `.env.local` tienen prioridad. La plantilla versionada es **`sistema/app/.env.example`**, que contiene únicamente placeholders y valores por defecto.

> **Seguridad:** no publiques ni subas a Git archivos `.env` o `.env.local` con credenciales reales. Las claves de API se cargan solo en el backend (`.env.local`), nunca en el frontend, ni en el código, ni en la documentación. El frontend llama al backend y el backend llama a cada API externa.

Grupos de variables (solo se describen nombres y propósito; los valores concretos se completan localmente):

| Grupo | Variables principales | Para qué sirven |
|---|---|---|
| **Django** | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_SESSION_COOKIE_SECURE`, `DJANGO_CSRF_COOKIE_SECURE`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | Clave secreta, modo debug, cookies seguras por HTTPS, hosts permitidos y orígenes confiables para CSRF. Con 2FA activo y `DEBUG=False`, el arranque falla si la clave secreta sigue en el valor por defecto. |
| **Base de datos** | `DATABASE_URL` | Conexión PostgreSQL (por ejemplo `postgresql://usuario:pass@host:5432/db`). Si está vacía, se usa SQLite local (`db.sqlite3`). |
| **Archivos multimedia** | `DJANGO_MEDIA_ROOT` | Directorio de archivos de salud (datos crudos, PDFs). No se sirve públicamente: se descarga por endpoints con control de acceso. |
| **Feriados** | `DJANGO_FERIADOS`, `INTEGRACION_FERIADOS_MODO`, `INTEGRACION_FERIADOS_URL` | Fechas ISO extra cargadas a mano (asueto no publicado) y fuente del calendario oficial de `argentina.gob.ar`. La integración de feriados no requiere clave y su modo por defecto es HTTP. |
| **Mercado Pago** | `MERCADOPAGO_ACCESS_TOKEN`, `MERCADOPAGO_PUBLIC_KEY`, `MERCADOPAGO_WEBHOOK_SECRET`, `MERCADOPAGO_SANDBOX`, `MERCADOPAGO_USD_ARS_RATE`, `MERCADOPAGO_CUOTAS_MAX`, `FRONTEND_URL`, `MERCADOPAGO_WEBHOOK_URL` | Cobro online de presupuestos particulares, cuotas, conversión USD/ARS y verificación del webhook. Si el token está vacío, funciona en **modo simulado**. Las credenciales van siempre en `.env.local`. Guía: `docs/CONFIGURACION_MP_ARCA.md`. |
| **ARCA / AFIP** | `ARCA_ENV`, `ARCA_CUIT`, `ARCA_CERT_PATH`, `ARCA_KEY_PATH`, `ARCA_MODO` | Facturación electrónica: entorno (homologación/producción), CUIT y rutas del certificado y la clave. Con `ARCA_MODO=stub` se simula la facturación. |
| **Segundo factor (2FA)** | `SEGUNDO_FACTOR_HABILITADO`, `SEGUNDO_FACTOR_VIGENCIA_DIAS`, `SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN`, `SEGUNDO_FACTOR_TOPE_HORA`, `SEGUNDO_FACTOR_BLOQUEO_MIN` | Feature flag global del 2FA por correo (por defecto `False`), vigencia del dispositivo de confianza, expiración del código de 6 dígitos, tope de códigos por hora y bloqueo tras intentos fallidos. |
| **Integraciones externas** | `INTEGRACION_<API>_MODO`, `INTEGRACION_<API>_URL`, `INTEGRACION_<API>_TIMEOUT`, `INTEGRACION_<API>_KEY` (o `_API_KEY` según el módulo) | Modo `stub` (simulado) o `http` (real), URL, timeout y credenciales de cada módulo externo. Ver tabla siguiente. |
| **Almacén de datos** | `ALMACEN_DATABASE_URL`, `ALMACEN_VIGENCIA_MINUTOS` | Base separada opcional para las tablas `dw_*` del tablero (si está vacía, usa la base por defecto) y minutos tras los cuales se avisa que la última carga está desactualizada. |
| **Coordenadas del laboratorio central** | `DJANGO_LABORATORIO_LAT`, `DJANGO_LABORATORIO_LON` | Punto de La Plata usado para ordenar paradas por cercanía y dibujar inicio/fin del recorrido. |
| **Simulaciones de demo** | `DJANGO_SIMULACIONES_DEMO` | Habilita los endpoints de botones de simulación para la demo (por defecto sigue a `DEBUG`). Apagado, esos endpoints responden 404 salvo `/api/simulaciones/estado`. |

### Integraciones externas y modo STUB

Cada integración vive en `sistema/app/integraciones/<api>/` con tres piezas: `protocolo.py` (interfaz que usan los servicios del core), `cliente_http.py` (implementación real) y `stub.py` (implementación simulada, determinista y marcada como simulada). La fábrica `obtener_cliente("<api>")` elige la implementación según las variables de entorno. El patrón completo está en `sistema/app/docs/guias/integraciones.md`.

| Módulo (`integraciones/…`) | Uso en el core | Variables de modo / URL | Clave (solo backend, en `.env.local`) |
|---|---|---|---|
| `snomed` | Terminología clínica: SCTID de síntomas y confirmación en SNOMED. | `INTEGRACION_SNOMED_MODO`, `INTEGRACION_SNOMED_URL` | `INTEGRACION_SNOMED_KEY` (+ `INTEGRACION_SNOMED_REGION`) |
| `cdss` | Soporte de decisión clínica: patologías sugeridas y catálogo de síntomas. | `INTEGRACION_CDSS_MODO`, `INTEGRACION_CDSS_URL`, `INTEGRACION_CDSS_TIMEOUT` | `INTEGRACION_CDSS_KEY` |
| `apigen` | Bioinformática API: genes obligatorios por patología y variantes. | `INTEGRACION_APIGEN_MODO`, `INTEGRACION_APIGEN_URL` | `INTEGRACION_APIGEN_KEY` (+ `INTEGRACION_APIGEN_GRUPO_ID`) |
| `familiograma` | Información familiar y familiograma. | `INTEGRACION_FAMILIOGRAMA_MODO`, `INTEGRACION_FAMILIOGRAMA_URL` | `INTEGRACION_FAMILIOGRAMA_KEY` |
| `vouchers` (Cupones) | Módulo de cupones de descuento. | `INTEGRACION_CUPONES_MODO`, `INTEGRACION_CUPONES_URL` | `INTEGRACION_CUPONES_API_KEY` |
| `obras_sociales` | Catálogo y cobertura de obras sociales. | `INTEGRACION_OBRAS_SOCIALES_MODO`, `INTEGRACION_OBRAS_SOCIALES_URL` | `INTEGRACION_OBRAS_SOCIALES_API_KEY` |
| `avisos` | Envío de avisos por correo. | `INTEGRACION_AVISOS_MODO`, `INTEGRACION_AVISOS_URL` | `INTEGRACION_AVISOS_KEY` |
| `chatbot` | Chatbot de consultas. | `INTEGRACION_CHATBOT_MODO`, `INTEGRACION_CHATBOT_URL` | `INTEGRACION_CHATBOT_API_KEY` |
| `recorridos` | Optimización de la orden del día del transportista. | `INTEGRACION_RECORRIDOS_MODO`, `INTEGRACION_RECORRIDOS_URL` | `INTEGRACION_RECORRIDOS_API_KEY` |
| `fedex` | Programación y seguimiento de retiros de lotes. | `INTEGRACION_FEDX_MODO`, `INTEGRACION_FEDX_URL` | `INTEGRACION_FEDX_API_KEY` |
| `feriados` | Calendario oficial de feriados (HTTP por defecto, sin clave). | `INTEGRACION_FERIADOS_MODO`, `INTEGRACION_FERIADOS_URL` | — |
| Ministerio, Facility y Bot (simuladores internos) | Autorización del Ministerio, entrega de datos crudos de la Facility y aviso del bot del centro de extracción. | `INTEGRACION_MINISTERIO_MODO`, `INTEGRACION_FACILITY_MODO`, `INTEGRACION_BOT_MODO` | `INTEGRACION_MINISTERIO_API_KEY`, `INTEGRACION_FACILITY_API_KEY` |

> Además de `_KEY`, algunos módulos aceptan alias documentados por el proveedor (por ejemplo `SNOMED_API_KEY` o `_API_KEY`) y variables extra como `INTEGRACION_APIGEN_GRUPO_ID` o `INTEGRACION_SNOMED_REGION`; se leen en `integraciones/base.py`.

**Modo STUB.** Cada módulo tiene una implementación `stub` que simula respuestas plausibles y deterministas sin hacer llamadas de red. Con `INTEGRACION_<API>_MODO=stub` (valor por defecto en el código) se puede recorrer todo el circuito, correr el frontend y ejecutar los tests sin claves reales ni conexión a los sistemas externos. La configuración de tests (`config/test_settings.py`) fuerza todas las integraciones a `stub`, Mercado Pago sin token y ARCA en `stub`. Para usar una API real se completa `cliente_http.py` si hace falta, se configura `MODO=http`, la URL y la clave correspondiente; el detalle de cada contrato está en `docs/guias/integraciones.md`, `docs/integraciones/snomed/CONTRATO_API.md` y `docs/integraciones/familiograma/CONTRATO_API.md`.

### Frontend: variables de entorno

| Variable | Valor por defecto | Uso |
|---|---|---|
| `VITE_API_BASE` | `/api` | Prefijo base de las llamadas HTTP. En desarrollo Vite proxya `/api` a `http://127.0.0.1:8000`. |

El frontend no maneja claves de terceros: toda credencial vive en el backend.

<a id="ejecucion-del-proyecto"></a>

## Ejecución del proyecto

Se necesitan dos terminales: una para el backend y otra para el frontend.

### 1. Backend

```bash
cd sistema/app
poetry run python manage.py runserver
```

- API REST: `http://127.0.0.1:8000/api/`
- Documentación interactiva (Swagger/OpenAPI de Django Ninja): `http://127.0.0.1:8000/api/docs`
- Admin de Django: `http://127.0.0.1:8000/admin/`

La autenticación de la API usa **sesión de Django + CSRF** (cookies `sessionid` y `csrftoken`), no tokens JWT. El frontend obtiene el token CSRF con `GET /api/usuarios/csrf-token` y lo envía en las peticiones que modifican estado.

### 2. Frontend

```bash
cd sistema/frontend
npm run dev
```

- Aplicación: `http://localhost:5173`
- El proxy de Vite reenvía `/api/*` a `http://127.0.0.1:8000`.

Para un build de producción:

```bash
npm run build      # tsc -b && vite build -> dist/
npm run preview    # sirve el build localmente
```

### 3. Almacén del tablero (opcional)

Con el backend funcionando, el tablero puede usar la última carga disponible o actualizarse desde el botón «Actualizar datos». También se puede ejecutar manualmente:

```bash
cd sistema/app
poetry run python manage.py actualizar_almacen
```

Si se configuró `ALMACEN_DATABASE_URL` (base separada), hay que aplicar las migraciones del almacén una vez:

```bash
poetry run python manage.py migrate --database=almacen
```

<a id="uso"></a>

## Uso

### Cuentas del seed

Si se ejecutó `cargar_seed --base-local`, todas las cuentas comparten la contraseña **`Exoma-Seed-2026`** y se inician con nombre de usuario (no correo). El detalle completo está en `sistema/app/docs/seed/CREDENCIALES.md`.

| Usuario | Rol | Persona / caso |
|---|---|---|
| `medico-01` | Médico tratante | Laura Benítez (MP 41210, Genética médica) |
| `medico-02` | Médico tratante | Martín Quiroga (MP 38877, Pediatría y Genética médica) |
| `admin-01` | Administrativo | Carolina Romero |
| `gerente-01` | Gerente médico | Ricardo Alonso (id 5, acepta el Módulo de cupones) |
| `director-01` | Director/a del laboratorio | Mónica Vidal |
| `bioinf-01` | Bioinformático | Ignacio Paredes |
| `transp-cba` | Transportista | Gabriela Luna (Córdoba) |
| `transp-bsas` | Transportista | Hernán Suárez (Buenos Aires) |
| `paciente-01` … `paciente-46` (sin `paciente-33`) | Paciente | Casos E01–E46 (el caso E46 usa `paciente-17`; E33 no tiene paciente propio, es la llegada que completa un lote) |
| `paciente-47` … `paciente-65` | Paciente | Solo rellenan lotes de 10 muestras (no son casos) |

### Recorrido sugerido en la aplicación

1. **Médico tratante** (`medico-01`): dar de alta un paciente (con síntomas, patologías y familiograma), luego un estudio con patologías, genes requeridos y genes adicionales; seguirlo en «Mis estudios».
2. **Paciente** (`paciente-NN`): ver el presupuesto, pagar en línea o solicitar autorización a la obra social; cuando está habilitado, elegir centro y turno en el mapa.
3. **Administrativo** (`admin-01`): en la bandeja y en «Muestras» simular el aviso de extracción del bot con el volumen obtenido; en «Órdenes del día» armar/editar la orden; el transportista (`transp-bsas` o `transp-cba`) registra recogidas en su recorrido; al recibir las muestras se arman los lotes y se avanza por autorización del Ministerio, sellado, retiro FedEx, «Muestra en viaje» y «Secuenciación».
4. **Administrativo**: registrar los datos crudos recibidos de la Facility; el estudio aparece en la bandeja del **bioinformático** (`bioinf-01`), que lo toma, registra variantes y emite el informe.
5. **Gerente médico** (`gerente-01`): editar el catálogo clínico (síntomas por patología) y administrar cupones.
6. **Director/a** (`director-01`): abrir el tablero, actualizar el almacén si hace falta, navegar jerarquías con drill-down, configurar tarjetas y revisar proyecciones.

Los botones de simulación para la demo (aviso del centro, inasistencias, retiros FedEx, autorizaciones del Ministerio, plazos vencidos, avisos, feriados) se exponen desde el backend en `/api/simulaciones/*` cuando `DJANGO_SIMULACIONES_DEMO` está activo (por defecto con `DEBUG=True`) y se consumen desde la UI a través de `services/simulaciones.ts`. Con integraciones en modo `stub`, todo el circuito puede recorrerse sin servicios externos reales.

Guías de apoyo:

- `sistema/app/docs/Guia_estudio_GenomIT.md`: guía funcional completa pantalla por pantalla.
- `sistema/app/docs/seed/GUIA_SEED.md`: armado y adaptaciones del seed.
- `sistema/app/docs/SETUP_LOCAL.md`: puesta a punto local (nota: menciona Python 3.11+, pero el proyecto exige `>=3.12`).
- `sistema/app/docs/CONFIGURACION_MP_ARCA.md`: configuración de Mercado Pago y ARCA.
- `sistema/app/docs/guias/integraciones.md`: integraciones y contratos.

<a id="estructura-del-proyecto"></a>

## Estructura del Proyecto

```text
.
├── .claude/
│   ├── .gitkeep
│   ├── agents/
│   │   ├── analista-requerimientos.md
│   │   ├── corrector-backend.md
│   │   ├── revisor-backend.md
│   │   └── revisor-calidad.md
│   └── skills/
│       ├── .gitkeep
│       ├── api-error-handling/          # recursos/catalogo_errores.md + SKILL.md
│       ├── django-ninja-api/            # recursos/checklist_endpoint.md, plantilla_modulo.md + SKILL.md
│       ├── exoma-ux-ui/                 # SKILL.md
│       ├── find-skills/                 # SKILL.md
│       ├── frontend-design/             # LICENSE.txt + SKILL.md
│       ├── ninja-react-contract/        # recursos/checklist_contrato.md + SKILL.md
│       ├── pytest-ninja/                # recursos/plantilla_test.md + SKILL.md
│       ├── react-feature-ui/            # recursos/checklist_ui.md, plantilla_vista.md + SKILL.md
│       ├── ui-styling/                  # canvas-fonts/, references/, scripts/, LICENSE.txt, SKILL.md
│       ├── ui-ux-pro-max/               # data/ (catálogos por stack) + SKILL.md
│       └── web-design-guidelines/       # SKILL.md
├── .opencode/
│   ├── agents/                          # copias adaptadas de los 4 agentes de .claude/agents/
│   └── config.jsonc                     # instrucciones y servidor MCP de ARCA
├── .vscode/
│   └── settings.json                    # intérprete/entorno de Python para VS Code
├── .mcp.json                            # configuración MCP de documentación ARCA/AFIP
├── CLAUDE.md                            # puente que carga las instrucciones del proyecto
├── README.md
├── opencode.json                        # configuración de OpenCode y MCP
├── skills-lock.json                     # registro de skills externas instaladas
└── sistema/
    ├── .gitignore                       # excluye la release local de la API SNOMED
    ├── AGENTS.md                        # documento padre de instrucciones de trabajo
    ├── CLAUDE.md
    ├── CONTEXTO_DOMINIO.md              # mapa de dominio y glosario
    ├── DECISIONES.md                    # registro de decisiones y pendientes
    ├── Estructura_Repositorio_Exoma.md  # guía técnica y árbol objetivo
    ├── INFORME_TRASPASO_LOGISTICA_Y_ESTUDIOS.md
    ├── auditoria_gestion_economica_fase8.md
    │
    ├── app/                             # Backend Django + Django Ninja
    │   ├── .env.example                 # plantilla de variables (sin secretos)
    │   ├── .gitignore
    │   ├── AGENTS.md
    │   ├── CLAUDE.md
    │   ├── README.md
    │   ├── manage.py
    │   ├── pyproject.toml
    │   ├── poetry.lock
    │   ├── modelo_conceptual_-_core_exoma_v1_3_conceptual.jpg
    │   ├── modelo_conceptual_-_core_exoma_v1_3_fisico.jpg
    │   ├── modelo_conceptual_-_core_exoma_v1_3_logico.jpg
    │   ├── config/                      # configuración transversal del proyecto Django
    │   │   ├── __init__.py
    │   │   ├── api.py                   # instancia NinjaAPI y registro de routers
    │   │   ├── asgi.py
    │   │   ├── errores.py               # errores de dominio, permisos e integraciones
    │   │   ├── factories.py             # fábricas de objetos para tests
    │   │   ├── middleware.py
    │   │   ├── models.py                # modelos base (Auditable, RegistroInmutable)
    │   │   ├── pdf.py                   # generador de PDF 1.4 sin dependencias
    │   │   ├── settings.py              # configuración Django (carga .env.local y .env)
    │   │   ├── simulaciones.py          # feature flag de botones de simulación
    │   │   ├── test_postgres_settings.py
    │   │   ├── test_settings.py         # tests aislados: SQLite en memoria + integraciones stub
    │   │   ├── urls.py                  # /api/ y /admin/
    │   │   └── wsgi.py
    │   ├── usuarios/                    # cuentas, roles, registro médico, 2FA
    │   │   ├── __init__.py, apps.py, checks.py, controller.py, models.py,
    │   │   │   roles.py                 # los 7 roles
    │   │   │   schemas.py, services.py
    │   │   ├── tests.py, tests_alta_usuario.py, tests_transportista.py
    │   │   └── management/commands/
    │   │       ├── cargar_datos_iniciales.py
    │   │       └── check_usuarios_sin_correo.py
    │   ├── pacientes/                   # pacientes, tutores, familiograma, síntomas y patologías
    │   │   ├── __init__.py, apps.py, controller.py, credenciales.py, familia.py,
    │   │   │   models.py, queries.py, schemas.py, services.py, tutor.py
    │   │   ├── tests.py, tests_credenciales.py, tests_familiograma.py, tests_helpers.py,
    │   │   │   tests_p01.py, tests_patologias.py, tests_reenvio_credenciales.py,
    │   │   │   tests_sintomas.py, tests_tutor.py, tests_validacion_clinica.py
    │   ├── estudios/                    # estudios, catálogo clínico y reglas clínicas
    │   │   ├── __init__.py, apps.py, catalogo_clinico.py, controller.py,
    │   │   │   estados.py               # EstadoEstudio (10 estados)
    │   │   │   models.py, queries.py, reglas.py, schemas.py, services.py
    │   │   ├── test_migrations.py, tests.py, tests_catalogo_clinico.py,
    │   │   │   tests_listar_patologias.py, tests_simbolos_apigen.py
    │   │   └── management/commands/cargar_catalogo_clinico.py
    │   ├── gestion_economica/           # presupuestos, cupones, pagos, obra social, ARCA
    │   │   ├── __init__.py, apps.py, controller.py, integridad.py, models.py,
    │   │   │   schemas.py, services.py, services_facturacion.py, services_mercadopago.py
    │   │   ├── tests.py, tests_cupon_filtro_estado.py, tests_cupon_modulo.py,
    │   │   │   tests_mercadopago.py, tests_modalidad.py, tests_plazo_vencido.py
    │   │   └── management/commands/
    │   │       ├── avisar_plazos_vencidos.py
    │   │       └── reintentar_facturacion_arca.py
    │   ├── extracciones/                # centros, turnos, feriados, muestras, remuestreo
    │   │   ├── __init__.py, apps.py, calendario.py, controller.py, integridad.py,
    │   │   │   models.py, queries.py, schemas.py, services.py
    │   │   ├── datos/centros.plantilla.json   # plantilla para cargar_centros
    │   │   ├── test_fase02.py, test_fase09.py, test_feriados.py, tests.py, tests_centros.py
    │   │   └── management/commands/
    │   │       ├── actualizar_feriados.py
    │   │       ├── cargar_centros.py
    │   │       ├── registrar_inasistencias.py
    │   │       └── simular_aviso_bot.py
    │   ├── logistica/                   # órdenes del día, recorridos, lotes y tránsito a Facility
    │   │   ├── __init__.py, admin.py, apps.py, controller.py, integridad.py, models.py,
    │   │   │   queries.py, recorrido.py, reglas.py, schemas.py, services.py
    │   │   ├── tests.py, tests_facility.py, tests_ordenes.py, tests_recorrido.py
    │   │   ├── scheduler/scheduler.py   # tareas periódicas con APScheduler (FedEx, etc.)
    │   │   ├── tests_scheduler/
    │   │   │   ├── test_scheduler_edge_cases.py
    │   │   │   ├── test_scheduler_endpoint.py
    │   │   │   ├── test_scheduler_fedex_consulta.py
    │   │   │   ├── test_scheduler_iniciar_detener.py
    │   │   │   └── test_scheduler_jobs.py
    │   │   └── management/commands/
    │   │       ├── armar_ordenes_del_dia.py
    │   │       ├── cargar_orden_del_dia.py
    │   │       ├── consultar_retiros_fedex.py
    │   │       └── reintentar_autorizaciones_ministerio.py
    │   ├── resultados/                  # datos crudos, análisis bioinformático, variantes, informe
    │   │   ├── __init__.py, apps.py, controller.py, models.py, pdf.py, queries.py,
    │   │   │   schemas.py, services.py, tests.py
    │   │   └── management/commands/simular_entrega_facility.py
    │   ├── notificaciones/              # avisos por correo y chatbot
    │   │   ├── __init__.py, apps.py, catalogo.py, controller.py, models.py, queries.py,
    │   │   │   schemas.py, services.py, tests.py, tests_avisos.py
    │   │   └── management/commands/reintentar_avisos.py
    │   ├── metricas/                    # API del tablero de la Dirección
    │   │   ├── __init__.py, apps.py, armado.py, catalogo.py, controller.py, desglose.py,
    │   │   │   jerarquias.py, models.py, pestanas.py, privacidad.py, proyecciones.py,
    │   │   │   schemas.py, services.py, tarjetas.py
    │   │   ├── tests.py, tests_contratos.py, tests_jerarquias.py, tests_privacidad_jerarquias.py
    │   │   └── management/commands/     # paquete vacío (sin comandos propios)
    │   ├── almacen/                     # data warehouse (modelo estrella)
    │   │   ├── __init__.py, apps.py, consultas.py, extraccion.py,
    │   │   │   etl.py                   # carga completa transaccional
    │   │   │   jerarquias.py            # clasificaciones INDEC, lisosomales, ISO 15189, ACMG, etarias
    │   │   │   models.py                # 32 tablas dw_*
    │   │   │   proxima_accion.py, router.py
    │   │   └── management/commands/actualizar_almacen.py
    │   ├── integraciones/               # adaptadores de sistemas externos (protocolo / cliente_http / stub)
    │   │   ├── __init__.py              # fábrica obtener_cliente()
    │   │   ├── base.py                  # lectura de configuración y errores de integración
    │   │   ├── simuladores.py           # simuladores internos (Ministerio, Facility, Bot)
    │   │   ├── tests.py                 # tests de selección de cliente, stubs y errores
    │   │   ├── apigen/                  # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── avisos/                  # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── cdss/                    # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── chatbot/                 # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── familiograma/            # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── fedex/                   # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── feriados/                # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── obras_sociales/          # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── recorridos/              # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   ├── snomed/                  # __init__.py, cliente_http.py, protocolo.py, stub.py, test_stub.py
    │   │   ├── vouchers/                # __init__.py, cliente_http.py, protocolo.py, stub.py
    │   │   └── tests/test_fedex_edge_cases.py
    │   ├── simulaciones/                # endpoints de botones de simulación de la demo
    │   │   └── __init__.py, controller.py, schemas.py, services.py, tests.py
    │   ├── seed/                        # seed del laboratorio (comandos, sin modelos)
    │   │   ├── __init__.py, casos.py, catalogo_clinico.json, constructor.py, datos.py,
    │   │   │   externos.py, flujos.py, tests.py
    │   │   └── management/commands/cargar_seed.py
    │   ├── docs/
    │   │   ├── README.md
    │   │   ├── SETUP_LOCAL.md
    │   │   ├── CONFIGURACION_MP_ARCA.md
    │   │   ├── Guia_estudio_GenomIT.md
    │   │   ├── Guia_estudio_GenomIT.docx
    │   │   ├── seed-laboratorio-genetica.md
    │   │   ├── cordenadasCentros.txt   # coordenadas de centros usadas por el seed
    │   │   ├── modelo_core_exoma_tablas_y_atributos.pdf
    │   │   ├── catalogo_clinico/catalogo_clinico.ejemplo.json
    │   │   ├── guias/
    │   │   │   ├── catalogo_clinico.md
    │   │   │   ├── conciliacion_genlab.md
    │   │   │   ├── correccion.md
    │   │   │   ├── integraciones.md
    │   │   │   ├── machete_cdss.html, machete_cdss.pdf
    │   │   │   ├── matriz_modelos_fase02.md
    │   │   │   ├── modelo_datos.md
    │   │   │   ├── revision.md
    │   │   │   └── skills.md
    │   │   ├── integraciones/
    │   │   │   ├── familiograma/        # CONTRATO_API.md, ejemplo_familiograma_diapositiva7.png
    │   │   │   └── snomed/              # CONTRATO_API.md, DECISIONES_API_SNOMED.md,
    │   │   │                              # ESPECIFICACION_APLICACION_API_SNOMED_V5.md,
    │   │   │                              # INSTRUCTIVO_GRUPOS.md, swagger.html
    │   │   ├── seed/
    │   │   │   ├── CREDENCIALES.md
    │   │   │   └── GUIA_SEED.md
    │   │   └── tableros y visualizaciones/
    │   │       ├── almacen_de_datos.md
    │   │       ├── almacen_explicado.html
    │   │       ├── INFORME_TABLERO_ALMACEN.md
    │   │       ├── MACHETE_ALMACEN.md
    │   │       ├── propuesta_tablero_direccion_v1.1.md
    │   │       └── propuestas de metricasmd.md
    │   ├── plans/
    │   │   ├── README.md
    │   │   ├── plan-global-implementacion.md
    │   │   ├── plantilla-fase.md
    │   │   ├── plantilla-feature.md
    │   │   ├── fases/                   # 00-conciliacion.md … 12-notificaciones.md + README.md
    │   │   └── features/
    │   │       ├── README.md
    │   │       ├── checklist-endpoints-base.md
    │   │       ├── cierre-base-y-modelo-dominio.md
    │   │       ├── completar-modelo-dominio.md
    │   │       ├── correccion-postmerge-fase02.md
    │   │       ├── plan-skill-django-ninja-api-matias-caubet.md
    │   │       ├── segundo-factor-dispositivo-nuevo.md
    │   │       ├── bandeja-avisos-dictado/    # plan-bandeja-avisos-dictado.md
    │   │       ├── estudios/                  # planes de estudios, catálogo, hallazgos secundarios, etc.
    │   │       ├── extracciones/              # planes de alta/baja de centros, feriados y mapa
    │   │       ├── frontend/                  # plan-ui-shadcn-ux.md
    │   │       ├── frontend-ux/               # plan-mi-perfil-y-rediseno.md
    │   │       ├── gestion_economica/         # planes 01 a 13 + plan-mercadopago-real.md
    │   │       ├── integraciones/             # planes de cupones/SNOMED reales y restaurar adaptador
    │   │       ├── logistica/                 # planes 00 a 08, etapas Facility, órdenes, recorrido, cercanía
    │   │       ├── metricas/                  # plan-jerarquias-rollup-drilldown.md, plan-tablero-director.md
    │   │       ├── notificaciones/            # plan-avisos-completos.md, plan-chatbot-pacientes.md
    │   │       ├── pacientes/                 # planes de alta, catálogo, familiograma, síntomas, tutor, etc.
    │   │       ├── simulaciones/              # plan-botones-demo.md
    │   │       └── usuarios/                  # planes de alta, autoregistro, perfil, primer acceso, etc.
    │   ├── explicaciones-APIs/
    │   │   ├── Documentacion_integrada_APIs_GenLab.md
    │   │   ├── Modulo de familiograma.pptx
    │   │   └── explicaciones-individual/
    │   │       ├── CDSS-API.md
    │   │       ├── CHATBOT-API.md
    │   │       ├── CUPONES-API.md
    │   │       ├── Explicacion_API_SNOMED.md
    │   │       ├── FAMILIOGRAMA-API.md
    │   │       ├── FEDEX-API.md
    │   │       ├── GEN-API.md
    │   │       ├── NOTIFICACIONES_POR_EMAIL-API.md
    │   │       ├── OBRA_SOCIAL-API.md
    │   │       └── OPTIMIZACION_RECORRIDOS-API.md
    │   └── media/                       # generada en ejecución (no versionada)
    │
    ├── frontend/                        # Frontend React + Vite + TypeScript
    │   ├── .env.example                 # VITE_API_BASE=/api
    │   ├── .gitignore
    │   ├── .oxlintrc.json
    │   ├── .prettierrc
    │   ├── README.md
    │   ├── components.json              # configuración shadcn/ui
    │   ├── eslint.config.js
    │   ├── index.html
    │   ├── package-lock.json
    │   ├── package.json
    │   ├── skills-lock.json             # registro de skills instaladas para el frontend
    │   ├── tsconfig.app.json
    │   ├── tsconfig.json
    │   ├── tsconfig.node.json
    │   ├── vite.config.ts               # puerto 5173 y proxy /api -> http://127.0.0.1:8000
    │   ├── public/
    │   │   ├── favicon.svg
    │   │   └── icons.svg
    │   └── src/
    │       ├── main.tsx
    │       ├── vite-plugin-react.d.ts
    │       ├── assets/                  # hero.png, logo-genomit-blanco.png, vite.svg
    │       ├── routes/
    │       │   ├── guards.tsx           # RequireAuth, PublicOnly, IrAlInicio
    │       │   ├── index.ts
    │       │   ├── inicio.ts            # ruta inicial según el rol
    │       │   └── routes.tsx           # definición de rutas por rol
    │       ├── layout/
    │       │   ├── BottomNavTransportista.tsx
    │       │   ├── Header.tsx
    │       │   ├── index.ts
    │       │   ├── Shell.tsx
    │       │   └── Sidebar.tsx
    │       ├── pages/
    │       │   ├── Login.tsx
    │       │   ├── RegistroMedico.tsx
    │       │   ├── CambiarContrasena.tsx
    │       │   ├── Verificar2FA.tsx
    │       │   ├── Avisos.tsx
    │       │   ├── MiPerfil.tsx
    │       │   ├── NoEncontrada.tsx
    │       │   ├── index.ts
    │       │   ├── medico/
    │       │   │   ├── AltaPaciente.tsx, altaPacienteUtils.ts, altaPacienteUtils.test.ts
    │       │   │   ├── AltaEstudio.tsx, altaEstudioUtils.ts, altaEstudioUtils.test.ts
    │       │   │   ├── MisEstudios.tsx, DetalleEstudio.tsx, InformacionFamiliar.tsx
    │       │   │   ├── Cupones.tsx
    │       │   │   └── index.ts
    │       │   ├── paciente/
    │       │   │   ├── Presupuesto.tsx, SolicitudObraSocial.tsx, ReclamoObraSocial.tsx
    │       │   │   ├── Turno.tsx, Historial.tsx, Perfil.tsx
    │       │   │   └── index.ts
    │       │   ├── admin/
    │       │   │   ├── Bandeja.tsx, Presupuestos.tsx, Muestras.tsx, Envios.tsx
    │       │   │   ├── OrdenesDelDia.tsx, Centros.tsx, TareasSistema.tsx, AltaUsuario.tsx
    │       │   │   ├── presupuestosUtils.ts, presupuestosUtils.test.ts, TareasSistema.test.tsx
    │       │   │   └── index.ts
    │       │   ├── transportista/
    │       │   │   ├── Recorrido.tsx, Parada.tsx, Historial.tsx, Perfil.tsx
    │       │   │   ├── TransportistaLayout.tsx
    │       │   │   └── index.ts
    │       │   ├── bioinformatico/
    │       │   │   ├── Bandeja.tsx, Informados.tsx, Variantes.tsx, index.ts
    │       │   ├── gerente/
    │       │   │   ├── Catalogo.tsx, Cupones.tsx, index.ts
    │       │   └── director/
    │       │       └── Tablero.tsx
    │       ├── components/
    │       │   ├── ui/                  # primitivos propios del design system
    │       │   │   ├── Alert.tsx, Button.tsx, Card.tsx, Checkbox.tsx, Chip.tsx, Combobox.tsx
    │       │   │   ├── ConfirmDialog.tsx, DatePicker.tsx, DatoLectura.tsx, DropdownMenu.tsx
    │       │   │   ├── Estados.tsx, Field.tsx, Input.tsx, Label.tsx, Modal.tsx, PageHeader.tsx
    │       │   │   ├── Paginador.tsx, PasswordInput.tsx, RadioGroup.tsx, SectionHeader.tsx
    │       │   │   ├── SegmentedControl.tsx, Select.tsx, SelectChips.tsx, StatePill.tsx
    │       │   │   ├── Switch.tsx, Table.tsx, Tag.tsx, index.ts
    │       │   │   └── shadcn/          # alert-dialog, badge, breadcrumb, button, calendar, card,
    │       │   │                          # chart, checkbox, command, dialog, dropdown-menu, input,
    │       │   │                          # label, pagination, popover, radio-group, scroll-area,
    │       │   │                          # select, separator, sheet, skeleton, sonner, switch,
    │       │   │                          # table, tabs, textarea, toggle, toggle-group, tooltip
    │       │   ├── metricas/
    │       │   │   ├── ConfigurarTablero.tsx, ControlJerarquia.tsx, formato.ts
    │       │   │   ├── GraficoMetrica.tsx, navegacionJerarquia.ts
    │       │   │   └── TarjetaMetrica.tsx, TarjetasPersonales.tsx
    │       │   ├── logistica/MapaRecorrido.tsx
    │       │   ├── extracciones/        # MapaCentros.tsx, MapaElegirPunto.tsx
    │       │   ├── estudios/LineaDeTiempoEstudio.tsx
    │       │   ├── familia/             # EditorInformacionFamiliar.tsx, VistaFamiliograma.tsx, familiares.ts
    │       │   ├── cupones/             # DetalleCupon.tsx, estadoCupon.ts
    │       │   ├── sintomas/BuscadorSintomas.tsx
    │       │   ├── chatbot/ChatbotFlotante.tsx
    │       │   ├── simulaciones/AvisoCentroDemo.tsx
    │       │   └── login/               # HeliceAdn.tsx, MarcaGenomit.tsx
    │       ├── hooks/
    │       │   ├── useAuth.tsx, useRol.ts, useEstudios.ts, useGestionEconomica.ts
    │       │   ├── useSimulaciones.ts, useAvisoCambiosSinGuardar.ts, useDebounce.ts
    │       │   ├── useDictado.ts, usePreferencias.tsx
    │       │   └── index.ts
    │       ├── services/
    │       │   ├── api.ts               # cliente HTTP, CSRF y errores
    │       │   ├── auth.ts, estudios.ts, extracciones.ts, gestionEconomica.ts, logistica.ts
    │       │   ├── logistica.test.ts, metricas.ts, notificaciones.ts, pacientes.ts
    │       │   ├── password.ts, resultados.ts, simulaciones.ts
    │       │   └── index.ts
    │       ├── lib/                     # estados.ts, formato.ts, paginacion.ts, personas.ts,
    │       │                              # toast.ts, utils.ts, validaciones.ts
    │       ├── styles/                  # tokens.css, global.css, shadcn-theme.css
    │       └── types/                   # index.ts, metricas.ts
    │
    ├── Documentación de requerimientos/
    │   ├── Fuentes/
    │   │   ├── Entrevista_Product Owner.m4a
    │   │   ├── TTPS 2026 - Módulos adicionales.pdf
    │   │   ├── Uso_de_Work_Breakdown_Structure_para_rel.pdf
    │   │   └── Transcripcion_entrevista/
    │   │       ├── correccion nombres.py
    │   │       ├── Entrevista_Product Owner.json, .srt, .tsv, .txt, .vtt
    │   │       └── Entrevista_Product Owner_roles.txt, .vtt
    │   ├── Productos de especificación de requerimientos/
    │   │   ├── ACLARACIONES_PO_2026-10-21.md
    │   │   ├── Analisis_Requerimientos_Laboratorio_Exoma (1).pdf
    │   │   ├── Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md
    │   │   ├── Escenarios_Leite.pdf, Escenarios_Leite_v1.1.md
    │   │   ├── ESPECIFICACION_VIGENTE.md
    │   │   ├── LEL_Laboratorio_Exoma_Clinico_v3.1.pdf, LEL_Laboratorio_Exoma_Clinico_v3.2.md
    │   │   ├── Modelo de datos/
    │   │   │   ├── Especificacion_Core_CasER_v1.0.md, Especificacion_Core_CasER_v1.1.md
    │   │   │   └── Modelo_Conceptual_Core_v1.0.md, Modelo_Conceptual_Core_v1.1.md
    │   │   ├── Prototipo_Laboratorio_Exoma_v2.html
    │   │   ├── TRAZABILIDAD_CAMBIOS_2026-10-21.md
    │   │   └── WBS.html
    │   └── Prototipo/
    │       ├── README.md, canvas.json, GUION_VIDEO_BIOINFORMATICO_GERENTE_MEDICO.md
    │       ├── Main.dc.html
    │       ├── Admin_Bandeja.dc.html, Admin_Envios.dc.html, Admin_Muestras.dc.html, Admin_Presupuestos.dc.html
    │       ├── Bio_Bandeja.dc.html, Bio_Informados.dc.html, Bio_Variantes.dc.html
    │       ├── Gerente_Catalogo.dc.html, Gerente_Cupones.dc.html
    │       ├── Medico_AltaEstudio.dc.html, Medico_AltaPaciente.dc.html, Medico_Cupones.dc.html, Medico_MisEstudios.dc.html
    │       ├── Paciente_Historial.dc.html, Paciente_Perfil.dc.html, Paciente_Presupuesto.dc.html, Paciente_Turno.dc.html
    │       ├── Transportista_Parada.dc.html, Transportista_Ruta.dc.html
    │       └── *.mp4                    # grabaciones y videos de demostración del prototipo
    │
    └── historial/                       # versiones históricas de AGENTS, app AGENTS, CONTEXTO_DOMINIO,
                                         # DECISIONES y WBS v1.0 (últimas: AGENTS v1.10, app AGENTS v1.51,
                                         # CONTEXTO_DOMINIO v1.23, DECISIONES v1.44)
```

> **Sobre la versión anterior del árbol:** el inventario antiguo (`Estructura_Repositorio_Exoma.md` y versiones previas del README) no refleja el checkout actual. Desde entonces se sumaron `almacen/`, `metricas/`, `seed/`, `simulaciones/`, `integraciones/feriados/`, los tests del scheduler y de edge cases de FedEx, `extracciones/datos/centros.plantilla.json` y decenas de páginas, hooks, servicios y componentes del frontend; además se eliminaron `cargar_usuarios_prueba.py`, `cargar_demo` y la base `testdb.sqlite3`. El árbol de arriba es el vigente.

<a id="herramientas-de-desarrollo"></a>

## Herramientas de desarrollo

| Herramienta | Para qué se usa | Comando / archivo |
|---|---|---|
| **Poetry** | Entorno virtual y dependencias del backend. | `poetry install`, `poetry run ...` (`pyproject.toml`, `poetry.lock`) |
| **Django management** | Migraciones, servidor de desarrollo, shell y comandos propios. | `poetry run python manage.py ...` (`manage.py`) |
| **Django Ninja** | API tipada y documentación OpenAPI/Swagger. | `http://127.0.0.1:8000/api/docs` |
| **pytest + pytest-django** | Pruebas automatizadas del backend. | `poetry run pytest ...` (`[tool.pytest.ini_options]`) |
| **Django test runner** | Suite aislada con `config.test_settings`. | `poetry run python manage.py test --settings=config.test_settings` |
| **npm** | Dependencias y scripts del frontend. | `npm install`, `npm run ...` (`package.json`) |
| **Vite** | Servidor de desarrollo con proxy y build de producción. | `npm run dev`, `npm run build`, `npm run preview` (`vite.config.ts`) |
| **TypeScript** | Chequeo estático de tipos. | `npm run typecheck` (`tsconfig*.json`) |
| **ESLint** | Linting con reglas de React, hooks y TypeScript. | `npm run lint` (`eslint.config.js`) |
| **Prettier** | Formato consistente de código. | `.prettierrc` |
| **oxlint** | Configuración de linting complementaria. | `.oxlintrc.json` |
| **Node test runner** | Pruebas unitarias de utilidades del frontend. | `npm run test` (`node --test`) |
| **Jest + Testing Library** | Pruebas de componentes React. | `jest`, `@testing-library/react` en `package.json` |
| **Git** | Control de versiones. | `git status`, `git diff`, etc. |
| **Agentes y skills de IA** | Configuración de apoyo al desarrollo (revisión backend/calidad, análisis de requerimientos, skills de Django Ninja, UX/UI, testing). | `.claude/agents/`, `.claude/skills/`, `.opencode/`, `CLAUDE.md` |

### Comandos de management personalizados (17)

| App | Comando | Qué hace |
|---|---|---|
| `almacen` | `actualizar_almacen` | Reemplaza el contenido del almacén del tablero con una carga completa desde la base operativa. |
| `estudios` | `cargar_catalogo_clinico <archivo>` | Carga síntomas (SCTID de SNOMED) y su tipo Cardinal/Secundario por patología desde un JSON; admite `--sin-confirmar-snomed`, `--reemplazar`, `--dry-run`. |
| `extracciones` | `actualizar_feriados` | Descarga los feriados del año desde el calendario oficial. |
| `extracciones` | `cargar_centros <archivo>` | Carga centros de extracción desde un JSON de forma idempotente (D-45). |
| `extracciones` | `registrar_inasistencias [fecha]` | Registra inasistencias de turnos vencidos. |
| `extracciones` | `simular_aviso_bot <id_turno> [volumen]` | Simula el aviso del bot del centro de extracción con el volumen obtenido. |
| `gestion_economica` | `avisar_plazos_vencidos` | Avisa por correo a los pacientes con plazo de pago vencido (D-43). |
| `gestion_economica` | `reintentar_facturacion_arca` | Reintenta la facturación electrónica contra ARCA. |
| `logistica` | `armar_ordenes_del_dia` | Arma las órdenes del día del próximo día hábil (saltea fines de semana y feriados). |
| `logistica` | `cargar_orden_del_dia` | Carga la orden del día de un transportista. |
| `logistica` | `consultar_retiros_fedex` | Consulta retiros FedEx programados y registra «En viaje» cuando el estado es RETIRADO (D-24). |
| `logistica` | `reintentar_autorizaciones_ministerio` | Reintenta la autorización del Ministerio de los lotes en condiciones de envío (D-17). |
| `notificaciones` | `reintentar_avisos` | Reintenta los avisos por correo que fallaron. |
| `resultados` | `simular_entrega_facility <id_estudio>` | Simula la entrega de datos crudos de la Facility para un estudio. |
| `seed` | `cargar_seed --base-local` | Carga catálogos, personal y los 46 casos de prueba en una base local vacía. |
| `usuarios` | `cargar_datos_iniciales [--catalogos archivo]` | Carga roles, patologías base y catálogos JSON opcionales. |
| `usuarios` | `check_usuarios_sin_correo` | Lista usuarios cuya persona asociada no tiene correo electrónico. |

<a id="testing"></a>

## Testing

### Backend

El comando documentado ejecuta la suite con configuración aislada (`config/test_settings.py`): SQLite en memoria, todas las integraciones forzadas a `stub`, Mercado Pago sin credenciales y ARCA en `stub`. Nunca usa `DATABASE_URL`.

```bash
cd sistema/app
poetry run python manage.py test --settings=config.test_settings
```

Las pruebas viven dentro de cada app (`tests.py`, `tests_*.py`, `test_*.py`), en `integraciones/tests.py`, `integraciones/tests/test_fedex_edge_cases.py`, `seed/tests.py` y `simulaciones/tests.py`.

El proyecto también incluye `pytest` y `pytest-django` con configuración en `pyproject.toml` (`testpaths` sobre las apps del circuito). Para conservar el aislamiento de integraciones y base en memoria, ejecutarlo apuntando a los settings de test:

```bash
poetry run pytest --ds=config.test_settings
```

`config/test_postgres_settings.py` está reservado para una instancia PostgreSQL desechable local (puerto 55441, usuario `exoma_test`) y tampoco lee `DATABASE_URL`.

### Frontend

```bash
cd sistema/frontend

npm run typecheck   # verificación de tipos
npm run lint        # ESLint sin warnings permitidos
npm run test        # node --test sobre las utilidades de alta de estudio, alta de paciente y presupuestos
npm run build       # build de producción (tsc -b && vite build)
```

Nota: el script `npm run test` ejecuta tres archivos de utilidades (`altaEstudioUtils.test.ts`, `altaPacienteUtils.test.ts`, `presupuestosUtils.test.ts`). Existen además pruebas de `src/services/logistica.test.ts` y `src/pages/admin/TareasSistema.test.tsx` que no están incluidas en ese script; la infraestructura de Jest y Testing Library está instalada para pruebas de componentes.

<a id="autores"></a>

## Autores

- **Gimenez Ruiz Joaquin Alejo**
- **Luciano Varalli**
- **Matias Caubet**
- **Hans Nigli**
