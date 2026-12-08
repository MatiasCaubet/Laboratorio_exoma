# Plan — Precálculo del Presupuesto con Genes requeridos y adicionales

**Fases:** 07 y 08 (Estudios y Gestión económica)

**Objetivo:** corregir el precálculo administrativo para que considere los Genes requeridos por Patologías y los agregados manualmente por el Médico, sin duplicados y sin inventar un recargo para Hallazgos secundarios mientras P-04 permanece abierto. El Administrativo debe poder reconocer la composición del Estudio antes de emitir.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08. O24/V03 y ESC-10/57 fijan USD 500 hasta cinco Genes y USD 30 por cada Gen que exceda esos cinco. D-12 obliga a derivar R de `Investiga` + `SeAsocia`; M se obtiene de `Incluye.agregado_por_medico=True`; H se obtiene de `Incluye.es_hallazgo_secundario=True` como criterio técnico de D-13. La sugerencia es `max(0, |R ∪ M| - 5)`. La presentación es una partición sin duplicados: R visible = R, M visible = M \ R y H visible = H \ (R ∪ M). R+H figura como R; M+H como M; R+M+H una sola vez como R. H exclusivo no agrega recargo, pero no se lo declara gratuito: P-04 sigue abierto. P-22 también permanece abierto y no se vuelve a consultar Apigen. La fórmula aplicada a R∪M en presencia de H es criterio técnico/proyecto, no una confirmación nueva del PO.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** en curso.

## Checklist de pasos
- [ ] Extender únicamente la salida administrativa con R, M exclusivo, H exclusivo, cantidades y sugerencia.
- [ ] Calcular R∪M sin duplicados y `max(0, cantidad - 5)` desde las relaciones persistidas.
- [ ] Conservar `genes` como cantidad R por compatibilidad y no modificar el contrato de emisión ni el importe histórico.
- [ ] Mostrar en la tabla y en el diálogo los tres grupos, sus cantidades y la sugerencia editable.
- [ ] Agregar pruebas de límites, solapamientos R/M/H, H exclusivo y contrato HTTP.
- [ ] Verificar backend, migraciones, contratos TypeScript, lint, tests y build.
- [ ] Revisar con `revisor-backend` hasta APROBADO y luego con `revisor-calidad`.
- [ ] Actualizar documentación con evidencia y registrar el impedimento del WBS compartido.

## Archivos que toca
- `sistema/app/estudios/schemas.py`, `services.py`, `controller.py` y `tests.py`.
- `sistema/frontend/src/types/index.ts`, `services/estudios.ts` y `pages/admin/Presupuestos.tsx`.
- `sistema/app/AGENTS.md`, `plans/plan-global-implementacion.md` y este plan.
- Informe descargable de explicación en `C:\Users\joaqu\.opencode\plan`.

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` desde `sistema/app`.
- Migraciones: `manage.py check` y `makemigrations --check --dry-run`; no se esperan cambios de modelo.
- Frontend: `npm.cmd run test`, `typecheck`, `lint` y `build` desde `sistema/frontend`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para `GET /api/estudios/administrativo`, más los checklists de contrato y UI.
- Revisión: `revisor-backend` iterando hasta APROBADO y compuerta final `revisor-calidad`.

## Notas
- No hay migraciones ni consulta externa: se usan `Investiga`, `SeAsocia`, `Incluye` y `Gen`.
- `cantidad_genes_adicionales_sugerida` es el exceso sobre cinco, no la cantidad total del conjunto M.
- El Administrativo conserva la revisión manual de la cantidad antes de emitir como criterio técnico actual; no puede alterar R/M/H ni la solicitud del Médico.
- `emitir_presupuesto` sigue calculando el importe con la cantidad confirmada y no recotiza Presupuestos anteriores.
- No se resuelven P-04, P-05, P-10, P-14, P-22 ni la moneda/tipo de cambio.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
