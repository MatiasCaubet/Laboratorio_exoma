# Plan — Primer acceso con cambio obligatorio de contraseña (ESC-05)

**Fase:** 05

**Objetivo:** Implementar la redirección obligatoria en el frontend cuando `user.debe_cambiar_contrasena === true` (ESC-05), permitiendo cerrar sesión y refrescando `me()` tras actualizar la clave. El backend ya setea `debe_cambiar_contrasena = False` en `cambiar_contrasena` (services.py:29 confirmado).

**Análisis:** Consulta a `analista-requerimientos` resuelta (2026-11-18). Flujo ESC-05 confirmado: flag `debe_cambiar_contrasena` en backend, frontend debe forzar redirección a cambio de contraseña en guards, permitiendo logout y refrescando usuario tras éxito.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** completado

## Checklist de pasos
- [x] Frontend: `routes/guards.tsx` → redirección obligatoria en `RequireAuth` y `PublicOnly` cuando `user.debe_cambiar_contrasena === true` (permitiendo acceso a `/cambiar-contrasena` y logout).
- [x] Frontend: `hooks/useAuth.tsx` → agregar `cambiarContrasena()` que llama al servicio y refresca `user` (via `refreshUser`/`me()`) tras éxito.
- [x] Frontend: `pages/CambiarContrasena.tsx` (NUEVO) — página dedicada para cambio forzado, muestra aviso claro, permite logout, redirige a home del rol tras éxito.
- [x] Frontend: `routes/routes.tsx` — ruta `/cambiar-contrasena` protegida con `RequireAuth` (sin roles específicos).
- [x] Frontend: `pages/paciente/Perfil.tsx` y `pages/transportista/Perfil.tsx` — usan `cambiarContrasena` del hook (con refresh automático).
- [x] Backend: tests existentes en `sistema/app/usuarios/tests.py` cubren ESC-05 (`test_esc05_cambio_obligatorio_y_validacion`, `test_esc05_bloquea_api_hasta_cambiar_contrasena`).
- [x] Verificación: `npm run build && npm run lint && npm run typecheck` OK.
- [x] Verificación: `poetry run python manage.py test usuarios --settings=config.test_settings` OK (30/30).

## Archivos que toca
- `sistema/app/usuarios/tests.py` (tests existentes cubren ESC-05)
- `sistema/frontend/src/routes/guards.tsx`
- `sistema/frontend/src/hooks/useAuth.tsx`
- `sistema/frontend/src/services/auth.ts` (ya existe `cambiarContrasena`)
- `sistema/frontend/src/pages/CambiarContrasena.tsx` (NUEVO)
- `sistema/frontend/src/routes/routes.tsx`
- `sistema/frontend/src/pages/paciente/Perfil.tsx`
- `sistema/frontend/src/pages/transportista/Perfil.tsx`

## Cómo se verifica
- Tests: `poetry run python manage.py test usuarios --settings=config.test_settings` (cubre ESC-05 flujo obligatorio True→False)
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`
- Criterios: `sistema/app/docs/guias/revision.md`

## Notas
- **ESC-05 backend:** `cambiar_contrasena` ya setea `debe_cambiar_contrasena = False` (services.py:29).
- **Frontend CT derivado:** guards/redirección obligatoria en `routes/guards.tsx` cuando `user.debe_cambiar_contrasena === true`.
- **Permitir logout:** Usuario puede cerrar sesión aunque tenga `debe_cambiar_contrasena = true` (botón en `CambiarContrasena.tsx` y `Header.tsx` funciona siempre).
- **Refrescar me():** Tras éxito en `cambiarContrasena()`, `useAuth.tsx` llama a `refreshUser()` que ejecuta `me()` y actualiza `user.debe_cambiar_contrasena` a `false`.
- **Sin alterar flujo normal:** Usuarios con `debe_cambiar_contrasena === false` (`medico_test`, `paciente_test`, `admin_test`) navegan normalmente sin redirección.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.