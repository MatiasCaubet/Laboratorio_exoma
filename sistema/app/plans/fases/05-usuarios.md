# Plan — Fase 5: Usuarios (WBS t-3-3)

**Objetivo:** Implementar **autoregistro de Médico** (ESC-01) y **perfil editable de Paciente** (datos de contacto), consumiendo la API del backend bajo `/api/` mediante proxy de Vite. La fase entrega endpoints de autoregistro de Médico, perfil editable de Paciente (datos de contacto), y las pantallas frontend correspondientes, listas para que features posteriores conecten endpoints reales. En su alcance histórico **no incluyó** autoregistro de Administrativo, Gerente, Transportista ni Bioinformático (bloqueados entonces por P-09). **Actualización D-33 (2026-12-06):** el alta de Transportista por Administrativo se implementó posteriormente en `plans/features/usuarios/plan-credenciales-paciente-y-alta-transportista.md`; no se habilitaron las demás altas.

**Análisis:** La documentación de nivel 0 (LEL v3.2, Escenarios v1.1, ACLARACIONES PO-20261021, DECISIONES.md, CONTEXTO_DOMINIO) y el prototipo en `sistema/Documentación de requerimientos/Prototipo/` definen los requisitos. Fase 1 y 2 están implementadas y testeadas: existen endpoints `/api/usuarios/login`, `/api/usuarios/logout`, `/api/usuarios/me`, `/api/usuarios/cambiar-contrasena`, `/api/usuarios/csrf-token` (`sistema/app/usuarios/controller.py:13-48`), autenticación por sesión Django + CSRF, y modelos de dominio con propiedades `rol`, `rol_nombre`, `email`, `nombre_completo`. Fase 4 (frontend base) está implementada y pendiente de verificación manual antes de iniciar Fase 5. Fase 3 (integraciones) está pendiente: proveerá stubs y el proxy `/api/sintomas` para SNOMED. Reglas de la actualización 2026-11-15: contratos técnicos subordinados al dominio; Vouchers no incluido; no copiar credenciales ni activar flujos incompatibles.

**Estado:** aprobado

---

## Features de esta fase

| Feature | Archivo | Estado |
|---------|---------|--------|
| Autoregistro de Médico (ESC-01) | `plans/features/usuarios/plan-autoregistro-medico.md` | **completado** |
| Perfil de Paciente (`Paciente_Perfil`) | `plans/features/usuarios/plan-perfil-paciente.md` | **completado** |
| Primer acceso + cambio obligatorio contraseña (ESC-05) | `plans/features/usuarios/plan-primer-acceso-contrasena.md` | **completado** |

---

## Checklist de pasos (resumen por feature)

### Feature 1 — Autoregistro de Médico (ESC-01) ✅ **COMPLETADA**
*Ver `plans/features/usuarios/plan-autoregistro-medico.md` para detalle completo.*
- [x] **Verificación manual Fase 4 (requisito previo bloqueante):** login `medico_test`/`medico1234` → header "Rol: Médico tratante" + menú 4 items; `paciente_test`/`paciente1234` → "Rol: Paciente" + "Cambiar contraseña" funciona; `admin_test`/`admin1234` → "Rol: Administrativo" + bandeja; Transportista layout móvil + bottom nav; guards bloquean rutas ajenas (403); logout → `/login` → `/me` → 401.
- [x] Seed: cargar especialidades en `cargar_usuarios_prueba.py` (5 especialidades).
- [x] Backend: schemas `RegistroMedicoIn`, `EspecialidadOut`; services `registrar_medico()`, `listar_especialidades()`; controller `GET /api/usuarios/especialidades`, `POST /api/usuarios/registro/medico`.
- [x] Backend: 9 tests en `usuarios/tests.py` (éxito, duplicados login/email, especialidad inexistente, sin especialidades, validación 422, CSRF).
- [x] Frontend: types, `services/auth.ts`, `hooks/useAuth.tsx`, `RegistroMedico.tsx` (nuevo), `Login.tsx` (link), `routes/routes.tsx` (ruta pública).
- [x] Verificación: `npm run build && npm run lint && npm run typecheck` OK; `poetry run python manage.py test usuarios --settings=config.test_settings` OK (18/18).

### Feature 2 — Perfil de Paciente (`Paciente_Perfil`) ✅ **COMPLETADA**
*Ver `plans/features/usuarios/plan-perfil-paciente.md` para detalle completo.*
- [x] Backend: schemas `PerfilPacienteIn`, `PerfilPacienteOut`; services `obtener_perfil_paciente()`, `actualizar_perfil_paciente()`; controller `GET /api/usuarios/perfil`, `PATCH /api/usuarios/perfil` (solo tel, email).
- [x] Backend: 12 tests en `usuarios/tests.py` (GET exitoso, con obra_social, PATCH teléfono+email, solo teléfono, solo email, email duplicado, email inválido, sin sesión, desde médico, CSRF).
- [x] Frontend: `types/index.ts` (`PerfilPaciente`, `ActualizarPerfilPayload`), `services/auth.ts`, `hooks/useAuth.tsx`, `pages/paciente/Perfil.tsx` (carga GET, solo lectura DNI/nombre/apellido/fecha_nac/obra_social, edición tel/email con PATCH + feedback, mantiene "Cambiar contraseña").
- [x] Verificación: `npm run build && npm run lint && npm run typecheck` OK; `poetry run python manage.py test usuarios --settings=config.test_settings` OK (30/30).

### Feature 3 — Primer acceso con cambio obligatorio de contraseña (ESC-05) ✅ **COMPLETADA**
*Ver `plans/features/usuarios/plan-primer-acceso-contrasena.md` para detalle completo.*
- [x] Frontend: `routes/guards.tsx` (redirección obligatoria si `debe_cambiar_contrasena=true`), `hooks/useAuth.tsx` (`cambiarContrasena()` con refresh), `pages/CambiarContrasena.tsx` (nueva, aviso claro, permite logout, redirige a home del rol).
- [x] Backend: tests existentes cubren ESC-05 (`test_esc05_cambio_obligatorio_y_validacion`, `test_esc05_bloquea_api_hasta_cambiar_contrasena`).
- [x] Verificación: `npm run build && npm run lint && npm run typecheck` OK; `poetry run python manage.py test usuarios --settings=config.test_settings` OK (30/30).

---

## Archivos que toca (consolidado único)

### Backend
- `sistema/app/usuarios/schemas.py` — `RegistroMedicoIn`, `PerfilPacienteIn`, `PerfilPacienteOut`, `EspecialidadOut`
- `sistema/app/usuarios/services.py` — `registrar_medico()`, `obtener_perfil_paciente()`, `actualizar_perfil_paciente()`, `listar_especialidades()`
- `sistema/app/usuarios/controller.py` — router POST `/registro/medico`, GET/PATCH `/perfil`, GET `/especialidades`
- `sistema/app/usuarios/tests.py` — tests ESC-01, ESC-05, GET/PATCH `/perfil`, GET `/especialidades`
- `sistema/app/usuarios/management/commands/cargar_usuarios_prueba.py` — cargar especialidades

### Frontend
- `sistema/frontend/src/pages/RegistroMedico.tsx` (NUEVO)
- `sistema/frontend/src/pages/CambiarContrasena.tsx` (NUEVO)
- `sistema/frontend/src/pages/paciente/Perfil.tsx` — edición datos contacto + mantener "Cambiar contraseña"
- `sistema/frontend/src/pages/transportista/Perfil.tsx` — usa `cambiarContrasena` del hook
- `sistema/frontend/src/pages/Login.tsx` — link "Regístrate como Médico" → `/registro/medico`
- `sistema/frontend/src/routes/routes.tsx` — rutas `/registro/medico` (público), `/cambiar-contrasena` (protegido), `/paciente/perfil` (protegido `paciente`)
- `sistema/frontend/src/routes/guards.tsx` — redirección obligatoria si `user.debe_cambiar_contrasena === true`
- `sistema/frontend/src/services/auth.ts` — `registroMedico()`, `obtenerPerfil()`, `actualizarPerfil()`, `obtenerEspecialidades()`, `cambiarContrasena()`
- `sistema/frontend/src/hooks/useAuth.tsx` — `registerMedico()`, `actualizarPerfil()`, `cambiarContrasena()`
- `sistema/frontend/src/services/api.ts` — ya soporta `skipAuthRedirect` y `PATCH`
- `sistema/frontend/src/types/index.ts` — tipos `RegistroMedicoIn`, `PerfilPacienteIn`, `PerfilPacienteOut`, `EspecialidadOut`, `PerfilPaciente`, `ActualizarPerfilPayload`

---

## Cómo se verifica
- **Build y lint:** `npm run build` (sin errores), `npm run lint` (sin warnings bloqueantes), `npm run typecheck` (TypeScript confirmado)
- **Tests backend:** `poetry run python manage.py test usuarios --settings=config.test_settings` (TestCase + ninja.testing.TestClient) — cubrir ESC-01, ESC-05, GET/PATCH `/perfil`, `GET /especialidades`
- **Verificación manual Fase 4 (requisito previo bloqueante):** 
  - Login `medico_test`/`medico1234` → header "Rol: Médico tratante" + menú 4 items
  - `paciente_test`/`paciente1234` → "Rol: Paciente" + "Cambiar contraseña" funciona
  - `admin_test`/`admin1234` → "Rol: Administrativo" + bandeja
  - Transportista layout móvil + bottom nav
  - Guards bloquean rutas ajenas (403)
  - Logout → `/login` → `/me` → 401
- **Revisión:** `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`
- **Criterios:** `sistema/app/docs/guias/revision.md`

---

## Notas
- **TypeScript:** confirmado en Fase 4 → usar TypeScript estricto (`tsconfig.app.json` con `verbatimModuleSyntax: false`).
- **Contratos API:** `ninja-react-contract`: schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **Error handling:** `api-error-handling`: `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.
- **Tests:** `pytest-ninja`: `django.test.TestCase` + `ninja.testing.TestClient`, `poetry run python manage.py test --settings=config.test_settings`.
- **Contraseña ESC-01 (RegistroMedicoIn):** Como ESC-01 no define envío de correo ni aprobación previa, el médico define su propio `login` y `contrasena` (con validación/confirmación) en `RegistroMedico.tsx` y se crea con `debe_cambiar_contrasena = False`.
- **Catálogo Especialidad:** Incluir endpoint público `GET /api/usuarios/especialidades` y contemplar carga de especialidades en JSON de `--catalogos` o en `cargar_usuarios_prueba.py` para que el `<select multiple>` tenga datos en entorno local.
- **Bloqueos P-09 (antecedente histórico):** esta fase dejó fuera `/registro/administrativo`, `/registro/gerente`, `/registro/transportista` y `/registro/bioinformatico`. D-33 habilitó posteriormente solo `/registro/transportista`; los demás continúan pendientes.
- **Cambiar contraseña ESC-05:** Backend ya setea `debe_cambiar_contrasena = False` en `cambiar_contrasena` (services.py:29). Frontend: guards/redirección obligatoria cuando `user.debe_cambiar_contrasena === true` (CT derivado) implementada en `routes/guards.tsx`.
- **Perfil Paciente editable:** `Paciente_Perfil.dc.html` muestra datos contacto (tel, email) editables con botón "Guardar cambios" → requiere `PATCH /api/usuarios/perfil` (solo tel, email). Datos personales (DNI, nombre, apellido, fecha_nac) son solo lectura (cargados por médico en alta). Tutor: no hay requisito documentado para edición en `/perfil`; no implementar hasta definición.
- **Fase 4 verificación manual pendiente:** Antes de iniciar implementación Fase 5, validar manualmente con backend real (Fases 1-2): login 3 roles, header muestra rol_nombre, menús correctos, Transportista móvil, guards bloquean, logout funcional.
- **Organización de features:** Todas las features del módulo Usuarios se crean y mantienen dentro de `sistema/app/plans/features/usuarios/` (subcarpeta dedicada por módulo).
- **Actualización UX/UI (2026-11-19):** mejoras post-aprobación: (1) Botón hamburguesa visible en escritorio y móvil, colapsa/despliega Sidebar; (2) Header en rutas públicas con "Sin sesión"; (3) Separación formulario-botón 16px (`var(--space-lg)`); (4) PasswordInput asterisco único; (5) Login(usuario) ancho completo; (6) CambiarContrasena sin logout duplicado; (7) Teléfono obligatorio en ESC-01.

---

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (`sistema/app/docs/README.md`, `sistema/app/plans/plan-global-implementacion.md`)
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos