# Plan — Fase 06 pacientes (WBS t-3-4)

**Objetivo:** alta del Paciente por el Médico tratante, con backend y la pantalla Medico_AltaPaciente. Incluye:
- Síntomas con terminología SNOMED (D-09);
- Patología sospechada autocompletada por el CDSS (D-10, D-23) y Genes obligatorios registrados con Apigen (D-30);
- validación V01;
- tipo de sospecha;
- Información familiar y Familiograma (D-11, CT-01);
- envío de credenciales iniciales por correo (ESC-03 ep. 13).

Criterios de terminado:
- servicios y endpoints de §1 con sus tests en verde;
- la pantalla conectada, con build y lint OK;
- recorrido manual comparado con el prototipo;
- `revisor-backend` y `revisor-calidad` en APROBADO.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-21. Abarca:
- LEL v3.2: S02–S04, S13, S14, S22, O17–O22, O46 y V01;
- Escenarios v1.1: ESC-03, 04, 35–38, 51, 52, 65 y 66;
- DECISIONES: D-09–D-11, D-15, D-22 y D-23; P-01, P-19, P-20, P-28, P-29, P-33 y P-34;
- ACLARACIONES CA-01 y CA-02, y Análisis v1.1 §2.1–2.2 y §5.

No se puede certificar la conformidad formal, porque faltan `download.pdf` y EBNF.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (backend), `react-feature-ui` y `ninja-react-contract` (frontend).

**Estado:** en curso. Plan aprobado por `revisor-calidad` (iteración 2, 2026-11-21). Decisiones de §3 tomadas el 2026-11-28 (provisorias, registradas en DECISIONES v1.12; no resuelven los P-xx). Feature 1 (alta, datos personales) implementada y verificada (2026-11-29). Feature 2 (Síntomas del Paciente en el alta, SNOMED) implementada y verificada (2026-11-29): tests de pacientes, suite completa, `makemigrations --check`, typecheck, lint y build en verde. Las revisiones de `revisor-backend` y `revisor-calidad` no se realizan: el usuario no usa Claude Code (2026-11-29). Feature 3 (Patología sospechada por el CDSS, P-19 provisorio) implementada (2026-11-30): tests de `pacientes`, suite completa, `makemigrations --check`, typecheck, lint y build en verde. Features 7 y 8 (Información familiar y Familiograma, integración con el Módulo de familiograma) implementadas el 2026-12-01 a pedido del usuario: ver `plans/features/pacientes/plan-familiograma.md`. Feature 4 (catálogo clínico inicial) implementada el 2026-12-02: ver plans/features/pacientes/plan-catalogo-clinico.md. Pendientes su verificación en el repositorio y el archivo del equipo médico. Feature 5 (V01 local e intersección/autoinclusión D-31) implementada el 2026-12-04 y **APROBADA** por `revisor-backend` (iteración 2) y `revisor-calidad` (`plans/features/pacientes/plan-validacion-clinica-autoinclusion.md`). Guía vigente: plans/features/pacientes/plan-validacion-clinica-autoinclusion.md. `plan-validacion-v01.md` se conserva solo como antecedente histórico de la primera implementación paralela, retirada posteriormente. Feature 6 (sospecha familiar asintomática, P-01 provisorio, ESC-38) implementada el 2026-12-06, pendiente de la salida de tests y build del repositorio: ver `plans/features/pacientes/plan-sospecha-familiar-asintomatica.md`. Feature 9 (credenciales iniciales por correo, ESC-03 ep. 13) implementada el 2026-12-07 a partir del envío programado el 2026-12-06 con D-33, pendiente de la salida de tests y build del repositorio y de la decisión del usuario sobre el reenvío: ver `plans/features/pacientes/plan-credenciales-iniciales.md`. Feature 10 sin empezar.

**Numeración de features:** este plan no las numera. Se adopta la inferida de los planes de feature: 1 = alta (datos personales), 2 = Síntomas SNOMED, 3 = CDSS y P-19, 5 = V01, 6 = P-01, 7 = Información familiar, 8 = Familiograma, 9 = credenciales por correo, 10 = Tutor y P-29. 4 = catálogo clínico inicial para V01 (aprobada por el usuario el 2026-11-30, ver la checklist).

## Contexto
Hoy `pacientes` tiene:
- los modelos `Paciente`, `Familiar` y `Familiograma`, de la fase 02;
- `services.obtener_paciente`, sin endpoints.

La fase 03 dejó:
- el proxy `GET /api/sintomas/`, solo para el Médico tratante;
- los clientes `cdss` y `familiograma`, con stub o HTTP.

El cambio de contraseña en el primer acceso (ESC-05) ya existe desde la fase 05. Ningún estado del LEL (E01–E19) es del Paciente. El Familiograma «desactualizado» es una condición (CT-01), no un estado.

## 1. Alcance
| Operación | Actor | Regla | Referencias |
|---|---|---|---|
| Alta de Paciente | Médico tratante | Ver detalle abajo | V01 p.1–2, S02 I1, ESC-03, ESC-35, ESC-51, ESC-52 |
| Datos obligatorios faltantes | El sistema | No registra al Paciente. Que falte el Familiograma no impide el alta | V01 p.8, ESC-36 |
| Síntomas SNOMED | Médico tratante | Por el proxy de la fase 03. SNOMED no sugiere Patologías | D-09, S02 I12, O17 |
| Patología sospechada | El sistema y CDSS (S22) | El sistema consulta, recibe y **autocompleta** el Diagnóstico presuntivo. No se escribe a mano y no es un diagnóstico definitivo. Ante cero coincidencias, varias o «no compatible» aplica P-19 (§3) | D-10, D-23, CA-01, O20, V01 p.4–6 |
| Tipo de sospecha | Médico tratante | Clínica o familiar. Obligatorio | O21, V01 p.7 |
| Validación V01 | El sistema | Un síntoma cardinal o al menos dos secundarios, con el catálogo propio del core y no con el criterio del CDSS | D-23, O17 I5–I7, O18–O19, ESC-37 |
| Sospecha familiar asintomática | Médico tratante | Solo se capturan los datos (P-01, §3) | ESC-38 |
| Información familiar | Médico tratante | Opcional. Parentesco, nombre, Síntomas y diagnóstico conocido. Es distinta del Familiograma | D-11, O46, S02 I15/I18 |
| Familiograma inicial | El sistema y Módulo de familiograma (S14) | Envía la Información familiar, recibe el Familiograma y lo asocia | ESC-04, O22 |
| Familiograma desactualizado | El sistema | Ver detalle abajo | D-11, CA-02, ESC-65/66, CT-01 |
| Credenciales iniciales | El sistema | Ver detalle abajo | V01 p.11–12, ESC-03 ep. 13, P-30 |
| Tutor | — | Que exista es Firme (S04). Umbral de edad y datos: P-29. No es un Rol (D-22) | §3 |

**Alta de Paciente**
- Datos: DNI, nombre, apellido, fecha de nacimiento, teléfono, correo y resumen de historia clínica.
- Si el Paciente ya existe, se selecciona sin duplicarlo. Se lo reconoce por el DNI; se devuelven solo sus datos de identificación y no se modifica nada (decisión del usuario, 2026-11-28; P-43). Un DNI, correo o login que choca con una persona o cuenta que no es Paciente se rechaza con 409.
- El `login` del Paciente es su DNI (decisión del usuario, 2026-11-28).

**Familiograma desactualizado**
- Todo cambio en la Información familiar, incluido agregar un pariente, lo marca desactualizado.
- No se muestra como actual sin uno nuevo.
- Momento de la nueva consulta: P-20.

**Credenciales iniciales**
- Se crea el `Usuario` del Paciente con `debe_cambiar_contrasena=True`.
- Las credenciales se envían por correo (`notificaciones.services.avisar`). Solo por correo (P-30).
- **Esta fase es la dueña del evento:** lo define y lo invoca. La fase 12 solo lo referencia.
- Hoy `avisar` exige un Estudio, y al dar de alta al Paciente todavía no existe ninguno (se crea en la fase 07). Hay que ajustar `avisar` para que acepte `estudio=None`; `Aviso.id_estudio` ya admite nulo (ajuste 13).
- La contraseña inicial no se guarda en `Aviso` ni aparece en el log (Análisis §3).
- Implementado en la feature 9 (2026-12-07, `plans/features/pacientes/plan-credenciales-iniciales.md`): `avisar` acepta `estudio=None`; el envío sale después del commit; una falla del módulo de avisos no revierte el alta. El reenvío espera la decisión del usuario.

«Estudios de mis pacientes» (D-15) y la pantalla Medico_MisEstudios son de la fase 07. El dictado por voz es Deseable y queda fuera.

## 2. Estados
No hay estados del LEL. La fase 07 crea el Estudio en Creado (E01).

## 3. Decisiones que necesito del usuario (bloquean la implementación)
Las opciones las propuso `analista-requerimientos`. Ninguna está decidida.
1. **P-19, respuesta del CDSS** (cero coincidencias, varias o «no compatible"):
   - (a) bloquear el alta;
   - (b) permitir el alta sin Diagnóstico presuntivo;
   - (c) que el médico elija entre varias.

   En ningún caso el ingreso manual es el origen.

   **Bloqueo crítico:** el CDSS exige un cardinal (D-23). En ESC-51/52, con dos secundarios y sin cardinal, puede responder «no compatible». Esos escenarios no son ejecutables hasta resolver P-19.
   **Decisión provisoria (2026-11-28), actualizada por D-31 (2026-12-04):** varias coincidencias finales → se autoincluyen todas; ninguna o «no compatible» → no se puede dar el alta. Las candidatas deben cumplir V01 local y ser sugeridas por CDSS. La tensión de ESC-51/52 permanece si el CDSS rechaza dos Secundarios.
2. **P-01, sospecha familiar asintomática:**
   - (a) eximirla de V01;
   - (b) dejarla como borrador sin alta;
   - (c) rechazarla.
   - **Decisión provisoria (2026-11-28):** (a), y además se exime de la consulta al CDSS; el alta se hace sin Diagnóstico presuntivo. Implementada y nombrada en la feature 6 (`_es_sospecha_familiar_asintomatica`); se limita a tipo Familiar sin Síntomas.
3. **P-20, cuándo se regenera el Familiograma:**
   - (a) al guardar;
   - (b) al visualizar.
   - **Decisión provisoria (2026-11-28):** (a) al guardar.
4. **P-29, Tutor:** el umbral de edad (el prototipo dice «menor de 18 años») y si el Tutor tiene cuenta. Opción provisoria: capturar solo el correo del Tutor, sin cuenta.
   **Decisión (2026-11-28):** se adopta esa opción. No se implementa en la feature 1: no hay dónde guardar el correo sin migrar; se resuelve en la feature 10.
   **Implementada en la feature 10 (2026-12-08):** `Paciente.correo_tutor`, umbral de 18 años (Análisis §2.2). Las credenciales del menor van en copia al Tutor, criterio técnico pendiente de confirmación del usuario (`plans/features/pacientes/plan-tutor.md`). P-29 sigue abierto.
5. **P-33:** si el catálogo de Síntomas del Gerente usa los mismos SCTID que SNOMED. V01 lo necesita.
   **Decisión (2026-11-28):** mismos SCTID (ya anotado en DECISIONES P-33).
6. **P-34, formato del Familiograma:** el módulo devuelve SVG y el LEL dice PDF.
   - (a) guardar el SVG y señalarlo para el LEL;
   - (b) convertirlo a PDF.
   - **Decisión provisoria (2026-11-28):** (a) guardar el SVG.
7. **P-28:** quién configura la estrategia del CDSS.
   **Decisión provisoria (2026-11-28):** no se expone el cambio de estrategia.
8. **Orden de las fases:** V01 necesita el catálogo de Patologías con su cardinal y sus secundarios (Gerente_Catalogo, fase 07).
   - (a) implementar primero el catálogo de la fase 07;
   - (b) usar semillas.
   - **Decisión provisoria (2026-11-28):** (b) semillas.

## 4. Divergencias registradas (prevalece el nivel 0)
- El campo del prototipo «Padre, madre o tutor (menor de 18 años)» choca con P-29 y D-22. Feature 10 (2026-12-08): se pide solo el «Email del padre, madre o tutor»; el nombre del Tutor del prototipo no se registra (decisión del 2026-11-28: solo el correo).
- El Familiograma PDF de O22 y ESC-04 choca con el SVG del módulo (P-34).
- `Sintoma.sctid` como clave primaria depende de P-33.
- «Exactamente un cardinal» (ajuste 19) choca con la estrategia de varios cardinales del CDSS (P-28). Criterio provisorio del usuario (2026-12-02): a lo sumo un Cardinal; el ajuste 19 prevalece. P-28 sigue abierto.
- En `familiar`, DNI y correo admiten nulo. Es CT (ajuste 15).
- La privacidad de los datos de familiares sigue abierta (Análisis §5, zona 25).

## 5. Excepciones (escenarios independientes)
- ESC-36: datos incompletos.
- ESC-37: no cumple V01.
- ESC-38: sospecha familiar asintomática, escenario parcial.
- ESC-65 y ESC-66: Información familiar modificada y Familiograma actualizado.

Las respuestas del CDSS con cero o varias coincidencias no tienen escenario: siguen en P-19 y no se inventan. Las fallas de API se manejan como CT (503/502, `config/errores.py`).

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-11-21).
- [x] Plan redactado.
- [x] Decisiones del usuario sobre §3 (2026-11-28; provisorias, ver §3).
- [x] Plan aprobado por `revisor-calidad` (iteración 2, 2026-11-21).
- [x] Feature 1 — Alta de Paciente (datos personales): implementada y verificada (32 tests de `pacientes`, suite completa 393 OK con 13 omitidos, `makemigrations --check` sin cambios, frontend typecheck/lint/build OK; 2026-11-29). Las revisiones por subagente no se hicieron: el usuario no usa Claude Code (`plans/features/pacientes/plan-alta-paciente.md`).
- [x] Feature 2 — Síntomas del Paciente en el alta (SNOMED, P-33): implementada y verificada (tests de `pacientes` y suite completa OK, `makemigrations --check` sin cambios, frontend typecheck/lint/build OK; 2026-11-29). Sin revisiones por subagente (el usuario no usa Claude Code) (`plans/features/pacientes/plan-sintomas-paciente.md`).
- [x] Feature 3 — Patología sospechada por el CDSS (D-10, D-23, P-19 provisorio): implementada y verificada (2026-11-30), pendiente de verificación en ejecución (`plans/features/pacientes/plan-patologia-sospechada.md`). Vista previa `POST /api/pacientes/patologias-sugeridas/` y alta que revalida contra el CDSS; Diagnóstico presuntivo guardado; sin migración. Sin revisiones por subagente (el usuario no usa Claude Code).
- [ ] Feature 4 — Catálogo clínico inicial para V01 (aprobada por el usuario el 2026-11-30): implementada el 2026-12-02; pendiente de verificación en el repositorio y del archivo del equipo médico.(«semillas»), no resuelta por el PO.
  - Alcance: un comando idempotente que carga Síntomas con su SCTID de SNOMED (P-33) y su tipo, Cardinal o Secundario, por Patología (`SeCaracteriza`). Es el requisito de la feature 5 (V01, O17–O19, ESC-37).
  - Los datos clínicos los aporta el equipo médico en un archivo (como el archivo opcional de especialidades y provincias de `cargar_datos_iniciales`). No se inventan Síntomas, SCTID ni clasificaciones.
  - Respeta el ajuste 19 (a lo sumo un Síntoma Cardinal por Patología, restricción de base) y la unicidad `(id_patologia, id_sintoma)`. «Exactamente un cardinal» sigue en tensión con P-28.
  - Alcance relacionado: confirmar que los nombres de `Patologia` sembrados (D-01) coinciden con el mapeo del CDSS de la feature 3.
  - Fuera de alcance: la pantalla Gerente_Catalogo (fase 07) y la validación V01 (feature 5).
    - Decisión del usuario (2026-12-02): a lo sumo un Síntoma Cardinal por Patología; el ajuste 19 prevalece sobre P-28 (que sigue abierto).
  - Comando `cargar_catalogo_clinico` (`estudios/`), con `--dry-run`, `--reemplazar` y `--sin-confirmar-snomed`; guía `docs/guias/catalogo_clinico.md`.
  - Plan propio: `plans/features/pacientes/plan-catalogo-clinico.md`.
- [ ] Feature 6 — Sospecha familiar asintomática (P-01 provisorio, ESC-38): implementada el 2026-12-06; pendiente de la salida de tests, `makemigrations --check`, typecheck, lint y build en el repositorio (`plans/features/pacientes/plan-sospecha-familiar-asintomatica.md`).
  - Alcance: la sospecha familiar sin Síntomas se registra con tipo de sospecha, resumen e Información familiar, sin V01, sin CDSS ni Apigen y sin Diagnóstico presuntivo. La sospecha Clínica sin Síntomas sigue bloqueada (ESC-37); la familiar con Síntomas sigue la regla general (D-31).
  - Regla nombrada en el servicio, mensaje 422 más claro, `tests_p01.py` y ayuda en `AltaPaciente.tsx`. Sin migración ni cambios de contrato.
  - No resuelve P-01 ni P-19. Pendiente: consulta a `analista-requerimientos` y verificar Alta Estudio con un Paciente sin Patologías precargadas.
- [x] Features 7 y 8 — Información familiar y Familiograma (D-11, CT-01, P-20 a, P-34 a): implementadas el 2026-12-01 (`plans/features/pacientes/plan-familiograma.md`). La evidencia de tests, build y revisiones está en ese plan.
- [ ] Feature 9 — Credenciales iniciales por correo (V01 p.11–12, ESC-03 ep. 13, ESC-05, P-30): implementada el 2026-12-07; pendiente de la salida de tests y build del repositorio (`plans/features/pacientes/plan-credenciales-iniciales.md`).
  - Antecedente: el envío se programó el 2026-12-06 junto con D-33 (`plans/features/usuarios/plan-credenciales-paciente-y-alta-transportista.md`).
  - Alcance: evento `EVENTO_CREDENCIALES` con `avisar(estudio=None)`, después del commit, solo para altas nuevas (incluida la sospecha familiar asintomática). La contraseña no queda en `Aviso`, en el log ni en la respuesta. Una falla del envío, esperada o no, no revierte el alta.
  - `tests_credenciales.py` con 13 tests; toast de «Guardar y crear estudio» en `AltaPaciente.tsx` (sustituido el 2026-12-14 por un solo botón de alta: ver `plan-un-boton-alta-paciente.md`). Sin migración ni cambios de contrato.
  - Abierto: reenvío de credenciales (criterio provisorio 2026-12-07: plans/features/pacientes/plan-reenvio-credenciales.md). El destinatario si el Paciente es menor se resolvió provisoriamente en la feature 10 (copia al Tutor). La prueba real necesita una credencial vigente de Avisos (integraciones §6).
- [ ] Feature 10 — Tutor del Paciente menor (S04, Análisis §2.2, P-29 provisorio): implementada el 2026-12-08; pendiente de la salida de tests, `makemigrations --check`, typecheck, lint y build en el repositorio, y de la confirmación del usuario de la copia de credenciales al Tutor (`plans/features/pacientes/plan-tutor.md`).
  - Alcance: `Paciente.correo_tutor` (migración `0004`), obligatorio para el menor de 18 años y rechazado para el mayor (422), solo en el alta nueva. Las credenciales iniciales y su reenvío van en copia al Tutor mientras el Paciente sea menor; `avisar` suma `correos_adicionales`.
  - `tests_tutor.py` con 26 tests; campo condicional «Email del padre, madre o tutor» en `AltaPaciente.tsx`. La respuesta del alta no cambia.
  - No resuelve P-29 ni P-45. Abierto: si los demás avisos al menor (fases 08, 09, 11 y 12) también van al Tutor.
- [ ] Servicios en `pacientes/services.py` (las features 6, 9 y 10 están implementadas y pendientes de evidencia; V01/D-31 está implementado y aprobado):
  - `requiere_rol(MEDICO_TRATANTE)`;
  - V01 con el catálogo propio;
  - consulta al CDSS por `obtener_cliente("cdss")` (hecho en la feature 3);
  - Familiograma por `obtener_cliente("familiograma")`, con la marca de desactualizado (CT-01);
  - `Usuario` del Paciente con `debe_cambiar_contrasena=True`;
  - aviso de credenciales: evento `EVENTO_CREDENCIALES` y ajuste de `avisar` para `estudio=None`, sin la contraseña en `Aviso` ni en el log (hecho en la feature 9).
- [ ] Endpoints en `pacientes/controller.py` con schemas explícitos. Las fechas usan `date`, no `str`.
- [ ] Pantalla Medico_AltaPaciente conectada.
- [ ] Tests:
  - caso feliz;
  - 403 por rol;
  - 422 (ESC-36, ESC-37);
  - Paciente existente sin duplicar;
  - Familiograma desactualizado (ESC-65/66);
  - CDSS y Familiograma en stub;
  - API no disponible (503);
  - aviso de credenciales sin Estudio, sin la contraseña persistida (feature 9, `pacientes/tests_credenciales.py`);
  - Tutor del Paciente menor y copia de credenciales (feature 10, `pacientes/tests_tutor.py`).
- [ ] `revisor-backend` y luego `revisor-calidad` en APROBADO. No aplica en esta sesión: el usuario no usa Claude Code; la verificación se hace con la salida de tests y build que pega el usuario.

## Archivos que toca
- sistema/app/pacientes/: services.py, controller.py, schemas.py, queries.py y tests.py
- sistema/app/config/errores.py (`ConflictoDeDominio`, 409)
- sistema/app/integraciones/cdss/ y sistema/app/integraciones/familiograma/, si hace falta ajustar el adaptador
- sistema/app/notificaciones/services.py (evento `EVENTO_CREDENCIALES` y `avisar` con `estudio=None`)
- sistema/frontend/src/pages/medico/AltaPaciente.tsx, services/ y types/
- sistema/app/pacientes/tests_p01.py (feature 6)
- sistema/app/pacientes/tests_credenciales.py (feature 9)
- sistema/app/pacientes/: tutor.py, migrations/0004_paciente_correo_tutor.py, credenciales.py y tests_tutor.py (feature 10)
- sistema/frontend/src/lib/validaciones.ts (feature 10)
- sistema/app/estudios/: catalogo_clinico.py, management/commands/cargar_catalogo_clinico.py y tests_catalogo_clinico.py (feature 4)

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings`, más `makemigrations --check --dry-run`.
- Frontend: `npm run typecheck`, `npm run lint` y `npm run build`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`, completo por endpoint.
- Revisión: `revisor-backend`, con iteraciones hasta APROBADO, y después `revisor-calidad`.
- Criterios: sistema/app/docs/guias/revision.md.

## Notas
- El aviso de credenciales iniciales es de esta fase, que es donde está su servicio de origen. La fase 12 solo lo referencia (ver 12 §1).

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado (t-3-4), sin cambiar responsables ni plazos.