# Plantilla de Módulo Frontend (Feature)

## Estructura real del proyecto (`sistema/frontend/src/`)

```text
src/
├── pages/<rol>/              # Páginas por rol (paciente, medico, admin, transportista, bioinformatico, gerente)
│   └── <Pagina>.tsx          # Página completa (contenedor + UI)
├── components/ui/            # Componentes UI compartidos (Button, Card, Table, Input, Tag, Chip, StatePill, SectionHeader, Label, Alert)
├── hooks/
│   ├── useAuth.tsx           # Contexto de autenticación
│   ├── useRol.ts             # Helper de rol
│   └── index.ts
├── services/
│   ├── api.ts                # Cliente HTTP centralizado (fetch + CSRF + credentials: include)
│   ├── auth.ts               # Funciones auth (login, logout, me, cambiarContrasena, getCsrfToken)
│   └── index.ts
├── types/
│   └── index.ts              # Tipos TypeScript (espejo de schemas backend, snake_case → camelCase)
├── layout/
│   ├── Shell.tsx             # Layout principal
│   ├── Sidebar.tsx
│   ├── Header.tsx
│   └── BottomNavTransportista.tsx
├── routes/
│   ├── routes.tsx            # Definición de rutas
│   └── guards.tsx            # Guards auth + rol
├── styles/
│   ├── global.css
│   └── tokens.css
└── main.tsx
```

## Patrón de servicios (`src/services/api.ts` + `src/services/auth.ts`)

```typescript
// src/services/api.ts
const API_BASE = import.meta.env.VITE_API_BASE || '/api';

function getCsrfToken(): string | null {
  const name = 'csrftoken';
  const cookies = document.cookie.split(';');
  for (const cookie of cookies) {
    const [key, value] = cookie.trim().split('=');
    if (key === name) return value;
  }
  return null;
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const csrfToken = getCsrfToken();

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };

  if (csrfToken) {
    headers['X-CSRFToken'] = csrfToken;
  }

  const response = await fetch(url, {
    ...options,
    headers,
    credentials: 'include',
  });

  if (response.status === 401) {
    window.location.href = '/login';
    throw new Error('No autorizado');
  }
  if (response.status === 403) {
    throw new Error('Sin permiso');
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Error desconocido' }));
    throw new Error(error.detail || `Error ${response.status}`);
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}

export const api = {
  get: <T>(endpoint: string) => request<T>(endpoint, { method: 'GET' }),
  post: <T>(endpoint: string, data: unknown) =>
    request<T>(endpoint, { method: 'POST', body: JSON.stringify(data) }),
  patch: <T>(endpoint: string, data: unknown) =>
    request<T>(endpoint, { method: 'PATCH', body: JSON.stringify(data) }),
  delete: <T>(endpoint: string) => request<T>(endpoint, { method: 'DELETE' }),
};
```

```typescript
// src/services/auth.ts
import { api } from './api';

export interface Usuario {
  id: number;
  username: string;
  email: string;
  nombre_completo: string;
  rol: string;
  rol_nombre: string;
  debe_cambiar_contrasena: boolean;
}

export interface LoginPayload { login: string; password: string; }
export interface CambiarContrasenaPayload { password_actual: string; password_nueva: string; }

export async function login(payload: LoginPayload): Promise<Usuario> {
  return api.post<Usuario>('/usuarios/login', payload);
}
export async function logout(): Promise<void> {
  await api.post<void>('/usuarios/logout', {});
}
export async function me(): Promise<Usuario> {
  return api.get<Usuario>('/usuarios/me');
}
export async function cambiarContrasena(payload: CambiarContrasenaPayload): Promise<void> {
  await api.post<void>('/usuarios/cambiar-contrasena', payload);
}
export async function getCsrfToken(): Promise<void> {
  await api.get<{ detail: string }>('/usuarios/csrf-token');
}
```

## Patrón de página (`src/pages/<rol>/<Pagina>.tsx`)

```tsx
import { useAuth } from '@/hooks/useAuth';
import { Card, SectionHeader, Input, Button, Tag, Chip, Table } from '@/components/ui';

export function AltaEstudio() {
  const { usuario } = useAuth();  // usuario: Usuario | null

  // Llamadas a API vía src/services/...
  // const { data, loading, error } = useQuery(...);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Alta de estudio</h1>
        <p className="page-subtitle">Patologías sospechadas, genes obligatorios y adicionales, hallazgos secundarios.</p>
      </div>

      <Card>
        <SectionHeader title="Paciente" tag={<Tag variant="bd">1 · BD: paciente</Tag>} />
        {/* ... */}
      </Card>

      {/* loading / error / empty / data */}
    </div>
  );
}
```

## Reglas clave

- **No crear** carpetas `features/` ni `api/` por feature. Usar `src/services/api.ts` y `src/services/auth.ts`.
- **Tipos** en `src/types/index.ts` (camelCase, espejo de schemas backend snake_case).
- **Componentes UI** de `src/components/ui/`.
- **Autenticación** vía `useAuth` hook (`src/hooks/useAuth.tsx`).
- **Rutas** en `src/routes/routes.tsx` con guards de `src/routes/guards.tsx`.
- **CSRF**: llamar `auth.getCsrfToken()` antes del primer `login`; `api.ts` maneja el header `X-CSRFToken` automáticamente.