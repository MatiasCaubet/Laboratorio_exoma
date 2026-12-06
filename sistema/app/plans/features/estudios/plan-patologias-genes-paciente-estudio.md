# Plan — Patologías y genes del alta de Paciente al alta de Estudio

**Fases:** 06 y 07

**Objetivo:** aplicar D-30 (instrucción del profesor, 2026-12-02): SNOMED → CDSS → Apigen en Alta Paciente; precargar en Alta Estudio las Patologías y Genes registrados en el Paciente, permitir otras Patologías con sus Genes y buscar Genes adicionales, sin textos ni botones innecesarios.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-02. Se conservan D-01, D-09, D-10, D-12, D-23, CT-02 y la solicitud global de Hallazgos secundarios. D-30 sustituye el origen de Patologías del Estudio por Síntomas/CDSS: reutiliza los datos del Paciente y admite ampliación manual. P-19 conserva cero/varias/«no compatible» en Alta Paciente; P-21 conserva el retiro; P-01 conserva la sospecha familiar asintomática. No se autoriza editar el Paciente desde el Estudio ni quitar Genes obligatorios.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** en revisión final. Se simplificó la presentación de AltaPaciente y AltaEstudio a pedido del usuario, sin nuevas acciones ni textos explicativos adicionales. Migraciones aplicadas solo a SQLite local; PostgreSQL compartido intacto.

## Checklist de pasos
- [ ] Registrar D-30 y conservar visibles los pendientes no resueltos.
- [ ] Persistir una instantánea de Genes por cada DiagnosticoPresuntivo, sin modificar otros Estudios.
- [ ] En la vista previa del alta de Paciente, devolver las Patologías sugeridas con sus Genes de Apigen; en el alta, guardar Patologías y Genes en una transacción.
- [ ] Exponer la preconfiguración del Estudio desde el Paciente, sin reconsultar CDSS ni Apigen para el conjunto previo.
- [ ] Exponer Genes por Patología y búsqueda de Genes adicionales mediante Apigen, solo para Médico tratante.
- [ ] En Alta Estudio, identificar al Paciente —incluido `state.idPaciente`—, precargar sus datos, quitar el flujo de Síntomas/CDSS y permitir nuevas Patologías y Genes adicionales por símbolo.
- [ ] En el alta del Estudio, conservar los datos previos, consultar Apigen solo para nuevas Patologías/adicionales y validar CT-02.
- [ ] Corregir el cierre de docstring que bloquea `dar_alta_paciente` en el HEAD recibido.
- [ ] Actualizar tests y contratos TypeScript sin perder la corrección local de `services/pacientes.ts` ni tocar `.env`.
- [ ] Ejecutar suite backend, `makemigrations --check --dry-run`, typecheck, lint y build.
- [ ] Completar checklist por endpoint y contrato; revisar con `revisor-backend` hasta APROBADO y luego `revisor-calidad`.

## Archivos que toca
- `sistema/DECISIONES.md` y planes de fases 06/07.
- `sistema/app/estudios/models.py`, migración `0011`, `services.py`, `schemas.py`, `controller.py`, `tests.py`.
- `sistema/app/pacientes/models.py`, migración `0003`, `services.py`, `schemas.py`, `controller.py`, tests aplicables.
- `sistema/frontend/src/pages/medico/AltaPaciente.tsx`, `AltaEstudio.tsx`.
- `sistema/frontend/src/services/pacientes.ts`, `estudios.ts`, `types/index.ts`.

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` desde `sistema/app`.
- Migraciones: `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings`; no ejecutar `migrate` contra PostgreSQL compartido sin aviso.
- Frontend: `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build` desde `sistema/frontend`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` por endpoint nuevo/modificado y `ninja-react-contract/recursos/checklist_contrato.md`.
- Revisión: `revisor-backend` iterando hasta APROBADO y compuerta final `revisor-calidad`.
- Integración real: SNOMED/CDSS/Apigen se prueban aparte; la indisponibilidad DNS actual de Apigen no se sustituye por stubs en ejecución normal.

## Notas
- La instantánea se asocia a cada Diagnóstico presuntivo para no recalcular ni alterar el conjunto registrado en el alta del Paciente.
- Los símbolos devueltos por Apigen se reutilizan como `Gen.nombre`; no se inventan identificadores remotos numéricos.
- Las Patologías iniciales no se retiran desde Alta Estudio. No se agregan nuevas acciones, textos explicativos, diagnósticos, hallazgos individuales ni cambios de estado.

## Actualización 2026-12-04
- D-31 agrega la intersección V01 local ∩ CDSS ∩ D-01 y la autoinclusión de todas las coincidencias en Alta Paciente; la precarga y ampliación del Estudio se conservan.
- La whitelist D-01 se aplica también al listado y a las Patologías manuales del Estudio.
- Detalle y revisión: `../pacientes/plan-validacion-clinica-autoinclusion.md`.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
