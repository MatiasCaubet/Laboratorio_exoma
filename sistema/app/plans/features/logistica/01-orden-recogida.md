# Plan — Transportista: Orden del día y Recogida

**Fase:** 10 · **WBS:** t-3-8-1, t-3-8-4 y t-3-8-5 · **Feature:** 01

**Objetivo:** verificar y completar la consulta de la Orden propia y la recogida parcial en los Centros, conservando orden fijo, pertenencia, origen y transición a **En transporte al laboratorio central**.

**Análisis:** O34, S07, V10, E07→E08, ESC-19; D-18; P-11/P-26. Recogida parcial y consulta de la Orden de hoy son CT de fase 10, no reglas nuevas del PO.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** implementado; requiere revisión y aceptación manual.

## Evidencia actual
- `OrdenDelDia` y `Recorre` en `logistica/models.py`.
- `orden_del_dia` y `registrar_recogida` en `services.py`.
- `GET /api/logistica/orden-del-dia` y `POST /api/logistica/recogidas`.
- `Recorrido.tsx` y `Parada.tsx` conectados a `services/logistica.ts`.

## Checklist de pasos
- [ ] Confirmar rol Transportista, Orden propia, fecha por defecto, paradas ordenadas y centro ajeno 404.
- [ ] Confirmar recogida parcial: Muestra de otro Centro 400, estado inválido 409 y no seleccionadas que siguen listas.
- [ ] Revisar contratos TypeScript `OrdenDelDia`, `MuestraTransporte` y `Llegada` contra los schemas reales.
- [ ] Comparar pantallas con `Transportista_Ruta.dc.html` y `Transportista_Parada.dc.html`, sin convertir ml/Pompe en requisitos del actor.
- [ ] Ejecutar el recorrido manual de recogida y registrar evidencia.
- [ ] Pasar revisión técnica y compuerta de calidad.

## Archivos que toca
- `logistica/models.py`, `schemas.py`, `services.py`, `queries.py`, `controller.py`, `tests.py`.
- `frontend/src/pages/transportista/Recorrido.tsx`, `Parada.tsx`, `services/logistica.ts`, `types/index.ts`.

## Cómo se verifica
- Tests existentes ESC-19, recogida parcial, centro/Muestra ajena y estados inválidos.
- Tests de contrato vacío, 401/403/404/409/422 según corresponda.
- Typecheck, lint, build y recorrido manual.
- No incluir mapa ni optimización en esta feature: pertenecen a 07 y a P-11/P-26.

## Cierre de seguimiento
- [ ] Evidencia vinculada en WBS o impedimento registrado.
