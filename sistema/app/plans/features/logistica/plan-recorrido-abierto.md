# Plan — Feature Recorrido abierto por transportista

**Fase:** 10 (logística)

**Objetivo:** un Transportista tiene como máximo un recorrido abierto (Orden del día sin cerrar). La Orden se cierra al registrar la llegada al laboratorio central y puede permanecer abierta varios días hasta ese cierre. El armado del próximo día hábil saltea provincias cuyo transportista ya tiene una orden sin cerrar.

**Análisis:** consulta a `analista-requerimientos`. La implementación actual asume una Orden del día por transportista y fecha (`UniqueConstraint(usuario, fecha)`, `models.py:27`), y `registrar_llegada` no cierra ninguna orden (`services.py:132-144`). P-26 (quién arma y cuándo queda fija) sigue abierta (`DECISIONES.md:350`). D-49 y O34 se mantienen: una vez iniciada, la orden es fija.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `.claude/skills/exoma-ux-ui/`, `ninja-react-contract`.

**Estado:** implementado y aprobado el 2026-12-15. ID D-53. Abre P-79 y P-78.

## Desvíos al implementar (2026-12-15)

- **Demo sin tocar** (instrucción del usuario): no se hizo el paso del seed; se arma un seed nuevo después. Con el seed actual, `transporte.cba` queda con Muestras en transporte sin Orden y no puede registrar la llegada.
- **Historial** (instrucción del usuario): se ajustó (solo cerradas, contando desde la fecha de la Orden hasta el cierre), en contra de la nota «no se modifica».
- **Migración:** no cierra todas. Las pasadas se cierran al final de su día (no con la hora de la migración, para que el historial no les atribuya recogidas posteriores) y queda abierta, por Transportista, la que se está usando (una fecha cerrada no se puede rearmar).
- **Pantalla del Administrativo** (`OrdenesDelDia.tsx`, no estaba en la lista): muestra la Orden sin cerrar y permite cerrarla o cancelarla.
- **Tablero** (hallazgo de la revisión): `HechoOrden.fecha_cierre` (`almacen/0003`), recogidas por la ventana fecha–cierre y canceladas fuera.
- **Canceladas:** fuera del historial del Transportista.
- Lo que sigue desde «Notas» es el texto original del plan; donde difiera, rigen estos desvíos.
- Se quitó de `Recorrido.tsx` la llegada sin Orden; el diálogo de llegada avisa que cierra la Orden.

## Decisiones (instrucción del usuario)

1. La orden arranca en el próximo día hábil y queda fija desde las 00:00 de ese día (D-49/O34 se mantienen). Se edita solo antes.
2. Un transportista tiene como máximo una orden sin cerrar.
3. La orden se cierra al registrar la llegada al laboratorio central, sin importar cuántos días pasaron.
4. El Administrativo puede cerrar o cancelar una orden con motivo (apoyado en `CambioOrdenDelDia`).
5. Sin ediciones en medio del recorrido.
6. Las muestras nuevas esperan a la próxima orden, salvo en centros que ya están en la orden en curso: `services.py:94` lista las muestras «Listo para retirar» al momento de consultar la orden (incluidas las nuevas que aparezcan en centros de la orden); las de centros fuera de la orden esperan a la próxima orden (`extracciones/queries.py:42-45` filtra por centro y estado `LISTO_PARA_RETIRAR`).
7. Estimación de días: informativa y para más adelante, fuera de este plan.
8. Buenos Aires cuenta como una sola provincia.

### Decisión tomada: Alternativa A

Cuando el Administrativo cierra o cancela una orden y el transportista tiene Muestras `EN_TRANSPORTE` (recogidas pero aún no llegadas al laboratorio central), se rechaza con `409` y mensaje en español: «La orden tiene muestras en transporte; no se puede cerrar o cancelar hasta que se registre la llegada». El transportista debe registrar primero la llegada.

**Alternativa B (descartada):** permitir el cierre/cancelación explícita con motivo registrado en `CambioOrdenDelDia`, quedando las muestras `EN_TRANSPORTE` huérfanas de orden (se registran como recogidas sin orden asociada; requieren manejo posterior). Se descarta porque deja muestras sin orden asociada y rompe el rastro del recorrido.

## Verificaciones con código actual (solo lectura)

### Muestras «Listo para retirar» por parada en Recorrido.tsx / services.orden_del_dia

**Sí.** Cada parada del transportista incluye la cantidad de muestras «Listo para retirar» de ese centro:

- `sistema/app/logistica/services.py:94`: en `orden_del_dia`, cada parada incluye `"muestras_para_retirar": list(queries.muestras_para_retirar(centro.id_centro).values_list("id_muestra", flat=True))`.
- `sistema/app/logistica/queries.py:42-45`: `muestras_para_retirar(id_centro)` filtra `Muestra` por `estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR` de ese centro.
- `sistema/frontend/src/pages/transportista/Recorrido.tsx:104`: `estadoParada(parada.muestras_para_retirar.length, parada.recogidas)`.
- `sistema/frontend/src/pages/transportista/Recorrido.tsx:114`: `{parada.muestras_para_retirar.length} listas para retirar · {parada.recogidas} recogidas hoy`.
- `sistema/frontend/src/pages/transportista/Recorrido.tsx:117`: `StatePill` con estado "Pendiente" si `muestras > 0`.

### Comportamiento de registrar_recogida con una muestra en un centro de una orden ya iniciada

**Verificado en `sistema/app/logistica/services.py:113-129`:**

```python
@transaction.atomic
def registrar_recogida(*, actor, id_centro: int, ids_muestras: list[int]):
    requiere_rol(actor, TRANSPORTISTA)
    orden = queries.orden_del_dia(actor, timezone.localdate())   # línea 117: SOLO la orden de HOY
    if orden is None or not orden.recorre_set.filter(id_centro_de_extraccion_id=id_centro).exists():  # línea 118
        raise RecursoNoEncontrado("El Centro no está en la Orden del día de hoy.")  # línea 119
    ...
    return [_transicionar_muestra(id_muestra=pk, estado_esperado=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR,
                                  destino=Muestra.EstadoLogistico.EN_TRANSPORTE, id_transportista=actor.pk)
            for pk in ids]  # líneas 127-129
```

Comportamiento actual:
- Busca **solo la orden de hoy** (`timezone.localdate()`, línea 117). Si el transportista tiene una orden abierta de un día anterior y consulta hoy, `queries.orden_del_dia(actor, hoy)` devuelve `None` (no hay orden de hoy), y lanza `RecursoNoEncontrado` → 404 (líneas 118-119).
- Si la orden de hoy existe y el centro está en ella, transiciona las muestras de `LISTO_PARA_RETIRAR` → `EN_TRANSPORTE` (líneas 127-129).
- Valida que las muestras pertenezcan a ese centro (líneas 123-126).

**Consecuencia:** si una muestra pasa a `LISTO_PARA_RETIRAR` en un centro que pertenece a una orden abierta de días anteriores, pero hoy el transportista no tiene orden (o tiene una orden distinta), `registrar_recogida` falla con 404 porque el centro no está en «la Orden del día de hoy». No existe mecanismo para recoger muestras de una orden abierta de días anteriores salvo que esa fecha siga siendo «hoy».

### Cadenas de relaciones para provincia del centro (no del paciente)

- `Muestra.id_turno` → FK a `Turno` (`extracciones/models.py:129`).
- `Turno.id_centro_de_extraccion` → FK a `CentroDeExtraccion` (`extracciones/models.py:69-71`).
- `CentroDeExtraccion.id_provincia` → FK a `Provincia` (`extracciones/models.py:32`).
- `generar_orden_del_dia_de_provincia` filtra por provincia del centro: línea 554 (`extracciones_queries.centros_con_muestras_por_retirar(provincia.pk)`).

## Checklist de pasos

- [x] Consulta a `analista-requerimientos`.
- [x] Migración de datos: agregar `cerrado_en` (DateTimeField, nullable) a `OrdenDelDia` y cerrar las órdenes existentes (`cerrado_en = timezone.now()`) para no bloquear el armado ni romper la restricción de una sola orden sin cerrar.
- [x] Restricción de una sola orden sin cerrar por transportista, conservando `UniqueConstraint(usuario, fecha)`.
- [x] `registrar_llegada` cierra la orden abierta e iniciada del transportista (fecha <= hoy), no solo la de hoy.
- [x] `registrar_recogida` usa la orden abierta e iniciada del transportista, no solo la orden de hoy.
- [x] Cierre/cancelación manual por el Administrativo con motivo, registrado en `CambioOrdenDelDia`.
- [x] `queries.orden_del_dia` y `services.orden_del_dia`: buscar la orden abierta del transportista con fecha <= hoy; una orden futura sigue dando 404 hasta comenzar su día.
- [x] `Recorrido.tsx`: mostrar solo la orden abierta con fecha <= hoy.
- [x] `armar_ordenes_del_proximo_dia_habil`: saltear provincias con orden sin cerrar e informarlo al Administrativo.
- [x] Ajuste de `cargar_orden_del_dia` (la demo no se toca, ver desvíos).
- [x] Mensajes de error en español para cada caso nuevo (cerrar orden ya cerrada, armar con orden abierta, registrar llegada sin orden abierta).
- [x] Tests por cada cambio.
- [x] `revisor-backend` y `revisor-calidad` en APROBADO.

## Archivos que toca

- `sistema/app/logistica/models.py` (`OrdenDelDia.cerrado_en`, restricción de una sola orden abierta por transportista, migración de datos)
- `sistema/app/logistica/services.py` (`registrar_llegada`, `registrar_recogida`, `orden_del_dia`, `armar_ordenes_del_proximo_dia_habil`, cierre manual del Administrativo)
- `sistema/app/logistica/queries.py` (`orden_del_dia`, `historial_ordenes`)
- `sistema/app/logistica/controller.py` (endpoints de cierre/cancelación manual si es necesario)
- `sistema/app/logistica/schemas.py` (exponer `cerrado_en` en `OrdenDelDiaOut`)
- `sistema/frontend/src/pages/transportista/Recorrido.tsx` (ver orden abierta)
- `sistema/frontend/src/services/logistica.ts`
- `sistema/frontend/src/types/index.ts`
- `sistema/app/demo/management/commands/cargar_demo.py` (ajuste del seed para `cerrado_en`)
- `sistema/app/logistica/management/commands/cargar_orden_del_dia.py` (ajuste del comando para `cerrado_en`)
- Pruebas: `sistema/app/logistica/tests.py`, `sistema/app/logistica/tests_ordenes.py`

## Cómo se verifica

- Tests en `logistica/tests.py` y `tests_ordenes.py`:
  - Un transportista no puede tener dos órdenes abiertas a la vez.
  - `registrar_llegada` cierra la orden abierta e iniciada (`cerrado_en` se setea).
  - Después de cerrar, el transportista no ve la orden como abierta.
  - Armado saltea provincia con orden sin cerrar e informa al Administrativo.
  - `registrar_recogida` usa la orden abierta e iniciada (no solo la de hoy).
  - Cierre/cancelación manual por el Administrativo con motivo, registrado en `CambioOrdenDelDia`.
  - Orden futura da 404 hasta comenzar su día.
  - Matriz 401/403/404/409/422.
- `makemigrations --check --dry-run`: sin cambios inesperados.
- Frontend: `npm run lint`, `npm run build`, `tsc -b`.
- Recorrido manual en Chrome (SQLite local): transporte abre orden → recoge → llega (se cierra) → intentar armar de nuevo (se saltea).

## Mensajes de error en español (casos nuevos)

| Caso | Código | Mensaje (propuesto) | Archivo |
|---|---|---|---|
| Cerrar una orden ya cerrada | 409 | «La orden ya está cerrada.» | `services.py` (cierre manual) |
| Armar con orden abierta para ese transportista | 200, informado por Provincia | «El transportista ya tiene una orden sin cerrar.» | `services.py` (`armar_ordenes_del_proximo_dia_habil`) |
| Registrar llegada sin orden abierta | 404 | «No tiene una orden abierta para registrar la llegada.» | `services.py` (`registrar_llegada`) |
| Cierre/cancelación manual con muestras EN_TRANSPORTE | 409 | «La orden tiene muestras en transporte; no se puede cerrar o cancelar hasta que se registre la llegada.» | `services.py` (cierre manual) |
| Cierre manual por quien no es Administrativo | 403 | Rol no permitido: solo el Administrativo cierra o cancela órdenes | `services.py` (cierre manual) |

## Notas

- `CambioOrdenDelDia` (`models.py:34-47`) ya existe y guarda `antes`/`despues` con motivo; se reusa para el cierre/cancelación manual del Administrativo.
- `registrar_recogida` requiere centro en la orden abierta e iniciada del transportista. Si la orden abierta es de días anteriores y hoy el transportista no tiene orden de hoy, las nuevas muestras `LISTO_PARA_RETIRAR` no son recogibles hasta que se use la orden abierta (cambio propuesto en `registrar_recogida`).
- `historial_ordenes` (`queries.py:23-39`) sigue contando por fecha de recogida; no se modifica.
- D-49/O34: la orden iniciada es fija (`services.py:682-683`); se conserva. No hay ediciones en medio del recorrido.
- `orden_por_cercania` y `optimizacion_simulada` conservan su significado actual.
- La migración de datos cierra **TODAS** las órdenes existentes (`cerrado_en = timezone.now()`), incluidas las de fecha futura ya armadas (habrá que rearmarlas tras la migración). Alternativa: cerrar solo las de fecha `< hoy` (las órdenes futuras quedan abiertas y el transportista las verá al comenzar su día).
- Compatibilidad con la restricción de una sola orden sin cerrar: si se cierran todas, no hay orden abierta y el armado puede proceder sin conflictos. Si se cierran solo las de fecha `< hoy`, una orden futura ya armada quedaría abierta y bloquearía el armado de su provincia hasta que el transportista registre la llegada o el Administrativo la cierre manualmente. Se recomienda cerrar todas para evitar bloqueos inesperados.

## Cierre de seguimiento

- [ ] WBS compartido sincronizado (pendiente de autorización).
- [x] Documentación actualizada con evidencia: `logistica` y `metricas` 206 OK sin salteos en PostgreSQL desechable; suite completa en SQLite 1403 OK (18 salteos); frontend typecheck, build, lint y `npm test` 12/12. Sin recorrido manual en el navegador.

## Decisión registrada

D-53, P-79 y P-78 están en `sistema/DECISIONES.md`.
