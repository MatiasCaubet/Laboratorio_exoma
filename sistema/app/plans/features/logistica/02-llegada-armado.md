# Plan — Transportista: Llegada y Armado Automático

**Fase:** 10 · **WBS:** t-3-8-2 y t-3-8-5 · **Feature:** 02

**Objetivo:** verificar que registrar la llegada dispare el armado/completado automático, con capacidad 10, origen, incompletos en espera y Pompe urgente, sin botón administrativo.

**Análisis:** V11–V13, D-18, D-08, CT-04/05; ESC-20, 44, 45, 71 y 72; P-24/P-37/P-03. Ministerio y la evaluación de edad son CT, no soluciones del PO.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja` y `api-error-handling`.

**Estado:** implementado; faltan pruebas de concurrencia de llegadas y conciliación externa.

## Evidencia actual
- `registrar_llegada` y `_armar_sample_sets` en `services.py`.
- Integridad CT-04/05 en `integridad.py`; reglas Pompe/origen/franja en `reglas.py`.
- `POST /api/logistica/llegadas`; no existe endpoint administrativo de armado.

## Checklist de pasos
- [ ] Verificar E08→E09 para todas las Muestras del actor y disparo automático.
- [ ] Verificar lote abierto más antiguo como CT de P-24, sin afirmar único lote abierto.
- [ ] Verificar 10+10+10+2, mezcla 3+7, incompleto en espera y Pompe urgente congelado.
- [ ] Agregar prueba de dos `registrar_llegada` concurrentes con armado completo, no solo carrera sobre `_asignar_muestra_a_lote`.
- [ ] Conciliar autorización de Ministerio y persistencia local para que un fallo no duplique recursos al reintentar.
- [ ] Conservar P-03: no agregar transición de recepción/inicio de Facility sin decisión.
- [ ] Pasar revisión técnica y compuerta de calidad.

## Archivos que toca
- `logistica/services.py`, `integridad.py`, `reglas.py`, `queries.py`, `tests.py`.
- `integraciones/simuladores.py` y comandos de Ministerio relacionados.

## Cómo se verifica
- Tests ESC-20/44/45/71/72, P-24/P-37, idempotencia y falla de Ministerio.
- Pruebas reales de concurrencia en PostgreSQL cuando estén disponibles; registrar skips de SQLite sin ocultarlos.
- Suite backend, revisión técnica y compuerta de calidad.

## Cierre de seguimiento
- [ ] Evidencia vinculada en WBS o impedimento registrado.
