# API de terminología SNOMED CT — prototipo

> Prototipo para la materia, no implementación productiva. Requisitos clínicos y funcionales pendientes de validación con el Product Owner.

## Objetivo

Ofrecer búsqueda de **síntomas** de SNOMED CT (Edición Argentina; LEL O17 y S13), devolviendo candidatos trazables con identificadores SCTID. El profesional confirma la selección: **el sistema no debe inferir ni asignar automáticamente un diagnóstico**.

## Estado actual (2026-11-02)

| Parte | Estado |
|---|---|
| Modelo de datos V5, importador RF2, curaduría CUR-01 + CUR-02 | Implementados y cargados en Supabase (proyecto de `sa-east-1` desde el 2026-11-02, API-23) |
| Subconjunto de trabajo CUR-05 (1500 de 15 777 síntomas) | Implementado y cargado en Supabase |
| Contrato v2.3: endpoint único con códigos HTTP | Definido ([docs/CONTRATO_API.md](docs/CONTRATO_API.md)) |
| Funciones SQL de búsqueda, glosario coloquial y vectores (migración 0003) | Aplicados en Supabase: 86 expresiones y 2217 vectores |
| Edge Function `terminologia` (las 3 capas) | **Desplegada en el proyecto nuevo** (`hwmpslajqivdqeaylhdc`, `sa-east-1`) y probada de punta a punta el 2026-11-02 (API-23). El proyecto anterior (`svxmwjvsnaqjhowilzgw`) está restringido por exceso de Cached Egress (`402`, API-22) |
| Modelo semántico en Hugging Face Hub (API-22) | Repositorio privado `MATIASEC/snomed-modelos-e5-es`, commit `8c123ff`, verificado contra las huellas |
| Función caliente (API-18) | **Quitada el 2026-11-02** (API-22). Vuelve cuando el modelo se descargue de Hugging Face y se verifiquen sus límites de descarga (API-22, punto 6) |
| Tests | pytest: 127 de 127 con PostgreSQL 17 local; Deno: 41 de 41 (2026-11-02) |

Decisiones en [docs/DECISIONES.md](docs/DECISIONES.md), modelo en [docs/MODELO_DATOS.md](docs/MODELO_DATOS.md) e importación en [docs/IMPORTACION.md](docs/IMPORTACION.md).

## Arquitectura: offline y online

Supabase no ejecuta Python (API-16). El trabajo se divide en dos mitades:

| Mitad | Cuándo corre | Dónde |
|---|---|---|
| **Offline**: importar RF2, curar, elegir el subconjunto, cargar el glosario y calcular los vectores | Una vez por release, en una máquina con la release | Django/Python: `importar_rf2`, `cargar_coloquiales`, `indexar_vectores` |
| **Online**: cada búsqueda | Por request | Edge Function `terminologia` de Supabase (Deno + TypeScript) |

La lógica de las capas exacta, prefijo y léxica vive en **funciones SQL** (migración 0003), que llaman tanto la Edge Function como los servicios Python. La capa semántica tiene la misma lógica en `supabase/functions/terminologia/semantica.ts` y en `apps/terminologia/services/capa3_semantica.py`.

## Búsqueda en tres capas

1. **Exacta y prefijo:** término normalizado igual a la consulta o que empieza con ella, entre preferidos y sinónimos activos. Índice B-tree `text_pattern_ops`.
2. **Léxica:** similitud por trigramas (`pg_trgm`, índice GIN) para errores de tipeo. Muestra candidatos con similitud de al menos 0,35 (API-20) y no llama a la capa semántica si el mejor llega a 0,80.
3. **Semántica:** embeddings precomputados y similitud coseno, más un glosario coloquial argentino (SEM-02). Siempre se filtra contra los síntomas ofrecibles (RN01), con un umbral a calibrar y revisión humana.

Las tres capas se combinan en un **único endpoint** (API-15); la cascada está en el contrato. La etapa siguiente corre también cuando la relevancia no alcanza, no solo cuando hay cero resultados. Los puntajes de distintas estrategias no son comparables, y cada candidato registra su `estrategia` y su `origen`.

## Endpoint

```
GET {base}/terminologia/sintomas?q={texto}&limite={1-50}
X-API-Key: <clave del grupo>
```

Conviene mandar también `x-region: us-east-1` (API-19, API-23): la mediana de una búsqueda semántica baja de ≈ 8 s a ≈ 1,2 s. Responde 200, 400, 401, 404, 405, 500 o 503 (API-17). Swagger UI en [docs/swagger.html](docs/swagger.html), que se abre con doble clic (en Supabase, `{base}/terminologia/docs` se ve como texto, porque Supabase entrega el HTML como `text/plain`), y OpenAPI en `{base}/terminologia/openapi.json`, para importar en Postman. Detalle en [docs/CONTRATO_API.md](docs/CONTRATO_API.md).

Prueba de punta a punta (solo biblioteca estándar):

```bash
python scripts/prueba_punta_a_punta.py <base> <API key>        # o data/claves_api.env (usa SNOMED_API_KEY_GRUPO1)
```

## Tecnologías

- **Offline:** Python 3.12+, Django y Django Ninja. Para calcular los vectores, el grupo opcional `semantica`: ONNX Runtime, tokenizers y numpy.
- **Online:** Edge Function en Deno + TypeScript, con Hono, `@hono/zod-openapi`, Swagger UI, `postgres.js` y transformers.js.
- **Base:** PostgreSQL (Supabase, PostgreSQL 17; local, 16 o superior con ICU). Usa `pg_trgm`. Los vectores se guardan como `float32` en `bytea` y el coseno se calcula en memoria; con unos 2200 vectores no hace falta `pgvector`.
- **Modelo semántico:** `intfloat/multilingual-e5-small` con el vocabulario recortado al castellano, en q8 (35 MB, unos 105 MB en memoria en Supabase). fp16 da mejor calidad, pero no entra en Supabase. Se aloja en un repositorio privado de Hugging Face Hub (API-22; antes en Supabase Storage), no en Git (SEM-01).
- **RF2:** Snapshot de SNOMED CT Argentina Edition, una única publicación cargada (RN05).
- spaCy no se usa hoy. Si se incorpora, sería solo para normalización, nunca como garantía de equivalencia clínica.

## Estructura del repositorio

```text
API_SNOMED/
├── README.md, AGENTS.md
├── pyproject.toml, poetry.lock         # Poetry (package-mode = false); grupo opcional "semantica"
├── .env.example, .env.supabase.example
├── manage.py                           # protección: `manage.py test` no corre contra Supabase
├── conftest.py                         # la misma protección para pytest
├── config/                             # settings.py, urls.py, api.py, auth.py, proteccion_tests.py
├── apps/terminologia/
│   ├── models.py                       # V5 + expresion_coloquial y texto_indexado
│   ├── normalizacion.py                # misma expresión que termino_normalizado
│   ├── curaduria.py                    # CUR-01 (regla general) y CUR-02 (lista cerrada lisosomal)
│   ├── subconjunto.py                  # CUR-05: subconjunto de trabajo (1500 por defecto)
│   ├── importacion.py                  # selección (RN14) y carga transaccional (RN15)
│   ├── semantica.py                    # glosario y vectores (offline), codificador ONNX
│   ├── glosario/coloquiales.tsv        # glosario coloquial argentino (SEM-02), sin validar
│   ├── services/                       # capas 1–3 y orquestador de Django (uso local)
│   ├── controller.py, schemas.py       # endpoint Django: solo uso local, NO sigue el contrato v2.x (API-15 punto 4); solo lee SNOMED_API_KEYS
│   ├── migrations/                     # 0001 (ORM), 0002 (reglas V5), 0003 (búsqueda SQL y vectores)
│   ├── management/commands/            # importar_rf2, cargar_coloquiales, indexar_vectores
│   └── tests/                          # mini-release sintética; codificador falso
├── supabase/
│   ├── config.toml                     # verify_jwt = false para la función
│   └── functions/
│       ├── terminologia/               # la Edge Function (index, app, orquestador, semantica, ...)
│       └── tests/                      # deno test con repositorio y codificador falsos
├── scripts/
│   ├── prueba_punta_a_punta.py         # las 3 capas y los códigos HTTP contra una URL
│   ├── programar_calentamiento.py      # API-18: ping con pg_cron + pg_net
│   └── modelo/                         # SEM-01: recorte del modelo, verificación y huellas de lo publicado
├── docs/                               # DECISIONES, CONTRATO_API, MODELO_DATOS, IMPORTACION, PO_PREGUNTAS
├── MODELO_CONCEPTUAL_V5_VERSION_UNICA.md, snomed_v5_postgresql.sql, snomed_v5_pruebas.sql, *.jpg
└── data/                               # NO se versiona: RF2, modelo recortado, exportaciones, claves
```

## Puesta en marcha local

Requiere Python 3.12+, Poetry y PostgreSQL 16 o superior con ICU (lo traen los instaladores oficiales). Para los tests alcanza un contenedor descartable con la misma versión que Supabase:

```bash
docker run -d --name snomed-test-db -e POSTGRES_USER=snomed -e POSTGRES_PASSWORD=snomed \n  -e POSTGRES_DB=snomed -p 127.0.0.1:5433:5432 postgres:17
# .env: DATABASE_URL=postgresql://snomed:snomed@127.0.0.1:5433/snomed
```

```bash
cp .env.example .env            # DATABASE_URL local (usuario con CREATEDB) y SNOMED_RELEASE_PATH
poetry install --with semantica
poetry run python manage.py migrate
poetry run python manage.py importar_rf2          # 1500 síntomas; --maximo 0 para los 15 777
poetry run python manage.py cargar_coloquiales
poetry run python manage.py indexar_vectores      # requiere el modelo en data/modelo_recortado
poetry run pytest                                 # solo contra la base local
```

Tests de la Edge Function (con Deno, o con la imagen `denoland/deno:2.9.7`):

```bash
cd supabase/functions
deno test --config terminologia/deno.json --allow-env tests/
```

**Modelo recortado** (SEM-01). No se versiona, por licencia y tamaño, pero se regenera desde el repositorio idéntico byte a byte al publicado. Necesita un entorno aparte, porque torch y transformers pesan varios GB:

```bash
poetry run python manage.py exportar_corpus --release <carpeta RF2>   # data/modelo/corpus_descripciones.tsv
python -m venv .venv-modelo
.venv-modelo/Scripts/pip install -r scripts/modelo/requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
.venv-modelo/Scripts/python scripts/modelo/recortar_vocabulario.py    # data/modelo_recortado/ y data/modelo_storage/
python scripts/modelo/verificar_storage.py --local                    # coincide con scripts/modelo/huellas.json
.venv-modelo/Scripts/python scripts/modelo/verificar_recorte.py       # calidad contra E5 completo (opcional)
```

Hacen falta cuatro cosas:
- **el corpus:** las 20 311 descripciones de los 15 777 síntomas. Se lee de la release, con la misma curaduría de la importación, y no depende de la base;
- **el glosario** del repositorio;
- **la lista de palabras de FrequencyWords:** se descarga y se verifica su SHA-256;
- **el modelo base** en una revisión fija.

`python scripts/modelo/verificar_storage.py`, sin `--local`, compara contra las huellas lo publicado en `SNOMED_MODELOS_URL` (o `--url`). Si el repositorio de Hugging Face es privado, el token de lectura va en `HF_TOKEN`.

## Supabase

**Base** (ya hecho):
1. `DATABASE_URL` del **session pooler (puerto 5432)** o de la conexión directa, con `?sslmode=require`, en `.env.supabase`, que no se versiona. No usar el transaction pooler (6543): no sirve para migraciones ni para `COPY`.
2. Con esa URL en el entorno (`set -a; . ./.env.supabase; set +a`): `migrate`, `importar_rf2`, `cargar_coloquiales` e `indexar_vectores`. La importación se repite en lugar de copiar la base, porque es reproducible (RN15).
3. Las tablas tienen RLS sin políticas: la API REST de Supabase con la clave `anon` no devuelve filas.

**Edge Function** (desplegada el 2026-10-28 y otra vez el 2026-11-02 en el proyecto nuevo, API-23; el paso 4 sigue pendiente, API-22 punto 6). Requiere `npx supabase login` en una terminal interactiva y rol Owner o Administrator para los secretos:
1. Crear un repositorio **privado** de modelos en Hugging Face Hub y subir `data/modelo_storage/` con sus carpetas: `huggingface-cli upload <usuario>/<repo> data/modelo_storage . --repo-type model`. Anotar el commit que queda. Generar un token de **solo lectura**.
   - No subir el modelo a Supabase Storage (API-22): cada worker lo descarga y eso consume el Cached Egress del plan Free. Hasta el 2026-11-02 estaba en el bucket público `modelos`.
2. Secretos, desde archivos que no se versionan:
   - `npx supabase secrets set --project-ref <ref> --env-file data/claves_api.env`. Ese archivo tiene una variable por consumidor (`SNOMED_API_KEY_ORQUESTADOR`, `SNOMED_API_KEY_GRUPO1` a `SNOMED_API_KEY_GRUPO10`, `SNOMED_API_KEY_CALENTADOR`), así cada clave se lee, se copia y se rota sola. La función también acepta la lista anterior `SNOMED_API_KEYS=nombre:clave,...`.
   - lo mismo con el archivo de la función, que no se versiona (`data/funcion_sp.env` para el proyecto de API-23; `data/funcion.env` era el del anterior) (`SNOMED_MODELOS_URL=https://huggingface.co/<usuario>/<repo>/resolve/<commit>/`, `SNOMED_MODELOS_TOKEN`, `SNOMED_MODELO_SEMANTICO=e5-small-es-q8-v1`, `SNOMED_MODELO_DTYPE=q8`, `SNOMED_PUBLICACION`, `SNOMED_REFSET_IDIOMA`).

   `SUPABASE_DB_URL` ya existe en la función.
3. `npx supabase functions deploy terminologia --project-ref <ref> --no-verify-jwt --use-api`.
4. `python scripts/programar_calentamiento.py --url https://<ref>.supabase.co --claves data/claves_api.env` (API-18, región `us-east-1`). Solo cuando el modelo se descargue de Hugging Face y se verifiquen sus límites de descarga (API-22, punto 6): con el modelo en Storage, el ping agota el Cached Egress.
5. `python scripts/prueba_punta_a_punta.py https://<ref>.supabase.co/functions/v1 data/claves_api.env`.

Licencia: uso privado de investigación dentro de la materia, cubierto por API-14 (API-16).

## Importación RF2

Implementada en `importar_rf2`; el detalle está en [docs/IMPORTACION.md](docs/IMPORTACION.md). Se cargan los síntomas del subconjunto CUR-05, elegidos entre los de CUR-01 y CUR-02, más dos auxiliares (RN14). Las relaciones son solo «es un». Las descripciones se eligen por refset de idioma y no por `languageCode` (RN08). Todo ocurre en una transacción idempotente (RN15). La tabla completa se exporta a `data/`.

**Precaución RF2:** algunos paquetes contienen varias fuentes, versiones y módulos. El importador exige un único archivo por tipo en `Snapshot/` y valida encabezados. No suponer que `Relationship` representa todas las inferencias: para razonamiento completo hay que considerar OWL y la clasificación terminológica.

## Rendimiento y seguridad

- Un endpoint con `limite` (1–50) y sin paginación (API-15). Si el core sugiere mientras se escribe, conviene debounce en el frontend.
- **Latencia** (medida el 2026-11-02 en el proyecto de `sa-east-1`): con `x-region: us-east-1`, mediana ≈ 1,2 s y media ≈ 2,6 s en búsquedas semánticas; sin región, ≈ 8 s. A cambio, las búsquedas exactas tardan ≈ 1,9 s con `us-east-1` contra ≈ 0,7 s sin región. Supabase apaga los workers apenas terminan (`EarlyDrop`). Detalle en el contrato (API-19, API-23).
- `importar_rf2` carga por defecto el subconjunto de 1500 síntomas. En una base que ya tenía los 15 777, reimportar rechaza los demás con el criterio CUR-05, reversible con `--maximo 0`.
- Los embeddings nunca se calculan en cada request para toda la terminología: se precomputan y se guardan en la base. **No se versionan** en Git, igual que el modelo recortado y las claves.
- No enviar información clínica identificable a proveedores externos sin evaluación de privacidad y autorización.
- Pruebas con vocabulario real y revisión clínica de falsos positivos y negativos.

## Próximos pasos

1. Avisar a los grupos de la URL nueva y de `x-region: us-east-1` (API-23). Decidir si se vuelve a programar el ping (API-22, punto 6): con `EarlyDrop`, un ping cada 30 s probablemente no mantenga los workers.
2. ~~Migrar el proyecto a `sa-east-1` (API-19)~~: hecho el 2026-11-02 (API-23).
3. Decidir con el grupo si se retira o se mantiene alineado el endpoint Django (API-15 punto 4).
4. Validación clínica de los síntomas, de las semillas y del glosario, y comando para registrar rechazos puntuales (RN11).
5. Conjunto de prueba de la capa semántica (recall@10, MRR) y calibración del umbral.
6. Reemplazo completo de publicación (V5 §7).
