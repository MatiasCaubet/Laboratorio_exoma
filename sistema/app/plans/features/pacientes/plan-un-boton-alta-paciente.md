# Plan — Feature Un solo botón de alta en Alta Paciente

**Fase:** 06 (Pacientes)

**Objetivo:** que Alta Paciente tenga un único botón de alta y que el alta de Estudio se ofrezca desde el resultado, sin perder lo que el Médico necesita ver: Paciente nuevo o existente, credenciales y Familiograma.

**Decisión:** el usuario lo decidió el 2026-12-14 (aclaración del proyecto). Antes, «Guardar y crear estudio» hacía el mismo alta que «Guardar paciente», pero navegaba sin mostrar el resultado.

**Análisis** (`analista-requerimientos`, 2026-12-14):
- Ninguna fuente exige un botón combinado ni que el alta de Estudio siga sola al alta de Paciente. ESC-03 termina en las credenciales y ESC-06 es un escenario aparte.
- Alta Estudio solo admite Pacientes propios (D-32). Un Paciente existente de otro Médico no se puede seleccionar ahí, y eso es P-43, que sigue abierto.
- La precarga se hace en Alta Estudio (D-30): Alta Paciente solo pasa la identificación.
- Vocabulario del LEL: «dar de alta Paciente» y «dar de alta Estudio».

**Skills aplicadas:** `exoma-ux-ui`, `react-feature-ui`.

**Estado:** aprobado (`revisor-calidad`, iteración 2, 2026-12-14). Falta la prueba en el navegador.

## Cambios
`frontend/src/pages/medico/AltaPaciente.tsx`:
- Un solo botón, «Dar de alta paciente» (submit, `guardarPaciente`). Se quitó `guardarYCrearEstudio`.
- En el resultado aparece «Dar de alta estudio para este paciente», que navega a `/medico/estudios/alta` con la identificación del Paciente.
- Para un Paciente existente, la acción depende del padrón del Médico (`GET /api/pacientes/{id}`, D-32). Lógica pura en `altaPacienteUtils.ts` (`accesoAltaEstudio`, `padronSegunError`):
  - 200: se ofrece el botón.
  - 404: aviso neutro «no está entre tus pacientes». No se dice quién dio de alta al Paciente (P-43 y la privacidad, zona 25, siguen abiertos).
  - Cualquier otro error: «No se pudo verificar…», con el botón «Reintentar».
  - Mientras se consulta, el botón se muestra deshabilitado y cargando.
- No hay cambio de backend.

## Cómo se verifica
- `npx tsc -b` y `npm run lint`: limpios. `npm test`: 13 OK, incluido el caso nuevo de `accesoAltaEstudio` (nuevo, propio, 404, 403/5xx/red y consultando).
- En el navegador (**pendiente de ejecutar**):
  - Paciente nuevo: se ven el resultado y el botón, y Alta Estudio se abre precargado.
  - Paciente existente propio: se ve el botón.
  - Paciente existente ajeno: se ve el aviso y no el botón.

## Cierre de seguimiento
- [x] Revisión: `revisor-calidad` APROBADO (iteración 2).
- [ ] WBS compartido: sincronización pendiente.
