# Plan — Fase 4: Frontend (WBS t-3-1-5, t-3-1-7, t-3-1-8)

**Objetivo:** inicializar el proyecto React + Vite (+ TypeScript si se confirma) en `sistema/frontend/`, implementar el shell global con tokens de diseño, menús por rol (fuente: prototipo .dc.html), layout móvil responsive de la Transportista y pantalla de login, consumiendo la API del backend bajo `/api/` mediante proxy de Vite. La fase entrega la infraestructura de la SPA y **22 pantallas base navegables**: 19 páginas de menú (20 ítems de menú, pero «Mis estudios en análisis» del Bioinformático es tab dentro de Bandeja, no página aparte) + Login + 2 detalle (Transportista Parada, Bioinformático Variantes), sin lógica de negocio, listas para que las features posteriores conecten endpoints reales.

**Análisis:** la documentación de nivel 0 (LEL v3.2, Escenarios v1.1, ACLARACIONES PO-20261021, DECISIONES D-10 a D-25, CONTEXTO_DOMINIO) y el prototipo en `sistema/Documentación de requerimientos/Prototipo/` (archivos .dc.html y canvas.json) definen seis actores con menús y 20 pantallas de menú. Fase 1 y 2 están implementadas y testeadas: existen endpoints `/api/usuarios/login`, `/api/usuarios/logout`, `/api/usuarios/me`, `/api/usuarios/cambiar-contrasena`, `/api/usuarios/csrf-token` (`sistema/app/usuarios/controller.py:13-48`), autenticación por sesión Django + CSRF, y modelos de dominio. Fase 3 (integraciones) está pendiente: proveerá stubs y el proxy `/api/sintomas` para SNOMED. El uso de TypeScript está **pendiente de confirmación del equipo** (app/AGENTS.md § Criterios técnicos derivados). Reglas de la actualización 2026-11-15: contratos técnicos subordinados al dominio; Vouchers no incluido; no copiar credenciales ni activar flujos incompatibles.

**Estado:** completado

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` para confirmar alcance de pantallas base, matriz de menús por rol, estados de navegación y dependencias de endpoints stub vs. reales
- [x] Inicializar `sistema/frontend/` con `npm create vite@latest` (React, TypeScript **confirmado**), ESLint, Prettier, `.gitignore` (excluir `node_modules/`, `dist/`, `.env*`), `package.json` con scripts `dev`, `build`, `preview`, `lint`, `typecheck`
- [x] Configurar `vite.config.ts`: proxy `/api` → `http://localhost:8000`, `@` alias a `src/`, variables de entorno (`VITE_API_BASE=/api`)
- [x] Crear `src/styles/tokens.css` con los tokens del prototipo:
  - Colores: `#12313A` (header), `#0F5F63` (primary), `#F4F6F5` (bg), `#1B2430` (text), `#D9DEDC` (border), `#9FD6D2` (logo stroke), `#C9DEDC` (muted), `#DCEBEA` (state pill bg), `#0A4245` (state pill text), `#ECEFEE` (divider), `#F7F9F8` (table header), `#EAF0FB` (info bg), `#FFF4CC` (warn bg), `#FCEEE2` (danger bg), `#7A3306` (warn/danger text)
  - Fuentes: `IBM Plex Sans` (400, 500, 600, 700) y `IBM Plex Mono` (400, 500, 600) vía `@import` de Google Fonts
  - Utilidades: `.card`, `.sec`, `.btn`, `.btnp`, `.in`, `.lbl`, `.nav`, `.on`, `.st`, `.tag` (y variantes `.api`, `.bd`, `.out`, `.src`, `.pend`), `.chip`, `.fl`, `.row`, tablas
- [x] Implementar **shell global** (`src/layout/Shell.tsx` + `Header.tsx` + `Sidebar.tsx`):
  - Header fijo: fondo `#12313A`, logo ADN (SVG del prototipo), título «Laboratorio Central · Exoma Clínico», subtítulo «Rol: {rol}», nombre de usuario, **sin** badge «MAQUETA», **sin** aside «Flujo de datos»
  - Sidebar responsive (desktop: fijo 260px; mobile: drawer/off-canvas bajo hamburguesa) con enlaces `.nav` y estado `.on`
  - Outlet principal con `max-width: 1440px`, padding 24px, gap 20px
- [x] Implementar **menús por rol** (fuente: `Main.dc.html` § Actores y pantallas + cada pantalla .dc.html `nav`):
  - Médico (4): Alta de paciente (`Medico_AltaPaciente.dc.html:46`), Alta de estudio (`Medico_AltaEstudio.dc.html:48`), Estudios de mis pacientes (`Medico_MisEstudios.dc.html:50`), Cupones (`Medico_Cupones.dc.html:51`)
  - Paciente/Tutor (4): Presupuesto y pago (`Paciente_Presupuesto.dc.html:46`), Turno de extracción (`Paciente_Turno.dc.html:47`), Historial e informe (`Paciente_Historial.dc.html:48`), Mi perfil (`Paciente_Perfil.dc.html:50` + `canvas.json:131-137`)
  - Administrativo (4): Bandeja de actividades pendientes (`Admin_Bandeja.dc.html:50` — pantalla inicial/home), Presupuestos y obras sociales (`Admin_Presupuestos.dc.html:51`), Muestras y sample sets (`Admin_Muestras.dc.html:52`), Ministerio, FedEx y Facility de secuenciación (`Admin_Envios.dc.html:50` — **una sola pantalla**, `Admin_Envios.dc.html` + `canvas.json:5-12`)
  - Transportista (3): Recorrido (`Transportista_Ruta.dc.html:55`), Historial (`Transportista_Ruta.dc.html:56`), Perfil (`Transportista_Ruta.dc.html:57`) — bottom nav bar fijo
  - Bioinformático (3): Estudios disponibles (`Bio_Bandeja.dc.html:48`), Mis estudios en análisis (`Bio_Bandeja.dc.html:49`), Informados (`Bio_Bandeja.dc.html:50`)
  - Gerente médico (2): Patologías y síntomas (`Gerente_Catalogo.dc.html:51`), Cupones (`Gerente_Cupones.dc.html:52`)
  - Ruta por defecto tras login → home del rol correspondiente (Admin → Bandeja)
- [x] Implementar **layout móvil responsive Transportista** (`src/pages/transportista/TransportistaLayout.tsx`):
  - Viewport mobile-first (CSS media queries, NO contenedor fijo 390×844 con `overflow: hidden`; ese marco es de la maqueta)
  - Header oscuro con título «Recorrido de hoy» y subtítulo «Transportista · [Provincia] · [dd/mm/aaaa]»
  - Área de contenido con scroll vertical
  - Bottom nav fijo: tres botones «Recorrido», «Historial», «Perfil» (flex: 1, min-height 56px, centered)
- [x] Implementar **pantalla de Login** (`src/pages/Login.tsx`):
  - No existe en el prototipo; se diseña con el mismo estilo `.card`, centrada vertical/horizontal, fondo `#F4F6F5`
  - Campos: email/usuario, contraseña, botón «Ingresar» (`.btnp`)
  - **Sin** enlace «Cambiar contraseña» (el endpoint `POST /api/usuarios/cambiar-contrasena` exige sesión iniciada: `router` con `auth=django_auth` en `controller.py:10` y endpoint sin `auth=None` en `controller.py:35`; usa `request.auth` en línea 38)
  - Manejo de errores 401/403/500 y CSRF (cookie `csrftoken` vía proxy `/api/usuarios/csrf-token`, `controller.py:45-48`)
  - Redirección post-login según rol (ver menús arriba) usando `GET /api/usuarios/me` (Fase 1, `controller.py:30-32`)
- [x] Configurar **react-router v6** con rutas protegidas por rol (`src/routes/`):
  - Rutas públicas: `/login`
  - Rutas privadas con wrapper `RequireAuth` + `RequireRol([...])` usando helper de autenticación (llama `GET /api/usuarios/me` en montaje)
  - Rutas por rol coherentes con menús (ej. `/medico/pacientes/alta`, `/medico/estudios/alta`, `/medico/estudios`, `/medico/cupones`, `/paciente/presupuesto`, `/paciente/turno`, `/paciente/historial`, `/paciente/perfil`, `/admin/bandeja`, `/admin/presupuestos`, `/admin/muestras`, `/admin/envios`, `/transportista/recorrido`, `/transportista/historial`, `/transportista/perfil`, `/bioinformatico/bandeja`, `/bioinformatico/informados`, `/gerente/catalogo`, `/gerente/cupones`; «Mis estudios en análisis» se accede como tab dentro de `/bioinformatico/bandeja`, sin ruta propia)
- [x] Crear **cliente HTTP base** (`src/services/api.ts`):
  - `fetch` wrapper con `credentials: 'include'` (cookies de sesión), headers `Content-Type: application/json`, `X-CSRFToken` leído de cookie `csrftoken`
  - Helpers tipados para `GET`, `POST`, `PATCH`, `DELETE`
  - Manejo centralizado de 401 → redirect a `/login`, 403 → pantalla «Sin permiso»
- [x] Pantallas **base navegables** (esqueletos con layout, títulos, tarjetas vacías, tablas vacías, botones deshabilitados, sin lógica de negocio):
  - **22 pantallas totales**: 19 páginas de menú (20 ítems de menú − 1 tab interno «Mis estudios en análisis») + Login + 2 detalle (`Transportista Parada`, `Bioinformático Variantes`)
  - Cada pantalla incluye header de sección (`.sec`), `.card` principal, aside «Flujo de datos» **omitido** (era documentación de la maqueta)
  - Placeholders `[EST-0001]`, `[Nombre]`, etc. como en el prototipo
- [x] **En «Mi perfil» de Paciente y Transportista, incluir la acción «Cambiar contraseña»** (botón/enlace que llama `POST /api/usuarios/cambiar-contrasena` con sesión activa)
- [x] **Accesibilidad y responsive**: landmarks (`<header>`, `<nav>`, `<main>`, `<aside>`), `aria-label` en navs, focus visible, contraste AA, mobile-first en breakpoints (≤768px: sidebar drawer; Transportista: layout móvil con bottom nav)
- [x] **Documentación en `sistema/frontend/README.md`**: scripts, variables de entorno, proxy, estructura de carpetas, cómo correr (`npm run dev`), convención de ramas y commits
- [x] Verificación: `revisor-calidad` con criterios de la fase (build OK, lint OK, typecheck OK si TS, navegación manual completa sin errores de consola, menús correctos por rol, login funcional contra backend real Fases 1-2, Transportista layout móvil responsive renderizado en viewport móvil)

## Archivos que toca
- `sistema/frontend/` (carpeta completa nueva)
  - `package.json`, `package-lock.json` / `pnpm-lock.yaml` / `yarn.lock`
  - `vite.config.ts`, `tsconfig.json` / `jsconfig.json`, `eslint.config.js`, `.prettierrc`, `.gitignore`, `.env.example`
  - `index.html`
  - `src/main.tsx`, `src/App.tsx`, `src/vite-env.d.ts`
  - `src/styles/tokens.css`, `src/styles/global.css`
  - `src/layout/Shell.tsx`, `src/layout/Header.tsx`, `src/layout/Sidebar.tsx`, `src/layout/BottomNavTransportista.tsx`
  - `src/routes/routes.tsx`, `src/routes/guards.tsx`
  - `src/services/api.ts`, `src/services/auth.ts`
  - `src/pages/Login.tsx`
  - **Médico (4):** `src/pages/medico/{AltaPaciente,AltaEstudio,MisEstudios,Cupones}.tsx`
  - **Paciente (4):** `src/pages/paciente/{Presupuesto,Turno,Historial,Perfil}.tsx`
  - **Administrativo (4):** `src/pages/admin/{Bandeja,Presupuestos,Muestras,Envios}.tsx` (`Envios` = Ministerio+FedEx+Facility en una pantalla)
  - **Transportista (3 + 1 detalle):** `src/pages/transportista/{Recorrido,Historial,Perfil,Parada}.tsx`, `src/pages/transportista/TransportistaLayout.tsx` (`Parada` = detalle de parada, ruta hija en layout)
  - **Bioinformático (2 + 1 detalle):** `src/pages/bioinformatico/{Bandeja,Informados,Variantes}.tsx` (`Variantes` = registro de variantes e informe, ruta `/bioinformatico/variantes/:estudioId`; «Mis estudios en análisis» es sección/tab dentro de Bandeja, sin archivo propio)
  - **Gerente (2):** `src/pages/gerente/{Catalogo,Cupones}.tsx`
  - `src/components/ui/{Card,Button,Input,Label,Table,Tag,StatePill,Chip,SectionHeader}.tsx`
  - `src/hooks/useAuth.ts`, `src/hooks/useRol.ts`
  - `src/types/*.ts` (tipos compartidos: Usuario, Rol, Estudio, etc. — **pendiente de confirmación si se generan desde backend o se definen manualmente**)
  - `README.md`
- `sistema/app/plans/fases/04-frontend.md` (este plan)

## Cómo se verifica
- **Build y lint:** `npm run build` (sin errores), `npm run lint` (sin warnings bloqueantes), `npm run typecheck` (TypeScript confirmado)
- **Tests:** N/A en esta fase (no hay lógica de negocio). Tests de componentes e integración quedan para features posteriores.
- **Revisión:** `revisor-calidad` (criterio: este plan + verificación manual completa)
  - Navegación manual: login → cada menú por rol → cada pantalla → volver → logout
  - Transportista: abrir en viewport móvil (DevTools device toolbar), verificar bottom nav fijo y scroll del contenido responsive
  - Consola del navegador sin errores de red (proxy `/api` responde), sin warnings de React
  - **Backend real Fases 1-2:** login, sesión, CSRF, `/api/usuarios/me`, `/api/usuarios/cambiar-contrasena` (requiere sesión) funcionando
  - **Fase 3 pendiente:** endpoints que dependan de integraciones (ej. `/api/sintomas` proxy SNOMED) se resuelven con **mocks en `src/services/`**; el cambio al endpoint real queda como paso posterior a la Fase 3
  - Tokens visuales coinciden con prototipo (colores, tipografía, espaciados, `.card`, `.st`, `.btnp`, tablas)
  - **Estado de verificación:** build OK, lint OK, typecheck OK ✓

## Notas
- **TypeScript:** pendiente de confirmación del equipo (app/AGENTS.md). Si no se confirma, usar JavaScript + JSDoc + `jsconfig.json` y omitir `typecheck`.
- **Tipos compartidos (frontend ↔ backend):** pendiente de decisión. Opciones: (a) generar desde OpenAPI del backend, (b) definir manualmente en `src/types/`, (c) usar `zod` schemas compartidos. No se asume ninguna.
- **Autenticación:** usa sesión Django + CSRF (Fase 1, `sistema/app/usuarios/controller.py:13-48`). El helper `requiere_rol` del backend (`services.py:8-11`) no se expone al frontend; el frontend decide qué menú/ruta mostrar según `rol` devuelto por `GET /api/usuarios/me`.
- **Cambiar contraseña:** endpoint `POST /api/usuarios/cambiar-contrasena` requiere sesión iniciada (`controller.py:10,35-38`); por tanto, el enlace **no va en Login** sino en las pantallas «Mi perfil» de Paciente y Transportista (donde hay sesión activa). **Pendiente:** cómo cambian la contraseña Médico, Administrativo, Bioinformático y Gerente, que no tienen «Mi perfil» en el prototipo.
- **Mi perfil Médico:** se buscó en historias de usuario (Escenarios Leite v1.1 — **ningún escenario menciona «Mi perfil» para Médico**; WBS.html línea 730 solo cita «Mi perfil (Prototipo/Paciente_Perfil.dc.html)» para Paciente; PROD/ESPECIFICACION_VIGENTE.md no tiene pantalla de perfil para Médico). En el prototipo aparece como ítem de nav placeholder en las 4 pantallas de Médico (`Medico_AltaPaciente.dc.html:50`, `Medico_AltaEstudio.dc.html:52`, `Medico_Cupones.dc.html:53`, `Medico_MisEstudios.dc.html:53`) pero **no existe `Medico_Perfil.dc.html`** ni en `canvas.json`. Se omite del menú y de las rutas; queda como nota.
- **Dependencias de Fase 3 que el frontend necesita (mocks en `src/services/` hasta que Fase 3 entregue stubs reales):**
  - Proxy `/api/sintomas` (GET) → backend expone SNOMED sin clave (`sistema/app/docs/integraciones.md` §4)
  - Stubs de integraciones: CDSS, Apigen, Familiograma, **Obras Sociales**, Avisos, Chatbot, Recorridos, FedEx, Ministerio, Facility, Bot — el frontend consume endpoints del backend; los stubs responden datos plausibles
  - **Cupones ≠ Vouchers:** el módulo «Cupones» del prototipo (`Gerente_Cupones.dc.html`, `Medico_Cupones.dc.html`, `Paciente_Presupuesto.dc.html`) es dominio del core (D-19: creación conjunta cantidad+porcentaje, asignación médico→paciente, validación vigencia/uso). **Vouchers (módulo 3 de la cátedra) está excluido** (actualización 2026-11-15: «Vouchers no incluido»); no se implementa ni su stub en esta fase.
- **Pendientes P-xx que afectan a la UI de esta fase (una línea c/u, referenciando pantallas reales del plan):**
  - P-01: validación asintomático familiar → afecta **Médico AltaPaciente**
  - P-03: señal Facility recepción/inicio → afecta **Admin Envios** y **Bioinformático Bandeja**
  - P-04: costo hallazgos secundarios → afecta **Paciente Presupuesto** (total)
  - P-06: cobertura parcial obra social → afecta **Paciente Presupuesto** (Opción B)
  - P-07: reglas cupones (límites, fijo, vigencias) → afecta **Gerente/Médico/Paciente Cupones**
  - P-09: seguridad autoregistro admin (P-09) → afecta **Admin Bandeja** (alta de admin pendiente)
  - P-10: detalles inasistencias (contador, importe, obra social) → afecta **Paciente Presupuesto/Turno**
  - P-11: optimización recorrido (deseable) → afecta **Transportista Recorrido** (API rutas)
  - P-13: estado entre habilitación y turno → afecta flujo **Paciente** y **Admin Bandeja**
  - P-16: origen/formato aviso bot → afecta **Admin Muestras** y **Transportista**
  - P-17: quién comunica muestra inutilizable → afecta **Admin Muestras/Envios**
  - P-18: actor/sellado lote → afecta **Admin Envios** (Paso 2)
  - P-19: contrato API patologías (respuestas, confirmación médica) → afecta **Médico AltaPaciente/AltaEstudio**
  - P-20: momento familiograma (guardar vs visualizar) → afecta **Médico AltaPaciente**
  - P-23: catálogo bandeja admin (compartida/asignada/ministerial) → afecta **Admin Bandeja**
  - P-24: política lotes incompletos → afecta **Admin Envios/Muestras**
  - P-25: canal reclamo obra social → afecta **Paciente Presupuesto** (Reclamo)
  - P-26: quién arma orden día → afecta **Transportista Recorrido**
  - P-27: centros/provincias (alta, dirección) → afecta **Admin Presupuestos/Muestras** y **Transportista**
  - P-28: estrategia CDSS → afecta **Médico AltaPaciente** (autocompletar patología)
  - P-29: umbral tutor (edad) → afecta **Médico AltaPaciente** (datos tutor)
  - P-31: uso Apigen (confirmaDiagnostico, hallazgosSecundarios) → **pantalla no confirmada en prototipo** (`Bio_Variantes.dc.html` = Registro de variantes e informe, pero no hay mención a `confirmaDiagnostico`/`hallazgosSecundarios` en el flujo de datos)
  - P-32: alta estudio en módulo obras sociales → afecta **Admin Presupuestos**
  - P-02, P-05, P-08, P-15, P-21, P-22 **no afectan UI base de esta fase** (actor carga ml, costo reanálisis, clasificación variantes, eventos temporales, retiro patología, versión catálogo hallazgos)
  - **Eliminados de esta fase (sin pantalla):** P-12 (lista avisos — notificaciones no están en pantallas base), P-14 (destinos cancelación — transiciones no son UI base), P-30 (canales avisos — notificaciones no están en pantallas base)
- **Fuera de alcance de esta fase:** lógica de negocio real (guardar, transiciones, validaciones), tests E2E, Storybook, i18n, PWA, analytics, Sentry, CI/CD.
- **Actualización 2026-11-15:** contratos técnicos subordinados al dominio; Vouchers no incluido; no copiar credenciales ni activar flujos incompatibles. Leer `docs/guias/conciliacion_genlab.md` y GenLab §§0–16 antes de conectar endpoints reales en features posteriores.
- **Comparativa prototipo (.dc.html + canvas.json) vs. 20 pantallas de menú del plan:**
  - **20 archivos .dc.html en prototipo** (orden `canvas.json`): `Main`, `Medico_AltaPaciente`, `Medico_AltaEstudio`, `Medico_MisEstudios`, `Medico_Cupones`, `Paciente_Presupuesto`, `Paciente_Turno`, `Paciente_Historial`, `Paciente_Perfil`, `Admin_Bandeja`, `Admin_Presupuestos`, `Admin_Muestras`, `Admin_Envios`, `Transportista_Ruta`, `Transportista_Parada`, `Bio_Bandeja`, `Bio_Variantes`, `Bio_Informados`, `Gerente_Catalogo`, `Gerente_Cupones`.
  - **16 archivos son pantallas de menú directas** (algunas cubren varios ítems):
    - Médico (4): `AltaPaciente`, `AltaEstudio`, `MisEstudios`, `Cupones` ✓
    - Paciente (4): `Presupuesto`, `Turno`, `Historial`, `Perfil` ✓
    - Admin (4): `Bandeja`, `Presupuestos`, `Muestras`, `Envios` ✓
    - Transportista (1): `Ruta` (= Recorrido; Historial/Perfil son vistas en bottom nav del mismo layout) ✓
    - Bioinformático (1): `Bandeja` (= 3 tabs: Estudios disponibles, Mis estudios en análisis, Informados) ✓
    - Gerente (2): `Catalogo`, `Cupones` ✓
  - **4 archivos NO son ítems de menú:**
    1. `Main.dc.html` → Índice/Mapa de integraciones (página de documentación/landing; **fuera de alcance** Fase 4)
    2. `Transportista_Parada.dc.html` → Detalle de parada (mobile); se accede desde Recorrido al tocar una parada; **pantalla de detalle, entra en Fase 4** como ruta hija `/transportista/recorrido/:paradaId` dentro de `TransportistaLayout`
    3. `Bio_Variantes.dc.html` → Registro de variantes e informe; se accede desde Bandeja/Mis estudios (botón «Registrar variantes»); **pantalla de detalle, entra en Fase 4** como ruta `/bioinformatico/variantes/:estudioId`
    4. `Bio_Informados.dc.html` → **Pantalla propia distinta** (lista de estudios en estado Informado con filtros y detalle con PDF; contenido distinto a `Bio_Bandeja` que muestra cola de disponibles + en análisis); **entra en Fase 4** como pantalla de menú completa
  - **Ítems de menú SIN archivo .dc.html dedicado** (cubiertos en otros archivos):
    - Transportista: Historial, Perfil → vistas en bottom nav de `TransportistaLayout` (mismo archivo `Recorrido`)
    - Bioinformático: **Mis estudios en análisis** → sección/tab dentro de `Bio_Bandeja` (no tiene .dc.html propio); Informados **SÍ tiene .dc.html propio** (`Bio_Informados.dc.html`)
  - **Total pantallas base Fase 4:** 20 menú + Login + 2 detalle (`Transportista_Parada`, `Bio_Variantes`) = **22 pantallas navegables (rutas/vistas)**. El total cuenta **rutas/vistas**, no archivos del prototipo, porque Bio y Transportista agrupan varias vistas por archivo (ej. `Bio_Bandeja` cubre 2 vistas de menú + 1 sección interna; `Bio_Informados` es 1 vista; `Transportista_Ruta` cubre 3 vistas en bottom nav). **Justificación «Mis estudios en análisis»:** en `Bio_Bandeja.dc.html` es una sección dentro de la misma página (no archivo separado), con su propia tabla y acción «Registrar variantes»; se implementa como tab/sección dentro del componente `Bandeja.tsx`, sin ruta propia.

## Fix de la capa de integración (2026-11-19)
Por instrucción del usuario del 2026-11-19 se incorpora a esta etapa el **fix de la capa de integración**: conexión de SNOMED, CDSS, Apigen, Familiograma, Obras sociales y FedEx a las APIs reales con las credenciales del Grupo 4, tests aislados de la red y regla del `.env` (WBS t-3-1-8). No cambia el frontend ni las reglas de dominio. Detalle, verificación y pendientes: `plans/features/integraciones/plan-fix-capa-integracion-apis-reales.md`. Revisión: revisor-backend y revisor-calidad APROBADO.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (`sistema/app/docs/README.md`, `sistema/app/plans/plan-global-implementacion.md`)
- [x] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos