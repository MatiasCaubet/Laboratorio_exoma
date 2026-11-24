# Plan — Fase 08: Gestión Económica (WBS t-3-6)

**Objetivo:** Implementar el flujo económico completo del estudio: emisión de presupuesto por Administrativo (USD 500 base + USD 30/gen adicional), catálogo de obras sociales (solo lectura, sin aplicar % — D-25, P-06), registro de decisión de obra social (Autorizada/Rechazada) por Administrativo, reclamo directo del Paciente ante rechazo (D-20, P-25), creación y flujo de cupones por Gerente → Médico → Paciente con integración real al módulo Grupo 4 (D-19, CT-06/07, P-07), pago particular simulado en una operación con canje de cupón opcional, instancias de pago posteriores a >5 inasistencias (D-16, P-10) y persistencia inmutable de operación y fuente en `RegistroFinanciero` (O26). Conectar las 4 pantallas frontend existentes (`Admin_Presupuestos`, `Paciente_Presupuesto`, `Gerente_Cupones`, `Medico_Cupones`) a endpoints reales. La feature 5 (Mercado Pago / ARCA) queda desacoplada del baseline como extensiones `HU-ECO-01` y `HU-ECO-02`.

**Análisis:** La documentación de nivel 0 (LEL v3.2, Escenarios v1.1, ACLARACIONES PO-20261021, DECISIONES.md, CONTEXTO_DOMINIO v1.6) y el prototipo en `sistema/Documentación de requerimientos/Prototipo/` definen los requisitos. Fases 1–5 implementadas y testeadas: autenticación sesión+CSRF, roles, modelos conciliados v1.3 (incluye `gestion_economica` con `ObraSocial`, `Presupuesto`, `Cupon`, `Pago`, `Autorizacion`, `RegistroFinanciero`), primitivas de integridad `_registrar_pago()` y `_registrar_cobertura()` en `integridad.py`. Fase 3 (integraciones) aprobada: fábrica `integraciones.obtener_cliente()`, stub/HTTP, SNOMED real, `ObrasSociales` solo catálogo, `Vouchers` solo stub (sin contrato publicado — GenLab §0.1). Fase 4 (frontend) aprobada: 22 pantallas base, tokens CSS, TypeScript, guards, proxy `/api`. Fase 6–7 pendientes (pacientes, estudios). Fase 9 aprobada (extracciones), Fase 10 en curso (logística), Fase 11 aprobada (resultados). Reglas de actualización 2026-11-15: contratos técnicos subordinados al dominio; Vouchers no incluido en conciliación; no copiar credenciales ni activar flujos incompatibles.

**Estado:** aprobado

---

## Features de esta fase

| Feature | Archivo | Estado |
|---------|---------|--------|
| Presupuestos y Obras Sociales (`V03`, `V05`, `ESC-10`–`14`, `ESC-39`, `ESC-40`, `ESC-46`, `ESC-49`, `ESC-57`, `D-20`, `D-25`, `P-06`) | `plans/features/gestion_economica/01-presupuestos-obras-sociales.md` | **planificada** |
| Integración y Flujo de Cupones (`ESC-30`–`32`, `ESC-74`, `D-19`, `CT-06/07`, `P-07`) | `plans/features/gestion_economica/02-integracion-cupones.md` | **planificada** |
| Pago Particular Simulado, Instancias y Canje (`V04`, `O26`, `ESC-12`, `ESC-33`, `ESC-58`, `ESC-59`, `ESC-60`, `ESC-63`, `ESC-69`, `D-16`, `P-10`) | `plans/features/gestion_economica/03-pago-simulado-registro-financiero.md` | **planificada** |
| Conexión Frontend de las 4 Pantallas (`WBS 2.6.4`, `exoma-ux-ui`, `ninja-react-contract`) | `plans/features/gestion_economica/04-frontend-gestion-economica.md` | **planificada** |
| Extensión Mercado Pago Checkout Pro Sandbox + ARCA Homologación (`HU-ECO-01`, `HU-ECO-02`, desacoplada del baseline) | `plans/features/gestion_economica/05-extension-mercadopago-arca.md` | **implementada** |
| Pago con tarjeta simulada en cuotas y Factura C ARCA (`V04`, `ESC-12`, `O26`, `D-16`, `P-10`, `CT-07`) | `plans/features/gestion_economica/06-pago-tarjeta-simulada.md` | **implementada** |

---

## Checklist de pasos (resumen por feature)

### Feature 1 — Presupuestos y Obras Sociales ✅ **COMPLETADA**
*Ver `plans/features/gestion_economica/01-presupuestos-obras-sociales.md` para detalle completo.*
- [x] Backend: schemas `PresupuestoOut`, `EmitirPresupuestoIn`, `ObraSocialCatalogoOut`, `AutorizacionIn`, `AutorizacionOut`, `AutorizacionDecisionIn`.
- [x] Backend: services `emitir_presupuesto()` (`modalidad_economica="particular"` — valores dominio: `"particular"`/`"obra_social"`), `obtener_presupuesto()`, `listar_obras_sociales_catalogo()`, `registrar_decision_autorizacion()` (**asigna `estudio.id_obra_social` y `modalidad_economica="obra_social"` + `save()` ANTES de `_registrar_cobertura()`**), `listar_autorizaciones()`.
- [x] Backend: controller `POST /api/presupuestos/emitir` (ADMIN), `GET /api/presupuestos/{estudio_id}` (PACIENTE, ADMIN), `GET /api/obras-sociales` (PACIENTE, ADMIN — proxy a integración), `POST /api/autorizaciones` (ADMIN), `GET /api/autorizaciones` (ADMIN).
- [x] Backend: tests en `gestion_economica/tests.py` (emisión, consulta, catálogo OS, decisión Autorizada/Rechazada, `_registrar_cobertura` invocado en Autorizada con precondición `estudio.id_obra_social_id`, 403 rol, 422 validación, CSRF, idempotencia de decisión).
- [x] Frontend: `types/index.ts` espejo schemas backend (`camelCase`).
- [x] Frontend: `services/gestionEconomica.ts` → `emitirPresupuesto()`, `obtenerPresupuesto()`, `listarObrasSociales()`, `registrarAutorizacion()`, `listarAutorizaciones()`.
- [x] Frontend: `hooks/useGestionEconomica.ts` → wrappers con `useAuth`.
- [x] Frontend: `Admin_Presupuestos.tsx` → conectar tabla pendientes + formulario emisión + tabla autorizaciones (botones Autorizada/Rechazada) a endpoints reales.
- [x] Frontend: `Paciente_Presupuesto.tsx` → conectar consulta presupuesto + catálogo OS + mostrar estado autorización (sin botón "Solicitar cobertura" — D-25) + reclamo informativo (D-20, P-25); **sección cupón como placeholder tipado hasta Features 2–3**.

### Feature 2 — Integración y Flujo de Cupones ✅ **COMPLETADA**
*Ver `plans/features/gestion_economica/02-integracion-cupones.md` para detalle completo.*
- [x] Migración: agregar `fecha_vencimiento = models.DateTimeField(default=default_vencimiento_cupon)` (**callable nombrada** `default_vencimiento_cupon() -> timezone.now() + timedelta(days=30)`, nunca expresión evaluada al importar) y `estado` (`CharField`, choices=`disponible`/`medico`/`paciente`/`usado`, default=`disponible`) a `Cupon`.
- [x] Backend (integración): reescribir `sistema/app/integraciones/vouchers/cliente_http.py` al contrato real Grupo 4 (`CUPONES-API.md`): `GET /cupones`, `POST /generar_cupones_gerencia`, `POST /asignar_cupon_a_medico`, `POST /asignar_cupon_a_paciente`, `POST /canjear_cupon` con header `X-API-Key`.
- [x] Backend (integración): actualizar `protocolo.py` para exponer operaciones de dominio del core (crear lote, asignar a médico, asignar a paciente, validar para canje, canjear) que mapeen a endpoints reales.
- [x] Backend (integración): actualizar `stub.py` para simular estados `disponible`→`medico`→`paciente`→`usado`, vencimiento 30 días, `409` si paciente ya tuvo cupón en grupo, thread-safe.
- [x] Backend: schemas `CuponLoteIn`, `CuponLoteOut`, `CuponAsignarMedicoIn` (**sin `codigo`**, viene en path), `CuponAsignarPacienteIn` (**sin `codigo`**, viene en path), `CuponValidarOut`, `CuponCanjearIn`, `CuponOut`.
- [x] Backend: services `crear_cupones_gerencia()`, `asignar_cupon_a_medico(codigo, payload)`, `asignar_cupon_a_paciente(codigo, payload)`, `validar_cupon_para_canje()`, `canjear_cupon()`, `listar_cupones_medico()`, `listar_cupones_gerente()` — todos con `@transaction.atomic` + `select_for_update()` para CT-06/07.
- [x] Backend: controller `POST /api/cupones/gerencia` (GERENTE), `POST /api/cupones/{codigo}/asignar-medico` (GERENTE, body solo `gerente_id`+`medico_id`), `POST /api/cupones/{codigo}/asignar-paciente` (MEDICO, body solo `medico_id`+`paciente_id`), `POST /api/cupones/{codigo}/validar` (PACIENTE/MEDICO), `POST /api/cupones/{codigo}/canjear` (PACIENTE — internamente llamado al pagar), `GET /api/cupones/medico` (MEDICO), `GET /api/cupones/gerente` (GERENTE).
- [x] Backend: tests en `integraciones/tests.py` (MockTransport para HTTP real: lote, asignar médico, asignar paciente, canjear, 409, 404, 401) y `gestion_economica/tests.py` (servicios con integración mockeada, concurrencia `select_for_update`).
- [x] Frontend: `types/index.ts` espejo schemas cupones.
- [x] Frontend: `services/gestionEconomica.ts` → funciones cupones.
- [x] Frontend: `Gerente_Cupones.tsx` → conectar crear lote + tabla cupones (estados reales, vigencia, acción Reasignar = cambiar médico).
- [x] Frontend: `Medico_Cupones.tsx` → conectar tabla cupones asignados + formulario asignar a paciente (reduce disponibilidad real).

### Feature 3 — Pago Particular Simulado, Instancias y Canje ✅ **COMPLETADA**
*Ver `plans/features/gestion_economica/03-pago-simulado-registro-financiero.md` para detalle completo.*
- [x] Backend: schemas `PagoIn`, `PagoOut`, `PagoConCuponIn`, `RegistroFinancieroOut`.
- [x] Backend: services `registrar_pago_particular()` (**atómico**: si `cupon_codigo` en payload, valida + canjea integración + actualiza `cupon.estado="usado"` + crea `Pago(id_cupon=cupon)` + `_registrar_pago()` en misma `@transaction.atomic`), `aplicar_cupon_a_pago()` (endpoint auxiliar para pago sin cupón previo), `obtener_pagos_estudio()`, `obtener_registro_financiero()`.
- [x] Backend: controller `POST /api/pagos` (PACIENTE, body incluye `cupon_codigo` opcional), `POST /api/pagos/{pago_id}/aplicar-cupon` (PACIENTE, auxiliar), `GET /api/pagos/estudio/{estudio_id}` (PACIENTE, ADMIN), `GET /api/registros-financieros/{estudio_id}` (ADMIN).
- [x] Backend: tests `gestion_economica/tests.py` (pago sin cupón, **pago con cupón atómico en una request**, cupón vencido → 422 sin crear Pago, cupón ya usado → 409, cupón ajeno → 403, `_registrar_pago` idempotente, `RegistroFinanciero` inmutable, nueva instancia tras >5 inasistencias conserva pago anterior).
- [x] Frontend: `types/index.ts` espejo schemas pagos.
- [x] Frontend: `services/gestionEconomica.ts` → `registrarPago()`, `aplicarCuponAPago()`, `obtenerPagos()`, `obtenerRegistroFinanciero()`.
- [x] Frontend: `Paciente_Presupuesto.tsx` → botón "Pagar (simulado)" llama `POST /api/pagos` con `cupon_codigo` si checkbox marcado; **un solo request atómico**; mostrar aviso si existe pago previo conservado (D-16).

### Feature 4 — Conexión Frontend de las 4 Pantallas ✅ **COMPLETADA**
*Ver `plans/features/gestion_economica/04-frontend-gestion-economica.md` para detalle completo.*
- [x] `Admin_Presupuestos.tsx`: tabla pendientes (GET /presupuestos/estudios-creados o reusar endpoint estudios), formulario emisión (POST /presupuestos/emitir), tabla autorizaciones con botones Autorizada/Rechazada (POST /autorizaciones), catálogo OS en select (GET /obras-sociales).
- [x] `Paciente_Presupuesto.tsx`: GET /presupuestos/{estudio_id} carga presupuesto; GET /obras-sociales para catálogo (solo lectura); mostrar decisión registrada (Autorizada/Rechazada) desde GET /autorizaciones/{estudio_id}; **quitar botón "Solicitar cobertura"** (D-25); reclamo informativo D-20/P-25 sin carga de archivos; pago con/sin cupón conectado a endpoints reales; nuevo endpoint `GET /cupones/paciente` para cupón asignado.
- [x] `Gerente_Cupones.tsx`: POST /cupones/gerencia (crear lote), GET /cupones/gerente (tabla con estado, vigencia, médico, paciente), POST /cupones/{codigo}/asignar-medico (Reasignar).
- [x] `Medico_Cupones.tsx`: GET /cupones/medico (tabla cupones asignados al médico), POST /cupones/{codigo}/asignar-paciente (formulario asignar).
- [x] Verificación: `npm run build && npm run lint && npm run typecheck` OK.
- [x] Verificación: `poetry run python manage.py test gestion_economica --settings=config.test_settings` OK.

### Feature 5 — Extensión Mercado Pago / ARCA (desacoplada) ✅ **IMPLEMENTADA**
*Ver `plans/features/gestion_economica/05-extension-mercadopago-arca.md` para detalle completo.*
- [x] HU-ECO-01: `POST /api/gestion-economica/pagos/mercadopago/preferencia` (crea preferencia MP Sandbox por neto con cupón opcional + cuotas), `POST /api/gestion-economica/pagos/mercadopago/webhook` (público, valida firma/consulta API MP, idempotente, canjea cupón si aplica, crea `Pago` con `origen="mercadopago"` y `cuotas`, invoca `_registrar_pago()`, habilita turno), `POST /api/gestion-economica/pagos/mercadopago/confirmar-retorno` (confirma retorno desde frontend). Tests con `responses`/`httpx.MockTransport` + `ngrok` local. 58 tests OK.
- [x] HU-ECO-02: `services_facturacion.py` implementado (`emitir_comprobante_pago` idempotente con `select_for_update`, stub por defecto, `HttpFacturacionARCA` WSAA+WSFEv1 en homologación). `ComprobanteARCA` modelo con datos reales de emisor (`settings.ARCA_CUIT`) y receptor (DNI/CUIT del paciente). Endpoints `GET /pagos/{id}/comprobante-arca` y `POST /pagos/{id}/comprobante-arca/reintentar`. Management command `reintentar_facturacion_arca`. Modal fiscal en frontend con QR RG 4892, impresión A4 hoja única, datos reales emisor/receptor.

---

## Archivos que toca (consolidado único)

### Backend — Core `gestion_economica`
- `sistema/app/gestion_economica/schemas.py` — **NUEVO**: todos los schemas request/response
- `sistema/app/gestion_economica/services.py` — **REEMPLAZAR** `placeholder()` por servicios de dominio completos
- `sistema/app/gestion_economica/controller.py` — **REEMPLAZAR** router vacío por endpoints completos
- `sistema/app/gestion_economica/tests.py` — **AMPLIAR** tests existentes (3 actuales → ~50 objetivo)
- `sistema/app/gestion_economica/integridad.py` — ya existe (`_registrar_pago`, `_registrar_cobertura`), no tocar salvo bug
- `sistema/app/gestion_economica/models.py` — migración para `Cupon.fecha_vencimiento`, `Cupon.estado`
- `sistema/app/gestion_economica/migrations/0003_cupon_vencimiento_estado.py` — **NUEVO** (makemigrations)

### Backend — Integración `vouchers`
- `sistema/app/integraciones/vouchers/protocolo.py` — adaptar operaciones de dominio a contrato real
- `sistema/app/integraciones/vouchers/cliente_http.py` — **REESCRIBIR** completamente al contrato Grupo 4
- `sistema/app/integraciones/vouchers/stub.py` — actualizar estados cadena + vencimiento 30d + 409 paciente duplicado
- `sistema/app/integraciones/tests.py` — tests HTTP MockTransport para nuevo cliente vouchers

### Backend — Integración `obras_sociales` (solo catálogo, ya implementado)
- `sistema/app/integraciones/obras_sociales/` — **NO TOCAR** (catálogo ya OK, D-25 no expone más)

### Frontend
- `sistema/frontend/src/types/index.ts` — agregar tipos `Presupuesto`, `ObraSocialCatalogo`, `Autorizacion`, `Cupon*`, `Pago*`, `RegistroFinanciero`
- `sistema/frontend/src/services/gestionEconomica.ts` — **NUEVO** servicio API completo
- `sistema/frontend/src/hooks/useGestionEconomica.ts` — **NUEVO** hook con `useAuth`
- `sistema/frontend/src/pages/admin/Presupuestos.tsx` — conectar a endpoints reales
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx` — conectar a endpoints reales + quitar botón "Solicitar cobertura"
- `sistema/frontend/src/pages/gerente/Cupones.tsx` — conectar a endpoints reales
- `sistema/frontend/src/pages/medico/Cupones.tsx` — conectar a endpoints reales

---

## Cómo se verifica

- **Build y lint:** `npm run build` (sin errores), `npm run lint` (sin warnings bloqueantes), `npm run typecheck` (TypeScript confirmado)
- **Tests backend:** `poetry run python manage.py test gestion_economica integraciones --settings=config.test_settings` (TestCase + ninja.testing.TestClient) — cubrir:
  - Feature 1: emisión/consulta presupuesto, catálogo OS, decisión Autorizada/Rechazada, `_registrar_coverage` invocado, 403/422/CSRF
  - Feature 2: integración vouchers HTTP (MockTransport: lote, asignar médico, asignar paciente, canjear, 409, 404, 401), servicios cupones con concurrencia `select_for_update`
  - Feature 3: pago sin/ con cupón, validaciones cupón (vencido, usado, ajeno), `_registrar_pago` idempotente, `RegistroFinanciero` inmutable, nueva instancia >5 inasistencias
- **Checklist endpoints:** `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo para cada endpoint nuevo
- **Verificación manual frontend:** `npm run dev` + `poetry run python manage.py runserver` (SQLite) → recorrer las 4 pantallas comparando con `.dc.html` del prototipo
- **Revisión:** `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`
- **Criterios:** `sistema/app/docs/guias/revision.md`

---

## Notas

- **TypeScript:** confirmado en Fase 4 → usar TypeScript estricto (`tsconfig.app.json` con `verbatimModuleSyntax: false`).
- **Contratos API:** `ninja-react-contract`: schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **Error handling:** `api-error-handling`: `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.
- **Tests:** `pytest-ninja`: `django.test.TestCase` + `ninja.testing.TestClient`, `poetry run python manage.py test --settings=config.test_settings`.
- **Integración Obras Sociales:** Solo catálogo (`GET /obras-sociales` proxy). **NO implementar** `POST /solicitudes`, simulaciones, demandas (D-25, P-32). El % de cobertura se guarda como dato informado **sin aplicarlo** (P-06).
- **Integración Cupones:** Contrato real Grupo 4 (`CUPONES-API.md`, Edge Function `cupones-api`, header `X-API-Key`, sin `p_grupo_id` ni Bearer). Estados: `disponible` → `medico` → `paciente` → `usado`. Vencimiento 30 días. `409` si paciente ya tuvo cupón en el grupo. Mapear operaciones de dominio del core (lote, asignar, validar, canjear) a endpoints reales.
- **Cupones CT-06/07:** `@transaction.atomic` + `select_for_update()` en servicios de asignación/canje para no superar disponibilidad ni asignar dos veces la misma unidad.
- **Pago y RegistroFinanciero:** Cada operación confirmada invoca `_registrar_pago()` (inmutable, O26). `Pago.id_cupon` OneToOne (UNIQUE → CT-07: un cupón se aplica a lo sumo 1 vez). Nueva instancia de pago tras >5 inasistencias (D-16) conserva `Pago` anterior intacto (sin `update`/`delete` de QuerySet).
- **Frontend `Paciente_Presupuesto`:** Eliminar botón "Solicitar cobertura" (D-25: Administrativo registra decisión). Mostrar estado autorización cargado por Admin. Distinguir "Cupón asignado por mi médico" (info) vs "Aplicar cupón al pago" (canje real). Aviso si existe pago previo conservado (D-16).
- **Feature 5 (implementada):** `HU-ECO-01` (Mercado Pago Checkout Pro Sandbox + cuotas) y `HU-ECO-02` (ARCA Factura C con QR RG 4892) son extensiones optativas **desacopladas del baseline** de la Fase 08. Implementadas y verificadas: 58 tests OK, frontend build/typecheck OK. Requieren credenciales propias en `.env` con `stub` por defecto en tests.
- [ ] **Trabajo futuro (fuera de alcance de esta rama):** Checkout de pago particular con tarjeta simulada en cuotas (flujo directo sin redirección a MP Sandbox).
- **Mercado Pago USD→ARS:** `Presupuesto` en USD; conversión a ARS para `unit_price` usando cotización `.env` `MERCADOPAGO_USD_ARS_RATE` (fija en Sandbox) o API BCRA (CT). Guardar `importe_neto_usd`, `importe_neto_ars`, `cotizacion_usd_ars` en `MPPreference`.
- **ARCA Python 3.14:** NO `pyafipws`. Usar `httpx` + `zeep` + `cryptography` (SOAP) o cliente REST `arca.api.com.ar`. `Concepto=2` (Servicios) con `FchServDesde`/`FchServHasta`/`FchVtoPago` validados con `arca-docs` MCP.

---

## Cierre de seguimiento

- [x] Documentación e índice global actualizados con evidencia (`sistema/app/docs/README.md`, `sistema/app/plans/plan-global-implementacion.md`)
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos