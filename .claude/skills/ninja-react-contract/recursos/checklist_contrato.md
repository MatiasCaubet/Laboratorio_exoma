# Checklist de Contrato Back <-> Front (Proyecto Exoma)

- [ ] **URL y método HTTP:** Coinciden exactamente con el prefix del `Router` (`/api/usuarios/`, `/api/pacientes/`, `/api/estudios/`, `/api/gestion-economica/`, `/api/extracciones/`, `/api/logistica/`, `/api/resultados/`, `/api/notificaciones/`) y el decorador (`GET`, `POST`, `PATCH`, `DELETE`).
- [ ] **Slash final:** Respetar la convención del router de Django Ninja (con `/` final en listados y detalle) para evitar redirecciones `301`/`307` en peticiones `POST` o `PATCH`.
- [ ] **Campos del payload (`In` / `Patch`):** Los nombres enviados en `JSON.stringify(...)` son idénticos a los atributos `snake_case` del `Schema` de entrada (Pydantic). El frontend usa `camelCase` en TypeScript; la conversión es automática al serializar.
- [ ] **Campos de respuesta (`Out`):** Los componentes y tablas leen exactamente las claves definidas en el `Schema` de salida (convertidas a `camelCase` en `src/types/index.ts`).
- [ ] **Tipos y nulabilidad:** `Optional[...]` y valores por defecto en backend ↔ `?` y valores por defecto en `src/types/index.ts`. `date`/`datetime` → `string` ISO. `Decimal` → `number`.
- [ ] **Paginación:** Confirmar `@paginate(PageNumberPagination, page_size=20)` en controller. Respuesta = **lista directa** (no `{items, count}`). Frontend no pagina manualmente.
- [ ] **Query params:** Los filtros enviados por `URLSearchParams` coinciden con los parámetros declarados en la firma del endpoint.
- [ ] **Errores:** Formato `{"detail": "..."}`. `401` redirige a login; `403` = "Sin permiso"; `404`/`409`/`422`/`500` muestran `detail`. No hay errores de campo estructurados en `422`.
- [ ] **CSRF:** Frontend envía `X-CSRFToken` header (cookie `csrftoken`) en POST/PATCH/DELETE vía `src/services/api.ts`. Backend valida con `django_auth` (SessionAuth con CSRF).
- [ ] **Autenticación:** Sesión Django + cookie. `credentials: 'include'` en todos los fetch. `auth.getCsrfToken()` antes de primer `login`.
- [ ] **Documentación automática:** Verificar en `/api/docs` (Swagger) que el endpoint aparece con schemas correctos.