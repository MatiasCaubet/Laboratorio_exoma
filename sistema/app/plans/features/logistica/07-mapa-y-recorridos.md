# Plan — Mapa y Optimización de Recorridos

**Fase:** posterior a la revisión de Logística · **WBS:** mejora deseable P-11 · **Feature:** 07

**Objetivo:** evaluar e implementar una visualización Leaflet de paradas y su orden, sin GPS, métricas ni geometría vial inventadas, después de definir la fuente de coordenadas y la identidad local de cada parada.

**Análisis:** mapa/optimización son Deseables (P-11), no requisitos firmes. O34, ESC-19 y GenLab §12: origen y destino se fijan antes de optimizar; solo se ordenan las paradas intermedias y, una vez fijada la Orden del día, el Transportista no altera ese orden. **Instrucción del profesor comunicada por el usuario el 2026-12-02:** permitió elegir Street View o Leaflet. Es una decisión del proyecto, no del PO. Se eligió **Leaflet** como criterio técnico por coherencia con OSRM/OpenStreetMap, ausencia de API key de Google y facilidad para dibujar puntos/secuencia. P-26/P-27 siguen abiertos.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** pendiente. Solo existe el adaptador `recorridos`, sin negocio, coordenadas en Centros ni frontend de mapa.

## Evidencia actual
- `Coordenada(lat, lon)` y validación de extremos/multiset en `integraciones/recorridos/protocolo.py`.
- HTTP `POST` a `INTEGRACION_RECORRIDOS_URL`; URL documentada `https://optimizacionapi.vercel.app/api/optimizacion`.
- Modo por defecto `stub`, que conserva el orden sin optimizar. No hay clave ni URL configuradas por defecto en el registro.
- `CentroDeExtraccion.ubicacion` es texto, sin lat/lon. No hay componente ni dependencia de mapa en `package.json`.

## Reglas de la futura visualización
- Fijar origen y destino antes de optimizar; ordenar únicamente las paradas intermedias y, una vez fijada la Orden del día, impedir que el Transportista altere ese orden.
- Representar puntos y secuencia con Leaflet, sin afirmar que la línea sigue calles ni agregar distancia, duración, ETA o posición actual.
- Mantener asociación `parada ↔ coordenada`, incluidos duplicados; no emparejar solo por coordenada cuando haya puntos iguales.
- No inventar geocodificación ni asociación automática con FedEx.

## Checklist de pasos
- [ ] Definir la fuente y el modelo de coordenadas de Centros (P-27), sin ocultar ese pendiente.
- [ ] Definir contrato de optimización y salida para UI, incluyendo `simulado` y errores del proveedor.
- [ ] Conectar el servicio de negocio solo después de validar coordenadas y preservar extremos/identidad.
- [ ] Agregar componente Leaflet con marcadores y secuencia, estados cargando/error/vacío/datos y atribución OSM.
- [ ] Probar respuesta inconsistente, coordenadas inválidas, duplicados y servicio externo caído.
- [ ] Ejecutar typecheck, lint, build, revisión técnica y compuerta de calidad.

## Archivos que toca
- `extracciones/models.py` y migraciones si el equipo define coordenadas.
- `integraciones/recorridos/`, `logistica/services.py`, `schemas.py`, `controller.py` y tests.
- `frontend/src/pages/transportista/Recorrido.tsx`, `services/logistica.ts`, `types/index.ts` y `package.json`.

## Cómo se verifica
- Tests de adaptador y negocio con MockTransport, extremos, duplicados y errores.
- Verificación manual de marcadores/secuencia en `Recorrido.tsx`, sin presentarla como ruta vial.
- Revisión `revisor-backend` y `revisor-calidad`.

## Cierre de seguimiento
- [ ] Decisión de coordenadas y contrato documentados; evidencia enlazada en WBS o impedimento registrado.
