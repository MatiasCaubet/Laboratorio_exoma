# Plan — Alta de Paciente: datos personales (Feature 1 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** `POST /api/pacientes/` para que el Médico tratante dé de alta un Paciente (Persona + Usuario con rol Paciente + Paciente, en una transacción) y conectar la sección «Datos personales», el resumen de historia clínica y el tipo de sospecha de `AltaPaciente.tsx`. Excluye síntomas, CDSS, V01, Información familiar, Familiograma, credenciales por correo y Tutor (features 2 a 10).

**Análisis:** DECISIONES D-10, D-22, P-29, P-43; LEL S02 I1, V01 p.1–2 y p.8; ESC-03, ESC-35, ESC-36; prototipo `Medico_AltaPaciente.dc.html`.

Decisiones del usuario (proyecto, no del PO):
- 2026-11-28: si el DNI ya corresponde a un Paciente, se lo selecciona sin duplicarlo (200) y no se modifica nada. Un DNI, correo o login que choca con una persona o cuenta que no es Paciente → 409 con mensaje genérico.
- 2026-11-28: `login` del Paciente = DNI.
- 2026-11-28: `tipo_sospecha` sigue como `CharField`, validado en el servicio ("Clínica" | "Familiar").
- 2026-11-28: errores de entrada con `DatosInvalidos` (422), sin tocar `api.ts`.
- 2026-11-29: aprobados para el código actual (a) teléfono y correo obligatorios en el alta, como CT (ESC-01 no los califica así para el Médico); (b) el alta devuelve al Paciente existente aunque sea de otro Médico, con solo su identificación. P-43 y la zona 25 siguen abiertas.
- 2026-12-12 (instrucción del usuario): los errores de validación del alta se muestran junto a cada campo (vacío o regla rota), no solo en un mensaje general. El servicio junta todos los errores de campo y el 422 suma `errores` junto al `detail` en texto; la SPA los reparte con `erroresDeApiAlta` y también parsea el arreglo 422 de Ninja. El campo DNI admite hasta 8 caracteres de tecleo en el frontend. El 409 conserva su mensaje único (no revela qué dato choca).

**Skills aplicadas:** `django-ninja-api` (§§2, 4, 5, 6, 7, 12), `ninja-react-contract`, `api-error-handling`, `pytest-ninja`.

**Estado:** implementado y verificado en ejecución. Corrección 2026-12-12 (errores por campo y DNI de 8 dígitos en el frontend): consultado `analista-requerimientos`; `revisor-backend` APROBADO (iteración 1) y `revisor-calidad` APROBADO (iteración 1).

## Checklist de pasos
- [x] `config/errores.py`: `ConflictoDeDominio(ErrorDeDominio)` con `status_code = 409`.
- [x] `pacientes/schemas.py`: `AltaPacienteIn` (campos opcionales en el schema; el servicio valida y nombra el faltante) y `AltaPacienteOut` (id, DNI, nombre, apellido y `existente`).
- [x] `pacientes/services.py`: `dar_alta_paciente(*, actor, datos)` → `ResultadoAlta(paciente, contrasena_inicial, creado)`.
- [x] `pacientes/controller.py`: `POST /api/pacientes/` con 200 y 201.
- [x] `pacientes/tests.py`: clase `AltaPacienteTests` (26 tests) y `AlcancePacientesTests` (6 tests).
- [x] Frontend: `types/index.ts`, `services/pacientes.ts`, `services/index.ts`, `pages/medico/AltaPaciente.tsx`.
- [x] Re-verificación tras el cambio del 200 (2026-11-29):
  - Suite completa: 393 tests, OK, skipped=13.
  - `makemigrations --check --dry-run --settings=config.test_settings`: No changes detected.
  - `npm run typecheck`, `npm run lint` y `npm run build`: OK.
- [x] Decisiones de teléfono y correo obligatorios, y de Paciente existente de otro Médico, aprobadas por el usuario (2026-11-29).
- [x] Consulta a `analista-requerimientos` (corrección 2026-12-12: ninguna fuente fija el formato del DNI ni la presentación por campo; es criterio técnico derivado de la instrucción del usuario).
- [x] `revisor-backend` en APROBADO (iteración 1, corrección 2026-12-12).
- [x] `revisor-calidad` en APROBADO (iteración 1, corrección 2026-12-12).
- [ ] Cierre de seguimiento (documentación global y WBS t-3-4).

## Archivos que toca
- `sistema/app/config/errores.py`
- `sistema/app/pacientes/{schemas,services,controller,tests}.py`
- `sistema/frontend/src/{types/index.ts, services/pacientes.ts, services/index.ts, pages/medico/AltaPaciente.tsx}`
- `sistema/DECISIONES.md` (ver bloque de decisiones aprobadas), `sistema/app/AGENTS.md` (CT-O1)

## Cómo se verifica
- `poetry run python manage.py test --settings=config.test_settings`: 393 OK, skipped=13 (2026-11-29).
- `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings`: No changes detected (2026-11-29).
- Frontend: `npm run typecheck`, `npm run lint`, `npm run build`: OK (2026-11-29).
- Revisión: `revisor-backend`, luego `revisor-calidad`, según `sistema/app/AGENTS.md` «Flujo de trabajo y calidad».

## Checklist del endpoint `POST /api/pacientes/`
- Contrato: operación del Médico tratante (S02 I1); `Schema` explícito; `fecha_nacimiento` como `date`; la salida no expone la contraseña ni datos clínicos.
- Capas: controller → servicio; el servicio recibe `actor`.
- Acceso: `auth=django_auth`; `requiere_rol(MEDICO_TRATANTE)` en el servicio.
- Estados: no aplica (el Estudio nace en la fase 07).
- Errores: 401, 403, 409 (mensaje único), 422 (`detail` en texto y `errores` por campo). Éxito: 201 (crea) y 200 (existente).
- Concurrencia: `transaction.atomic` + `IntegrityError` → 409.
- Privacidad: el Paciente existente puede ser de otro Médico (P-43, zona 25).

## Notas
- `DECISIONES.md` (v1.12): agregar la decisión de aprobación del 2026-11-29 como CT, sin reescribir el registro.
- CT: `login` = DNI; la contraseña inicial es aleatoria y su envío por correo es la feature 9. Hasta entonces el Paciente no puede ingresar. **Actualización 2026-12-07:** implementado en la feature 9 (`plans/features/pacientes/plan-credenciales-iniciales.md`); un Paciente cuyo correo no salió sigue sin poder ingresar hasta que se decida el reenvío.
- Pendiente: formato del DNI no documentado; el backend exige solo dígitos y hasta 20 caracteres. En el frontend el tecleo se limita a 8 dígitos (2026-12-12).
- Pendiente: el resumen de historia clínica se exige no vacío (V01 p.8); confirmar con el análisis.
- Pendiente: Tutor (P-29, feature 10).