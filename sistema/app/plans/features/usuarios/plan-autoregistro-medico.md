# Plan — Autoregistro de Médico (ESC-01)

**Fase:** 05

**Objetivo:** Implementar el autoregistro público de Médico tratante (ESC-01) con catálogo de especialidades, endpoint de registro `POST /api/usuarios/registro/medico` y pantalla `RegistroMedico.tsx` en el frontend. El médico define su login y contraseña (con confirmación), se crea con `debe_cambiar_contrasena = False` y se asocian sus especialidades.

**Análisis:** Consulta a `analista-requerimientos` resuelta (2026-11-18). ESC-01 confirmado: matrícula obligatoria, especialidades `array[int]` (IDs), datos personales, login, contraseña. P-09 bloquea otros roles (administrativo, gerente, transportista, bioinformático). `cargar_usuarios_prueba.py` actualizado para cargar 5 especialidades de prueba idempotentes. Endpoint público `GET /api/usuarios/especialidades` para poblar `<select multiple>`. Backend usa sesión Django + CSRF, `django_auth` de Ninja.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** completado

## Checklist de pasos
- [x] **Verificación manual Fase 4 (requisito previo bloqueante):** login `medico_test`/`medico1234` → header "Rol: Médico tratante" + menú 4 items; `paciente_test`/`paciente1234` → "Rol: Paciente" + "Cambiar contraseña" funciona; `admin_test`/`admin1234` → "Rol: Administrativo" + bandeja; Transportista layout móvil + bottom nav; guards bloquean rutas ajenas (403); logout → `/login` → `/me` → 401.
- [x] Seed: cargar especialidades en `cargar_usuarios_prueba.py` (5 especialidades: Genética clínica, Pediatría, Neurología, Medicina interna, Oncología).
- [x] Backend: schemas `RegistroMedicoIn`, `EspecialidadOut` en `sistema/app/usuarios/schemas.py`.
- [x] Backend: service `registrar_medico()` (crea Persona + Usuario con rol Médico tratante, matrícula, especialidades, `debe_cambiar_contrasena=False`, valida duplicados login/email y especialidades inválidas) en `sistema/app/usuarios/services.py`.
- [x] Backend: service `listar_especialidades()` en `sistema/app/usuarios/services.py`.
- [x] Backend: controller `GET /api/usuarios/especialidades` (público), `POST /api/usuarios/registro/medico` (público, CSRF) en `sistema/app/usuarios/controller.py`.
- [x] Backend: tests `test_especialidades_list_publico`, `test_esc01_registro_medico_exitoso`, `test_esc01_registro_medico_login_duplicado`, `test_esc01_registro_medico_email_duplicado`, `test_esc01_registro_medico_especialidad_inexistente`, `test_esc01_registro_medico_sin_especialidades`, `test_esc01_registro_medico_validacion_422_campos_requeridos`, `test_esc01_registro_medico_csrf_requerido` en `sistema/app/usuarios/tests.py` (9 tests nuevos).
- [x] Frontend: types `Especialidad`, `RegistroMedicoPayload` en `sistema/frontend/src/types/index.ts`.
- [x] Frontend: `services/auth.ts` → `obtenerEspecialidades()`, `registroMedico()`.
- [x] Frontend: `hooks/useAuth.tsx` → `registerMedico()`.
- [x] Frontend: `pages/RegistroMedico.tsx` (NUEVO) con formulario estilo `Login.tsx`, matrícula, `<select multiple>` especialidades, datos personales, contraseña + confirmación, validación cliente.
- [x] Frontend: `pages/Login.tsx` → link "Regístrate como Médico" → `/registro/medico`.
- [x] Frontend: `routes/routes.tsx` → ruta pública `/registro/medico` con `PublicOnly`.
- [x] Verificación: `npm run build && npm run lint && npm run typecheck` OK.
- [x] Verificación: `poetry run python manage.py test usuarios --settings=config.test_settings` OK (18/18 tests pass).

## Archivos que toca
- `sistema/app/usuarios/schemas.py`
- `sistema/app/usuarios/services.py`
- `sistema/app/usuarios/controller.py`
- `sistema/app/usuarios/tests.py`
- `sistema/app/usuarios/management/commands/cargar_usuarios_prueba.py`
- `sistema/frontend/src/types/index.ts`
- `sistema/frontend/src/services/auth.ts`
- `sistema/frontend/src/hooks/useAuth.tsx`
- `sistema/frontend/src/pages/RegistroMedico.tsx` (NUEVO)
- `sistema/frontend/src/pages/Login.tsx`
- `sistema/frontend/src/routes/routes.tsx`

## Cómo se verifica
- Tests: `poetry run python manage.py test usuarios --settings=config.test_settings` (cubre ESC-01, GET /especialidades, validaciones 422/403/409/422, CSRF)
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo para `GET /api/usuarios/especialidades` y `POST /api/usuarios/registro/medico`
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`
- Criterios: `sistema/app/docs/guias/revision.md`

## Notas
- **Contraseña ESC-01:** Médico define login+password → `debe_cambiar_contrasena = False` (CT derivado).
- **Catálogo Especialidad:** Endpoint público `GET /api/usuarios/especialidades` + carga en `cargar_usuarios_prueba.py`.
- **P-09 bloqueado:** Fuera de alcance `/registro/administrativo`, `/gerente`, `/transportista`, `/bioinformatico`.
- **ninja-react-contract:** schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **api-error-handling:** `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.