# Plan — Administrativo: Muestras Recibidas y Sample Sets

**Fase:** 10 · **WBS:** t-3-8-3, t-3-8-4 y t-3-8-5 · **Feature:** 03

**Objetivo:** completar las vistas del Administrativo para Muestras recibidas y Sample sets, con origen, volumen, insuficiencia, Pompe, filtros y resumen por etapa, sin acción manual de armado.

**Análisis:** V12 paso 5, O35.I22, D-18; P-02/P-24/P-37/P-17. Los filtros por etapa y contadores son CT, no estados nuevos.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** implementado; requiere corrección de contratos y comparación visual.

## Evidencia actual
- Consultas y servicios de Muestras/lotes en `queries.py` y `services.py`.
- `GET /muestras-recibidas`, `GET /sample-sets` y `GET /sample-sets/resumen` con paginación.
- `pages/admin/Muestras.tsx` conectada.

## Checklist de pasos
- [ ] Corregir `MuestraRecibida`: `estudio` como texto, `insuficiente` y `fecha_llegada_central` con nulabilidad real.
- [ ] Corregir `MuestraTransporte`, `Llegada.recibidas`, `OrdenDelDia` y `SampleSetLote` contra los schemas de Ninja.
- [ ] Verificar volumen nulo como «Sin dato», insuficiencia, Pompe y transportista de origen.
- [ ] Comparar tabla actual con cuadrícula de diez posiciones de la maqueta y rótulos P-24/P-37/P-17, sin agregar funcionalidad no respaldada.
- [ ] Verificar filtros y resumen calculados en servidor, independientes de página.
- [ ] Ejecutar build y recorrido manual, luego revisión técnica y compuerta de calidad.

## Archivos que toca
- `logistica/schemas.py`, `queries.py`, `controller.py`, `tests.py`.
- `frontend/src/pages/admin/Muestras.tsx`, `services/logistica.ts`, `types/index.ts`.

## Cómo se verifica
- Tests de paginación, filtros, resumen, Pompe y lote listo sin Autorización.
- Contratos TypeScript contra OpenAPI/Ninja, typecheck, lint y build.
- Comparación con `Admin_Muestras.dc.html` y recorrido manual.

## Cierre de seguimiento
- [ ] Evidencia vinculada en WBS o impedimento registrado.
