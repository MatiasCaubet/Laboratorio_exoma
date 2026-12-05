# Plan — Feature Mejora general del frontend: shadcn/ui, navegación al inicio y UX

**Fase:** transversal (frontend de todas las fases)

**Objetivo:** pedido del usuario del 2026-12-04:
1. Componentes de shadcn/ui más estéticos en todas las pantallas, sin controles genéricos.
2. Barra superior más grande.
3. Volver al inicio desde cualquier pantalla con el logo, o con una opción sobria y visible.
4. Análisis y ajustes de UX en todas las pantallas.
5. Cumplir las reglas de oro de Theo Mandel y las heurísticas de Jakob Nielsen.

**Análisis:**
- Auditoría de las 31 pantallas (solo lectura). Encontró:
  - 12 `<select>`, 6 campos de fecha u hora, 9 casillas, 3 `window.confirm` y 6 modales armados a mano.
  - Unos 470 estilos inline.
  - Sin toasts, sin confirmación, sin migas y sin ruta `/` ni 404.
  - Bugs con impacto de UX: la decisión de obra social registraba el resultado anterior; aparecía «Dr. Ejemplo» fijo; había un botón «Filtrar» que no hacía nada; el campo DNI de Alta de estudio no hacía nada.
- Decisiones del usuario: shadcn real (Tailwind v4 + CLI) con los colores de GenomIT (D-29); el inicio de cada rol es su pantalla principal actual.
- Sin cambios de dominio ni de backend: no hace falta consultar a `analista-requerimientos` por reglas nuevas. Los textos de dominio conservan las etiquetas N-01 y D-15 («Estudios de mis pacientes»).

**Skills aplicadas:** `.claude/skills/exoma-ux-ui/` (actualizada a shadcn/Tailwind, con Nielsen y Mandel en §2.7), `.claude/skills/react-feature-ui/`.

**Estado:** aprobado (revisor-calidad APROBADO en la iteración 3, 2026-12-05).

## Checklist de pasos
- [x] Etapa 0:
  - Tailwind v4 (`@tailwindcss/vite`, sin preflight) y CLI de shadcn (`components.json`).
  - Componentes en `src/components/ui/shadcn/`.
  - Tema en `styles/shadcn-theme.css`, derivado de `tokens.css` (capa `legacy`).
  - Corrección de los errores de tipos del login con 2FA que rompían el build.
- [x] Etapa 1, primitivos de `components/ui/` sobre shadcn con la misma API:
  - Reescritos: Button, Input, Textarea, PasswordInput, Field, Label, Select (Radix), Switch, SegmentedControl, Modal (Dialog), DropdownMenu, Tag, StatePill, Chip, Table (apilable en móvil), Paginador, Skeleton, EmptyState, Alert y SelectChips (Command + Popover).
  - Nuevos: Combobox, DatePicker, Checkbox, RadioGroup, ConfirmDialog/`useConfirmar`, PageHeader, DatoLectura y Toaster.
  - Helpers: `lib/formato.ts`, `lib/estados.ts`, `lib/toast.ts`, `lib/personas.ts`, `hooks/useDebounce.ts` y `hooks/useAvisoCambiosSinGuardar.ts`.
- [x] Etapa 2, layout y navegación:
  - Header de 72 px con el logo como enlace al inicio.
  - Inicio por rol en `routes/inicio.ts`: lo usan guards, 2FA y cambio de contraseña.
  - Menú con íconos y la marca «Inicio»; Sheet en móvil.
  - `/` lleva al inicio; ruta `*` con 404 y `errorElement`.
  - BottomNav del Transportista solo en celular, con Avisos.
  - Cambio de contraseña voluntario dentro del Shell, con «Cancelar».
- [x] Etapa 3, pantallas por rol:
  - **Médico:** MisEstudios, DetalleEstudio, AltaEstudio, AltaPaciente, InformacionFamiliar y Cupones.
  - **Paciente:** Presupuesto, Turno, Historial y Perfil.
  - **Administrativo:** Bandeja, Presupuestos, Muestras y Envíos.
  - **Transportista:** Recorrido, Parada, Historial y Perfil.
  - **Bioinformático:** Bandeja, Variantes e Informados.
  - **Gerente:** Catálogo y Cupones.
  - **Comunes:** Avisos, Verificar2FA, RegistroMedico, CambiarContrasena, MiPerfil y Chatbot.
- [x] Etapa 4:
  - Mensajes de error legibles en `services/api.ts`: el 422 nombra los campos y cada código HTTP tiene un mensaje.
  - Voseo, verbos de acción en los botones y formatos únicos.
- [x] Documentación: skill `exoma-ux-ui`, `app/AGENTS.md` v1.20 (criterio técnico), este plan.
- [x] Correcciones de la iteración 1 de `revisor-calidad`.
- [x] `revisor-calidad` APROBADO (iteración 3).

## Archivos que toca
- `sistema/frontend/`: `package.json`, `vite.config.ts`, `tsconfig.json`, `components.json`, `eslint.config.js`, `src/styles/*`, `src/components/ui/**`, `src/lib/*`, `src/hooks/*`, `src/layout/*`, `src/routes/*`, `src/pages/**`, `src/components/{cupones,familia,estudios,sintomas,chatbot}/*` y `src/services/{api,estudios,pacientes}.ts`.
- `.claude/skills/exoma-ux-ui/SKILL.md`, `sistema/app/AGENTS.md`, `sistema/historial/app_AGENTS_v1.19_2026-12-04.md`.

## Cómo se verifica
- `npm run lint`, `npx tsc -b` y `npm run build` sin errores.
- `rg` sobre `src/pages`, `src/components` (sin `ui/`) y `src/layout`: sin `<select`, `type="date|time|checkbox"`, `window.confirm`, `.modal-overlay` ni colores hex. La única excepción es el fondo blanco fijo del SVG del familiograma, comentado en el código.
- Suite del backend sin cambios (no se tocó `sistema/app` salvo la documentación).
- Recorrido en Chrome:
  - login;
  - Médico: listado, alta de estudio con combobox, alta de paciente con calendario y selector de año;
  - header de 72 px con el logo como enlace al inicio.

## Notas
- **Pendientes de UX que necesitan backend** (no se inventaron datos):
  - DetalleEstudio no recibe los genes adicionales por nombre (llegan ids) ni el nombre de otro médico solicitante.
  - Actualización D-32: la búsqueda incluye Pacientes con `id_medico_alta=actor` o Estudios solicitados, incluidos propios sin Estudio. Alta Estudio ofrece búsquedas independientes por nombre/apellido/nombre completo y DNI; el alta pasa el Paciente preseleccionado. P-43 sigue abierto solo para el alcance general.
  - Login: no hay un flujo de recuperación de contraseña definido; no se agregó un enlace para no inventarlo.
- **Más pendientes de backend o de decisión** (registrados en la iteración 2 de la revisión):
  - El listado administrativo de estudios (`GET /api/estudios/administrativo`) cuenta solo los genes obligatorios y no trae los adicionales ni el total. Por eso el precálculo de ESC-57 en Presupuestos queda incompleto hasta que el backend exponga ese dato. La pantalla lo aclara y el valor se puede editar.
  - Al emitir el presupuesto, el Administrativo puede cambiar «Incluye hallazgos secundarios», y el backend sobrescribe la solicitud del Médico (S02 I6, ESC-06, D-13). Es un comportamiento anterior a este cambio; hay que consultarlo con el equipo.
  - Falta consultar a `analista-requerimientos` los textos de la línea de tiempo del Paciente (`components/estudios/LineaDeTiempoEstudio.tsx`). Mientras tanto, el estado N-01 completo se muestra al lado.
  - El lugar de retiro de FedEx viene precargado con «Laboratorio central, La Plata», igual que antes de este cambio, y se puede editar.
- **Coordinación:** las fases 06, 07, 08 y 12 son de otros compañeros. Este cambio toca sus pantallas; conviene avisar al equipo antes del merge.

## Correcciones de la revisión (revisor-calidad, iteración 1: NO APROBADO)
- Presupuestos: la columna y el diálogo dicen «Genes obligatorios»; el valor inicial de genes adicionales se aclara como calculado con los obligatorios (el listado no trae los adicionales; ESC-57).
- Muestras: etiqueta N-01 completa «En viaje a la Facility de secuenciación».
- Envíos: el retiro de FedEx admite el día de hoy y cualquier hora futura entre las 9:00 y las 18:00 (V14, ESC-21, D-24), sin intervalos inventados.
- Alta de estudio: texto de hallazgos secundarios trazable a LEL O23 y D-13.
- Detalle de estudio: «agregados por vos» solo si el estudio es del médico que lo mira.
- Skill `exoma-ux-ui`: se quitó la nota que decía que shadcn y Tailwind no estaban en el proyecto.
- Observaciones atendidas: pantallas «Cargando sesión» y «Sin permiso» con primitivos; código de estudio `EST-0042` en la factura; `app/AGENTS.md` sin «TypeScript pendiente» y con los tres ajustes manuales a componentes de shadcn registrados.

## Validación de texto libre (pedido del usuario del 2026-12-05)
- `src/lib/validaciones.ts`: reglas de email, nombre, teléfono, DNI, matrícula, usuario, texto y enteros, y filtros de tecleo; largos alineados con `usuarios/models.py`. Verificado con 21 casos.
- Aplicado en: alta de paciente, mis datos de contacto del paciente, registro de médico, familiares de la información familiar, login, pago con tarjeta, retiro de FedEx, presupuesto (genes adicionales) y buscadores (estudios, informados, pagos, síntomas).

## Cierre de seguimiento
- [x] Documentación actualizada (skill, AGENTS v1.20, este plan).
- [x] WBS compartido sincronizado: notas en los ocho nodos «Frontend: pantallas del módulo» (2026-12-05).
