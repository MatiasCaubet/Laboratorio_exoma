# Plan — Pago Particular Simulado, Instancias y Canje (Feature 3)

**Fase:** 08

**Objetivo:** Implementar el pago particular simulado en una única operación por instancia (`PACIENTE` o `Tutor`), con canje opcional de cupón (valida pertenencia, vigencia, estado `paciente`, llama `canjear_cupon` en integración, vincula `OneToOne` en `Pago` — CT-07, invoca `_registrar_pago()` para `RegistroFinanciero` inmutable O26), y soporte de nueva instancia de pago cuando el estudio retorna a `Por pagar` por `> 5` inasistencias (D-16, ESC-69) conservando intacto el `Pago` anterior (sin borrar ni `QuerySet.update`/`delete`).

**Análisis:** Consulta a `analista-requerimientos` resuelta. `V04` / `ESC-12`: Pago particular simulado, una operación. `ESC-33` / `ESC-58` / `ESC-60` / `ESC-63`: Cupón opcional — validar vigencia y uso previo (módulo), aplicar descuento, canjear. `O26` / `ESC-59` / `ESC-69` / `D-16`: `RegistroFinanciero` inmutable (fuente única: pago XOR cobertura), `_registrar_pago()` idempotente, nueva instancia de pago tras >5 inasistencias **conserva pago anterior** (no borrar, no devolución). `P-10`: Contador inasistencias por Estudio sin reinicio (CT provisorio Fase 9); tras retorno a `Por pagar` solo habilita un Pago posterior; caso obra social e importe abiertos.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** planificada

## Checklist de pasos

### Backend — Schemas (`sistema/app/gestion_economica/schemas.py`)
- [ ] `PagoIn`: `id_estudio: int`, `origen: str` (default `"particular_simulado"`), `cupon_codigo: str | None`.
- [ ] `PagoConCuponIn`: `id_estudio: int`, `cupon_codigo: str` (requerido para endpoint aplicar cupón).
- [ ] `PagoOut`: `id_pago`, `importe`, `origen`, `id_estudio`, `id_cupon` (nullable, FK), `fecha_creacion`, `fecha_actualizacion`, `importe_neto` (si cupón: `importe * (1 - porcentaje/100)`), `porcentaje_descuento_aplicado` (nullable).
- [ ] `RegistroFinancieroOut`: `id`, `tipo: Literal["pago", "cobertura"]`, `fecha_creacion`, `pago_id | (autorizacion_id + obra_social_id)`.

### Backend — Services (`sistema/app/gestion_economica/services.py`)
- [ ] `registrar_pago_particular(actor: Usuario, payload: PagoIn) -> PagoOut`:
  - `requiere_rol(actor, PACIENTE)` + pertenencia (paciente del estudio o Tutor — P-29 CT).
  - Valida `Estudio` en `Por pagar` (o `Creado` si primera vez sin presupuesto — CT).
  - Obtiene `Presupuesto` del estudio → `importe = presupuesto.total_usd`.
  - `@transaction.atomic`:
    - Si `payload.cupon_codigo`:
      - Llama `validar_cupon_para_canje(actor, paciente_id, cupon_codigo)` → si `!valido` → `ErrorDeDominio` 422 (vencido/usado/ajeno).
      - **Canje real en misma transacción**: llama integración `canjear_cupon(paciente_id, cupon_codigo)` → si falla (409/404) → propaga error y rollback.
      - Actualiza cupón local: `cupon.estado = "usado"`, `cupon.save(update_fields=["estado", "fecha_actualizacion"])`.
      - Calcula `importe_neto = importe * (1 - porcentaje/100)`, `porcentaje_descuento = porcentaje`.
      - Crea `Pago.objects.create(id_estudio=estudio, importe=importe, origen=origen, id_cupon=cupon)`.
    - Sino:
      - Crea `Pago.objects.create(id_estudio=estudio, importe=importe, origen=origen, id_cupon=None)`.
      - `importe_neto = importe`, `porcentaje_descuento = None`.
    - Invoca `gestion_economica.integridad._registrar_pago(pago.id_pago)` → `RegistroFinanciero` (idempotente).
  - Retorna `PagoOut` con `importe_neto` y `porcentaje_descuento_aplicado` si cupón.
- [ ] `aplicar_cupon_a_pago(actor: Usuario, pago_id: int, cupon_codigo: str) -> PagoOut`:
  - **Endpoint auxiliar** para caso pago creado sin cupón (legacy o flujo diferido). Si `POST /api/pagos` ya permite `cupon_codigo`, este endpoint es opcional.
  - `requiere_rol(actor, PACIENTE)` + pertenencia (pago del estudio del paciente).
  - `pago = Pago.objects.select_for_update().get(pk=pago_id)` → valida `pago.id_cupon is None` (CT-07).
  - `@transaction.atomic`:
    - Llama `validar_cupon_para_canje(actor, paciente_id, cupon_codigo)` → `ErrorDeDominio` si inválido.
    - Llama integración `canjear_cupon(paciente_id, cupon_codigo)` → si falla → propaga.
    - `cupon.estado = "usado"`, `cupon.save()`.
    - `pago.id_cupon = cupon`, `pago.save()`.
  - Retorna `PagoOut` actualizado con `importe_neto` recalculado.
- [ ] `obtener_pagos_estudio(actor: Usuario, id_estudio: int) -> list[PagoOut]`:
  - `requiere_rol(actor, PACIENTE, ADMINISTRATIVO)` + pertenencia.
  - `Pago.objects.filter(id_estudio=id_estudio).order_by('-fecha_creacion')` → lista `PagoOut`.
- [ ] `obtener_registro_financiero(actor: Usuario, id_estudio: int) -> RegistroFinancieroOut | None`:
  - `requiere_rol(actor, ADMINISTRATIVO)`.
  - `RegistroFinanciero.objects.filter(Q(pago__id_estudio=id_estudio) | Q(autorizacion__id_estudio=id_estudio)).first()` → mapea.

### Backend — Controller (`sistema/app/gestion_economica/controller.py`)
- [ ] `POST /pagos` — PACIENTE, body `PagoIn`, response `PagoOut`, errores 401/403/404/422 (estudio no en Por pagar, cupón inválido).
- [ ] `POST /pagos/{pago_id}/aplicar-cupon` — PACIENTE, body `PagoConCuponIn` (solo `cupon_codigo`), response `PagoOut`, errores 401/403/404/409 (pago ya tiene cupón), 422 (cupón inválido/vencido/usado/ajeno).
- [ ] `GET /pagos/estudio/{estudio_id}` — PACIENTE/ADMIN, response `list[PagoOut]`.
- [ ] `GET /registros-financieros/{estudio_id}` — ADMIN, response `RegistroFinancieroOut | 404`.

### Backend — Tests (`sistema/app/gestion_economica/tests.py`)
- [ ] `test_registrar_pago_sin_cupon`: paciente, estudio Por pagar → `Pago` creado, `_registrar_pago` invocado, `RegistroFinanciero` tipo `pago`, importe = presupuesto total.
- [ ] `test_registrar_pago_con_cupon_valido_atomico`: cupón asignado al paciente, vigente, estado `paciente` → `POST /api/pagos` con `cupon_codigo` → en **misma transacción** valida, canjea (integración), actualiza `cupon.estado="usado"`, crea `Pago(id_cupon=cupon)`, invoca `_registrar_pago` → `importe_neto` con descuento, `porcentaje_descuento_aplicado` seteado, cupón ya `usado` en BD + integración.
- [ ] `test_registrar_pago_cupon_vencido_falla_transaccion`: cupón vencido → `POST /api/pagos` → 422, **no crea Pago**, no invoca `_registrar_pago`, cupón sin cambios (rollback atómico).
- [ ] `test_aplicar_cupon_a_pago_auxiliar`: pago creado sin cupón → `POST /pagos/{id}/aplicar-cupon` → canjea + vincula + `_registrar_pago` idempotente.
- [ ] `test_aplicar_cupon_vencido`: cupón con `fecha_vencimiento < now()` → 422 "Cupón vencido".
- [ ] `test_aplicar_cupon_ya_usado`: cupón `estado="usado"` → integración devuelve 409 → 409 "Cupón ya usado".
- [ ] `test_aplicar_cupon_ajeno`: cupón `id_paciente != paciente_actor` → 422 "Cupón no pertenece al paciente".
- [ ] `test_aplicar_cupon_pago_ya_tiene_cupon`: `Pago.id_cupon` not null → 409 "El pago ya tiene un cupón aplicado".
- [ ] `test_registrar_pago_idempotente_registrar_pago`: dos llamadas `_registrar_pago(pago_id)` → mismo `RegistroFinanciero` (get_or_create).
- [ ] `test_registro_financiero_inmutable`: intento `save()`/`delete()` en `RegistroFinanciero` → `ValueError` (constraint + `@property` en modelo).
- [ ] `test_nueva_instancia_pago_tras_inasistencias`: simulado (CT): estudio con `Pago` previo → cambio estado a `Por pagar` (D-16, >5 inasistencias) → nuevo `POST /pagos` crea **segundo** `Pago` con mismo `id_estudio`, `RegistroFinanciero` nuevo vinculado al segundo pago, **primer pago intacto** (cuenta 2 pagos, 2 registros financieros tipo pago).
- [ ] `test_obtener_pagos_estudio_lista_ambas_instancias`: GET devuelve ambos pagos ordenados por fecha desc.

### Frontend — Types (`sistema/frontend/src/types/index.ts`)
- [ ] `PagoPayload`, `PagoConCuponPayload`, `Pago`, `RegistroFinanciero`.

### Frontend — Services/Hook
- [ ] `services/gestionEconomica.ts`: `registrarPago()`, `aplicarCuponAPago()`, `obtenerPagos()`, `obtenerRegistroFinanciero()`.
- [ ] `hooks/useGestionEconomica.ts`: wrappers.

### Frontend — Pantalla `Paciente_Presupuesto.tsx` (actualizaciones Feature 3)
- [ ] Botón "Pagar (simulado)" → llama `POST /api/pagos` con `id_estudio` + `cupon_codigo` si checkbox "Aplicar cupón" marcado.
- [ ] Checkbox "Aplicar cupón" **solo visible/habilitado** si hay cupón asignado al paciente (estado `paciente`, vigente) — dato de `GET /api/cupones/validar` o contexto.
- [ ] Si pago exitoso: muestra "Pago registrado" + `importe_neto` + badge "Cupón aplicado: XX%" si aplica.
- [ ] Si ya existe pago previo (instancia anterior por >5 inasistencias): muestra aviso **"Existe un pago anterior conservado (D-16). Esta es una nueva instancia de pago."** + link/accordion para ver historial de pagos (`GET /api/pagos/estudio/{id}`).
- [ ] Si cupón inválido al pagar: error inline "Cupón vencido / ya usado / no le pertenece".

---

## Archivos que toca

### Backend
- `sistema/app/gestion_economica/schemas.py` (schemas pagos)
- `sistema/app/gestion_economica/services.py` (servicios pagos)
- `sistema/app/gestion_economica/controller.py` (endpoints pagos)
- `sistema/app/gestion_economica/tests.py` (tests pagos + registro financiero)
- `sistema/app/gestion_economica/integridad.py` (ya existe, no tocar)

### Frontend
- `sistema/frontend/src/types/index.ts`
- `sistema/frontend/src/services/gestionEconomica.ts`
- `sistema/frontend/src/hooks/useGestionEconomica.ts`
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx`

---

## Cómo se verifica

- Tests: `poetry run python manage.py test gestion_economica --settings=config.test_settings` (cubre pago sin/con cupón, aplicar cupón, validaciones vigencia/pertenencia/estado, `_registrar_pago` idempotente, `RegistroFinanciero` inmutable, nueva instancia >5 inasistencias conserva pago anterior).
- Checklist endpoints: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para 4 endpoints.
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK.
- Verificación manual: `npm run dev` + `runserver` → Paciente paga sin cupón → ve pago; paga con cupón válido → ve neto con descuento; intenta cupón vencido/usado/ajeno → error; simula >5 inasistencias (cambio manual estado a Por pagar) → nueva instancia de pago, pago anterior visible en historial.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- **Orden de operaciones:** `POST /pagos` **valida** cupón (si se provee) y calcula neto, pero **no canjea**. El canje real es `POST /pagos/{id}/aplicar-cupon` (separado) → llama integración `canjear_cupon` → vincula `Pago.id_cupon`. Esto permite: pagar sin cupón → después decidir aplicar cupón (antes de turno), o pagar con cupón validado → confirmar canje. CT derivado.
- **CT-07:** `Pago.id_cupon` es `OneToOneField` (UNIQUE) → un cupón se aplica a lo sumo a 1 pago. Servicio `aplicar_cupon_a_pago` valida `pago.id_cupon is None` antes de canjear.
- **D-16 / ESC-69 / P-10:** Nueva instancia de pago = nuevo `Pago` + nuevo `RegistroFinanciero` (tipo pago). `Pago` anterior **no se borra**, **no se modifica** (`importe`, `origen`, `id_cupon` intactos). No usar `QuerySet.update`/`delete` en modelos financieros (app/AGENTS.md).
- **Importe bruto vs neto:** `Pago.importe` = bruto (presupuesto total). `PagoOut.importe_neto` y `porcentaje_descuento_aplicado` son campos calculados en response para UI. En BD solo guarda bruto + FK cupón.
- **Tutor (P-29):** `requiere_rol(PACIENTE)` + pertenencia extendida a Tutor cuando se defina (CT: por ahora solo paciente dueño).
- **ninja-react-contract:** schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **api-error-handling:** `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.