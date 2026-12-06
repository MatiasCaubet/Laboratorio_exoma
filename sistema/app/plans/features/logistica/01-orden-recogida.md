# Plan — Transportista: Orden del día y Recogida

**Fase:** 10 · **WBS:** t-3-8-1, t-3-8-4 y t-3-8-5 · **Feature:** 01

**Objetivo:** verificar y completar la consulta de la Orden propia y la recogida parcial en los Centros, conservando orden fijo, pertenencia, origen y transición a **En transporte al laboratorio central**.

**Análisis:** O34, S07, V10, E07→E08, ESC-19; D-18; P-11/P-26. Recogida parcial y consulta de la Orden de hoy son CT de fase 10, no reglas nuevas del PO.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** **APROBADO**. `revisor-backend` y `revisor-calidad` aprobaron en iteración 1, sin hallazgos bloqueantes. La auditoría no encontró brechas funcionales en el código de producción; se agregaron únicamente pruebas de aceptación HTTP y esta evidencia. La sincronización del WBS compartido queda pendiente y visible.

## Evidencia actual
- Rama `feature/recorrido`, HEAD inicial `6be7dfa`; árbol de trabajo sin cambios al comenzar esta feature.
- `OrdenDelDia` y `Recorre` en `logistica/models.py`.
- `orden_del_dia` y `registrar_recogida` en `services.py`.
- `GET /api/logistica/orden-del-dia` y `POST /api/logistica/recogidas`.
- `Recorrido.tsx` y `Parada.tsx` conectados a `services/logistica.ts`.
- Contratos `OrdenDelDia`, `ParadaOrden`, `MuestraTransporte` y `Llegada` coinciden estáticamente con los schemas Ninja, incluidos `id_orden`, fechas/nulabilidad y `recibidas`/`lotes`.
- Auditoría inicial: la implementación ya filtra la Orden por Transportista y fecha, ordena paradas, restringe la recogida a un Centro de la Orden de hoy, conserva el origen y ejecuta la transición bajo bloqueo. Faltan pruebas HTTP explícitas para varios criterios de aceptación ya implementados.
- Verificación inicial: **39 tests de Logística OK, 3 skipped** por requerir PostgreSQL; `npm.cmd run typecheck`, `lint` y `build` exitosos. Los skips no se contabilizan como concurrencia verificada.
- `analista-requerimientos` confirmó en el reintento que el encuadre es correcto: E07→E08 es una transición de Muestra (el Estudio no cambia por P-14), la recogida no arma lotes, no se agrega validación de secuencia no definida y mapa/optimización quedan fuera. Señaló como brecha de evidencia las pruebas HTTP de aislamiento/orden, recogida parcial, errores 400/409 y atomicidad de una lista mixta. El primer intento había fallado por límite de cola del proveedor.

## Checklist de pasos
- [x] Confirmar rol Transportista, Orden propia, fecha por defecto, paradas ordenadas y centro ajeno 404.
- [x] Confirmar recogida parcial: Muestra de otro Centro 400, estado inválido 409 y no seleccionadas que siguen listas.
- [x] Agregar evidencia HTTP de la lista mixta atómica, del Estudio sin transición y de que la recogida no crea Sample sets; no modificar reglas ya implementadas si las pruebas pasan.
- [x] Revisar contratos TypeScript `OrdenDelDia`, `MuestraTransporte` y `Llegada` contra los schemas reales y OpenAPI.
- [x] Comparar pantallas con `Transportista_Ruta.dc.html` y `Transportista_Parada.dc.html`, sin convertir ml/Pompe en requisitos del actor.
- [x] Ejecutar el recorrido manual de recogida y registrar evidencia.
- [x] Pasar revisión técnica y compuerta de calidad: ambas **APROBADAS en iteración 1**.

## Evidencia de aceptación (2026-12-03)
- Se agregaron tres tests HTTP: Orden propia con fecha por defecto/explícita y paradas ordenadas; recogida parcial con Estudio inalterado y sin armado; errores 400/404/409 y rollback de una lista mixta. La matriz existente conserva 401/403/422.
- **42 tests de Logística OK, 3 skipped** por requerir PostgreSQL. Suite completa: **502 tests OK, 13 skipped**; los skips no se presentan como concurrencia verificada.
- `makemigrations --check --dry-run`: **No changes detected**. `npm.cmd run typecheck`, `lint` y `build`: exitosos (132 módulos). `git diff --check`: sin errores.
- OpenAPI real confirmó `GET /api/logistica/orden-del-dia` y `POST /api/logistica/recogidas`, con sus schemas y `SessionAuth`.
- Recorrido manual en Chrome con SQLite aislado y día hábil: la Orden mostró dos paradas en posiciones 1 y 2. En la primera, tres Muestras disponibles; se desmarcaron M-0001 y M-0003 y se registró solo M-0002 con HTTP 201.
- Al volver, la parada siguió **Pendiente**, con dos Muestras por retirar, una recogida y el orden inalterado. Al reabrirla solo ofreció M-0001 y M-0003. En base, M-0002 quedó **En transporte al laboratorio central** con su Transportista; las demás siguieron **Listo para retirar** y no se creó ningún Sample set. No se registró llegada ni se invocó FedEx.
- No se agregaron mapa, optimización, ml, Pompe, estados, textos ni acciones nuevas. Los archivos temporales de la semilla y la base aislada se eliminaron al terminar.

## Archivos que toca
- `logistica/models.py`, `schemas.py`, `services.py`, `queries.py`, `controller.py`, `tests.py`.
- `frontend/src/pages/transportista/Recorrido.tsx`, `Parada.tsx`, `services/logistica.ts`, `types/index.ts`.

## Cómo se verifica
- Tests existentes ESC-19, recogida parcial, centro/Muestra ajena y estados inválidos.
- Tests de contrato vacío, 400/401/403/404/409/422 según corresponda.
- Typecheck, lint, build y recorrido manual.
- No incluir mapa ni optimización en esta feature: pertenecen a 07 y a P-11/P-26.

## Cierre de seguimiento
- [ ] Evidencia vinculada en WBS o impedimento registrado.
