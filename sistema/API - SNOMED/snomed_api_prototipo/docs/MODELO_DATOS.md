# Prototipo de modelo relacional

```mermaid
erDiagram
    TERMINOLOGY_RELEASE ||--o{ CONCEPT : includes
    CONCEPT ||--o{ DESCRIPTION : has
    DESCRIPTION ||--o{ LANGUAGE_REFSET_MEMBER : referenced_by
    CONCEPT ||--o{ RELATIONSHIP : source
    CONCEPT ||--o{ RELATIONSHIP : destination
    TERMINOLOGY_RELEASE ||--o{ DESCRIPTION : includes
```

## Tablas

- `TerminologyRelease`: etiqueta, fecha de publicación, fuente, estado de carga.
- `Concept`: SCTID, fecha efectiva, activo, módulo, estado de definición y release.
- `Description`: identificador RF2, `conceptId`, idioma, `typeId`, `term`, `caseSignificanceId`, estado y release.
- `LanguageRefsetMember`: UUID de miembro, `refsetId`, `referencedComponentId` (Description.id), `acceptabilityId`, estado y release.
- `Relationship` (fase posterior): identificador, `sourceId`, `destinationId`, `typeId`, `relationshipGroup`, `characteristicTypeId`, `modifierId`, estado y release.

**Clave propuesta:** `(release_id, component_id)` para permitir coexistencia de releases. Se debe verificar cómo el paquete RF2 de Argentina integra ediciones y componentes antes de importar.

## Consultas e índices

- Índice en `(release, concept_sctid)` y `(release, description_id)`.
- Índice en `(release, concept_id, active)` y `(release, refset_id, referenced_component_id, active)`.
- Extensión PostgreSQL `pg_trgm` e índice GIN sobre término normalizado para búsquedas parciales/similitud.
- Tabla adicional de alias clínicos curados, con procedencia, revisión y estado, si el PO valida equivalencias.
- `pgvector` y tabla de embeddings solo después de probar la etapa semántica.

## Consideraciones

Las claves externas entre tablas RF2 son útiles para consultas, pero cargas masivas deben diseñarse con staging, controles de integridad y publicación atómica. Los términos preferidos dependen del conjunto lingüístico; un concepto puede tener distintas preferencias según el refset. No hay un único término preferido universal.
