# Plan — Selector de Patologías en Alta Paciente y Genes con Apigen en Alta Estudio

**Fases:** 06 y 07 (Pacientes y Estudios)

**Objetivo:** aplicar la corrección del profesor del 2026-12-12. Alta Paciente combina sugerencias del CDSS con selección manual de las cinco Patologías. Alta Estudio precarga esas Patologías, no ofrece duplicados y consulta Apigen para sus Genes obligatorios al seleccionar el Paciente y al agregar otras.

**Análisis:** consulta a `analista-requerimientos` completada antes de implementar. La instrucción explícita desplaza Apigen desde Alta Paciente hacia Alta Estudio, sustituyendo esa parte de D-30 sin asignar un ID nuevo. Se conservan SNOMED/CDSS, V01 local, autoinclusión de sugerencias y la exención provisoria de sospecha familiar asintomática. No se consulta Apigen al crear el Paciente ni en la vista previa. Se conserva `DiagnosticoPresuntivo`; `DiagnosticoPresuntivoGen` queda como dato histórico, sin backfill, nuevas escrituras ni dependencia para altas nuevas. El selector de Estudio mantiene su comportamiento y excluye IDs ya elegidos. La selección manual del backend se limita a D-01 y elimina duplicados. La vista previa retira `genes_obligatorios` del contrato; la preconfiguración lo conserva con Apigen como fuente.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** en revisión técnica.

## Checklist de pasos
- [x] Aceptar sugeridas CDSS más Patologías manuales válidas en Alta Paciente, sin consultar Apigen.
- [x] Dejar de escribir `DiagnosticoPresuntivoGen` en altas nuevas, sin borrar datos históricos.
- [x] Obtener Genes con Apigen en `preconfiguracion-estudio` para todas las Patologías precargadas.
- [x] Obtener Genes con Apigen en `dar_alta_estudio` para presuntivas y nuevas, sin duplicar inclusiones.
- [x] Incorporar selector de Patologías en Alta Paciente, conservando manuales al cambiar Síntomas y sin duplicados.
- [x] Mantener el selector de Estudio y filtrar opciones ya seleccionadas.
- [x] Actualizar pruebas viejas de D-30 y agregar regresiones backend/frontend del nuevo criterio.
- [ ] Revisar con `revisor-backend` hasta APROBADO y luego con `revisor-calidad`.
- [ ] Actualizar DECISIONES, AGENTS, plan global y evidencia; registrar WBS pendiente.

## Archivos que toca
- `sistema/app/pacientes/services.py`, `controller.py`, `schemas.py` y tests relacionados.
- `sistema/app/estudios/services.py` y `tests.py`.
- `sistema/frontend/src/pages/medico/AltaPaciente.tsx`, `AltaEstudio.tsx` y utilidades/tests nuevos.
- `sistema/frontend/src/services/pacientes.ts`, `types/index.ts` y `package.json`.
- `sistema/DECISIONES.md`, `CONTEXTO_DOMINIO.md`, `app/AGENTS.md`, `plans/plan-global-implementacion.md` y este plan.

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` desde `sistema/app`.
- Migraciones: `manage.py check` y `makemigrations --check --dry-run`; no se esperan cambios de modelo.
- Frontend: `npx tsc -p tsconfig.app.json --noEmit --incremental false`, lint, tests y build.
- Contratos: OpenAPI y TypeScript sincronizados; `PatologiaSugeridaOut` deja de exponer Genes y `PatologiaPreconfiguracionOut` los conserva con Apigen.
- Revisión: `revisor-backend` iterando hasta APROBADO y compuerta final `revisor-calidad`.

## Evidencia de ejecución (2026-12-12)
- Pruebas focales `pacientes.tests_patologias`, `tests_validacion_clinica` y `estudios.tests.PreconfiguracionEstudioTests`: **77 tests OK**.
- Demo `demo.tests.CargarDemoTests`: **14 tests OK**.
- Suite completa: **1351 tests OK, 16 omitidos preexistentes**.
- Frontend: TypeScript real, lint, **9 tests OK** y build OK.
- No hay cambios de modelo ni migraciones. `DiagnosticoPresuntivoGen` queda intacto como dato histórico.

## Notas
- No hay cambios de modelo ni migraciones.
- Alta Paciente conserva el bloqueo P-19 cuando el CDSS no permite continuar y no admite Patologías sin Síntomas.
- La consulta a Apigen al preparar el Estudio se hace fuera de la transacción; una falla impide persistencia parcial.
- El cliente nunca reemplaza la intersección CDSS: las sugeridas válidas se autoincluyen y las manuales se suman.
- No se resuelven P-01, P-19, P-21, P-28, P-33 ni el versionado del catálogo de Genes.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, asignando a Joaquín Giménez Ruiz.
