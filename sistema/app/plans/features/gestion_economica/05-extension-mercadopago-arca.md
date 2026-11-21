# Plan — Extensión Mercado Pago Checkout Pro Sandbox + ARCA Homologación (Feature 5)

**Fase:** 08

**Objetivo:** Implementar dos historias de usuario **desacopladas del baseline** de la Fase 08 como extensiones optativas:
- **HU-ECO-01 (Mercado Pago Checkout Pro Sandbox con cuotas):** Endpoint `POST /api/pagos/mercadopago/preferencia` (crea preferencia en MP Sandbox por el neto con cupón opcional y cuotas habilitadas) + endpoint público webhook `POST /api/pagos/mercadopago/webhook` (valida por firma/consulta a API MP, idempotente, canjea cupón si aplica, crea `Pago` con `origen="mercadopago"` y `cuotas`, invoca `_registrar_pago()` y habilita turno). Probado en local con `ngrok` y mockeado en `pytest`.
- **HU-ECO-02 (Opcional — Facturación electrónica ARCA en Homologación):** Servicio desacoplado `services_facturacion.py` (consultar `arca-docs` MCP para códigos `WSFEv1` reales) ejecutado **post-pago sin revertir el cobro ante error externo**, con adaptador `stub` por defecto en tests/sin credenciales y emisión real en homologación cuando `.env` tenga certificados/API key configurados.

**Análisis:** Extensiones solicitadas por el usuario para validar integración con pasarela de pagos real (MP) y facturación electrónica argentina (ARCA/AFIP). **No bloquean el cierre de la Fase 08** (baseline = pago simulado Feature 3). Requieren credenciales propias en `.env` (`MERCADOPAGO_ACCESS_TOKEN`, `MERCADOPAGO_PUBLIC_KEY`, `ARCA_CERT`, `ARCA_KEY`, `ARCA_CUIT`, `ARCA_HOMOLOGACION_URL`). Adaptador `stub` por defecto en `config/test_settings.py`.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** APROBADO (extensión desacoplada, baseline intacto)

## Checklist de pasos

### HU-ECO-01 — Mercado Pago Checkout Pro Sandbox

#### Variables de entorno (`.env.example` + `.env` local)
- [ ] `MERCADOPAGO_ACCESS_TOKEN=` (Access Token de credenciales MP Sandbox)
- [ ] `MERCADOPAGO_PUBLIC_KEY=` (Public Key para frontend)
- [ ] `MERCADOPAGO_WEBHOOK_SECRET=` (Secret para validar firma `x-signature` en webhook)
- [ ] `MERCADOPAGO_SANDBOX=true` (forzar sandbox)
- [ ] `MERCADOPAGO_CUOTAS_MAX=12` (máximo cuotas habilitadas)

#### Backend — Schemas (`sistema/app/gestion_economica/schemas.py`)
- [ ] `MPPreferenciaIn`: `id_estudio: int`, `cupon_codigo: str | None`, `cuotas: int` (1–`MERCADOPAGO_CUOTAS_MAX`, default 1).
- [ ] `MPPreferenciaOut`: `preference_id: str`, `init_point: str` (URL checkout Sandbox), `sandbox_init_point: str`.
- [ ] `MPWebhookIn`: `action: str`, `api_version: str`, `data: {id: str}`, `date_created: str`, `id: int`, `live_mode: bool`, `type: str`, `user_id: int`.
- [ ] `PagoMPOut`: extiende `PagoOut` con `cuotas: int`, `mp_preference_id: str`, `mp_payment_id: str | None`.

#### Backend — Service MP (`sistema/app/gestion_economica/services_mercadopago.py` — NUEVO MÓDULO)
- [ ] `crear_preferencia_mp(actor: Usuario, payload: MPPreferenciaIn) -> MPPreferenciaOut`:
  - `requiere_rol(actor, PACIENTE)` + pertenencia.
  - Obtiene `Estudio` + `Presupuesto` → `importe_neto_usd` (aplica cupón si `cupon_codigo` válido: llama `validar_cupon_para_canje`, calcula descuento).
  - **Conversión USD → ARS**: usa cotización configurada (`.env` `MERCADOPAGO_USD_ARS_RATE` o consulta API BCRA `https://api.bcra.gob.ar/estadisticas/v2.0/dolar` — CT: rate fijo en `.env` para Sandbox, ej. `MERCADOPAGO_USD_ARS_RATE=1000`). `importe_neto_ars = importe_neto_usd * rate`.
  - Crea preferencia MP SDK (`mercadopago.SDK`): `items=[{"title": f"Estudio Exoma {estudio_id}", "quantity": 1, "unit_price": float(importe_neto_ars), "currency_id": "ARS"}]`, `back_urls`, `notification_url` (webhook), `auto_return="approved"`, `payment_methods={"installments": cuotas}`.
  - Guarda `MPPreference` local (NUEVO MODELO: `id_preferencia`, `id_estudio`, `preference_id`, `init_point`, `cuotas`, `cupon_codigo`, `importe_neto_usd`, `importe_neto_ars`, `cotizacion_usd_ars`, `estado` `pendiente`/`aprobado`/`rechazado`).
  - Retorna `init_point` (sandbox) para redirigir al usuario.
- [ ] `procesar_webhook_mp(payload: MPWebhookIn) -> bool`:
  - **Idempotencia**: `MPWebhookEvent.objects.get_or_create(mp_event_id=payload.id)` → si ya existe, retorna `True` (ack 200).
  - Valida firma `x-signature` header vs `MERCADOPAGO_WEBHOOK_SECRET` (HMAC SHA256) **O** consulta API MP `GET /v1/payments/{data.id}` con Access Token.
  - Obtiene `payment_info` → `status` (`approved`/`rejected`/`pending`/`in_process`).
  - Busca `MPPreference` por `preference_id` (en `payment_info.metadata` o `external_reference`).
  - Si `status == "approved"`:
    - Si `cupon_codigo` en preferencia: llama `canjear_cupon(paciente_id, cupon_codigo)` (integración vouchers).
    - Crea `Pago` con `origen="mercadopago"`, `cuotas=payload.cuotas`, `mp_payment_id=payment_id`, `importe=importe_neto`.
    - Invoca `_registrar_pago(pago.id_pago)` → `RegistroFinanciero`.
    - Actualiza `MPPreference.estado = "aprobado"`, `mp_payment_id`.
    - Habilita turno (llama servicio Fase 9 — CT: evento de dominio).
  - Si `status == "rejected"`: `MPPreference.estado = "rechazado"`.
  - Retorna `True` (ack 200 a MP).
- [ ] Adaptador **stub** (`services_mercadopago_stub.py`): para tests/sin credenciales, simula preferencia `init_point="https://sandbox.mercadopago.com.ar/checkout/v1/redirect?pref_id=SIM-..."` y webhook acepta cualquier `payment_id` marcando `aprobado` si `live_mode=False`.

#### Backend — Modelos (`sistema/app/gestion_economica/models.py`)
- [ ] `MPPreference(models.Model)`: `id_preferencia` PK, `id_estudio` FK, `preference_id` (str, unique), `init_point` (str), `cuotas` (int), `cupon_codigo` (str, nullable), `importe_neto` (Decimal), `estado` (CharField choices `pendiente`/`aprobado`/`rechazado`), `mp_payment_id` (str, nullable), `fecha_creacion`, `fecha_actualizacion`.
- [ ] `MPWebhookEvent(models.Model)`: `mp_event_id` (str, unique), `payload` (JSONField), `procesado` (bool), `fecha_creacion` — para idempotencia webhook.

#### Backend — Controller (`sistema/app/gestion_economica/controller.py`)
- [ ] `POST /pagos/mercadopago/preferencia` — PACIENTE, body `MPPreferenciaIn`, response `MPPreferenciaOut`.
- [ ] `POST /pagos/mercadopago/webhook` — **PÚBLICO** (sin `django_auth`), header `x-signature`, body `MPWebhookIn`, response `200 OK` `{received: true}` (siempre 200 para no reintentos MP), logs internos.

#### Backend — Tests (`sistema/app/gestion_economica/tests.py` + `tests_mercadopago.py`)
- [ ] `test_crear_preferencia_mp_sin_cupon`: paciente, estudio → preferencia MP SDK mock → `init_point` sandbox válido.
- [ ] `test_crear_preferencia_mp_con_cupon`: cupón válido → `importe_neto` con descuento en preferencia.
- [ ] `test_webhook_mp_aprobado_idempotente`: dos webhooks mismo `payment_id` → segundo retorna 200 sin duplicar `Pago`/`RegistroFinanciero`.
- [ ] `test_webhook_mp_rechazado`: status `rejected` → no crea `Pago`, `MPPreference.estado=rechazado`.
- [ ] `test_webhook_firma_invalida`: header `x-signature` inválido → log warning, igual retorna 200 (MP no reintenta por 4xx).
- [ ] Mock: `mercadopago.SDK` mockeado con `responses`/`httpx.MockTransport`; `ngrok` URL en `.env` local para pruebas manuales.

#### Frontend — Integración MP
- [ ] `types/index.ts`: `MPPreferenciaPayload`, `MPPreferenciaResponse`.
- [ ] `services/gestionEconomica.ts`: `crearPreferenciaMP()`.
- [ ] `hooks/useGestionEconomica.ts`: `useCrearPreferenciaMP()`.
- [ ] `Paciente_Presupuesto.tsx`: nueva opción "Pagar con Mercado Pago (Sandbox)" → botón llama `crearPreferenciaMP` → `window.location.href = response.init_point` (redirige a checkout MP Sandbox). Al volver (back_urls), muestra estado según `MPPreference` consultado.

---

### HU-ECO-02 — Facturación Electrónica ARCA (WSFEv1) Homologación

#### Variables de entorno
- [ ] `ARCA_CERT=` (ruta certificado .crt)
- [ ] `ARCA_KEY=` (ruta clave privada .key)
- [ ] `ARCA_CUIT=` (CUIT emisor)
- [ ] `ARCA_HOMOLOGACION_URL=https://wswhomo.afip.gov.ar/wsfev1/service.asmx` (endpoint homologación)
- [ ] `ARCA_MODO=stub|homologacion` (default `stub`)

#### Backend — Servicio Facturación (`sistema/app/gestion_economica/services_facturacion.py` — NUEVO)
- [ ] `class FacturacionARCA(Protocol)`:
  - `emitir_factura(pago: Pago, paciente: Paciente, estudio: Estudio) -> FacturaResultado` — `cae`, `vto_cae`, `numero_comprobante`, `pdf_base64 | None`.
- [ ] `class StubFacturacionARCA`:
  - Simula CAE "12345678901234", `vto_cae` mañana, `numero_comprobante` secuencial, `pdf_base64` dummy.
  - Log: "STUB Factura ARCA emitida para Pago {pago_id}".
- [ ] `class HttpFacturacionARCA` (implementación real — **Python 3.14 compatible**):
  - **NO usar `pyafipws`** (incompatible con Python 3.14). Usar `httpx` + `zeep` (SOAP) + `cryptography` (firma X.509) **O** cliente REST `arca.api.com.ar` si disponible.
  - Consultar `arca-docs` MCP para códigos `WSFEv1` reales: `FECAESolicitar`, `FECompUltimoAutorizado`, `FEDummy`, `FEParamGetTiposCbte`, `FEParamGetTiposDoc`, `FEParamGetTiposIva`, etc.
  - Autenticación `WSAA`: `LoginTicket` (certificado `.crt` + clave `.key` → `cryptography.x509` + `private_key.sign`) → `Token` + `Sign` → headers SOAP/REST.
  - `emitir_factura`: **`Concepto=2` (Servicios)** con `FchServDesde`, `FchServHasta`, `FchVtoPago` (validar formato `YYYYMMDD` con `arca-docs` MCP). `CbteTipo=11` (Factura C), `DocTipo=96` (DNI paciente) / `80` (CUIT), `DocNro=paciente.dni`, `ImpTotal=importe_neto_ars`, `ImpNeto=importe_neto_ars`, `ImpIVA=0`, `ImpTrib=0`, `MonId=PES`, `MonCotiz=1`, `CbteDesde=CbteHasta=proximo_numero` (consulta `FECompUltimoAutorizado` + 1).
  - Retorna `FacturaResultado(cae, vto_cae, numero_comprobante, pdf_base64=None)` (PDF opcional con `config/pdf.py`).
- [ ] Factory `obtener_facturador_arca()`: lee `ARCA_MODO` → `stub` | `homologacion`.

#### Backend — Integración Post-Pago (no revertir cobro)
- [ ] En `services.py` (o signal/post_save de `Pago`): **tras crear `Pago` confirmado** (simulado, MP aprobado, cupón canjeado), llama `facturador = obtener_facturador_arca(); facturador.emitir_factura(pago, paciente, estudio)`.
- [ ] **Manejo de errores**: `try/except` → log error (`FacturacionARCAError`) → **NO lanzar excepción** → **NO revertir `Pago` ni `_registrar_pago`**. La facturación es obligación fiscal separada; error externo no anula cobro confirmado.
- [ ] Guardar `FacturaEmitida` (NUEVO MODELO): `id_factura`, `id_pago` (OneToOne), `cae`, `vto_cae`, `numero_comprobante`, `xml_request`, `xml_response`, `estado` (`emitida`/`error`), `fecha_creacion`.

#### Backend — Modelos (`sistema/app/gestion_economica/models.py`)
- [ ] `FacturaEmitida(models.Model)`: `id_factura` PK, `id_pago` OneToOne, `cae` (str), `vto_cae` (DateField), `numero_comprobante` (str), `xml_request` (TextField), `xml_response` (TextField), `estado` (choices `emitida`/`error`), `fecha_creacion`.

#### Backend — Tests
- [ ] `test_stub_facturacion_emitida`: pago creado → stub emite factura → `FacturaEmitida` creada con CAE simulado.
- [ ] `test_error_facturacion_no_revierte_pago`: `HttpFacturacionARCA` lanza excepción → `Pago` y `RegistroFinanciero` intactos, `FacturaEmitida.estado="error"`, log capturado.
- [ ] `test_modo_homologacion_requiere_credenciales`: sin `ARCA_CERT`/`KEY` en `.env` → factory devuelve stub + warning log.

#### Frontend — ARCA (opcional, solo visualización)
- [ ] `Admin_Presupuestos.tsx` o nueva `Admin_Facturas.tsx`: tabla `FacturaEmitida` con CAE, vencimiento, número, estado, link descargar PDF (si se genera).
- [ ] `Paciente_Presupuesto.tsx`: si `FacturaEmitida` existe para su pago, muestra "Factura electrónica emitida: CAE XXXX, Vto YYYY-MM-DD".

---

## Archivos que toca

### HU-ECO-01 (Mercado Pago)
- `sistema/app/gestion_economica/models.py` (+ `MPPreference`, `MPWebhookEvent`, migración)
- `sistema/app/gestion_economica/schemas.py` (schemas MP)
- `sistema/app/gestion_economica/services_mercadopago.py` (NUEVO)
- `sistema/app/gestion_economica/services_mercadopago_stub.py` (NUEVO)
- `sistema/app/gestion_economica/controller.py` (endpoints MP)
- `sistema/app/gestion_economica/tests.py` / `tests_mercadopago.py` (NUEVO)
- `sistema/frontend/src/types/index.ts`
- `sistema/frontend/src/services/gestionEconomica.ts`
- `sistema/frontend/src/hooks/useGestionEconomica.ts`
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx` (botón MP)

### HU-ECO-02 (ARCA)
- `sistema/app/gestion_economica/models.py` (+ `FacturaEmitida`, migración)
- `sistema/app/gestion_economica/services_facturacion.py` (NUEVO: Protocol + Stub + Http)
- `sistema/app/gestion_economica/services.py` (hook post-pago → facturación)
- `sistema/app/gestion_economica/tests.py` (tests facturación)
- `sistema/frontend/src/pages/admin/Presupuestos.tsx` o `Admin_Facturas.tsx` (NUEVO)
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx` (visualización factura)

### Configuración
- `sistema/app/.env.example` (variables MP + ARCA)
- `sistema/app/config/test_settings.py` (forzar `MERCADOPAGO_SANDBOX=true`, `ARCA_MODO=stub`)

---

## Cómo se verifica

### HU-ECO-01 (Mercado Pago)
- Tests unitarios: `poetry run python manage.py test gestion_economica.MercadoPagoTests --settings=config.test_settings` (mock SDK, webhook idempotente, cupón, cuotas).
- Prueba manual con `ngrok`: `ngrok http 8000` → `.env` `MERCADOPAGO_WEBHOOK_URL=https://xxxx.ngrok-free.app/api/pagos/mercadopago/webhook` → Paciente click "Pagar con MP" → redirige a Sandbox → paga con tarjeta de prueba → webhook recibe → `Pago` + `RegistroFinanciero` creados → turno habilitado.
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK.

### HU-ECO-02 (ARCA)
- Tests: `poetry run python manage.py test gestion_economica.FacturacionARCATests --settings=config.test_settings` (stub emite, error no revierte pago, homologación requiere credenciales).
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
- **Facturación no revierte cobro:** Regla de negocio crítica — error en AFIP/ARCA **no anula** `Pago` confirmado ni `_registrar_pago()`. `FacturaEmitida.estado="error"` + alerta Admin para reintento manual.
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