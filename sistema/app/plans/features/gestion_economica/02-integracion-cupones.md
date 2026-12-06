# Plan — Integración y Flujo de Cupones (Feature 2)

**Fase:** 08

**Objetivo:** Adaptar `sistema/app/integraciones/vouchers/` al contrato real del Grupo 4 (`CUPONES-API.md` / Edge Function `cupones-api` en Supabase, header `X-API-Key`, sin `p_grupo_id` ni Bearer), exponer operaciones de dominio del core (crear lote por Gerente, asignar a Médico, asignar a Paciente, validar para canje, canjear) que mapeen 1:1 a endpoints reales, sincronizar modelo local `Cupon` (agregar `fecha_vencimiento` y `estado`), y proteger asignaciones con `@transaction.atomic` + `select_for_update()` para garantizar `ESC-74` / `CT-06/07` (no superar disponibilidad ni asignar dos veces la misma unidad). Mantener `config/test_settings.py` forzando `stub` en tests y cubrir HTTP real con `MockTransport`.

**Análisis:** Consulta a `analista-requerimientos` resuelta. `D-19`: Gerente crea conjuntamente cantidad con porcentaje → asigna grupo/cantidad a médico interno → médico asigna digitalmente unidad a paciente (reduce disponibilidad) → **asignar ≠ aplicar al Pago** (canje posterior). `ESC-30`–`32` / `ESC-74`: Flujo de estados `disponible` → `medico` → `paciente` → `usado`. `CT-06/07`: Disponibilidad y exclusividad concurrente. `P-07`: Límites, fijo adicional, obra social, vigencias pendientes — implementar vencimiento 30 días (contrato real) y validar vigencia en canje. Contrato Grupo 4 (`CUPONES-API.md`): `GET /cupones` (filtros estado/medico_id/gerente_id), `POST /generar_cupones_gerencia` (p_gerente_id, p_cantidad, p_porcentaje_descuento → estado `disponible`, vencimiento 30d), `POST /asignar_cupon_a_medico` (p_gerente_id, p_medico_id, p_codigo → estado `medico`), `POST /asignar_cupon_a_paciente` (p_medico_id, p_paciente_id, p_codigo → estado `paciente`, 409 si paciente ya tuvo cupón en grupo), `POST /canjear_cupon` (p_paciente_id, p_codigo → estado `usado`, 409 si ya usado). Errores: 400 (inválido/vencido), 403 (gerente duplicado), 404 (código inexistente o no corresponde), 409 (usado / paciente duplicado en grupo), 401 (clave inválida), 503 (interno).

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** completada

## Checklist de pasos

### Migración — Modelo `Cupon` (`sistema/app/gestion_economica/models.py` + migración)
- [x] En `models.py` agregar función módulo-nivel:
  ```python
  def default_vencimiento_cupon():
      from django.utils import timezone
      from datetime import timedelta
      return timezone.now() + timedelta(days=30)
  ```
- [x] Agregar `fecha_vencimiento = models.DateTimeField(default=default_vencimiento_cupon)` (callable, no expresión evaluada al importar).
- [x] Agregar `estado = models.CharField(max_length=20, choices=[('disponible','Disponible'),('medico','Médico'),('paciente','Paciente'),('usado','Usado')], default='disponible')`.
- [x] `makemigrations` → `0003_cupon_vencimiento_estado.py`.
- [x] Nota: `id_medico` y `id_paciente` ya existen (nullable). `estado` refleja la cadena del contrato real; `fecha_vencimiento` para validar vigencia (P-07).

### Backend — Integración `vouchers` Protocolo (`sistema/app/integraciones/vouchers/protocolo.py`)
- [x] Actualizar `ClienteVouchers(Protocol)` para exponer operaciones de dominio del core:
  - `generar_lote(gerente_id: str, cantidad: int, porcentaje: Decimal) -> list[CuponExterno]` — mapea a `POST /generar_cupones_gerencia`.
  - `asignar_a_medico(gerente_id: str, medico_id: str, codigo: str) -> ValidacionCupon` — mapea a `POST /asignar_cupon_a_medico`.
  - `asignar_a_paciente(medico_id: str, paciente_id: str, codigo: str) -> ValidacionCupon` — mapea a `POST /asignar_cupon_a_paciente`.
  - `validar_para_canje(paciente_id: str, codigo: str) -> ValidacionCupon` — mapea a `GET /cupones?codigo=...` + validación local (vigencia, estado `paciente`, pertenencia).
  - `canjear(paciente_id: str, codigo: str) -> ValidacionCupon` — mapea a `POST /canjear_cupon`.
  - `listar_por_medico(medico_id: str, **filtros) -> Page[CuponExterno]` — `GET /cupones?medico_id=...`.
  - `listar_por_gerente(gerente_id: str, **filtros) -> Page[CuponExterno]` — `GET /cupones?gerente_id=...`.
- [x] `CuponExterno` agregar: `estado` (str), `fecha_vencimiento` (datetime), `gerente_id` (str), `medico_id` (str|None), `paciente_id` (str|None).
- [x] `ValidacionCupon` agregar: `estado_nuevo` (str|None), `detalle` (str|None).

### Backend — Integración `vouchers` Cliente HTTP (`sistema/app/integraciones/vouchers/cliente_http.py`) — **REESCRIBIR COMPLETO**
- [x] `class ClienteHttpVouchers(ClienteHttpBase)`:
  - `servicio = "Vouchers"`
  - `encabezados() -> {"X-API-Key": self.configuracion.clave, "Content-Type": "application/json"}`
  - `generar_lote(gerente_id, cantidad, porcentaje) -> list[CuponExterno]`: `POST /generar_cupones_gerencia` con body `{"p_gerente_id": gerente_id, "p_cantidad": cantidad, "p_porcentaje_descuento": str(porcentaje)}` → parsea respuesta `[{"codigo_cupon": "...", "porcentaje": N}]` → lista `CuponExterno(estado="disponible", fecha_vencimiento=now+30d, gerente_id=gerente_id)`.
  - `asignar_a_medico(gerente_id, medico_id, codigo) -> ValidacionCupon`: `POST /asignar_cupon_a_medico` con body `{"p_gerente_id": gerente_id, "p_medico_id": medico_id, "p_codigo": codigo}` → 200 `true` → `ValidacionCupon(codigo, True, estado_nuevo="medico")`.
  - `asignar_a_paciente(medico_id, paciente_id, codigo) -> ValidacionCupon`: `POST /asignar_cupon_a_paciente` con body `{"p_medico_id": medico_id, "p_paciente_id": paciente_id, "p_codigo": codigo}` → 200 `true` → `ValidacionCupon(..., estado_nuevo="paciente")`; 409 → `ValidacionCupon(codigo, False, "Paciente ya tiene cupón en el grupo", estado_nuevo=None)`.
  - `canjear(paciente_id, codigo) -> ValidacionCupon`: `POST /canjear_cupon` con body `{"p_paciente_id": paciente_id, "p_codigo": codigo}` → 200 `true` → `ValidacionCupon(..., estado_nuevo="usado")`; 409 → `ValidacionCupon(codigo, False, "Cupón ya usado", estado_nuevo=None)`.
  - `listar_por_medico(medico_id, pagina=1, por_pagina=20) -> Page[CuponExterno]`: `GET /cupones?medico_id=...&pagina=...&por_pagina=...` → mapea items a `CuponExterno`.
  - `listar_por_gerente(gerente_id, pagina=1, por_pagina=20) -> Page[CuponExterno]`: `GET /cupones?gerente_id=...`.
  - Manejo errores: 401→`IntegracionNoDisponible`, 403/404/409→`IntegracionRechazada` (con `detalle_proveedor`), 503/red→`IntegracionNoDisponible` (reintento 1 vez en GET).

### Backend — Integración `vouchers` Stub (`sistema/app/integraciones/vouchers/stub.py`)
- [x] Estado en memoria: `_cupones: dict[codigo, dict]` con campos `porcentaje`, `estado` (`disponible`/`medico`/`paciente`/`usado`), `fecha_vencimiento` (now+30d), `gerente_id`, `medico_id`, `paciente_id`, `grupo_id` (derivado de gerente).
- [x] `generar_lote`: crea N cupones con `codigo="SIM-{n:06d}"`, `estado="disponible"`, `fecha_vencimiento=now+30d`, `gerente_id` dado.
- [x] `asignar_a_medico`: valida que cupón exista, `estado=="disponible"`, `gerente_id` coincida → set `estado="medico"`, `medico_id`.
- [x] `asignar_a_paciente`: valida cupón exista, `estado=="medico"`, `medico_id` coincida, paciente **no tenga cupón previo en mismo grupo** (buscar en `_cupones` por `paciente_id` y `grupo_id` donde `estado!="disponible"`) → 409 si duplicado; set `estado="paciente"`, `paciente_id`.
- [x] `validar_para_canje`: valida cupón exista, `estado=="paciente"`, `paciente_id` coincida, `fecha_vencimiento > now()`.
- [x] `canjear`: valida igual que `validar_para_canje` → set `estado="usado"`.
- [x] `listar_por_medico` / `listar_por_gerente`: filtra en memoria con paginación.
- [x] Thread-safe (`threading.Lock`), `reiniciar()` para tests.

### Backend — Schemas Cupones (`sistema/app/gestion_economica/schemas.py`)
- [x] `CuponLoteIn`: `gerente_id: str`, `cantidad: int` (≥1), `porcentaje_descuento: Decimal` (0< ≤100).
- [x] `CuponLoteOut`: `cupones: list[CuponResumen]` — `codigo`, `porcentaje`, `estado`, `fecha_vencimiento`, `gerente_id`.
- [x] `CuponAsignarMedicoIn`: `gerente_id: str`, `medico_id: str` (**sin `codigo`**; viene en path `/cupones/{codigo}/asignar-medico`).
- [x] `CuponAsignarPacienteIn`: `medico_id: str`, `paciente_id: str` (**sin `codigo`**; viene en path `/cupones/{codigo}/asignar-paciente`).
- [x] `CuponValidarOut`: `codigo: str`, `valido: bool`, `motivo: str | None`, `estado_nuevo: str | None`, `porcentaje: Decimal | None`, `fecha_vencimiento: datetime | None`.
- [x] `CuponCanjearIn`: `paciente_id: str`, `codigo: str`.
- [x] `CuponOut`: `id_cupon`, `codigo`, `porcentaje_descuento`, `estado`, `fecha_vencimiento`, `id_usuario` (gerente), `id_medico`, `id_paciente`, `fecha_creacion`, `fecha_actualizacion`.
- [x] `CuponPageOut`: paginación estándar + `items: list[CuponOut]`.

### Backend — Services Cupones (`sistema/app/gestion_economica/services.py`)
- [x] `crear_cupones_gerencia(actor: Usuario, payload: CuponLoteIn) -> CuponLoteOut`:
  - `requiere_rol(actor, GERENTE_MEDICO)`.
  - Valida que `actor.id_usuario == payload.gerente_id` (o CT: gerente_id = ID interno del gerente).
  - Llama `integraciones.obtener_cliente("vouchers").generar_lote(...)`.
  - **Persiste localmente**: para cada cupón devuelto, `Cupon.objects.create(codigo=..., porcentaje_descuento=..., id_usuario=actor, estado="disponible", fecha_vencimiento=...)`.
  - Retorna `CuponLoteOut` con datos locales (incluye `id_cupon` PK).
- [x] `asignar_cupon_a_medico(actor: Usuario, codigo: str, payload: CuponAsignarMedicoIn) -> CuponValidarOut`:
  - `requiere_rol(actor, GERENTE_MEDICO)` + valida `actor.id_usuario == payload.gerente_id`.
  - `@transaction.atomic`: `cupon = Cupon.objects.select_for_update().get(codigo=codigo)` → valida `cupon.estado == "disponible"`, `cupon.id_usuario_id == payload.gerente_id`.
  - Llama integración `asignar_a_medico(gerente_id=payload.gerente_id, medico_id=payload.medico_id, codigo=codigo)` → si OK: `cupon.estado = "medico"`, `cupon.id_medico_id = payload.medico_id`, `cupon.save()`.
  - Retorna `CuponValidarOut` con `valido=True`, `estado_nuevo="medico"`.
- [x] `asignar_cupon_a_paciente(actor: Usuario, codigo: str, payload: CuponAsignarPacienteIn) -> CuponValidarOut`:
  - `requiere_rol(actor, MEDICO_TRATANTE)` + valida `actor.id_usuario == payload.medico_id`.
  - `@transaction.atomic`: `cupon = Cupon.objects.select_for_update().get(codigo=codigo)` → valida `estado=="medico"`, `id_medico_id == payload.medico_id`.
  - **Validar paciente no tiene cupón previo en grupo**: consultar BD local por `id_paciente` + grupo (gerente = `cupon.id_usuario_id`) → si existe con `estado!="disponible"` → `ErrorDeDominio` / 409.
  - Llama integración `asignar_a_paciente(medico_id=payload.medico_id, paciente_id=payload.paciente_id, codigo=codigo)` → si OK: `cupon.estado = "paciente"`, `cupon.id_paciente_id = payload.paciente_id`, `cupon.save()`.
  - Retorna `CuponValidarOut`.
- [x] `validar_cupon_para_canje(actor: Usuario, codigo: str, paciente_id: int = None) -> CuponValidarOut`:
  - `requiere_rol(actor, PACIENTE, MEDICO_TRATANTE)` + pertenencia (paciente dueño o médico asignado).
  - Llama integración `validar_para_canje(...)` (o validación local BD + integración para vigencia real).
  - Retorna `CuponValidarOut` con `porcentaje_descuento` si válido.
- [x] `canjear_cupon(actor: Usuario, payload: CuponCanjearIn) -> CuponValidarOut`:
  - `requiere_rol(actor, PACIENTE)` + pertenencia (paciente dueño).
  - `@transaction.atomic`: `cupon = Cupon.objects.select_for_update().get(codigo=payload.codigo)` → valida `estado=="paciente"`, `id_paciente_id == payload.paciente_id`, `fecha_vencimiento > now()`.
  - Llama integración `canjear(...)` → si OK: `cupon.estado = "usado"`, `cupon.save()`.
  - Retorna `CuponValidarOut`.
- [x] `listar_cupones_medico(actor: Usuario, pagina=1, por_pagina=20) -> CuponPageOut`:
  - `requiere_rol(actor, MEDICO_TRATANTE)` → `Cupon.objects.filter(id_medico=actor).order_by('-fecha_creacion')` paginado.
- [x] `listar_cupones_gerente(actor: Usuario, pagina=1, por_pagina=20) -> CuponPageOut`:
  - `requiere_rol(actor, GERENTE_MEDICO)` → `Cupon.objects.filter(id_usuario=actor).order_by('-fecha_creacion')` paginado.

### Backend — Controller (`sistema/app/gestion_economica/controller.py`)
- [x] `POST /cupones/gerencia` — GERENTE, body `CuponLoteIn`, response `CuponLoteOut`.
- [x] `POST /cupones/{codigo}/asignar-medico` — GERENTE, path `codigo: str`, body `CuponAsignarMedicoIn` (solo `gerente_id`, `medico_id`), response `CuponValidarOut`.
- [x] `POST /cupones/{codigo}/asignar-paciente` — MEDICO, path `codigo: str`, body `CuponAsignarPacienteIn` (solo `medico_id`, `paciente_id`), response `CuponValidarOut`.
- [x] `POST /cupones/{codigo}/validar` — PACIENTE/MEDICO, body `{paciente_id}`, response `CuponValidarOut`.
- [x] `POST /cupones/{codigo}/canjear` — PACIENTE, body `CuponCanjearIn`, response `CuponValidarOut` (interno: llamado desde `POST /pagos/{id}/aplicar-cupon` Feature 3).
- [x] `GET /cupones/medico` — MEDICO, query `pagina`, `por_pagina`, response `CuponPageOut`.
- [x] `GET /cupones/gerente` — GERENTE, query `pagina`, `por_pagina`, response `CuponPageOut`.

### Backend — Tests
- [x] `integraciones/tests.py` — `VouchersHttpTests` con `MockTransport`:
  - `test_generar_lote_http`: POST `/generar_cupones_gerencia` → 200, parsea códigos, estado `disponible`.
  - `test_asignar_a_medico_http`: POST `/asignar_cupon_a_medico` → 200, estado `medico`.
  - `test_asignar_a_paciente_http`: POST `/asignar_cupon_a_paciente` → 200, estado `paciente`; 409 paciente duplicado en grupo.
  - `test_canjear_http`: POST `/canjear_cupon` → 200, estado `usado`; 409 ya usado.
  - `test_listar_por_medico_http`: GET `/cupones?medico_id=...` → página.
  - `test_errores_401_403_404_503`: headers, códigos, `IntegracionNoDisponible`/`IntegracionRechazada`.
- [x] `gestion_economica/tests.py` — `CuponesServicesTests`:
  - `test_crear_cupones_gerencia_persiste_local`: crea lote → N filas `Cupon` en BD con `estado=disponible`, `fecha_vencimiento=now+30d`.
  - `test_asignar_a_medico_concurrencia`: dos requests simultáneos mismo cupón → `select_for_update` serializa, uno OK, otro `ErrorDeDominio` (estado cambiado).
  - `test_asignar_a_paciente_duplicado_grupo`: paciente ya tiene cupón en mismo grupo (gerente) → 409.
  - `test_validar_y_canjear_vigencia`: cupón vencido → `valido=False`, motivo "vencido".
  - `test_canjear_actualiza_estado_local_y_integracion`: `estado="usado"` en BD + llamada integración.
  - `test_listar_medico_gerente_paginacion`: filtros correctos.

### Frontend — Types (`sistema/frontend/src/types/index.ts`)
- [x] `CuponLotePayload`, `CuponLoteResponse`, `CuponAsignarMedicoPayload`, `CuponAsignarPacientePayload`, `CuponValidarResponse`, `CuponCanjearPayload`, `Cupon`, `CuponPage` — ya implementados (types/index.ts:255-354).

### Frontend — Services/Hook
- [x] `services/gestionEconomica.ts`: `crearCuponesGerencia()`, `asignarCuponAMedico()`, `asignarCuponAPaciente()`, `validarCupon()`, `canjearCupon()`, `listarCuponesMedico()`, `listarCuponesGerente()`, `obtenerCuponPaciente()` — ya implementados (gestionEconomica.ts:61-91).
- [x] `hooks/useGestionEconomica.ts`: wrappers con `useAuth` — ya implementados (useGestionEconomica.ts:139-177, 246-253).

### Frontend — Pantallas
- [x] `Gerente_Cupones.tsx`:
  - Formulario "Crear cupones": `POST /cupones/gerencia` (cantidad + % + asignar a médico + cantidad por médico → si cantidad por médico > 0, llama `POST /cupones/{codigo}/asignar-medico` en lote para cada cupón creado).
  - Tabla "Cupones creados": `GET /cupones/gerente` → columnas Código, %, Médico, Paciente, Estado (badge `disponible`/`medico`/`paciente`/`usado`), Vigencia, Acciones (Reasignar = `POST /cupones/{codigo}/asignar-medico` con nuevo médico).
- [x] `Medico_Cupones.tsx`:
  - Tabla "Cupones asignados por gerente": `GET /cupones/medico` → mismas columnas.
  - Formulario "Asignar cupón a paciente": select cupón con `estado=="disponible"` (o `medico` sin paciente) + buscar paciente → `POST /cupones/{codigo}/asignar-paciente`.

---

## Archivos que toca

### Backend — Core
- `sistema/app/gestion_economica/models.py` (campos nuevos)
- `sistema/app/gestion_economica/schemas.py` (schemas cupones)
- `sistema/app/gestion_economica/services.py` (servicios cupones)
- `sistema/app/gestion_economica/controller.py` (endpoints cupones)
- `sistema/app/gestion_economica/tests.py` (tests servicios)
- `sistema/app/gestion_economica/migrations/0003_cupon_vencimiento_estado.py` (NUEVO)

### Backend — Integración Vouchers
- `sistema/app/integraciones/vouchers/protocolo.py`
- `sistema/app/integraciones/vouchers/cliente_http.py` (REESCRIBIR)
- `sistema/app/integraciones/vouchers/stub.py`
- `sistema/app/integraciones/tests.py` (tests HTTP MockTransport)

### Frontend
- `sistema/frontend/src/types/index.ts`
- `sistema/frontend/src/services/gestionEconomica.ts`
- `sistema/frontend/src/hooks/useGestionEconomica.ts`
- `sistema/frontend/src/pages/gerente/Cupones.tsx`
- `sistema/frontend/src/pages/medico/Cupones.tsx`

---

## Cómo se verifica

- Tests integración HTTP: `poetry run python manage.py test integraciones --settings=config.test_settings` (MockTransport, cubre lote, asignar médico, asignar paciente, canjear, listar, errores 401/403/404/409/503).
- Tests servicios: `poetry run python manage.py test gestion_economica --settings=config.test_settings` (concurrencia `select_for_update`, validaciones vigencia/pertenencia/grupo, persistencia local sincronizada).
- Checklist endpoints: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para 7 endpoints.
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK.
- Verificación manual: `npm run dev` + `runserver` → Gerente crea lote + asigna a médico, Médico ve cupones + asigna a paciente, estados y vigencias sincronizados.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- **Contrato real Grupo 4:** `CUPONES-API.md`, base URL `https://vekuhonbpqtzakqbcoph.supabase.co/functions/v1/cupones-api`, header `X-API-Key: <CLAVE_GRUPO_4>` (en `.env` `INTEGRACION_VOUCHERS_KEY`), **sin** `p_grupo_id` ni `Authorization: Bearer`.
- **Estados cadena:** `disponible` → `medico` → `paciente` → `usado`. Vencimiento 30 días desde creación.
- **CT-06/07:** `@transaction.atomic` + `select_for_update()` en **todos** los servicios que mutan `Cupon` (asignar médico, asignar paciente, canjear). No usar `update()`/`bulk_update()`.
- **P-07:** Vencimiento 30 días implementado (contrato real). Límites cantidad, fijo adicional, obra social: **no implementar** hasta definición; registrar como CT pendiente.
- **D-36 (cálculo de importe):** el cupón se aplica sobre el resto tras el % de cobertura de la obra social. En esta feature el cupón solo cambia de estado a `usado`; el cálculo del importe neto con D-36 ocurre en Feature 3 (`registrar_pago_particular`) y Feature 5 (preferencia MP). No cambiar el flujo de canje de esta feature.
- **409 Paciente duplicado en grupo:** Validar en servicio `asignar_cupon_a_paciente` consultando BD local (cupones del mismo gerente/grupo con `id_paciente` y `estado!="disponible"`) **antes** de llamar integración.
- **config/test_settings.py:** Ya fuerza `INTEGRACION_VOUCHERS_MODO=stub` → tests unitarios no tocan red. Tests HTTP en `integraciones/tests.py` usan `MockTransport` con `entorno("vouchers", modo="http")`.
- **ninja-react-contract:** schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **api-error-handling:** `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.

---

## Cierre de seguimiento

- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.