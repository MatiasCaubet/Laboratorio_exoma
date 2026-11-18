# Plan — Perfil de Paciente (Paciente_Perfil)

**Fase:** 05

**Objetivo:** Implementar el perfil editable de Paciente con endpoint `GET /api/usuarios/perfil` y `PATCH /api/usuarios/perfil` (solo `telefono` y `email` editables), y actualizar la pantalla `pages/paciente/Perfil.tsx` manteniendo el cambio de contraseña. Datos personales (DNI, nombre, apellido, fecha_nac), obra social y tutor son solo lectura.

**Análisis:** Consulta a `analista-requerimientos` resuelta (2026-11-18). `Paciente_Perfil.dc.html` analizado: datos de contacto (tel, email) editables con botón "Guardar cambios" → requiere `PATCH /api/usuarios/perfil` (solo tel, email). Datos personales (DNI, nombre, apellido, fecha_nac) son solo lectura (cargados por médico en alta). Tutor: no hay requisito documentado para edición en `/perfil`; no implementar hasta definición.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** pendiente

## Checklist de pasos
- [ ] Backend: schemas `PerfilPacienteIn`, `PerfilPacienteOut` en `sistema/app/usuarios/schemas.py`.
- [ ] Backend: services `obtener_perfil_paciente()`, `actualizar_perfil_paciente()` (solo telefono, email) en `sistema/app/usuarios/services.py`.
- [ ] Backend: controller `GET /api/usuarios/perfil`, `PATCH /api/usuarios/perfil` (protegido, rol paciente) en `sistema/app/usuarios/controller.py`.
- [ ] Backend: tests `test_esc05_perfil_paciente`, `test_perfil_patch` en `sistema/app/usuarios/tests.py`.
- [ ] Frontend: `pages/paciente/Perfil.tsx` → agregar edición datos contacto (tel, email) con `PATCH /api/usuarios/perfil` + mantener "Cambiar contraseña".
- [ ] Frontend: `routes.tsx` → ruta `/paciente/perfil` (protegido `paciente`).
- [ ] Frontend: `services/auth.ts` → `obtenerPerfil()`, `actualizarPerfil()`.
- [ ] Frontend: `hooks/useAuth.tsx` → `actualizarPerfil()`.
- [ ] Frontend: `routes/guards.tsx` → validar acceso por rol `paciente`.
- [ ] Verificación: `npm run build && npm run lint && npm run typecheck` OK.
- [ ] Verificación: `poetry run python manage.py test usuarios --settings=config.test_settings` OK.

## Archivos que toca
- `sistema/app/usuarios/schemas.py`
- `sistema/app/usuarios/services.py`
- `sistema/app/usuarios/controller.py`
- `sistema/app/usuarios/tests.py`
- `sistema/frontend/src/pages/paciente/Perfil.tsx`
- `sistema/frontend/src/routes/routes.tsx`
- `sistema/frontend/src/services/auth.ts`
- `sistema/frontend/src/hooks/useAuth.tsx`
- `sistema/frontend/src/routes/guards.tsx`

## Cómo se verifica
- Tests: `poetry run python manage.py test usuarios --settings=config.test_settings` (cubre GET/PATCH /perfil, solo tel/email editables, rol paciente)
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
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.