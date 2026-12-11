# Plan — Alta y edición de Centros de extracción (D-45)

**Fase:** 09 (extracciones), con impacto en 10 (Orden del día).

**Objetivo:** que los Centros de extracción se carguen desde el sistema. Hoy no hay pantalla, endpoint, admin ni comando para hacerlo, y ninguna API externa los provee: la de Recorridos solo reordena coordenadas (GenLab §12.4).

Decisión del usuario del 2026-12-08: el Administrativo los mantiene desde una pantalla, con un comando de carga para preparar la demo. Es un criterio provisorio sobre P-27, que sigue abierto.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08.
- **S10:** laboratorio tercerizado, sin usuarios en el core, distribuido en el país. El LEL no define atributos (ni nombre, ni dirección, ni responsable).
- **O34:** el Centro pertenece a una provincia, porque la Orden del día recorre Centros de la provincia del Transportista.
- Ninguna fuente impide ni respalda que el Administrativo los mantenga.
- **No inferir:** responsable, contacto, horarios propios ni capacidad.

**Skills aplicadas:** `django-ninja-api`, `ninja-react-contract`, `api-error-handling`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** aprobado (revisor-backend iteración 3, revisor-calidad iteración 2, 2026-12-08). WBS compartido sincronizado el 2026-12-08.

## Diseño
### Modelo y presentación
- `CentroDeExtraccion.nombre` (migración `extracciones/0006`): los existentes toman su `ubicacion`. Es un criterio técnico para distinguirlos en las pantallas.
- `etiqueta` muestra «nombre - dirección». La usan el Turno, el PDF, la Orden del día, el historial del Transportista y las Muestras.
- No hay borrado: la relación es PROTECT y los Turnos referencian el Centro. Desde D-48 (2026-12-09) hay desactivación y reactivación: ver `plan-baja-centros.md`.

### Servicios (`extracciones/services.py`, rol Administrativo)
- `crear_centro` y `editar_centro`:
  - nombre y dirección obligatorios;
  - el par lat/lon va completo o vacío y dentro de rango;
  - la Provincia tiene que existir (si no, 422);
  - nombre único por Provincia, sin distinguir mayúsculas (si no, 409).
- La edición no cambia los Turnos ya reservados.

### Endpoints
| Método y ruta | Respuesta |
|---|---|
| GET `/api/extracciones/admin/centros` | paginado |
| POST `/api/extracciones/admin/centros` | 201 |
| PUT `/api/extracciones/admin/centros/{id}` | — |
| GET `/api/extracciones/admin/provincias` | reutiliza `ProvinciaOut` de usuarios |

`CentroOut` suma `nombre` e `id_provincia`.

### Comando `cargar_centros <archivo.json>`
- Todo o nada.
- Idempotente: un Centro con el mismo nombre en la misma Provincia no se toca.
- Rechaza la plantilla `extracciones/datos/centros.plantilla.json`, que solo tiene marcadores.

### Frontend
- `pages/admin/Centros.tsx` («Centros de extracción» en el menú del Administrativo): tabla y un diálogo de alta y edición.
- `components/extracciones/MapaElegirPunto.tsx`: el punto se elige con un clic en el mapa y se puede quitar. No hay geocodificación.
- El Turno del Paciente y su mapa muestran el nombre.

## Checklist
- [x] Consulta a `analista-requerimientos`.
- [x] Modelo, migración, servicios, endpoints, comando y contrato TypeScript (`CentroOut` y `CentroIn` en el test de contratos).
- [x] Checklist de endpoint: rol, 401/403/404/409/422 con tests y validación en el servicio.
- [x] Frontend, `tsc`, lint y build.
- [x] `revisor-backend` APROBADO (iteración 3; la 1 fue NO APROBADO por una carrera entre «Datos recibidos» y «Muestra inutilizable», corregida).
- [x] `revisor-calidad` APROBADO (iteración 2; la 1 pidió distinguir la causa del remuestreo para el Paciente y usar la etiqueta N-01 en Envíos).

## Cómo se verifica
`extracciones/tests_centros.py` cubre:
- alta, listado y edición, y que el Paciente vea el nombre;
- las validaciones (422) y el nombre repetido (409);
- los permisos (401/403/404);
- el comando: idempotencia, todo o nada, rechazo de la plantilla y coordenadas incompletas.

## Notas
- P-27 sigue abierto: quién mantiene los Centros en la operación real y con qué dirección.
- Feriados provinciales por Centro: P-63. Hoy solo bloquean los feriados nacionales.
- Cambiar la Provincia de un Centro cambia qué Transportista lo recorre desde la próxima Orden del día. Una Orden ya generada no se modifica (queda fija, ESC-19), y las Muestras que esperan retiro pasan a la provincia nueva. Se acepta así mientras P-27 siga abierto.
- El punto del mapa solo se marca con el mouse. Como es opcional, el Centro se puede guardar sin punto y el teclado alcanza para completar el resto del formulario.
