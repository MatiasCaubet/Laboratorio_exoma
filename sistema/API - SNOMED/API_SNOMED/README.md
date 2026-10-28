# API de terminología SNOMED CT — prototipo arquitectónico

> Propuesta inicial, no implementación productiva. Requisitos clínicos y funcionales pendientes de validación con Product Owner.

## Objetivo

Ofrecer búsqueda de **síntomas** de SNOMED CT (Edición Argentina; LEL O17 y S13), devolviendo candidatos trazables con identificadores SCTID. El profesional confirma la selección: **el sistema no debe inferir ni asignar automáticamente un diagnóstico**.

## Tecnologías

- **Offline** (importación, curaduría, migraciones, tests del SQL): Python 3.12+, Django, Django Ninja.
- **Online** (el endpoint): Supabase Edge Function en Deno + TypeScript, con Hono y OpenAPI (API-16).
- PostgreSQL (Supabase); `pg_trgm` para similitud textual. Los vectores de la capa semántica se guardan como `real[]` y el coseno se calcula en memoria (unos 2000 vectores); `pgvector` solo si se vuelve al conjunto completo.
- Capa semántica: `intfloat/multilingual-e5-small` con vocabulario recortado al castellano, en fp16, ejecutado con transformers.js (SEM-01).
- spaCy (`es_core_news_sm` u otro modelo evaluado) para normalización/segmentación, **no** como garantía de equivalencia clínica.
- RF2 Snapshot de SNOMED CT Argentina Edition: una única publicación cargada (RN05), con procedencia por fecha efectiva y módulo.

## Estrategia escalonada

1. **Exacta/autocompletado:** coincidencias normalizadas, prefijos, términos preferidos y sinónimos activos. Índice B-tree `text_pattern_ops` (los trigramas son de la capa 2).
2. **Léxica ampliada:** corrección ortográfica controlada, similitud de texto y equivalencias clínicas **curadas**. spaCy apoya la normalización (no decide identidad semántica).
3. **Semántica:** embeddings precomputados y similitud coseno, más un glosario coloquial argentino (SEM-02), siempre sujetos al filtro de síntomas ofrecibles, a un umbral a calibrar y a revisión humana.

Las tres capas se combinan en un **único endpoint** (API-15); la cascada está en [docs/CONTRATO_API.md](docs/CONTRATO_API.md).

No pasar a la siguiente etapa solo cuando haya cero resultados: hacerlo también cuando la relevancia sea insuficiente. Los puntajes de distintas estrategias no son probabilidades comparables sin calibración. Registrar la estrategia que originó cada candidato y la publicación cargada (fecha efectiva).

## Estado actual (2026-10-28)

Implementados el **modelo de datos V5** (versión única), la **curaduría de síntomas** CUR-01 + lista cerrada CUR-02 (15 777 síntomas de la release 20260820; sin medicamentos, y las únicas enfermedades son 33 manifestaciones de las cinco patologías) y el **importador RF2**. El contrato v2.0 está definido ([docs/CONTRATO_API.md](docs/CONTRATO_API.md)): un endpoint único con códigos HTTP. Se está migrando a una Edge Function de Supabase (API-16), y la tabla de síntomas se reduce a un subconjunto de trabajo de 1500 (CUR-05). Decisiones en [docs/DECISIONES.md](docs/DECISIONES.md), modelo en [docs/MODELO_DATOS.md](docs/MODELO_DATOS.md) e importación en [docs/IMPORTACION.md](docs/IMPORTACION.md).

## Estructura del repositorio

```text
API_SNOMED/
├── README.md, AGENTS.md
├── pyproject.toml, poetry.lock         # Poetry (package-mode = false)
├── .env.example, .env.supabase.example
├── manage.py
├── conftest.py                         # protección: pytest no corre contra Supabase
├── config/                             # settings.py, urls.py, api.py, proteccion_tests.py
├── apps/terminologia/
│   ├── models.py                       # V5: concepto, descripcion, miembro_de_refset_de_idioma,
│   │                                   #     relacion_entre_conceptos, clasificacion_de_sintoma
│   ├── normalizacion.py                # misma expresión que termino_normalizado
│   ├── curaduria.py                    # CUR-01 (regla general) y CUR-02 (lista cerrada lisosomal)
│   ├── subconjunto.py                  # CUR-05: subconjunto de trabajo (1500 por defecto)
│   ├── glosario/coloquiales.tsv        # glosario coloquial argentino (SEM-02), sin validar
│   ├── importacion.py                  # selección (RN14) y carga transaccional (RN15)
│   ├── migrations/                     # 0001_initial (ORM) y 0002_reglas_v5 (triggers, vista, funciones, RLS)
│   ├── management/commands/importar_rf2.py
│   └── tests/                          # reglas V5, normalización, importador (mini-release sintética)
├── docs/                               # DECISIONES, CONTRATO_API, MODELO_DATOS, IMPORTACION, PO_PREGUNTAS
├── MODELO_CONCEPTUAL_V5_VERSION_UNICA.md, snomed_v5_postgresql.sql, snomed_v5_pruebas.sql, *.jpg
└── data/                               # NO versionar archivos RF2
```

## Puesta en marcha (PostgreSQL local)

Requiere Python 3.12+, Poetry y PostgreSQL 16 o superior con ICU (lo traen los instaladores oficiales y Supabase).

```bash
cp .env.example .env            # ajustar DATABASE_URL y SNOMED_RELEASE_PATH
poetry install
poetry run python manage.py migrate
poetry run python manage.py importar_rf2
poetry run pytest               # el usuario de la base necesita permiso CREATEDB para la base de prueba
```

## Migración a Supabase

1. Crear el proyecto en Supabase y copiar la cadena del **session pooler (puerto 5432)** o la conexión directa. No usar el transaction pooler (6543): no sirve para migraciones ni para `COPY` con tablas temporales.
2. Completar `DATABASE_URL` como en `.env.supabase.example`, con `?sslmode=require`, y no versionar el archivo con credenciales.
3. `poetry run python manage.py migrate` y `poetry run python manage.py importar_rf2`, desde una máquina que tenga la release. La importación se repite en lugar de copiar la base, porque es reproducible (RN15).
4. Verificar que la API REST de Supabase con la clave `anon` no devuelve filas: las tablas tienen RLS sin políticas.
5. Licencia: de investigación, sin fines de lucro y con repositorio privado (API-14).

## Arquitectura: offline y online

| Mitad | Cuándo corre | Dónde |
|---|---|---|
| **Offline**: importar RF2, curar, elegir el subconjunto, cargar el glosario y calcular los vectores | Una vez por release, en una máquina con la release | Django/Python (`importar_rf2`, `cargar_coloquiales`) y un script Deno de indexación |
| **Online**: cada búsqueda del Médico tratante | Por request | Edge Function `terminologia` de Supabase |

Supabase no ejecuta Python. Por eso, la lógica de las capas exacta, prefijo y léxica vive en **funciones SQL**, que llaman tanto la Edge Function como los servicios Python.

## Endpoint

Un solo endpoint (API-15), `GET {base}/terminologia/sintomas?q=&limite=`, con API key en `X-API-Key`. Responde 200, 400, 401, 404, 405, 500 o 503 (API-17). Swagger UI en `{base}/terminologia/docs` y OpenAPI en `{base}/terminologia/openapi.json`, para Postman. Detalle en [docs/CONTRATO_API.md](docs/CONTRATO_API.md).

## Importación RF2

Implementada en `importar_rf2`; el detalle está en [docs/IMPORTACION.md](docs/IMPORTACION.md). Solo se cargan los síntomas de CUR-01 y CUR-02 y dos auxiliares (RN14); las relaciones son solo «es un». Las descripciones se eligen por refset de idioma y no por `languageCode` (RN08). Todo ocurre en una transacción idempotente (RN15).

**Precaución RF2:** algunos paquetes contienen varias fuentes, versiones y módulos. El importador exige un único archivo por tipo en `Snapshot/` y valida encabezados. No suponer que `Relationship` representa todas las inferencias: para razonamiento completo hay que considerar OWL y la clasificación terminológica.

## Rendimiento y seguridad

- Un endpoint de búsqueda con `limite` (1–50) y consultas indexadas; sin paginación (API-15). Si el core sugiere mientras se escribe, conviene debounce en el frontend.
- `importar_rf2` carga por defecto el subconjunto de 1500 síntomas (CUR-05). En una base que ya tenía los 15 777, reimportar rechaza los demás con el criterio CUR-05 (reversible con `--maximo 0`).
- Nunca calcular embeddings de toda la terminología durante cada request: se precomputan y se guardan en la base. **No se versionan** en Git (AGENTS.md, API-14).
- No enviar información clínica identificable a proveedores externos sin evaluación de privacidad y autorización.
- Respetar licencia SNOMED CT, especialmente redistribución de archivos, API pública, uso fuera de jurisdicción y modelos derivados.
- Pruebas con vocabulario real y revisión clínica de falsos positivos/negativos.

## Próximos pasos

1. Subconjunto CUR-05, funciones SQL y Edge Function según el contrato v2.0.
2. Validación clínica de los síntomas, de las semillas y del glosario, y comando para registrar rechazos puntuales (RN11).
3. Conjunto de prueba de la capa semántica (recall@10, MRR) y calibración del umbral.
4. Reemplazo completo de publicación (V5 §7).
