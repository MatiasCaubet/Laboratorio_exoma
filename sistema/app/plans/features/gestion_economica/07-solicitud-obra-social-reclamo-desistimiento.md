# Plan — Solicitud de obra social, reclamo con PDF y desistimiento (Feature 7)

**Fase:** 08

**Objetivo:** Implementar el ciclo de solicitud de cobertura de obra social creado por el Paciente, el reclamo con PDF ante un rechazo y el desistimiento de la solicitud, sin agregar estados nuevos al Estudio. El seguimiento de la solicitud vive en su propia tabla (`Solicitud`), referenciando al Estudio mediante `referencia_externa = id_estudio`.

**Análisis:** Decisiones del PO (criterio: opción más lógica) registradas en `DECISIONES.md`:
- **D-31:** el Paciente crea la solicitud (POST /solicitudes, `referencia_externa` = id del Estudio) enviando obra social + número de afiliado. Se guardan su id y las URLs de simulación (autorizar/rechazar). El PDF NO es parte de la solicitud inicial, solo del reclamo. Cierra P-32.
- **D-33:** el Paciente puede desistir de la solicitud, lo que la cierra del lado del sistema y habilita el pago. La API no tiene "cancelar", por eso el cierre es solo local.
- **D-34:** tras un rechazo sin reclamo, se habilita pagar o volver a reclamar.
- **D-20:** tras un rechazo, el Paciente puede reclamar cargando un PDF (hasta 5 MB). El Administrativo lo presenta a la obra social (POST /solicitudes/{id}/demanda). El reclamo puede repetirse, de a uno. Cierra P-25.
- **D-25:** el Administrativo registra la decisión con Autorizar y Rechazar (URLs de simulación). El rechazo lleva motivo.

Consulta a `analista-requerimientos` resuelta para el alcance de solicitud/reclamo/desistimiento.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`, `exoma-ux-ui`

**Estado:** pendiente

---

## Decisiones que implementa

| ID | Qué implementa |
|----|----------------|
| D-20 | Reclamo con PDF (hasta 5 MB) presentado por Administrativo (POST /solicitudes/{id}/demanda); repetición de a uno. |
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

### Modelos (migración 0008 en su propio commit)
- **Nuevo modelo `Solicitud`** (tabla propia, 0..1 por Estudio, sin estados nuevos en Estudio):
  - `id` PK
  - `referencia_externa` = `id_estudio` (FK a `estudios.Estudio`)
  - `id_solicitud_externa`: id de la solicitud en la API externa de obras sociales (guardado tras crear la solicitud en el módulo)
  - `id_obra_social` (FK a `gestion_economica.ObraSocial`)
  - `numero_afiliado` (CharField)
  - `estado`: `pendiente` / `autorizada` / `rechazada` / `desistida` / `en_reclamo`
  - `urls_simulacion`: JSONField o dos campos (`url_autorizar`, `url_rechazar`)
  - `porcentaje_cobertura`: porcentaje devuelto por el módulo al autorizar (D-25, D-26)
  - `motivo_rechazo`: motivo del rechazo (D-25)
  - `fecha_creacion`, `fecha_actualizacion` (Auditable)
  - Restricción: una sola solicitud `pendiente` o `en_reclamo` por Estudio (para bloqueo de pagos D-32, implementado en Feature 8).

### Servicios (`gestion_economica/services.py`)
- `crear_solicitud(actor, id_estudio, id_obra_social, numero_afiliado) -> Solicitud`: PACIENTE, `id_obra_social` es el id del catálogo externo del módulo de obras sociales (str, p. ej. "sim-os-001"), resuelto a la fila local `ObraSocial` mediante `obtener_o_crear_obra_social_local`. Valida pertenencia del estudio, unicidad de solicitud pendiente/en_reclamo, crea fila `Solicitud` con estado `pendiente`, guarda URLs de simulación.
- `desistir_solicitud(actor, id_solicitud) -> None`: PACIENTE, valida pertenencia, cambia estado localmente a `desistida` (sin endpoint externo de cancelar).
- `autorizar_solicitud(actor, id_solicitud) -> Solicitud`: ADMINISTRATIVO, valida que la solicitud esté `pendiente`, invoca URL de simulación de autorizar vía adaptador de obras sociales, guarda el porcentaje de cobertura que devuelve la API, pasa la Solicitud a `autorizada`. Delega en la lógica compartida de `registrar_decision_autorizacion` para escribir `Autorizacion`, `RegistroFinanciero` y `estudio.id_obra_social` / `modalidad_economica`.
- `rechazar_solicitud(actor, id_solicitud, motivo) -> Solicitud`: ADMINISTRATIVO, valida que la solicitud esté `pendiente`, invoca URL de simulación de rechazar, guarda el motivo, pasa la Solicitud a `rechazada`. Delega en la lógica compartida de `registrar_decision_autorizacion` para escribir `Autorizacion`, `RegistroFinanciero` y `estudio.id_obra_social` / `modalidad_economica`.
- `presentar_demanda(actor, id_solicitud, pdf) -> None`: ADMINISTRATIVO, valida que la solicitud esté `rechazada`, cambia estado a `en_reclamo`, guarda el PDF (hasta 5 MB).
- `obtener_solicitud_estudio(actor, id_estudio) -> Solicitud | None`: PACIENTE/ADMINISTRATIVO, consulta por `referencia_externa`.

### Endpoints (`gestion_economica/controller.py`)
- `POST /solicitudes` (PACIENTE): body `{id_estudio, id_obra_social, numero_afiliado}` con `id_obra_social` = id del catálogo externo del módulo de obras sociales (str, p. ej. "sim-os-001"), response `SolicitudOut`. Errores 401/403/404/409 (ya existe solicitud pendiente).
- `POST /solicitudes/{id_solicitud}/desistir` (PACIENTE): response 200 con `SolicitudOutPaciente`. Errores 401/403/404/409 (solicitud no en estado desistible).
- Criterio PROVISORIO de estados desistibles (P-56 pendiente del PO): se puede desistir si el estado es `pendiente` o `en_reclamo`. `autorizada`, `rechazada` o `desistida` → 409 con mensaje claro. En `en_reclamo` la demanda sigue viva en la API (no tiene "cancelar"), por eso el cierre es solo local (D-33). Documentado como criterio provisorio, fácil de cambiar cuando el PO defina el ciclo de vida definitivo.
- `POST /solicitudes/{id_solicitud}/autorizar` (ADMINISTRATIVO): response `SolicitudOut`. Errores 401/403/404/409 (solicitud no en estado `pendiente` o ya desistida — ver P-56).
- `POST /solicitudes/{id_solicitud}/rechazar` (ADMINISTRATIVO): body `{motivo}`, response `SolicitudOut`. Errores 401/403/404/409 (solicitud no en estado `pendiente` o ya desistida — ver P-56).
- `POST /solicitudes/{id_solicitud}/demanda` (ADMINISTRATIVO): body con archivo PDF (hasta 5 MB), response 200. Errores 401/403/404/409 (solicitud no rechazada).
- `GET /solicitudes/estudio/{id_estudio}` (PACIENTE, ADMINISTRATIVO): response `SolicitudOut | 404`.

### Validaciones
- PACIENTE solo puede crear/desistir solicitudes de sus propios estudios.
- No se permite crear solicitud si ya existe una `pendiente` o `en_reclamo` para ese estudio (bloqueo previo a D-32, implementado en Feature 8).
- `POST /solicitudes/{id}/autorizar` y `POST /solicitudes/{id}/rechazar` solo si la solicitud está `pendiente` (no `desistida` — ver P-56).
- `POST /solicitudes/{id}/demanda` solo si la solicitud está `rechazada`.
- PDF: tamaño máximo 5 MB, tipo `application/pdf`.
- La delegación en `registrar_decision_autorizacion` (función interna compartida) es el único camino que escribe `Autorizacion`, `RegistroFinanciero` y `estudio.id_obra_social` / `modalidad_economica`, tanto para el flujo viejo como para el nuevo.
- La resolución de la obra social (consulta al catálogo y update_or_create local) ocurre
  ANTES de abrir la transacción con el Estudio bloqueado. Dentro de `transaction.atomic`
  con `select_for_update` sobre el Estudio quedan solo: revalidación de pertenencia/
  estado/unicidad, la llamada HTTP de crear al adaptador y el guardado local de la
  Solicitud. El lock de la base dura mientras la respuesta externa llegue (el tiempo de
  espera del cliente HTTP).
- Para el commit 6: el porcentaje aplicado al cobro es el que devuelve la API al
  autorizar (D-25), no el informado del catálogo. Verificar de dónde lo lee
  `registrar_decision_autorizacion`. Si el catálogo no informa porcentaje, la fila local
  queda con `porcentaje_cobertura=NULL` (no se inventa un 0 y no se pisa un valor
  existente).

---

## Alcance frontend

### Pantalla Paciente (`sistema/frontend/src/pages/paciente/`)
- **Nueva: `SolicitudObraSocial.tsx`**: select de obras sociales (GET /obras-sociales), input número de afiliado, botón "Solicitar cobertura" (POST /solicitudes). Muestra estado de la solicitud (pendiente/autorizada/rechazada/desistida/en_reclamo). Si rechazada y sin reclamo: botón "Reclamar" (abre pantalla de reclamo). Si pendiente: botón "Desistir".
- **Nueva: `ReclamoObraSocial.tsx`**: carga de PDF (hasta 5 MB), botón "Presentar reclamo" (POST /solicitudes/{id}/demanda). Texto informativo de que el reclamo se presenta ante la obra social.
- `Paciente_Presupuesto.tsx`: enlace a la pantalla de solicitud; mostrar estado de autorización desde GET /autorizaciones (ya existente).

### Pantalla Administrativo (`sistema/frontend/src/pages/admin/`)
- `Presupuestos.tsx`: tabla de solicitudes pendientes/en_reclamo; botón "Presentar demanda" con carga de PDF para solicitudes rechazadas; botones Autorizar/Rechazar usando URLs de simulación (Feature 1).

### Tipos y servicios
- `src/types/index.ts`: `Solicitud`, `SolicitudOut`, `CrearSolicitudPayload`, `ReclamoPayload`.
- `src/services/gestionEconomica.ts`: `crearSolicitud()`, `desistirSolicitud()`, `presentarDemanda()`, `obtenerSolicitudEstudio()`.
- `src/hooks/useGestionEconomica.ts`: wrappers con `useAuth`.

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
- `test_autorizar_o_rechazar_solicitud_desistida_409`: solicitud desistida → acciones del Administrativo bloqueadas (ver P-56).
- `test_presentar_demanda_con_pdf`: solicitud rechazada + PDF válido → estado `en_reclamo`; PDF > 5 MB → 400/422.
- `test_presentar_demanda_solicitud_no_rechazada`: 409.
- `test_obtener_solicitud_estudio`: devuelve la solicitud de un estudio.
- `test_autorizacion_flujo_nuevo_habilita_turno`: solicitud autorizada por el flujo nuevo habilita `habilitacion_vigente` para D-28 (reserva de turno), sin tocar el estado del Estudio.

Frontend:
- Build/lint/typecheck OK.
- Verificación manual: Paciente crea solicitud, ve estado; desiste y habilita pago; rechazo → pantalla de reclamo con PDF.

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
7. **Commit 7 — Servicio `presentar_demanda` + endpoint `POST /solicitudes/{id}/demanda`:** ADMINISTRATIVO, PDF hasta 5 MB, solo si rechazada. Usa `presentar_demanda_con_pdf` del adaptador. + tests de demanda.
8. **Commit 8 — Endpoint `GET /solicitudes/estudio/{id}`:** consulta por referencia_externa. + tests de obtener solicitud por estudio.
9. **Commit 9 — Frontend:** tipos, servicios, hooks, pantallas `SolicitudObraSocial.tsx` y `ReclamoObraSocial.tsx`, conexión en `Paciente_Presupuesto.tsx` y `Presupuestos.tsx` (admin). build/lint/typecheck.
10. **Commit 10 — Verificación general:** build, lint, typecheck y recorrido manual contra SQLite. Suite completa en verde.

---

## Cómo se verifica

- Tests backend: `poetry run python manage.py test gestion_economica --settings=config.test_settings`
- Checklist endpoints: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo para 4 endpoints.
- Frontend: `npm run build && npm run lint && npm run typecheck` OK.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- El seguimiento de la solicitud vive en su propia tabla `Solicitud`; **no se agregan estados nuevos al Estudio** (respetar decisión de D-31/D-33).
- El PDF (hasta 5 MB) solo viaja en el reclamo (demanda), nunca en la solicitud inicial.
- No hay endpoint de "cancelar" en el módulo; el desistimiento es cierre local (D-33).
- `P-54` (fecha de referencia del plazo de vencimiento) está abierto y no afecta a esta feature.
- `P-56` (pendiente del PO, PROPUESTO): después de desistir, el Paciente puede crear una nueva solicitud para el mismo Estudio; las acciones del Administrativo sobre una solicitud desistida se bloquean. Implementado aislado en una validación fácil de cambiar, con comentario que referencia P-56.
- Pendiente abierto para el PO (PROPUESTO, no resuelto): ¿se retira el endpoint viejo `POST /autorizaciones` (decisión sin solicitud previa) cuando exista el flujo nuevo de `Solicitud`? Se mantienen ambos flujos por ahora, sin romper tests existentes.
- Verificación manual pendiente contra la API real (Grupo 9): crear dos solicitudes con la misma `referencia_externa` (id del Estudio) y confirmar si la API las acepta o responde 409. Esto afecta a P-56 (nueva solicitud tras desistir). No consta documentado en GenLab §10.4.
- Caso abierto por P-10: un Estudio en `Por pagar` tras el retorno de D-16 (sexta inasistencia) — ¿permite crear solicitud de obra social? Queda sin definir.
- Mejora posible (no implementada): verificar la pertenencia del Estudio al Paciente ANTES de resolver la obra social (consulta al catálogo). Actualmente la pertenencia se valida dentro del `transaction.atomic`, tras `obtener_o_crear_obra_social_local`. Moverla antes evitaría consultar el catálogo para estudios ajenos al paciente.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
