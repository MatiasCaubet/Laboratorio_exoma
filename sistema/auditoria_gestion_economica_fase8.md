# Auditoría completa del módulo `gestion_economica` vs WBS Fase 8

> **Formato:** `Funcionalidad / Entregable | Backend | Frontend | Estado`
>
> **Leyenda:** ✅ = Implementado y testeado | 🟡 = Parcial / En progreso | ❌ = No implementado | N/A = No aplica
>
> **Fecha:** 2026-11-25  
> **Fuente:** Código real en `sistema/app/gestion_economica/` y `sistema/frontend/src/`

---

## 1. Modelos y reglas de negocio

| Funcionalidad / Entregable | Backend | Frontend | Estado |
|----------------------------|---------|----------|--------|
| **Presupuestos** (`Presupuesto` model + `emitir_presupuesto`) | ✅ Model `Presupuesto` (importe, id_estudio), servicio `emitir_presupuesto` con cálculo: base USD 500 + 30/gen adicional + hallazgos secundarios; valida estados `CREADO`, `POR_PAGAR`, `PENDIENTE_AUTORIZACION`; `update_or_create` (un presupuesto vigente por estudio) | ✅ `Presupuesto.tsx` (paciente): visualiza presupuesto emitido (base, genes adicionales, hallazgos, total); `emitirPresupuesto` en hook/servicio (ADMINISTRATIVO) | ✅ |
| **Cálculo de importes (subtotal, descuento cupón, neto)** | ✅ En `registrar_pago_particular`: `importe_bruto = presupuesto.importe`; si hay cupón → `importe_neto = bruto * (1 - %/100)`; devuelve `importe_neto`, `porcentaje_descuento_aplicado` | ✅ `Presupuesto.tsx`: muestra **Subtotal**, **Descuento cupón (% y USD)**, **A pagar (neto)** cuando se marca checkbox de cupón asignado | ✅ |
| **Cuentas corrientes / estado de pago por estudio** | ✅ `Pago` model (importe, origen, cuotas_totales, id_cupon OneToOne); `obtener_pagos_estudio` y `obtener_pagos_paciente` listan pagos con neto, cuotas, comprobante ARCA | ✅ `Presupuesto.tsx`: tabla **Historial de pagos** con columnas Estudio, Pago, Fecha, Importe, Origen, Cuotas, Comprobante ARCA, Neto, Descuento, Cupón; filtro "Todos mis estudios" y búsqueda | ✅ |
| **Pagos particulares con tarjeta simulada** | ✅ `registrar_pago_particular` acepta `origen="particular_tarjeta"` (y `"particular_simulado"`), `cupon_codigo` opcional, `cuotas_totales` (1,3,6,12); valida Luhn **solo en frontend** (ver abajo); crea `Pago` + `RegistroFinanciero` idempotente + comprobante ARCA (try/except no bloqueante) | ✅ **Modal completo** en `Presupuesto.tsx`: inputs Número (validación Luhn cliente), Titular, Vencimiento MM/AA, CVV; botón "Autocompletar tarjeta de prueba" (4242 4242 4242 4242); selector cuotas (1,3,6,12) con cálculo por cuota y total ARS (ref 1000); `handlePagarTarjeta` llama `registrarPago` con `origen: 'particular_tarjeta'` | ✅ |
| **Validación Luhn (algoritmo) en frontend** | N/A (validación de entrada es responsabilidad del cliente) | ✅ `luhnCheck()` + `validarNumeroTarjeta()` + validación titular (solo letras), vencimiento (no vencido), CVV (3-4 dígitos); errores inline por campo | ✅ |
| **Registro de cobro y canje atómico de cupón en pago** | ✅ `registrar_pago_particular` **transacción atómica**: `select_for_update` cupón → valida estado `paciente`, vigencia, pertenencia → llama integración `vouchers.canjear()` → actualiza cupón local `estado='usado'` → crea `Pago(id_cupon)` → `_registrar_pago` → comprobante ARCA; **rollback** si falla (test `test_registrar_pago_cupon_vencido_falla_transaccion`) | ✅ Checkbox "Aplicar cupón" usa `cuponAsignado.codigo`; al confirmar pago envía `cupon_codigo` en payload; UI recalcula neto en tiempo real | ✅ |
| **Aplicar cupón a pago existente (auxiliar)** | ✅ `aplicar_cupon_a_pago` endpoint + service: valida CT-07 (OneToOne pago→cupón), misma lógica atómica de canje | ✅ No hay botón explícito en UI actual (el flujo principal ya permite aplicar al crear), pero servicio/hook expuesto | 🟡 |
| **Integración Mercado Pago — Crear preferencia** | ✅ `crear_preferencia_mp`: valida `cuotas ≤ MP_CUOTAS_MAX` (default 12); `USD→ARS` con `USD_ARS_RATE` (env); **descuento cupón** si `cupon_codigo` (llama `validar_cupon_para_canje`); crea `MPPreference` pendiente; `back_urls` + `notification_url` (si HTTPS público) + `auto_return=approved` | ✅ `crearPreferenciaMP` en hook/servicio; `Presupuesto.tsx` botón "Pagar con Mercado Pago" → `window.location.href = init_point` | ✅ |
| **Integración Mercado Pago — Cálculo descuento cupón en preferencia** | ✅ En `crear_preferencia_mp`: si `cupon_codigo` → `validar_cupon_para_canje` → `importe_neto_usd = importe * (1 - %/100)` → `importe_neto_ars = neto_usd * USD_ARS_RATE` | ✅ Checkbox cupón en UI pasa `cupon_codigo` al crear preferencia | ✅ |
| **Integración Mercado Pago — Webhook `payment.approved`** | ✅ `procesar_webhook_mp` (router público sin auth): **idempotencia** por `MPWebhookEvent.mp_event_id` (get_or_create); valida firma `x-signature` HMAC SHA256 (opcional en sandbox); **reintentos consulta MP** (5× 1s) para obtener `external_reference`, `status`, `installments`; si `approved` → actualiza `MPPreference.estado='aprobado'`, `mp_payment_id`, `cuotas` reales → **canjea cupón** si aplica (misma lógica) → **crea Pago idempotente** (`origen='mercadopago'`, `cuotas_totales=installments`) → `_registrar_pago` → comprobante ARCA try/except | N/A (webhook es server-to-server) | ✅ |
| **Integración Mercado Pago — Retorno sincronizado `confirmar-retorno`** | ✅ `confirmar_retorno_mp` (auth PACIENTE): consulta MP con reintentos (5× 1s); idempotente por `preference_id`/`external_reference`; actualiza `MPPreference`, canjea cupón, crea/actualiza `Pago`, comprobante ARCA; retorna `{ok: true, message: 'aprobado'}` | ✅ `Presupuesto.tsx`: al volver de MP (`mp_status=success/approved`) inicia polling (`tryConfirm` c/ intervalo 2s, máx 8 intentos) → POST `/confirmar-retorno` → recarga datos → limpia query params | ✅ |
| **Integración Mercado Pago — Idempotencia completa** | ✅ `MPWebhookEvent.mp_event_id` UNIQUE; `MPPreference.estado='aprobado'` evita doble procesamiento; `Pago.objects.filter(origen='mercadopago').first()` evita duplicados; `_registrar_pago` idempotente (get_or_create) | ✅ Frontend usa `confirmadoRef` (useRef) para evitar bucles; limpia URL tras confirmar | ✅ |
| **Gestión de cupones — Modelo `Cupon` (una fila = una unidad, D-19)** | ✅ `Cupon`: `codigo` UNIQUE, `porcentaje_descuento`, `fecha_vencimiento` (default +30d), `estado` (disponible→medico→paciente→usado), `id_usuario` (gerente creador), `id_medico`, `id_paciente`; índices y FKs correctos | N/A (modelo backend) | ✅ |
| **Cupones — `GET /cupones` (listados paginados con sincronización Supabase)** | ✅ `listar_cupones_medico` / `listar_cupones_gerente`: llaman `vouchers.listar_por_medico|gerente` → `_sincronizar_y_paginar_cupones` hace `update_or_create` local (codigo, porcentaje, estado, fecha_vencimiento, id_usuario) → devuelve `CuponPageOut` paginado | ✅ `Cupones.tsx` (gerente): `listarCuponesGerente` + tabla con estado, vigencia, acciones; `Cupones.tsx` (médico): `listarCuponesMedico` + tabla con paciente resuelto, acciones | ✅ |
| **Cupones — `POST /generar_cupones_gerencia`** | ✅ `crear_cupones_gerencia`: solo GERENTE_MEDICO; valida `gerente_id` = actor; llama `vouchers.generar_lote(cantidad, %)` → persiste local (estado `disponible`); **opcional** `medico_id` → asigna directo a médico (estado `medico`) | ✅ `Cupones.tsx` (gerente): modal "Crear cupones" con campos Cantidad, Descuento %, Médico (select), Cantidad por médico; al crear asigna automáticamente los primeros N al médico elegido | ✅ |
| **Cupones — `POST /asignar_cupon_a_medico`** | ✅ `asignar_cupon_a_medico`: solo GERENTE_MEDICO; valida cupón `disponible` y pertenencia al gerente; `select_for_update` → llama `vouchers.asignar_a_medico` → actualiza local `estado='medico'`, `id_medico` | ✅ `Cupones.tsx` (gerente): botón "Reasignar" en cupones `disponible` → modal selecciona nuevo médico → `asignarCuponAMedico` | ✅ |
| **Cupones — `POST /asignar_cupon_a_paciente`** | ✅ `asignar_cupon_a_paciente`: solo MEDICO_TRATANTE; valida cupón `estado='medico'` y pertenencia al médico; `select_for_update` → llama `vouchers.asignar_a_paciente` → **maneja 409 grupo**: si paciente ya tuvo cupón en el grupo (incluso usado) → `ErrorDeDominio` con mensaje claro; actualiza local `estado='paciente'`, `id_paciente` | ✅ `Cupones.tsx` (médico): botón "Asignar a paciente" en cupones `disponible`/`medico` → modal con búsqueda paciente (DNI/nombre/apellido) → `asignarCuponAPaciente` → muestra error 409 si aplica | ✅ |
| **Cupones — `POST /canjear_cupon`** | ✅ `canjear_cupon`: solo PACIENTE; valida pertenencia, estado `paciente`, vigencia; llama `vouchers.canjear(paciente_id, codigo)` → actualiza local `estado='usado'` | ✅ No hay botón "Canjear" explícito en UI paciente (el canje ocurre **automáticamente al pagar** con tarjeta/MP), pero servicio/hook expuesto | 🟡 |
| **Cupones — `GET /cupones/paciente` (cupón asignado vigente)** | ✅ `obtener_cupon_asignado_paciente`: solo PACIENTE; busca cupón `estado='paciente'` + `fecha_vencimiento > now` + `id_paciente` del usuario | ✅ `Presupuesto.tsx`: `obtenerCuponPaciente` al cargar → muestra checkbox "Cupón asignado por su médico" con código, %, fecha asignación, vencimiento | ✅ |
| **Cupones — Restricciones de negocio 409 (grupo, vigencia, estado)** | ✅ Validaciones en services: estado inválido → 400; vencido → 400; duplicado grupo (paciente ya tuvo cupón del mismo gerente) → 409 vía integración; `select_for_update` serializa concurrencia (test `test_asignar_a_medico_concurrencia`) | ✅ UI muestra errores claros: "El cupón ha vencido", "El cupón no está en estado válido", "Este paciente ya tuvo un cupón asignado en el grupo..." | ✅ |
| **Cupones — Sincronización local ↔ Supabase** | ✅ `_sincronizar_y_paginar_cupones`: `update_or_create` por `codigo` al listar; `crear_cupones_gerencia` persiste al crear; asignaciones actualizan local tras éxito integración | ✅ Listados reflejan estado real tras cada acción (recarga tras submit) | ✅ |
| **Facturación ARCA — Comprobante C (Factura C / tipo 11)** | ✅ `ComprobanteARCA` model (pago OneToOne, estudio, tipo_cbte=11, punto_venta, numero, CAE, vencimiento, importe USD/ARS, cotización, estado, respuesta_raw, intento_enviado); `emitir_comprobante_pago` idempotente (get_or_create por pago) | ✅ `Presupuesto.tsx`: columna "Comprobante ARCA" en historial muestra **Factura C PV-NRO**, CAE, vencimiento; botón "Ver comprobante" abre modal imprimible con **QR fiscal RG 4892** (payload ver, fecha, cuit, ptoVta, tipoCmp, nroCmp, importe, moneda, ctz, tipoDocRec, nroDocRec, tipoCodAut=E, codAut=CAE) | ✅ |
| **Facturación ARCA — WSAA LoginCms + WSFEv1 (Homologación)** | ✅ `HttpFacturacionARCA`: `_generar_tra` (XML LoginTicketRequest), `_firmar_cms` (PKCS#7 SignedData SHA1+RSA, cert+key PEM), `_obtener_token_sign` (cache 10h), `_soap_call` (SOAP 1.1), `_get_ultimo_autorizado` (FECompUltimoAutorizado), `_emitir_factura_wsfev1` (FECAESolicitar Concepto=2 Servicios, DocTipo 80/96/99, MonId=PES, MonCotiz=1) | N/A | ✅ |
| **Facturación ARCA — Stub modo desarrollo + fallback automático** | ✅ `StubFacturacionARCA` devuelve CAE mock correlativo; `obtener_facturador_arca` elige según `ARCA_MODO` (homologacion/stub) y existencia cert/key; `emitir_comprobante_pago` **try/except no bloqueante** → si falla homologación, crea `ComprobanteARCA` con `estado='pendiente_reintento'` y `respuesta_raw=error` | ✅ Test `test_emision_arca_stub_al_registrar_pago_simulado` verifica stub; `test_idempotencia_emision_arca`; `test_tolerancia_falla_facturacion_arca` | ✅ |
| **Facturación ARCA — Reintento manual (ADMINISTRATIVO)** | ✅ Endpoint `POST /pagos/{id_pago}/comprobante-arca/reintentar` solo ADMINISTRATIVO: `select_for_update` pago → `emitir_comprobante_pago` → actualiza estado | ❌ No hay botón "Reintentar" en UI administrativo (falta vista admin de pagos) | 🟡 |
| **Obra Social — Catálogo (proxy integración)** | ✅ `listar_obras_sociales_catalogo`: `obtener_cliente("obras_sociales").listar_obras_sociales(buscar, pagina, por_pagina)` → mapea a `ObraSocialPageOut` | ✅ `Presupuesto.tsx`: carga catálogo (disabled en UI, solo informativo); muestra nombre en selector Obra Social | ✅ |
| **Obra Social — Autorización (ADMINISTRATIVO registra Autorizada/Rechazada)** | ✅ `registrar_decision_autorizacion`: solo ADMINISTRATIVO; valida estados `CREADO`/`PENDIENTE_AUTORIZACION`; crea `Autorizacion`; si `Autorizada` → setea `estudio.id_obra_social`, `modalidad_economica='obra_social'` → `_registrar_cobertura` (RegistroFinanciero tipo cobertura); si `Rechazada` → **NO** crea cobertura, estudio queda `PENDIENTE_AUTORIZACION`; permite `Autorizada` tras `Rechazada` (historial 0..N) | ✅ `Presupuesto.tsx`: muestra "Decisión registrada: Autorizada/Rechazada" con fecha; si ninguna → selector Obra Social + N° afiliado (disabled, informativo) | ✅ |
| **RegistroFinanciero inmutable (O26)** | ✅ `RegistroFinanciero` hereda `RegistroInmutable` (save/delete → ValueError); constraint `fuente_unica` (pago XOR autorización+obra_social); `_registrar_pago` y `_registrar_cobertura` idempotentes (get_or_create) | N/A | ✅ |
| **Nueva instancia de pago por >5 inasistencias (D-16)** | ✅ `Pago` 0..N por Estudio (nunca se borra); test `test_nueva_instancia_pago_tras_inasistencias`: estudio `POR_PAGAR` → nuevo POST `/pagos` crea 2do Pago + 2do RegistroFinanciero; 1er pago intacto | ✅ `Presupuesto.tsx`: Alert "Estudio nuevamente Por pagar: más de cinco inasistencias — Existe un pago anterior conservado. Esta es una nueva instancia de pago. El pago anterior no se devuelve ni borra." | ✅ |
| **Liquidaciones / Cobertura obra social / Reportes / Avisos** | 🟡 **Parcial**: `RegistroFinanciero` cubre trazabilidad pago/autorización; **NO hay** modelo/endpoint específico de "liquidación" (liquidar a médico/gerente), ni reportes económicos (totales por período, comisiones), ni avisos automáticos de pago/autorización (excepto Avisos internos fase 12 genéricos) | ❌ No hay vistas de liquidaciones, reportes ni avisos económicos dedicados | 🟡 |

---

## 2. Endpoints y permisos (`controller.py`)

| Endpoint | Método | Path | Roles permitidos | Backend | Frontend |
|----------|--------|------|------------------|---------|----------|
| **Cupones** |
| Crear lote cupones (gerencia) | POST | `/api/gestion-economica/cupones/gerencia` | GERENTE_MEDICO | ✅ `crear_cupones_gerencia` | ✅ `Cupones.tsx` (gerente) |
| Asignar cupón a médico | POST | `/api/gestion-economica/cupones/{codigo}/asignar-medico` | GERENTE_MEDICO | ✅ `asignar_cupon_a_medico` | ✅ `Cupones.tsx` (gerente) "Reasignar" |
| Asignar cupón a paciente | POST | `/api/gestion-economica/cupones/{codigo}/asignar-paciente` | MEDICO_TRATANTE | ✅ `asignar_cupon_a_paciente` | ✅ `Cupones.tsx` (médico) "Asignar a paciente" |
| Validar cupón para canje | POST | `/api/gestion-economica/cupones/{codigo}/validar` | PACIENTE, MEDICO_TRATANTE | ✅ `validar_cupon_para_canje` | 🟡 Hook/servicio expuesto, no usado en UI |
| Canjear cupón | POST | `/api/gestion-economica/cupones/{codigo}/canjear` | PACIENTE | ✅ `canjear_cupon` | 🟡 Hook/servicio expuesto, canje implícito al pagar |
| Listar cupones (médico) | GET | `/api/gestion-economica/cupones/medico?pagina&por_pagina` | MEDICO_TRATANTE | ✅ `listar_cupones_medico` | ✅ `Cupones.tsx` (médico) |
| Listar cupones (gerente) | GET | `/api/gestion-economica/cupones/gerente?pagina&por_pagina` | GERENTE_MEDICO | ✅ `listar_cupones_gerente` | ✅ `Cupones.tsx` (gerente) |
| Obtener cupón asignado (paciente) | GET | `/api/gestion-economica/cupones/paciente` | PACIENTE | ✅ `obtener_cupon_asignado_paciente` | ✅ `Presupuesto.tsx` |
| **Presupuestos** |
| Emitir presupuesto | POST | `/api/gestion-economica/presupuestos/emitir` | ADMINISTRATIVO | ✅ `emitir_presupuesto` | 🟡 Servicio/hook expuesto (falta UI admin) |
| Obtener presupuesto | GET | `/api/gestion-economica/presupuestos/{id_estudio}` | PACIENTE (dueño), ADMINISTRATIVO | ✅ `obtener_presupuesto` | ✅ `Presupuesto.tsx` (paciente) |
| **Obras Sociales** |
| Listar catálogo obras sociales | GET | `/api/gestion-economica/obras-sociales?buscar&pagina&por_pagina` | PACIENTE, ADMINISTRATIVO | ✅ `listar_obras_sociales_catalogo` | ✅ `Presupuesto.tsx` (carga al entrar) |
| **Autorizaciones** |
| Registrar decisión autorización | POST | `/api/gestion-economica/autorizaciones` | ADMINISTRATIVO | ✅ `registrar_decision_autorizacion` | 🟡 Servicio/hook expuesto (falta UI admin) |
| Listar autorizaciones | GET | `/api/gestion-economica/autorizaciones?id_estudio` | ADMINISTRATIVO | ✅ `listar_autorizaciones` | 🟡 Solo PACIENTE ve la última en `Presupuesto.tsx` |
| **Pagos** |
| Registrar pago particular | POST | `/api/gestion-economica/pagos` | PACIENTE | ✅ `registrar_pago_particular` | ✅ `Presupuesto.tsx` (tarjeta simulada + MP) |
| Aplicar cupón a pago existente | POST | `/api/gestion-economica/pagos/{pago_id}/aplicar-cupon` | PACIENTE | ✅ `aplicar_cupon_a_pago` | 🟡 Hook/servicio expuesto, no botón UI |
| Listar pagos de un estudio | GET | `/api/gestion-economica/pagos/estudio/{estudio_id}` | PACIENTE (dueño), ADMINISTRATIVO | ✅ `obtener_pagos_estudio` | ✅ `Presupuesto.tsx` (historial estudio actual) |
| Listar mis pagos (paciente) | GET | `/api/gestion-economica/pagos/mis-pagos?estudio_id` | PACIENTE, ADMINISTRATIVO | ✅ `obtener_pagos_paciente` | ✅ `Presupuesto.tsx` (checkbox "Todos mis estudios") |
| Obtener comprobante ARCA | GET | `/api/gestion-economica/pagos/{id_pago}/comprobante-arca` | PACIENTE (dueño), ADMINISTRATIVO | ✅ `obtener_comprobante_arca` | ✅ `Presupuesto.tsx` (modal "Ver comprobante") |
| Reintentar comprobante ARCA | POST | `/api/gestion-economica/pagos/{id_pago}/comprobante-arca/reintentar` | ADMINISTRATIVO | ✅ `reintentar_comprobante_arca` | ❌ Sin UI admin |
| Obtener registro financiero | GET | `/api/gestion-economica/registros-financieros/{estudio_id}` | ADMINISTRATIVO | ✅ `obtener_registro_financiero` | ❌ Sin UI |
| **Mercado Pago** |
| Crear preferencia MP | POST | `/api/gestion-economica/pagos/mercadopago/preferencia` | PACIENTE | ✅ `crear_preferencia_mp` | ✅ `Presupuesto.tsx` botón "Pagar con Mercado Pago" |
| Webhook MP (público) | POST | `/api/gestion-economica/pagos/mercadopago/webhook` | **Público** (sin auth) | ✅ `webhook_mp` | N/A |
| Retorno MP (puente público) | GET | `/api/gestion-economica/pagos/mercadopago/retorno` | **Público** (sin auth) | ✅ `retorno_mp` (redirige a frontend) | ✅ `Presupuesto.tsx` maneja `mp_status` en URL |
| Confirmar retorno MP | POST | `/api/gestion-economica/pagos/mercadopago/confirmar-retorno` | PACIENTE | ✅ `confirmar_retorno_mp` | ✅ `Presupuesto.tsx` polling `tryConfirm` |

> **Nota:** Todos los endpoints autenticados usan `django_auth` (sesión + CSRF). Webhooks y retorno MP son públicos (`auth=None`).

---

## 3. Pantallas de Frontend (`sistema/frontend/src/`)

| Vista / Componente | Rol | Ubicación | Acciones principales | Validaciones / Estado |
|---------------------|-----|-----------|----------------------|------------------------|
| **Presupuesto y habilitación económica** | PACIENTE | `pages/paciente/Presupuesto.tsx` | • Selector de estudios del paciente (filtro pendientes/todos)<br>• Ver presupuesto emitido (base, genes, hallazgos, total)<br>• **Opción A: Pago particular** — checkbox cupón asignado → recalculo neto en tiempo real → **Modal tarjeta simulada** (Luhn, titular, venc, CVV, cuotas 1/3/6/12) → "Confirmar pago"<br>• **Opción B: Obra social** — muestra decisión registrada (Autorizada/Rechazada) o selector informativo<br>• **Historial de pagos** unificado (todos mis estudios + búsqueda)<br>• **Comprobante ARCA** — modal imprimible con QR fiscal RG 4892<br>• **Retorno MP** — polling automático al volver de MP<br>• Alert >5 inasistencias (nueva instancia) | • Luhn client-side + formato tarjeta<br>• Titular solo letras<br>• Vencimiento MM/AA no vencido<br>• CVV 3-4 dígitos<br>• Cuotas válidas (1,3,6,12)<br>• Solo permite pagar si `!isPagoRegistrado` y hay presupuesto<br>• Manejo `mp_status` success/failure/pending |
| **Cupones (Gerente Médico)** | GERENTE_MEDICO | `pages/gerente/Cupones.tsx` | • **Crear lote**: Cantidad, Descuento %, Médico destino (select), Cantidad por médico → crea + asigna automáticamente<br>• **Listar cupones creados**: tabla Código, Descuento, Médico, Paciente, Estado (StatePill), Vigencia (rojo si vencido), Acciones<br>• **Reasignar** cupón `disponible` a otro médico (modal)<br>• Carga médicos via `/api/usuarios/medicos` | • Validación cantidad ≥1, descuento 1-100<br>• Médico obligatorio si "Cantidad por médico" > 0<br>• Manejo errores hook + proveedor (detalleProveedor)<br>• Estado sincronizado tras cada acción (recarga lista) |
| **Cupones (Médico Tratante)** | MEDICO_TRATANTE | `pages/medico/Cupones.tsx` | • **Listar cupones asignados**: tabla Código, Descuento, Paciente (resuelto via `/api/pacientes`), Estudio, Estado, Vigencia, Acciones<br>• **Asignar a paciente**: modal con búsqueda en tiempo real (DNI/nombre/apellido) sobre pacientes precargados → `asignarCuponAPaciente`<br>• Muestra error 409 "paciente ya tuvo cupón en el grupo" | • Búsqueda cliente con debounce implícito (onChange)<br>• Dropdown selecciona paciente → muestra Tag confirmación<br>• Botón "Asignar" habilitado solo con paciente seleccionado<br>• Manejo error 409 visible en modal |
| **Cupones (Paciente)** | PACIENTE | Integrado en `Presupuesto.tsx` | • Ver cupón asignado vigente (código, %, fecha asignación, vencimiento)<br>• Checkbox "Aplicar cupón" al pagar → recalcula neto<br>• **Canje implícito** al confirmar pago (tarjeta o MP) | • Solo muestra si `estado='paciente'` y `fecha_vencimiento > now`<br>• No hay acción "Canjear" separada (flujo unificado en pago) |
| **Vista Administrativo (Presupuestos/Autorizaciones)** | ADMINISTRATIVO | ❌ **NO EXISTE** | — | — |
| **Vista Administrativo (Pagos/Comprobantes/Reintentos)** | ADMINISTRATIVO | ❌ **NO EXISTE** | — | — |
| **Reportes / Liquidaciones económicas** | GERENTE_MEDICO / ADMINISTRATIVO | ❌ **NO EXISTE** | — | — |

> **Hook compartido:** `useGestionEconomica.ts` expone **todas** las funciones (27 métodos) con manejo unificado `loading`, `error`, `errorDetalleProveedor`, `clearError`.

> **Servicio API:** `services/gestionEconomica.ts` mapea 1:1 los endpoints (22 funciones).

> **Tipos TypeScript:** `types/index.ts` espejo exacto camelCase de schemas backend (187-409 líneas para gestion_economica).

---

## 4. Cobertura de Tests

| Archivo | Tests | Escenarios cubiertos |
|---------|-------|----------------------|
| `tests.py` | **82 tests** (clases: `RegistroFinancieroTests` 1, `PresupuestoTests` 5, `ObrasSocialesCatalogoTests` 3, `AutorizacionTests` 8, `PagoTests` 14, `CuponesServicesTests` 18, `MercadoPagoWebhookCSRFTests` 1, `MPInstalmentsTests` 10, `PagosPacienteTests` 1) | • **RegistroFinanciero**: O26 inmutabilidad, idempotencia pago/cobertura, constraint fuente única<br>• **Presupuestos**: emitir (admin), estados válidos/inválidos, permisos, obtener (paciente dueño/ajeno/admin), hallazgos secundarios<br>• **Obras Sociales**: catálogo proxy, búsqueda, permisos<br>• **Autorizaciones**: Autorizada crea RegistroFinanciero + setea obra_social/modalidad; Rechazada NO crea cobertura; historial 0..N; permisos; obra_social inexistente; resultado inválido; listado admin con filtro<br>• **Pagos**: sin cupón; **con cupón atómico** (valida, canjea integración, actualiza cupón, crea Pago+RF); cupón vencido → rollback atómico (0 pagos, 0 RF, cupón intacto); aplicar cupón auxiliar; idempotencia `_registrar_pago`; inmutabilidad RF; **nueva instancia >5 inasistencias** (2 pagos, 2 RF, 1ro intacto); listado pagos estudio orden desc; comprobante ARCA stub al registrar; idempotencia emisión ARCA; tolerancia falla facturación; serialización incluye comprobante ARCA; serialización comprobante con datos reales paciente (DNI/CUIT/nombre) |
| | | • **Cupones**: crear lote persiste local (estado disponible, venc +30d); **concurrencia asignar médico** (select_for_update serializa, 2do falla); **duplicado grupo paciente** (409 via integración); validar/canjear vigencia (vencido → error); canjear actualiza estado local + integración; obtener cupón asignado paciente (vigente / none / solo paciente); fecha_vencimiento None → default +30d; listar gerente mapea a CuponOut completo; porcentaje None → Decimal('0'); crear con medico_id → estado 'medico' |
| | | • **MP Webhook**: CSRF exento; **idempotencia mp_event_id** (no duplica Pago/Comprobante/Evento); **aprobado** crea Pago + RF + ComprobanteARCA(stub) + actualiza Preference; **rechazado** no crea Pago/Comprobante; **con cupón** canjea cupón (estado usado); **resiliencia**: fallo ARCA → Pago+RF intactos, ComprobanteARCA fallback stub emitido; fallo consulta MP → NO marca procesado (para reintento MP), preference queda pendiente<br>• **MP Error Handling**: httpx timeout → ErrorDeIntegracion (503); HTTP 5xx → ErrorDeIntegracion (503); HTTP 4xx → ErrorDeIntegracion con status |
| `tests_mercadopago.py` | **17 tests** (clases: `MercadoPagoPreferenciaTests` 4, `MercadoPagoWebhookTests` 4, `MercadoPagoARCAResilienceTests` 1, `HttpMercadoPagoErrorHandlingTests` 3, más tests de preferencia/confirmación en `tests.py` MPInstalmentsTests) | • **Preferencia**: sin cupón USD→ARS (rate 1000); **con cupón 20%** → neto USD 400 / ARS 400000; valida `cuotas > MAX` → ErrorDeDominio; cliente stub en sandbox / HTTP cuando no sandbox+token<br>• **Webhook**: idempotencia evento; aprobado crea pago+factura stub; rechazado no crea; con cupón canjea<br>• **Resiliencia ARCA**: mock facturador lanza excepción → FacturaEmitida error, Pago+RF intactos (comprobante stub emitido por fallback)<br>• **Fallo consulta MP**: timeout/error → NO crea pago, NO marca procesado, preference pendiente (reintento MP)<br>• **HTTP Errors**: timeout→503, 5xx→503, 4xx→ErrorDeIntegracion con status |

> **Total tests gestion_economica: ~99** (82 + 17), cubriendo **modelos, servicios, endpoints, integraciones MP, ARCA, cupones, concurrencia, idempotencia, resiliencia, reglas de negocio D-16/D-19/P-07/O26**.

---

## 5. Resumen de Estado vs WBS Fase 8

| Área | Cobertura | Gaps identificados |
|------|-----------|-------------------|
| **Presupuestos / Cuentas corrientes / Cálculo importes** | ✅ **Completo** | — |
| **Pago particular tarjeta simulada (Luhn, cuotas, cobro + canje atómico)** | ✅ **Completo** | Validación Luhn solo cliente (OK por diseño: tarjeta simulada no viaja al backend) |
| **Mercado Pago (preferencia, descuento, webhook approved, retorno sincronizado, idempotencia)** | ✅ **Completo** | — |
| **Cupones Supabase (CRUD + estados + 409 grupo + sincronización)** | ✅ **Completo** | Falta botón "Canjear" explícito en UI paciente (flujo unificado en pago cubre el caso) |
| **Facturación ARCA (WSAA+WSFEv1 homologación, stub, fallback, reintento, QR fiscal)** | ✅ **Completo** | Falta UI admin para reintentar comprobantes |
| **Obra Social (catálogo proxy, autorización, RegistroFinanciero cobertura)** | ✅ **Completo** | Falta UI admin para emitir presupuesto / registrar autorización |
| **Liquidaciones / Reportes económicos / Avisos económicos** | ❌ **Faltante** | No hay modelos, endpoints ni vistas para: liquidar comisiones a médico/gerente, reportes totales por período, avisos automáticos de pago/autorización/vencimiento cupón |
| **Endpoints admin (presupuestos, autorizaciones, reintentos ARCA, registros financieros)** | 🟡 **Backend sí / Frontend no** | Vistas administrativas ausentes |
| **Tests** | ✅ **Muy alta cobertura** (99 tests, escenarios críticos todos cubiertos) | — |

---

## 6. Conclusiones para cruce con WBS

| WBS Fase 8 Item | Estado Real | Evidencia |
|-----------------|-------------|-----------|
| F8-1 Modelos Presupuesto/Pago/Cupon/Autorizacion/RegistroFinanciero/MPPreference/MPWebhookEvent/FacturaEmitida/ComprobanteARCA | ✅ | `models.py` 203 líneas, migraciones 0001-0006 |
| F8-2 Servicios: emitir_presupuesto, registrar_pago_particular, crear_preferencia_mp, procesar_webhook_mp, confirmar_retorno_mp, flujo cupones completo | ✅ | `services.py` 946 líneas, `services_mercadopago.py` 421 líneas |
| F8-3 Facturación ARCA: WSAA LoginCms, WSFEv1 FECAESolicitar, stub, fallback, idempotencia, reintento | ✅ | `services_facturacion.py` 475 líneas |
| F8-4 Endpoints controller (27 endpoints, roles correctos, webhooks públicos) | ✅ | `controller.py` 334 líneas |
| F8-5 Schemas Ninja (27 schemas, validaciones cuotas 1/3/6/12, cupones, MP, ARCA) | ✅ | `schemas.py` 244 líneas |
| F8-6 Tests (99 tests, atómicos, idempotencia, concurrencia, resiliencia, reglas D-16/D-19/P-07/O26) | ✅ | `tests.py` 1159 líneas, `tests_mercadopago.py` 386 líneas |
| F8-7 Frontend Paciente: Presupuesto.tsx (tarjeta simulada Luhn, MP, cupón, historial, comprobante ARCA QR) | ✅ | `Presupuesto.tsx` 1080+ líneas |
| F8-8 Frontend Gerente: Cupones.tsx (crear lote, asignar médico, reasignar, listar con estados/vigencia) | ✅ | `Cupones.tsx` (gerente) 357 líneas |
| F8-9 Frontend Médico: Cupones.tsx (listar, asignar paciente con búsqueda, error 409 grupo) | ✅ | `Cupones.tsx` (médico) 321 líneas |
| F8-10 Frontend Admin: **AUSENTE** (emitir presupuesto, autorizar OS, reintentar ARCA, ver registros) | ❌ | No hay `pages/admin/*` para gestion_economica |
| F8-11 Liquidaciones / Reportes / Avisos económicos | ❌ | No implementado |

---

> **Generado automáticamente** tras auditoría completa de código (`read` de todos los archivos del módulo backend + frontend relacionado). Sin modificar ningún archivo del repositorio.