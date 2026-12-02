# Plan — Auditoría y cierre de Logística

**Fase:** 10 · **WBS:** t-3-8-1 a t-3-8-5

**Objetivo:** cerrar la implementación existente sin reescribirla, obteniendo evidencia actual, corrigiendo contratos/documentación y completando el recorrido manual antes de sincronizar el WBS.

**Análisis:** consultas del 2026-12-02 a `analista-requerimientos` y auditoría estática de `development`. La fase 10 tiene código aprobado históricamente, pero sigue en curso por recorrido manual y WBS. No se parte de cero.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** en curso.

## Evidencia de partida
- Backend, cuatro pantallas y tres comandos implementados.
- **36 tests de logística OK, 3 omitidos por requerir PostgreSQL**; **3 tests de recorridos** en `integraciones/tests.py`.
- `npm.cmd run typecheck` y `npm.cmd run lint` exitosos en la revisión inicial.
- Rama `feature/recorrido` inicialmente igual a `development`; `.env` modificado previamente debe preservarse.

## Checklist de pasos
- [ ] Corregir la deriva TypeScript/Ninja sin cambiar el comportamiento de las pantallas.
- [ ] Actualizar documentación contradictoria: plan inicial retirado, `features/README.md`, fase 03/FedEx stateless, referencias históricas del frontend.
- [ ] Revisar efectos externos dentro de transacciones de FedEx y Ministerio, evitando duplicados al reintentar.
- [ ] Ejecutar suite completa, typecheck, lint y build sobre el código corregido.
- [ ] Realizar el recorrido manual en día hábil con SQLite local y registrar evidencia por pantalla.
- [ ] Pasar `revisor-backend` hasta APROBADO y luego `revisor-calidad`.
- [ ] Sincronizar WBS con enlaces a evidencia, sin cambiar responsables ni plazos.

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
