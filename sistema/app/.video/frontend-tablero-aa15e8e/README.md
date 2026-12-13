# Frontend - Sistema Core Laboratorio de Exoma Clínico

Aplicación React + Vite + TypeScript que consume la API Django Ninja del backend.

## Stack tecnológico

- **React 19** + **TypeScript**
- **Vite** como bundler y dev server
- **React Router v7** para navegación SPA
- **ESLint** + **Prettier** para linting y formato
- **Proxy Vite** hacia backend Django (`/api` → `http://localhost:8000`)

## Estructura de carpetas

```
src/
├── components/ui/      # Componentes UI reutilizables (Card, Button, Input, Table, etc.)
├── hooks/              # Hooks personalizados (useAuth, useRol)
├── layout/             # Shell, Header, Sidebar, BottomNavTransportista
├── pages/              # Páginas por actor
│   ├── medico/         # 4 páginas
│   ├── paciente/       # 4 páginas
│   ├── admin/          # 4 páginas
│   ├── transportista/  # 3 páginas + 1 detalle + layout móvil
│   ├── bioinformatico/ # 3 páginas (Bandeja, Informados, Variantes)
│   └── gerente/        # 2 páginas
├── routes/             # Configuración de rutas y guards
├── services/           # Cliente HTTP (api.ts) y auth (auth.ts)
├── styles/             # tokens.css (design system) + global.css
├── types/              # Tipos TypeScript compartidos
└── main.tsx            # Punto de entrada
```

## Scripts disponibles

```bash
npm run dev        # Servidor de desarrollo (puerto 5173)
npm run build      # Build de producción (tsc + vite build)
npm run lint       # ESLint
npm run typecheck  # TypeScript check (sin emitir)
npm run preview    # Preview del build
```

## Variables de entorno

Copiar `.env.example` a `.env` y completar:

```env
VITE_API_BASE=/api
```

El proxy de Vite redirige `/api/*` a `http://localhost:8000` para mantener cookies de sesión y CSRF sin CORS.

## Autenticación

- Sesión Django + CSRF (cookies `sessionid` y `csrftoken`)
- Endpoints usados:
  - `POST /api/usuarios/login` (login)
  - `POST /api/usuarios/logout` (logout)
  - `GET /api/usuarios/me` (usuario actual + rol)
  - `POST /api/usuarios/cambiar-contrasena` (requiere sesión)
  - `GET /api/usuarios/csrf-token` (inicializa cookie CSRF)

## Roles y menús

| Rol | Páginas de menú |
|-----|-----------------|
| Médico | Alta paciente, Alta estudio, Estudios de mis pacientes, Cupones |
| Paciente/Tutor | Presupuesto, Turno, Historial, Mi perfil |
| Administrativo | Bandeja (home), Presupuestos, Muestras, Envios |
| Transportista | Recorrido, Historial, Perfil (bottom nav móvil) |
| Bioinformático | Bandeja (tabs), Informados, Variantes (detalle) |
| Gerente médico | Catálogo, Cupones |

## Design tokens

Ver `src/styles/tokens.css` - colores, tipografías (IBM Plex Sans/Mono), espaciados, componentes base (`.card`, `.btn`, `.in`, `.lbl`, `.nav`, `.st`, `.tag`, tablas).

## Dependencias de Fase 3 (backend)

Hasta que Fase 3 entregue stubs reales, el frontend usa mocks en `src/services/` para:
- Proxy `/api/sintomas` (SNOMED sin clave)
- Integraciones: CDSS, Apigen, Familiograma, Obras Sociales, Avisos, Chatbot, Recorridos, FedEx, Ministerio, Facility, Bot
- **Vouchers excluido** (actualización 2026-11-15)

## Verificación

```bash
npm run build   # Sin errores
npm run lint    # Sin warnings bloqueantes
npm run typecheck  # Si TypeScript confirmado
```

Navegación manual completa: login → cada menú por rol → cada pantalla → logout.
Transportista: probar en viewport móvil (DevTools device toolbar).

## Convenciones

- Rutas en kebab-case: `/medico/pacientes/alta`
- Componentes en PascalCase: `AltaPaciente.tsx`
- Hooks con prefijo `use`: `useAuth`, `useRol`
- Types en `src/types/index.ts`
- Alias `@` → `src/`