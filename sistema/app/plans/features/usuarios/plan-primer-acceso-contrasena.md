# Plan — Primer acceso con cambio obligatorio de contraseña (ESC-05)

**Fase:** 05

**Objetivo:** Implementar la redirección obligatoria en el frontend cuando `user.debe_cambiar_contrasena === true` (ESC-05), permitiendo cerrar sesión y refrescando `me()` tras actualizar la clave. El backend ya setea `debe_cambiar_contrasena = False` en `cambiar_contrasena` (services.py:29 confirmado).

**Análisis:** Consulta a `analista-requerimientos` resuelta (2026-11-18). Flujo ESC-05 confirmado: flag `debe_cambiar_contrasena` en backend, frontend debe forzar redirección a cambio de contraseña en guards, permitiendo logout y refrescando usuario tras éxito.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** pendiente

## Checklist de pasos
- [ ] Frontend: `routes/guards.tsx` → redirección obligatoria cuando `user.debe_cambiar_contrasena === true` (permitiendo cerrar sesión y refrescando `me()` tras actualizar la clave).
- [ ] Frontend: `hooks/useAuth.tsx` → exponer `cambiarContrasena()` que llame al servicio y refresque `user` tras éxito.
- [ ] Backend: tests `test_esc05_cambio_obligatorio_contrasena` en `sistema/app/usuarios/tests.py` (verifica `debe_cambiar_contrasena: True → False` tras cambio).
- [ ] Verificación: `npm run build && npm run lint && npm run typecheck` OK.
- [ ] Verificación: `poetry run python manage.py test usuarios --settings=config.test_settings` OK.

## Archivos que toca
- `sistema/app/usuarios/tests.py`
- `sistema/frontend/src/routes/guards.tsx`
- `sistema/frontend/src/hooks/useAuth.tsx`
- `sistema/frontend/src/services/auth.ts` (ya existe `cambiarContrasena`)

## Cómo se verifica
- Tests: `poetry run python manage.py test usuarios --settings=config.test_settings` (cubre ESC-05 flujo obligatorio True→False)
- Build/lint/typecheck: `npm run build && npm run lint && npm run typecheck` OK
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`
- Criterios: `sistema/app/docs/guias/revision.md`

## Notas
- **ESC-05 backend:** `cambiar_contrasena` ya setea `debe_cambiar_contrasena = False` (services.py:29).
- **Frontend CT derivado:** guards/redirección obligatoria en `routes/guards.tsx` cuando `user.debe_cambiar_contrasena === true`.
- **Permitir logout:** Usuario debe poder cerrar sesión aunque tenga `debe_cambiar_contrasena = true`.
- **Refrescar me():** Tras éxito en `cambiarContrasena()`, refrescar usuario con `me()`.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.