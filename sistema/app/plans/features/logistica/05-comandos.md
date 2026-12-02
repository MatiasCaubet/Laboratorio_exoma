# Plan — Comandos de Simulación y Operación

**Fase:** 10 · **WBS:** t-3-8-5 · **Feature:** 05

**Objetivo:** revisar los tres comandos existentes, sus errores, idempotencia y continuidad, sin presentarlos como scheduler ni como armado productivo de la Orden.

**Análisis:** P-26, D-24, zona 17. Cargar la Orden y Ministerio/FedEx son simulaciones o criterios técnicos; no resuelven P-26 ni rechazos externos.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja` y `api-error-handling`.

**Estado:** comandos implementados; faltan pruebas de errores y continuidad.

## Evidencia actual
- `cargar_orden_del_dia`: valida día hábil, feriado declarado y provincia; recibe paradas en orden manual.
- `reintentar_autorizaciones_ministerio`: no reevalúa la edad Pompe fijada en armado.
- `consultar_retiros_fedex`: RETIRADO implica fecha alcanzada y actualiza lote/Muestras/Estudios a **En viaje a la Facility de secuenciación**.

## Checklist de pasos
- [ ] Verificar argumentos, orden de paradas, días no laborables, feriado obligatorio y provincia del Transportista.
- [ ] Probar reintento de Ministerio sin duplicar autorización ni reevaluar Pompe.
- [ ] Hacer que un fallo inesperado en un lote no impida procesar los restantes o documentar/revisar la política actual.
- [ ] Probar continuidad de `consultar_retiros_fedex` ante errores por lote y su salida.
- [ ] Mantener explícito que no hay cron/Celery ni optimización mediante la API de recorridos.
- [ ] Pasar revisión técnica y compuerta de calidad.

## Archivos que toca
- `logistica/management/commands/cargar_orden_del_dia.py`.
- `logistica/management/commands/reintentar_autorizaciones_ministerio.py`.
- `logistica/management/commands/consultar_retiros_fedex.py` y `tests.py`.

## Cómo se verifica
- Tests P-26, idempotencia, errores por lote, continuidad y **En viaje a la Facility de secuenciación**.
- Ejecución manual controlada con SQLite local, sin operaciones reales no acordadas.

## Cierre de seguimiento
- [ ] Evidencia vinculada en WBS o impedimento registrado.
