# Plan — Extensión Mercado Pago Checkout Pro Sandbox + ARCA Homologación (Feature 5)

**Fase:** 08

**Objetivo:** Implementar dos historias de usuario **desacopladas del baseline** de la Fase 08 como extensiones optativas:
- **HU-ECO-01 (Mercado Pago Checkout Pro Sandbox con cuotas):** Endpoint `POST /api/gestion-economica/pagos/mercadopago/preferencia` (crea preferencia en MP Sandbox por el neto con cupón opcional y cuotas habilitadas; **valida D-32 bloqueo si solicitud pendiente/reclamo en curso, y aplica D-36 cálculo % OS primero luego cupón**) + endpoint público webhook `POST /api/gestion-economica/pagos/mercadopago/webhook` (valida por firma/consulta a API MP, idempotente, **usa el importe ya calculado en la preferencia — no vuelve a aplicar D-36 ni valida D-32 porque el pago ya fue cobrado**; canjea cupón si aplica, crea `Pago` con `origen="mercadopago"` y `cuotas`, invoca `_registrar_pago()` y habilita turno). + endpoint `POST /api/gestion-economica/pagos/mercadopago/confirmar-retorno` (confirma retorno desde frontend). Probado en local con stubs y mockeado en `pytest`.
- **HU-ECO-02 (Facturación electrónica ARCA en Homologación y stub):** Servicio `services_facturacion.py` ejecutado **post-pago sin revertir el cobro ante error externo**, con adaptador `stub` por defecto en tests/sin credenciales y emisión real en homologación cuando `.env` tenga certificados/API key configurados. Incluye `ComprobanteARCA` modelo, endpoints de detalle y reintento, management command, modal fiscal en frontend con QR RG 4892 e impresión A4 hoja única.

**Análisis:** Extensiones implementadas y verificadas para validar integración con pasarela de pagos (MP) y facturación electrónica argentina (ARCA/AFIP). **No bloquean el cierre de la Fase 08** (baseline = pago simulado Feature 3). Requieren credenciales propias en `.env` (`MERCADOPAGO_ACCESS_TOKEN`, `MERCADOPAGO_PUBLIC_KEY`, `ARCA_CERT`, `ARCA_KEY`, `ARCA_CUIT`, `ARCA_HOMOLOGACION_URL`). Adaptador `stub` por defecto en `config/test_settings.py`.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** IMPLEMENTADO Y VERIFICADO (extensión desacoplada, baseline intacto)

## Checklist de pasos

### HU-ECO-01 — Mercado Pago Checkout Pro Sandbox

#### Variables de entorno (`.env.example` + `.env` local)
- [x] `MERCADOPAGO_ACCESS_TOKEN=` (Access Token de credenciales MP Sandbox)
- [x] `MERCADOPAGO_PUBLIC_KEY=` (Public Key para frontend)
- [x] `MERCADOPAGO_WEBHOOK_SECRET=` (Secret para validar firma `x-signature` en webhook)
- [x] `MERCADOPAGO_SANDBOX=true` (forzar sandbox)
- [x] `MERCADOPAGO_CUOTAS_MAX=12` (máximo cuotas habilitadas)
- [x] `MERCADOPAGO_USD_ARS_RATE` (cotización USD→ARS, default 1000)

#### Backend — Schemas (`sistema/app/gestion_economica/schemas.py`)
- [x] `MPPreferenciaIn`: `id_estudio: int`, `cupon_codigo: str | None`, `cuotas: int` (1–`MERCADOPAGO_CUOTAS_MAX`, default 1).
- [x] `MPPreferenciaOut`: `preference_id: str`, `init_point: str` (URL checkout Sandbox), `sandbox_init_point: str`.
- [x] `MPWebhookIn`: `action: str`, `api_version: str`, `data: {id: str}`, `date_created: str`, `id: int`, `live_mode: bool`, `type: str`, `user_id: int`.
- [x] `PagoMPOut`: extiende `PagoOut` con `cuotas: int`, `mp_preference_id: str`, `mp_payment_id: str | None`.
- [x] `ComprobanteARCAOut`: `estado`, `tipo_comprobante`, `punto_venta`, `numero_comprobante`, `cae`, `vencimiento_cae`, `importe_usd`, `cotizacion_usd`, `importe_ars`, `emisor_cuit`, `receptor_nombre`, `receptor_doc_tipo`, `receptor_doc_nro`.
- [x] `PagoOut.comprobante_arca: Optional[ComprobanteARCAOut] = None`.

#### Backend — Service MP (`sistema/app/gestion_economica/services_mercadopago.py`)
- [x] `crear_preferencia_mp(actor: Usuario, payload: MPPreferenciaIn) -> MPPreferenciaOut`: crea preferencia MP Sandbox, **valida D-32 (bloqueo si solicitud pendiente/reclamo en curso), aplica D-36 (cálculo % obra social primero, luego cupón sobre el resto)**, aplica cupón, conversión USD→ARS, guarda `MPPreference`.
- [x] `procesar_webhook_mp(payload: MPWebhookIn) -> bool`: idempotencia via `MPWebhookEvent`, valida firma o consulta API MP, crea `Pago`, `RegistroFinanciero`, `ComprobanteARCA`, actualiza `MPPreference`. **No valida D-32 (pago ya cobrado, no puede rechazarse) ni aplica D-36 de nuevo (usa el importe ya calculado en la preferencia).**
- [x] `confirmar_retorno_mp(...)`: confirma retorno de pago desde frontend, crea `Pago` y `ComprobanteARCA`.
- [x] Adaptador **stub** para tests/sin credenciales.

#### Backend — Modelos (`sistema/app/gestion_economica/models.py`)
- [x] `MPPreference(models.Model)`: `id_preferencia` PK, `id_estudio` FK, `preference_id`, `init_point`, `cuotas`, `cupon_codigo`, `importe_neto_usd`, `importe_neto_ars`, `cotizacion_usd_ars`, `estado`, `mp_payment_id`, `fecha_creacion`, `fecha_actualizacion`.
- [x] `MPWebhookEvent(models.Model)`: `mp_event_id` (str, unique), `payload` (JSONField), `procesado` (bool), `fecha_creacion`.
- [x] `ComprobanteARCA(models.Model)`: `id_comprobante` PK, `pago` OneToOne, `estudio` FK, `tipo_comprobante`, `punto_venta`, `numero_comprobante`, `cae`, `vencimiento_cae`, `importe_usd`, `cotizacion_usd`, `importe_ars`, `estado`, `respuesta_raw`, `intento_enviado`.
- [x] `FacturaEmitida` — mantenida como modelo legado (ya existía), complementada por `ComprobanteARCA`.

#### Backend — Servicio Facturación (`sistema/app/gestion_economica/services_facturacion.py`)
- [x] `emitir_comprobante_pago(pago: Pago) -> ComprobanteARCA`: idempotente en `transaction.atomic()` con `select_for_update()`, cálculo ARS desde `settings.MERCADOPAGO_USD_ARS_RATE`, fallback a stub si falta cert o modo != homologacion.
- [x] `StubFacturacionARCA`: CAE simulado 14 dígitos, número correlativo.
- [x] `HttpFacturacionARCA`: WSAA LoginCms + WSFEv1 SOAP, `DocTipo=80` (CUIT) / `96` (DNI) / `99` (Consumidor Final), `MonId=PES`, `MonCotiz=1`.
- [x] Factory `obtener_facturador_arca()`: lee `ARCA_MODO` → `stub` | `homologacion`.
- [x] Manejo de errores: `try/except` → `estado='pendiente_reintento'` → **NO reverting `Pago` ni `_registrar_pago`**.

#### Backend — Integración Post-Pago
- [x] `services.registrar_pago_particular`: emite `ComprobanteARCA` tras `_registrar_pago`.
- [x] `services_mercadopago.confirmar_retorno_mp` y `procesar_webhook_mp`: emiten `ComprobanteARCA` tras crear/actualizar `Pago`.

#### Backend — Controller (`sistema/app/gestion_economica/controller.py`)
- [x] `POST /pagos/mercadopago/preferencia` — PACIENTE, body `MPPreferenciaIn`, response `MPPreferenciaOut`. **Validaciones D-32 (bloqueo si solicitud pendiente/reclamo en curso) y D-36 (cálculo % OS primero, luego cupón) aplican solo aquí.**
- [x] `POST /pagos/mercadopago/webhook` — PÚBLICO, header `x-signature`, body `MPWebhookIn`, response `200 OK`. **Sin D-32 ni D-36 (pago ya cobrado; usa importe de la preferencia).**
- [x] `POST /pagos/mercadopago/confirmar-retorno` — confirma retorno desde frontend.
- [x] `GET /pagos/{id_pago}/comprobante-arca` — PACIENTE dueño / ADMINISTRATIVO.
- [x] `POST /pagos/{id_pago}/comprobante-arca/reintentar` — ADMINISTRATIVO.

#### Backend — Management Command
- [x] `sistema/app/gestion_economica/management/commands/reintentar_facturacion_arca.py`: reintenta comprobantes en estado `pendiente_reintento`.

#### Backend — Tests (`sistema/app/gestion_economica/tests.py` + `tests_mercadopago.py`)
- [x] `test_emision_arca_stub_al_registrar_pago_simulado`: emisión stub al registrar pago simulado.
- [x] `test_idempotencia_emision_arca`: no duplica `ComprobanteARCA` ni pide segundo CAE si se llama dos veces.
- [x] `test_tolerancia_falla_facturacion_arca`: estudio queda económicamente habilitado aunque falle emisión.
- [x] `test_serializacion_pago_incluye_comprobante_arca`: `GET /pagos/estudio/{id}` incluye `comprobante_arca`.
- [x] `test_serializacion_comprobante_arca_con_datos_reales_paciente`: paciente con DNI serializa nombre real y documento.
- [x] `test_bloqueo_mp_preferencia_solicitud_pendiente`: `POST /pagos/mercadopago/preferencia` con solicitud pendiente → 409 (D-32, solo en crear preferencia).
- [x] `test_calculo_mp_os_primero_luego_cupon`: preferencia MP con OS 80% + cupón 50% → importe neto = 500*0.2*0.5 = 50 (D-36, solo en crear preferencia).
- [x] `tests_mercadopago.py` adaptados a `ComprobanteARCA` (reemplaza `FacturaEmitida`).
- [x] `test_webhook_mp_sin_validacion_d32`: webhook no valida D-32 ni reaplica D-36 (pago ya cobrado).

#### Frontend — Integración MP + ARCA
- [x] `types/index.ts`: `ComprobanteARCAOut` con `emisor_cuit`, `receptor_nombre`, `receptor_doc_tipo`, `receptor_doc_nro`; `Pago.comprobante_arca`.
- [x] `services/gestionEconomica.ts`: `crearPreferenciaMP()`, `obtenerPagos()`.
- [x] `hooks/useGestionEconomica.ts`: `useCrearPreferenciaMP()`, `useObtenerPagos()`.
- [x] `Paciente_Presupuesto.tsx`: opción "Pagar con Mercado Pago (Sandbox)" → `window.location.href = res.init_point`; modal "Ver comprobante" con Factura C oficial (QR RG 4892, CAE, vencimiento, datos emisor/receptor, `@media print` hoja única A4); alerta de confirmación en pantalla tras pago; auto-refresco de listados de pagos.

---

## Trabajo futuro (fuera del alcance de esta rama)

- [ ] **Checkout de pago particular con tarjeta simulada en cuotas:** flujo de pago directo con tarjeta de prueba simulada (sin redirección a MP Sandbox) que permita seleccionar cuotas y procese el cobro localmente. Actualmente se usa Checkout Pro con redirección a MP Sandbox; el checkout directo con tarjeta simulada se deja como mejora futura.

---

## Archivos que toca

### HU-ECO-01 (Mercado Pago)
- `sistema/app/gestion_economica/models.py` (+ `MPPreference`, `MPWebhookEvent`, `ComprobanteARCA`, migración `0006_add_comprobante_arca`)
- `sistema/app/gestion_economica/schemas.py` (schemas MP + ARCA)
- `sistema/app/gestion_economica/services_mercadopago.py` (endpoints MP)
- `sistema/app/gestion_economica/services_facturacion.py` (emitir_comprobante_pago, stub + Http)
- `sistema/app/gestion_economica/services.py` (hook post-pago → facturación)
- `sistema/app/gestion_economica/controller.py` (endpoints MP + ARCA)
- `sistema/app/gestion_economica/management/commands/reintentar_facturacion_arca.py` (NUEVO)
- `sistema/app/gestion_economica/tests.py` / `tests_mercadopago.py` (tests MP + ARCA)
- `sistema/frontend/src/types/index.ts`
- `sistema/frontend/src/services/gestionEconomica.ts`
- `sistema/frontend/src/hooks/useGestionEconomica.ts`
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx` (botón MP + modal comprobante ARCA)

### Configuración
- `sistema/app/.env.example` (variables MP + ARCA)
- `sistema/app/config/test_settings.py` (forzar `MERCADOPAGO_SANDBOX=true`, `ARCA_MODO=stub`)
- `sistema/app/docs/CONFIGURACION_MP_ARCA.md` (NUEVO)
- `README.md` (referencia a CONFIGURACION_MP_ARCA.md)

---

## Cómo se verifica

### HU-ECO-01 (Mercado Pago)
- Tests unitarios: `poetry run python manage.py test gestion_economica --settings=config.test_settings` (58 tests OK).
- Prueba manual con `ngrok`: `ngrok http 8000` → `.env` `MERCADOPAGO_WEBHOOK_URL=https://xxxx.ngrok-free.app/api/gestion-economica/pagos/mercadopago/webhook` → Paciente click "Pagar con MP" → redirige a Sandbox → paga con tarjeta de prueba → webhook recibe → `Pago` + `RegistroFinanciero` creados → turno habilitado.
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK.

### HU-ECO-02 (ARCA)
- Tests: stub emite factura, idempotencia, tolerancia a fallos, serialización con datos reales de paciente.
- Prueba manual homologación: `.env` `ARCA_MODO=homologacion` + cert/key válidos → pago → factura emitida en AFIP homologación → CAE consultable en `wswhomo`.

### General
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.
- **No bloquean Fase 08 baseline**: Features 1–4 son el alcance obligatorio; Feature 5 es extensión optativa.

---

## Notas

- **Desacopladas del baseline:** Feature 5 **no es requisito** para cerrar Fase 08. Se planifica aparte para no bloquear. El baseline = Features 1–4 (pago simulado, cupones, presupuestos, frontend conectado).
- **Mercado Pago Sandbox:** Usar tarjetas de prueba MP (aprobado: `5031 7557 3453 0604`, rechazado: `5031 7557 3453 0612`). Cuotas: habilitar hasta 12 en preferencia.
- **Webhook idempotencia:** `MPWebhookEvent.mp_event_id` unique → `get_or_create` evita doble procesamiento. MP reintenta si no recibe 200 en < 22s → **siempre retornar 200 OK** rápido, procesar en background si hace falta (CT: `celery`/`django-q` fuera de alcance, procesar sincrónico pero rápido).
- **ARCA WSFEv1:** Consultar `arca-docs` MCP (disponible en entorno) para códigos exactos de `FECAESolicitar`, tipos de comprobante, documentos, IVA. No inventar estructura SOAP.
- **D-32 (bloqueo pagos):** valida solo al crear la preferencia MP (`POST /pagos/mercadopago/preferencia`). El webhook **no** valida D-32 porque el pago ya fue cobrado y no puede rechazarse.
- **D-36 (cálculo importe):** se aplica al crear la preferencia MP (% OS primero, luego cupón). El webhook usa el importe ya calculado y guardado en `MPPreference`, no reaplica D-36.
- **Facturación no revierte cobro:** Regla de negocio crítica — error en AFIP/ARCA **no anula** `Pago` confirmado ni `_registrar_pago()`. `ComprobanteARCA.estado="pendiente_reintento"` + alerta Admin para reintento manual.
- **Stubs por defecto:** `config/test_settings.py` fuerza `MERCADOPAGO_SANDBOX=true`, `ARCA_MODO=stub`. Tests no llaman a red real.
- **ninja-react-contract:** schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **api-error-handling:** `api.ts` centraliza 401/403/422. Webhook MP es público (sin auth).

---

## Cierre de seguimiento

- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
- [x] Marcar Feature 5 como **opcional/desacoplada** en `plan-global-implementacion.md`.
- [x] revisor-backend APROBADO
- [x] revisor-calidad APROBADO
