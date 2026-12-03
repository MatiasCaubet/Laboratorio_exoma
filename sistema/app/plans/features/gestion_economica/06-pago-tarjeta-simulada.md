# Plan — Pago con tarjeta simulada en cuotas y Factura C ARCA (Feature 6)

**Fase:** 08

**Objetivo:** Extender el pago particular (V04, ESC-12) con soporte de `cuotas_totales` (`1`, `3`, `6` o `12`) en `POST /gestion-economica/pagos`, persistencia en `Pago` con cálculo de importe por cuota y emisión automática de `ComprobanteARCA` (Factura C). En frontend (`Presupuesto.tsx`), reemplazar `"Pagar (simulado)"` por `"Pagar con tarjeta"`, agregar modal con botón `"Autocompletar tarjeta de prueba"`, validación de tarjeta solo en cliente (sin enviar ni guardar datos sensibles en backend), selector de cuotas con preview en USD y ARS, auto-refresco del historial sin F5 y acceso directo a `"Ver Factura C (ARCA)"` al confirmar. **Validaciones transversales:** bloqueo D-32 (solicitud pendiente/reclamo en curso) y cálculo D-36 (% obra social primero, luego cupón).

**Análisis:** Consulta a `analista-requerimientos` resuelta. Base: `V04` / `ESC-12` (pago particular, una operación), `O26` / `ESC-59` / `ESC-69` (RegistroFinanciero inmutable, `_registrar_pago()` idempotente), `D-16` (nueva instancia de pago por >5 inasistencias conserva pago anterior). Vacíos de dominio registrados en `DECISIONES.md`: P-38 (valor de `origen="particular_tarjeta"`), P-39 (fuente de cotización USD→ARS: `MERCADOPAGO_USD_ARS_RATE`), P-40 (cuotas válidas `{1,3,6,12}` con 422), P-41 (reemplazo de botón "Pagar (simulado)" por "Pagar con tarjeta" por instrucción del usuario). El modelo `Pago` ya tiene `cuotas_totales` (migración `0005_add_pago_cuotas_totales`) y `PagoOut` ya expone `cuotas_totales`, `cuota_actual`, `monto_por_cuota`, `comprobante_arca`; falta agregar `cuotas_totales` al schema de entrada `PagoIn` y usarlo al crear el `Pago`. `ComprobanteARCA` ya existe como modelo y `registrar_pago_particular` ya invoca `emitir_comprobante_pago` post-pago (no bloqueante); la feature lo consolida como emisión automática del flujo de tarjeta. Los datos de tarjeta nunca viajan al backend: validación solo en cliente (número, titular, vencimiento, CVV) y autocompletar con tarjeta de prueba. **D-32:** bloqueo de pago con tarjeta mientras solicitud de obra social pendiente o reclamo en curso. **D-36:** cálculo de importe: % de cobertura de obra social primero, luego cupón sobre el resto.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`, `exoma-ux-ui`

**Estado:** implementada

## Checklist de pasos

### Backend — Schemas (`sistema/app/gestion_economica/schemas.py`)
- [ ] `PagoIn`: agregar `cuotas_totales: int = Field(default=1, le=12)` con validación de valor en `{1, 3, 6, 12}` (error 422 si fuera de rango).
- [ ] `PagoOut`: confirmar `cuotas_totales`, `cuota_actual`, `monto_por_cuota`, `comprobante_arca` ya presentes (no modificar salvo documentación).

### Backend — Services (`sistema/app/gestion_economica/services.py`)
- [ ] `registrar_pago_particular(actor, payload)`: usar `payload.cuotas_totales` al crear `Pago.objects.create(..., cuotas_totales=payload.cuotas_totales)`. **Validar D-32 (bloqueo si solicitud pendiente/reclamo en curso) y D-35 (exclusividad Pago/Autorizada) antes de crear el Pago. Aplicar D-36: % de obra social primero, luego cupón sobre el resto.**
- [ ] Cálculo de importe por cuota: `monto_por_cuota = importe / cuotas_totales` (persistido indirectamente via `PagoOut` en el listado, ya calculado en `obtener_pagos_estudio`).
- [ ] Emisión automática de `ComprobanteARCA` (Factura C): `emitir_comprobante_pago(pago)` invocado tras `_registrar_pago()`, sin revertir el pago si falla facturación (regla crítica de Feature 5).
- [ ] Idempotencia: no duplicar `ComprobanteARCA` si se reintenta.

### Backend — Controller (`sistema/app/gestion_economica/controller.py`)
- [ ] `POST /pagos` (PACIENTE): body `PagoIn` con `cuotas_totales`, response `PagoOut` incluyendo `cuotas_totales`, `monto_por_cuota`, `comprobante_arca`. Errores 401/403/404/422, **409 (D-32 bloqueo, D-35 exclusividad)**.
- [ ] Confirmar que `GET /pagos/estudio/{estudio_id}` ya devuelve `cuotas_totales`, `monto_por_cuota`, `comprobante_arca` (ya implementado en Feature 5).

### Backend — Tests (`sistema/app/gestion_economica/tests.py`)
- [ ] `test_registrar_pago_con_cuotas`: `cuotas_totales=3` → `Pago.cuotas_totales=3`, `PagoOut.monto_por_cuota = importe/3`.
- [ ] `test_registrar_pago_cuotas_invalido`: `cuotas_totales=2` (fuera de {1,3,6,12}) → 422.
- [ ] `test_registrar_pago_tarjeta_bloqueo_solicitud_pendiente`: solicitud OS pendiente → `POST /pagos` con tarjeta → 409 (D-32).
- [ ] `test_registrar_pago_tarjeta_exclusividad_autorizada`: estudio con Autorizada → `POST /pagos` con tarjeta → 409 (D-35).
- [ ] `test_emision_arca_automatica_tarjeta`: `ComprobanteARCA` creado tras pago con tarjeta, `estado='emitido'` (stub) o `'pendiente_reintento'`.
- [ ] `test_idempotencia_comprobante_arca`: segunda emisión no duplica ni pide segundo CAE.
- [ ] `test_tolerancia_falla_facturacion_no_revierte_pago`: `Pago` y `RegistroFinanciero` creados aunque `emitir_comprobante_pago` falle.
- [ ] `test_calculo_importe_tarjeta_os_primero_luego_cupon`: importe 500, OS 80%, cupón 50% → 500×0.2=100, luego 100×0.5=50 (D-36).

### Frontend — Types (`sistema/frontend/src/types/index.ts`)
- [ ] `PagoPayload`: agregar `cuotas_totales?: 1 | 3 | 6 | 12`.
- [ ] `Pago`: confirmar `cuotas_totales`, `cuota_actual`, `monto_por_cuota`, `comprobante_arca`.

### Frontend — Services/Hook
- [ ] `services/gestionEconomica.ts`: `registrarPago()` envía `cuotas_totales`; `obtenerPagos()` incluye `comprobante_arca`.
- [ ] `hooks/useGestionEconomica.ts`: wrappers con `useAuth`.

### Frontend — Pantalla `Presupuesto.tsx` (Paciente)
- [ ] Reemplazar botón `"Pagar (simulado)"` por `"Pagar con tarjeta"`.
- [ ] **Bloqueo D-32:** si hay solicitud de obra social pendiente o reclamo en curso, deshabilitar botón de pago con tarjeta y mostrar mensaje de bloqueo.
- [ ] Modal de pago con tarjeta: campos número, titular, vencimiento (MM/YY), CVV.
- [ ] Botón `"Autocompletar tarjeta de prueba"`: rellena campos con tarjeta de prueba válida (sin enviar a backend).
- [ ] Validación solo en cliente: número de tarjeta (formato/Luhn), titular (no vacío), vencimiento (futuro), CVV (3-4 dígitos). Mensajes inline. **No enviar ni guardar datos de tarjeta en backend.**
- [ ] Selector de cuotas `1`, `3`, `6`, `12` con preview en USD (`importe / cuotas`) y ARS (conversión usando cotización).
- [ ] **Cálculo D-36 en preview:** mostrar importe tras % de cobertura de obra social primero, luego cupón sobre el resto.
- [ ] Al confirmar pago exitoso: mostrar `"Ver Factura C (ARCA)"` como enlace directo a `GET /pagos/{id_pago}/comprobante-arca`.
- [ ] Auto-refresco del historial de pagos tras confirmar (sin F5): re-fetch `GET /pagos/estudio/{id}` o polling corto.
- [ ] Mostrar `comprobante_arca` (CAE, vencimiento, importe ARS) cuando existe.

---

## Archivos que toca

### Backend
- `sistema/app/gestion_economica/schemas.py` (`PagoIn.cuotas_totales`)
- `sistema/app/gestion_economica/services.py` (`registrar_pago_particular` usa `cuotas_totales`, emisión ARCA)
- `sistema/app/gestion_economica/controller.py` (endpoint `POST /pagos`, response `PagoOut`)
- `sistema/app/gestion_economica/tests.py` (tests cuotas, ARCA automática, idempotencia, tolerancia a fallos)
- `sistema/app/gestion_economica/services_facturacion.py` (ya existe, `emitir_comprobante_pago` — no modificar salvo bug)
- `sistema/app/gestion_economica/models.py` (`Pago.cuotas_totales` ya existe — no modificar)

### Frontend
- `sistema/frontend/src/types/index.ts` (`PagoPayload.cuotas_totales`, `Pago.comprobante_arca`)
- `sistema/frontend/src/services/gestionEconomica.ts`
- `sistema/frontend/src/hooks/useGestionEconomica.ts`
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx` (modal tarjeta, cuotas, preview, Factura C, auto-refresco)

---

## Cómo se verifica

- Tests: `poetry run python manage.py test gestion_economica --settings=config.test_settings` (cubre cuotas válidas/inválidas, monto por cuota, emisión ARCA automática, idempotencia, tolerancia a fallos sin revertir pago).
- Checklist endpoints: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo para `POST /pagos`.
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK.
- Verificación manual: `npm run dev` + `runserver` → Paciente click "Pagar con tarjeta" → modal → autocompletar tarjeta de prueba → validar campos → seleccionar cuotas → preview USD/ARS → confirmar → ver "Ver Factura C (ARCA)" → historial se actualiza sin F5 → comprobar que no se envían datos de tarjeta al backend (red de peticiones solo `id_estudio`, `origen`, `cupon_codigo`, `cuotas_totales`).
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- **Origen del pago:** `origen="particular_tarjeta"` (o similar) para distinguir del pago simulado simple de Feature 3. Criterio técnico derivado, no decisión del PO.
- **Datos de tarjeta:** nunca se envían al backend ni se persisten. El backend solo recibe `id_estudio`, `origen`, `cupon_codigo` (opcional) y `cuotas_totales`. La validación de tarjeta es exclusivamente UI.
- **Cuotas válidas:** `{1, 3, 6, 12}`. Cualquier otro valor → error 422 (validación de entrada/Pydantic).
- **Importe por cuota:** `Pago.importe` guarda el bruto (total del presupuesto). `monto_por_cuota = importe / cuotas_totales` se calcula en el listado (`obtener_pagos_estudio`) y se expone en `PagoOut`.
- **Factura C (ARCA):** `ComprobanteARCA` se emite automáticamente tras el pago, sin bloquear la habilitación económica. Error de facturación → `estado='pendiente_reintento'` + alerta al Administrativo, el pago queda válido.
- **ninja-react-contract:** schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **api-error-handling:** `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
