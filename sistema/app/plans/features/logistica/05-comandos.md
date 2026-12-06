# Plan — Comandos de Simulación y Operación

**Fase:** 10 · **WBS:** t-3-8-5 · **Feature:** 05

**Objetivo:** revisar los tres comandos existentes, sus errores, idempotencia y continuidad, sin presentarlos como scheduler ni como armado productivo de la Orden.

**Análisis:** P-26, D-24, zona 17. Cargar la Orden y Ministerio/FedEx son simulaciones o criterios técnicos; no resuelven P-26 ni rechazos externos.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja` y `api-error-handling`.

**Estado:** **APROBADO**. `revisor-backend` y `revisor-calidad` APROBADOS en iteración 1. Implementación, pruebas automatizadas y ejecución manual completadas; WBS pendiente.

## Evidencia actual
- `cargar_orden_del_dia`: valida día hábil, feriado declarado y provincia; recibe paradas en orden manual.
- `reintentar_autorizaciones_ministerio`: no reevalúa la edad Pompe fijada en armado.
- `consultar_retiros_fedex`: RETIRADO implica fecha alcanzada y actualiza lote/Muestras/Estudios a **En viaje a la Facility de secuenciación**.
- Consulta a `analista-requerimientos` del 2026-12-03: argumentos, orden manual, reintentos y continuidad son CT/simulación, no reglas nuevas del PO. P-26/P-11/P-27, zona 10/17 y P-03 permanecen abiertos; no hay cron/Celery ni optimización.
- Las 24 pruebas de partida de Orden, Armado y Envío pasan. La brecha verificada es que `consultar_retiros_fedex` solo captura `ErrorDeIntegracion`: una excepción inesperada detiene los lotes siguientes.
- Cambio acotado: informar cada error por `stderr`, registrar la excepción inesperada sin exponerla en la salida, procesar todos los lotes y elevar `CommandError` al final si hubo fallos (CT, sin fijar un número de exit code en el dominio). Los estados exitosos siguen por `stdout`.
- La salida del Ministerio dirá «Lotes seleccionados para reintento», para no interpretar candidatos como autorizaciones exitosas; se conserva la conciliación ya aprobada.

## Checklist de pasos
- [x] Verificar argumentos, orden de paradas, días no laborables, feriado obligatorio y provincia del Transportista.
- [x] Probar reintento de Ministerio sin duplicar autorización ni reevaluar Pompe.
- [x] Hacer que un fallo inesperado en un lote no impida procesar los restantes o documentar/revisar la política actual.
- [x] Probar continuidad de `consultar_retiros_fedex` ante errores por lote y su salida.
- [x] Mantener explícito que no hay cron/Celery ni optimización mediante la API de recorridos.
- [x] Pasar revisión técnica y compuerta de calidad.

## Evidencia de implementación
- **28 tests focalizados OK** (24 de partida y 4 nuevos): orden exacto y Orden inmutable, argumentos inválidos sin crear Orden, continuidad de Ministerio y continuidad/cierre con error de FedEx.
- `consultar_retiros_fedex` procesa todos los lotes y solo después eleva `CommandError` si hubo fallos. El tercer lote se procesa aunque el primero tenga error de integración y el segundo una excepción inesperada; el detalle interno no aparece en `stderr`.
- `app/AGENTS.md` v1.15 registra el CT de continuidad y salida; no se agregaron scheduler, endpoints, campos ni migraciones.

## Evidencia de aceptación (2026-12-03)
- **511 tests OK, 14 skips** explícitos; **50 tests de Logística OK, 4 skips** por PostgreSQL; 28 tests focalizados OK. `makemigrations --check --dry-run`: **No changes detected**.
- `npm.cmd run typecheck`, `lint` y `build`: exitosos (132 módulos), aunque esta feature no modifica frontend.
- Ejecución real contra SQLite aislado: `cargar_orden_del_dia` creó dos paradas en el orden recibido `(2,1)` y las posiciones persistidas `(1,2)`; `reintentar_autorizaciones_ministerio` informó `Lotes seleccionados para reintento: 0`.
- Con tres retiros inválidos del stub, `consultar_retiros_fedex` escribió los tres errores por lote y terminó con **exit code 1** y `CommandError: Consulta finalizada con 3 lote(s) con error.` No llamó a servicios reales ni modificó `.env` o PostgreSQL compartido.
- SQLite y semilla temporal eliminados.

## Archivos que toca
- `logistica/management/commands/cargar_orden_del_dia.py`.
- `logistica/management/commands/reintentar_autorizaciones_ministerio.py`.
- `logistica/management/commands/consultar_retiros_fedex.py` y `tests.py`.

## Cómo se verifica
- Tests P-26, idempotencia, errores por lote, continuidad y **En viaje a la Facility de secuenciación**.
- Ejecución manual controlada con SQLite local, sin operaciones reales no acordadas.

## Cierre de seguimiento
- [x] `revisor-backend` APROBADO (iteración 1), sin hallazgos.
- [x] `revisor-calidad` APROBADO (iteración 1), sin hallazgos bloqueantes.
- [ ] Evidencia vinculada en WBS o impedimento registrado (pendiente; no se marca como sincronizado).
