# Plan — Vencimiento de la habilitación económica (Feature 9)

**Fase:** 08

**Estado:** HECHO (backend y frontend), pendiente solo la confirmación del PO en P-62 y la verificación general.

**Motivo del bloqueo (resuelto):** P-54 (fecha de referencia del plazo de vencimiento) estaba abierto. Se resolvió por criterio del proyecto en D-40 (v1.20): la fecha de referencia es la más reciente entre `Presupuesto.fecha_creacion` y el último cierre (rechazada, desistida o autorizada) de una Solicitud del estudio, medido con `Solicitud.fecha_actualizacion`. Reemitir el presupuesto NO reinicia el plazo. Queda pendiente la confirmación del PO en P-62.

**Objetivo:** Implementar el vencimiento de la habilitación económica: PLAZO_PAGO_DIAS días calendario desde la emisión del presupuesto (default 15), hasta las 23:59:59 `America/Argentina/Buenos_Aires` del último día. Configurable por el setting `PLAZO_PAGO_DIAS` (entero >= 1, leído por `plazo_pago_dias()` en tiempo de llamada). Se evalúa al consultar (sin cron), sin estado nuevo del Estudio ("vencido" se calcula al leer y solo bloquea pagos nuevos). No vence con habilitación vigente ni con Solicitud pendiente o en_reclamo (D-32). Solo bloquea pagos nuevos; NO bloquea reservas de turno (ajusta D-37). Sin devolución si se pierde por vencimiento (D-16, P-10).

**Análisis:** Decisión registrada en `DECISIONES.md`:
- **D-40 (v1.20, ajustado por decisión del equipo 2026-12-11):** plazo de pago de la habilitación económica (PLAZO_PAGO_DIAS días calendario desde la emisión del presupuesto, default 15, hasta las 23:59:59 America/Argentina/Buenos_Aires del último día; referencia = lo más reciente entre `Presupuesto.fecha_creacion` y el último cierre de una Solicitud con `Solicitud.fecha_actualizacion`; reemitir no reinicia; no vence con habilitación vigente ni Solicitud pendiente/en_reclamo; solo bloquea pagos nuevos; no bloquea reservas de turno; sin cron, sin estado nuevo del Estudio, sin devolución).
- **P-54:** RESUELTO por criterio del proyecto (D-40), pendiente de confirmación del PO en P-62.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

---

## Decisiones que implementa

| ID | Qué implementa |
|----|----------------|
| D-40 | Plazo de pago de la habilitación económica (PLAZO_PAGO_DIAS días calendario desde la emisión del presupuesto, default 15, hasta las 23:59:59 America/Argentina/Buenos_Aires del último día; referencia = lo más reciente entre `Presupuesto.fecha_creacion` y el último cierre de una Solicitud (rechazada, desistida o autorizada) medido con `Solicitud.fecha_actualizacion`; reemitir no reinicia; no vence con habilitación vigente ni Solicitud pendiente/en_reclamo; solo bloquea pagos nuevos; no bloquea reservas de turno; sin cron, sin estado nuevo del Estudio, sin devolución). |
| D-37 (ajustado por D-40) | Vencimiento de la habilitación económica; la fecha de referencia pasa de "2 días antes de la fecha de referencia" a "PLAZO_PAGO_DIAS días (default 15) después de la emisión del presupuesto". Todo lo demás de D-37 se conserva. |

---

## Dependencias con otras features

| Feature | Tipo de dependencia |
|---------|---------------------|
| Feature 1 (`01-presupuestos-obras-sociales`) | Existe estudio con presupuesto y posible Autorizada. `Presupuesto.fecha_creacion` es la fecha de referencia base. |
| Feature 3 (`03-pago-simulado-registro-financiero`) | `registrar_pago_particular` valida el plazo (D-40) antes de crear el Pago (canal tarjeta). |
| Feature 5 (`05-extension-mercadopago-arca`) | `crear_preferencia_mp` valida el plazo (D-40) justo después de `validar_bloqueo_por_solicitud`. Webhook y retorno de MP NO validan plazo (P-55 sigue abierto). |
| Feature 6 (`06-pago-tarjeta-simulada`) | Pago con tarjeta simulada incluido en la validación de plazo (D-40) vía `registrar_pago_particular`. |
| Feature 7 (`07-solicitud-obra-social-reclamo-desistimiento`) | Provee la tabla `Solicitud` cuyo último cierre (rechazada/desistida/autorizada) con `Solicitud.fecha_actualizacion` puede ser la fecha de referencia del plazo. |
| Feature 8 (`08-validaciones-habilitacion-economica`) | Las validaciones transversales (D-32/D-35/D-36) se integran con el cálculo de vencimiento (D-40): `validar_bloqueo_por_solicitud` se ejecuta antes de `validar_plazo_pago`. |

---

## Alcance backend

### Modelos
- No se agregan modelos nuevos. No hay campos nuevos ni migraciones.

### Servicios (`gestion_economica/services.py`)
- `PLAZO_PAGO_DIAS` (default 15): setting de días calendario del plazo, leído por la función `plazo_pago_dias()` en tiempo de llamada (entero >= 1, válido en `config/settings.py`).
- `calcular_plazo_pago(estudio, ahora=None) -> SimpleNamespace(vence_en, vencido)`: calcula el datetime de vencimiento y si ya venció.
  - `vence_en`: datetime con zona horaria (`America/Argentina/Buenos_Aires`), null si no corre plazo (hay habilitación vigente, Solicitud pendiente/en_reclamo, o no hay presupuesto).
  - `vencido`: bool, True si `ahora > vence_en`.
  - Fecha de referencia: `max(Presupuesto.fecha_creacion, último cierre de Solicitud (rechazada/desistida/autorizada) por `Solicitud.fecha_actualizacion`)`.
  - `habilitacion_vigente` se importa **localmente** dentro de `calcular_plazo_pago` para evitar el import circular con `extracciones/queries.py`.
- `validar_plazo_pago(estudio, ahora=None) -> ConflictoDeDominio (409)`: lanza `ConflictoDeDominio` si el plazo venció y no hay habilitación vigente. Se invoca en:
  - `registrar_pago_particular` (canal tarjeta, Feature 3/6), justo después de `validar_bloqueo_por_solicitud`.
  - `crear_preferencia_mp` (`services_mercadopago.py`, Feature 5), justo después de `validar_bloqueo_por_solicitud`.
- NO se valida en el webhook de Mercado Pago ni en el retorno (`_aprobar_pago_mp`): un pago ya cobrado se registra siempre (P-55 sigue abierto).

### Endpoints
- `GET /gestion-economica/presupuestos/{id_estudio}`: expone `vence_en` (datetime con zona horaria, null si no corre plazo) y `vencido` (bool) en `PresupuestoOut` (`schemas.py`).

### Validaciones
- D-40: `validar_plazo_pago` se ejecuta antes de crear un pago nuevo (tarjeta o MP). Si venció y no hay habilitación vigente, lanza `ConflictoDeDominio` (409).
- D-32: mientras haya Solicitud pendiente o en_reclamo, el plazo no corre (no hay `vence_en`) y el pago queda bloqueado por D-32 (mensaje de solicitud, no de plazo).
- Exención: con habilitación vigente (Pago validado, o Autorizada con cobertura >= 100) no corre plazo. Una Autorizada con cobertura parcial NO exime: el Paciente debe pagar el saldo (D-38) y el plazo corre desde el cierre de la solicitud.
- Solo bloquea pagos nuevos; NO bloquea reservas de turno (ajusta D-37).

---

## Alcance frontend

- Tipos: `Presupuesto.vence_en` y `Presupuesto.vencido` en `src/types/index.ts`.
- Pantalla Paciente (`Presupuesto.tsx`): muestra aviso de plazo vigente o vencido, formatea con zona `America/Argentina/Buenos_Aires` y suma `vencido` a `bloqueaPago`.
- El frontend **no recalcula nada**: muestra lo que devuelve el backend. Con la pantalla abierta, el aviso no se refresca solo; si el plazo vence mientras tanto, el backend rechaza con 409 y el hook muestra el mensaje en el `Alert` de error.

---

## Cambios en el adaptador `integraciones/obras_sociales/`

Ninguno.

---

## Tests

Backend (`gestion_economica/tests.py`):
- `PlazoPagoTests`: pruebas de `calcular_plazo_pago` y `validar_plazo_pago` (vence_en, vencido, referencia, reinicio por cierre de Solicitud, exención por habilitación vigente, no exención con Solicitud pendiente/en_reclamo).
- `PresupuestoPlazoEndpointTests`: pruebas de `GET /gestion-economica/presupuestos/{id_estudio}` que expone `vence_en` y `vencido`.
- Casos de plazo en `BloqueoPorSolicitudPagoTests`: `test_pago_particular_plazo_vencido_no_se_paga`, `test_pago_particular_plazo_vigente_se_paga`, `test_pago_particular_plazo_vencido_pero_solicitud_rechazada_ayer_se_paga`, `test_pago_particular_plazo_vencido_pero_solicitud_pendiente_sigue_bloqueado`, `test_preferencia_mp_plazo_vencido_no_se_crea`, `test_preferencia_mp_plazo_vigente_se_crea`, `test_preferencia_mp_plazo_vencido_pero_solicitud_rechazada_ayer_se_paga`, `test_preferencia_mp_plazo_vencido_pero_solicitud_pendiente_sigue_bloqueado`.

Backend (`gestion_economica/tests_mercadopago.py`):
- `test_webhook_aprobado_presupuesto_vencido_se_registra_igual` (P-55): el webhook de MP registra el pago aunque haya vencido el plazo.

Frontend:
- Build/lint/typecheck OK.
- Verificación manual: aviso de plazo vigente/vencido en `Presupuesto.tsx`, formateo con zona `America/Argentina/Buenos_Aires`, `vencido` suma a `bloqueaPago`.

---

## Checklist de pasos (commits chicos)

1. **Commit 1 — Documentación D-40:** `DECISIONES.md` registra D-40 (v1.20), resuelve P-54 por criterio del proyecto, ajusta D-37, suma P-62 como pendiente de confirmación del PO. **[HECHO]**
2. **Commit 2 — Servicio de plazo:** `PLAZO_PAGO_DIAS`, `calcular_plazo_pago`, `validar_plazo_pago` en `gestion_economica/services.py`; `habilitacion_vigente` importado localmente. **[HECHO]**
3. **Commit 3 — Enganche a tarjeta y MP:** `validar_plazo_pago` en `registrar_pago_particular` (canal tarjeta) y en `crear_preferencia_mp` (`services_mercadopago.py`), justo después de `validar_bloqueo_por_solicitud`. No se valida en webhook ni en retorno de MP (P-55 sigue abierto). **[HECHO]**
4. **Commit 4 — Exponer `vence_en`/`vencido` en el presupuesto:** `GET /gestion-economica/presupuestos/{id_estudio}` devuelve `vence_en` y `vencido` en `PresupuestoOut` (`schemas.py`). **[HECHO]**
5. **Commit 5 — Frontend:** tipos `Presupuesto.vence_en` y `vencido` en `types/index.ts`; `Presupuesto.tsx` muestra aviso de plazo vigente/vencido, formatea con zona `America/Argentina/Buenos_Aires`, suma `vencido` a `bloqueaPago`. **[HECHO]**

Los tests se escribieron dentro de los commits 2 a 5 (cada commit con sus tests).

6. **Commit 6 — Actualización de documentación:** planes 08 y 09, `DECISIONES.md` (S21: D-31 a D-40). **[PENDIENTE]**
7. **Commit 7 — Verificación general:** suite completa, build/lint/typecheck y recorrido manual; revisión revisor-backend y revisor-calidad. La confirmación del PO sigue pendiente en P-62. **[PENDIENTE]**

---

## Cómo se verifica

- Tests backend: `poetry run python manage.py test gestion_economica --settings=config.test_settings`
- Frontend: `npm run build && npm run lint && npm run typecheck` OK.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Limitaciones documentadas

1. El retorno y el webhook de Mercado Pago registran el pago aunque haya vencido el plazo (P-55 sigue abierto).
2. Con la pantalla abierta, el aviso no se refresca solo: si el plazo vence mientras tanto, el backend rechaza con 409 y el hook muestra el mensaje en el `Alert` de error.
3. La confirmación del PO está pendiente en P-62.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
