# Plan — Fase 08: Gestión Económica (WBS t-3-6)

**Objetivo:** Implementar el flujo económico completo del estudio con obra social (módulo 6 del Grupo 9) y pago particular:

1. **Emisión de presupuesto** por Administrativo (USD 500 base + USD 30/gen adicional).
2. **Catálogo de obras sociales** (solo lectura, % informado por el módulo, D-25).
3. **Solicitud de cobertura de obra social** creada por el Paciente (obra social + número de afiliado, POST /solicitudes, referencia_externa = id del Estudio; se guardan id y URLs de simulación; el PDF NO es parte de la solicitud inicial, solo del reclamo — D-31).
4. **Registro de decisión de obra social** por Administrativo (Autorizar / Rechazar, con URLs de simulación; el rechazo lleva motivo — D-25).
5. **Reclamo del Paciente ante rechazo** con carga de PDF (hasta 5 MB), presentado por el Administrativo en dos pasos:
   - POST /solicitudes/{id}/reclamo (PACIENTE, multipart): carga el PDF, pasa la solicitud a `en_reclamo`;
   - POST /solicitudes/{id}/reclamo/presentar (ADMINISTRATIVO): presenta la demanda al módulo de obras sociales, registra `demanda_presentada_en`;
   - GET /solicitudes/{id}/reclamo/archivo (PACIENTE dueño, ADMINISTRATIVO): descarga el PDF.
   El reclamo puede repetirse, de a uno (D-20). "Demanda" queda solo para el adaptador (`presentar_demanda_con_pdf`).
6. **Desistimiento** del Paciente de la solicitud (cierre local, habilita el pago; la API no tiene "cancelar" — D-33).
7. **Bloqueo de pagos** (tarjeta y Mercado Pago) mientras la solicitud esté pendiente o haya un reclamo en curso (D-32).
8. **Exclusividad de habilitación económica**: un Estudio no puede tener a la vez un Pago y una Autorizada; el backend lo valida (D-35).
9. **Cálculo del importe**: primero el % de cobertura de la obra social sobre el importe, y sobre el resto se aplica el cupón. Vale para tarjeta y Mercado Pago (D-36).
10. **Vencimiento de la habilitación económica**: límite hasta PLAZO_PAGO_DIAS días (default 15) después de la fecha de referencia (emisión del presupuesto), hasta las 23:59:59 en America/Argentina/Buenos_Aires del último día; se evalúa al consultar (sin cron), sin estado nuevo del Estudio ("vencido" se calcula al leer y bloquea pagos y reservas); con Pago validado o Autorizada no aplica; sin devolución si se pierde por vencimiento (D-37, P-54 abierto para la fecha de referencia; ajustado por D-40 y decisión del equipo 2026-12-11).
11. **Pago particular simulado** en una operación con canje opcional de cupón, instancias de pago posteriores a >5 inasistencias (D-16, P-10), persistencia inmutable de operación y fuente en RegistroFinanciero (O26).
12. **Cupones** por Gerente → Médico → Paciente con integración real al módulo Grupo 4 (D-19, CT-06/07, P-07).
13. **Extensiones desacopladas**: Mercado Pago Checkout Pro Sandbox + ARCA Homologación (HU-ECO-01, HU-ECO-02) y pago con tarjeta simulada en cuotas (Feature 6).

Conectar las 4 pantallas frontend existentes (`Admin_Presupuestos`, `Paciente_Presupuesto`, `Gerente_Cupones`, `Medico_Cupones`) a endpoints reales, más las pantallas nuevas de solicitud/reclamo/desistimiento de obra social.

**Actualización D-13 (2026-12-07):** `emitir_presupuesto` conserva `solicita_hallazgos_secundarios` y no consulta Apigen. `EmitirPresupuestoIn` ya no acepta esa elección como dato editable del Administrativo y la UI la elimina del diálogo. El conteo administrativo incluye solo Genes requeridos por Patologías, con R+H una vez, para no inflar el precálculo; no cambia la fórmula económica ni cierra P-04. Detalle: `plans/features/estudios/plan-hallazgos-secundarios-conjunto.md`.

**Análisis:** La documentación de nivel 0 (LEL v3.2, Escenarios v1.1, ACLARACIONES PO-20261021, DECISIONES.md, CONTEXTO_DOMINIO v1.6) y el prototipo en `sistema/Documentación de requerimientos/Prototipo/` definen los requisitos. Fases 1–5 implementadas y testeadas: autenticación sesión+CSRF, roles, modelos conciliados v1.3 (incluye `gestion_economica` con `ObraSocial`, `Presupuesto`, `Cupon`, `Pago`, `Autorizacion`, `RegistroFinanciero`), primitivas de integridad `_registrar_pago()` y `_registrar_cobertura()` en `integridad.py`. Fase 3 (integraciones) aprobada: fábrica `integraciones.obtener_cliente()`, stub/HTTP, SNOMED real, `ObrasSociales` solo catálogo (D-25), `Vouchers` solo stub. Fase 4 (frontend) aprobada: 22 pantallas base, tokens CSS, TypeScript, guards, proxy `/api`. Fase 6–7 pendientes (pacientes, estudios). Fase 9 aprobada (extracciones), Fase 10 en curso (logística), Fase 11 aprobada (resultados). Reglas de actualización 2026-11-15: contratos técnicos subordinados al dominio; Vouchers no incluido en conciliación; no copiar credenciales ni activar flujos incompatibles.

Decisiones clave aplicadas (DECISIONES.md, decisión del usuario del 2026-12-03, del proyecto y no del PO: el PO indicó optar por la opción más lógica):
- D-20: reclamo con PDF (hasta 5 MB) en dos pasos: PACIENTE carga (POST /solicitudes/{id}/reclamo, multipart) → `en_reclamo`; ADMINISTRATIVO presenta (POST /solicitudes/{id}/reclamo/presentar) → `demanda_presentada_en`; descarga (GET /solicitudes/{id}/reclamo/archivo). Repetición de a uno. "Demanda" solo en el adaptador. Cierra P-25.
- D-25: Administrativo registra Autorizar/Rechazar (URLs de simulación); rechazo lleva motivo; % de cobertura se aplica al cobro (D-36).
- D-31: solicitud creada por Paciente (POST /solicitudes, referencia_externa = id Estudio); se guardan id y URLs de simulación; PDF solo del reclamo. Cierra P-32.
- D-32: bloqueo de tarjeta y Mercado Pago mientras solicitud pendiente o reclamo en curso.
- D-33: desistimiento del Paciente cierra la solicitud localmente y habilita el pago (API sin "cancelar").
- D-34: tras rechazo sin reclamo, se habilita pagar o volver a reclamar.
- D-35: un Estudio no puede tener a la vez un Pago y una Autorizada; backend lo valida. "Habilitación económica completa" también con Autorizada. Consistente con D-28.
- D-36: cálculo primero % de obra social, luego cupón sobre el resto. Cierra P-06.
- D-37: vencimiento de habilitación económica (ajustado por D-40 y decisión del equipo 2026-12-11: PLAZO_PAGO_DIAS días, default 15, después de la emisión del presupuesto; sin cron; sin estado nuevo de Estudio); Pago o Autorizada eximen; sin devolución por vencimiento (D-16, P-10). P-54 abierto: fecha de referencia del plazo.

**Estado:** aprobado (pendiente de actualizar por el flujo de obras sociales D-20/D-25/D-31 a D-37)

---

## Features de esta fase

| Feature | Archivo | Estado |
|---------|---------|--------|
| Feature 1 — Presupuestos y Obras Sociales (`V03`, `V05`, `ESC-10`–`14`, `ESC-39`, `ESC-40`, `ESC-46`, `ESC-49`, `ESC-57`, `D-20`, `D-25`, `P-06`, `D-31` a `D-37`, `P-54`) | `plans/features/gestion_economica/01-presupuestos-obras-sociales.md` | **planificada (ajustada por flujo de obras sociales)** |
| Feature 2 — Integración y Flujo de Cupones (`ESC-30`–`32`, `ESC-74`, `D-19`, `CT-06/07`, `P-07`) | `plans/features/gestion_economica/02-integracion-cupones.md` | **completada** |
| Feature 3 — Pago Particular Simulado, Instancias y Canje (`V04`, `O26`, `ESC-12`, `ESC-33`, `ESC-58`, `ESC-59`, `ESC-60`, `ESC-63`, `ESC-69`, `D-16`, `P-10`) | `plans/features/gestion_economica/03-pago-simulado-registro-financiero.md` | **completada** |
| Feature 4 — Conexión Frontend de las 4 Pantallas (`WBS 2.6.4`, `exoma-ux-ui`, `ninja-react-contract`) | `plans/features/gestion_economica/04-frontend-gestion-economica.md` | **completada** |
| Feature 5 — Extensión Mercado Pago Checkout Pro Sandbox + ARCA Homologación (`HU-ECO-01`, `HU-ECO-02`, desacoplada del baseline) | `plans/features/gestion_economica/05-extension-mercadopago-arca.md` | **implementada** |
| Feature 6 — Pago con tarjeta simulada en cuotas y Factura C ARCA (`V04`, `ESC-12`, `O26`, `D-16`, `P-10`, `CT-07`) | `plans/features/gestion_economica/06-pago-tarjeta-simulada.md` | **implementada** |
| Feature 7 — Solicitud de obra social, reclamo con PDF y desistimiento (`D-20`, `D-25`, `D-31`, `D-33`, `D-34`) | `plans/features/gestion_economica/07-solicitud-obra-social-reclamo-desistimiento.md` | **NUEVA (por planificar)** |
| Feature 8 — Validaciones transversales de habilitación económica (bloqueo pagos D-32, exclusividad Pago/Autorizada D-35, cálculo importe D-36) | `plans/features/gestion_economica/08-validaciones-habilitacion-economica.md` | **NUEVA (por planificar)** |
| Feature 9 — Vencimiento de la habilitación económica (D-37) — **BLOQUEADA por P-54** | `plans/features/gestion_economica/09-vencimiento-habilitacion-economica.md` | **BLOQUEADA** |
| Feature 10 — Plazo de pago vencido: aviso, plazo nuevo una vez o desistir del Estudio (D-43; P-64 a P-68) | `plans/features/gestion_economica/10-plazo-pago-vencido.md` | **implementada** |

---

## Checklist de pasos (resumen por feature)

### Feature 1 — Presupuestos y Obras Sociales ✅ **COMPLETADA (ajustada)**
*Ver `plans/features/gestion_economica/01-presupuestos-obras-sociales.md` para detalle completo.*
- [x] Backend: schemas `PresupuestoOut`, `EmitirPresupuestoIn`, `ObraSocialCatalogoOut`, `AutorizacionIn`, `AutorizacionOut`, `AutorizacionDecisionIn`.
- [x] Backend: services `emitir_presupuesto()`, `obtener_presupuesto()`, `listar_obras_sociales_catalogo()`, `registrar_decision_autorizacion()` (**asigna `estudio.id_obra_social` y `modalidad_economica="obra_social"` + `save()` ANTES de `_registrar_cobertura()`**), `listar_autorizaciones()`.
- [x] Backend: controller `POST /api/presupuestos/emitir` (ADMIN), `GET /api/presupuestos/{estudio_id}` (PACIENTE, ADMIN), `GET /api/obras-sociales` (PACIENTE, ADMIN — proxy a integración), `POST /api/autorizaciones` (ADMIN), `GET /api/autorizaciones` (ADMIN).
- [x] Backend: tests en `gestion_economica/tests.py` (emisión, consulta, catálogo OS, decisión Autorizada/Rechazada, `_registrar_cobertura` invocado en Autorizada con precondición `estudio.id_obra_social_id`, 403 rol, 422 validación, CSRF, idempotencia de decisión).
- [x] Frontend: `types/index.ts` espejo schemas backend (`camelCase`).
- [x] Frontend: `services/gestionEconomica.ts` → `emitirPresupuesto()`, `obtenerPresupuesto()`, `listarObrasSociales()`, `registrarAutorizacion()`, `listarAutorizaciones()`.
- [x] Frontend: `hooks/useGestionEconomica.ts` → wrappers con `useAuth`.
- [x] Frontend: `Admin_Presupuestos.tsx` → conectar tabla pendientes + formulario emisión + tabla autorizaciones (botones Autorizada/Rechazada) a endpoints reales.
- [x] Frontend: `Paciente_Presupuesto.tsx` → conectar consulta presupuesto + catálogo OS + mostrar estado autorización (sin botón "Solicitar cobertura" — D-25) + reclamo informativo (D-20, P-25); **sección cupón como placeholder tipado hasta Features 2–3**.
- [ ] **Ajuste por flujo de obras sociales (D-31 a D-37):** agregar validaciones de bloqueo de pagos (Feature 8), exclusividad Pago/Autorizada (Feature 8), cálculo importe con % de OS + cupón (Feature 8), vencimiento de habilitación (Feature 9, bloqueada por P-54). (pendiente en Feature 8 y Feature 9)

### Feature 2 — Integración y Flujo de Cupones ✅ **COMPLETADA**
... (sin cambios, ver detalle en el plan propio)

### Feature 3 — Pago Particular Simulado, Instancias y Canje ✅ **COMPLETADA**
... (sin cambios, ver detalle en el plan propio)

### Feature 4 — Conexión Frontend de las 4 Pantallas ✅ **COMPLETADA**
... (sin cambios, ver detalle en el plan propio)

### Feature 5 — Extensión Mercado Pago / ARCA ✅ **IMPLEMENTADA**
... (sin cambios, ver detalle en el plan propio)

### Feature 6 — Pago con tarjeta simulada en cuotas y Factura C ARCA ✅ **IMPLEMENTADA**
... (sin cambios, ver detalle en el plan propio)

### Feature 7 — Solicitud de obra social, reclamo con PDF y desistimiento **NUEVA (por planificar)**
Dependencias: Feature 1 (existe estudio con presupuesto y obra social en catálogo), D-20/D-25/D-31/D-33/D-34.
- Backend: modelo `Solicitud` (tabla propia, sin estados nuevos en Estudio) con `id_estudio` (referencia_externa), `id_obra_social`, `numero_afiliado`, `estado` (pendiente/autorizada/rechazada/desistida/en_reclamo), `urls_simulacion` (autorizar/rechazar), `archivo_demanda` (FileField, PDF del reclamo), `demanda_presentada_en` (DateTimeField, cuando el Administrativo presentó la demanda), `fecha_creacion`, `fecha_actualizacion`.
- Backend: `POST /solicitudes` (PACIENTE) crea solicitud; `POST /solicitudes/{id}/desistir` (PACIENTE) cierra localmente; `POST /solicitudes/{id}/reclamo` (PACIENTE, multipart) carga PDF y pasa a `en_reclamo`; `POST /solicitudes/{id}/reclamo/presentar` (ADMINISTRATIVO) presenta demanda y registra `demanda_presentada_en`; `GET /solicitudes/{id}/reclamo/archivo` (PACIENTE dueño, ADMINISTRATIVO) descarga PDF.
- Frontend: pantalla de solicitud de obra social (select OS + número de afiliado), pantalla de reclamo (carga PDF), botón desistir.
- Tests: creación de solicitud, desistimiento, bloqueo de pago mientras pendiente, rechazo + reclamo con PDF.

### Feature 8 — Validaciones transversales de habilitación económica **NUEVA (por planificar)**
Dependencias: Feature 1, Feature 3, Feature 5, Feature 6, Feature 7 (el bloqueo D-32 necesita la tabla `Solicitud` de Feature 7), D-32/D-35/D-36.
- Backend: validar exclusividad Pago XOR Autorizada por estudio al crear Pago y al registrar Autorizada (D-35).
- Backend: cálculo de importe: primero % de cobertura de obra social (D-25, D-36), luego cupón sobre el resto; aplica a tarjeta y Mercado Pago.
- Backend: validar bloqueo de pagos (tarjeta y Mercado Pago) mientras la solicitud esté pendiente o haya un reclamo en curso (D-32).
- Frontend: mostrar "Habilitación económica completa" con Pago o con Autorizada.
- Tests: exclusividad Pago/Autorizada, cálculo importe con % de OS + cupón, bloqueo de pago con solicitud pendiente.

### Feature 9 — Vencimiento de la habilitación económica **BLOQUEADA por P-54**
Dependencias: Feature 1, Feature 3, Feature 5, Feature 6, Feature 8, D-37, P-54.
**Bloqueada:** no se puede planificar ni implementar hasta cerrar P-54 (fecha de referencia del plazo). Ver `plans/features/gestion_economica/09-vencimiento-habilitacion-economica.md` para las dos opciones de fecha de referencia con su impacto, sin elegir.

---

## Archivos que toca (consolidado único)

### Backend — Core `gestion_economica`
- `sistema/app/gestion_economica/schemas.py` — schemas existentes + nuevos (Solicitud, reclamo, desistir, validaciones de habilitación)
- `sistema/app/gestion_economica/services.py` — servicios existentes + nuevos (solicitud, desistir, reclamo, validaciones de bloqueo, cálculo importe, vencimiento)
- `sistema/app/gestion_economica/controller.py` — endpoints existentes + nuevos (`POST /solicitudes`, `POST /solicitudes/{id}/desistir`, `POST /solicitudes/{id}/reclamo` (multipart), `POST /solicitudes/{id}/reclamo/presentar`, `GET /solicitudes/{id}/reclamo/archivo`, validaciones transversales)
- `sistema/app/gestion_economica/tests.py` — ampliar tests para flujo de obras sociales
- `sistema/app/gestion_economica/integridad.py` — ya existe (`_registrar_pago`, `_registrar_cobertura`), no tocar salvo bug
- `sistema/app/gestion_economica/models.py` — posible nuevo modelo `Solicitud` (sin migraciones en esta documentación; solo se especifica)
- `sistema/app/gestion_economica/migrations/` — **NO CREAR** migraciones en esta tarea (solo documentación)

### Backend — Integración `obras_sociales`
- `sistema/app/integraciones/obras_sociales/` — implementa `crear_solicitud`, `autorizar_solicitud`, `rechazar_solicitud`, `presentar_demanda_con_pdf` (stub + HTTP). No tiene `desistir_solicitud` (la API no tiene "cancelar", D-33) ni `consultar_urls_simulacion` (la API no expone GET /solicitudes/{id}). `listar_obras_sociales` ya existía.

### Frontend
- `sistema/frontend/src/types/index.ts` — agregar tipos `Solicitud`, `Reclamo`, `Desistir`, validaciones de habilitación
- `sistema/frontend/src/services/gestionEconomica.ts` — funciones para solicitud, reclamo, desistir
- `sistema/frontend/src/pages/admin/Presupuestos.tsx` — conectar a endpoints reales (ya hecho en Feature 4)
- `sistema/frontend/src/pages/paciente/Presupuesto.tsx` — conectar a endpoints reales + agregar flujo de solicitud/reclamo/desistimiento de obra social
- **NUEVA**: pantalla de solicitud de obra social (Paciente)
- **NUEVA**: pantalla de reclamo con PDF (Paciente)

---

## Cómo se verifica

- **Build y lint:** `npm run build` (sin errores), `npm run lint` (sin warnings bloqueantes), `npm run typecheck` (TypeScript confirmado)
- **Tests backend:** `poetry run python manage.py test gestion_economica integraciones --settings=config.test_settings` (TestCase + ninja.testing.TestClient)
- **Checklist endpoints:** `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo para cada endpoint nuevo
- **Verificación manual frontend:** `npm run dev` + `poetry run python manage.py runserver` (SQLite) → recorrer las pantallas comparando con `.dc.html` del prototipo
- **Revisión:** `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`
- **Criterios:** `sistema/app/docs/guias/revision.md`

---

## Notas

- **D-25 / P-06 (cerrado):** % de cobertura se guarda del catálogo y se aplica al cobro (D-36): primero % de obra social, luego cupón sobre el resto.
- **D-20 / P-25 (cerrado):** reclamo con PDF (hasta 5 MB) en dos pasos: PACIENTE carga (POST /solicitudes/{id}/reclamo, multipart) → `en_reclamo`; ADMINISTRATIVO presenta (POST /solicitudes/{id}/reclamo/presentar) → `demanda_presentada_en`; descarga (GET /solicitudes/{id}/reclamo/archivo). Repetición de a uno. "Demanda" solo en el adaptador.
- **D-31 / P-32 (cerrado):** solicitud creada por Paciente (POST /solicitudes, referencia_externa = id Estudio); se guardan id y URLs de simulación; PDF solo del reclamo. El sistema no invoca alta de estudio en el módulo.
- **D-32:** bloqueo de tarjeta y Mercado Pago mientras solicitud pendiente o reclamo en curso.
- **D-33:** desistimiento cierra la solicitud localmente (sin endpoint de cancelar en la API).
- **D-34:** tras rechazo sin reclamo, se habilita pagar o volver a reclamar.
- **D-35:** exclusividad Pago XOR Autorizada por estudio; "Habilitación económica completa" también con Autorizada. Consistente con D-28.
- **D-37 / P-54 (abierto):** vencimiento de habilitación económica (ajustado por D-40 y decisión del equipo 2026-12-11: PLAZO_PAGO_DIAS días, default 15, después de la emisión del presupuesto; sin cron); P-54 abierto: fecha de referencia del plazo.
- **P-54 (abierto):** fecha de referencia del plazo. Opciones: (1) reserva condicionada al pago midiendo contra fecha de turno; (2) medir contra otra fecha. El PO prefiere lo más simple y todavía no eligió.
- **TypeScript:** confirmado en Fase 4 → usar TypeScript estricto.
- **Contratos API:** `ninja-react-contract`: schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **Error handling:** `api-error-handling`: `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.
- **Tests:** `pytest-ninja`: `django.test.TestCase` + `ninja.testing.TestClient`, `poetry run python manage.py test --settings=config.test_settings`.
- **Integración Obras Sociales:** solo catálogo ya implementado (GET /obras-sociales proxy). **Pendiente ampliar** con solicitud, desistir, reclamo en dos pasos (cargar PDF / presentar demanda) (D-31 a D-34). "Demanda" solo en el adaptador (`presentar_demanda_con_pdf`).
- **Integración Cupones:** Contrato real Grupo 4 (`CUPONES-API.md`, Edge Function `cupones-api`, header `X-API-Key`, sin `p_grupo_id` ni Bearer). Estados: `disponible` → `medico` → `paciente` → `usado`. Vencimiento 30 días. `409` si paciente ya tuvo cupón en el grupo.
- **Cupones CT-06/07:** `@transaction.atomic` + `select_for_update()` en servicios de asignación/canje.
- **Pago y RegistroFinanciero:** Cada operación confirmada invoca `_registrar_pago()` (inmutable, O26). `Pago.id_cupon` OneToOne (UNIQUE → CT-07). Nueva instancia de pago tras >5 inasistencias (D-16) conserva `Pago` anterior intacto.
- **Frontend `Paciente_Presupuesto`:** Eliminar botón "Solicitar cobertura" (D-25: Administrativo registra decisión). Mostrar estado autorización cargado por Admin. Reclamo con PDF (D-20, P-25 cerrado).
- **Feature 5 (implementada):** `HU-ECO-01` (Mercado Pago Checkout Pro Sandbox + cuotas) y `HU-ECO-02` (ARCA Factura C con QR RG 4892) son extensiones optativas **desacopladas del baseline** de la Fase 08.
- **Feature 6 (implementada):** Pago con tarjeta simulada en cuotas (`cuotas_totales` {1,3,6,12}), Factura C ARCA automática, modal "Autocompletar tarjeta de prueba", validación de tarjeta solo en cliente.
- **Trabajo futuro (fuera de alcance de esta rama):** Checkout de pago particular con tarjeta simulada en cuotas (flujo directo sin redirección a MP Sandbox).
- **Base de datos:** no ejecutar `migrate` contra la base PostgreSQL compartida sin aviso del equipo.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia (`sistema/app/docs/README.md`, `sistema/app/plans/plan-global-implementacion.md`)
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos
- [ ] Planes de Feature 7, Feature 8 y Feature 9 por crearse (solo documentación en esta tarea; Feature 9 bloqueada por P-54)

**Orden de implementación:** 1 → 2 → 3 → 5 → 6 → 7 → 8 → 9 (bloqueada por P-54). Feature 8 depende de Feature 7 (el bloqueo D-32 necesita la tabla `Solicitud`). Feature 4 y Feature 5 ya están implementadas.
