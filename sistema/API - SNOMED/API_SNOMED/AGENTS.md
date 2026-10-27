# Instrucciones para agentes de código

Este repositorio es un prototipo de API terminológica SNOMED CT con Django Ninja.

## Principios obligatorios

- No inventar requisitos: consultar `docs/PO_PREGUNTAS.md` y registrar decisiones en `docs/DECISIONES.md`.
- Mantener monolito modular inicialmente. No crear microservicios ni modelos generativos por defecto.
- Mantener endpoints delgados; lógica de búsqueda en servicios; acceso a datos mediante ORM/repositorios cuando corresponda.
- No confundir similitud textual o vectorial con equivalencia clínica. Nunca convertir automáticamente una sugerencia en diagnóstico.
- Los SCTID son identificadores, **no** números para operaciones aritméticas: exponerlos como strings en JSON.
- RF2 usa TSV, con `effectiveTime`, `active`, `moduleId` y semántica de versiones. No eliminar campos de trazabilidad.
- Respetar `active`, idioma, `refsetId` y `acceptabilityId` al seleccionar descripciones.
- No subir archivos RF2, credenciales, datos clínicos o embeddings derivados a Git sin autorización y revisión de licencia.
- Añadir pruebas unitarias e integración por cada funcionalidad, incluyendo casos ambiguos, inactivos y acentos.
- No asumir que spaCy es un modelo generativo o un clasificador clínico validado.
- Documentar migraciones, índices y decisiones de importación antes de ejecutar cargas grandes.

## Flujo recomendado

1. Leer README y decisiones.
2. Proponer cambios pequeños y verificables.
3. Implementar primero importación + búsqueda exacta.
4. Ejecutar tests, lint y migraciones de prueba.
5. Informar límites clínicos, de licencia y de rendimiento.

## Restricciones de tests
Los tests solo se ejecutan contra una base de datos local. `manage.py test` falla de inmediato si `DATABASE_URL` contiene "supabase" o "pooler". No ejecutar tests contra bases remotas.
