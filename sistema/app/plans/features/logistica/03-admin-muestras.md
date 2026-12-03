# Plan — Administrativo: Muestras Recibidas y Sample Sets

**Fase:** 10 · **WBS:** t-3-8-3, t-3-8-4 y t-3-8-5 · **Feature:** 03

**Objetivo:** completar las vistas del Administrativo para Muestras recibidas y Sample sets, con origen, volumen, insuficiencia, Pompe, filtros y resumen por etapa, sin acción manual de armado.

**Análisis:** V12 paso 5, O35.I22, D-18; P-02/P-24/P-37/P-17. Los filtros por etapa y contadores son CT, no estados nuevos.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** **APROBADO**. `revisor-backend` (iteración 4) y `revisor-calidad` (compuerta final, iteración 2) aprobaron sin hallazgos bloqueantes. Se corrigieron contratos TypeScript (`AvisoMuestra`, `Page<T>`), se agregaron filtros, resumen por etapa y rótulos de pendientes a `Muestras.tsx`, y se resolvió la condición de carrera en las solicitudes de Sample sets con un contador de solicitud vigente. La cuadrícula de 10 posiciones de la maqueta no se implementa porque el backend no devuelve la lista ordenada de Muestras por lote; se mantiene la tabla agregada con los datos del contrato actual.

## Evidencia actual
- Consultas y servicios de Muestras/lotes en `queries.py` y `services.py`.
- `GET /muestras-recibidas`, `GET /sample-sets` y `GET /sample-sets/resumen` con paginación.
- `pages/admin/Muestras.tsx` conectada: volumen «Sin dato», insuficiencia, Pompe y transportista de origen correctos.
- `pages/admin/Envios.tsx`: filtros por etapa y resumen calculados en servidor (`SampleSet.objects.aggregate` con `Count(filter=...)`), independientes de página.
- Contratos TypeScript ya sincronizados con `logistica/schemas.py`: `MuestraRecibida` (estudio texto, insuficiente y fecha_llegada_central nulables), `MuestraTransporte`, `Llegada.recibidas`, `OrdenDelDia` (id_orden), `SampleSetLote` (campos de SampleSetOut).
- Consulta a `analista-requerimientos` iniciada antes de modificar código.

## Checklist de pasos
- [x] Corregir `MuestraRecibida`: `estudio` como texto, `insuficiente` y `fecha_llegada_central` con nulabilidad real (ya estaba en 00/01).
- [x] Corregir `MuestraTransporte`, `Llegada.recibidas`, `OrdenDelDia` y `SampleSetLote` contra los schemas de Ninja (ya estaba en 00/01).
- [x] Corregir `AvisoMuestra`: `estudio` texto (no número), `insuficiente` nulable (no booleano requerido).
- [x] Corregir `Page<T>`: solo `items` y `count` (sin `page`/`page_size` obligatorios que no están en la respuesta real de Ninja PageNumberPagination).
- [x] Verificar volumen nulo como «Sin dato», insuficiencia, Pompe y transportista de origen.
- [x] Comparar tabla actual con cuadrícula de diez posiciones de la maqueta y rótulos P-24/P-37/P-17, sin agregar funcionalidad no respaldada: se mantiene tabla agregada porque el backend no devuelve la lista ordenada de Muestras por lote; se agregan rótulos P-24/P-37/P-17.
- [x] Verificar filtros y resumen calculados en servidor, independientes de página: se agrega dropdown de etapa y contadores por etapa a `Muestras.tsx`; `Envios.tsx` ya los tenía.
- [x] Ejecutar build y recorrido manual, luego revisión técnica y compuerta de calidad.

## Archivos que toca
- `logistica/schemas.py`, `queries.py`, `controller.py`, `tests.py`.
- `frontend/src/pages/admin/Muestras.tsx`, `services/logistica.ts`, `types/index.ts`.

## Cómo se verifica
- Tests de paginación, filtros, resumen, Pompe y lote listo sin Autorización.
- Contratos TypeScript contra OpenAPI/Ninja, typecheck, lint y build.
- Comparación con `Admin_Muestras.dc.html` y recorrido manual.

## Evidencia de aceptación (2026-12-03)
- **45 tests de Logística OK, 4 skips** explícitos por PostgreSQL. Suite completa: **505 OK, 14 skips**. `makemigrations --check --dry-run`: **No changes detected**. `npm.cmd run typecheck`, `lint` y `build`: exitosos (132 módulos).
- Recorrido manual en Chrome con SQLite aislado: recogida y llegada de 3 Muestras del Transportista 1 y 7 del Transportista 2, ambas con HTTP 201.
- Vista del Administrativo verificada:
  - **Avisos de centros**: «Sin dato» para volumen nulo, «1.50 ml · Muestra insuficiente», «3.00 ml», «2.50 ml».
  - **Muestras recibidas**: transportista de origen (`admin03_t1 Prueba`, `admin03_t2 Prueba`) y lote (`SS-0001`, `SS-0002`).
  - **Alerta de Pompe urgente**: 1 muestra en la página.
  - **Sample sets generados**: resumen por etapa (Pendiente autorización: 1, Autorizados: 1, Sellados: 0, Retiro programado: 0, En viaje: 0), dropdown de filtro por etapa, rótulos P-02/P-24/P-37/P-17.
  - **Filtro por etapa**: con «Autorizados» solo muestra SS-0001 (autorizado con Pompe urgente); SS-0002 (esperando completar) queda fuera.
  - **Envío del lote**: `envioDelLote` muestra retiro programado con fecha/hora antes que sellado; `localizacion` tiene prioridad para «En viaje a la Facility de secuenciación».
- La cuadrícula de 10 posiciones de la maqueta no se implementa porque el backend no devuelve la lista ordenada de Muestras por lote; se mantiene tabla agregada con cantidad, estado, origen, envío y Pompe.
- No se agregaron acciones manuales de armado, carga de volumen, estados de Facility ni funcionalidades no respaldadas.
- **Iteración 2 de revisión técnica:** se corrigieron los hallazgos de iteración 1 (`envioDelLote` con retiro programado, `AvisoMuestra.volumen_ml` como string, rótulo P-02 agregado).
- **Iteración 3 de revisión técnica:** se corrigió la condición de carrera detectada por `revisor-calidad` en las solicitudes de Sample sets: se usa `solicitudLotes` (useRef con contador incremental) para descartar respuestas anteriores y mantener consistencia entre filtro, lotes, total y página.
- **Iteración 4 de revisión técnica:** se corrigió el bloqueo de la carga inicial detectado por `revisor-backend` en iteración 3: la invalidación por `solicitudLotes` ahora solo afecta a los lotes; Muestras, Avisos y resumen siempre se aplican, y `setCargando(false)` siempre se ejecuta.

## Cierre de seguimiento
- [x] `revisor-backend` APROBADO (iteración 4).
- [x] `revisor-calidad` APROBADO (compuerta final, iteración 2).
- [ ] Evidencia vinculada en WBS o impedimento registrado (pendiente, no se marca como resuelto por suposición).
