# Plan — Transportista: Llegada y Armado Automático

**Fase:** 10 · **WBS:** t-3-8-2 y t-3-8-5 · **Feature:** 02

**Objetivo:** verificar que registrar la llegada dispare el armado/completado automático, con capacidad 10, origen, incompletos en espera y Pompe urgente, sin botón administrativo.

**Análisis:** V11–V13, D-18, D-08, CT-04/05; ESC-20, 44, 45, 71 y 72; P-24/P-37/P-03. Ministerio y la evaluación de edad son CT, no soluciones del PO.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja` y `api-error-handling`.

**Estado:** **APROBADO**. `revisor-backend` (iteración 2) y `revisor-calidad` (compuerta final) aprobaron sin hallazgos bloqueantes. Se corrigió la conciliación del Ministerio ante falla incierta (timeout/red/5xx) para no reenviar ciegamente; se agregó la prueba de llegada concurrente y la prueba de timeout sin reenvío ciego; no se modificó el armado ni el modelo de datos.

## Evidencia actual
- Rama `feature/recorrido`, HEAD inicial `8e25db1`; árbol limpio al comenzar esta feature. La feature 01 quedó aprobada y fue integrada por el usuario.
- `registrar_llegada` y `_armar_sample_sets` en `services.py`.
- Integridad CT-04/05 en `integridad.py`; reglas Pompe/origen/franja en `reglas.py`.
- `POST /api/logistica/llegadas`; no existe endpoint administrativo de armado.
- La llegada cambia las Muestras del actor, arma en una transacción y programa la Autorización del Ministerio después del commit. La llamada externa ya está fuera de `atomic`, con rechequeo de idempotencia al persistir.
- Verificación heredada de 01: **42 tests de Logística OK, 3 skips**; suite **502 OK, 13 skips**. Los casos ESC-20/44/45/71/72, P-24/P-37 y la idempotencia básica del Ministerio ya tienen pruebas.
- Brechas a comprobar en esta feature: carrera de dos llegadas completas de extremo a extremo y comportamiento ante un fallo de persistencia después de obtener la Autorización. No se ejecutarán pruebas de concurrencia contra PostgreSQL compartido.
- `analista-requerimientos` confirmó la cobertura y detectó una brecha concreta: tras éxito externo y falla local, el rechequeo de `fecha_autorizacion_ministerio` no impide una segunda emisión ciega. La prueba de concurrencia debe usar dos servicios completos, conexiones PostgreSQL independientes, un lote vacío preexistente y 5+5 Muestras; no alcanza con sincronizar antes de entrar al servicio.
- Diseño técnico mínimo a verificar: conservar el CSV como marca local de solicitud antes de llamar al Ministerio; si hay una respuesta ya almacenada, conciliarla sin reenviar. Si la emisión falla antes de responder, retirar la marca solo si el error garantiza que no hubo emisión (rechazo explícito del proveedor o error de validación local); ante timeout, red, 5xx u otra excepción cuyo resultado sea incierto, conservar la marca y no reenviar. No se agrega un estado de dominio ni una migración.

## Checklist de pasos
- [x] Verificar E08→E09 para todas las Muestras del actor y disparo automático.
- [x] Verificar lote abierto más antiguo como CT de P-24, sin afirmar único lote abierto.
- [x] Verificar 10+10+10+2, mezcla 3+7, incompleto en espera y Pompe urgente congelado.
- [x] Agregar prueba de dos `registrar_llegada` concurrentes con armado completo, no solo carrera sobre `_asignar_muestra_a_lote`.
- [x] Conciliar autorización de Ministerio y persistencia local para que un fallo no duplique recursos al reintentar.
- [x] Conservar P-03: no agregar transición de recepción/inicio de Facility sin decisión.
- [x] Pasar revisión técnica y compuerta de calidad: ambas **APROBADAS en iteración 2**.

## Evidencia de verificación (2026-12-03)
- `test_exito_ministerio_y_falla_local_no_reenvia_al_conciliar` falló antes de la corrección y luego pasó: la primera emisión queda registrada con referencia `SS-<id>`, el lote permanece listo pero no autorizado localmente y el segundo llamado concilia CSV/PDF sin una segunda invocación externa.
- `test_timeout_no_reenvia_ciego` (nuevo): ante `IntegracionNoDisponible` por timeout se conserva el CSV, no se reenvía al Ministerio y el lote queda pendiente de conciliación sin segunda invocación externa.
- `test_falla_garantizada_sin_emision_reintenta_y_autoriza` (nuevo): ante `IntegracionRechazada` se libera la marca y el reintento puede volver a invocar al Ministerio.
- `test_ct05_dos_llegadas_concurrentes_completan_un_lote` ejecuta dos servicios completos con 5+5 Muestras, un lote vacío preexistente y una barrera después de E08→E09. En PostgreSQL desechable comprobó diez Muestras recibidas en un único lote, origen 5/5, capacidad, Autorización local y ausencia de duplicados.
- SQLite: **44 tests de Logística OK, 4 skips** explícitos por requerir PostgreSQL. PostgreSQL local desechable: **44 tests OK, 0 skips**, incluidas las cuatro pruebas de concurrencia. La instancia fue detenida y su directorio eliminado; no se usó la base compartida.
- La primera ejecución PostgreSQL detectó que el test preexistente `test_turno_concurrente` no capturaba la `TransicionInvalida` esperada. Se corrigió solo esa captura de prueba, sin cambiar la lógica de Turnos.
- Suite completa en SQLite: **505 tests OK, 14 skips**; `makemigrations --check --dry-run`: **No changes detected**. `npm.cmd run typecheck`, `lint` y `build`: exitosos (132 módulos).
- Recorrido manual en Chrome con SQLite aislado: llegada de tres Muestras del primer Transportista y siete del segundo, ambas con HTTP 201. El Administrativo observó un único `SS-0001` con **10 de 10**, **Sample set completo**, origen 3/7 y **Autorizado por el Ministerio**. En base, las diez quedaron recibidas en un solo lote, sin sellado ni transición a Facility.
- No se agregaron estados, transiciones de Facility, modelos, migraciones, botones administrativos ni efectos reales de FedEx. Se eliminaron la base, semilla y respuestas locales temporales de la aceptación, sin borrar archivos preexistentes.

## Archivos que toca
- `logistica/services.py`, `integridad.py`, `reglas.py`, `queries.py`, `tests.py`.
- `integraciones/simuladores.py` y comandos de Ministerio relacionados.

## Cómo se verifica
- Tests ESC-20/44/45/71/72, P-24/P-37, idempotencia y falla de Ministerio.
- Pruebas reales de concurrencia en PostgreSQL cuando estén disponibles; registrar skips de SQLite sin ocultarlos.
- Suite backend, revisión técnica y compuerta de calidad.

## Cierre de seguimiento
- [x] `revisor-backend` APROBADO (iteración 2) y `revisor-calidad` APROBADO (compuerta final).
- [ ] Evidencia vinculada en WBS o impedimento registrado (pendiente, no se marca como resuelto por suposición).
