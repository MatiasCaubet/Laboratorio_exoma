---

### 3. `.claude/skills/react-feature-ui/recursos/checklist_ui.md`

```markdown
# Checklist de Calidad UI (React + Django Ninja)

- [ ] **Contrato alineado:** Las rutas, métodos HTTP y nombres de propiedades (`snake_case` en backend → `camelCase` en TypeScript) coinciden con los `Schema` de Django Ninja. Rutas base: `/api/usuarios/`, `/api/pacientes/`, `/api/estudios/`, `/api/gestion-economica/`, `/api/extracciones/`, `/api/logistica/`, `/api/resultados/`, `/api/notificaciones/`.
- [ ] **Sin `fetch` en componentes:** Todas las peticiones usan `src/services/api.ts` (`api.get`, `api.post`, `api.patch`, `api.delete`) y `src/services/auth.ts` para auth.
- [ ] **Estados completos:** La vista contempla `loading`, `error` (con opción de reintento), `empty` y `data`.
- [ ] **Prevención de doble envío:** Los botones de submit se deshabilitan mientras la petición está en curso (`isSubmitting` / `loading`).
- [ ] **Errores de validación (`422`):** Si el backend devuelve `{"detail": ...}`, se muestra el mensaje al usuario sin romper la pantalla.
- [ ] **CSRF y sesión:** Se llama `auth.getCsrfToken()` antes de `login`; `api.ts` envía `X-CSRFToken` y `credentials: 'include'` automáticamente.
- [ ] **Tipos TypeScript:** Definidos/extendidos en `src/types/index.ts` como espejo de schemas backend.
- [ ] **Componentes UI:** Reutilizan `src/components/ui/` (Button, Card, Table, Input, Tag, Chip, StatePill, SectionHeader, Label, Alert).
- [ ] **Guards de ruta:** La página está protegida en `src/routes/routes.tsx` con `src/routes/guards.tsx` (autenticación + rol).
- [ ] **Limpieza de efectos:** Si hay `useEffect` para fetching, evita condiciones de carrera (usando `AbortController` o flag de desmontaje).
```