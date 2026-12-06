# Plan — Presupuestos y Obras Sociales (Feature 1)

**Fase:** 08

**Objetivo:** Implementar la emisión de `Presupuesto` por `ADMINISTRATIVO` (USD 500 hasta 5 genes + USD 30/gen adicional; hallazgos secundarios se registran sin recargo inventado por P-04), consulta de presupuesto y catálogo de obras sociales por `PACIENTE` (y `Tutor` en representación de menor — P-29), elección de modalidad económica (`Creado` → `Por pagar` o `Pendiente de autorización`), registro por `ADMINISTRATIVO` de la decisión de obra social (`Autorizada` o `Rechazada`, permitiendo `Autorizada` tras `Rechazada` previo) invocando `_registrar_cobertura()` para generar `RegistroFinanciero` (O26) y habilitar turno, y reclamo del Paciente ante rechazo con carga de PDF (hasta 5 MB) presentado por el Administrativo (D-20, P-25 cerrados). El Paciente crea la solicitud de obra social (D-31) y el Administrativo presenta la demanda con PDF (POST /solicitudes/{id}/demanda).

**Análisis:** Consulta a `analista-requerimientos` resuelta. `V03` (Presupuesto): Administrativo emite, USD 500 base + USD 30/gen, hallazgos secundarios P-04. `V05` / `ESC-13`–`14`: Obra social — trámite externo, Administrativo registra decisión. `ESC-39` / `ESC-40` / `D-20`: Reclamo del Paciente ante OS con PDF (hasta 5 MB), presentado por el Administrativo (POST /solicitudes/{id}/demanda); repetición de a uno (D-20, P-25 cerrados). `D-25`: Catálogo de OS desde módulo 6; % de cobertura se aplica al cobro según D-36 (cierra P-06). El Administrativo registra la decisión tras la solicitud creada por el Paciente (D-31, cierra P-32). No se invoca alta de estudio en módulo OS. `ESC-46` / `ESC-49` / `ESC-57`: Acceso PACIENTE a su presupuesto y catálogo OS.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** completada

## Checklist de pasos

### Backend — Schemas (`sistema/app/gestion_economica/schemas.py`)
- [x] `PresupuestoOut`: `id_presupuesto`, `importe`, `estudio_base_usd: 500`, `genes_adicionales_usd: 30`, `cantidad_genes_adicionales`, `hallazgos_secundarios_registrados: bool`, `total_usd`, `id_estudio`.
- [x] `EmitirPresupuestoIn`: `id_estudio` (FK), `cantidad_genes_adicionales: int` (≥0), `hallazgos_secundarios: bool`.
- [x] `ObraSocialCatalogoOut`: `id`, `rnos_codigo`, `nombre`, `sigla`, `porcentaje_cobertura_informado` (Decimal, nullable) — espejo de `integraciones.obras_sociales.protocolo.ObraSocialCatalogo`.
- [x] `AutorizacionOut`: `id_autorizacion`, `resultado` (Enum `Autorizada`/`Rechazada`), `id_estudio`, `fecha_creacion`, `fecha_actualizacion`, `id_obra_social` (nullable, solo si `Autorizada`).
- [x] `AutorizacionIn`: `id_estudio`, `id_obra_social`, `resultado` (Enum).
- [ ] `AutorizacionDecisionIn`: `resultado` (Enum) — para PATCH/POST de decisión simplificada. (NO existe en schemas.py: solo hay `AutorizacionIn` y `AutorizacionOut`, ver schemas.py:59-71)
- [x] `RegistroFinancieroOut`: `id`, `tipo` (`pago` | `cobertura`), `fecha_creacion`, `pago_id` | `autorizacion_id` + `obra_social_id`.

### Backend — Services (`sistema/app/gestion_economica/services.py`)
- [x] `emitir_presupuesto(actor: Usuario, payload: EmitirPresupuestoIn) -> PresupuestoOut`:
  - `requiere_rol(actor, ADMINISTRATIVO)`.
  - Valida `Estudio` en estado `Creado` (o `Por pagar`/`Pendiente de autorización` si re-emite).
  - Calcula: `base = 500`, `adicionales = cantidad_genes_adicionales * 30`, `total = base + adicionales`.
  - Crea `Presupuesto.objects.create(importe=total, id_estudio=estudio)`.
  - Actualiza `Estudio.modalidad_economica = "particular"` (valores válidos del dominio: `"particular"` / `"obra_social"` — ver `sistema/app/estudios/models.py` línea 48, `CharField` sin choices fijos; DECISIONES.md no define enum, usar CT consistente con `V03`/`V05`).
  - Retorna `PresupuestoOut` con desglose.
- [x] `obtener_presupuesto(actor: Usuario, id_estudio: int) -> PresupuestoOut`:
  - `requiere_rol(actor, PACIENTE, ADMINISTRATIVO)` + pertenencia (paciente del estudio o admin).
  - `Presupuesto.objects.get(id_estudio=id_estudio)` → `PresupuestoOut`.
- [x] `listar_obras_sociales_catalogo(actor: Usuario, buscar: str | None = None, pagina: int = 1, por_pagina: int = 20) -> Page[ObraSocialCatalogoOut]`:
  - `requiere_rol(actor, PACIENTE, ADMINISTRATIVO)`.
  - Llama `integraciones.obtener_cliente("obras_sociales").listar_obras_sociales(buscar=buscar, pagina=pagina, por_pagina=por_pagina)`.
  - Mapea `ObraSocialCatalogo` → `ObraSocialCatalogoOut` (camelCase).
  - Retorna página con `simulado` visible.
- [x] `registrar_decision_autorizacion(actor: Usuario, payload: AutorizacionIn) -> AutorizacionOut`:
  - `requiere_rol(actor, ADMINISTRATIVO)`.
  - Valida `Estudio` en `Pendiente de autorización` (o `Creado` si primera vez).
  - **Validación D-35:** antes de registrar `Autorizada`, validar que no exista `Pago` para ese estudio (exclusividad Pago XOR Autorizada). Si existe Pago → 409.
  - **Nota D-31 (a definir — no forzar todavía):** el código actual permite que el Administrativo registre la decisión directamente sobre el Estudio sin requerir una `Solicitud` previa creada por el Paciente (ver `services.py` `registrar_decision_autorizacion`). D-31 establece que la solicitud la crea el Paciente (POST /solicitudes). Hay casos donde el Admin registra decisión sin solicitud previa (flujo histórico de Feature 1). **No se fuerza la validación D-31 en esta feature; se deja como "a definir" pendiente de confirmación del PO** (ver pendiente P-55/P-56 en DECISIONES.md).
  - `@transaction.atomic`:
    - `Autorizacion.objects.create(id_estudio=estudio, id_obra_social=obra_social, resultado=resultado)`.
    - **Si `resultado == Autorizada`**: asigna `estudio.id_obra_social = obra_social`; `estudio.modalidad_economica = "obra_social"`; `estudio.save(update_fields=["id_obra_social", "modalidad_economica", "fecha_actualizacion"])` **antes** de invocar `gestion_economica.integridad._registrar_cobertura(autorizacion.id_autorizacion)` (precondición: `integridad.py` exige `estudio.id_obra_social_id` no nulo). Luego genera `RegistroFinanciero` (O26) y habilita turno (servicio Fase 9).
    - **Si `resultado == Rechazada`**: NO invoca `_registrar_cobertura`; estudio queda en `Pendiente de autorización` (o vuelve a `Por pagar` si era particular — CT).
  - Permite registrar `Autorizada` tras `Rechazada` previo (nueva fila `Autorizacion`).
  - Retorna `AutorizacionOut`.
- [x] `listar_autorizaciones(actor: Usuario, id_estudio: int | None = None) -> list[AutorizacionOut]`:
  - `requiere_rol(actor, ADMINISTRATIVO)`.
  - Filtra por `id_estudio` si se provee.

### Backend — Controller (`sistema/app/gestion_economica/controller.py`)
- [x] `POST /presupuestos/emitir` — `auth=django_auth`, `requiere_rol(ADMINISTRATIVO)` en service, body `EmitirPresupuestoIn`, response `PresupuestoOut`, errores 401/403/422/409 (estudio sin presupuesto previo o estado inválido).
- [x] `GET /presupuestos/{estudio_id}` — `auth=django_auth`, `requiere_rol(PACIENTE, ADMINISTRATIVO)` + pertenencia, response `PresupuestoOut`, 401/403/404.
- [x] `GET /obras-sociales` — `auth=django_auth`, `requiere_rol(PACIENTE, ADMINISTRATIVO)`, query `buscar`, `pagina`, `por_pagina`, response `Page[ObraSocialCatalogoOut]`, 401/403/503 (integración no disponible).
- [x] `POST /autorizaciones` — `auth=django_auth`, `requiere_rol(ADMINISTRATIVO)`, body `AutorizacionIn`, response `AutorizacionOut`, 401/403/422/409 (obra social inválida, estudio no en estado válido).
- [x] `GET /autorizaciones` — `auth=django_auth`, `requiere_rol(ADMINISTRATIVO)`, query opcional `estudio_id`, response `list[AutorizacionOut]`.

### Backend — Tests (`sistema/app/gestion_economica/tests.py`)
- [x] `test_emitir_presupuesto_exitoso`: admin, estudio Creado, genes=7, hallazgos=True → total 560.
- [x] `test_emitir_presupuesto_estado_invalido`: estudio no en Creado → 422/409.
- [x] `test_obtener_presupuesto_paciente`: paciente dueño → 200; médico ajeno → 403.
- [x] `test_listar_obras_sociales_catalogo`: proxy a integración (mock cliente), paginación, búsqueda, `simulado` visible.
- [x] `test_registrar_autorizada_invoca_registrar_cobertura`: mock `_registrar_cobertura`, verifica llamada y `RegistroFinanciero` creado.
- [x] `test_registrar_rechazada_no_invoca_cobertura`: `_registrar_cobertura` no llamada.
- [x] `test_autorizada_tras_rechazada`: dos filas `Autorizacion`, última `Autorizada` habilita.
- [x] `test_autorizacion_rol_admin_only`: paciente/médico → 403.
- [ ] `test_validacion_422_campos_requeridos`: payloads inválidos. (NO existe como test por ese nombre en tests.py)
- [ ] `test_csrf_requerido`: POST sin CSRF → 403. (NO existe como test por ese nombre en tests.py; solo existe `test_webhook_no_csrf` del webhook MP, tests.py:1058)

### Frontend — Types (`sistema/frontend/src/types/index.ts`)
- [x] `Presupuesto`, `EmitirPresupuestoPayload`, `ObraSocialCatalogo`, `Autorizacion`, `RegistrarAutorizacionPayload`, `RegistroFinanciero` — espejo `camelCase` de schemas backend.

### Frontend — Services (`sistema/frontend/src/services/gestionEconomica.ts`)
- [x] `emitirPresupuesto(payload)`, `obtenerPresupuesto(estudioId)`, `listarObrasSociales(params)`, `registrarAutorizacion(payload)`, `listarAutorizaciones(estudioId?)`.

### Frontend — Hook (`sistema/frontend/src/hooks/useGestionEconomica.ts`)
- [x] Wrappers `useEmitirPresupuesto()`, `useObtenerPresupuesto()`, `useListarObrasSociales()`, `useRegistrarAutorizacion()`, `useListarAutorizaciones()` con `useAuth` + `api.ts`.

### Frontend — Pantallas
- [x] **Aislamiento Feature 1**: en `Paciente_Presupuesto.tsx`, la sección de cupón se renderiza como placeholder tipado (`cuponAsignado: null`, checkbox deshabilitado, texto "Cupón: se habilita en Feature 2/3") para que la pantalla compile y pase tests sin depender de Features 2–3.
- [x] `Admin_Presupuestos.tsx`:
  - Tabla "Pendientes de presupuesto": conectar a endpoint real (reusar `GET /api/estudios?estado=Creado` o crear `GET /api/presupuestos/pendientes` — CT: reusar endpoint estudios con filtro).
  - Formulario "Emitir presupuesto": `POST /api/presupuestos/emitir` con select genes adicionales + checkbox hallazgos.
  - Tabla "Registro de decisión de obra social": `GET /api/autorizaciones`, botones "Registrar Autorizada" / "Registrar Rechazada" → `POST /api/autorizaciones` con `id_estudio`, `id_obra_social` (select desde `GET /api/obras-sociales`), `resultado`.
- [x] `Paciente_Presupuesto.tsx`:
  - `GET /api/presupuestos/{estudio_id}` → muestra desglose.
  - `GET /api/obras-sociales` → catálogo en select (solo lectura, **sin botón "Solicitar cobertura"** — D-25; la solicitud la crea el Paciente en la pantalla de Feature 7).
  - Muestra decisión registrada: `GET /api/autorizaciones?estudio_id=` → badge `Autorizada`/`Rechazada` con fecha y admin.
  - **Reclamo con PDF (D-20, P-25 cerrados):** si `Rechazada` y sin `Autorizada` posterior, enlace a pantalla de reclamo (Feature 7) con carga de PDF (hasta 5 MB), presentado por el Administrativo (POST /solicitudes/{id}/demanda). Ya no es solo texto informativo.
  - Pago: conectado en Feature 3.

---

## Archivos que toca

### Backend
- `sistema/app/gestion_economica/schemas.py`
- `sistema/app/gestion_economica/services.py`
- `sistema/app/gestion_economica/controller.py`
- `sistema/app/gestion_economica/tests.py`

### Frontend
- `sistema/frontend/src/types/index.ts`
- `sistema/frontend/src/services/gestionEconomica.ts` (NUEVO)
- `sistema/frontend/src/hooks/useGestionEconomica.ts` (NUEVO)
- `sistema/frontend/src/pages/admin/Presupuestos.tsx`
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx`

---

## Cómo se verifica

- Tests: `poetry run python manage.py test gestion_economica --settings=config.test_settings` (cubre emisión, consulta, catálogo OS, decisión autorización, `_registrar_cobertura`, permisos, validaciones, CSRF).
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo para 5 endpoints.
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK.
- Verificación manual: `npm run dev` + `runserver` → Admin emite presupuesto, registra Autorizada/Rechazada, Paciente ve presupuesto + catálogo OS + decisión + reclamo informativo.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- **D-25 / P-06 (cerrado):** % de cobertura se guarda del catálogo y se aplica al cobro (D-36): primero % de obra social, luego cupón sobre el resto.
- **D-20 / P-25 (cerrado):** reclamo con PDF (hasta 5 MB), Administrativo presenta (POST /solicitudes/{id}/demanda), repetición de a uno. Ya no es solo texto informativo en pantalla.
- **P-32 (cerrado por D-31):** solicitud creada por Paciente (POST /solicitudes, referencia_externa = id Estudio); se guardan id y URLs de simulación; PDF solo del reclamo. El sistema no invoca alta de estudio en el módulo.
- **D-31 (a definir):** el código actual permite que el Administrativo registre la decisión directamente sobre el Estudio sin requerir una `Solicitud` previa. No se fuerza la validación D-31 en esta feature; queda como "a definir" pendiente de confirmación del PO.
- **D-35:** exclusividad Pago XOR Autorizada; se valida en `registrar_decision_autorizacion` (no Autorizada si ya existe Pago).
- **Modalidad económica:** `Estudio.modalidad_economica` se setea en `emitir_presupuesto` ("particular" | "particular_con_hallazgos" | "obra_social" — CT). Al registrar `Autorizada`, servicio de Fase 9 cambia a `Turno sacado`.
- **Autorización tras Rechazada:** Nueva fila `Autorizacion` (Auditable) → historia conservada.
- **ninja-react-contract:** schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **api-error-handling:** `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.

---

## Cierre de seguimiento

- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.