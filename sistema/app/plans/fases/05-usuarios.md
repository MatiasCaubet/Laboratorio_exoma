  # Plan — Fase 5: Usuarios (WBS t-3-3)

  **Objetivo:** Implementar **autoregistro de Médico** (ESC-01) y **perfil editable de Paciente** (datos de contacto), consumiendo la API del backend bajo `/api/` mediante proxy de Vite. La fase entrega endpoints de autoregistro de Médico, perfil editable de Paciente (datos de contacto), y las pantallas frontend correspondientes, listas para que features posteriores conecten endpoints reales. **No incluye** autoregistro de Administrativo, Gerente, Transportista ni Bioinformático (bloqueados por P-09).

  **Análisis:** La documentación de nivel 0 (LEL v3.2, Escenarios v1.1, ACLARACIONES PO-20261021, DECISIONES.md, CONTEXTO_DOMINIO) y el prototipo en `sistema/Documentación de requerimientos/Prototipo/` definen los requisitos. Fase 1 y 2 están implementadas y testeadas: existen endpoints `/api/usuarios/login`, `/api/usuarios/logout`, `/api/usuarios/me`, `/api/usuarios/cambiar-contrasena`, `/api/usuarios/csrf-token` (`sistema/app/usuarios/controller.py:13-48`), autenticación por sesión Django + CSRF, y modelos de dominio con propiedades `rol`, `rol_nombre`, `email`, `nombre_completo`. Fase 4 (frontend base) está implementada y pendiente de verificación manual antes de iniciar Fase 5. Fase 3 (integraciones) está pendiente: proveerá stubs y el proxy `/api/sintomas` para SNOMED. Reglas de la actualización 2026-11-15: contratos técnicos subordinados al dominio; Vouchers no incluido; no copiar credenciales ni activar flujos incompatibles.

  **Estado:** pendiente

  ## Checklist de pasos
  - [ ] **Verificación manual Fase 4 (requisito previo bloqueante):** login `medico_test`/`medico1234` → header "Rol: Médico tratante" + menú 4 items; `paciente_test`/`paciente1234` → "Rol: Paciente" + "Cambiar contraseña" funciona; `admin_test`/`admin1234` → "Rol: Administrativo" + bandeja; Transportista layout móvil + bottom nav; guards bloquean rutas ajenas (403); logout → `/login` → `/me` → 401.
  - [x] Consulta a `analista-requerimientos` **resuelta**: `RegistroMedicoIn` confirmado (matrícula obligatoria, especialidades `array[string]`, datos personales), `PATCH /api/usuarios/perfil` sin requisito documentado (solo tel, email), flujo `ESC-05` (`debe_cambiar_contrasena`) confirmado con flag en backend, `P-09` bloqueado, `Paciente_Perfil.dc.html` analizado (solo tel/email editables).
  - [ ] Crear endpoint público `GET /api/usuarios/especialidades` para catálogo `Especialidad` usado en `RegistroMedico.tsx` `<select multiple>`.
  - [ ] Backend: schemas `RegistroMedicoIn`, `PerfilPacienteIn`, `PerfilPacienteOut`, `EspecialidadOut` en `sistema/app/usuarios/schemas.py`.
  - [ ] Backend: services `registrar_medico()`, `obtener_perfil_paciente()`, `actualizar_perfil_paciente()` en `sistema/app/usuarios/services.py`.
  - [ ] Backend: controller `POST /api/usuarios/registro/medico`, `GET /api/usuarios/perfil`, `PATCH /api/usuarios/perfil` (solo datos de contacto: teléfono, email) en `sistema/app/usuarios/controller.py`.
  - [ ] Backend: tests `test_esc01_registro_medico`, `test_esc05_perfil_paciente`, `test_perfil_patch` en `sistema/app/usuarios/tests.py`.
  - [ ] Frontend: `RegistroMedico.tsx` con formulario estilo `Login.tsx` (matrícula, `<select multiple>` especialidades, datos personales, contraseña con confirmación, `debe_cambiar_contrasena = False` por decisión CT).
  - [ ] Frontend: `Login.tsx` agregar link "Regístrate como Médico" → `/registro/medico`.
  - [ ] Frontend: `routes.tsx` agregar rutas `/registro/medico` (público), `/paciente/perfil` (protegido `paciente`).
  - [ ] Frontend: `services/auth.ts` agregar `registroMedico()`, `obtenerPerfil()`, `actualizarPerfil()`.
  - [ ] Frontend: `hooks/useAuth.tsx` agregar `registerMedico()`, `actualizarPerfil()`.
  - [ ] Frontend: `routes/guards.tsx` implementar redirección obligatoria cuando `user.debe_cambiar_contrasena === true`.
  - [ ] Endpoint público `GET /api/usuarios/especialidades` para catálogo `Especialidad` en `RegistroMedico.tsx`.
  - [ ] Verificación: `npm run build && npm run lint && npm run typecheck` OK.
  - [ ] Verificación: `poetry run python manage.py test usuarios --settings=config.test_settings` OK.

  ## Archivos que toca
  - `sistema/app/usuarios/schemas.py` — agregar `RegistroMedicoIn`, `PerfilPacienteIn`, `PerfilPacienteOut`, `EspecialidadOut`
  - `sistema/app/usuarios/services.py` — agregar `registrar_medico()`, `obtener_perfil_paciente()`, `actualizar_perfil_paciente()`
  - `sistema/app/usuarios/controller.py` — router POST `/registro/medico`, GET/PATCH `/perfil`, GET `/especialidades`
  - `sistema/app/usuarios/tests.py` — tests `test_esc01_registro_medico`, `test_esc05_perfil_paciente`, `test_perfil_patch`
  - `sistema/app/usuarios/management/commands/cargar_usuarios_prueba.py` — actualizar si hace falta (ya crea usuarios prueba)
  - `sistema/frontend/src/pages/RegistroMedico.tsx` (NUEVO)
  - `sistema/frontend/src/pages/paciente/Perfil.tsx` — agregar edición datos contacto + mantener "Cambiar contraseña"
  - `sistema/frontend/src/pages/Login.tsx` — link "Regístrate como Médico" → `/registro/medico`
  - `sistema/frontend/src/routes/routes.tsx` — rutas `/registro/medico` (público), `/paciente/perfil` (protegido `paciente`)
  - `sistema/frontend/src/routes/guards.tsx` — redirección obligatoria si `user.debe_cambiar_contrasena === true`
  - `sistema/frontend/src/services/auth.ts` — `registroMedico()`, `obtenerPerfil()`, `actualizarPerfil()`
  - `sistema/frontend/src/hooks/useAuth.tsx` — `registerMedico()`, `actualizarPerfil()`
  - `sistema/frontend/src/pages/Login.tsx` — link "Regístrate como Médico" → `/registro/medico`
  - `sistema/frontend/src/services/api.ts` — ya soporta `skipAuthRedirect` y `PATCH`
  - `sistema/frontend/src/types/index.ts` — tipos `RegistroMedicoIn`, `PerfilPacienteIn`, `PerfilPacienteOut`, `EspecialidadOut`
  - `sistema/frontend/src/routes/guards.tsx` — redirección obligatoria si `user.debe_cambiar_contrasena === true`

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

  ## Notas
  - **TypeScript:** confirmado en Fase 4 → usar TypeScript estricto (`tsconfig.app.json` con `verbatimModuleSyntax: false`).
  - **Contratos API:** `ninja-react-contract`: schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
  - **Error handling:** `api-error-handling`: `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.
  - **Tests:** `pytest-ninja`: `django.test.TestCase` + `ninja.testing.TestClient`, `poetry run python manage.py test --settings=config.test_settings`.
  - **Contratos API:** `ninja-react-contract`: validar `schemas.py` ↔ `src/types/index.ts` antes de integrar.
  - **Contraseña ESC-01 (RegistroMedicoIn):** Como ESC-01 no define envío de correo ni aprobación previa, el médico define su propio `login` y `contrasena` (con validación/confirmación) en `RegistroMedico.tsx` y se crea con `debe_cambiar_contrasena = False`.
  - **Catálogo Especialidad:** Incluir endpoint público `GET /api/usuarios/especialidades` y contemplar carga de especialidades en JSON de `--catalogos` o en `cargar_usuarios_prueba.py` para que el `<select multiple>` tenga datos en entorno local.
  - **Bloqueos P-09 confirmados:** Dejar explícitamente fuera de alcance `/registro/administrativo`, `/registro/gerente`, `/registro/transportista`, `/registro/bioinformatico` tanto en backend como en frontend.
  - **Cambiar contraseña ESC-05:** Backend ya setea `debe_cambiar_contrasena = False` en `cambiar_contrasena` (services.py:29). Frontend: guards/redirección obligatoria cuando `user.debe_cambiar_contrasena === true` (CT derivado) implementada en `routes/guards.tsx`.
  - **Perfil Paciente editable:** `Paciente_Perfil.dc.html` muestra datos contacto (tel, email) editables con botón "Guardar cambios" → requiere `PATCH /api/usuarios/perfil` (solo tel, email). Datos personales (DNI, nombre, apellido, fecha_nac) son solo lectura (cargados por médico en alta). Tutor: no hay requisito documentado para edición en `/perfil`; no implementar hasta definición.
  - **Bloqueos P-09 confirmados:** Dejar explícitamente fuera de alcance `/registro/administrativo`, `/registro/gerente`, `/registro/transportista`, `/registro/bioinformatico` tanto en backend como en frontend.
  - **Fase 4 verificación manual pendiente:** Antes de iniciar implementación Fase 5, validar manualmente con backend real (Fases 1-2): login 3 roles, header muestra rol_nombre, menús correctos, Transportista móvil, guards bloquean, logout funcional.

  ## Cierre de seguimiento
  - [ ] Documentación e índice global actualizados con evidencia (`sistema/app/docs/README.md`, `sistema/app/plans/plan-global-implementacion.md`)
  - [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos