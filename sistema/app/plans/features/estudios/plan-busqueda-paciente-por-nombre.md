# Plan — Buscar Paciente por nombre, apellido o DNI en Alta Estudio

**Fase:** 07 (relacionada con fase 06 y D-30)

**Objetivo:** reemplazar el ingreso visible del ID interno del Paciente por dos búsquedas independientes: por nombre, apellido o nombre y apellido juntos; y por DNI. Al editar una se limpia la otra y se invalida la selección. El ID solo se conserva internamente en el payload. Quitar además la etiqueta redundante «Obligatorio» de Patologías incluidas, sin alterar su obligatoriedad. Instrucciones explícitas del usuario del 2026-12-05.

**Análisis:** consultas a `analista-requerimientos` del 2026-12-05. El alcance autorizado es `id_medico_alta=actor` o Pacientes con al menos un Estudio solicitado por el actor, con `.distinct()`. Incluye Pacientes propios recién creados sin Estudio y no abre Pacientes ajenos. No resuelve el alcance general de P-43. Se conservan D-15/D-30, la respuesta limitada a identificación y la precarga sin reconsultar integraciones. Deben verificarse también detalle, Información familiar/Familiograma y Cupones por reutilizar `pacientes_visibles`. La ampliación confirmada exige ambos buscadores, limpieza mutua al editar y autocompletado de ambos al seleccionar. `Concat(nombre, ' ', apellido)` con `icontains` y espacios normalizados es CT para aceptar «Jose Perez», sin persistir ni exponer el campo anotado.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** **APROBADO**. `revisor-backend` aprobó en iteración 4 y `revisor-calidad` aprobó en iteración 2, sin hallazgos bloqueantes.

## Checklist de pasos
- [x] Registrar la decisión de búsqueda y alcance de privacidad.
- [x] Ampliar `pacientes_visibles` con Pacientes dados de alta por el actor, sin duplicados ni ajenos.
- [x] Reutilizar `GET /api/pacientes?buscar=` y exponer el tipo TypeScript de identificación.
- [x] Mantener búsquedas independientes por nombre/apellido/nombre completo y DNI, con debounce, selección, loading/error/vacío, limpieza mutua y sin mostrar IDs. Quitar la etiqueta redundante «Obligatorio».
- [x] Pasar la identificación del Paciente desde Alta Paciente para conservar la navegación «Guardar y crear estudio» (sustituido el 2026-12-14 por un solo botón de alta: ver `plan-un-boton-alta-paciente.md`).
- [x] Probar propio sin Estudio, Estudios múltiples sin duplicados, ajenos con mismos datos, permisos y precarga/alta.
- [x] Ejecutar suite backend, typecheck, lint, build, pruebas frontend y migraciones en seco.
- [x] Revisar con `revisor-backend` hasta APROBADO y luego `revisor-calidad`.

## Archivos que toca
- `sistema/DECISIONES.md`, `CONTEXTO_DOMINIO.md`, `AGENTS.md` y `sistema/app/AGENTS.md`.
- `sistema/app/pacientes/{services.py,tests.py}`.
- `sistema/frontend/src/{types/index.ts,services/pacientes.ts}`.
- `sistema/frontend/src/pages/medico/{AltaPaciente.tsx,AltaEstudio.tsx}`.
- Planes y documentación de esta feature.

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` desde `sistema/app`.
- Frontend: `npm.cmd run test`, `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build`.
- Migraciones: `makemigrations --check --dry-run`, sin migrar PostgreSQL compartido.
- Checklists: endpoint, contrato Ninja↔React y UI.
- Revisión: `revisor-backend` iterando hasta APROBADO y compuerta final `revisor-calidad`.

## Evidencia de ejecución (2026-12-05)
- `poetry run python manage.py test pacientes --settings=config.test_settings`: **135 tests OK**.
- `poetry run python manage.py test --settings=config.test_settings`: **672 tests OK, 14 omitidos preexistentes**.
- `npm.cmd run test`: **3 pruebas OK**, incluida respuesta A resuelta después de editar a B: A no reaparece y solo quedan candidatos B.
- `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build`: **OK**. Se corrigieron los dos hallazgos iniciales de React (`set-state-in-effect` y lectura de ref durante render).
- `makemigrations --check --dry-run`: **No changes detected**.
- Aceptación en Chromium con `medico_test`: búsqueda `joa joa` por nombre completo y `78789789` por DNI; ambas permiten seleccionar al Paciente y precargan **ASMD + SMPD1**, sin ID interno. Los dos campos quedan completos al seleccionar y «Patologías incluidas» muestra solo ASMD, sin etiqueta «Obligatorio».

## Revisión técnica
- Iteración 1: NO APROBADO porque `escribirPaciente` no invalidaba la búsqueda anterior hasta ejecutar el efecto. Se corrigió invalidando inmediatamente en el handler y se agregó una prueba con promesas diferidas para A/B fuera de orden.
- Iteración 2: **APROBADO**. La invalidación inmediata y la regresión A/B quedaron verificadas.
- Compuerta final iteración 1: NO APROBADO por referencias históricas contradictorias en `app/AGENTS.md`, schemas, Cupones y planes. Se actualizaron al alcance D-32 vigente para detalle, Familia/Familiograma y Cupones.
- Ampliación posterior: búsqueda DNI independiente, nombre completo y retiro de etiqueta visual.
- Revisión técnica iteración 3: NO APROBADO solo por textos antiguos que exigían Estudio para Familia/Familiograma. Se corrigieron `AltaPaciente.tsx`, `InformacionFamiliar.tsx`, `gestion_economica/tests.py` y `plan-familiograma.md`; lint/typecheck/build vuelven a pasar. Iteración 4: **APROBADO**.
- Compuerta final iteración 2: **APROBADO**, V1–V14 sin hallazgos bloqueantes.

## Corrección de merge con la UI shadcn (2026-12-05)
- Se reconstruyeron `AltaEstudio.tsx`, `AltaPaciente.tsx`, `Cupones.tsx` y `services/pacientes.ts` para eliminar bloques duplicados/incompletos sin perder D-30/D-31/D-32 ni la nueva UI.
- Alta Estudio conserva `PageHeader`, `Combobox`, `Checkbox` y toasts, con búsquedas independientes por nombre completo y DNI, precarga y carreras protegidas. Alta Paciente conserva validación de campos y autoinclusión D-31. Cupones conserva su nueva tabla/modal y el alcance propio.
- Verificación: 238 tests Pacientes/Estudios OK; 3 tests frontend OK; lint, `tsc -b` y build OK. Chromium: `joa joa` y `78789789` seleccionan y precargan ASMD+SMPD1, sin etiqueta «Obligatorio».
- Revisión de calidad iteración 1: NO APROBADO por botones Cancelar sin `type="button"` y texto universal de vigencia 30 días. Se corrigieron ambos formularios de Cupones, se neutralizó el texto de vigencia y se eliminó una declaración duplicada de `PacienteResumen`; las etiquetas de tests de snapshot quedaron D-30. Nueva verificación lint, `tsc -b`, 3 tests y build OK. Iteración 2: **APROBADO**, sin hallazgos bloqueantes.

## Notas
- No se crea un endpoint nuevo ni se cambia el schema de salida: solo identificación (ID técnico, DNI, nombre y apellido).
- El ID viaja al backend porque es la clave interna, pero no se solicita ni se presenta en pantalla.
- No se habilita búsqueda global de Pacientes ni acceso a datos clínicos de ajenos.
- La sincronización del WBS externo quedará registrada si no puede realizarse desde esta sesión.

## Cierre de seguimiento
- [x] Documentación actualizada con evidencia.
- [x] Sincronización del WBS compartido pendiente e impedimento registrado: no se editó el artefacto externo desde esta sesión; no se certifica su actualización ni se cambiaron responsables/plazos.
