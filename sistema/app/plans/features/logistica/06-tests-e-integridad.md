# Plan — Tests e Integridad de Lotes

**Fase:** 10 · **WBS:** t-3-8-5 · **Feature:** 06

**Objetivo:** cerrar la cobertura de reglas, transiciones, concurrencia, API y archivos, con evidencia real del HEAD actual y sin presentar skips como pruebas ejecutadas.

**Análisis:** CT-04/05, ESC-19–23, 44, 45, 71 y 72; P-03/P-24/P-37. La concurrencia real requiere PostgreSQL y no puede certificarse con SQLite.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract` y `exoma-ux-ui`.

**Estado:** 36 tests de logística OK y 3 skips; 3 tests de recorridos disponibles. Faltan casos específicos.

## Cobertura actual y gaps
- Existen servicios, HTTP, comandos, archivos, reglas e integridad en `logistica/tests.py`.
- Falta ESC-23 y dos llegadas concurrentes end-to-end.
- `test_ct05_concurrencia_ultima_plaza`, `test_ct04_concurrencia_misma_muestra` y `test_turno_concurrente` se omiten fuera de PostgreSQL.
- No hay tests de componentes frontend; TypeScript no detecta la deriva Ninja por casting.

## Checklist de pasos
- [ ] Agregar regresiones de contratos TypeScript/Ninja para Muestras, Llegada, Orden y SampleSetLote.
- [ ] Agregar concurrencia de llegadas con armado y autorización completa.
- [ ] Ejecutar pruebas reales de concurrencia en PostgreSQL y registrar resultado o impedimento.
- [ ] Revisar ESC-23 solo como validación documental: sus episodios pertenecen a Facility y P-03 impide certificar la transición del core.
- [ ] Completar pruebas de errores/continuidad de comandos y conciliación externa.
- [ ] Ejecutar suite completa, `makemigrations --check --dry-run`, typecheck, lint y build.
- [ ] Pasar `revisor-backend` y luego `revisor-calidad`.

## Archivos que toca
- `logistica/tests.py`, `integraciones/tests.py` y fixtures/factories aplicables.
- `frontend/src/types/index.ts` y contratos relacionados.

## Cómo se verifica
- `poetry run python manage.py test --settings=config.test_settings`.
- `poetry run python manage.py test logistica --settings=config.test_settings`.
- `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings`.
- `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build`.

## Cierre de seguimiento
- [ ] Informe de tests y skips enlazado en WBS o impedimento registrado.
