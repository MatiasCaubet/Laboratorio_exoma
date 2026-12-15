# Plan — Feature Tutor del Paciente menor (fase 06, feature 10)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** asociar al Paciente menor de edad el correo de su padre, madre o tutor. El Tutor opera por el Paciente en presupuesto, pago, turno, historial e informe (S04, CONTEXTO «Actores»). Como no tiene cuenta, recibe en copia las credenciales iniciales del Paciente, para poder ingresar por él.

**Análisis (fuentes leídas el 2026-12-08):**
- LEL v3.2:
  - S04 (Tutor: padre, madre o tutor que opera por el Paciente menor).
  - V01 p.11 (envío de las credenciales iniciales por correo).
- Análisis v1.1:
  - §2.2: «Para menores de 18 años opera el padre o tutor y su correo queda asociado», firme en la especificación de trabajo.
  - §5 zona 24: pacientes sin correo.
- Escenarios v1.1: ESC-03 ep. 13 (credenciales) y ESC-36 (datos incompletos). Ningún escenario cubre el alta de un menor ni el envío al Tutor.
- DECISIONES:
  - D-22: el Tutor no es un Rol.
  - P-29: umbral de edad. Sigue abierto: el Modelo conceptual v1.1 C12 dice que el umbral no está documentado.
  - P-45 y caso gris 24: correo obligatorio del Paciente. Sigue abierto.
  - P-30: solo correo.
  - Criterios técnicos de las credenciales iniciales, v1.28 y v1.29.
- Modelo de datos (`modelo_datos.md` fila 12): «No se modela la entidad (D-22), pero el modelo no debe impedir asociar un correo de tutor al paciente menor».
- 06-pacientes §3.4: **decisión provisoria del usuario del 2026-11-28**. Se captura solo el correo del Tutor, sin cuenta; se resuelve en la feature 10 porque necesita una migración.
- Prototipo `Medico_AltaPaciente.dc.html`: muestra «Padre, madre o tutor (menor de 18 años)» (nombre) y «Email del tutor».

No se consultó a `analista-requerimientos` ni se pasó por `revisor-backend` y `revisor-calidad`: el usuario no usa Claude Code (06-pacientes, 2026-11-29). La verificación se hace con la salida de tests y build que pega el usuario.

**Skills aplicadas:** `django-ninja-api` (§§5, 6, 12), `pytest-ninja`, `react-feature-ui`, `exoma-ux-ui` §2.7.

**Estado:** implementado el 2026-12-08. Pendientes: la salida de tests y build del repositorio (ver «Evidencia») y la confirmación del usuario del CT 8 (ver «Decisiones»).

## Criterios

Origen de cada criterio:
- **U:** decisión provisoria del usuario (06-pacientes §3.4, 2026-11-28). Es del proyecto, no del PO.
- **CT:** criterio técnico de esta feature.

Ninguno resuelve P-29.

**Qué se guarda**
1. **(U)** Solo el correo del Tutor, en `Paciente.correo_tutor` (EmailField de 254, nulo, migración `pacientes/0004_paciente_correo_tutor`). El Tutor no tiene `Usuario`, `Persona` ni Rol (D-22).
2. **(U, umbral)** Es menor quien no cumplió 18 años en la fecha local del servidor (`tutor.EDAD_MAYORIA`):
   - el día del cumpleaños número 18 ya es mayor;
   - quien nació un 29 de febrero cumple el 1 de marzo en los años no bisiestos.

   El 18 sale del Análisis §2.2 y del prototipo. Si el PO fija otro valor (P-29), se cambia solo esa constante y su espejo `EDAD_MAYORIA` de `frontend/src/lib/validaciones.ts`.
3. **(CT)** No se guarda el nombre del Tutor que muestra el prototipo. La decisión del usuario es «solo el correo». Queda como divergencia en 06-pacientes §4.

**Validación del alta (`tutor.correo_tutor_validado`, 422 con `detail` en texto como ESC-36)**

4. **(CT)** Paciente menor:
   - el correo del Tutor es obligatorio;
   - se normaliza como el del Paciente (minúsculas, sin espacios en los extremos);
   - se rechaza con formato inválido o con más de 254 caracteres.
5. **(CT)** Paciente mayor: enviar `correo_tutor` da 422. Se rechaza en lugar de descartarlo, para no perder en silencio un dato que el Médico cargó.
6. **(CT)** Sin unicidad ni exclusión:
   - dos hermanos pueden compartir Tutor;
   - el correo del Tutor puede coincidir con el del Paciente (P-45, zona 24, sigue abierto);
   - puede coincidir con el de una Persona registrada, porque el Tutor no crea `Persona`. No da 409.
7. **(CT)** Se valida solo en el alta nueva, después de los controles de 409 y antes de las reglas clínicas y de las consultas externas. Con el Paciente existente, `correo_tutor` se ignora, como los demás datos (decisión del 2026-11-28): no se exige, no se valida y no se modifica.

**Credenciales (V01 p.11, ESC-03 ep. 13)**

8. **(CT, pendiente de confirmación)** Si el Paciente es menor, el correo de credenciales va al Paciente y, en copia, al Tutor. Razón: el Tutor opera por el menor (S04) y, sin cuenta propia, solo puede hacerlo con la del Paciente.
   - Va en el mismo pedido al módulo de avisos, con la misma clave de idempotencia.
   - Si los dos correos son iguales, se envía una sola vez.
   - Una línea final del correo aclara que el Tutor recibe la misma copia (`MENSAJE_COPIA_TUTOR`).
9. **(CT)** Reenvío (`plan-reenvio-credenciales.md`): se incluye al Tutor solo si el Paciente sigue siendo menor en la fecha del reenvío. Al cumplir 18 años, las credenciales van solo al Paciente. `correo_tutor` se conserva como dato del alta.
10. **(CT)** `avisar` suma el parámetro `correos_adicionales`:
    - son correos sin cuenta; se agregan a los de `usuarios` sin repetir y sin distinguir mayúsculas;
    - sin al menos un Usuario con correo no se envía nada;
    - solo los `usuarios` quedan registrados como `Aviso`, porque `Aviso.id_usuario` es obligatorio. La copia al Tutor no tiene registro propio: el `Aviso` del Paciente da cuenta del envío.
11. **(CT, privacidad)** El correo del Tutor no aparece en el log, ni en la respuesta del alta (`AltaPacienteOut` no cambia), ni en la referencia al módulo (`PACIENTE-<id_usuario>`).

**Pantalla (`AltaPaciente.tsx`)**

12. **(CT)** El campo «Email del padre, madre o tutor» aparece en «1. Datos personales» cuando la fecha de nacimiento elegida corresponde a un menor (`esMenorDeEdad`, que lee los componentes de la fecha ISO para no correr el día por la zona horaria).
    - Lo acompaña un texto que explica la copia de las credenciales.
    - Es obligatorio, se valida al salir del campo y al guardar, y su error se limpia si cambia la fecha.
    - Solo se envía para el menor.
    - El aviso de éxito y el toast de «Guardar y crear estudio» mencionan la copia al Tutor (sustituido el 2026-12-14 por un solo botón de alta: ver `plan-un-boton-alta-paciente.md`).
    - No muestra códigos internos (AGENTS, «Textos de la interfaz»).
13. **(CT)** La edad del cliente usa la fecha del navegador y la del servidor, la de Argentina. Cerca de la medianoche del cumpleaños pueden diferir por un día. Decide el backend, que responde 422 con el motivo.

## Decisiones que necesito del usuario
1. **CT 8:** ¿las credenciales del menor van en copia al Tutor? Alternativas:
   - (a) en copia, implementada;
   - (b) solo al Tutor, que cambiaría el destinatario principal y deja al menor sin aviso;
   - (c) solo al Paciente, como antes: el Tutor no podría operar si el menor no le pasa la contraseña.

   Cambiar a (b) o (c) toca solo `services.py` (alta) y `credenciales.py` (reenvío).
2. **Fuera de esta feature:** ¿los demás avisos al Paciente menor (presupuesto, turno, informe, remuestreo; fases 08, 09, 11 y 12) también van en copia al Tutor? S04 lo sugiere, pero ninguna fuente lo dice. `avisar(correos_adicionales=...)` y `tutor.correos_en_copia(paciente)` ya permiten hacerlo sin otro cambio de modelo.

## Cambios

| Archivo | Cambio |
|---|---|
| `pacientes/tutor.py` (nuevo) | `EDAD_MAYORIA`, `edad`, `es_menor`, `correo_tutor_validado`, `correos_en_copia` y los mensajes 422 |
| `pacientes/models.py` | `Paciente.correo_tutor` |
| `pacientes/migrations/0004_paciente_correo_tutor.py` (nuevo) | `AddField` nulo; los Pacientes existentes quedan sin Tutor |
| `pacientes/schemas.py` | `AltaPacienteIn.correo_tutor`; la salida no cambia |
| `pacientes/services.py` | Valida y guarda el correo en el alta nueva. `_enviar_credenciales_iniciales(..., correos_en_copia)`, `_mensaje_credenciales(..., con_tutor)` y `MENSAJE_COPIA_TUTOR` |
| `pacientes/credenciales.py` | El reenvío suma el Tutor con `tutor.correos_en_copia(paciente)` |
| `pacientes/controller.py` | Docstrings del alta y del reenvío |
| `notificaciones/services.py` | `avisar(..., correos_adicionales=())` y `_correos` |
| `pacientes/tests_tutor.py` (nuevo) | 26 tests (ver «Tests») |
| `frontend/src/types/index.ts` | `AltaPacientePayload.correo_tutor?` |
| `frontend/src/lib/validaciones.ts` | `EDAD_MAYORIA`, `edadEnAnios`, `esMenorDeEdad` |
| `frontend/src/pages/medico/AltaPaciente.tsx` | Campo condicional, validación, payload y mensajes |

El parámetro nuevo de `avisar` es opcional, con valor por defecto, así que los llamadores existentes no cambian. `_enviar_credenciales_iniciales` y `credenciales._enviar` también suman un parámetro opcional.

## Tests (`pacientes/tests_tutor.py`)

| Clase | Test | Criterio |
|---|---|---|
| `EdadTests` | el día del cumpleaños 18 ya es mayor; un día antes, menor | 2 |
| | 29 de febrero: cumple el 1 de marzo | 2 |
| | el umbral es 18 | 2 |
| `TutorAltaTests` | menor sin correo del Tutor: 422 y nada registrado | 4 |
| | menor con correo en blanco: 422 | 4 |
| | correo con formato inválido: 422 | 4 |
| | correo de más de 254 caracteres: 422 | 4 |
| | mayor con correo del Tutor: 422 | 5 |
| | quien cumple 18 hoy no necesita Tutor | 2 |
| | a quien le falta un día para los 18 se le exige | 2 |
| | el correo se guarda normalizado y no crea `Persona` | 1, 4 |
| | credenciales al Paciente y al Tutor, un solo `Aviso` | 8, 10 |
| | el mayor las recibe solo en su correo, sin la línea del Tutor | 8 |
| | correo del Tutor igual al del Paciente: un solo destinatario | 6, 8 |
| | dos hermanos comparten Tutor | 6 |
| | correo de una Persona registrada: sin 409 | 6 |
| | Paciente existente: el correo del Tutor se ignora y no cambia | 7 |
| | Paciente existente: no se exige el correo del Tutor | 7 |
| | falla del envío: el correo del Tutor no llega al log | 11 |
| `TutorHttpTests` | menor sin Tutor: 422 con el `detail` del servicio | 4 |
| | menor con Tutor: 201 sin `correo_tutor` en la respuesta | 11 |
| | mayor con Tutor: 422 | 5 |
| `TutorReenvioTests` | el reenvío al menor incluye al Tutor | 9 |
| | el reenvío después de los 18 va solo al Paciente y conserva el correo | 9 |
| `AvisarConCorreosAdicionalesTests` | suma sin repetir y registra solo a los Usuarios | 10 |
| | sin Usuarios con correo no envía a los adicionales | 10 |

Total: 26 tests (`EdadTests` 3, `TutorAltaTests` 16, `TutorHttpTests` 3, `TutorReenvioTests` 2 y `AvisarConCorreosAdicionalesTests` 2).

Las fechas de nacimiento se calculan desde la fecha local de hoy: los tests no dependen del día en que corren. Los tests existentes usan Pacientes adultos (1990), así que la validación nueva no los afecta.

## Checklist de pasos
- [x] Lectura de fuentes (S04, Análisis §2.2, D-22, P-29, P-45, modelo_datos fila 12, 06-pacientes §3.4, prototipo).
- [x] `pacientes/tutor.py`, modelo y migración.
- [x] Alta: validación, guardado y copia de credenciales.
- [x] Reenvío con copia al Tutor.
- [x] `avisar(correos_adicionales=...)`.
- [x] Tests (`pacientes/tests_tutor.py`).
- [x] Frontend: tipos, validación de edad, campo y mensajes.
- [x] Documentación: este plan, `06-pacientes.md`, `plan-credenciales-iniciales.md`, `plan-reenvio-credenciales.md`, `DECISIONES.md` (v1.34), `CONTEXTO_DOMINIO.md` (v1.18), `app/AGENTS.md` (v1.37) y `modelo_datos.md`.
- [ ] Salida de `poetry run python manage.py test pacientes.tests_tutor --settings=config.test_settings` y de la suite completa.
- [ ] `makemigrations --check --dry-run --settings=config.test_settings`: debe decir «No changes detected» con la migración 0004.
- [ ] `npm run typecheck`, `npm run lint` y `npm run build`.
- [ ] Confirmación del usuario del CT 8 (§Decisiones 1).
- [ ] Recorrido manual: alta de un menor → correo al Paciente y al Tutor → primer acceso.
- [ ] `plan-global-implementacion.md` sincronizado (no estaba disponible en esta iteración).
- [ ] WBS t-3-4 sincronizado, sin cambiar responsables ni plazos.

## Checklist del endpoint `POST /api/pacientes/` (solo lo que cambia)
- **Contrato:** entrada `correo_tutor: str | None`; salida sin cambios. El tipo TypeScript suma `correo_tutor?: string`.
- **Capas:** el controller no participa; el servicio delega la regla en `pacientes/tutor.py`.
- **Acceso:** sin cambios (`requiere_rol(MEDICO_TRATANTE)`).
- **Transacciones:** la validación va antes de la transacción; el guardado, dentro; la copia del correo, después del commit.
- **Errores:** 422 con `detail` en texto (`DatosInvalidos`). Sin códigos nuevos.
- **Privacidad:** el correo del Tutor no sale en la respuesta ni en el log.

## Cómo se verifica
- Tests de la feature: `poetry run python manage.py test pacientes.tests_tutor --settings=config.test_settings`.
- Regresión de las credenciales: `pacientes.tests_credenciales` y `pacientes.tests_reenvio_credenciales`.
- Suite completa y `makemigrations --check --dry-run --settings=config.test_settings`.
- Frontend: `npm run typecheck`, `npm run lint` y `npm run build`.
- Si `ContratosNinjaTypeScriptTests` incluye el alta de Paciente, debe pasar con el campo opcional nuevo en los dos lados.

## Evidencia
- Pendiente: el código se escribió sin acceso al repositorio y no se ejecutó con Django.
- `py_compile` y `pyflakes` sobre los archivos Python tocados: sin errores.
- `tsc --strict` sobre `validaciones.ts`: sin errores.
- `edadEnAnios` (TS) y `tutor.edad` (Python) probados por separado con los mismos casos (cumpleaños 18, un día antes, 29 de febrero): dan el mismo resultado.

## Notas
- Divergencia con el prototipo: no se pide el nombre del Tutor (criterio 3).
- El correo del Tutor no se puede editar después del alta: la edición del Paciente no está en el alcance de esta fase.
- `CONTEXTO_DOMINIO.md` cambia porque se precisa el actor Tutor con un criterio provisorio, como se hizo con P-01 en v1.11.

## Cierre de seguimiento
- [x] Documentación actualizada (2026-12-08), sin evidencia de ejecución todavía.
- [ ] Índice global (`plan-global-implementacion.md`) y WBS compartido sincronizados.
