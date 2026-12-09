# Plan — Precálculo del Presupuesto con Genes requeridos y adicionales

**Fases:** 07 y 08 (Estudios y Gestión económica)

**Objetivo:** corregir el precálculo administrativo para que considere los Genes requeridos por Patologías y los agregados manualmente por el Médico, sin duplicados y sin inventar un recargo para Hallazgos secundarios mientras P-04 permanece abierto. El Administrativo debe poder reconocer la composición del Estudio antes de emitir.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08. O24/V03 y ESC-10/57 fijan USD 500 hasta cinco Genes y USD 30 por cada Gen que exceda esos cinco. D-12 obliga a derivar R de `Investiga` + `SeAsocia`; M se obtiene de `Incluye.agregado_por_medico=True`; H se obtiene de `Incluye.es_hallazgo_secundario=True` como criterio técnico de D-13. La sugerencia es `max(0, |R ∪ M| - 5)`. La presentación es una partición sin duplicados: R visible = R, M visible = M \ R y H visible = H \ (R ∪ M). R+H figura como R; M+H como M; R+M+H una sola vez como R. H exclusivo no agrega recargo, pero no se lo declara gratuito: P-04 sigue abierto. P-22 también permanece abierto y no se vuelve a consultar Apigen. La fórmula aplicada a R∪M en presencia de H es criterio técnico/proyecto, no una confirmación nueva del PO.

**Análisis complementario:** en el recorrido real del Estudio 25, `Incluye` tenía GLA, SMPD1 y BRCA1 manual, pero `SeAsocia` contenía cinco asociaciones globales ajenas a ese Estudio. `analista-requerimientos` validó intersectar el R global con los IDs de `Incluye` solo en esta proyección: R efectivo = (Investiga + SeAsocia) ∩ Incluye. Así se corrige a R=2, M=1, considerados=3 y sugerencia=0 sin modificar el catálogo compartido. No certifica integridad, no repara faltantes ni resuelve cambios históricos o contaminantes que también estén incluidos; esos límites quedan visibles.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** aprobado por `revisor-backend` y `revisor-calidad` en las iteraciones 1 y 2, incluida la corrección del R efectivo incluido detectada en el recorrido real. Sin hallazgos bloqueantes.

## Checklist de pasos
- [x] Extender únicamente la salida administrativa con R, M exclusivo, H exclusivo, cantidades y sugerencia.
- [x] Calcular R∪M sin duplicados y `max(0, cantidad - 5)` desde las relaciones persistidas.
- [x] Conservar `genes` como cantidad R por compatibilidad y no modificar el contrato de emisión ni el importe histórico.
- [x] Mostrar en la tabla y en el diálogo los tres grupos, sus cantidades y la sugerencia editable.
- [x] Agregar pruebas de límites, solapamientos R/M/H, H exclusivo y contrato HTTP.
- [x] Verificar backend, migraciones, contratos TypeScript, lint, tests y build.
- [x] Revisar con `revisor-backend` hasta APROBADO y luego con `revisor-calidad`.
- [x] Actualizar documentación con evidencia y registrar el impedimento del WBS compartido.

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

## Evidencia de ejecución (2026-12-08)
- `poetry run python manage.py test estudios.tests.ListarEstudiosApiTests estudios.tests.Esc67Tests --settings=config.test_settings`: **20 tests OK**.
- `poetry run python manage.py test --settings=config.test_settings`: **1209 tests OK, 16 omitidos preexistentes**.
- `manage.py check`: OK. `makemigrations --check --dry-run`: **No changes detected**.
- OpenAPI: `EstudioAdministrativoOut` expone los ocho campos nuevos y el endpoint conserva `EstudioPageOut`.
- Frontend: typecheck, lint, **3 tests OK** y build **OK**.
- La migración vacía `0014_merge_0012_plazo_0013_autorizacion` reconcilia las dos hojas heredadas del merge; no modifica el esquema.
- Se corrigieron dos precondiciones de tests ajenas a la feature: el resumen logístico esperaba 25 aunque creaba `TAMANIO_PAGINA+5=30`, y el test de Pago posterior podía compartir timestamp en Windows. La suite completa final quedó verde.
- Corrección del recorrido real: una nueva prueba reproduce siete asociaciones globales pero solo dos requeridos incluidos y un manual; el resultado es R=2, M=1, considerados=3 y sugerencia=0. El Estudio 25 devuelve esos mismos valores en lectura, sin escrituras.

## Notas
- No hay cambios de modelo para el precálculo ni consulta externa: se usan `Investiga`, `SeAsocia`, `Incluye` y `Gen`.
- `cantidad_genes_adicionales_sugerida` es el exceso sobre cinco, no la cantidad total del conjunto M.
- El Administrativo conserva la revisión manual de la cantidad antes de emitir como criterio técnico actual; no puede alterar R/M/H ni la solicitud del Médico.
- `emitir_presupuesto` sigue calculando el importe con la cantidad confirmada y no recotiza Presupuestos anteriores.
- No se resuelven P-04, P-05, P-10, P-14, P-22 ni la moneda/tipo de cambio.
- La intersección R∩Incluye es solo una proyección económica: excluye asociaciones globales que no fueron incluidas, pero no valida la integridad del Estudio ni limpia `SeAsocia`. Un requerido ausente de `Incluye` queda fuera de la sugerencia sin que eso certifique que el Estudio sea íntegro; las bajas del catálogo y los contaminantes también incluidos requieren tratamiento separado.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia y aprobaciones.
- [x] WBS compartido: sincronización pendiente porque el artefacto de Claude exige iniciar sesión; impedimento registrado, sin cambiar responsables/plazos. Al acceder, asignar la funcionalidad terminada a Joaquín Giménez Ruiz.
