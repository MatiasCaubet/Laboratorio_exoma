# La API de síntomas SNOMED CT, explicada

**Documento interno · no versionado · 2026-10-28**
Autor del sistema: Equipo 4, TTPS. Con asistencia de Claude Code.
Repositorio: `C:\TTPS\Proyecto Laboratorio Exoma\sistema\API - SNOMED\API_SNOMED\`, rama `feature/capa_3`. En este documento, las rutas de archivos son relativas a esa carpeta, salvo que se indique otra cosa.

> **Para qué sirve este documento.** Explica qué se hizo, por qué y cómo funciona cada pieza, con la teoría necesaria para entenderlo y defenderlo. No reemplaza a `docs/DECISIONES.md`, que es el registro formal con la procedencia de cada decisión, ni a `docs/CONTRATO_API.md`, el contrato para los consumidores. **No contiene claves**: están en `data/claves_api.env`, que no se versiona.

---

## Índice

1. [El problema en una página](#1-el-problema-en-una-página)
2. [Teoría: SNOMED CT y RF2](#2-teoría-snomed-ct-y-rf2)
3. [La arquitectura: dos mitades](#3-la-arquitectura-dos-mitades)
4. [Mitad offline: de la release RF2 a la base](#4-mitad-offline-de-la-release-rf2-a-la-base)
5. [La base de datos: tablas y funciones SQL](#5-la-base-de-datos-tablas-y-funciones-sql)
6. [Mitad online: la Edge Function](#6-mitad-online-la-edge-function)
7. [Recorrido completo de un request](#7-recorrido-completo-de-un-request)
8. [Las tres capas de búsqueda, con su teoría](#8-las-tres-capas-de-búsqueda-con-su-teoría)
9. [El modelo semántico: E5, recorte y cuantización](#9-el-modelo-semántico-e5-recorte-y-cuantización)
10. [Cómo está montado en Supabase](#10-cómo-está-montado-en-supabase)
11. [Rendimiento: workers, arranque en frío, región y calentamiento](#11-rendimiento-workers-arranque-en-frío-región-y-calentamiento)
12. [Seguridad](#12-seguridad)
13. [Tests y verificación](#13-tests-y-verificación)
14. [Cronología de lo que se hizo](#14-cronología-de-lo-que-se-hizo)
15. [Operación: cómo hacer cada cosa](#15-operación-cómo-hacer-cada-cosa)
16. [Límites conocidos y pendientes](#16-límites-conocidos-y-pendientes)
17. [Glosario](#17-glosario)

---

## 1. El problema en una página

En el sistema core del laboratorio, el **Médico tratante** registra los síntomas del paciente, y el sistema sugiere una patología sospechada. Para que esos síntomas sean comparables, no pueden ser texto libre: tienen que ser **conceptos de SNOMED CT**, una terminología clínica internacional en la que cada concepto tiene un identificador único (SCTID).

El médico no escribe SCTID: escribe «me falta el aire», «cefal» (porque todavía está tipeando), «fiebrre» (error de tipeo) o «chuchos de frío» (lenguaje coloquial argentino). La API resuelve eso: **recibe texto y devuelve candidatos de SNOMED**, ordenados del más probable al menos probable. El médico elige uno.

Hay tres requisitos que dieron forma a todo lo que sigue:

1. **Estar publicada en Supabase**, para que la consuman el core y los 10 grupos de la cátedra.
2. **Un solo endpoint `GET`** que devuelva lo exacto o lo más cercano, con códigos HTTP claros.
3. **Un subconjunto de 1000 a 1500 síntomas**, en lugar de los 15 777 posibles, para que el procesamiento sea liviano.

El resultado:

```
GET https://svxmwjvsnaqjhowilzgw.supabase.co/functions/v1/terminologia/sintomas?q=me%20falta%20el%20aire
X-API-Key: <clave>
x-region: us-west-2

→ 200 {"publicacion":"2026-08-20","resultados":[{"sctid":"267036007","termino_preferido":"disnea",...}]}
```

---

## 2. Teoría: SNOMED CT y RF2

### 2.1 Conceptos, descripciones y relaciones

SNOMED CT organiza el conocimiento clínico en tres tipos de componentes:

| Componente      | Qué es                                                                     | Ejemplo                                                     |
| --------------- | -------------------------------------------------------------------------- | ----------------------------------------------------------- |
| **Concepto**    | Una idea clínica, con un SCTID.                                            | `267036007` = la idea de «dificultad para respirar».        |
| **Descripción** | Un texto que nombra a un concepto, en un idioma. Un concepto tiene varias. | «disnea», «falta de aire», «Disnea (hallazgo)».             |
| **Relación**    | Un vínculo entre dos conceptos. La más importante es **«es un»** (*is a*). | «disnea» *es un* «hallazgo relacionado con la respiración». |

Las relaciones «es un» forman una **jerarquía** que no es un árbol sino un **grafo acíclico dirigido**: un concepto puede tener varios padres (**polijerarquía**). Por ejemplo, un dolor puede ser a la vez «dolor de una región» y «hallazgo del abdomen». Todo concepto clínico desciende de alguna raíz; los síntomas cuelgan de **404684003 |hallazgo clínico|**.

### 2.2 FSN, términos preferidos y refsets de idioma

- El **FSN** (*Fully Specified Name*) es el nombre técnico, sin ambigüedad, con una **etiqueta semántica** entre paréntesis: «disnea (hallazgo)», «diabetes mellitus (trastorno)». La etiqueta dice de qué tipo es el concepto, y la curaduría la usa para distinguir síntomas de enfermedades.
- Un **refset de idioma** (conjunto de referencia) dice, para un idioma o dialecto, qué descripciones se usan y con qué **aceptabilidad**:
  - **preferida** (`900000000000548007`): la que se muestra;
  - **aceptable** (`900000000000549004`): un sinónimo válido.
- Usamos el refset **450828004**, «castellano para América Latina», de la Edición Argentina (decisión API-08). Que una descripción esté en castellano no la hace preferida: lo dice el refset, no el `languageCode` (regla RN08).

Por eso la respuesta tiene dos términos:

- `termino_preferido`: el que dice el refset, y **el que se muestra**;
- `termino_coincidente`: el que coincidió con la búsqueda, que puede ser un sinónimo aceptable o una expresión coloquial.

### 2.3 RF2: el formato de distribución

SNOMED se distribuye como una **release** en formato **RF2** (*Release Format 2*): archivos de texto separados por tabuladores (TSV), uno por tipo de componente (`sct2_Concept_...txt`, `sct2_Description_...txt`, `sct2_Relationship_...txt`, `der2_cRefset_Language...txt`). Cada fila tiene:

- `id`: el identificador del componente;
- `effectiveTime`: la fecha de esa versión de la fila;
- `active`: 1 o 0 (los componentes no se borran, se inactivan);
- `moduleId`: el módulo que lo publica (internacional, Argentina…);
- y los campos propios del tipo.

La release que se usa es la del **2026-08-20** (por eso `publicacion: "2026-08-20"`). Por la licencia, **los archivos RF2 no se suben a Git**.

### 2.4 El SCTID es un identificador, no un número

Un SCTID tiene entre 6 y 18 dígitos y termina en un dígito verificador. Se guarda y se expone **como texto** (RN04), porque:

- no tiene sentido sumarlo ni ordenarlo numéricamente;
- en JavaScript, los números con más de 15 o 16 dígitos pierden precisión: `1234567890123456789` se convierte en `1234567890123456800`.

---

## 3. La arquitectura: dos mitades

La idea central del diseño es que **el trabajo tiene dos mitades con necesidades opuestas**:

|              | **Offline**                                                                                                 | **Online**                                       |
| ------------ | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| Qué hace     | Importar la release, curar los síntomas, elegir el subconjunto, cargar el glosario y calcular los vectores. | Atender cada búsqueda.                           |
| Cuándo corre | Una vez por release, en una máquina del equipo.                                                             | En cada request.                                 |
| Qué necesita | Mucha CPU y RAM, Python ya escrito y probado.                                                               | Poco: validar, consultar y calcular un vector.   |
| Tecnología   | **Django + Python**                                                                                         | **Edge Function de Supabase: Deno + TypeScript** |
| Dónde        | `apps/terminologia/`                                                                                        | `supabase/functions/terminologia/`               |

**¿Por qué no todo en Python?** Supabase no ejecuta Python. Ofrece PostgreSQL y **Edge Functions**, que corren TypeScript sobre Deno con límites estrictos: 256 MB de memoria, 2 s de CPU por request y un *bundle* de hasta 20 MB.

**¿Por qué no todo en TypeScript?** La importación y la curaduría ya estaban escritas y probadas en Python, y son pesadas. Reescribirlas no aportaba nada.

**El punto de unión es la base de datos.** Para que TypeScript no duplicara la lógica de búsqueda de las capas 1 y 2, esa lógica se mudó a **funciones SQL** (migración `0003`). Las llama la Edge Function y también los servicios Python, así que los tests de Python siguen protegiendo el SQL que usa la versión publicada.

```
            OFFLINE (tu máquina)                          ONLINE (Supabase)
 ┌──────────────────────────────────┐        ┌──────────────────────────────────────┐
 │ Release RF2 (TSV, no versionada) │        │  Cliente (core, grupos, Swagger)     │
 │            │                     │        │            │ GET /sintomas?q=...     │
 │   importar_rf2  (CUR-01/02/05)   │        │            ▼                         │
 │   cargar_coloquiales  (SEM-02)   │        │  Edge Function «terminologia» (Deno) │
 │   indexar_vectores    (SEM-01)   │        │   app.ts → orquestador.ts            │
 │            │                     │        │      ├─ repositorio.ts ──┐           │
 └────────────┼─────────────────────┘        │      └─ semantica.ts     │           │
              │ escribe                      │          └ codificador.ts│           │
              ▼                              │             │ descarga  │ SQL       │
 ┌──────────────────────────────────────┐    │             ▼           ▼           │
 │ PostgreSQL de Supabase               │◄───┼──── Storage «modelos»   funciones   │
 │ tablas + funciones SQL (0002, 0003)  │    │     (modelo ONNX)       SQL         │
 └──────────────────────────────────────┘    └──────────────────────────────────────┘
```

---

## 4. Mitad offline: de la release RF2 a la base

### 4.1 Comandos, en orden

Los tres comandos de Django se corren con `poetry run python manage.py <comando>`, apuntando a la base que corresponda: para Supabase, con `set -a; . ./.env.supabase; set +a`.

| Paso | Comando                                                                          | Archivo                                                                     | Qué hace                                                            |
| ---- | -------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| 0    | `migrate`                                                                        | `apps/terminologia/migrations/0001…0003`                                    | Crea las tablas, los triggers, las funciones SQL, `pg_trgm` y RLS.  |
| 1    | `importar_rf2 <carpeta> --maximo 1500 --exportar data/`                          | `management/commands/importar_rf2.py` → `importacion.importar()`            | Lee la release, cura los síntomas, elige el subconjunto y lo carga. |
| 2    | `cargar_coloquiales`                                                             | `management/commands/cargar_coloquiales.py` → `semantica.cargar_glosario()` | Carga el glosario coloquial `glosario/coloquiales.tsv`.             |
| 3    | `indexar_vectores --modelo-dir data/modelo_recortado --modelo e5-small-es-q8-v1` | `management/commands/indexar_vectores.py` → `semantica.indexar()`           | Calcula y guarda un vector por texto.                               |

### 4.2 Paso 1, `importar_rf2`, por dentro

Cadena de llamadas (todo en `apps/terminologia/`):

```
importar_rf2.py (comando)
└─ importacion.importar(ruta_release, refset, maximo, exportar_a)
   ├─ importacion.localizar_archivos()          ubica los TSV de la release
   ├─ importacion.seleccionar(archivos, refset, maximo)
   │   ├─ importacion.leer_rf2()                lee cada TSV
   │   ├─ curaduria.construir_grafo()           grafo «es un» inferido y activo
   │   ├─ curaduria.candidatos()                CUR-01, pasos 1 a 4 (estructura del grafo)
   │   ├─ curaduria.fsn_preferidos()            FSN de cada concepto en el refset
   │   ├─ curaduria.filtrar_por_fsn()           CUR-01, paso 5 (texto del FSN)
   │   ├─ curaduria.lista_cerrada()             CUR-02 (34 manifestaciones lisosomales)
   │   ├─ importacion.terminos_preferidos()
   │   └─ subconjunto.elegir(grafo, ..., maximo)  CUR-05 (subconjunto de 1500)
   ├─ importacion.cargar(seleccion, criterios, refset, fuera_del_subconjunto)
   │                                            COPY a staging + upsert, en una transacción
   └─ importacion.exportar_conjuntos()          data/sintomas_completos_<release>.tsv y data/subconjunto_<release>.tsv
```

#### La curaduría: ¿qué es un síntoma? (CUR-01 y CUR-02, `curaduria.py`)

SNOMED no tiene una etiqueta de «síntoma». Bajo «hallazgo clínico» hay de todo: síntomas, enfermedades, resultados de pruebas, hallazgos normales («se moviliza sin ayuda»). La regla **CUR-01** decide, de forma reproducible sobre cualquier release, qué cuenta como síntoma. Un concepto es síntoma si:

1. está activo;
2. desciende de 404684003 |hallazgo clínico| por «es un» inferido;
3. no desciende de |enfermedad (trastorno)| ni de otras subjerarquías excluidas. Con polijerarquía basta **un** camino hacia una rama excluida para excluirlo;
4. no tiene relaciones de atributo hacia trastornos, sustancias, medicamentos u organismos;
5. su FSN termina en «(hallazgo)» y no nombra una enfermedad, un fármaco, una prueba, un hallazgo normal ni un agrupador de navegación.

**CUR-02** agrega una lista cerrada de **34 manifestaciones de las cinco patologías lisosomales** del proyecto (Fabry, Pompe, MPS I, Gaucher y ASMD) que CUR-01 deja afuera porque SNOMED las tipifica como «(trastorno)»: esplenomegalia, opacidad corneal, miocardiopatía, etc. Nunca incluye las patologías en sí.

Con la release del 2026-08-20, la curaduría da **15 777 síntomas**. Un control manual de 300 casos (CUR-04) midió un 13,3 % de conceptos que no son manifestaciones. Se acepta con un tope del 15 %.

#### El subconjunto de trabajo (CUR-05, `subconjunto.py`)

De los 15 777 se eligen 1500. SNOMED no trae la frecuencia de uso de cada concepto, así que se combinan tres fuentes, en este orden:

1. **Obligatorios**: los 34 de CUR-02 y todos los SCTID a los que apunta el glosario coloquial (`destinos_del_glosario()`).
2. **Semillas**: 64 síntomas generales de consulta (`SEMILLAS`: fiebre, cefalea, tos, disnea…). Si una semilla no es ofrecible, la importación **se aborta**: un SCTID mal escrito no puede pasar en silencio.
3. **Relleno por familias**: los descendientes de los obligatorios (los tipos de dolor, de tos…), ordenados por cuántos descendientes propios tienen. Desempatan la profundidad (`profundidades()`), el largo del término y el SCTID, así que el resultado es **determinista**: la misma release da siempre los mismos 1500.

**Por qué por familias:** la primera versión ordenaba por generalidad sobre todo CUR-01 y daba un 16,7 % de no-manifestaciones, por encima del tope. Por familias da ≈ 3 %.

**El conjunto completo no se pierde:** se exporta a `data/` y se puede recargar con `--maximo 0`.

**Ciclo de vida (RN11):** si un concepto ya estaba en la base y queda fuera del subconjunto, no se borra. Recibe una clasificación *rechazada* con el criterio «CUR-05: fuera del subconjunto de trabajo», distinto del de CUR-03 («dejó de cumplir CUR-01»).

#### La carga (`importacion.cargar()`)

- Copia los datos a tablas temporales con `COPY`, la forma más rápida de PostgreSQL, y hace un *upsert* (`INSERT ... ON CONFLICT DO UPDATE`) **dentro de una transacción**: o se carga todo o nada.
- Es **idempotente** (RN15): cargar dos veces la misma release escribe 0 filas.
- Los triggers de la migración `0002` impiden cambiar columnas inmutables. Si una release intentara cambiarlas, la carga aborta en vez de ignorarlo.

### 4.3 Paso 2, el glosario coloquial (SEM-02)

`apps/terminologia/glosario/coloquiales.tsv` tiene 86 expresiones del habla argentina («chuchos de frío», «me falta el aire», «panza») con el SCTID al que apuntan y una columna `termino_esperado`.

`semantica.cargar_glosario()` valida dos cosas antes de cargar:

- que el SCTID sea un síntoma ofrecible;
- que su término preferido sea igual a `termino_esperado`.

**¿Por qué esa columna redundante?** Si alguien escribe mal un dígito, el SCTID puede existir y ser **otro** síntoma. Comparar el término detecta el error.

**¿Por qué el glosario va en la capa semántica y no en la léxica?** Porque la capa léxica compara letras: «chuchos» no se parece a «escalofríos». En cambio, si «chuchos de frío» está en el índice semántico, la consulta «tengo chuchos» cae cerca. Además, se descartó usar un LLM (decisión del usuario del 2026-10-27).

### 4.4 Paso 3, los vectores (`semantica.indexar()`)

1. `semantica.textos_a_indexar()` junta los textos:
   
   - las descripciones elegibles (activas, sin FSN, preferidas o aceptables) de los síntomas ofrecibles;
   - las expresiones coloquiales.
   
   En total son **2217**: 2131 de SNOMED y 86 coloquiales.

2. `indexar()` les antepone `"query: "` y se los pasa a `CodificadorOnnx.encode()`, que los tokeniza, corre el modelo ONNX y aplica **mean pooling** y normalización (sección 9).

3. Guarda cada vector en la tabla `texto_indexado` como `bytea`, con 384 números `float32` en *little-endian*, junto con el nombre del modelo. Reemplaza los de ese modelo en una transacción.

**Regla de oro:** los vectores de los síntomas y el de la consulta se calculan con **el mismo archivo ONNX y el mismo tokenizer**. Si cambia el modelo, hay que reindexar. Por eso cada vector lleva el nombre del modelo, y en la tabla conviven los de q8 y los de fp16 sin mezclarse.

---

## 5. La base de datos: tablas y funciones SQL

### 5.1 Tablas

| Tabla                         | Modelo Django (`models.py`) | Contenido                                                                                                                         |
| ----------------------------- | --------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `concepto`                    | `Concepto`                  | SCTID, activo, efectiveTime, módulo.                                                                                              |
| `descripcion`                 | `Descripcion`               | Términos; columna generada `termino_normalizado`.                                                                                 |
| `miembro_de_refset_de_idioma` | `MiembroDeRefsetDeIdioma`   | Qué descripción es preferida o aceptable en qué refset.                                                                           |
| `relacion_entre_conceptos`    | `RelacionEntreConceptos`    | Relaciones «es un» (inferidas).                                                                                                   |
| `clasificacion_de_sintoma`    | `ClasificacionDeSintoma`    | Historial de aprobaciones y rechazos con su criterio (RN11). La vista `clasificacion_vigente` muestra la última de cada concepto. |
| `expresion_coloquial`         | `ExpresionColoquial`        | El glosario (migración 0003).                                                                                                     |
| `texto_indexado`              | `TextoIndexado`             | Un vector por texto y por modelo (migración 0003).                                                                                |

Todas tienen **RLS activado sin políticas** (sección 12).

### 5.2 Funciones SQL (el corazón compartido)

Definidas en `apps/terminologia/migrations/0002_reglas_v5.py` y `0003_busqueda_y_vectores.py`:

| Función                                     | Migración | Qué devuelve                                                                                                                                                          |
| ------------------------------------------- | --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `sintomas_disponibles(refset)`              | 0002      | Los síntomas **ofrecibles**: concepto activo, clasificación vigente *aprobada* y término preferido en el refset. Es la definición única de «se puede ofrecer» (RN01). |
| `normalizar_termino(texto)`                 | 0003      | El texto en minúsculas (con la collation ICU `und-x-icu`), sin tildes y conservando la ñ. Es la misma expresión que la columna `termino_normalizado`.                 |
| `coincidencias_sintomas(refset)`            | 0003      | Todas las descripciones que pueden coincidir, con su síntoma y si son preferidas. Es la base de las tres búsquedas siguientes.                                        |
| `buscar_exacta(q, refset, limite)`          | 0003      | Capa 1: término normalizado **igual** a la consulta normalizada.                                                                                                      |
| `buscar_prefijo(q, refset, limite)`         | 0003      | Capa 1: término que **empieza** con la consulta (`LIKE 'q%'`, con los comodines escapados).                                                                           |
| `buscar_lexica(q, refset, limite, sim_min)` | 0003      | Capa 2: similitud por **trigramas** mayor o igual a `sim_min`, con `pg_trgm`.                                                                                         |
| `vectores_semanticos(refset, modelo)`       | 0003      | Capa 3: los vectores del modelo pedido, solo de síntomas ofrecibles.                                                                                                  |

Cada búsqueda devuelve **un candidato por concepto**: si varias descripciones del mismo concepto coinciden, se queda la preferida o la de mayor similitud.

**Normalizar en SQL** evita tener que replicar `normalizacion.py` en TypeScript: la Edge Function manda la consulta tal cual y la función SQL la normaliza.

**Por qué la collation ICU (API-07):** `lower()` depende del *locale* de la base. Con locale C, `lower('FIÉBRE')` da `fiÉbre`. ICU da el mismo resultado en cualquier servidor.

---

## 6. Mitad online: la Edge Function

### 6.1 Qué es una Edge Function

Una Edge Function de Supabase es código TypeScript que corre en **Deno**, un entorno de ejecución de JavaScript y TypeScript del creador de Node, dentro del **edge-runtime** de Supabase. Cada instancia en ejecución se llama **worker**, y es un *isolate* de V8: un espacio aislado con su propia memoria. Supabase crea workers cuando llegan requests y los recicla después de un tiempo (como mucho 150 s en el plan Free) o cuando no se usan.

Todo lo que se guarda en variables globales (el modelo cargado, los vectores) **vive mientras viva el worker**. El primer request de un worker nuevo paga la carga: eso es el **arranque en frío** (sección 11).

### 6.2 Archivos y responsabilidades (`supabase/functions/terminologia/`)

| Archivo          | Responsabilidad                                                                                                                               | Piezas principales                                                                   |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `index.ts`       | **Punto de entrada.** Lee la configuración del entorno, arma las dependencias y arranca el servidor. Es el único archivo que toca `Deno.env`. | `variable()`, `Deno.serve(app.fetch)`                                                |
| `app.ts`         | **Capa HTTP.** Rutas, validación de parámetros, API key, CORS, códigos de error, OpenAPI y Swagger. No sabe buscar.                           | `crearApp()`, `leerClaves()`, `clavesDelEntorno()`, `consumidorDe()`, esquemas zod   |
| `orquestador.ts` | **La cascada.** Decide qué capas consultar y en qué orden, combina y deduplica.                                                               | `buscarSintomas()`, `LEXICO_CORTE = 0.8`, `LEXICO_SIMILITUD_MIN = 0.5`               |
| `repositorio.ts` | **Acceso a datos.** Conexión a PostgreSQL y llamadas a las funciones SQL. Distingue «la base no responde» (503) de «error de SQL» (500).      | `crearRepositorio()`, `consultar()`                                                  |
| `semantica.ts`   | **Capa 3, parte online.** Índice en memoria, coseno, deduplicación y filtro RN01.                                                             | `IndiceSemantico`, `CapaSemantica`                                                   |
| `codificador.ts` | **El modelo.** Carga E5 con transformers.js desde Storage y convierte texto en vector.                                                        | `crearCodificador()`                                                                 |
| `tipos.ts`       | **Tipos compartidos** y el contrato interno entre módulos.                                                                                    | `Candidato`, `Repositorio`, `Codificador`, `ErrorDeBase`                             |
| `deno.json`      | **Dependencias** con versión fija (*import map*).                                                                                             | Hono 4.13.13, zod-openapi 1.6.3, zod 4.6.5, postgres.js 3.4.9, transformers.js 3.8.1 |

**Por qué está separado así: inyección de dependencias.** `crearApp()` recibe el repositorio, la capa semántica y las claves como parámetros, en vez de crearlos. En producción, `index.ts` le pasa los reales; en los tests (`supabase/functions/tests/terminologia_test.ts`), se le pasan **falsos** que devuelven datos fijos. Así se prueba toda la lógica HTTP y la cascada sin base de datos ni modelo.

### 6.3 Las bibliotecas

- **Hono**: un *framework* web mínimo, como Express pero para *runtimes* modernos. Define rutas y *middlewares*.
- **zod** + **@hono/zod-openapi**: zod define esquemas («`q` es un texto de 3 o más caracteres») que sirven a la vez para **validar** el request y para **generar la especificación OpenAPI**. Una sola fuente de verdad: si cambia el esquema, cambian la validación y la documentación.
- **postgres.js**: cliente de PostgreSQL. Se conecta directo a la base, no por la API REST de Supabase (PostgREST), porque las tablas no están expuestas (sección 12).
- **transformers.js**: la versión JavaScript de la biblioteca de Hugging Face. Corre modelos ONNX.

---

## 7. Recorrido completo de un request

Ejemplo: `GET /terminologia/sintomas?q=tengo chuchos de frío&limite=5`, con `X-API-Key` y `x-region: us-west-2`.

```
Cliente
  │ HTTPS
  ▼
Gateway de Supabase ── lee x-region → elige el worker en us-west-2
  │                  ── verify_jwt = false: no exige JWT de Supabase
  ▼
index.ts ─ Deno.serve(app.fetch)                     [solo en el arranque: arma las dependencias]
  ▼
app.ts
  1. middleware CORS (/sintomas)                   → agrega Access-Control-Allow-Origin: *
  2. middleware de método y clave (/sintomas)
       ¿método GET? si no → 405
       consumidorDe(X-API-Key, claves)             → comparación en tiempo constante
       ¿clave válida? si no → 401
  3. validación zod de q y limite                  → si falla → 400 con {"detalle"}
  4. handler: buscarSintomas(q, limite, repositorio, semantica, opciones)
  ▼
orquestador.ts · buscarSintomas()
  a. repositorio.exacta()      → SQL buscar_exacta()           ¿hay? → devolver «exacta» (fin)
  b. en paralelo (Promise.all):
       repositorio.prefijo()   → SQL buscar_prefijo()
       repositorio.lexica()    → SQL buscar_lexica(…, 0.5)
     combina: primero los de prefijo, después los léxicos; sinRepetidos()
  c. ¿sin resultados o mejor similitud léxica < 0,8?
       sí → semantica.buscar(q, limite)
  ▼
semantica.ts · CapaSemantica.buscar()
  en paralelo:
    cargarIndice()  → (primera vez en el worker) repositorio.vectores() → SQL vectores_semanticos()
                      → IndiceSemantico.desdeFilas(): matriz de 2217 × 384 en memoria
    codificador.codificar("query: tengo chuchos de frío")   → codificador.ts → transformers.js
  IndiceSemantico.buscar(vector, limite × 2, umbral)       → coseno contra las 2217 filas, orden, uno por SCTID
  repositorio.disponibles(refset, sctids)                  → SQL sintomas_disponibles() … WHERE sctid = ANY(…)
  filtra los no vigentes (RN01) y recorta a limite
  ▼
orquestador.ts: une con lo anterior, sinRepetidos(), recorta a limite
  ▼
app.ts: registra el evento (consumidor, cantidad, estrategias, ms) y responde 200 con JSON
```

Si en cualquier punto la base no responde, `repositorio.ts` lanza `ErrorDeBase` y `app.onError` la convierte en **503**. Cualquier otro error da **500**, sin detalles internos en el cuerpo pero registrado en el log. Si falla solo el modelo, el orquestador lo registra (`alFallarSemantica`) y responde **200** con lo que tengan las capas 1 y 2: es la **degradación elegante**.

**¿Por qué el filtro RN01 en cada request?** Los vectores se cargan una vez por worker. Si mientras el worker vive se rechaza un síntoma en la base, sus vectores siguen en memoria. Volver a preguntar a la base por los pocos SCTID candidatos (una consulta chiquita con `ANY`) garantiza que **nunca se ofrezca un concepto rechazado**. Se piden `limite × 2` candidatos al índice porque algunos pueden caer en el filtro.

---

## 8. Las tres capas de búsqueda, con su teoría

### 8.1 La cascada y por qué tiene ese orden

| Capa | Estrategia  | Resuelve                                                     | Costo           |
| ---- | ----------- | ------------------------------------------------------------ | --------------- |
| 1    | `exacta`    | «fiebre», «FIÉBRE»                                           | Mínimo (índice) |
| 1    | `prefijo`   | «cefal» → cefalea (autocompletar mientras tipea)             | Bajo            |
| 2    | `lexica`    | «fiebrre», «dolr abdominal» (errores de tipeo)               | Medio           |
| 3    | `semantica` | «me falta el aire» → disnea; «chuchos de frío» → escalofríos | Alto (modelo)   |

Se va **de lo más barato y seguro a lo más caro y difuso**. Si hay una coincidencia exacta, no tiene sentido sugerir otra cosa. Prefijo y léxica se combinan porque se complementan: el prefijo no tiene similitud, así que no corta la cascada. La semántica entra solo si no hubo nada o si lo mejor de la léxica es dudoso (menor a 0,8).

### 8.2 Normalización (capas 1 y 2)

Antes de comparar, consulta y términos pasan por la misma transformación: minúsculas y sin tildes, conservando la ñ («Náuseas» → «nauseas»). No quita puntuación ni junta espacios (API-06). La capa 3 **no** normaliza, porque el modelo entiende tildes y mayúsculas.

### 8.3 Trigramas (capa 2)

Un **trigrama** es una secuencia de 3 caracteres consecutivos. `pg_trgm` agrega espacios a los bordes de cada palabra y extrae sus trigramas:

```
«fiebre»  → {"  f", " fi", "fie", "ieb", "ebr", "bre", "re "}
«fiebrre» → {"  f", " fi", "fie", "ieb", "ebr", "brr", "rre", "re "}
```

La **similitud** es la proporción de trigramas compartidos sobre el total de trigramas distintos (índice de Jaccard):

```
similitud = |A ∩ B| / |A ∪ B|  =  6 / 9  ≈ 0,67
```

Un error de tipeo cambia pocos trigramas, así que la similitud sigue alta. El operador `%` filtra por un umbral (`pg_trgm.similarity_threshold`, que `buscar_lexica` fija en 0,5). El **índice GIN** sobre los trigramas (`ix_descripcion_normalizado_trgm`) evita comparar contra todas las filas.

**Límite:** los trigramas comparan letras, no significado. «Me falta el aire» y «disnea» no comparten casi ningún trigrama. Para eso está la capa 3.

### 8.4 Embeddings y similitud coseno (capa 3)

Un **embedding** es un vector de números (acá, 384) que representa el **significado** de un texto. Un modelo entrenado con millones de pares de frases ubica los textos que significan lo mismo **cerca** en ese espacio de 384 dimensiones, aunque no compartan palabras.

La cercanía se mide con la **similitud coseno**, el coseno del ángulo entre dos vectores:

```
cos(a, b) = (a · b) / (‖a‖ · ‖b‖)
```

- 1: misma dirección (mismo significado);
- 0: sin relación;
- valores negativos: direcciones opuestas (en la práctica, poco frecuentes con estos modelos).

**El truco que hace todo barato:** si todos los vectores se **normalizan** a largo 1 (‖v‖ = 1), el coseno es simplemente el **producto escalar** `a · b = Σ aᵢ·bᵢ`. Eso hace `IndiceSemantico.buscar()`: 2217 productos escalares de 384 multiplicaciones cada uno, ≈ 850 000 operaciones, que tardan milisegundos. No hace falta una base vectorial como pgvector para este tamaño.

**La matriz contigua:** los 2217 vectores se guardan en un único `Float32Array` de 2217 × 384 posiciones, una fila detrás de otra. Recorrer memoria contigua es mucho más rápido que recorrer 2217 objetos sueltos.

**Similitud no es equivalencia clínica:** que «dolor en el pecho» y «dolor torácico» den 0,95 indica que son textos parecidos, no que el sistema haya diagnosticado algo. Por eso el médico siempre elige.

---

## 9. El modelo semántico: E5, recorte y cuantización

### 9.1 E5 small multilingüe

Se usa `intfloat/multilingual-e5-small`: un modelo tipo **transformer** (como BERT, de 12 capas) entrenado para producir embeddings en unos 100 idiomas. Tiene ~118 M de parámetros.

Cómo se obtiene el vector de un texto:

1. **Prefijo:** E5 se entrenó con prefijos que indican la tarea. Como acá se compara texto corto con texto corto (tarea **simétrica**), se usa `"query: "` en los dos lados: `"query: me falta el aire"`.
2. **Tokenización:** el texto se parte en **tokens**, piezas de palabra de un vocabulario fijo. E5 usa un tokenizer **Unigram** (SentencePiece): «escalofríos» puede quedar como `▁escalo` + `fríos`. Cada token tiene un número (id).
3. **Embeddings de entrada:** cada id se reemplaza por su fila en la **tabla de embeddings**, una matriz de vocabulario × 384.
4. **Transformer:** las 12 capas de atención mezclan la información entre tokens. Sale un vector de 384 por token, que ahora «sabe» de su contexto.
5. **Mean pooling:** se promedian los vectores de todos los tokens reales (sin el relleno) y queda un único vector de 384 para el texto.
6. **Normalización:** se divide por su largo, para que mida 1.

### 9.2 Por qué hubo que recortar el vocabulario

E5 multilingüe tiene **250 002 tokens** de ~100 idiomas. La tabla de embeddings ocupa 250 002 × 384 ≈ **96 M de los 118 M de parámetros**: el 80 % del modelo es vocabulario, casi todo de idiomas que no usamos. Cuantizado (q8) pesaba 118 MB y necesitaba ≈ 285 MB de memoria en el worker. El límite es 256 MB.

**El recorte** (SEM-01) conserva solo:

- los tokens que aparecen al tokenizar un corpus castellano: las descripciones de los 15 777 síntomas, el glosario y las 50 000 palabras más frecuentes del castellano;
- los tokens especiales y todas las piezas de un carácter, para que casi nada caiga en `<unk>` (desconocido).

**¿Por qué el resto de la red no cambia?** La tabla de embeddings es una búsqueda por id: quitar filas que nunca se usan no altera ninguna otra capa. Y como el tokenizer Unigram elige la segmentación más probable, si conservamos todas las piezas de la segmentación original de un texto, esa sigue siendo la mejor: **el texto se tokeniza igual y su vector es idéntico**. Se verificó con las 20 311 descripciones: ninguna cambió de tokens.

Resultado: de 118 MB a **35 MB** en q8.

Los scripts del recorte están en el laboratorio, fuera del repo: `C:\TTPS\capa3_semantica\recortar_vocabulario.py` y `verificar_recorte.py`.

### 9.3 Cuantización: fp32, fp16 y q8

Cada parámetro del modelo es un número. **Cuantizar** es guardarlo con menos bits:

| Formato | Bits por número     | Tamaño (modelo recortado) | Precisión                  |
| ------- | ------------------- | ------------------------- | -------------------------- |
| fp32    | 32 (punto flotante) | 139 MB                    | Referencia                 |
| fp16    | 16 (punto flotante) | 69 MB                     | Prácticamente igual a fp32 |
| **q8**  | 8 (entero)          | **35 MB**                 | Pierde algo                |

En **q8**, cada tensor se guarda como enteros de −128 a 127, más una escala para volver a número real: `real ≈ entero × escala`. Ocupa la cuarta parte que fp32, pero redondea.

**Lo que pasó:** fp16 entraba en el edge-runtime local, pero **en Supabase daba `546 WORKER_RESOURCE_LIMIT`** ya al descargarlo: Supabase aplica límites más estrictos que la imagen local. Para que funcionaran las tres capas, se pasó a **q8**.

**El costo, medido:** con 15 consultas de prueba, el primer resultado coincide con E5 completo en 10 de 15 con q8, contra 15 de 15 con fp16. En los casos coloquiales reales casi no se nota: «chuchos de frío» → escalofríos 0,968 y «panza» → dolor abdominal 0,956.

El camino para volver a fp16 quedó listo en `codificador.ts`. Como Storage del plan Free acepta archivos de hasta 50 MB y fp16 pesa 69 MB, el archivo se partió en dos (`model_fp16.onnx.parte0` y `.parte1`, con un manifiesto `.partes.json`). Una caché propia le entrega a transformers.js un *stream* que concatena las partes.

### 9.4 ONNX y transformers.js

**ONNX** (*Open Neural Network Exchange*) es un formato estándar para guardar un modelo entrenado como un grafo de operaciones, independiente del *framework* con que se entrenó (PyTorch, TensorFlow). **ONNX Runtime** lo ejecuta, y hay versiones para Python, C++, navegador y Deno.

Eso permite la regla de oro con dos lenguajes:

- **offline**, `semantica.CodificadorOnnx` usa `onnxruntime` y `tokenizers` en Python;
- **online**, `codificador.ts` usa transformers.js en Deno;
- los dos leen **el mismo `.onnx` y el mismo `tokenizer.json`**.

Medido con «query: me falta el aire», los vectores coinciden hasta el redondeo.

Detalles de `codificador.ts`:

- Usa la *build web* de transformers.js, porque la de Node importa `sharp`, una biblioteca nativa que el edge-runtime no soporta.
- `device: "auto"`: el edge-runtime trae su propio ONNX Runtime nativo, y «auto» deja que lo use en CPU.
- `env.remoteHost` apunta al bucket `modelos` de Storage: el modelo no entra en el *bundle* de 20 MB, así que se descarga en el arranque en frío.
- `pipeline("feature-extraction", ...)` se crea una sola vez por worker. Si falla, se borra para reintentar en el próximo request.

---

## 10. Cómo está montado en Supabase

**Proyecto:** `svxmwjvsnaqjhowilzgw` («LucianoVaralli's Project»), región **us-west-2** (Oregón), PostgreSQL 17, plan Free. Pertenece a la organización de otro integrante: para crear secretos hace falta rol Owner o Administrator.

| Pieza de Supabase                     | Qué tiene                                                                                                                                                                                                                                                                                                                 | Cómo se carga                                                                                         |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| **Database** (PostgreSQL)             | Tablas, funciones SQL, `pg_trgm`, RLS. 1500 síntomas, 86 expresiones coloquiales y 2217 vectores por modelo.                                                                                                                                                                                                              | `migrate`, `importar_rf2`, `cargar_coloquiales` e `indexar_vectores`, con `DATABASE_URL` de Supabase. |
| **Edge Function** `terminologia`      | El código de `supabase/functions/terminologia/`.                                                                                                                                                                                                                                                                          | `npx supabase functions deploy terminologia --project-ref <ref> --no-verify-jwt --use-api`            |
| **Storage**, bucket público `modelos` | `e5-small-es-q8-v1/` (en uso) y `e5-small-es-fp16-v1/` (alternativa partida).                                                                                                                                                                                                                                             | `npx supabase storage cp ...` (README, sección de despliegue).                                        |
| **Secretos de la función**            | `SNOMED_API_KEY_*` (una por consumidor; hasta terminar la migración convive con la lista anterior `SNOMED_API_KEYS`), `SNOMED_MODELOS_URL`, `SNOMED_MODELO_SEMANTICO=e5-small-es-q8-v1`, `SNOMED_MODELO_DTYPE=q8`, `SNOMED_PUBLICACION`, `SNOMED_REFSET_IDIOMA`. Supabase agrega solo `SUPABASE_URL` y `SUPABASE_DB_URL`. | `npx supabase secrets set --env-file data/claves_api.env` y `--env-file data/funcion.env`.            |
| **Vault**                             | `terminologia_clave_calentador`: la clave que usa el ping.                                                                                                                                                                                                                                                                | `scripts/programar_calentamiento.py`.                                                                 |
| **pg_cron + pg_net**                  | Jobs `calentar-terminologia` (cada 30 s) y `limpiar-historial-calentamiento` (`17 3 * * *`).                                                                                                                                                                                                                              | `scripts/programar_calentamiento.py`.                                                                 |

`supabase/config.toml` declara la función con `verify_jwt = false`, para que los clientes no necesiten el JWT de Supabase: el acceso lo controla la API key propia.

**Swagger:** Supabase fuerza `Content-Type: text/plain` en el HTML de las funciones del dominio `*.supabase.co`. Se verificó con `curl` el 2026-10-28, y la documentación de Supabase lo presenta como una medida de seguridad del dominio compartido. Por eso `/terminologia/docs` se ve como código. La solución fue `docs/swagger.html`, una página estática que se abre localmente y lee `openapi.json`, con CORS abierto y la URL del servidor absoluta.

---

## 11. Rendimiento: workers, arranque en frío, región y calentamiento

### 11.1 Arranque en frío

Un worker nuevo, antes de su primera búsqueda semántica, tiene que:

1. descargar el modelo de Storage (35 MB) y crear la sesión de ONNX: ≈ 1 a 1,4 s;
2. leer los 2217 vectores de la base y armar la matriz.

Son ≈ **3,4 s**. Con el worker caliente, una búsqueda tarda **0,46 a 0,83 s**, y la mayor parte es el viaje a la base. Codificar la consulta tarda ≈ 14 ms.

### 11.2 La región (API-19)

Supabase ejecuta la función en la región **más cercana al cliente**. Desde Argentina, esa es São Paulo (`sa-east-1`), pero la base y Storage están en Oregón (`us-west-2`). Cada consulta SQL cruzaba el continente (≈ 200 ms por viaje, y una búsqueda hace varios), y además los workers de São Paulo se reciclaban y recargaban todo: **5 a 8 s** por búsqueda.

Con el encabezado `x-region: us-west-2` (o `?forceFunctionRegion=us-west-2`), el *gateway* ejecuta la función **al lado de la base**: los viajes a la base pasan a ser de milisegundos. Es una decisión **provisional**: si el equipo migra el proyecto a `sa-east-1`, el encabezado deja de hacer falta, pero cambia la URL.

### 11.3 La función caliente (API-18)

Para que los usuarios casi nunca paguen el arranque en frío, `pg_cron`, el planificador de tareas dentro de PostgreSQL, ejecuta cada 30 s una llamada HTTP con `pg_net` a la propia API:

- es una búsqueda que llega a la capa semántica («me falta el aire»), para que se carguen el modelo y los vectores;
- fuerza `x-region: us-west-2`;
- lleva la clave del consumidor `calentador`, guardada en **Vault**: el texto del job no contiene la clave, la lee de `vault.decrypted_secrets`.

Límites:

- un worker vive como mucho 150 s, así que puede haber un hueco frío de hasta 30 s después de reciclarse;
- son ≈ 86 400 invocaciones al mes, y el plan Free incluye 500 000;
- `limpiar-historial-calentamiento` borra cada madrugada el historial de `pg_cron`, que crece 2880 filas por día.

Para apagar el calentamiento: `python scripts/programar_calentamiento.py --quitar`.

---

## 12. Seguridad

### 12.1 API keys

- Cada consumidor tiene su propia clave: `orquestador`, `grupo1` a `grupo10` y `calentador`. Se generaron con `secrets.token_urlsafe` de Python, un generador criptográficamente seguro.
- Viajan en el encabezado `X-API-Key`.
- Están en el archivo `data/claves_api.env`, que no se versiona, como una variable por consumidor (`SNOMED_API_KEY_GRUPO1=...`). Se cargan en Supabase como secretos. `app.clavesDelEntorno()` las junta todas; también acepta el formato anterior, `SNOMED_API_KEYS=nombre:clave,...`.
- **Ventajas de una clave por consumidor:** se puede rotar o revocar una sola, y cada búsqueda queda registrada con el nombre del consumidor.

**Comparación en tiempo constante (`app.consumidorDe()`).** Una comparación normal (`a === b`) se detiene en el primer carácter distinto. Midiendo cuánto tarda la respuesta, un atacante podría ir adivinando la clave carácter por carácter: es un **ataque de temporización**. La función compara **todos** los bytes con XOR y acumula las diferencias, y además recorre **todas** las claves, así que tarda lo mismo acierte o no.

### 12.2 RLS: por qué la base no queda expuesta

Supabase expone automáticamente las tablas por una API REST (PostgREST) con la clave pública `anon`. **RLS** (*Row Level Security*) es un mecanismo de PostgreSQL que filtra las filas por políticas. Con RLS activado y **ninguna política**, PostgREST no devuelve ninguna fila (API-10). La Edge Function se conecta directamente a PostgreSQL con `SUPABASE_DB_URL`, un rol con permisos, así que sí puede leer.

### 12.3 CORS

**CORS** (*Cross-Origin Resource Sharing*) es la regla del navegador que impide que una página de un sitio lea respuestas de otro sitio, salvo que ese otro sitio lo permita con encabezados `Access-Control-Allow-*`. La API responde `Access-Control-Allow-Origin: *` en `/sintomas` y `/openapi.json`, para que funcionen `swagger.html` y un eventual frontend.

**El riesgo:** si un frontend llama directo, la clave queda visible en el navegador. Por eso el instructivo recomienda llamar siempre desde el backend. CORS no afecta a Postman ni a los backends: es una regla del navegador.

### 12.4 Lo que no se versiona

Archivos RF2, claves, `.env.supabase`, vectores y modelos (`data/`). Lo exige el `AGENTS.md` de la API y la licencia SNOMED (API-14).

---

## 13. Tests y verificación

| Qué                                                                    | Cómo                                                                                                               | Resultado al 2026-10-28 |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | ----------------------- |
| **Python** (importación, curaduría, subconjunto, SQL, capas, glosario) | `poetry run pytest` contra el contenedor Docker `snomed-test-db` (postgres:17, `127.0.0.1:5433`)                   | 127 de 127              |
| **Deno** (HTTP, códigos, CORS, claves, cascada, índice, RN01)          | `deno test` con la imagen `denoland/deno:2.9.7`, con repositorio y codificador falsos                              | 34 de 34                |
| **De punta a punta** contra Supabase                                   | `python scripts/prueba_punta_a_punta.py https://svxmwjvsnaqjhowilzgw.supabase.co/functions/v1 data/claves_api.env` | «Todo OK»               |

**Protección de los tests:** `conftest.py`, en la raíz, y `config/proteccion_tests.py` abortan la suite si `DATABASE_URL` contiene «supabase» o «pooler». Los tests borran y recrean datos: nunca tienen que correr contra la base publicada.

**Revisión de calidad:** el código y los documentos del repositorio, además de este documento, pasaron por el subagente `revisor-calidad` hasta quedar APROBADOS.

---

## 14. Cronología de lo que se hizo

Todo el 2026-10-28, salvo que se indique otra fecha.

1. **Prueba de viabilidad del modelo:** E5 completo no entraba en 256 MB (≈ 285 MB medidos). Decisión del usuario: **recortar el vocabulario**. Laboratorio en `C:\TTPS\capa3_semantica`.
2. **Documentación primero:** `docs/DECISIONES.md` v1.3 (API-15 a API-17, CUR-05, SEM-01 y SEM-02), `docs/CONTRATO_API.md` v2.0 y `sistema/DECISIONES.md` v1.3 (D-09: contrato definido).
3. **Protección de tests** en la raíz (`conftest.py`).
4. **Subconjunto CUR-05** (`subconjunto.py`): primera versión por generalidad, con 16,7 % de no-manifestaciones, que quedó rechazada; versión por familias, con ≈ 3 %.
5. **Migración 0003:** funciones SQL de búsqueda, `pg_trgm` y su índice (que faltaban), tablas `expresion_coloquial` y `texto_indexado`, y RLS.
6. **Servicios Python** convertidos en envoltorios de las funciones SQL; capa 3 en Python; comandos `cargar_coloquiales` e `indexar_vectores`.
7. **Edge Function** en Deno, con sus tests.
8. **Carga en Supabase:** migración, importación de 1500 síntomas, 86 expresiones coloquiales y vectores.
9. **Despliegue:** fp16 dio 546 en Supabase → paso a **q8** para que corran las tres capas.
10. **Latencia:** se midieron 5–8 s desde Argentina.
    - Primero se agregó la **función caliente** (API-18).
    - Después, con datos, el usuario eligió **forzar la región** de la base en los clientes (API-19): ≈ 0,5 s.
11. **CORS** abierto (confirmado por el usuario).
12. **Swagger:** se descubrió que Supabase sirve el HTML como texto → `docs/swagger.html`, CORS en `openapi.json` y servidor absoluto.
13. **Claves:** se ampliaron a 10 grupos y se pasó a una variable por consumidor. La clave de `grupo3`, dañada al editar el archivo a mano, se regeneró.
14. **Instructivo para los grupos** (`INSTRUCTIVO_GRUPOS.md`) y este documento.

**Correcciones al código de compañeros** (para avisarles):

- `capa2_lexica.py` usaba una cláusula SQL que no existía (`ELEGIBLE_DESC_CLAUSE`);
- ninguna migración creaba `pg_trgm`;
- `config/auth.py` fallaba si faltaba la clave, en vez de responder 401;
- `test_orquestador.py` tenía un bloque muerto.

---

## 15. Operación: cómo hacer cada cosa

Todo desde `API_SNOMED/`, en Git Bash o PowerShell.

| Tarea                                 | Comando                                                                                                                                                                              |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Correr los tests de Python            | `poetry run pytest` (con `snomed-test-db` levantado: `docker start snomed-test-db`)                                                                                                  |
| Correr los tests de Deno              | `docker run --rm -v "<ruta>/supabase/functions:/app" -v deno-cache:/deno-dir -w /app denoland/deno:2.9.7 test --allow-env --config terminologia/deno.json tests/`                    |
| Redesplegar la función                | `npx supabase functions deploy terminologia --project-ref svxmwjvsnaqjhowilzgw --no-verify-jwt --use-api`                                                                            |
| Cargar o cambiar claves               | Editar `data/claves_api.env` → `npx supabase secrets set --env-file data/claves_api.env --project-ref svxmwjvsnaqjhowilzgw`                                                          |
| Agregar un grupo                      | Agregar `SNOMED_API_KEY_GRUPO11=<python -c "import secrets; print(secrets.token_urlsafe(32))">` y cargar los secretos. No hace falta redesplegar.                                    |
| Rotar la clave de un grupo            | Reemplazar el valor de su línea y cargar los secretos.                                                                                                                               |
| Probar la API publicada               | `python scripts/prueba_punta_a_punta.py https://svxmwjvsnaqjhowilzgw.supabase.co/functions/v1 data/claves_api.env`                                                                   |
| Ver los logs                          | Dashboard de Supabase → Edge Functions → `terminologia` → Logs (eventos `busqueda`, `semantica_no_disponible`, `base_no_disponible`, `error`).                                       |
| Reprogramar o quitar el calentamiento | `python scripts/programar_calentamiento.py --url https://svxmwjvsnaqjhowilzgw.supabase.co --claves data/claves_api.env` / `--quitar` (con `DATABASE_URL` de Supabase en el entorno). |
| Ampliar el subconjunto                | `importar_rf2 <release> --maximo N` y después `indexar_vectores` (los vectores dependen del subconjunto).                                                                            |
| Recargar los 15 777                   | `importar_rf2 <release> --maximo 0` + `indexar_vectores` (habría que evaluar pgvector y la memoria del worker).                                                                      |
| Cambiar el glosario                   | Editar `glosario/coloquiales.tsv` → `cargar_coloquiales` → `indexar_vectores`.                                                                                                       |

Los secretos nuevos rigen en los workers que se crean después de cargarlos. Los que ya estaban corriendo los toman al reciclarse, en un máximo de ≈ 2,5 minutos.

---

## 16. Límites conocidos y pendientes

**Límites:**

- **Negaciones:** «no tengo fiebre» puede devolver fiebre. Ni los trigramas ni el modelo de embeddings entienden la negación.
- **Umbral semántico en 0:** la capa 3 siempre devuelve algo, aunque sea lejano («xqzxqz» trae resultados de baja similitud). Falta calibrarlo con un conjunto de prueba distinto del glosario.
- **q8 pierde algo de calidad** frente a fp16 (sección 9.3).
- **Sin validación clínica:** el glosario, las semillas y las reglas CUR-01 y CUR-02 son del equipo, y faltan validar por el Gerente médico. La muestra incluye casos dudosos como «fiebre palúdica» y «dolor óseo maligno».
- **El subconjunto está sesgado hacia el dolor por localización**, la familia más grande.

**Pendientes** (detalle en `docs/DECISIONES.md`, sección Pendientes):

- confirmar formalmente q8, para citarlo en SEM-01;
- terminar la migración de claves: `secrets set`, probar `grupo3`, `secrets unset SNOMED_API_KEYS` y borrar `data/claves_api.env.anterior`;
- decidir con el equipo si se migra a `sa-east-1` (cambia la URL en `docs/swagger.html`, el contrato, el README, el calentamiento y `SNOMED_MODELOS_URL`);
- decidir con el grupo si se retira o se alinea el endpoint Django (`controller.py`), que no sigue el contrato v2.x;
- traer al repo los scripts que generan el modelo recortado, por reproducibilidad;
- propagar el contrato al LEL v3.2 (S13) y al Análisis v1.1;
- commitear: no hay nada commiteado todavía.

---

## 17. Glosario

| Término               | Significado                                                                                         |
| --------------------- | --------------------------------------------------------------------------------------------------- |
| **Arranque en frío**  | Primera ejecución de un worker nuevo, que paga la carga del modelo y los vectores.                  |
| **bytea**             | Tipo de PostgreSQL para datos binarios. Guarda los vectores como bytes.                             |
| **CORS**              | Regla del navegador sobre qué sitios pueden leer respuestas de otros sitios.                        |
| **Coseno**            | Medida de similitud entre vectores según el ángulo; con vectores de largo 1 es el producto escalar. |
| **Cuantización**      | Guardar los parámetros de un modelo con menos bits (fp16, q8).                                      |
| **Edge Function**     | Función TypeScript que Supabase ejecuta en Deno, cerca del cliente o en la región que se fuerce.    |
| **Embedding**         | Vector que representa el significado de un texto.                                                   |
| **FSN**               | *Fully Specified Name*: nombre técnico de un concepto, con etiqueta semántica.                      |
| **GIN**               | Tipo de índice de PostgreSQL apto para trigramas.                                                   |
| **Idempotente**       | Que ejecutarlo dos veces da el mismo resultado que una.                                             |
| **Isolate**           | Espacio de ejecución aislado de V8; cada worker es uno.                                             |
| **Mean pooling**      | Promediar los vectores de los tokens para obtener uno por texto.                                    |
| **ONNX**              | Formato estándar de modelos; ONNX Runtime los ejecuta.                                              |
| **OpenAPI**           | Especificación estándar que describe una API en JSON; Swagger y Postman la leen.                    |
| **pg_cron / pg_net**  | Extensiones de PostgreSQL para programar tareas y hacer llamadas HTTP.                              |
| **pg_trgm**           | Extensión de PostgreSQL para similitud por trigramas.                                               |
| **Polijerarquía**     | Que un concepto tenga varios padres en la jerarquía «es un».                                        |
| **Refset de idioma**  | Conjunto de referencia que dice qué descripciones son preferidas o aceptables en un idioma.         |
| **RF2**               | Formato de distribución de SNOMED: archivos TSV versionados por fila.                               |
| **RLS**               | *Row Level Security*: filtro de filas por políticas en PostgreSQL.                                  |
| **SCTID**             | Identificador de un componente de SNOMED; se trata como texto.                                      |
| **Tokenizer Unigram** | Algoritmo que parte el texto en piezas eligiendo la segmentación más probable.                      |
| **Trigrama**          | Secuencia de 3 caracteres consecutivos.                                                             |
| **Vault**             | Almacén cifrado de secretos dentro de la base de Supabase.                                          |
| **Worker**            | Instancia en ejecución de una Edge Function.                                                        |
