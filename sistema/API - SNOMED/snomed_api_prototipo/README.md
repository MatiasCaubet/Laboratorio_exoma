# API de terminología SNOMED CT — prototipo arquitectónico

> Propuesta inicial, no implementación productiva. Requisitos clínicos y funcionales pendientes de validación con Product Owner.

## Objetivo

Ofrecer búsqueda y autocompletado de **síntomas** de SNOMED CT (Edición Argentina; LEL O17 y S13), devolviendo candidatos trazables con identificadores SCTID. El profesional confirma la selección: **el sistema no debe inferir ni asignar automáticamente un diagnóstico**.

## Tecnologías

- Python 3.12+, Django, Django Ninja.
- PostgreSQL; `pg_trgm` para similitud textual; opcional `pgvector` para búsqueda semántica.
- spaCy (`es_core_news_sm` u otro modelo evaluado) para normalización/segmentación, **no** como garantía de equivalencia clínica.
- Opcional Sentence Transformers (modelo multilingüe o biomédico validado) para embeddings.
- RF2 Snapshot de SNOMED CT Argentina Edition: una única publicación cargada (RN05), con procedencia por fecha efectiva y módulo.

## Estrategia escalonada

1. **Exacta/autocompletado:** coincidencias normalizadas, prefijos, términos preferidos y sinónimos activos. Índice B-tree `text_pattern_ops` (los trigramas son de la capa 2).
2. **Léxica ampliada:** corrección ortográfica controlada, similitud de texto y equivalencias clínicas **curadas**. spaCy apoya la normalización (no decide identidad semántica).
3. **Semántica (futura):** embeddings precomputados y búsqueda vectorial de candidatos, siempre sujetos a filtros, umbrales calibrados y revisión humana.

No pasar a la siguiente etapa solo cuando haya cero resultados: hacerlo también cuando la relevancia sea insuficiente. Los puntajes de distintas estrategias no son probabilidades comparables sin calibración. Registrar la estrategia que originó cada candidato y la publicación cargada (fecha efectiva).

## Estado actual (2026-10-23)

Implementados el **modelo de datos V5** (versión única), la **curaduría de síntomas** CUR-01 + lista cerrada CUR-02 (15 777 síntomas de la release 20260820; sin medicamentos, y las únicas enfermedades son 33 manifestaciones de las cinco patologías) y el **importador RF2**. El contrato está definido ([docs/CONTRATO_API.md](docs/CONTRATO_API.md)); los endpoints todavía no están implementados. Decisiones en [docs/DECISIONES.md](docs/DECISIONES.md), modelo en [docs/MODELO_DATOS.md](docs/MODELO_DATOS.md) e importación en [docs/IMPORTACION.md](docs/IMPORTACION.md).

## Estructura del repositorio

```text
API_SNOMED/
├── README.md, AGENTS.md
├── pyproject.toml, poetry.lock         # Poetry (package-mode = false)
├── .env.example, .env.supabase.example
├── manage.py
├── config/                             # settings.py, urls.py, api.py (NinjaAPI sin endpoints aún)
├── apps/terminologia/
│   ├── models.py                       # V5: concepto, descripcion, miembro_de_refset_de_idioma,
│   │                                   #     relacion_entre_conceptos, clasificacion_de_sintoma
│   ├── normalizacion.py                # misma expresión que termino_normalizado
│   ├── curaduria.py                    # CUR-01 (regla general) y CUR-02 (lista cerrada lisosomal)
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

## Endpoints

Definidos en [docs/CONTRATO_API.md](docs/CONTRATO_API.md) (API-13): `GET /api/terminologia/sintomas`, `/sintomas/autocompletar` y `/sintomas/{sctid}`, con API key. Implementación pendiente (paso 5).

## Importación RF2

Implementada en `importar_rf2`; el detalle está en [docs/IMPORTACION.md](docs/IMPORTACION.md). Solo se cargan los síntomas de CUR-01 y CUR-02 y dos auxiliares (RN14); las relaciones son solo «es un». Las descripciones se eligen por refset de idioma y no por `languageCode` (RN08). Todo ocurre en una transacción idempotente (RN15).

**Precaución RF2:** algunos paquetes contienen varias fuentes, versiones y módulos. El importador exige un único archivo por tipo en `Snapshot/` y valida encabezados. No suponer que `Relationship` representa todas las inferencias: para razonamiento completo hay que considerar OWL y la clasificación terminológica.

## Rendimiento y seguridad

- Autocompletado con límite de resultados, paginación donde corresponda, debounce en frontend y consultas indexadas.
- Nunca calcular embeddings de toda la terminología durante cada request; precomputar y versionar.
- No enviar información clínica identificable a proveedores externos sin evaluación de privacidad y autorización.
- Respetar licencia SNOMED CT, especialmente redistribución de archivos, API pública, uso fuera de jurisdicción y modelos derivados.
- Pruebas con vocabulario real y revisión clínica de falsos positivos/negativos.

## Próximos pasos

1. Validación clínica de los síntomas y comando para registrar rechazos puntuales (RN11).
2. Búsqueda exacta y autocompletado (capa 1) y endpoints según el contrato, con API key.
3. Medir calidad y latencia; recién después habilitar las etapas léxica y semántica.
4. Reemplazo completo de publicación (V5 §7).
