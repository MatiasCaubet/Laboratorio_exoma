# Plan — Feature Orden del día por cercanía

**Fase:** 10 (logística)

**Objetivo:** que el recorrido del Transportista sea coherente. Instrucción del usuario del 2026-12-09: «veo que hace 3 paradas pero figuran 4 en el mapa y el gráfico de recorrido además está raro».

**Causa:**
- La Orden armada por el sistema incluía todos los Centros de la Provincia, en orden alfabético.
- Por eso entraba Mar del Plata sin muestras para retirar, y el trazado zigzagueaba: La Plata → Mar del Plata → Quilmes.
- El servicio de recorridos en modo simulación devuelve el mismo orden que recibe.

**Decisión del usuario (2026-12-09), criterio provisorio de P-26:**
- La Orden incluye solo los Centros con Muestras Listo para retirar.
- Las paradas se ordenan por cercanía desde el laboratorio central de La Plata.

**Análisis:** O34 (recorrido diario con los Centros de su Provincia; orden fijo una vez establecido) y ESC-19. El dominio no define qué Centros entran ni el orden: P-26 y P-11 siguen abiertos. Es una decisión del proyecto, no del PO, y no cambia reglas firmes.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `.claude/skills/exoma-ux-ui/`.

**Estado:** aprobado (revisor-backend iteración 2, revisor-calidad iteración 2, 2026-12-09).

## Diseño
- **`extracciones.queries.centros_con_muestras_por_retirar(id_provincia)`:** Centros con Muestras Listo para retirar, activos o desactivados (D-48).
- **`logistica/recorrido.py`:**
  - `distancia_km`: haversine.
  - `ordenar_por_cercania`: vecino más cercano desde `settings.LABORATORIO_CENTRAL`. Los Centros sin punto van al final, por nombre.
- **`generar_orden_del_dia_de_provincia` (botón de la demo):** usa los dos anteriores y marca `OrdenDelDia.orden_por_cercania=True` (migración `logistica/0006`). `optimizacion_simulada` queda en null, porque no se llama al servicio de recorridos, y conserva su significado. Si no hay Muestras, devuelve 409 «No hay muestras listas para retirar en la provincia.».
- **Seed (`Escenarios.ordenes_del_dia`):** mismo criterio. Solo arma Orden donde hay Muestras para retirar (hoy, Buenos Aires con 3 paradas).
- **Comando `cargar_orden_del_dia`:** sin cambios. Usa orden explícito y `--optimizar`.
- **API:** `OrdenDelDiaOut` suma `orden_por_cercania`, `laboratorio_lat` y `laboratorio_lon`.
- **Frontend (`MapaRecorrido`):** solo con el orden por cercanía, marcador «LAB» y trazado laboratorio → paradas → laboratorio, con el rótulo «Orden estimado por cercanía al laboratorio». Una Orden del comando conserva sus rótulos anteriores.

## Continuación
Desde D-49 (2026-12-09) el armado se hace para el próximo día hábil y el Administrativo puede revisar y ajustar la Orden con motivo registrado: ver `plan-revision-ordenes-del-dia.md`. El botón de simulación por Provincia y fecha se quitó.

## Qué no hace
- No reordena una Orden ya emitida (O34).
- No suma a una Orden fija las Muestras avisadas después.
- No calcula caminos por calles, distancias ni tiempos.
- No usa el servicio de recorridos de la cátedra.

## Checklist
- [x] Backend, seed, contrato TypeScript y mapa.
- [x] Tests: `logistica/tests_recorrido.py`, `demo/tests.py` (Orden del seed) y `simulaciones/tests.py` (botón con Muestra lista).
- [x] DECISIONES (P-26) v1.36, `app/AGENTS.md` v1.40 y guía de la demo.
- [x] `revisor-backend` (APROBADO en la iteración 2; la 1 marcó el doble significado de `optimizacion_simulada`, corregido).
- [x] `revisor-calidad` (APROBADO en la iteración 2).
- [x] WBS compartido sincronizado (t-3-8-2, 2026-12-09).

## Cómo se verifica
- **Tests:**
  - orden por cercanía: La Plata Centro → City Bell → Quilmes → Mar del Plata;
  - los Centros sin punto van al final;
  - el botón arma la Orden solo con los Centros con Muestras, por cercanía y con `orden_por_cercania` (sin tocar `optimizacion_simulada`);
  - una Orden del comando con `--optimizar` en stub no queda marcada como orden por cercanía;
  - sin Muestras, 409;
  - el seed deja una sola Orden, la de Buenos Aires, con 3 paradas y La Plata Centro primero.
- Suite completa, build y lint del frontend, y contrato OpenAPI ↔ TypeScript.
