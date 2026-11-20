# Features

Planes por módulo/feature.

Convención: `plan-<modulo>.md` (ejemplo: `plan-autoregistro-medico.md`).
Plantilla: `plans/plantilla-feature.md`.
Relación: cada feature indica `Fase: NN` a la que pertenece y se enlaza desde la fase.
Contenido: objetivo trazado a D-/P-/LEL/ESC, checklist, archivos tocados, verificación.
La fase define alcance y criterios de terminado; la feature define la implementación y enlaza a su fase. No repetir contenido.

## Organización por subcarpetas

Las features agrupadas por módulo se ubican en subcarpetas dedicadas bajo `features/`:
- `features/usuarios/` — features del módulo Usuarios (Fase 05): `plan-autoregistro-medico.md`, `plan-perfil-paciente.md`, `plan-primer-acceso-contrasena.md`
- `features/logistica/` — features del módulo Logística (Fase 10): `plan-logistica-luciano-varalli.md`
- `features/integraciones/` — fix de la capa de integración (Fase 04): `plan-fix-capa-integracion-apis-reales.md`
- etc.

Esta estructura evita colisiones de nombres y mantiene la trazabilidad fase↔feature por módulo.