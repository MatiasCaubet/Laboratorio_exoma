# Plan — Feature calendario oficial de feriados y mapa de Centros

**Fase:** 09 (extracciones), con impacto en la 10 (Orden del día) y en el almacén del tablero (D-41).

**Objetivo:** cerrar dos pendientes de la fase 09.
1. La fuente de feriados era `DJANGO_FERIADOS`, una lista que se carga a mano y no es oficial. Pasa a ser el calendario oficial de argentina.gob.ar (O30, V07 paso 3, ESC-15, ESC-19, O34).
2. El mapa de Centros de extracción del Turno del Paciente (V07 paso 1, ESC-15 episodio 1, Firme) había quedado diferido.

Instrucción del usuario del 2026-12-07.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-07.
- Mapa:
  - Es Firme por V07 y ESC-15. ESC-61 lo extiende al Tutor, que sigue pendiente en P-29.
  - Las fuentes no piden filtros por provincia o localidad, geolocalización, distancias ni rutas.
  - P-27 sigue abierto: las coordenadas son el criterio técnico de la fase 10.
  - La zona 18 del Análisis («Mapa», Deseable) parece referirse al seguimiento logístico; se señala y no se resuelve.
- Feriados:
  - Ninguna fuente define qué cuenta como «feriado». La clasificación es aclaración del proyecto y se registra como **D-42**.
  - Los feriados provinciales y los turnos ya reservados quedan como pendiente **P-63**.

**Decisiones del usuario (2026-12-07):**
- Bloquean los tipos inamovible, trasladable y turístico. No bloquean no_laborable ni especial.
- Sin datos del año, se permite reservar y queda registrado en el log. Si el sitio no responde, se usa la última copia.
- La Orden del día consulta la fuente sola; `--feriado` pasa a ser opcional.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (servicio, endpoint y schema), `exoma-ux-ui`, `react-feature-ui` y `ninja-react-contract`.

**Estado:** aprobado (revisor-backend iteración 2, revisor-calidad iteración 1, 2026-12-07).

## Diseño

### Integración `feriados` (`integraciones/feriados/`)
- El cliente HTTP descarga `holidays-<año>-es.json`.
  - Un 404 significa que el año no está publicado.
  - 5xx, red caída o formato inválido dan `IntegracionNoDisponible`.
- El stub no inventa feriados.
- El modo por defecto es http, con la URL pública.

### Copia local y regla de bloqueo
- `extracciones.CalendarioFeriados` (migración `0005`) guarda la copia por año.
- `extracciones/calendario.py` define la regla:
  - qué tipos bloquean;
  - vigencia de 24 h y espera de 1 h tras una falla;
  - `DJANGO_FERIADOS` se suma a los feriados oficiales;
  - con `consultar=False` usa solo la copia, sin red, para usarlo dentro de transacciones.

### Reserva y otros consumidores
- `reservar_turno` prepara la copia del año antes de abrir la transacción. Adentro, `_persistir_turno` lee solo la copia local.
- La disponibilidad devuelve una lista vacía en feriado, igual que antes.
- `cargar_orden_del_dia`: sin `--feriado`, consulta el calendario.
- ETL del almacén: prepara los años anterior, actual y siguiente fuera de la transacción y después usa la copia.

### Endpoint de feriados
- `GET /api/extracciones/feriados?desde&hasta`, solo para el Paciente.
- Devuelve `[{fecha, nombre}]`.
- Devuelve 422 si el rango está invertido o supera 400 días.

### Centros con coordenadas
- `CentroOut` suma `lat` y `lon`, que pueden ser nulos.
- En TypeScript se quitó `activo` de `CentroExtraccion`: el backend nunca lo envió y nadie lo usaba.

### Frontend del Turno del Paciente
- `components/extracciones/MapaCentros.tsx` usa Leaflet con OSM.
  - Solo muestra los Centros que tienen coordenadas.
  - Tocar un marcador elige ese Centro.
  - La lista sigue siendo la alternativa accesible.
- `pages/paciente/Turno.tsx`:
  - el calendario deshabilita los feriados del año siguiente;
  - el primer día que se propone es hábil y no feriado;
  - si el día elegido es feriado, se muestra un error con su nombre.
- Si falla la consulta de feriados, la pantalla sigue funcionando: el servidor igual rechaza la reserva.

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-12-07).
- [x] D-42 y P-63 en `DECISIONES.md` v1.30 (renumerada al integrar `development`). Actualizados CONTEXTO v1.14, `app/AGENTS.md`, `docs/guias/integraciones.md` §11, `.env.example` y la fase 09.
- [x] Integración, modelo y migración, calendario, servicio, endpoint, comando y ETL.
- [x] Checklist del endpoint nuevo, `GET /feriados`: rol Paciente con `requiere_rol`; 401, 403 y 422 con tests; sin datos de terceros; schema tipado; contrato TypeScript sincronizado.
- [x] Frontend: mapa y calendario.
- [x] Tests, build, lint y recorrido en Chrome.
- [x] `revisor-backend` APROBADO (iteración 2).
- [x] `revisor-calidad` APROBADO (iteración 1).

## Archivos que toca
- **Backend:**
  - `integraciones/feriados/{protocolo,stub,cliente_http}.py`, `integraciones/__init__.py` y `config/test_settings.py`;
  - `extracciones/{models,calendario,services,controller,schemas}.py`, `extracciones/migrations/0005_calendario_feriados.py` y `extracciones/management/commands/actualizar_feriados.py`;
  - `logistica/management/commands/cargar_orden_del_dia.py` y `almacen/etl.py`.
- **Tests:** `extracciones/test_feriados.py` (nuevo), `logistica/tests.py` e `integraciones/tests.py`.
- **Frontend:** `src/types/index.ts`, `src/services/extracciones.ts`, `src/components/extracciones/MapaCentros.tsx` y `src/pages/paciente/Turno.tsx`.
- **Documentación:**
  - en `sistema/`: `DECISIONES.md` y `CONTEXTO_DOMINIO.md`;
  - en `sistema/app/`: `AGENTS.md`, `docs/guias/integraciones.md`, `.env.example`, `config/settings.py` y `plans/fases/09-extracciones.md`.

## Cómo se verifica
- Tests: la suite completa da 1091 OK (16 omitidos), sin migraciones pendientes (iteración 2, tras `revisor-backend`). `extracciones/test_feriados.py` cubre:
  - el parser;
  - el cliente con `MockTransport` (200, 404, 5xx y formato inválido);
  - los tipos que bloquean;
  - la vigencia de la copia y el sitio caído;
  - el año sin datos, que se permite y deja un aviso en el log;
  - el 404 que no borra la copia;
  - `DJANGO_FERIADOS`;
  - el comando;
  - la reserva y la disponibilidad en feriado;
  - el endpoint con 200, 401, 403 y 422;
  - las coordenadas de los Centros.

  `logistica/tests.py::test_d42_*` cubre la Orden del día sin declarar `--feriado`.
- Prueba real con la base local de Docker:
  - `actualizar_feriados --anio 2026 --anio 2027` descargó 34 fechas de 2026, de las que 20 bloquean, e informó que 2027 todavía no está publicado;
  - `es_feriado`: 7/12 (turístico) y 8/12 dan sí; 11/11 (especial) y 20/3 (no laborable) dan no.
- Chrome, como Paciente:
  - el mapa muestra los 9 Centros y tocar uno elige el Centro;
  - el calendario deshabilita el 7, el 8 y el 25 de diciembre;
  - el día propuesto es el 9/12;
  - sin errores en la consola.
- Frontend: `tsc`, `npm run lint` y `npm run build` OK.

## Correcciones de la revisión (iteración 1 de `revisor-backend`)
- F1: la reserva verifica el rol y que el turno sea futuro antes de consultar el sitio. Un pedido de usuario solo descarga el año actual y el siguiente; los demás años usan la copia local.
- F2: un formato inesperado (`mainEntity` que no es un objeto, ítems ilegibles o ninguna fecha reconocible) da `IntegracionNoDisponible` y conserva la copia anterior.
- F3: el ETL prepara todos los años del período del tablero (730 días atrás y 180 días adelante) fuera de la transacción y lee los feriados una sola vez para todo el rango.
- Observaciones:
  - un resultado simulado no pisa una copia real;
  - el comando distingue «año no publicado» de «sitio sin respuesta»;
  - el aviso «sin calendario» se registra una vez por año y copia;
  - la fase 09 quedó actualizada.

  Tests nuevos: sin llamadas dentro de una transacción, reintento después de la espera, otro rol o turno pasado sin consulta, año fuera de la ventana, formatos cambiados y ETL.

## Notas
- La migración `extracciones/0005` se aplicó solo en la base local. Para la base compartida hay que avisar al equipo antes de correr `migrate`.
- `cargar_demo_metricas` consulta el calendario sin transacción propia. No se cambió.
- Los turnos ya reservados en una fecha que después se publica como feriado no se reprograman (P-63).

## Cierre de seguimiento
- [x] WBS t-3-7 actualizado con la evidencia el 2026-12-08 (sin cambiar responsables ni plazos; la línea vieja de t-3-7-4 quedó como histórica).
