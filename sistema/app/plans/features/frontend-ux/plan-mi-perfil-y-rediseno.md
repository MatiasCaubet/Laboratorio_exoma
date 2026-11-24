# Plan — Feature «Mi perfil», preferencias y rediseño sobrio del frontend

**Fase:** 04 (frontend). No toca `sistema/app/`.

**Objetivo:** pedido del usuario del 2026-11-24.
- Una sección «Mi perfil» junto a «Cerrar sesión», con cambio de contraseña, modo oscuro, tamaño de texto y otras personalizaciones coherentes con el sistema.
- Mejorar el frontend en general con la skill `unslop`, componentes de formularios al estilo shadcn y una animación mínima en el login, sobria y profesional, con algo de personalidad.

**Decisiones del usuario (2026-11-24):**
- Componentes al estilo shadcn **sin Tailwind ni dependencias nuevas**: se mejoran los propios de `src/components/ui/` sobre `tokens.css`. La regla de `exoma-ux-ui` (sin Tailwind, shadcn ni Radix) sigue vigente.
- Alcance: sistema base **y todas las pantallas**, incluidas las de las fases 06, 07, 08 y 12, que son de otros colegas.
- Preferencias guardadas en el navegador (`localStorage`), sin backend ni migraciones.

**Análisis:** no cambia reglas de dominio ni contratos de la API. Los rótulos de estados (N-01) y las etiquetas P-xx se conservan tal cual. No requiere `analista-requerimientos`.

**Skills aplicadas:** `unslop:unslop` (dirección y pasadas), `exoma-ux-ui` (stack y reglas del proyecto), `react-feature-ui`.

**Estado:** aprobado el 2026-11-24 por `revisor-calidad` (iteración 2). En la iteración 1 se corrigieron: textos del login (sin rol ni procedimiento de recuperación inventados; campo «Usuario»), un nombre por destino («Mi perfil», «Mis datos de contacto», «Mis datos»), asterisco duplicado en RegistroMedico, foco visible del menú y bordes de controles a 3:1 o más en ambos temas.

## Dirección (unslop)
- **Producto:** sistema central de un laboratorio de exoma clínico, desde el alta del estudio hasta el informe individual.
- **Carácter:** exacto, sereno, clínico con algo de calidez.
- **Mundo:** laboratorio de genética: secuencias, rótulos de tubos, papel de informe.
- **Momentos:** el login, con secuencias A·C·G·T que suben muy lento (una variante marcada por columna) y una doble hélice que se traza una vez; el circuito del Estudio.
- **Firma:** códigos `EST-`, `SS-`, `M-` en IBM Plex Mono como rótulos de muestra (`.codigo`).

## Checklist de pasos
- [x] `tokens.css`:
  - tema oscuro (`[data-theme="dark"]`) y contraste alto;
  - escala de texto en `rem`, densidad, curva y duraciones de movimiento (0 con movimiento reducido);
  - rótulos sin mayúsculas ni tracking, foco visible y radios anidados.
- [x] `index.html`: idioma `es`, título, carga de fuentes y aplicación de preferencias antes del primer render.
- [x] `hooks/usePreferencias.tsx`: tema (claro, oscuro, sistema), tamaño de texto, contraste alto, reducir animaciones y densidad.
- [x] Componentes:
  - nuevos: `Field`, `Textarea`, `Switch`, `SegmentedControl`, `DropdownMenu`, `Skeleton` y `EmptyState`;
  - reescritos: Button (variantes ghost, destructive y link), Input, Select y Modal (los dos últimos usaban clases de Tailwind sin Tailwind instalado), PasswordInput, Table (filas operables con teclado), Alert y SectionHeader.
- [x] Header con menú de usuario: Mi perfil y preferencias, Cambiar contraseña, Mis datos de contacto (Paciente), Mis avisos y Cerrar sesión. Página `/mi-perfil`.
- [x] Login con panel dividido y motivo de secuencia; se apaga con movimiento reducido y en móvil.
- [x] Pasada por las pantallas:
  - 512 colores y tamaños fijos pasados a tokens en 28 archivos, y el CSS module de Presupuesto pasado a tokens;
  - los «Cargando…» reemplazados por `Skeleton`;
  - un emoji reemplazado por un ícono de línea.
- [x] Correcciones encontradas en la pasada:
  - El aviso «Pago registrado» de Presupuesto estaba fuera del `return` y nunca se mostraba.
  - El tipo `Usuario` no coincidía con `UsuarioOut` (`username` en vez de `login`), así que el usuario salía vacío.
  - `TransportistaLayout` duplicaba el Header y la navegación inferior.
  - La clase `.stop` (paradas) no estaba definida.
  - El modal de Presupuestos y Cupones usaba clases sin CSS.
  - Con dos ítems que comparten ruta y difieren en `?tab=`, el menú los marcaba activos a la vez.
  - Lint: 0 errores y 0 advertencias (antes 12 y 12, en Presupuesto, AltaEstudio y Catálogo).
- [x] `revisor-calidad` en APROBADO (iteración 2).

## Archivos que toca
- `sistema/frontend/index.html`, `src/styles/tokens.css`, `src/main.tsx`
- `src/components/ui/*`, `src/layout/{Header,Sidebar,Shell}.tsx`, `src/hooks/usePreferencias.tsx`
- `src/pages/{Login,MiPerfil}.tsx` y las demás pantallas (tokens, Skeleton)
- `src/types/index.ts` (Usuario), `src/routes/routes.tsx`
- `.claude/skills/exoma-ux-ui/SKILL.md` (§2.5 y §2.6, §3.1)

## Cómo se verifica
- `npm run lint` (0 problemas), `npx tsc -b --noEmit` y `npm run build`. `npm run typecheck` (`tsc --noEmit` en la raíz) no revisa los archivos de la app; conviene que el equipo lo cambie a `tsc -b --noEmit`.
- En Chrome con el sistema local (puerto 5175):
  - login, tema claro y oscuro, texto «Muy grande»;
  - menú de usuario con teclado (flechas, Fin, Esc devuelve el foco);
  - pantallas de los seis roles.
- Revisión: `revisor-calidad` contra el prototipo, los rótulos N-01 y las etiquetas P-xx.

## Notas
- Siguen unos 500 `style={{}}` inline en las pantallas. Se tokenizaron sus colores y tamaños, pero no se reescribieron a clases: es trabajo pendiente pantalla por pantalla, mejor con cada responsable para evitar conflictos.
- Avisar a los responsables de las fases 06, 07, 08 y 12 antes de mergear, porque se tocaron sus pantallas.

## Cierre de seguimiento
- [x] WBS: nota en t-3-1-7 «Identidad visual y diseño responsive».
- [ ] Avisar a los responsables de las fases 06, 07, 08 y 12; y al de Presupuesto: `pagosPrevios` sin setter deja silenciosa la alerta D-16.
