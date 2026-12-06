# Plan — Auditoría y cierre de Logística

**Fase:** 10 · **WBS:** t-3-8-1 a t-3-8-5

**Objetivo:** cerrar la implementación existente sin reescribirla, obteniendo evidencia actual, corrigiendo contratos/documentación y completando el recorrido manual antes de sincronizar el WBS.

**Análisis:** consultas del 2026-12-02 a `analista-requerimientos` y auditoría estática de `development`. La fase 10 tiene código aprobado históricamente, pero sigue en curso por recorrido manual y WBS. No se parte de cero.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** en revisión final. `revisor-backend` APROBADO en iteración 2; `revisor-calidad` pendiente por sobrecarga del proveedor en tres intentos, sin hallazgos del código.

## Evidencia de partida
- Backend, cuatro pantallas y tres comandos implementados.
- **36 tests de logística OK, 3 omitidos por requerir PostgreSQL**; **3 tests de recorridos** en `integraciones/tests.py`.
- `npm.cmd run typecheck` y `npm.cmd run lint` exitosos en la revisión inicial.
- Rama `feature/recorrido` inicialmente igual a `development`; `.env` modificado previamente debe preservarse.

## Checklist de pasos
- [x] Corregir la deriva TypeScript/Ninja sin cambiar el comportamiento de las pantallas.
- [x] Actualizar documentación contradictoria: plan inicial retirado, `features/README.md`, fase 03/FedEx stateless, referencias históricas del frontend.
- [x] Revisar efectos externos dentro de transacciones de FedEx y Ministerio, evitando duplicados al reintentar.
- [x] Ejecutar suite completa, typecheck, lint y build sobre el código corregido (**499 tests OK, 13 skips; build OK**).
- [x] Realizar el recorrido manual hasta la programación del retiro y registrar evidencia por pantalla. Queda pendiente únicamente la transición al alcanzar la fecha real de FedEx.
- [x] Pasar `revisor-backend` hasta APROBADO.
- [ ] Completar `revisor-calidad`: tres intentos fallidos por HTTP 429/sobrecarga del proveedor, sin veredicto. Se reintenta cuando esté disponible.
- [ ] Sincronizar WBS con enlaces a evidencia, sin cambiar responsables ni plazos.

## Evidencia del recorrido manual (2026-12-02)
- 10 Muestras recogidas y llegada registrada en Chrome; lote completo con origen y Autorización del Ministerio.
- Muestras recibidas y Sample sets visibles; CSV y Autorización PDF con HTTP 200.
- Sellado y programación del retiro con HTTP 201.
- FedEx real informa **PROGRAMADO** para `2026-12-03 10:00 -03:00`, `simulado=False`. No se forzó retiro ni cambio de estado. `consultar_retiros_fedex` queda pendiente de ejecutar al alcanzar la fecha.

## Archivos que toca
- `frontend/src/types/index.ts`, `services/logistica.ts` y pantallas afectadas.
- `logistica/services.py` y tests por conciliación de efectos externos.
- `plans/fases/10-logistica.md`, `plans/plan-global-implementacion.md`, `docs/guias/modelo_datos.md` y esta carpeta de features.

## Cómo se verifica
- `poetry run python manage.py test logistica --settings=config.test_settings` y luego suite completa.
- `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build`.
- Recorrido manual: Orden → recogida → llegada → lotes → CSV/PDF → sellado → retiro → **En viaje a la Facility de secuenciación**.
- Revisión técnica y compuerta final obligatorias.

## Notas
- Los resultados históricos del 2026-11-21 no sustituyen la evidencia fresca.
- No se aplican migraciones a PostgreSQL compartido sin aviso. No se modifica `sistema/Documentación de requerimientos/` ni `.env`.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado.
