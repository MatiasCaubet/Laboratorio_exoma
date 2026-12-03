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

### Modelos (sin migraciones en esta tarea)
- **Nuevo modelo `Solicitud`** (tabla propia, 0..1 por Estudio, sin estados nuevos en Estudio):
  - `id` PK
  - `referencia_externa` = `id_estudio` (FK a `estudios.Estudio`)
  - `id_obra_social` (FK a `gestion_economica.ObraSocial`)
  - `numero_afiliado` (CharField)
  - `estado`: `pendiente` / `autorizada` / `rechazada` / `desistida` / `en_reclamo`
  - `urls_simulacion`: JSONField o dos campos (`url_autorizar`, `url_rechazar`)
  - `fecha_creacion`, `fecha_actualizacion` (Auditable)
  - Restricción: una sola solicitud `pendiente` o `en_reclamo` por Estudio (para bloqueo de pagos D-32, implementado en Feature 8).

### Servicios (`gestion_economica/services.py`)
- `crear_solicitud(actor, id_estudio, id_obra_social, numero_afiliado) -> Solicitud`: PACIENTE, pertenencia del estudio, valida que no exista solicitud pendiente/en_reclamo, crea fila `Solicitud` con estado `pendiente`, guarda URLs de simulación.
- `desistir_solicitud(actor, id_solicitud) -> None`: PACIENTE, valida pertenencia, cambia estado localmente a `desistida` (sin endpoint externo de cancelar).
- `presentar_demanda(actor, id_solicitud, pdf) -> None`: ADMINISTRATIVO, valida que la solicitud esté `rechazada`, cambia estado a `en_reclamo`, guarda el PDF (hasta 5 MB).
- `obtener_solicitud_estudio(actor, id_estudio) -> Solicitud | None`: PACIENTE/ADMINISTRATIVO, consulta por `referencia_externa`.

### Endpoints (`gestion_economica/controller.py`)
- `POST /solicitudes` (PACIENTE): body `{id_estudio, id_obra_social, numero_afiliado}`, response `SolicitudOut`. Errores 401/403/404/409 (ya existe solicitud pendiente).
- `POST /solicitudes/{id_solicitud}/desistir` (PACIENTE): response 200. Errores 401/403/404/409 (solicitud no en estado desistible).
- `POST /solicitudes/{id_solicitud}/demanda` (ADMINISTRATIVO): body con archivo PDF (hasta 5 MB), response 200. Errores 401/403/404/409 (solicitud no rechazada).
- `GET /solicitudes/estudio/{id_estudio}` (PACIENTE, ADMINISTRATIVO): response `SolicitudOut | 404`.

### Validaciones
- PACIENTE solo puede crear/desistir solicitudes de sus propios estudios.
- No se permite crear solicitud si ya existe una `pendiente` o `en_reclamo` para ese estudio (bloqueo previo a D-32, implementado en Feature 8).
- `POST /solicitudes/{id}/demanda` solo si la solicitud está `rechazada`.
- PDF: tamaño máximo 5 MB, tipo `application/pdf`.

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

Actualmente solo expone `listar_obras_sociales` (`protocolo.py`, `stub.py`, `cliente_http.py`). Se deben agregar (solo documentación en esta tarea, no código):

| Operación | Endpoint simulado | Detalle |
|-----------|-------------------|---------|
| `crear_solicitud(obra_social, numero_afiliado, referencia_externa)` | `POST /solicitudes` | Crea solicitud en el módulo; devuelve id y URLs de simulación (autorizar/rechazar). |
| `consultar_urls_simulacion(id_solicitud)` | `GET /solicitudes/{id}` | Devuelve URLs de simulación para autorizar/rechazar. |
| `desistir_solicitud(id_solicitud)` | (cierre local) | La API no tiene "cancelar" (D-33); el cierre es solo local en el core. |
| `presentar_demanda_con_pdf(id_solicitud, pdf)` | `POST /solicitudes/{id}/demanda` | Administrativo presenta el reclamo con PDF (hasta 5 MB). |

El comentario actual de `protocolo.py` ("No se exponen: alta de solicitud (P-32), URLs de simulación... ni demandas en PDF") queda desactualizado al cerrar P-32 y P-25.

---

## Tests a escribir

Backend (`gestion_economica/tests.py`):
- `test_crear_solicitud_exitoso`: paciente crea solicitud → fila `Solicitud` con estado `pendiente`, URLs de simulación guardadas.
- `test_crear_solicitud_ya_existe_pendiente`: segunda solicitud mientras hay una pendiente → 409.
- `test_desistir_solicitud`: solicitud pendiente → estado `desistida` localmente, sin llamada externa.
- `test_presentar_demanda_con_pdf`: solicitud rechazada + PDF válido → estado `en_reclamo`; PDF > 5 MB → 400/422.
- `test_presentar_demanda_solicitud_no_rechazada`: 409.
- `test_obtener_solicitud_estudio`: devuelve la solicitud de un estudio.

Frontend:
- Build/lint/typecheck OK.
- Verificación manual: Paciente crea solicitud, ve estado; desiste y habilita pago; rechazo → pantalla de reclamo con PDF.

---

## Checklist de pasos (commits chicos)

1. **Commit 1 — Modelo `Solicitud` y schemas:** agregar modelo `Solicitud` (sin migrar en esta tarea; solo definir en `models.py` como especificación) y schemas `SolicitudOut`, `CrearSolicitudIn`, `ReclamoIn`.
2. **Commit 2 — Servicio `crear_solicitud` + endpoint `POST /solicitudes`:** PACIENTE crea solicitud, valida pertenencia y unicidad de pendiente.
3. **Commit 3 — Servicio `desistir_solicitud` + endpoint `POST /solicitudes/{id}/desistir`:** cierre local, sin llamada externa.
4. **Commit 4 — Servicio `presentar_demanda` + endpoint `POST /solicitudes/{id}/demanda`:** ADMINISTRATIVO, PDF hasta 5 MB, solo si rechazada.
5. **Commit 5 — Endpoint `GET /solicitudes/estudio/{id}`:** consulta por referencia_externa.
6. **Commit 6 — Frontend:** tipos, servicios, hooks, pantallas `SolicitudObraSocial.tsx` y `ReclamoObraSocial.tsx`, conexión en `Paciente_Presupuesto.tsx` y `Presupuestos.tsx` (admin).
7. **Commit 7 — Tests y verificación:** tests backend, build/lint/typecheck frontend, recorrido manual contra SQLite.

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
- `P-56` (a definir, pendiente del PO): después de desistir, ¿el Paciente puede crear una nueva solicitud para el mismo Estudio? ¿Qué pasa si el Administrativo intenta Autorizar o Rechazar una solicitud ya desistida? Propuesta a confirmar: se permite una nueva solicitud, y las acciones del Administrativo sobre una solicitud desistida se bloquean. No se elige una opción todavía; se documenta como "a definir" en esta feature.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
