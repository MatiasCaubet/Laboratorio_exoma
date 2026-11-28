# Plan — Alta de Paciente: datos personales (Feature 1 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** `POST /api/pacientes/` para que el Médico tratante dé de alta un Paciente (Persona + Usuario con rol Paciente + Paciente, en una transacción) y conectar la sección «Datos personales» y el resumen de historia clínica de `AltaPaciente.tsx`. Excluye síntomas, CDSS, V01, Información familiar, Familiograma, credenciales por correo y Tutor (features 2 a 10).

**Análisis:** DECISIONES D-10, D-22, P-29, P-43; LEL S02 I1, V01 p.1–2 y p.8; ESC-03, ESC-35, ESC-36; prototipo `Medico_AltaPaciente.dc.html`. Respuestas del usuario del 2026-11-28 (decisión del proyecto, no del PO):
- DNI duplicado → 409 con mensaje genérico, sin datos del Paciente existente.
- `login` del Paciente = DNI.
- `tipo_sospecha` sigue como CharField, validado en servicio y schema ("Clínica" | "Familiar").
- Errores de entrada con `DatosInvalidos` (422), sin tocar `api.ts`.

**Skills aplicadas:** `django-ninja-api` (§§2, 4, 5, 6, 7, 12), `ninja-react-contract`, `api-error-handling`, `pytest-ninja`.

**Estado:** pendiente de aprobación del plan

## Checklist de pasos
- [ ] `config/errores.py`: `ConflictoDeDominio(ErrorDeDominio)` con `status_code = 409` (el handler existente la cubre).
- [ ] `pacientes/schemas.py`: `AltaPacienteIn` (dni, nombre, apellido, fecha_nacimiento: date, telefono, email, resumen_historia_clinica, tipo_sospecha) y `PacienteCreadoOut`.
- [ ] `pacientes/services.py`: `dar_alta_paciente(*, actor, datos)`:
  - `requiere_rol(MEDICO_TRATANTE)`.
  - Valida campos obligatorios y el email (reutiliza `normalizar_email` y `validar_formato_email` de `usuarios.services`), `tipo_sospecha` y que la fecha de nacimiento no sea futura.
  - 409 si ya existe una Persona con ese DNI o correo, o un Usuario con ese login (mensaje único).
  - Crea Persona, Usuario (rol Paciente, contraseña aleatoria por `secrets`, `debe_cambiar_contrasena=True`) y Paciente en `transaction.atomic`.
  - Captura `IntegrityError` (carrera) como 409.
  - Devuelve el Paciente y la contraseña inicial, que el controller no expone.
- [ ] `pacientes/controller.py`: `POST /api/pacientes/` con `response={201: PacienteCreadoOut}`, a declarar antes de `/{paciente_id}`.
- [ ] `pacientes/tests.py`: clase `AltaPacienteTests` (ver abajo).
- [ ] Frontend: `types/index.ts` (`AltaPacientePayload`, `PacienteCreado`), `services/pacientes.ts` (`pacientesService.alta`), `services/index.ts`, `AltaPaciente.tsx` con campos controlados, `Alert` para errores y `SegmentedControl` para el tipo de sospecha. Los campos del Tutor se retiran hasta la feature 10.
- [ ] Verificación: tests, `makemigrations --check --dry-run`, `npm run typecheck && npm run lint && npm run build`.
- [ ] `revisor-backend` y luego `revisor-calidad` en APROBADO.

## Archivos que toca
- `sistema/app/config/errores.py`
- `sistema/app/pacientes/{schemas,services,controller,tests}.py`
- `sistema/frontend/src/{types/index.ts, services/pacientes.ts, services/index.ts, pages/medico/AltaPaciente.tsx}`
- `sistema/DECISIONES.md`, `sistema/app/plans/fases/06-pacientes.md`, `sistema/app/docs/README.md`, `sistema/app/plans/plan-global-implementacion.md`

## Cómo se verifica
- `poetry run python manage.py test pacientes --settings=config.test_settings` y la suite completa.
- Checklist `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`, completo para `POST /api/pacientes/`.
- Frontend: `npm run typecheck`, `npm run lint`, `npm run build`, más recorrido manual contra el prototipo.

## Tests (nombres con ESC/D)
- Caso feliz: crea Persona, Usuario (rol Paciente, `debe_cambiar_contrasena=True`, login = DNI) y Paciente; 201 sin contraseña en la respuesta.
- 403 para Administrativo, Paciente, Gerente, Transportista y Bioinformático; 401 sin sesión.
- 422 (ESC-36): falta cada dato obligatorio; email inválido; `tipo_sospecha` fuera de {Clínica, Familiar}; fecha futura.
- 409: DNI existente (y que la respuesta no incluya datos del existente); correo existente; login existente.
- Atomicidad: si falla la creación del Paciente no quedan Persona ni Usuario.
- La contraseña inicial no queda en logs ni en la respuesta.

## Notas
- **CT:** DNI duplicado devuelve 409 en lugar de «seleccionar sin duplicar» (06-pacientes §1, maqueta). Con P-43 abierta, el médico tampoco ve en el listado a un Paciente sin Estudio suyo.
- **CT:** `login` = DNI; la contraseña inicial es aleatoria y su envío por correo es la feature 9. Hasta entonces el Paciente no puede ingresar.
- **CT:** `Persona.correo` admite nulo en el modelo, pero aquí es obligatorio porque es el canal de credenciales (ESC-03 ep. 13, P-30).
- **Pendiente:** formato del DNI no documentado; solo se exige no vacío y solo dígitos.
- **Pendiente:** el resumen de historia clínica se exige no vacío (V01 p.8); confirmar.
- **Pendiente:** Tutor (P-29, feature 10); no hay dónde guardar su correo sin migrar.
- Hasta completar las features 2 a 5 el endpoint no valida V01 ni consulta al CDSS: no es el alta final.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado (t-3-4), sin cambiar responsables ni plazos.