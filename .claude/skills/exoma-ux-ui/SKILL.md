---
name: exoma-ux-ui
description: Guía UX/UI unificada para el frontend del Sistema Core del Laboratorio de Exoma Clínico (sistema/frontend/). Combina las mejores prácticas de frontend-design, ui-styling, ui-ux-pro-max y web-design-guidelines adaptadas al stack real del proyecto (React + Vite, CSS Modules + tokens.css, componentes propios en src/components/ui/). Usar siempre que se cree o modifique una vista, formulario, listado o componente de interfaz.
---

# Exoma UX/UI - Guía Unificada de Interfaz

**Stack real del proyecto:** React 18 + Vite + TypeScript, CSS custom properties (tokens.css), componentes UI propios en `src/components/ui/` (Button, Card, Input, Chip, Tag, Alert, SectionHeader, Table, StatePill, Label). **No usa Tailwind, shadcn/ui, Radix UI ni librerías externas de UI.** Tipografías: IBM Plex Sans / IBM Plex Mono (tokens.css).

---

## 1. Principios de Diseño Exoma

### 1.1 Identidad visual (desde tokens.css + prototipos .dc.html)
- **Marca (DECISIONES D-29, instrucción del usuario del 2026-11-25):** el producto se llama «GenomIT · Exoma clínico». El logo oficial es blanco (`src/assets/logo-genomit-blanco.png`, `alt="GenomIT"`) y solo se usa sobre fondos oscuros (header y panel del login). La doble hélice queda en el favicon y en el encabezado del formulario de login. «Laboratorio central» es término del dominio, no la marca.
- **Paleta base:** Header `#1B224A`, Primary `#5A3EF8` (hover `#3F25D1`, acento suave `#EEEBFF`), BG `#F4F6F5`, Card `#FFFFFF`, Text `#1B2430`, Muted `#4A5563`, Border `#D9DEDC`. Oscuro: Header `#10142C`, Primary `#A193FF`.
- **Estados:** Info `#EAF0FB`/`#1B4AA6`, Warn `#FFF4CC`/`#6B4F00`, Danger `#FCEEE2`/`#8F3E07`, Success `#F5F3FF`/`#3F25D1`
- **Tipografía:** IBM Plex Sans (UI), IBM Plex Mono (datos técnicos, tags, chips)
- **Espaciado:** Escala 4/8/12/16/20/24/32px (`--space-*`)
- **Radio:** 4/6/8/999px (`--radius-*`)
- **Sombra:** `0 1px 3px rgba(0,0,0,0.08)` (`--shadow-card`)

### 1.2 Reglas de oro (adaptadas de ui-ux-pro-max + frontend-design)
1. **Accesibilidad primero:** Contraste 4.5:1, labels visibles, focus-visible 2px primary, aria-labels en iconos, teclado navegable
2. **Touch targets mínimos 44×44px** (inputs, botones, chips), 8px spacing entre interactivos
3. **Mobile-first:** Breakpoint desktop `>= 640px` (tokens.css usa `auto-fit` minmax 220px)
4. **Tokens obligatorios:** Usar siempre variables de `tokens.css` — nada de hex crudos en componentes
5. **Componentes propios:** Reutilizar `src/components/ui/` — no inventar nuevos primitivos
6. **Consistencia visual:** Una sola forma de hacer cada cosa (un Input, un Button, un Chip, un Alert)

---

## 2. Reglas Específicas Exoma (CT derivadas)

### 2.1 Contraseñas — Toggle "ojito" obligatorio
- Todo `<input type="password">` **debe** tener botón adyacente para mostrar/ocultar
- Botón: `type="button"`, `aria-label="Mostrar contraseña" / "Ocultar contraseña"`, ícono SVG accesible (`aria-hidden="true"`)
- **Asterisco obligatorio:** `PasswordInput.tsx` debe mostrar un único `*` cuando `required` está activo (sin duplicarlo si el `label` no lo trae). El componente lo gestiona internamente: `{props.required && <span style={{ color: '#8F3E07', marginLeft: '4px' }}>*</span>}`.
- Implementación: Extender `Input.tsx` con prop `showPasswordToggle?: boolean` o crear `PasswordInput.tsx` que componga `Input`

### 2.2 Selección múltiple — Prohibido `<select multiple>` nativo
- Usar **chips seleccionables** (`Chip` con `aria-pressed="true/false"`, `role="button"`, `tabIndex=0`, `onKeyDown` Enter/Space)
- O **checkboxes accesibles** en lista vertical (label + input, `aria-describedby` para ayuda)
- Cada opción: estado visual claro (pressed = primary bg, unpressed = chip bg), focus-visible

### 2.3 Formularios y validación
- **Campos obligatorios:** Marcar **todos** con `*` en el label (ej: `<label>Nombre *</label>`)
- **Validación en tiempo real:** `onBlur` + `onChange` (debounced 300ms) → mostrar error/helper bajo el input
- **Estilo autofill:** En `global.css` agregar:
  ```css
  input:-webkit-autofill,
  input:-webkit-autofill:hover,
  input:-webkit-autofill:focus {
    -webkit-box-shadow: 0 0 0 1000px var(--color-input-bg) inset !important;
    -webkit-text-fill-color: var(--color-text) !important;
    transition: background-color 5000s ease-in-out 0s;
  }
  ```
- **Submit:** Deshabilitar botón mientras hay errores o petición en curso (`isLoading`)
- **Separación formulario-acción:** Separación vertical mínima de **16px / `var(--space-lg)`** entre el último campo de un formulario y sus botones de acción (aplicar `marginTop: 'var(--space-lg)'` al botón de submit o contenedor de acciones).

### 2.4 Layout responsive en formularios (> 5 campos)
- **Desktop (`>= 640px`):** Grilla 2 columnas para pares de campos cortos:
  - `Nombre` / `Apellido`
  - `Matrícula` / `Teléfono`
  - `Contraseña` / `Confirmar contraseña`
  - `Login` / `Email`
- **Móvil (`< 640px`):** 1 columna, ancho 100%
- Usar clase `.grid-2` de `tokens.css` (ya existe: `auto-fit minmax(220px, 1fr)`)

### 2.5 Primitivos — Reutilizar siempre `src/components/ui/`
| Componente | Archivo | Uso |
|------------|---------|-----|
| Button | `Button.tsx` | Primary/secondary, sizes, `isLoading` |
| Card | `Card.tsx` | Contenedor principal con padding |
| Input | `Input.tsx` | Label, error, helperText, `readOnly` |
| Chip | `Chip.tsx` | Selección múltiple, tags, `removable` |
| Tag | `Tag.tsx` | Estados, badges (variants: api, bd, out, src, pend, muted, urgent) |
| Alert | estilos `.alert-*` en tokens.css | Info/Warn/Danger inline |
| SectionHeader | `SectionHeader.tsx` | Título + subtitle + actions + tag |
| Table | `Table.tsx` | Listados; con `onRowClick` las filas se operan con teclado y `selectedKey` marca la elegida |
| StatePill | `StatePill.tsx` | Estados de entidades |
| Field | `Field.tsx` | Etiqueta + control + ayuda + error con `aria-describedby`; base de Input, Textarea y Select |
| Textarea | `Input.tsx` | Texto largo con la misma API que Input |
| Switch | `Switch.tsx` | Interruptor `role="switch"` con etiqueta y descripción |
| SegmentedControl | `SegmentedControl.tsx` | Opciones excluyentes (`radiogroup`, flechas del teclado) |
| DropdownMenu | `DropdownMenu.tsx` | Menú accesible (Esc, clic afuera, flechas); se cierra al activar un `menuitem` |
| Modal | `Modal.tsx` | Diálogo con foco atrapado, Esc y scroll del fondo bloqueado |
| Skeleton / EmptyState | `Estados.tsx` | Carga con la forma del contenido y estado vacío |

### 2.6 Tokens, temas y preferencias (2026-11-24)
- **Colores:** solo tokens `--color-*` de `tokens.css`; nunca hex en los `.tsx`. Los mismos nombres cambian de valor en `:root[data-theme="dark"]` y `[data-contraste="alto"]`, así que un color fijo rompe el tema oscuro. Un documento que debe verse siempre claro (la factura imprimible) usa la clase `tema-claro`.
- **Texto:** escala en `rem` (`--text-2xs` a `--text-3xl`); la preferencia de tamaño escala `html`. No usar `px` en `fontSize`.
- **Movimiento:** una curva (`--ease`) y tres duraciones (`--dur-fast`, `--dur-menu`, `--dur-enter`), que valen 0 con movimiento reducido. Solo se animan color, fondo, borde, opacidad y transform.
- **Preferencias:** `hooks/usePreferencias.tsx` (tema claro/oscuro/sistema, tamaño de texto, contraste alto, reducir animaciones, densidad). Se guardan en `localStorage` del dispositivo y se aplican como `data-*` en `<html>`; `index.html` las aplica antes del primer render.
- **Rótulos:** minúscula de oración, sin `uppercase` ni tracking. Códigos (`EST-`, `SS-`, `M-`) con la clase `.codigo` en IBM Plex Mono.
- **Mi perfil:** `/mi-perfil`, accesible desde el menú de usuario del Header para todos los roles.

---

## 3. Patrones de Pantalla (adaptados de react-feature-ui + ui-ux-pro-max)

### 3.1 Estados de interfaz (4 obligatorios)
Toda vista con datos **debe** renderizar explícitamente:
1. **Cargando** — `<Skeleton />` con la forma del contenido
2. **Error** — `.alert-danger` con mensaje + botón reintentar
3. **Vacío** — `<EmptyState />` (o `emptyMessage` de Table) con mensaje y, si corresponde, la acción
4. **Datos** — Contenido real (tabla, grid, cards)

### 3.2 Formularios de alta/edición
- Capturar `422` de Ninja (`error.detail`) → mostrar mensaje por campo o formulario
- Bloquear submit mientras `isLoading`
- `onBlur` valida campo individual, `onSubmit` valida todo

### 3.3 Navegación y guards
- `RequireAuth` + `PublicOnly` en `routes/guards.tsx`
- Roles: `medico`, `paciente`, `administrativo`, `transportista`, `bioinformatico`, `gerente`
- `user.rol` (técnico) / `user.rol_nombre` (legible) de `UsuarioOut`

---

## 4. Checklist de Auditoría (pre-entrega)

Antes de dar por terminada una vista/componente, verificar:

- [ ] **Tokens:** ¿Solo variables de `tokens.css`? (ningún hex crudo)
- [ ] **Componentes:** ¿Reutiliza `src/components/ui/`?
- [ ] **Contraste:** ¿4.5:1 en texto, 3:1 en bordes/UI?
- [ ] **Focus:** ¿`focus-visible` 2px primary en todos los interactivos?
- [ ] **Labels:** ¿Todos los inputs tienen `<label>` visible + `*` si obligatorio?
- [ ] **Password:** ¿Toggle "ojito" con `aria-label`?
- [ ] **Multiselect:** ¿Chips/checkboxes accesibles (no `<select multiple>`)?
- [ ] **Autofill:** ¿Estilo en `global.css` con tokens?
- [ ] **Responsive:** ¿Grid 2 col desktop, 1 col móvil en formularios >5 campos?
- [ ] **Validación:** ¿`onBlur` + `onChange` debounced, errores bajo input?
- [ ] **Estados 4:** ¿Cargando / Error / Vacío / Datos implementados?
- [ ] **TypeScript:** ¿`strict`, sin `any`, tipos en `src/types/index.ts`?
- [ ] **Build/Lint/Typecheck:** ¿`npm run build && npm run lint && npm run typecheck` OK?

---

## 5. Referencias Rápidas (archivos del proyecto)

| Archivo | Qué define |
|---------|------------|
| `src/styles/tokens.css` | Paleta, tipografía, espaciado, radio, sombras, utilidades (`.grid-2`, `.card`, `.btn`, `.in`, `.chip`, `.tag`, `.alert-*`, `.form-group`) |
| `src/styles/global.css` | Base + import tokens + autofill fix |
| `src/components/ui/Input.tsx` | Input base (label, error, helperText, readOnly) |
| `src/components/ui/PasswordInput.tsx` | **(NUEVO)** Input con toggle "ojito" |
| `src/components/ui/Chip.tsx` | Chip base (removable, onRemove) |
| `src/components/ui/SelectChips.tsx` | **(NUEVO)** Selección múltiple con chips |
| `src/components/ui/Button.tsx` | Button (variant, size, isLoading) |
| `src/components/ui/Card.tsx` | Card container |
| `src/components/ui/SectionHeader.tsx` | Header de sección |
| `src/components/ui/Tag.tsx` | Tags de estado |
| `src/components/ui/Alert.tsx` | Alertas (si existe, si no usar `.alert-*`) |
| `src/hooks/useAuth.tsx` | Contexto auth (user, login, logout, refreshUser, cambiarContrasena, etc.) |
| `src/services/auth.ts` | Funciones API (login, me, cambiarContrasena, obtenerPerfil, actualizarPerfil, obtenerEspecialidades, registroMedico) |
| `src/routes/guards.tsx` | `RequireAuth`, `PublicOnly` |
| `src/routes/routes.tsx` | Definición de rutas |

---

## 6. Cómo Usar Esta Skill

1. **Antes de crear/modificar una vista:** Leer esta skill + revisar componentes existentes en `src/components/ui/`
2. **Durante la implementación:** Aplicar reglas de §2 y §3, usar checklist §4
3. **Antes de entregar:** Ejecutar `npm run build && npm run lint && npm run typecheck` y verificar checklist §4
4. **Si hay duda:** Consultar `tokens.css` para tokens, prototipos `.dc.html` en `sistema/Documentación de requerimientos/Prototipo/` para referencia visual

---

**Nota:** Esta skill **sustituye** el uso directo de `frontend-design`, `ui-styling`, `ui-ux-pro-max` y `web-design-guidelines` para el proyecto Exoma. Esas skills genéricas referencian Tailwind/shadcn/ui/Radix que **no están en el proyecto**. Esta skill adapta sus principios al stack real (CSS custom properties + componentes propios).