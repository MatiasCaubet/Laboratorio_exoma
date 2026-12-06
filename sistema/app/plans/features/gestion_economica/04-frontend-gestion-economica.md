# Plan — Conexión Frontend de las 4 Pantallas (Feature 4)

**Fase:** 08

**Objetivo:** Conectar las 4 pantallas frontend existentes (`Admin_Presupuestos`, `Paciente_Presupuesto`, `Gerente_Cupones`, `Medico_Cupones`) a los endpoints reales de Django Ninja implementados en Features 1–3, reemplazando todos los datos mock. Ajustar flujos de UI para cumplir estrictamente `D-19` (asignar ≠ aplicar), `D-25` (Admin registra decisión OS, no botón "Solicitar cobertura"), `D-20`/`P-25` (reclamo con PDF, presentado por Administrativo), `D-16` (aviso de pago previo conservado), `D-32` (bloqueo pagos), `D-35` (exclusividad Pago/Autorizada), `D-36` (cálculo % OS primero, luego cupón).

**Análisis:** Pantallas creadas en Fase 4 (aprobada) con datos mock y estructura visual validada contra prototipo `.dc.html`. `exoma-ux-ui` + `ninja-react-contract`: schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`. `api-error-handling`: `api.ts` centraliza 401/403/422. Guards por rol ya implementados (`routes/guards.tsx`).

**Skills aplicadas:** `exoma-ux-ui`, `ninja-react-contract`, `api-error-handling`

**Estado:** completada

## Checklist de pasos

### Frontend — Infraestructura compartida (Features 1–3 ya crean)
- [x] `sistema/frontend/src/services/gestionEconomica.ts` — cliente API completo (ya definido en Features 1–3).
- [x] `sistema/frontend/src/hooks/useGestionEconomica.ts` — hook con `useAuth` + loading/error/toast (ya definido).
- [x] `sistema/frontend/src/types/index.ts` — todos los tipos `Presupuesto`, `ObraSocialCatalogo`, `Autorizacion`, `Cupon*`, `Pago*`, `RegistroFinanciero` (ya definido).

### Frontend — `Admin_Presupuestos.tsx` (`sistema/frontend/src/pages/admin/Presupuestos.tsx`)
- [x] **Estado local**: `presupuestosPendientes`, `autorizaciones`, `obrasSocialesCatalogo`, `loading`, `error`.
- [x] **Carga inicial** (`useEffect`):
  - `useListarEstudiosPendientes()` → `GET /api/estudios?estado=Creado` (reusar endpoint estudios Fase 6/7) **O** `GET /api/presupuestos/pendientes` (CT: crear endpoint dedicado en Feature 1 si no existe). → set `presupuestosPendientes`.
  - `useListarAutorizaciones()` → `GET /api/autorizaciones` → set `autorizaciones`.
  - `useListarObrasSociales()` → `GET /api/obras-sociales` (paginado, sin búsqueda) → set `obrasSocialesCatalogo` para selects.
- [x] **Tabla "Pendientes de presupuesto"**:
  - Columnas: Estudio, Paciente, Patologías, Genes, Hallazgos, Estado, Acción.
  - Botón "Emitir presupuesto" → abre modal/formulario inline con `id_estudio` preseleccionado.
- [x] **Formulario "Emitir presupuesto"**:
  - Campos: Estudio (select disabled con preselección), Paciente (readonly), Patologías (readonly), Total genes (readonly), Genes adicionales (number ≥0), Hallazgos secundarios (checkbox).
  - Cálculo en cliente: `total = 500 + genes_adicionales * 30` (mostrar en vivo).
  - Submit → `useEmitirPresupuesto({id_estudio, cantidad_genes_adicionales, hallazgos_secundarios})` → toast éxito → recarga tabla + cierra modal.
  - Errores: 422 (estudio no en Creado, genes inválidos) → toast error.
- [x] **Tabla "Registro de decisión de obra social"**:
  - Datos de `autorizaciones` (ya cargadas).
  - Columnas: Estudio, Paciente, Obra social, Nº afiliado, Decisión (badge `Autorizada` verde / `Rechazada` rojo), Fecha, Registrado por.
  - Fila con botones "Registrar Autorizada" / "Registrar Rechazada" **solo si no hay decisión `Autorizada` previa para ese estudio** (lógica: `!autorizaciones.find(a => a.id_estudio===estudio.id && a.resultado==='Autorizada')`) **y no existe `Pago` para ese estudio (D-35)**.
  - Click botón → modal confirmación → `useRegistrarAutorizacion({id_estudio, id_obra_social, resultado})` → toast éxito → recarga tabla.
  - Select Obra social: opciones de `obrasSocialesCatalogo` (label `nombre`, value `id`).
  - Input "Nº afiliado" requerido.
  - **Validación D-35:** al registrar `Autorizada`, verificar que no exista `Pago` para el estudio; mostrar error si lo hay.
- [x] **Validaciones UI**: botones deshabilitados si loading; select OS requerido para Autorizada; Nº afiliado requerido.

### Frontend — `Paciente_Presupuesto.tsx` (`sistema/frontend/src/pages/paciente/Presupuesto.tsx`)
- [x] **Estado**: `presupuesto`, `obrasSociales`, `autorizacion`, `pagos`, `cuponAsignado`, `loading`, `error`.
- [x] **Carga inicial**:
  - `useObtenerPresupuesto(estudioId)` → `GET /api/presupuestos/{estudio_id}` → set `presupuesto` (desglose base/adicionales/hallazgos/total).
  - `useListarObrasSociales()` → `GET /api/obras-sociales` → set `obrasSociales` (para catálogo solo lectura).
  - `useListarAutorizaciones(estudioId)` → `GET /api/autorizaciones?estudio_id=` → set `autorizacion` (última decisión).
  - `useObtenerPagos(estudioId)` → `GET /api/pagos/estudio/{estudio_id}` → set `pagos`.
  - `useValidarCuponPaciente()` → `GET /api/cupones/paciente` (nuevo endpoint Feature 4) → set `cuponAsignado` (código, %, vigencia, estado).
- [x] **Sección "Presupuesto"**: render desde `presupuesto` (Card con rows base/adicionales/hallazgos/total).
- [x] **Sección "Opción A · Pago particular"**:
  - Texto informativo: "Pago simulado en una única operación (sin pasarela real)."
  - **Bloqueo D-32:** si hay solicitud de obra social pendiente o reclamo en curso, deshabilitar botón de pago y mostrar mensaje de bloqueo.
  - **Habilitación económica completa D-35:** si existe `Autorizada` (sin Pago), mostrar "Habilitación económica completa" y no permitir pago particular.
  - **Cupón asignado**: si `cuponAsignado` existe y `estado==='paciente'` y `vigente` → muestra Card "Cupón asignado por su médico: [CÓDIGO] · [XX]% · Vence [fecha]" + checkbox "Aplicar este cupón al pago".
  - **Botón "Pagar (simulado)"** → `useRegistrarPago({id_estudio, cupon_codigo: checkbox ? cuponAsignado.codigo : undefined})`.
    - Loading spinner en botón.
    - Éxito → toast "Pago registrado" + muestra `importe_neto` + badge "Cupón aplicado: XX%" si aplica.
    - Si `pagos.length > 0` (instancia previa por >5 inasistencias): **antes del botón**, muestra `Alert variant="warn"`: **"Existe un pago anterior conservado (D-16: más de 5 inasistencias). Esta es una nueva instancia de pago. El pago anterior no se devuelve ni borra."** + botón "Ver historial" → expande `pagos` listado (fecha, importe, origen, cupón).
  - **Cálculo D-36:** mostrar desglose: % de cobertura de obra social aplicado primero, luego cupón sobre el resto.
- [x] **Sección "Opción B · Obra social"**:
  - **SIN botón "Solicitar cobertura"** (D-25: Administrativo registra decisión; la solicitud la crea el Paciente en pantalla de Feature 7).
  - Muestra catálogo OS (select disabled / solo lectura) desde `obrasSociales`.
  - Muestra `autorizacion` si existe:
    - `Autorizada`: badge verde + "Decisión registrada: Autorizada · [fecha] · cargada por [admin]".
    - `Rechazada`: badge rojo + "Decisión registrada: Rechazada · [fecha] · cargada por [admin]".
  - Si `Rechazada` y no hay `Autorizada` posterior: muestra enlace a pantalla de reclamo (Feature 7).
- [x] **Sección "Reclamo ante rechazo de obra social"** (D-20, P-25 cerrados):
  - Solo visible si `autorizacion.resultado === 'Rechazada'` y no hay `Autorizada` posterior.
  - Enlace a pantalla de reclamo (Feature 7) con carga de PDF (hasta 5 MB), presentado por el Administrativo (POST /solicitudes/{id}/demanda). Repetición de a uno.
  - **NO** inputs, **NO** botón enviar, **NO** carga archivos en esta pantalla; la carga de PDF se hace en la pantalla dedicada de Feature 7.
  - Tag `P-25`: cerrado por D-20 (reclamo con PDF, presentado por Administrativo).

### Frontend — `Gerente_Cupones.tsx` (`sistema/frontend/src/pages/gerente/Cupones.tsx`)
- [x] **Estado**: `cupones`, `medicos`, `loading`, `error`, `creandoLote`.
- [x] **Carga inicial**:
  - `useListarCuponesGerente()` → `GET /api/cupones/gerente` → set `cupones`.
  - `useListarMedicos()` → `GET /api/usuarios/medicos` (endpoint existente Fase 5/6) → set `medicos` para selects.
- [x] **Formulario "Crear cupones"**:
  - Cantidad (number ≥1), Descuento % (number 1–100), Asignar a médico (select `medicos`), Cantidad por médico (number ≥1, ≤ Cantidad total).
  - Submit → `useCrearCuponesGerencia({gerente_id: user.id, cantidad, porcentaje_descuento, medico_id, cantidad_por_medico})`:
    - Llama `POST /api/cupones/gerencia` → recibe lote con códigos.
    - Si `cantidad_por_medico > 0`: para cada cupón creado, llama `POST /api/cupones/{codigo}/asignar-medico` con `medico_id` (en lote secuencial o `Promise.all`).
    - Toast éxito "N lote de cupones creados y asignados" → recarga `cupones`.
- [x] **Tabla "Cupones creados"**:
  - Datos de `cupones` (ya cargados).
  - Columnas: Cupón (código), Descuento (%), Médico asignado, Paciente, Estado (badge: `disponible`=verde, `medico`=azul, `paciente`=amarillo, `usado`=gris), Vigencia (fecha), Acciones.
  - Acciones por estado:
    - `disponible`: botón "Reasignar" → modal select médico → `POST /api/cupones/{codigo}/asignar-medico`.
    - `medico` / `paciente`: botón "Ver detalle" → modal con info completa (código, %, médico, paciente, estado, vigencia, fechas).
    - `usado`: badge "Usado" (sin acciones).
  - Columna Vigencia: formatear `fecha_vencimiento` locale `dd/MM/yyyy` + badge "Vencido" si `fecha_vencimiento < now()`.
- [x] **Flujo de datos** (footer informativo): mantener actualizado con estados reales.

### Frontend — `Medico_Cupones.tsx` (`sistema/frontend/src/pages/medico/Cupones.tsx`)
- [x] **Estado**: `cupones`, `pacientes`, `loading`, `error`.
- [x] **Carga inicial**:
  - `useListarCuponesMedico()` → `GET /api/cupones/medico` → set `cupones`.
  - `useBuscarPacientes(query)` → `GET /api/pacientes?buscar=` (endpoint existente Fase 6) → para autocomplete en asignar.
- [x] **Tabla "Cupones asignados por gerente"**:
  - Datos de `cupones`.
  - Columnas: Cupón, Descuento (%), Paciente, Estudio, Estado (badges), Vigencia, Acciones.
  - Acciones:
    - `disponible`: botón "Asignar a paciente" → abre modal.
    - `medico` / `paciente`: botón "Ver detalle" → modal.
    - `usado`: badge "Usado".
- [x] **Modal "Asignar cupón a paciente"** (cuando click "Asignar" en cupón `disponible`):
  - Cupón preseleccionado (readonly).
  - Buscar paciente: input con autocomplete `useBuscarPacientes` (DNI/nombre) → selecciona `paciente_id`.
  - Submit → `POST /api/cupones/{codigo}/asignar-paciente` con `medico_id: user.id`, `paciente_id`, `codigo`.
  - Éxito → toast "Cupón asignado a [Paciente]" → recarga tabla (cupón pasa a `paciente`, reduce disponibilidad).
  - Errores: 409 (paciente ya tiene cupón en grupo) → toast "Este paciente ya tiene un cupón asignado en este grupo"; 422 (cupón no disponible/vencido) → toast error.

---

## Archivos que toca

### Frontend (solo modificaciones, ya existen)
- `sistema/frontend/src/pages/admin/Presupuestos.tsx`
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx`
- `sistema/frontend/src/pages/gerente/Cupones.tsx`
- `sistema/frontend/src/pages/medico/Cupones.tsx`

### Frontend (infraestructura — creados en Features 1–3)
- `sistema/frontend/src/services/gestionEconomica.ts`
- `sistema/frontend/src/hooks/useGestionEconomica.ts`
- `sistema/frontend/src/types/index.ts`

---

## Cómo se verifica

- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK (TypeScript estricto, tipos espejo backend).
- Verificación manual integración completa: `npm run dev` + `poetry run python manage.py runserver` (SQLite):
  - **Admin**: emite presupuesto → ve en tabla; registra Autorizada/Rechazada → ve en tabla autorizaciones; Paciente ve decisión.
  - **Paciente**: ve presupuesto desglose; **no ve botón "Solicitar cobertura"**; ve decisión OS (Autorizada/Rechazada); si Rechazada ve reclamo informativo sin inputs; paga sin/con cupón → ve neto; si >5 inasistencias simulado → aviso pago anterior + nueva instancia.
  - **Gerente**: crea lote cupones + asigna a médico → ve en tabla con estados/vigencia; reasigna disponible.
  - **Médico**: ve cupones asignados → asigna a paciente → cupón pasa a `paciente`, vigencia visible; 409 si paciente duplicado en grupo.
- Tests backend (Features 1–3) cubren endpoints → frontend consume contratos válidos.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- **D-25 cumplimiento estricto:** `Paciente_Presupuesto` **no** tiene botón "Solicitar cobertura". Catálogo OS solo lectura. Decisión la registra Admin en `Admin_Presupuestos`. La solicitud de OS la crea el Paciente en pantalla de Feature 7.
- **D-20 / P-25 (cerrado):** reclamo con PDF (hasta 5 MB), presentado por Administrativo (POST /solicitudes/{id}/demanda). Ya no es solo texto informativo; hay pantalla dedicada en Feature 7.
- **D-19 cumplimiento:** `Gerente_Cupones` crea lote + asigna a médico (reduce disponibilidad gerente). `Medico_Cupones` asigna a paciente (reduce disponibilidad médico). **Aplicar al Pago** = canje (`POST /pagos/{id}/aplicar-cupon` Feature 3), operación distinta.
- **D-16 aviso:** `Paciente_Presupuesto` muestra alerta si `pagos.length > 1` (instancia previa) con texto exacto D-16.
- **D-32:** bloqueo de pagos (tarjeta, MP, tarjeta simulada) mientras solicitud de obra social pendiente o reclamo en curso.
- **D-35:** "Habilitación económica completa" también con Autorizada. Exclusividad Pago XOR Autorizada.
- **D-36:** cálculo de importe: % de cobertura de obra social primero, luego cupón sobre el resto.
- **P-25 reclamo:** cerrado por D-20. Tag `P-25` visible como cerrado.
- **Estados cupones sincronizados:** `disponible` (verde), `medico` (azul), `paciente` (amarillo), `usado` (gris). Vigencia con badge "Vencido" si expirado.
- **ninja-react-contract:** Types backend = fuente de verdad. Si backend cambia, regenerar `src/types/index.ts` (script o manual).
- **api-error-handling:** `api.ts` maneja 401→redirect login, 403→"Sin permiso para esta acción", 422→muestra `detail` del campo.

---

## Cierre de seguimiento

- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.