---
name: exoma-ux-ui
description: Guía UX/UI unificada para el frontend del Sistema Core del Laboratorio de Exoma Clínico (sistema/frontend/). Stack real - React + Vite + TypeScript, shadcn/ui sobre Tailwind v4 con los tokens de GenomIT (tokens.css), primitivos del sistema en src/components/ui/. Incluye las reglas de oro de Theo Mandel y las 10 heurísticas de Jakob Nielsen como criterio obligatorio. Usar siempre que se cree o modifique una vista, formulario, listado o componente de interfaz.
---

# Exoma UX/UI - Guía Unificada de Interfaz

**Stack real del proyecto (instrucción del usuario del 2026-12-04):** React 19 + Vite + TypeScript, **shadcn/ui** (Radix UI) sobre **Tailwind CSS v4**. Los componentes que genera la CLI de shadcn viven en `src/components/ui/shadcn/` y no se editan a mano. Las páginas usan los **primitivos del sistema** de `src/components/ui/` (Button, Input, Select, Combobox, DatePicker, Checkbox, Modal, ConfirmDialog, Table, PageHeader, etc.), que envuelven a shadcn con la paleta GenomIT. Las variables de shadcn (`--primary`, `--border`, `--ring`…) salen de `tokens.css` en `src/styles/shadcn-theme.css`, así que los temas claro, oscuro y de contraste alto siguen funcionando. Tipografías: IBM Plex Sans / IBM Plex Mono. Plan: `sistema/app/plans/features/frontend/plan-ui-shadcn-ux.md`.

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
4. **Tokens obligatorios:** Colores con tokens (`bg-primary`, `text-muted-foreground` o `bg-[var(--color-…)]`) — nada de hex crudos en componentes
5. **Primitivos del sistema:** Reutilizar `src/components/ui/` — si falta algo, agregarlo con la CLI de shadcn (`npx shadcn@latest add …`) y envolverlo ahí, no escribir controles a mano
6. **Consistencia visual:** Una sola forma de hacer cada cosa (un Input, un Button, un Select, un diálogo de confirmación)
7. **Sin controles nativos:** Prohibidos en las páginas `<select>`, `<input type="date|time|checkbox|radio">`, `window.confirm/alert`, modales armados a mano y tablas `<table>` sueltas. Se usan `Select`, `DatePicker`, `Checkbox`, `RadioGroup`, `useConfirmar`, `Modal`/`Sheet` y `Table`
8. **Sin restos de maqueta:** Ninguna pantalla muestra IDs internos (P-xx, D-xx, ESC-xx, CT, zonas del Análisis), notas de diseño ni datos de ejemplo (`app/AGENTS.md` v1.19)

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

### 2.3 bis Validación de texto libre (instrucción del usuario del 2026-12-05)
- Todo campo de escritura libre se valida en el cliente con `src/lib/validaciones.ts`: `validarEmail`, `validarNombre`, `validarTelefono`, `validarDni`, `validarMatricula`, `validarLogin`, `validarTexto`, `validarEntero`. El backend repite sus reglas.
- Además se restringe el tecleo con los filtros del mismo módulo (`soloDigitos`, `soloTelefono`, `soloNombre`, `sinEspacios`) y `maxLength` con los largos de los modelos (`LARGO`).
- El error se muestra junto al campo al salir de él (si tiene algo escrito) y al enviar; el resumen arriba del formulario, solo después de intentar guardar.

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
| PageHeader | `PageHeader.tsx` | **Encabezado de toda página**: migas, `h1`, descripción, «Volver» en detalles y acciones |
| SectionHeader | `SectionHeader.tsx` | Título + subtitle + actions + tag de una sección |
| Select | `Select.tsx` | Desplegable de shadcn (Radix). Acepta `onValueChange` y el `onChange` con firma nativa |
| Combobox | `Combobox.tsx` | Elegir de listas largas con búsqueda (pacientes, médicos, genes); `onBuscar` para buscar en el servidor |
| DatePicker | `DatePicker.tsx` | Calendario en español con `min`, `max`, `deshabilitar` y `seleccionAnio` (fechas lejanas) |
| Checkbox / RadioGroup | `Checkbox.tsx`, `RadioGroup.tsx` | Casillas y opciones con etiqueta clickeable |
| ConfirmDialog | `ConfirmDialog.tsx` | `useConfirmar()`: confirmar acciones irreversibles con título, consecuencia y verbo |
| Toasts | `lib/toast.ts` | `avisarExito`/`avisarError`: confirmar que una acción terminó (Toaster en el Shell) |
| DatoLectura | `DatoLectura.tsx` | Datos de solo lectura como texto, no como inputs deshabilitados |
| Tabs / Sheet / Tooltip | `shadcn/*` vía `index.ts` | Pestañas, panel lateral de detalle y ayudas breves |
| Table | `Table.tsx` | Listados; con `onRowClick` las filas se operan con teclado y `selectedKey` marca la elegida |
| StatePill | `StatePill.tsx` | Estados de entidades |
| Field | `Field.tsx` | Etiqueta + control + ayuda + error con `aria-describedby`; base de Input, Textarea y Select |
| Textarea | `Input.tsx` | Texto largo con la misma API que Input |
| Switch | `Switch.tsx` | Interruptor `role="switch"` con etiqueta y descripción |
| SegmentedControl | `SegmentedControl.tsx` | Opciones excluyentes (`radiogroup`, flechas del teclado) |
| DropdownMenu | `DropdownMenu.tsx` | Menú accesible (Esc, clic afuera, flechas); se cierra al activar un `menuitem` |
| Modal | `Modal.tsx` | Diálogo de shadcn (Radix): foco atrapado, Esc, `description` opcional |
| Skeleton / EmptyState | `Estados.tsx` | Carga con la forma del contenido y estado vacío |

### 2.5 bis Formatos y navegación (2026-12-04)
- **Formatos únicos** en `src/lib/formato.ts` (Intl es-AR): `fecha`, `fechaLarga`, `fechaHora`, `hora`, `codigoEstudio` (`EST-0042`), `codigoMuestra`, `codigoLote`, `moneda`. No formatear fechas ni códigos a mano.
- **Inicio por rol:** `src/routes/inicio.ts` (`inicioDe(user)`) es la única fuente. El logo del Header lleva al inicio; la pantalla de inicio del rol encabeza el menú con la marca «Inicio»; `/` redirige al inicio y las rutas inexistentes muestran una 404 con «Volver al inicio».
- **Detalle:** toda vista de detalle tiene migas y «Volver» en el `PageHeader`.
- **Cambios sin guardar:** `hooks/useAvisoCambiosSinGuardar.ts` pide confirmación antes de salir.

### 2.6 Tokens, temas y preferencias (2026-11-24)
- **Colores:** solo tokens `--color-*` de `tokens.css`; nunca hex en los `.tsx`. Los mismos nombres cambian de valor en `:root[data-theme="dark"]` y `[data-contraste="alto"]`, así que un color fijo rompe el tema oscuro. Un documento que debe verse siempre claro (la factura imprimible) usa la clase `tema-claro`.
- **Texto:** escala en `rem` (`--text-2xs` a `--text-3xl`); la preferencia de tamaño escala `html`. No usar `px` en `fontSize`.
- **Movimiento:** una curva (`--ease`) y tres duraciones (`--dur-fast`, `--dur-menu`, `--dur-enter`), que valen 0 con movimiento reducido. Solo se animan color, fondo, borde, opacidad y transform.
- **Preferencias:** `hooks/usePreferencias.tsx` (tema claro/oscuro/sistema, tamaño de texto, contraste alto, reducir animaciones, densidad). Se guardan en `localStorage` del dispositivo y se aplican como `data-*` en `<html>`; `index.html` las aplica antes del primer render.
- **Rótulos:** minúscula de oración, sin `uppercase` ni tracking. Códigos (`EST-`, `SS-`, `M-`) con la clase `.codigo` en IBM Plex Mono.
- **Mi perfil:** `/mi-perfil`, accesible desde el menú de usuario del Header para todos los roles.

---

### 2.6 bis Gráficos y tableros (D-33, instrucción del usuario del 2026-12-05)
- Todo gráfico, tarjeta o componente de métricas usa shadcn/ui: `Card`, `Badge`, `Button`, `Tooltip`, `Tabs` y los **charts de shadcn** (`components/ui/shadcn/chart.tsx`: `ChartContainer`, `ChartTooltip`, `ChartLegend` sobre Recharts). No se usan otras librerías de gráficos (Chart.js, etc.).
- Tipo de gráfico: lo temporal en línea de tiempo; distribuciones con hasta 5 categorías en dona o torta (elegible por el Director/a); con más de 5, en treemap. Lo decide el backend (`tipo`); la UI no lo cambia por su cuenta.
- Colores solo de `--chart-1..6` (`styles/shadcn-theme.css`, con variantes para los temas oscuro y de contraste alto). Nada de hex sueltos.
- Cada gráfico lleva una tabla equivalente oculta para lectores de pantalla y, si hay datos, la descarga en CSV. Con «reducir movimiento» no se anima.
- Valores protegidos (`null` del backend), estimaciones y métricas no medibles se rotulan con un `Badge` y una nota; nunca se muestran como cero.
- Los componentes reutilizables están en `components/metricas/` (`TarjetaIndicador`, `TarjetaGrafico`, `GraficoMetrica`).

## 2.7 Usabilidad: Nielsen y Mandel (obligatorio, instrucción del usuario del 2026-12-04)

| Principio | Cómo se aplica en el sistema |
|---|---|
| N1 · Visibilidad del estado | Skeleton al cargar, `isLoading` en botones, toast al terminar, estado del estudio visible |
| N2 · Lenguaje del usuario | Sin IDs internos ni jerga técnica (CDSS, ACTG, SCTID solo donde el rol lo necesita); nombres de personas, no números |
| N3 · Control y libertad | «Cancelar», «Volver», logo al inicio, Esc cierra diálogos, aviso de cambios sin guardar |
| N4 · Consistencia | Un primitivo por control, `PageHeader` en todas las páginas, formatos de `lib/formato.ts`, voseo |
| N5 · Prevención de errores | `useConfirmar` en acciones irreversibles; DatePicker con límites; validación por campo |
| N6 · Reconocer antes que recordar | Combobox con nombres y DNI; migas; contexto del estudio en los títulos |
| N7 · Flexibilidad | Enter envía los formularios, filtros que se aplican solos, filas clickeables |
| N8 · Minimalismo | Sin botones muertos ni tarjetas «no disponible»; pantallas densas en pestañas |
| N9 · Errores comprensibles | Mensaje con causa y qué hacer, junto al campo; `services/api.ts` nunca muestra «Error 500» crudo |
| N10 · Ayuda | `helperText` breve en campos con reglas (franjas horarias, 2 ml, contraseña) |
| Mandel 1 · Control del usuario | Acciones reversibles o confirmadas; navegación libre; nada se dispara sin intención |
| Mandel 2 · Menos memoria | Nombres en lugar de IDs, datos relacionados en la misma vista, enlaces de aviso a estudio |
| Mandel 3 · Consistencia | Mismos patrones de encabezado, tabla, diálogo y aviso en los seis roles |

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
- [ ] **Sin nativos:** ¿Ningún `<select>`, `type="date|time|checkbox"`, `window.confirm` ni modal a mano en la página?
- [ ] **Encabezado:** ¿`PageHeader` con migas y «Volver» si es detalle?
- [ ] **Irreversibles:** ¿Confirmación con `useConfirmar` y toast al terminar?
- [ ] **Nielsen/Mandel:** ¿Pasa la tabla de §2.7?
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
| `src/styles/global.css` | Importa el tema de shadcn y `tokens.css` (capa `legacy`) + autofill fix |
| `src/styles/shadcn-theme.css` | Tailwind v4 (theme y utilities, sin preflight), variables de shadcn derivadas de los tokens, tabla apilable en móvil |
| `components.json` | Configuración de la CLI de shadcn (alias `@/components/ui/shadcn`) |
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

**Nota:** Esta skill **sustituye** el uso directo de `frontend-design`, `ui-styling`, `ui-ux-pro-max` y `web-design-guidelines` para el proyecto Exoma. Desde el 2026-12-04 el proyecto usa shadcn/ui (Radix) sobre Tailwind v4 con los tokens de GenomIT: los ejemplos de esas skills se aplican a través de los primitivos de `src/components/ui/`, no copiando clases ni colores genéricos.