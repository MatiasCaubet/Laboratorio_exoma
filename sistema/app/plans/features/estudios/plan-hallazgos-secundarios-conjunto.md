# Plan — Incorporación y retiro del conjunto de Hallazgos secundarios

**Fases:** 07 y 08 (WBS t-3-5 y t-3-6)

**Objetivo:** cumplir D-13/O23 y ESC-54/55/67: al activar la solicitud global, consultar Apigen e incorporar el catálogo completo de Hallazgos secundarios; al desactivar, retirar únicamente los Genes exclusivos de esa solicitud, preservando obligatorios y adicionales. No modificar la elección desde Presupuesto ni inflar su precálculo con Genes exclusivos de Hallazgos secundarios.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-07. D-13 exige una única solicitud global, no un conjunto por Patología. La activación consulta Apigen antes de la transacción, sincroniza todas las filas sin duplicar y es idempotente. La desactivación no llama Apigen y elimina solo H exclusivo; conserva R, M y R+H/R+M+H limpiando su marca H. La eliminación física de H exclusivo es CT derivado de ESC-67, no el retiro de Patologías de P-21. P-04 (costo) y P-22 (versión) siguen abiertos. `emitir_presupuesto` debe preservar la elección del Médico, no sobrescribirla ni llamar Apigen como Administrativo. El conteo administrativo debe incluir solo R, con R+H una sola vez, para no inventar recargo.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** aprobado por `revisor-backend` (iteración 3) y `revisor-calidad` (compuerta final, iteración 1), sin hallazgos bloqueantes.

## Checklist de pasos
- [x] Consultar el catálogo global de Hallazgos secundarios antes de abrir la transacción.
- [x] Incorporar todo el catálogo en alta y en el endpoint existente, conservando `agregado_por_medico` y evitando duplicados.
- [x] Al desactivar, eliminar solo H exclusivo y limpiar la marca H en todas las filas conservadas.
- [x] Mantener idempotencia y permitir reparar Estudios históricos con booleano activo y filas faltantes.
- [x] Impedir cambios parciales si Apigen falla al activar; desactivar sin integración externa.
- [x] Preservar en Presupuesto el booleano y las filas del Estudio, retirando `hallazgos_secundarios` de la entrada editable del Administrativo.
- [x] Contar en listados administrativos solo Genes requeridos por Patologías, incluido R+H una sola vez.
- [x] Agregar pruebas ESC-54/55/67, compartidos R/M/H, idempotencia, histórico, fallas, permisos, Presupuesto y conteo.
- [x] Verificar suite backend, contratos TypeScript, lint, typecheck, tests y build.
- [x] Revisar con `revisor-backend` hasta APROBADO y luego con `revisor-calidad`.

## Archivos que toca
- `sistema/app/estudios/services.py` y `tests.py`.
- `sistema/app/gestion_economica/services.py`, `schemas.py` y `tests.py`.
- `sistema/frontend/src/pages/admin/Presupuestos.tsx` y `types/index.ts`.
- `sistema/app/AGENTS.md`, `plans/fases/07-estudios.md`, `plans/plan-global-implementacion.md` y este plan.

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` desde `sistema/app`.
- Migraciones: `makemigrations --check --dry-run`, sin migrar PostgreSQL compartido.
- Frontend: `npm.cmd run test`, `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build` desde `sistema/frontend`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para `POST /api/estudios/` y `PATCH /api/estudios/{id}/hallazgos-secundarios`, más contrato de Presupuesto.
- Revisión: `revisor-backend` iterando hasta APROBADO y compuerta final `revisor-calidad`.

## Evidencia de ejecución (2026-12-07)
- `poetry run python manage.py test estudios --settings=config.test_settings`: **113 tests OK**.
- `poetry run python manage.py test gestion_economica.tests.PresupuestoTests --settings=config.test_settings`: **13 tests OK**.
- `poetry run python manage.py test --settings=config.test_settings`: **1077 tests OK, 16 omitidos preexistentes**.
- `makemigrations --check --dry-run`: **No changes detected**; no se requieren migraciones.
- Frontend: typecheck, lint, **3 tests OK** y `npm run build` **OK**.
- Entorno frontend: `npm ci` detectó un lock desincronizado preexistente; se instaló sin modificar el lock y se fijó `recharts@3.8.0`, la versión registrada en `package-lock.json`. No se cambiaron dependencias ni el manifiesto.

## Notas
- No hay cambios de modelo ni migración: `Incluye` ya conserva `agregado_por_medico` y `es_hallazgo_secundario`.
- Activación repetida no duplica; si el booleano histórico ya es verdadero, igualmente se reconcilia el conjunto.
- Si el catálogo cambia entre llamadas, su versionado histórico queda dentro de P-22 y no se inventa una política adicional.
- Hallazgos encontrados durante el análisis son otro concepto y quedan en P-31; el costo queda en P-04 y el retiro de Patologías en P-21.
- La eliminación física de H exclusivo es CT derivado del retiro de la solicitud de ESC-67, no una decisión atribuida al PO.
- `agregar_genes_adicionales` suma M a una fila H existente sin duplicar; `asociar_patologias` no sobrescribe M/H. R se deriva de `SeAsocia`, por lo que R+M y R+M+H conservan todos sus motivos. Las proyecciones de obligatorio usan R y las de adicionales solo M exclusivo.
- La activación valida pertenencia antes de llamar a Apigen y vuelve a obtener el Estudio con `select_for_update` dentro de la transacción; un Estudio ajeno o inexistente devuelve 404 sin llamada externa.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido: sincronización pendiente e impedimento registrado; no se editó desde esta sesión ni se cambiaron responsables/plazos.
