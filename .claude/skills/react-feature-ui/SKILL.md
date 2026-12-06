---
name: react-feature-ui
description: Crear o modificar vistas, formularios, listados y servicios de React conectados a endpoints de Django Ninja. Usar siempre que se implemente una pantalla nueva en el frontend, se integre un endpoint de la API o se refactorice un módulo de interfaz de usuario.
---

# React Feature UI

Estándar del proyecto para construir módulos de frontend en React desacoplados, predecibles y alineados con los contratos de Django Ninja.

## Estructura real del proyecto (sistema/frontend/src/)

```text
src/
├── pages/                    # Páginas por rol (paciente, medico, admin, transportista, bioinformatico, gerente)
│   ├── paciente/
│   ├── medico/
│   ├── admin/
│   ├── transportista/
│   ├── bioinformatico/
│   └── gerente/
├── components/
│   └── ui/                   # Componentes UI compartidos (Button, Card, Table, Input, Tag, Chip, Alert, etc.)
├── hooks/
│   ├── useAuth.tsx           # Contexto de autenticación (usuario, login, logout, me)
│   ├── useRol.ts             # Helper para obtener rol del usuario actual
│   └── index.ts
├── services/
│   ├── api.ts                # Cliente HTTP centralizado (fetch + CSRF + credentials: include)
│   ├── auth.ts               # Funciones de auth (login, logout, me, cambiarContrasena)
│   └── index.ts
├── layout/
│   ├── Shell.tsx             # Layout principal con Sidebar + Header
│   ├── Sidebar.tsx
│   ├── Header.tsx
│   └── BottomNavTransportista.tsx
├── routes/
│   ├── routes.tsx            # Definición de rutas con React Router
│   └── guards.tsx            # Guards de autenticación y roles
├── types/
│   └── index.ts              # Tipos TypeScript compartidos (mirror de schemas backend)
├── styles/
│   ├── global.css
│   └── tokens.css
└── main.tsx
```

## Flujo de trabajo obligatorio

1. **Verificar el contrato de la API antes de codificar:**
   - Revisar los archivos `schemas.py` y `controller.py` del módulo correspondiente en Django Ninja (`sistema/app/<modulo>/`).
   - Consultar `/api/docs` (Swagger/OpenAPI) generado por Django Ninja.
   - Nunca inventar rutas, query params ni nombres de campos. Respetar exactamente el `snake_case` definido en los schemas `In`, `Out` y `Patch` del backend.
   - Las rutas base son `/api/usuarios/`, `/api/pacientes/`, `/api/estudios/`, `/api/gestion-economica/`, `/api/extracciones/`, `/api/logistica/`, `/api/resultados/`, `/api/notificaciones/`.

2. **Respetar la arquitectura del proyecto:**
   - **Llamadas HTTP**: centralizadas en `src/services/api.ts` (función `request` genérica + objeto `api` con `get`, `post`, `patch`, `delete`). No crear archivos `api/` por feature.
   - **Autenticación**: usar `src/services/auth.ts` (login, logout, me, cambiarContrasena, getCsrfToken) y el hook `useAuth` (`src/hooks/useAuth.tsx`).
   - **Componentes UI**: reutilizar los de `src/components/ui/` (Button, Card, Table, Input, Tag, Chip, StatePill, SectionHeader, Label, Alert).
   - **Tipos**: definir/extender en `src/types/index.ts` (espejo de schemas backend, `snake_case` en backend → `camelCase` en frontend).
   - **Páginas**: crear en `src/pages/<rol>/<Pagina>.tsx` siguiendo el patrón de las existentes.
   - **Rutas**: registrar en `src/routes/routes.tsx` con guards de `src/routes/guards.tsx`.

3. **Cubrir los 4 estados de interfaz y errores de Ninja:**
   - Toda vista con carga de datos debe renderizar explícitamente: **cargando**, **error**, **estado vacío** y **datos cargados**.
   - En formularios de alta/edición, capturar respuestas `422 Unprocessable Entity` de Pydantic/Django Ninja (`error.detail`) y mostrar el mensaje asociado al campo o al formulario, bloqueando el botón de envío mientras la petición está en curso.
   - El cliente `api.ts` lanza `Error` con `.status` (401, 403, 404, 409, 422, 500) y `.detail`. `401` redirige a `/login`; `403` muestra "Sin permiso".

4. **CSRF y sesión:**
   - El backend usa sesión de Django + CSRF (`django_auth` de Ninja). El frontend debe:
     - Llamar `auth.getCsrfToken()` antes del primer `login` (setea cookie `csrftoken`).
     - Enviar header `X-CSRFToken` en todas las peticiones mutantes (POST, PATCH, DELETE) — lo hace `api.ts` automáticamente leyendo la cookie.
     - Usar `credentials: 'include'` en todos los `fetch` — lo hace `api.ts`.

5. **Auditoría final:**
   - Antes de dar por terminada la implementación, validar todos los puntos de `recursos/checklist_ui.md`.