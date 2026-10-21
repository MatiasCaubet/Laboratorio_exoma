# API de terminología SNOMED CT — prototipo arquitectónico

> Propuesta inicial, no implementación productiva. Requisitos clínicos y funcionales pendientes de validación con Product Owner.

## Objetivo

Ofrecer búsqueda y autocompletado de términos clínicos de SNOMED CT (Edición Argentina), devolviendo candidatos trazables con identificadores SCTID. El profesional confirma la selección: **el sistema no debe inferir ni asignar automáticamente un diagnóstico**.

## Tecnologías

- Python 3.12+, Django, Django Ninja.
- PostgreSQL; `pg_trgm` para similitud textual; opcional `pgvector` para búsqueda semántica.
- spaCy (`es_core_news_sm` u otro modelo evaluado) para normalización/segmentación, **no** como garantía de equivalencia clínica.
- Opcional Sentence Transformers (modelo multilingüe o biomédico validado) para embeddings.
- RF2 Snapshot de SNOMED CT Argentina Edition, con versionado y procedencia.

## Estrategia escalonada

1. **Exacta/autocompletado:** coincidencias normalizadas, prefijos, términos preferidos y sinónimos activos. Índices B-tree y trigramas.
2. **Léxica ampliada:** corrección ortográfica controlada, similitud de texto y equivalencias clínicas **curadas**. spaCy apoya la normalización (no decide identidad semántica).
3. **Semántica (futura):** embeddings precomputados y búsqueda vectorial de candidatos, siempre sujetos a filtros, umbrales calibrados y revisión humana.

No pasar a la siguiente etapa solo cuando haya cero resultados: hacerlo también cuando la relevancia sea insuficiente. Los puntajes de distintas estrategias no son probabilidades comparables sin calibración. Registrar la estrategia y versión que originaron cada candidato.

## Estructura del repositorio

```text
snomed-api/
├── README.md
├── AGENTS.md
├── pyproject.toml                  # dependencias a definir
├── .env.example
├── .gitignore
├── manage.py                       # generado por Django
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── api.py
├── apps/
│   └── terminology/
│       ├── models.py               # prototipo incluido
│       ├── api.py                  # endpoints futuros
│       ├── schemas.py
│       ├── services/
│       │   ├── orchestrator.py
│       │   ├── exact_search.py
│       │   ├── lexical_search.py
│       │   └── semantic_search.py  # opcional
│       ├── management/commands/
│       │   └── import_rf2.py       # a implementar
│       └── tests/
├── docs/
│   ├── MODELO_DATOS.md
│   ├── DECISIONES.md
│   └── PO_PREGUNTAS.md
└── data/                             # NO versionar archivos RF2
```

Los archivos `models.py` y `docs/` del paquete son un **borrador de referencia**. Copiarlos a un proyecto Django real después de ajustar `INSTALLED_APPS`, migraciones y convenciones del equipo.

## Endpoints tentativos

- `GET /api/terminology/search?q=fiebre&limit=10` — candidatos, SCTID, término, tipo de coincidencia, versión.
- `GET /api/terminology/autocomplete?q=fieb&limit=10` — sugerencias rápidas.
- `GET /api/terminology/concepts/{sctid}` — concepto y descripciones activas.
- Futuro: `GET /api/terminology/concepts/{sctid}/relationships`.

Las rutas y el contrato JSON son propuestas; validar con el Product Owner.

## Importación RF2 (diseño)

1. Obtener paquete autorizado de SNOMED CT Argentina Edition y registrar versión/fecha.
2. Leer archivos **tabulados** de `Snapshot/Terminology` y `Snapshot/Refset/Language`, no tratarlos como CSV separados por coma.
3. Cargar `Concept`, `Description` y `LanguageRefsetMember`; opcionalmente `Relationship` y OWL para funciones avanzadas.
4. Filtrar por `active=1` **al consultar**; conservar inactivos si se requiere trazabilidad histórica.
5. Resolver preferencia lingüística mediante el `refsetId` adecuado y `acceptabilityId`, no solo `languageCode='es'`.
6. Importar por streaming/COPY o lotes, de manera transaccional, con validación de conteos, duplicados y claves externas.
7. Publicar la nueva versión solo cuando la importación y los índices estén listos; conservar versión anterior para rollback.

**Precaución RF2:** algunos paquetes contienen varias fuentes/versiones y módulos. Verificar encabezados, identificadores y contenido real antes de decidir unicidad o fusionar archivos. En Snapshot, la identidad del componente puede repetirse en distintos archivos del paquete; establecer precedencia documentada y controles de colisión. No suponer que `Relationship` representa todas las inferencias: para razonamiento completo hay que considerar OWL y clasificación terminológica.

## Rendimiento y seguridad

- Autocompletado con límite de resultados, paginación donde corresponda, debounce en frontend y consultas indexadas.
- Nunca calcular embeddings de toda la terminología durante cada request; precomputar y versionar.
- No enviar información clínica identificable a proveedores externos sin evaluación de privacidad y autorización.
- Respetar licencia SNOMED CT, especialmente redistribución de archivos, API pública, uso fuera de jurisdicción y modelos derivados.
- Pruebas con vocabulario real y revisión clínica de falsos positivos/negativos.

## Próximos pasos

1. Validar alcance con Product Owner (`docs/PO_PREGUNTAS.md`).
2. Inspeccionar encabezados RF2 y refsets argentinos.
3. Crear proyecto Django y migraciones.
4. Implementar importador mínimo y endpoint exacto/autocompletado.
5. Medir calidad y latencia; recién después habilitar etapas léxica y semántica.
