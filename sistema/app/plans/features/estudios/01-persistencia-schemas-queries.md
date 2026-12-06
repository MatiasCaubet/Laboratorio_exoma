# Plan — Persistencia: schemas y queries (estudios)

**Fase:** 07

**Objetivo:** Completar la capa de persistencia del módulo estudios: modelos ya existentes, agregar `queries.py` con consultas reutilizables (sin mutaciones), y ampliar `schemas.py` con contratos de entrada/salida para alta de estudio, listado de estudios y consulta de patologías/genes/hallazgos, trazados a O01, E01–E17, D-12, D-16, D-21, D-22, D-28, P-21, CT-02.

**Análisis:** `models.py` (líneas 1-179), `estados.py` (4-25) y `reglas.py` (6-22) existen y están commiteados. `schemas.py` (1-23) solo tiene `EstudioOut`, `SintomaCandidatoOut`, `BusquedaSintomasOut`. No existe `queries.py` (otros módulos sí lo tienen: `resultados/queries.py`, `extracciones/queries.py`). `dar_alta_estudio` no existe en `services.py` (se resuelve en el plan 02). Pendiente de alcance: filtro "estudios de mis pacientes" (D-15, sin ID P).

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (schemas, queries), `pytest-ninja` (tests de persistencia).

**Estado:** completado

## Checklist de pasos

### Backend — Schemas (`sistema/app/estudios/schemas.py`)
- [x] `AltaEstudioIn`: `id_paciente`, `patologias: list[int]`, `genes_adicionales: list[int] = []`, `solicita_hallazgos_secundarios: bool = False` (sin mínimo de síntomas en el schema: depende de V01/P-01, se valida en servicio — django-ninja-api §4 regla 4).
- [x] `EstudioOut`: `id_estudio`, `estado` (líneas 4-7) — existe y se verificó.
- [x] `EstudioOut` (ampliar): `solicita_hallazgos_secundarios`, `modalidad_economica`, `fecha_creacion`, `fecha_actualizacion`, `id_paciente`, `id_usuario`, `patologias`, `genes_adicionales`, `cantidad_genes`.
- [x] `EstudioListOut`: listado para "mis pacientes" (campos según rol; protección de info genética, Análisis §3). Campo `genes` representa genes obligatorios (`agregado_por_medico=False`).
- [x] `SintomaCandidatoOut`, `BusquedaSintomasOut`: ya existen (líneas 9-23) — verificados.
- [x] Estados de salida con etiqueta N-01 exacta, sin abreviar (django-ninja-api §4 regla 5).

### Backend — Queries (`sistema/app/estudios/queries.py`, NUEVO)
- [x] `estudios_visibles_para_medico(actor)`: filtra `id_usuario=actor` (D-15, alcance pendiente: sin ID P).
- [x] `estudios_por_paciente(actor)`: filtra `id_paciente__id_usuario=actor` (D-15, alcance pendiente: sin ID P).
- [x] `estudio_visible_o_404(actor, id_estudio)`: `get_object_or_404` sobre `estudios_visibles_para_medico`.
- [x] `estudios_con_estado(estado)`: filtra por estado vigente (O01).
- [x] Ninguna mutación (queries.py solo lee, django-ninja-api capa 4).

### Backend — Modelo (migración divergencia 2 fase 07)
- [x] `Incluye.es_hallazgo_secundario`: `BooleanField(default=False)` — CT para distinguir genes de hallazgos secundarios (ESC-67). Migración `0008_incluye_es_hallazgo_secundario`.

## Archivos que toca
- `sistema/app/estudios/schemas.py` (modificar)
- `sistema/app/estudios/queries.py` (nuevo)
- `sistema/app/estudios/models.py` (campo `es_hallazgo_secundario`)
- `sistema/app/estudios/migrations/0008_incluye_es_hallazgo_secundario.py` (nuevo)

## Cómo se verifica
- `poetry run python manage.py test estudios --settings=config.test_settings` (tests existentes deben seguir pasando).
- `makemigrations --check --dry-run` (no toca la base).
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

## Notas
- No añadir campos que requieran migración sin aviso del equipo (app/AGENTS.md).
- `dar_alta_estudio` se especifica en el plan 02; acá solo los schemas/queries que consumirá.
- P-15 (eventos temporales, métricas, granularidad) sigue abierto: no inventar campos de historial no decididos.
- Campo `EstudioListOut.genes`: representa solo genes obligatorios; nombre mantenido por compatibilidad, documentado en schema.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (`informe_revisor-backend_iteracion5.md`, `checklist_endpoint_gerente_catalogo.md`).
- [x] WBS compartido sincronizado (t-3-5), sin cambiar responsables ni plazos.

---
