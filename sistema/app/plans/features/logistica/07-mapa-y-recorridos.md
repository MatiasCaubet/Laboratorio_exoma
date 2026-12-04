# Plan — Mapa y Optimización de Recorridos

**Fase:** posterior a la revisión de Logística · **WBS:** mejora deseable P-11 · **Feature:** 07

**Objetivo:** evaluar e implementar una visualización Leaflet de paradas y su orden, sin GPS, métricas ni geometría vial inventadas, después de definir la fuente de coordenadas y la identidad local de cada parada.

**Análisis:** mapa/optimización son Deseables (P-11), no requisitos firmes. O34, ESC-19 y GenLab §12: origen y destino se fijan antes de optimizar; solo se ordenan las paradas intermedias y, una vez fijada la Orden del día, el Transportista no altera ese orden. **Instrucción del profesor comunicada por el usuario el 2026-12-02:** permitió elegir Street View o Leaflet. Es una decisión del proyecto, no del PO. Se eligió **Leaflet** como criterio técnico por coherencia con OSRM/OpenStreetMap, ausencia de API key de Google y facilidad para dibujar puntos/secuencia. P-26/P-27 siguen abiertos.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** **APROBADO**. `revisor-backend` y `revisor-calidad` APROBADOS en iteración 2; además se verificó el camino HTTP real del adaptador con `simulado=False`, sin cambios de código. WBS y P-11/P-26/P-27 permanecen abiertos.

## Evidencia de partida
- `Coordenada(lat, lon)` y validación de extremos/multiset en `integraciones/recorridos/protocolo.py`.
- HTTP `POST` a `INTEGRACION_RECORRIDOS_URL`; URL documentada `https://optimizacionapi.vercel.app/api/optimizacion`.
- Modo por defecto `stub`, que conserva el orden sin optimizar. No hay clave ni URL configuradas por defecto en el registro.
- `CentroDeExtraccion.ubicacion` es texto, sin lat/lon. No hay componente ni dependencia de mapa en `package.json`.

## Alcance implementado
- Las coordenadas se agregan como par opcional `lat`/`lon`, con rangos técnicos ya existentes. No se parsea `ubicacion`, no se geocodifica y no se asigna mantenimiento a ningún rol: **P-27 sigue abierto**.
- El comando recibe explícitamente `--optimizar`, coordenadas de origen y destino, y Centros intermedios. Si falta cualquier dato o la integración falla, no crea ni modifica una Orden. No hay fallback silencioso al stub ni optimización parcial.
- La respuesta del proveedor se vincula por cola de ocurrencias locales por coordenada: dos Centros distintos con el mismo punto conservan multiplicidad e identidad. `OrdenDelDia.optimizacion_simulada` distingue no aplicada (`null`), stub (`true`) o respuesta HTTP (`false`).
- El contrato del mapa agrega `id_recorre`, `lat`, `lon` y `optimizacion_simulada`; la UI conserva todas las paradas aunque no tengan coordenadas. No se agregan extremos ficticios a la visualización.
- P-11/P-26/P-27, autenticación del módulo, quién mantiene Centros y el armado productivo de la Orden permanecen visibles. No se implementa E13→E14 ni asociación con FedEx.
- `revisor-calidad`, iteración 1: se corrigen tres inconsistencias documentales sin cambiar comportamiento: se acota la frase histórica de comandos, se actualiza el docstring de coordenadas y se separa esta implementación de la evidencia de partida.

## Reglas de la futura visualización
- Fijar origen y destino antes de optimizar; ordenar únicamente las paradas intermedias y, una vez fijada la Orden del día, impedir que el Transportista altere ese orden.
- Representar puntos y secuencia con Leaflet, sin afirmar que la línea sigue calles ni agregar distancia, duración, ETA o posición actual.
- Mantener asociación `parada ↔ coordenada`, incluidos duplicados; no emparejar solo por coordenada cuando haya puntos iguales.
- No inventar geocodificación ni asociación automática con FedEx.

## Checklist de pasos
- [x] Definir la fuente y el modelo de coordenadas de Centros (P-27), sin ocultar ese pendiente.
- [x] Definir contrato de optimización y salida para UI, incluyendo `simulado` y errores del proveedor.
- [x] Conectar el servicio de negocio solo después de validar coordenadas y preservar extremos/identidad.
- [x] Agregar componente Leaflet con marcadores y secuencia, estados cargando/error/vacío/datos y atribución OSM.
- [x] Probar respuesta inconsistente, coordenadas inválidas, duplicados y servicio externo caído.
- [x] Ejecutar typecheck, lint, build, revisión técnica y compuerta de calidad.

## Evidencia de aceptación (2026-12-03)
- Migraciones `extracciones/0004` y `logistica/0005`: par `lat/lon` opcional con constraint y `OrdenDelDia.optimizacion_simulada`. Aplicadas solo a SQLite temporal de aceptación, nunca al PostgreSQL compartido.
- Seis pruebas nuevas de negocio/comando: extremos, duplicados por ocurrencia, datos incompletos/NaN/infinito, constraint, optimización antes de persistir, GET sin reoptimización, stub y fallo sin crear Orden. Las 17 pruebas focalizadas de recorridos/Orden/API y las 3 regresiones de contratos pasan.
- Suite completa: **520 tests OK, 14 skips** explícitos. `makemigrations --check --dry-run`: **No changes detected**.
- `npm.cmd run typecheck` y `lint`: OK. `npm.cmd run build`: OK, 135 módulos con Leaflet. `npm.cmd audit --omit=dev`: **0 vulnerabilidades**.
- Recorrido manual en Chrome con SQLite: dos marcadores distintos en una misma coordenada y una tercera parada sin coordenadas conservada en la lista; una línea de secuencia, atribución Leaflet/OpenStreetMap y cero botones de optimización/reorden.
- Orden creada con `--optimizar` y stub: tres marcadores, marca «Optimización previa simulada» y **cero solicitudes de optimización al recargar**. Caso sin coordenadas: estado vacío con lista y P-27, sin mapa inventado.
- Semillas, SQLite y servidores temporales eliminados. La aceptación funcional anterior usó stub/mocks, sin GPS, distancia, duración, ETA, geometría vial o integración con FedEx.
- **Prueba de humo real del adaptador (2026-12-04):** `ClienteHttpRecorridos.optimizar` ejecutó un `POST` a `https://optimizacionapi.vercel.app/api/optimizacion` con las cinco coordenadas públicas del ejemplo GenLab. Resultado **OK**, `simulado=False`, origen y destino conservados, y salida reordenada: Bahía Blanca → Tandil → Mar del Plata → Buenos Aires/AMBA → La Plata. No se creó una Orden, no se modificó la base ni `.env`; el script temporal fue eliminado.

## Archivos que toca
- `extracciones/models.py` y migración `0004_centrodeextraccion_lat_centrodeextraccion_lon_and_more.py` (par opcional ya definido como CT; P-27 sigue abierto); `logistica/migrations/0005_ordendeldia_optimizacion_simulada.py`.
- `integraciones/recorridos/`, `logistica/services.py`, `schemas.py`, `controller.py` y tests.
- `frontend/src/pages/transportista/Recorrido.tsx`, `services/logistica.ts`, `types/index.ts` y `package.json`.

## Cómo se verifica
- Tests de adaptador y negocio con MockTransport, extremos, duplicados y errores.
- Verificación manual de marcadores/secuencia en `Recorrido.tsx`, sin presentarla como ruta vial.
- Revisión `revisor-backend` y `revisor-calidad`.

## Cierre de seguimiento
- [x] `revisor-backend` APROBADO (iteración 2); correcciones documentales de `revisor-calidad` iteración 1 verificadas.
- [x] `revisor-calidad` APROBADO (iteración 2), sin hallazgos bloqueantes.
- [ ] Decisión de coordenadas y contrato documentados; evidencia enlazada en WBS o impedimento registrado (pendiente; no se marca como sincronizado).
