# Plan — Perfil de Paciente (Paciente_Perfil)

**Fase:** 05

**Objetivo:** Implementar el perfil editable de Paciente con endpoint `GET /api/usuarios/perfil` y `PATCH /api/usuarios/perfil` (solo `telefono` y `email` editables), y actualizar la pantalla `pages/paciente/Perfil.tsx` manteniendo el cambio de contraseña. Datos personales (DNI, nombre, apellido, fecha_nac), obra social y tutor son solo lectura.

**Análisis:** Consulta a `analista-requerimientos` resuelta (2026-11-18). `Paciente_Perfil.dc.html` analizado: datos de contacto (tel, email) editables con botón "Guardar cambios" → requiere `PATCH /api/usuarios/perfil` (solo tel, email). Datos personales (DNI, nombre, apellido, fecha_nac) son solo lectura (cargados por médico en alta). Tutor: no hay requisito documentado para edición en `/perfil`; no implementar hasta definición.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** completado

## Checklist de pasos
- [x] Backend: schemas `PerfilPacienteIn`, `PerfilPacienteOut` en `sistema/app/usuarios/schemas.py`.
- [x] Backend: services `obtener_perfil_paciente()`, `actualizar_perfil_paciente()` (solo telefono, email) en `sistema/app/usuarios/services.py`.
- [x] Backend: controller `GET /api/usuarios/perfil`, `PATCH /api/usuarios/perfil` (protegido, rol paciente) en `sistema/app/usuarios/controller.py`.
- [x] Backend: tests en `sistema/app/usuarios/tests.py` (12 tests: GET exitoso, con obra_social, PATCH teléfono+email, solo teléfono, solo email, email duplicado, email inválido, sin sesión, desde médico, CSRF requerido).
- [x] Frontend: `types/index.ts` → `PerfilPaciente`, `ActualizarPerfilPayload`.
- [x] Frontend: `services/auth.ts` → `obtenerPerfil()`, `actualizarPerfil()`.
- [x] Frontend: `hooks/useAuth.tsx` → `obtenerPerfil()`, `actualizarPerfil()`.
- [x] Frontend: `pages/paciente/Perfil.tsx` → carga datos con GET, muestra DNI/nombre/apellido/fecha_nac/obra_social en solo lectura, edición telefono/email con PATCH + feedback, mantiene "Cambiar contraseña".
- [x] Verificación: `npm run build && npm run lint && npm run typecheck` OK.
- [x] Verificación: `poetry run python manage.py test usuarios --settings=config.test_settings` OK (30/30 tests pass).

## Archivos que toca
- `sistema/app/usuarios/schemas.py`
- `sistema/app/usuarios/services.py`
- `sistema/app/usuarios/controller.py`
- `sistema/app/usuarios/tests.py`
- `sistema/frontend/src/types/index.ts`
- `sistema/frontend/src/services/auth.ts`
- `sistema/frontend/src/hooks/useAuth.tsx`
- `sistema/frontend/src/pages/paciente/Perfil.tsx`

## Cómo se verifica
- Tests: `poetry run python manage.py test usuarios --settings=config.test_settings` (cubre GET/PATCH /perfil, solo tel/email editables, rol paciente, validaciones, permisos)
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo para `GET /api/usuarios/perfil` y `PATCH /api/usuarios/perfil`
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`
- Criterios: `sistema/app/docs/guias/revision.md`

## Notas
- **Perfil Paciente editable:** Solo `telefono` y `email` (PATCH). Datos personales, obra social, tutor: solo lectura.
- **Tutor:** Sin requisito documentado → no implementar hasta definición.
- **ninja-react-contract:** schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.
- **api-error-handling:** `api.ts` centraliza 401→redirect, 403→"Sin permiso", 422→`detail`.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.