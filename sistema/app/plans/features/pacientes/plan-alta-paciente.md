# Plan — Alta de Paciente: datos personales (Feature 1 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** `POST /api/pacientes/` para que el Médico tratante dé de alta un Paciente (Persona + Usuario con rol Paciente + Paciente, en una transacción) y conectar la sección «Datos personales», el resumen de historia clínica y el tipo de sospecha de `AltaPaciente.tsx`. Excluye síntomas, CDSS, V01, Información familiar, Familiograma, credenciales por correo y Tutor (features 2 a 10).

**Análisis:** DECISIONES D-10, D-22, P-29, P-43; LEL S02 I1, V01 p.1–2 y p.8; ESC-03, ESC-35, ESC-36; prototipo `Medico_AltaPaciente.dc.html`. Consulta a `analista-requerimientos`: **pendiente** (no se pudo invocar al subagente desde esta sesión; hay que hacerla antes de la revisión). Decisiones del usuario del 2026-11-28 (del proyecto, no del PO):
- Si el DNI ya corresponde a un Paciente, se lo selecciona sin duplicarlo (revierte el 409 decidido antes el mismo día; vuelve a la regla de 06-pacientes §1). Devuelve solo su identificación y no modifica nada.
- DNI de una persona que no es Paciente, o correo o login que ya usa otra persona o cuenta → 409 con mensaje genérico, sin datos del existente.
- `login` del Paciente = DNI.
- `tipo_sospecha` sigue como `CharField`, validado en el servicio ("Clínica" | "Familiar"), sin migración.
- Errores de entrada con `DatosInvalidos` (422), sin tocar `api.ts`.

**Skills aplicadas:** `django-ninja-api` (§§2, 4, 5, 6, 7, 12), `ninja-react-contract`, `api-error-handling`, `pytest-ninja`.

**Estado:** implementado; tests de backend y lint en verde antes del cambio de «Paciente existente». Pendiente re-verificar ese cambio, la suite completa, `makemigrations --check`, el build, la consulta a `analista-requerimientos` y las revisiones.

## Checklist de pasos
- [x] `config/errores.py`: `ConflictoDeDominio(ErrorDeDominio)` con `status_code = 409` (el handler de `ErrorDeDominio` ya la cubre).
- [x] `pacientes/schemas.py`: `AltaPacienteIn` (campos opcionales en el schema; el servicio valida cada obligatorio y nombra el faltante) y `AltaPacienteOut` (id, DNI, nombre, apellido y `existente`; sin contraseña ni datos clínicos).
- [x] `pacientes/services.py`: `dar_alta_paciente(*, actor, datos)` → `ResultadoAlta(paciente, contrasena_inicial, creado)`.
  - `requiere_rol(MEDICO_TRATANTE)` antes de validar datos.
  - Obligatorios: DNI (solo dígitos, ≤ 20), nombre y apellido (≤ 150), fecha de nacimiento (no futura), teléfono (≤ 30), email (formato; normalizado), resumen de historia clínica, tipo de sospecha.
  - Si existe una Persona con ese DNI que es Paciente: devuelve ese Paciente con `creado=False` y sin contraseña; no crea ni modifica nada y los datos enviados se ignoran.
  - 409 si el DNI es de una persona que no es Paciente, o si el correo o el login ya los usa otra persona o cuenta (mensaje único).
  - Crea Persona, Usuario (rol Paciente, contraseña aleatoria `secrets.token_urlsafe(12)`, `debe_cambiar_contrasena=True`) y Paciente en `transaction.atomic`; `IntegrityError` → 409.
- [x] `pacientes/controller.py`: `POST /api/pacientes/` con `response={200, 201: AltaPacienteOut}` (201 crea, 200 selecciona al existente).
- [x] `pacientes/tests.py`: clase `AltaPacienteTests`.
- [x] Frontend: `types/index.ts` (`TipoSospecha`, `AltaPacientePayload`, `AltaPacienteResultado`), `services/pacientes.ts`, `services/index.ts`, `AltaPaciente.tsx` (campos controlados, `Alert` de error y de éxito que distingue «ya estaba registrado», `SegmentedControl<TipoSospecha>` para el tipo de sospecha).
- [x] Tests de `pacientes` (26) y `npm run lint` en verde (2026-11-28), antes del cambio de «Paciente existente».
- [ ] Re-verificar tras ese cambio: tests de `pacientes`, suite completa, `makemigrations --check --dry-run`, `manage.py check` y `npm run build`.
- [ ] Consulta a `analista-requerimientos`.
- [ ] `revisor-backend` y luego `revisor-calidad` en APROBADO.

## Archivos que toca
- `sistema/app/config/errores.py`
- `sistema/app/pacientes/{schemas,services,controller,tests}.py`
- `sistema/frontend/src/{types/index.ts, services/pacientes.ts, services/index.ts, pages/medico/AltaPaciente.tsx}`
- `sistema/DECISIONES.md`, `sistema/app/AGENTS.md` (CT-O1), `sistema/app/plans/fases/06-pacientes.md`, `sistema/app/docs/README.md`, `sistema/app/plans/plan-global-implementacion.md`

## Cómo se verifica
- `poetry run python manage.py test pacientes --settings=config.test_settings` y la suite completa.
- `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings`: debe decir «No changes detected» (la feature no toca modelos).
- Checklist `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`, completo para `POST /api/pacientes/` (abajo).
- Frontend: `npm run typecheck`, `npm run lint`, `npm run build`, más recorrido manual contra el prototipo.

## Checklist del endpoint `POST /api/pacientes/`
- Contrato: operación del Médico tratante (S02 I1); `Schema` explícito; `fecha_nacimiento` como `date`; la salida no expone la contraseña ni datos clínicos, y de un Paciente existente solo su identificación.
- Capas: el controller llama a un servicio; el servicio recibe `actor`, no `request`.
- Acceso: `auth=django_auth` en el router; `requiere_rol(MEDICO_TRATANTE)` en el servicio. No hay pertenencia que filtrar: el recurso se crea.
- Estados: no aplica (el alta no crea Estudio; el Estudio nace en Creado en la fase 07).
- Errores: 401 sin sesión, 403 por rol, 422 por datos (`DatosInvalidos`), 409 por choque con una persona o cuenta que no es el Paciente (`ConflictoDeDominio`); mensajes sin datos clínicos ni del existente. No hay 404. Éxito: 201 (crea) y 200 (existente).
- Concurrencia: `transaction.atomic` + captura de `IntegrityError` ante dos altas simultáneas con el mismo DNI o correo (la perdedora recibe 409; reintentando recibiría 200).
- Privacidad: el Paciente existente puede ser de otro Médico; se devuelve solo su identificación. P-43 y la zona 25 siguen abiertas.

## Tests (nombres con ESC/D)
- `test_esc03_alta_crea_persona_usuario_y_paciente`, `test_esc03_la_respuesta_no_expone_la_contrasena_inicial`, `test_esc03_tipo_sospecha_familiar_es_valido`, `test_esc03_contrasenas_iniciales_distintas`.
- `test_sin_sesion_401`, `test_otros_roles_403`.
- ESC-36 (422): `test_esc36_falta_cada_dato_obligatorio`, `..._campo_ausente_en_el_json...`, `..._email_invalido`, `..._tipo_sospecha_fuera_de_clinica_o_familiar`, `..._fecha_de_nacimiento_futura`, `..._dni_con_puntos_o_letras`, `..._dni_o_nombre_demasiado_largos`.
- Paciente existente (200): se selecciona sin duplicarlo; no se modifican sus datos ni su contraseña; solo devuelve identificación; también si es de otro Médico; igual se exigen los datos obligatorios.
- 409: DNI de una persona que no es Paciente, correo de otra persona (sin distinguir mayúsculas), login existente, mismo mensaje para cualquier choque y sin datos del existente.
- Atomicidad: si falla la creación del Paciente no quedan Persona ni Usuario.
- Servicio: el rol se valida antes que los datos; `creado=False` y sin contraseña para el existente.
- **Sin test (a cubrir en la feature 9):** que la contraseña inicial no aparezca en el log; el servicio no registra nada.

## Notas
- **Decisión del usuario (2026-11-28):** si el DNI ya corresponde a un Paciente, se lo selecciona sin duplicarlo (regla original de 06-pacientes §1 y de la maqueta). Se devuelve solo su identificación y los datos enviados se ignoran: no se actualiza su resumen, su tipo de sospecha ni su cuenta. Esto expone la identidad de un Paciente de otro Médico; P-43 y la zona 25 (privacidad) siguen abiertas. Una versión anterior de este plan usaba 409.
- **CT:** `login` = DNI; la contraseña inicial es aleatoria y su envío por correo es la feature 9. **Hasta entonces el Paciente no puede ingresar** y nadie conoce su contraseña inicial. Si un alta falla después de crear la cuenta (por ejemplo, el correo en la feature 9), reintentar devuelve el Paciente existente y no genera otra contraseña: la feature 9 deberá resolverlo.
- **CT:** `Persona.correo` admite nulo en el modelo, pero aquí es obligatorio porque es el canal de credenciales (ESC-03 ep. 13, P-30).
- **CT:** el 422 de validación de entrada lo emite el servicio (no Ninja) para que `api.ts` muestre un `detail` en texto que nombre el dato faltante (ESC-36).
- **Pendiente:** formato del DNI no documentado; solo se exige no vacío, solo dígitos y ≤ 20.
- **Pendiente:** el resumen de historia clínica se exige no vacío (V01 p.8); confirmar con el análisis.
- **Pendiente:** Tutor (P-29, feature 10): no hay dónde guardar su correo sin migrar; los campos del Tutor se retiraron de la pantalla.
- **Pantalla:** se quitó el aviso fijo «Desactualizado» del Familiograma (era texto de maqueta, sin estado real) y se deshabilitó «Agregar pariente» hasta la feature 7. «Guardar y crear estudio» navega a `/medico/estudios/alta` con `state.idPaciente`, que esa pantalla todavía no lee.
- El buscador de síntomas y la sección de Diagnóstico presuntivo siguen tal cual: no se envían al backend hasta las features 2 a 5.
- Hasta completar las features 2 a 5 el endpoint no valida V01 ni consulta al CDSS: no es el alta final.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado (t-3-4), sin cambiar responsables ni plazos.
