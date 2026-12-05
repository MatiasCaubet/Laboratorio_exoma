# Plan — Solicitud de obra social, reclamo con PDF y desistimiento (Feature 7)

**Fase:** 08

**Objetivo:** Implementar el ciclo de solicitud de cobertura de obra social creado por el Paciente, el reclamo con PDF ante un rechazo y el desistimiento de la solicitud, sin agregar estados nuevos al Estudio. El seguimiento de la solicitud vive en su propia tabla (`Solicitud`), referenciando al Estudio mediante `referencia_externa = id_estudio`.

**Análisis:** Decisiones del PO (criterio: opción más lógica) registradas en `DECISIONES.md`:
- **D-31:** el Paciente crea la solicitud (POST /solicitudes, `referencia_externa` = id del Estudio) enviando obra social + número de afiliado. Se guardan su id y las URLs de simulación (autorizar/rechazar). El PDF NO es parte de la solicitud inicial, solo del reclamo. Cierra P-32.
- **D-33:** el Paciente puede desistir de la solicitud, lo que la cierra del lado del sistema y habilita el pago. La API no tiene "cancelar", por eso el cierre es solo local.
- **D-34:** tras un rechazo sin reclamo, se habilita pagar o volver a reclamar.
- **D-20:** tras un rechazo, el Paciente puede reclamar cargando un PDF (hasta 5 MB) vía POST /solicitudes/{id}/reclamo (multipart), pasando la solicitud a `en_reclamo`; el Administrativo lo presenta a la obra social después (POST /solicitudes/{id}/reclamo/presentar). El reclamo puede repetirse, de a uno. Cierra P-25.
- **D-25:** el Administrativo registra la decisión con Autorizar y Rechazar (URLs de simulación). El rechazo lleva motivo.

Consulta a `analista-requerimientos` resuelta para el alcance de solicitud/reclamo/desistimiento.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`, `exoma-ux-ui`

**Estado:** pendiente

---

## Decisiones que implementa

| ID | Qué implementa |
|----|----------------|
| D-20 | Reclamo con PDF (hasta 5 MB): el Paciente lo carga vía POST /solicitudes/{id}/reclamo (multipart) y la solicitud pasa a `en_reclamo`; el Administrativo lo presenta vía POST /solicitudes/{id}/reclamo/presentar; repetición de a uno. |
| D-25 | Decisión Autorizar/Rechazar por Administrativo usando URLs de simulación; rechazo con motivo. |
| D-31 | Creación de solicitud por Paciente (obra social + número de afiliado); referencia_externa = id Estudio; se guardan id y URLs de simulación; PDF solo del reclamo. |
| D-33 | Desistimiento del Paciente cierra la solicitud localmente y habilita el pago. |
| D-34 | Tras rechazo sin reclamo: se habilita pagar o volver a reclamar. |

---

## Dependencias con otras features

| Feature | Tipo de dependencia |
|---------|---------------------|
| Feature 1 (`01-presupuestos-obras-sociales`) | Requiere que exista un Estudio con presupuesto emitido y obra social en el catálogo. El endpoint `POST /solicitudes` necesita `id_estudio` válido. |
| Feature 8 (`08-validaciones-habilitacion-economica`) | La Feature 8 valida el bloqueo de pagos mientras haya solicitud pendiente o reclamo en curso (D-32). |

---

## Problema detectado en el código real (NO se modifica)

El modelo `Autorizacion` (`gestion_economica/models.py` línea 98) **no tiene** campo `id_obra_social` ni `numero_afiliado` ni `motivo_de_rechazo`. El servicio `listar_autorizaciones` (`services.py` línea 229) devuelve siempre `id_obra_social: None`. Para saber qué obra social y número de afiliado se solicitaron, hay que consultar la nueva tabla `Solicitud` (o unirse con `RegistroFinanciero`, que sí tiene `obra_social` FK). Este es un problema de trazabilidad que se documenta aquí y no se corrige en esta tarea (solo documentación).

---

## Alcance backend

### Modelos (migración 0008 en su propio commit; migración 0011 en el commit 7b)
- **Nuevo modelo `Solicitud`** (tabla propia; varias solicitudes por Estudio, a lo sumo una `pendiente` o `en_reclamo`, sin estados nuevos en Estudio):
  - `id` PK
  - `referencia_externa` = `id_estudio` (FK a `estudios.Estudio`)
  - `id_solicitud_externa`: id de la solicitud en la API externa de obras sociales (guardado tras crear la solicitud en el módulo)
  - `id_obra_social` (FK a `gestion_economica.ObraSocial`)
  - `numero_afiliado` (CharField)
  - `estado`: `pendiente` / `autorizada` / `rechazada` / `desistida` / `en_reclamo`
  - `urls_simulacion`: JSONField o dos campos (`url_autorizar`, `url_rechazar`)
  - `porcentaje_cobertura`: porcentaje devuelto por el módulo al autorizar (D-25, D-26)
  - `motivo_rechazo`: motivo del rechazo (D-25)
  - `archivo_demanda`: `FileField` privado (`upload_to='solicitudes/demandas/'`), PDF cargado por el Paciente (commit 7b)
  - `demanda_presentada_en`: `DateTimeField(null=True, blank=True)`; fecha en que el Administrativo presentó la demanda (commit 7d)
  - `fecha_creacion`, `fecha_actualizacion` (Auditable)
  - Restricción: una sola solicitud `pendiente` o `en_reclamo` por Estudio (para bloqueo de pagos D-32, implementado en Feature 8).

### Servicios (`gestion_economica/services.py`)
- `crear_solicitud(actor, id_estudio, id_obra_social, numero_afiliado) -> Solicitud`: PACIENTE, `id_obra_social` es el id del catálogo externo del módulo de obras sociales (str, p. ej. "sim-os-001"), resuelto a la fila local `ObraSocial` mediante `obtener_o_crear_obra_social_local`. Valida pertenencia del estudio, unicidad de solicitud pendiente/en_reclamo, crea fila `Solicitud` con estado `pendiente`, guarda URLs de simulación.
- `desistir_solicitud(actor, id_solicitud) -> None`: PACIENTE, valida pertenencia, cambia estado localmente a `desistida` (sin endpoint externo de cancelar).
- `autorizar_solicitud(actor, id_solicitud) -> Solicitud`: ADMINISTRATIVO, valida que la solicitud esté `pendiente`, invoca URL de simulación de autorizar vía adaptador de obras sociales, guarda el porcentaje de cobertura que devuelve la API, pasa la Solicitud a `autorizada`. Delega en `_registrar_decision_autorizacion_interno` para escribir `Autorizacion`, `RegistroFinanciero` y `estudio.id_obra_social` / `modalidad_economica`.
- `rechazar_solicitud(actor, id_solicitud, motivo) -> Solicitud`: ADMINISTRATIVO, valida que la solicitud esté `pendiente`, invoca URL de simulación de rechazar, guarda el motivo, pasa la Solicitud a `rechazada`. Delega en `_registrar_decision_autorizacion_interno`.
- `cargar_reclamo(actor, id_solicitud, pdf) -> Solicitud`: PACIENTE, valida pertenencia y que la solicitud esté `rechazada`, valida el PDF (extensión `.pdf`, firma `%PDF-`, máximo 5 MB leído con tope sin cargar en memoria archivos grandes), guarda el archivo con `ContentFile` y `save=False` en `archivo_demanda` (nombre generado por el servidor, nunca el del cliente), pasa la solicitud a `en_reclamo`. Limpia el archivo si falla la transacción. **NO llama al adaptador.**
- `presentar_reclamo(actor, id_solicitud) -> Solicitud`: ADMINISTRATIVO, valida que la solicitud esté `en_reclamo` y que `demanda_presentada_en` sea nula, lee el archivo guardado, llama a `presentar_demanda_con_pdf(id_solicitud_externa, pdf)` del adaptador. Si la API responde 409 o falla, nada local. Si responde bien, guarda `demanda_presentada_en`. Limitación documentada: si falla el guardado local tras la llamada ya hecha a la API, la solicitud ya está presentada en el módulo pero no se refleja localmente (sin compensación inventada).
- `descargar_reclamo(actor, id_solicitud) -> archivo`: PACIENTE dueño o ADMINISTRATIVO, devuelve el PDF guardado como attachment. Nunca expone la ruta del archivo.
- `obtener_solicitud_estudio(actor, id_estudio) -> Solicitud`: PACIENTE dueño o ADMINISTRATIVO, consulta por `referencia_externa`, con el mismo mecanismo por rol de `descargar_reclamo` (`actor.id_rol.nombre` contra la constante; PACIENTE exige perfil de Paciente y pertenencia, 403 si falta o no es dueño). Devuelve la solicitud vigente: la pendiente o `en_reclamo` si existe (a lo sumo una por Estudio, por la restricción única parcial); si no hay activas, la más reciente por `id_solicitud` (AutoField monotónico). Estudio inexistente o sin solicitudes: 404.
- `listar_solicitudes(actor, estado: Optional[str] = None, pagina: int = 1, por_pagina: int = 20)`: ADMINISTRATIVO, lista paginada de solicitudes con filtro opcional por estado (validado contra SolicitudEstado), orden -id_solicitud. Response: lista de SolicitudOut con reclamo_cargado y demanda_presentada_en; nunca la ruta del archivo. Estado inválido: 400 (ErrorDeDominio). Paginación: pagina>=1, por_pagina 1..100.

### Endpoints (`gestion_economica/controller.py`)
- `POST /solicitudes` (PACIENTE): body `{id_estudio, id_obra_social, numero_afiliado}` con `id_obra_social` = id del catálogo externo del módulo de obras sociales (str, p. ej. "sim-os-001"), response `SolicitudOut`. Errores 401/403/404/409 (ya existe solicitud pendiente).
- `POST /solicitudes/{id_solicitud}/desistir` (PACIENTE): response 200 con `SolicitudOutPaciente`. Errores 401/403/404/409 (solicitud no en estado desistible).
- Criterio PROVISORIO de estados desistibles (P-59 pendiente del PO): se puede desistir si el estado es `pendiente` o `en_reclamo`. `autorizada`, `rechazada` o `desistida` → 409 con mensaje claro. En `en_reclamo` la demanda sigue viva en la API (no tiene "cancelar"), por eso el cierre es solo local (D-33). Documentado como criterio provisorio, fácil de cambiar cuando el PO defina el ciclo de vida definitivo.
- `POST /solicitudes/{id_solicitud}/autorizar` (ADMINISTRATIVO): response `SolicitudOut`. Errores 401/403/404/409 (solicitud no en estado `pendiente` o ya desistida — ver P-56/P-59).
- `POST /solicitudes/{id_solicitud}/rechazar` (ADMINISTRATIVO): body `{motivo}`, response `SolicitudOut`. Errores 401/403/404/409 (solicitud no en estado `pendiente` o ya desistida — ver P-56/P-59).
- `POST /solicitudes/{id_solicitud}/reclamo` (PACIENTE, multipart con el PDF): pasa la solicitud a `en_reclamo` y guarda el PDF. Errores 401/403/404/409 (solicitud no rechazada, o ya existe otra solicitud pendiente/en_reclamo del mismo Estudio). Response `SolicitudOutPaciente` con `reclamo_cargado=True` y `demanda_presentada_en`; **nunca la ruta del archivo**.
- `POST /solicitudes/{id_solicitud}/reclamo/presentar` (ADMINISTRATIVO): llama al adaptador `presentar_demanda_con_pdf` con `id_solicitud_externa`; si responde bien, guarda `demanda_presentada_en`. Errores 401/403/404/409 (solicitud no en `en_reclamo`, o `demanda_presentada_en` ya seteada, o 409 de la API). Devuelve `SolicitudOut` (con `url_autorizar` y `url_rechazar`, como `autorizar`/`rechazar`).
- `GET /solicitudes/{id_solicitud}/reclamo/archivo` (PACIENTE dueño, ADMINISTRATIVO): devuelve el PDF como attachment. Control de acceso por endpoint, sin ruta pública (settings ya lo prohíbe). El Médico tratante NO tiene acceso (P-61).
- `GET /solicitudes/estudio/{id_estudio}` (PACIENTE, ADMINISTRATIVO): response `SolicitudOut` (ADMINISTRATIVO) o `SolicitudOutPaciente` (PACIENTE), 404 si estudio inexistente o sin solicitudes. ADMINISTRATIVO recibe `url_autorizar` y `url_rechazar`; PACIENTE no las recibe.
- `GET /solicitudes` (ADMINISTRATIVO): query params `estado` (opcional, validado contra SolicitudEstado), `pagina` (>=1), `por_pagina` (1..100). Response `List[SolicitudOut]` con `reclamo_cargado`, `demanda_presentada_en`, `url_autorizar`, `url_rechazar`; nunca la ruta del archivo. Estado inválido: 400 (ErrorDeDominio). Paginación: pagina>=1, por_pagina 1..100. Solo ADMINISTRATIVO (403 para PACIENTE y Médico).

### Qué expone `SolicitudOutPaciente`
- `reclamo_cargado` (bool): `True` si `archivo_demanda` tiene un archivo guardado.
- `demanda_presentada_en`: `datetime | None`, fecha en que el Administrativo presentó la demanda.
- **Nunca** la ruta ni URL del archivo.

### Validaciones
- PACIENTE solo puede crear/desistir/reclamar solicitudes de sus propios estudios.
- No se permite crear solicitud si ya existe una `pendiente` o `en_reclamo` para ese estudio (bloqueo previo a D-32, implementado en Feature 8).
- `POST /solicitudes/{id}/autorizar` y `POST /solicitudes/{id}/rechazar` solo si la solicitud está `pendiente` (no `desistida` — ver P-56/P-59).
- `POST /solicitudes/{id}/reclamo` solo si la solicitud está `rechazada` y no existe otra solicitud del mismo Estudio en `pendiente` o `en_reclamo` (409 claro, nunca un `IntegrityError` de la base).
- `POST /solicitudes/{id}/reclamo/presentar` solo si la solicitud está `en_reclamo` y `demanda_presentada_en` es nula.
- PDF: tamaño máximo 5 MB, extensión `.pdf`, firma `%PDF-` (validado leyendo con tope, sin cargar en memoria archivos mucho mayores).
- La resolución de la obra social (consulta al catálogo y update_or_create local) ocurre
  ANTES de abrir la transacción con el Estudio bloqueado. Dentro de `transaction.atomic`
  con `select_for_update` sobre el Estudio quedan solo: revalidación de pertenencia/
  estado/unicidad, la llamada HTTP de crear al adaptador y el guardado local de la
  Solicitud. El lock de la base dura mientras la respuesta externa llegue (el tiempo de
  espera del cliente HTTP).
- Para el commit 6: el porcentaje aplicado al cobro es el que devuelve la API al
  autorizar (D-25), no el informado del catálogo. Verificar de dónde lo lee
  `_registrar_decision_autorizacion_interno`. Si el catálogo no informa porcentaje, la fila local
  queda con `porcentaje_cobertura=NULL` (no se inventa un 0 y no se pisa un valor
  existente).
- La delegación en `_registrar_decision_autorizacion_interno` (función interna compartida) es el único camino que escribe `Autorizacion`, `RegistroFinanciero` y `estudio.id_obra_social` / `modalidad_economica`, tanto para el flujo viejo como para el nuevo.
- El lock es `select_for_update` sobre la Solicitud y luego sobre el Estudio (mismo orden que `desistir_solicitud` y `autorizar_solicitud`/`rechazar_solicitud`, para evitar deadlocks). Nota: en tests (SQLite) `select_for_update` es un no-op; el lock solo opera de forma real en PostgreSQL. No se declara concurrencia real cubierta por tests sobre SQLite.
- Un segundo reclamo (cuando P-60 lo permita) reinicia `demanda_presentada_en` a nulo y reemplaza el archivo.
- Limitación documentada (commit 7d): si la llamada al adaptador ya se hizo y luego falla el guardado local, la solicitud ya está presentada en el módulo pero no se refleja localmente; no se inventa compensación.
- La llamada al adaptador (`presentar_demanda_con_pdf`) ocurre dentro de `transaction.atomic` con la Solicitud y el Estudio bloqueados; el lock dura mientras responda la API (hasta el timeout del cliente HTTP). Ningún otro proceso puede presentar ese reclamo ni desistir mientras tanto.

---

## Alcance frontend

### Pantalla Paciente (`sistema/frontend/src/pages/paciente/`)
- **Nueva: `SolicitudObraSocial.tsx`**: select de obras sociales (GET /obras-sociales), input número de afiliado, botón "Solicitar cobertura" (POST /solicitudes). Muestra estado de la solicitud (pendiente/autorizada/rechazada/desistida/en_reclamo). Si rechazada y sin reclamo: botón "Reclamar" (abre pantalla de reclamo). Si pendiente: botón "Desistir".
- **Nueva: `ReclamoObraSocial.tsx`**: carga de PDF (hasta 5 MB), botón "Cargar PDF de reclamo" (POST /solicitudes/{id}/reclamo, multipart). Texto informativo de que el reclamo queda en `en_reclamo` y lo presenta el Administrativo ante la obra social después.
- `Presupuesto.tsx`: enlace a la pantalla de solicitud; mostrar estado de autorización desde GET /autorizaciones (ya existente) y estado de solicitud desde GET /solicitudes/estudio/{id}.

### Pantalla Administrativo (`sistema/frontend/src/pages/admin/`)
- `Presupuestos.tsx`: lista de reclamos cargados sin presentar (solicitudes en `en_reclamo`), descarga del PDF de cada reclamo y botón "Presentar" para que el Administrativo lo presente ante la obra social (el Administrativo NO sube PDF); botones Autorizar/Rechazar usando URLs de simulación (Feature 1).

### Tipos y servicios
- `src/types/index.ts`: `Solicitud`, `SolicitudOut`, `SolicitudOutPaciente`, `CrearSolicitudPayload` (usa `id_obra_social: string`, igual que `CrearSolicitudIn` del backend).
- `src/services/api.ts`: `api.postForm` para multipart (PDF); no fija Content-Type, preserva X-CSRFToken.
- `src/services/gestionEconomica.ts`: `crearSolicitud()`, `desistirSolicitud()`, `cargarReclamo()` (usa postForm), `presentarReclamo()`, `descargarReclamoArchivo()`, `obtenerSolicitudEstudio()`, `listarSolicitudes()`.
- `src/hooks/useGestionEconomica.ts`: wrappers con `useAuth` para las 7 funciones nuevas.
- `routes/routes.tsx`: rutas `/paciente/solicitud-obra-social` y `/paciente/reclamo-obra-social/:id_solicitud` (protegidas con PacienteGuard).

---

## Cambios en el adaptador `integraciones/obras_sociales/`

Actualmente solo expone `listar_obras_sociales` (`protocolo.py`, `stub.py`, `cliente_http.py`). Se agregan:

| Operación | Endpoint simulado | Detalle |
|-----------|-------------------|---------|
| `crear_solicitud(obra_social_id, paciente_nombre, fecha, referencia_externa)` | `POST /solicitudes` | Crea solicitud en el módulo; devuelve id de solicitud externa y URLs de simulación (autorizar/rechazar). `numero_afiliado` NO se envía a la API: se guarda solo en `Solicitud.numero_afiliado` del core. Las URLs se toman de esta respuesta; no hay endpoint separado para consultarlas (ver API Grupo 9). |
| `autorizar_solicitud(url_autorizar)` | `POST /simulacion/{token}/autorizar` | Invoca la URL de simulación de autorizar devuelta al crear la solicitud; devuelve el porcentaje de cobertura. |
| `rechazar_solicitud(url_rechazar, motivo)` | `POST /simulacion/{token}/rechazar` | Invoca la URL de simulación de rechazar devuelta al crear la solicitud, con el motivo. |
| `presentar_demanda_con_pdf(id_solicitud, pdf)` | `POST /solicitudes/{id}/demanda` | Administrativo presenta el reclamo con PDF (hasta 5 MB). |

**No se agregan al adaptador:** `desistir_solicitud` (la API no tiene "cancelar"; el desistimiento es cierre local, D-33, commit 5) ni `consultar_urls_simulacion` (la API Grupo 9 no expone endpoint `GET /solicitudes/{id}` para consultar URLs; las URLs viajan en la respuesta de `POST /solicitudes`).

El comentario actual de `protocolo.py` ("No se exponen: alta de solicitud (P-32), URLs de simulación para autorizar o rechazar ni demandas en PDF") queda desactualizado al cerrar P-32, P-25 y al agregar autorizar/rechazar.

---

## Tests a escribir

Backend (`gestion_economica/tests.py`):
- `test_crear_solicitud_exitoso`: paciente crea solicitud → fila `Solicitud` con estado `pendiente`, URLs de simulación guardadas.
- `test_crear_solicitud_ya_existe_pendiente`: segunda solicitud mientras hay una pendiente → 409.
- `test_desistir_solicitud`: solicitud pendiente → estado `desistida` localmente, sin llamada externa.
- `test_autorizar_solicitud_exitoso`: administrativo autoriza solicitud pendiente → estado `autorizada`, porcentaje de cobertura guardado, se escribe `Autorizacion`/`RegistroFinanciero` y `estudio.id_obra_social`/`modalidad_economica`.
- `test_rechazar_solicitud_exitoso`: administrativo rechaza solicitud pendiente → estado `rechazada`, motivo guardado.
- `test_autorizar_o_rechazar_solicitud_desistida_409`: solicitud desistida → acciones del Administrativo bloqueadas (ver P-56/P-59).
- `test_autorizacion_flujo_nuevo_habilita_turno`: solicitud autorizada por el flujo nuevo habilita `habilitacion_vigente` para D-28 (reserva de turno), sin tocar el estado del Estudio.
- **Commit 7c — `cargar_reclamo`:** solicitud rechazada + PDF válido → estado `en_reclamo`, `archivo_demanda` guardado, `reclamo_cargado=True`; PDF inválido (extensión, firma, >5 MB) → error sin guardar; solicitud de otro Paciente → 403; solicitud inexistente → 404; rol equivocado → 403; otra solicitud pendiente/en_reclamo del mismo Estudio → 409 claro (nunca IntegrityError); adaptador no se invoca (`call_count == 0`).
- **Commit 7d — `presentar_reclamo`:** solicitud en `en_reclamo` con PDF cargado → `demanda_presentada_en` seteado; adaptador invocado con `id_solicitud_externa`; 409 de la API → sin cambios locales; `demanda_presentada_en` ya seteado → 409; solicitud no en `en_reclamo` → 409; rol equivocado → 403.
- **Commit 7e — descarga de archivo:** Paciente dueño y Administrativos pueden descargar; Médico tratante → 403; respuesta como attachment; solicitud sin PDF → 404.
- **Commit 8 — `obtener_solicitud_estudio`:** PACIENTE dueño obtiene solicitud vigente (activa o más reciente); PACIENTE ajeno → 403; PACIENTE sin perfil → 403; ADMINISTRATIVO obtiene cualquiera; Médico → 403; estudio inexistente → 404; sin solicitudes → 404; varias solicitudes (devuelve activa o la más reciente); test con Client real verifica que PACIENTE no recibe `url_autorizar` ni `url_rechazar`.
- **Commit 8b — `listar_solicitudes`:** ADMINISTRATIVO lista con filtro estado (validado contra SolicitudEstado), paginación pagina/por_pagina (por_pagina <= 100), orden -id_solicitud; PACIENTE y Médico → 403; estado inválido → 400; lista vacía sin filtro; filtro sin coincidencias → 200, []; test con Client real y resolve que confirma que /solicitudes no tapa a las demás rutas.

Frontend:
- Build/lint/typecheck OK.
- Verificación manual: Paciente crea solicitud, ve estado; desiste y habilita pago; rechazo → carga PDF de reclamo → Administrativo presenta → desistir conserva el archivo.

---

## Checklist de pasos (commits chicos)

Cada commit de código (modelo, migración, adaptador, servicios, endpoints) incluye sus propios tests y debe quedar con la suite de `gestion_economica` en verde antes de commitear.

1. **Commit 1 — Modelo `Solicitud` y schemas:** agregar modelo `Solicitud` en `models.py` (sin migración todavía) y schemas `SolicitudOut`, `CrearSolicitudIn`, `ReclamoIn`, `AutorizarSolicitudIn`, `RechazarSolicitudIn`. + tests de definición de modelo/schemas.
2. **Commit 2 — Migración 0008:** generar y commitear la migración de la tabla `solicitud` (0008), separada del modelo y los schemas. Verificar `makemigrations --check` limpio.
3. **Commit 3 — Adaptador `obras_sociales`:** agregar `crear_solicitud`, `autorizar_solicitud`, `rechazar_solicitud`, `presentar_demanda_con_pdf` a `protocolo.py`, `stub.py` y `cliente_http.py`; actualizar comentario de `protocolo.py`. Va antes de los servicios que lo usan. + tests del adaptador (stub).
4. **Commit 4 — Servicio `crear_solicitud` + endpoint `POST /solicitudes`:** PACIENTE crea solicitud, valida pertenencia y unicidad de pendiente. Usa `crear_solicitud` del adaptador. + tests de crear solicitud.
5. **Commit 5 (hecho) — Servicio `desistir_solicitud` + endpoint `POST /solicitudes/{id}/desistir`:** cierre local, sin llamada externa. Criterio PROVISORIO: se puede desistir si `pendiente` o `en_reclamo`; `autorizada`/`rechazada`/`desistida` → 409. + tests de desistir.
6. **Commit 6 (hecho) — Servicios `autorizar_solicitud` y `rechazar_solicitud` + endpoints `POST /solicitudes/{id}/autorizar` y `POST /solicitudes/{id}/rechazar`:** ADMINISTRATIVO. Validar primero (rol ADMINISTRATIVO, estado `pendiente`, no `desistida` — ver P-56/P-59), abrir `transaction.atomic`, `select_for_update` sobre la Solicitud y luego sobre el Estudio (mismo orden que `desistir_solicitud` para evitar deadlocks), revalidar estado dentro del lock, invocar URL de simulación vía adaptador, y luego todas las escrituras locales (`Solicitud`, `Autorizacion`, `RegistroFinanciero`, `estudio`) en esa misma transacción delegando en `_registrar_decision_autorizacion_interno`. El porcentaje aplicado es el que devuelve la API (D-25); si es None se guarda NULL. Sobre una solicitud desistida: 409 (P-56). Test de `habilitacion_vigente` (D-28). + tests de autorizar/rechazar.

   - **Bloqueo:** `select_for_update` sobre la Solicitud es la misma fila que bloquea `desistir_solicitud`, así un desistimiento y una autorización simultáneas no se pisan. Nota: en tests (SQLite) `select_for_update` es un no-op; el lock solo opera de forma real en PostgreSQL. No se declara concurrencia real cubierta por tests sobre SQLite.
   - **Limitación documentada:** el módulo no expone `GET /solicitudes/{id}` para consultar el estado, así que si el módulo resolvió la solicitud por su web, el core no puede reconciliarla; no se inventa compensación.
7. **Commit 7a (hecho) — P-61 en DECISIONES.md:** flujo en dos pasos (Paciente carga PDF → `en_reclamo`; Administrativo presenta después). Criterios del proyecto: PDF descargable solo por Paciente dueño y Administrativos (Médico tratante NO); al desistir el archivo se conserva (retención pendiente); bloqueo de pagos (D-32) empieza al cargar el PDF aunque el Administrativo no lo haya presentado; reclamar con otra solicitud pendiente/en_reclamo del mismo Estudio → 409 (nunca IntegrityError). Sumar P-61 a la versión 1.17 y actualizar plan 07 (servicios, endpoints, campos, migración 0011, reglas de validación/locks, tests previstos).
8. **Commit 7b (hecho) — Migración 0011 y los dos campos:** agregar `archivo_demanda` (`FileField`, `upload_to='solicitudes/demandas/'`) y `demanda_presentada_en` (`DateTimeField(null=True, blank=True)`) al modelo `Solicitud`. Verificar `makemigrations --check` limpio. + test de definición de campos/migración.
9. **Commit 7c (hecho) — Servicio `cargar_reclamo` + endpoint `POST /solicitudes/{id}/reclamo`:** PACIENTE. Rol y pertenencia, `transaction.atomic`, `select_for_update` sobre Solicitud y luego Estudio, revalidar `rechazada` y unicidad de pendiente/en_reclamo del mismo Estudio (409 claro), validar PDF (extensión, firma `%PDF-`, 5 MB con tope), nombre en disco generado por el servidor, `ContentFile` + `save=False`, limpieza del archivo si falla la transacción, pasar a `en_reclamo`, NO llama al adaptador. + tests de cargar reclamo.
10. **Commit 7d (hecho) — Servicio `presentar_reclamo` + endpoint `POST /solicitudes/{id}/reclamo/presentar`:** ADMINISTRATIVO. Rol, lock Solicitud y luego Estudio, revalidar `en_reclamo` y `demanda_presentada_en` nula, leer archivo guardado, llamar a `presentar_demanda_con_pdf` con `id_solicitud_externa`, si la API responde bien guardar `demanda_presentada_en`; si 409 o falla, nada local; limitación si falla el guardado local tras la llamada ya hecha. + tests de presentar reclamo.
11. **Commit 7e (hecho) — Endpoint `GET /solicitudes/{id}/reclamo/archivo`:** descarga con control de acceso (Paciente dueño y Administrativos; Médico tratante NO). Respuesta como attachment, sin ruta pública. + tests de descarga.
12. **Commit 8 (hecho) — Endpoint `GET /solicitudes/estudio/{id}`:** consulta por referencia_externa. + tests de obtener solicitud por estudio.
13. **Commit 8b (hecho) — Servicio `listar_solicitudes` + endpoint `GET /solicitudes`:** ADMINISTRATIVO lista con filtro estado (validado contra SolicitudEstado), paginación pagina/por_pagina (por_pagina <= 100), orden -id_solicitud. Response List[SolicitudOut]. + tests de filtro, paginación, lista vacía, roles 403, estado inválido 400, resolve rutas.
14. **Commit 9a (hecho) — Tipos, api.postForm, servicios y hooks:** `src/types/index.ts` (tipos Solicitud, SolicitudOut, SolicitudOutPaciente y CrearSolicitudPayload), `src/services/api.ts` (`api.postForm`), `src/services/gestionEconomica.ts` (7 funciones nuevas), `src/hooks/useGestionEconomica.ts` (wrappers). build, lint y typecheck en verde.
15. **Commit 9b (hecho) — Pantallas del Paciente:** `SolicitudObraSocial.tsx`, `ReclamoObraSocial.tsx`, enlace en `Presupuesto.tsx`, rutas `/paciente/solicitud-obra-social` y `/paciente/reclamo-obra-social/:id_solicitud`. + verificación manual.
16. **Commit 9c-1 (hecho) — Pantalla del Administrativo:** `Presupuestos.tsx` tabla de solicitudes `pendientes` con Autorizar/Rechazar (motivo en diálogo propio). El formulario anterior queda rotulado como "Decisión sin solicitud previa (flujo anterior)". + verificación manual.
17. **Commit 9c-2 (hecho) — Pantalla del Administrativo:** `Presupuestos.tsx` tabla de reclamos `en_reclamo` con descargar PDF y botón "Presentar". + verificación manual.
18. **Commit 9c-3 (hecho) — Pantalla del Administrativo:** `Presupuestos.tsx` botones Autorizar/Rechazar en las filas de reclamos ya presentados (P-60). + verificación manual.
19. **Commit 9c-4 (hecho) — Resolución de demanda (P-60):**
   - 7621be6: fix del Content-Type. `api.ts` no debe fijar `application/json` cuando el cuerpo es `FormData`; el navegador pone `multipart/form-data` con su boundary. Aplica a cualquier subida de archivos del proyecto.
   - 5eba7a7: el adaptador envía `{"porcentaje"}` al autorizar y el mapeo de errores incluye el 400 con `detalle.campos`.
   - 6552154 y fb1c794: el porcentaje sale de la obra social de la solicitud; el listado expone `porcentaje_cobertura_defecto` y `obra_social_nombre` (solo en el listado de Administrativo).
   - d300bea: diálogo de autorizar con la cobertura de la obra social.
   - Validación de 3 a 500 caracteres en el diálogo de rechazo (hash pendiente).
20. **Commit 10 — Verificación general:** build, lint, typecheck y recorrido manual contra SQLite. Suite completa en verde.

---

## Cómo se verifica

- Tests backend: `poetry run python manage.py test gestion_economica --settings=config.test_settings`
- Checklist endpoints: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo para 9 endpoints (`POST /solicitudes`, `POST /solicitudes/{id}/desistir`, `POST /solicitudes/{id}/autorizar`, `POST /solicitudes/{id}/rechazar`, `POST /solicitudes/{id}/reclamo`, `POST /solicitudes/{id}/reclamo/presentar`, `GET /solicitudes/{id}/reclamo/archivo`, `GET /solicitudes/estudio/{id_estudio}`, `GET /solicitudes?estado=`).
- Frontend: `npm run build && npm run lint && npm run typecheck` OK.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- El seguimiento de la solicitud vive en su propia tabla `Solicitud`; **no se agregan estados nuevos al Estudio** (respetar decisión de D-31/D-33).
- El PDF (hasta 5 MB) solo viaja en el reclamo (demanda), nunca en la solicitud inicial.
- No hay endpoint de "cancelar" en el módulo; el desistimiento es cierre local (D-33).
- El acceso a `descargar_reclamo` se decide por rol (mismo mecanismo que `requiere_rol`: `actor.id_rol.nombre` contra la constante); un PACIENTE sin perfil recibe 403 (fix 63409ef).
- Nuevo endpoint `GET /solicitudes?estado=` (ADMINISTRATIVO): lista paginada de solicitudes con filtro opcional por estado (validado contra SolicitudEstado), orden -id_solicitud; usado para tabla de reclamos en_reclamo. Response: List[SolicitudOut] con reclamo_cargado y demanda_presentada_en; nunca la ruta del archivo.
- `P-54` (fecha de referencia del plazo de vencimiento) está abierto y no afecta a esta feature.
- `P-56` (pendiente del PO, PROPUESTO): después de desistir, el Paciente puede crear una nueva solicitud para el mismo Estudio; las acciones del Administrativo sobre una solicitud desistida se bloquean. Implementado aislado en una validación fácil de cambiar, con comentario que referencia P-56.
- Pendiente abierto para el PO (PROPUESTO, no resuelto): ¿se retira el endpoint viejo `POST /autorizaciones` (decisión sin solicitud previa) cuando exista el flujo nuevo de `Solicitud`? Se mantienen ambos flujos por ahora, sin romper tests existentes.
- Verificación manual pendiente contra la API real (Grupo 9): crear dos solicitudes con la misma `referencia_externa` (id del Estudio) y confirmar si la API las acepta o responde 409. Esto afecta a P-56 (nueva solicitud tras desistir). No consta documentado en GenLab §10.4.
- Caso abierto por P-10: un Estudio en `Por pagar` tras el retorno de D-16 (sexta inasistencia) — ¿permite crear solicitud de obra social? Queda sin definir.
- Mejora posible (no implementada): verificar la pertenencia del Estudio al Paciente ANTES de resolver la obra social (consulta al catálogo). Actualmente la pertenencia se valida dentro del `transaction.atomic`, tras `obtener_o_crear_obra_social_local`. Moverla antes evitaría consultar el catálogo para estudios ajenos al paciente.
- Riesgo conocido: la privacidad del PDF del reclamo depende de que el despliegue no sirva `MEDIA_ROOT` por fuera de Django; el repo no incluye configuración de servidor para verificarlo (P-61: el Médico tratante NO debe descargar el PDF).
- Tope de 5 MB: se aplica después de que Django recibe el archivo (el servicio lee `pdf.read(MAX + 1)`). El límite real depende del servidor web frontal (nginx, etc.) y su propio `client_max_body_size`; si el servidor rechaza antes, el cliente recibe un error del servidor, no del endpoint.
- **Deuda (pendiente, Feature 8 / D-32):** la pantalla `Presupuesto.tsx` del Paciente **no bloquea el pago** cuando hay una solicitud `pendiente` o `en_reclamo`. El bloqueo de pagos mientras haya solicitud pendiente o reclamo en curso se implementa en la Feature 8. Hasta entonces, el pago se bloquea solo si ya existe un pago registrado (`isPagoRegistrado`). La pantalla `Presupuestos.tsx` del Administrativo no tiene pagos, por tanto no aplica el bloqueo.
- **Regla de convivencia de los dos flujos:** si existe una solicitud nueva (flujo `Solicitud`), manda ella sobre cualquier autorización del flujo viejo (`POST /autorizaciones`). Si no hay solicitud, se muestra la autorización vieja registrada por el Administrativo como fallback. Se mantienen ambos flujos sin romper tests existentes.
- **Mejora de backend (pendiente, aparte):** `SolicitudOut` debería traer `paciente_nombre` y `obra_social_nombre` para evitar que el Administrativo deba hacer llamadas adicionales para mostrar nombres legibles en las tablas de solicitudes y reclamos. Actualmente solo llega `referencia_externa` (id_estudio) e `id_obra_social` (id numérico FK).
- **Deuda (pendiente):** `obtener_registro_financiero` (services.py:1027-1036) usa `.first()` sin `.order_by()` sobre `RegistroFinanciero`, por lo que para un estudio con varias filas (pago y/o autorización) devuelve una fila indeterminada, no necesariamente la más reciente. Debería agregar `.order_by("-fecha_creacion")`.
- **Reclamos sucesivos tras rechazo (D-20):** no tienen tope. Cada reclamo vuelve a poner la solicitud en `en_reclamo`; un segundo reclamo reinicia `demanda_presentada_en` a nulo y reemplaza el archivo (P-61, punto 5). No se limita la cantidad de reclamos sucesivos.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
