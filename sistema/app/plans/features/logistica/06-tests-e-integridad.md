# Plan — Tests e Integridad de Lotes

**Fase:** 10 · **WBS:** t-3-8-5 · **Feature:** 06

**Objetivo:** cerrar la cobertura de reglas, transiciones, concurrencia, API y archivos, con evidencia real del HEAD actual y sin presentar skips como pruebas ejecutadas.

**Análisis:** CT-04/05, ESC-19–23, 44, 45, 71 y 72; P-03/P-24/P-37. La concurrencia real requiere PostgreSQL y no puede certificarse con SQLite.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract` y `exoma-ux-ui`.

**Estado:** **APROBADO**. `revisor-backend` APROBADO en iteración 2 y `revisor-calidad` APROBADO en iteración 1. RB-01 resuelto; WBS pendiente.

## Cobertura actual y gaps
- Existen servicios, HTTP, comandos, archivos, reglas e integridad en `logistica/tests.py`.
- `test_ct05_dos_llegadas_concurrentes_completan_un_lote` ya cubre dos servicios completos 5+5 con armado y Autorización local; fue aprobado en 02. Se repetirá junto con las otras tres pruebas PostgreSQL, sin reescribirlo.
- `test_ct05_concurrencia_ultima_plaza`, `test_ct04_concurrencia_misma_muestra` y `test_turno_concurrente` se omiten fuera de PostgreSQL; esos skips son correctos y no cuentan como ejecución.
- No se agregarán tests de componentes ni dependencias. Una `SimpleTestCase` comparará el OpenAPI real de Ninja con las interfaces TypeScript para detectar campos, tipos y nulabilidad, incluida `Decimal → string | null` y la paginación `{items,count}`.
- Consulta a `analista-requerimientos` del 2026-12-03: ESC-23 es validación exclusivamente documental de dos episodios de Facility; no certifica E13→E14, callback ni recepción por el core. P-03/P-24/P-37 permanecen abiertos.
- PostgreSQL 16 está disponible localmente y `config/test_postgres_settings.py` usa solo `127.0.0.1:55441` con la base desechable `test_exoma_fase02`; no se ejecutará nada contra el compartido.
- La primera ejecución PostgreSQL (52 tests) detectó un falso positivo de SQLite: `test_reintento_no_reevalua_pompe` usaba timeout y encontraba un PDF residual, esperando una nueva emisión prohibida por la conciliación. Se corrige el escenario a `IntegracionRechazada` (falla garantizada sin emisión), sin modificar servicios.
- La auditoría de contratos detectó documentación desactualizada en `ninja-react-contract`: se corrige a snake_case, respuesta paginada `{items,count}` y `Decimal → string`, en coherencia con Ninja y el código vigente. La regresión usa OpenAPI, no las reglas históricas incorrectas.
- RB-01 (`revisor-backend`, iteración 1): las primeras aserciones por subcadena aceptaban `null`/uniones adicionales, arrays primitivos incorrectos y `$refs` cruzados. Se reemplazan por generación recursiva del tipo TypeScript esperado desde OpenAPI y comparación normalizada exacta, incluidos objetos inline y `$refs` de paginación. Se agregan cuatro casos negativos del comparador.

## Checklist de pasos
- [x] Agregar regresiones de contratos TypeScript/Ninja para Muestras, Llegada, Orden y SampleSetLote.
- [x] Agregar concurrencia de llegadas con armado y autorización completa (ya agregada y aprobada en 02; no se reescribió).
- [x] Ejecutar pruebas reales de concurrencia en PostgreSQL y registrar resultado o impedimento.
- [x] Revisar ESC-23 solo como validación documental: sus episodios pertenecen a Facility y P-03 impide certificar la transición del core.
- [x] Completar pruebas de errores/continuidad de comandos y conciliación externa (cerradas en 02/04/05).
- [x] Ejecutar suite completa, `makemigrations --check --dry-run`, typecheck, lint y build.
- [x] Pasar `revisor-backend` y luego `revisor-calidad`.

## Evidencia de aceptación (2026-12-03)
- `ContratosNinjaTypeScriptTests`: **3 tests OK** que comparan el OpenAPI real con `AvisoMuestra`, `MuestraRecibida`, `MuestraTransporte`, `Llegada`, `LoteResumen`, `OrdenDelDia`, `ParadaOrden` y `SampleSetLote`; validan campos, tipos exactos, nulabilidad bidireccional, arrays primitivos, `$refs`, objetos inline y `Page<T>`/`Paged*Out` solo con `{items,count}`. Casos negativos incluidos: array primitivo incorrecto, `null` indebido, unión adicional y `$ref` paginado cruzado.
- PostgreSQL 16 local desechable: **53 tests de Logística OK, 0 skips**, incluidos `test_ct05_dos_llegadas_concurrentes_completan_un_lote`, `test_ct05_concurrencia_ultima_plaza`, `test_ct04_concurrencia_misma_muestra` y `test_turno_concurrente`. Instancia detenida y directorio eliminado; no se usó el compartido.
- La primera ejecución PostgreSQL detectó un falso positivo de SQLite por un PDF residual. Se corrigió solo `test_reintento_no_reevalua_pompe` para usar `IntegracionRechazada` (falla garantizada sin emisión); la prueba corregida pasa en ambos motores y la lógica productiva no cambió.
- SQLite, suite completa: **514 tests OK, 14 skips**, incluidos los cuatro skips de concurrencia que correctamente no se ejecutan fuera de PostgreSQL. `makemigrations --check --dry-run`: **No changes detected**.
- `npm.cmd run typecheck`, `lint` y `build`: exitosos (132 módulos).
- ESC-23 validado documentalmente en `Escenarios_Leite_v1.1.md` líneas 545–567: Facility recibe y procesa externamente; no hay callback ni transición E13→E14 certificable por el core. P-03/P-24/P-37 siguen abiertos y no se convirtieron en tests falsamente ejecutables.

## Archivos que toca
- `logistica/tests.py`, `integraciones/tests.py` y fixtures/factories aplicables.
- `frontend/src/types/index.ts` y contratos relacionados.

## Cómo se verifica
- `poetry run python manage.py test --settings=config.test_settings`.
- `poetry run python manage.py test logistica --settings=config.test_settings`.
- `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings`.
- `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build`.

## Cierre de seguimiento
- [x] `revisor-backend` APROBADO (iteración 2); RB-01 resuelto con comparación exacta y casos negativos.
- [x] `revisor-calidad` APROBADO (iteración 1), sin hallazgos bloqueantes.
- [ ] Informe de tests y skips enlazado en WBS o impedimento registrado (pendiente; no se marca como sincronizado).
