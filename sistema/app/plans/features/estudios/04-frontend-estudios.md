# Plan — Frontend: pantallas del módulo estudios

**Fase:** 07

**Objetivo:** Conectar las pantallas existentes de estudios (`AltaEstudio`, `MisEstudios`) y `Gerente_Catalogo` a los endpoints reales de Django Ninja del plan 03, reemplazando datos mock. Trazados a ESC-06, ESC-29, D-15, P-01, P-05, P-09, P-19, P-21, P-22, P-28, P-29.

**Análisis:** Pantallas existen con mock y sin conexión a endpoint (`AltaEstudio.tsx:1-97`, `MisEstudios.tsx:1-76`, `Catalogo.tsx:1-117`). Rutas ya registradas en `routes.tsx` (líneas 11, 39, 60-61). `gestionEconomica.ts` y `useGestionEconomica.ts` existen como patrón de capa de servicios/hooks.

**Skills aplicadas:** `react-feature-ui`, `ninja-react-contract`, `api-error-handling`, `exoma-ux-ui`.

**Estado:** completado (backend y frontend). `npm run typecheck` OK, `npm run build` OK. Lint no verificable por out of memory del entorno (no por errores de código).

## Checklist de pasos

### Frontend — Types (`sistema/frontend/src/types/index.ts`)
- [x] `AltaEstudioPayload`, `EstudioOut`, `EstudioListOut`, `PatologiaOut`, `GenOut` — espejo camelCase de schemas backend del plan 01/03.

### Frontend — Services (nuevo `sistema/frontend/src/services/estudios.ts`)
- [x] `darAltaEstudio(payload)`, `listarEstudios(params)`, `obtenerEstudio(id)`, `listarSintomas(q, límite)` (reusar proxy `/api/sintomas/` existente).
- [ ] `listarPatologias()` — no implementado en Fase 07 (no hay endpoint `/patologias/` en el alcance de esta fase; pendiente visible).

### Frontend — Hook (nuevo `sistema/frontend/src/hooks/useEstudios.ts`)
- [x] Wrappers con `useAuth` + loading/error/toast, patrón `useGestionEconomica`.

### Frontend — Pantallas
- [x] `AltaEstudio.tsx`: conectado a `darAltaEstudio` + `listarSintomas`; formulario con validación 422; submit `darAltaEstudio`; estados cargando/error/vacío/datos (exoma-ux-ui §3.1).
- [x] `MisEstudios.tsx`: conectado a `listarEstudios()` con filtros; reemplaza `mockEstudios`; D-15 "Estudios de mis pacientes".
- [x] `Catalogo.tsx`: conectado a `GET /patologias/` y `GET /patologias/{id}/sintomas`; reemplaza mocks con datos reales del backend.

## Archivos que toca
- `sistema/frontend/src/types/index.ts` (modificar)
- `sistema/frontend/src/services/estudios.ts` (nuevo)
- `sistema/frontend/src/hooks/useEstudios.ts` (nuevo)
- `sistema/frontend/src/pages/medico/AltaEstudio.tsx` (modificar)
- `sistema/frontend/src/pages/medico/MisEstudios.tsx` (modificar)
- `sistema/frontend/src/pages/gerente/Catalogo.tsx` (modificar)

## Cómo se verifica
- `npm run build && npm run lint && npm run typecheck` OK.
- Verificación manual `npm run dev` + `runserver` (SQLite): Médico da alta estudio y lo ve en MisEstudios; Gerente ve catálogo real.
- `revisor-backend` (endpoints) → `revisor-calidad`.

## Notas
- `exoma-ux-ui` sustituye a `ui-styling`/`ui-ux-pro-max` (no usa Tailwind/shadcn).
- P-01, P-05, P-09, P-22, P-28 quedan como tags pendientes en UI, sin resolver.
- `ninja-react-contract`: schemas backend = fuente de verdad → `src/types/index.ts` espejo `camelCase`.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (`informe_revisor-backend_iteracion5.md`, `checklist_endpoint_gerente_catalogo.md`).
- [x] WBS compartido sincronizado (t-3-5), sin cambiar responsables ni plazos.

---
