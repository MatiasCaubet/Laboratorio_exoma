# Plan — Credenciales iniciales del Paciente por correo (feature 9 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** que el sistema envíe al correo del Paciente sus credenciales iniciales cuando el Médico tratante lo da de alta (ESC-03 ep. 13), para que el Paciente pueda hacer su primer acceso y cambiar la contraseña (ESC-05). Abarca cuatro partes:
- el evento `EVENTO_CREDENCIALES`, que define y dispara esta fase (06 §1; 12 §1 solo lo referencia);
- el ajuste de `notificaciones.services.avisar` para avisos sin Estudio (`estudio=None`), porque el Estudio recién se crea en la fase 07;
- las garantías de seguridad: la contraseña inicial no se guarda en claro, ni en `Aviso`, ni en el log, ni en la respuesta HTTP (Análisis §3);
- el comportamiento ante fallas del módulo de avisos: el alta no se revierte.

**Antecedente:** el envío se programó por primera vez el 2026-12-06, junto con el alta de Transportista (D-33), en `plans/features/usuarios/plan-credenciales-paciente-y-alta-transportista.md`. Este plan lo incorpora a la fase 06 como feature 9, lo verifica contra las fuentes y lo completa. El cambio respecto de esa versión está en «Cambios de esta iteración».

**Análisis (fuentes leídas el 2026-12-07):**
- LEL v3.2: V01 p.11 («El sistema envía las credenciales iniciales del Paciente por correo electrónico») y p.12 (cambio de contraseña en el primer acceso); el impacto I8 del Paciente (cambia la contraseña inicial al acceder por primera vez); O41 (Aviso).
- Escenarios v1.1: ESC-03 ep. 13 y los episodios equivalentes de las otras variantes del alta (ESC-35 ep. 12, ESC-51 ep. 13 y ESC-52 ep. 12); ESC-05 ep. 1–5; ESC-36 y ESC-38 (el alta sin Síntomas también crea la cuenta).
- Análisis v1.1: §1 (WhatsApp fuera de alcance), §3 (cambio de contraseña inicial; seguridad como prioridad) y §5 zona 27 (canales adicionales).
- DECISIONES: P-30 (solo correo), P-12 (qué eventos generan aviso), D-33 (la cuenta del Paciente sigue creándose con envío por correo y cambio obligatorio), criterios técnicos del alta de Paciente del 2026-11-28 y la aprobación del 2026-11-29 (correo obligatorio porque es el canal de credenciales); P-29 (Tutor) y P-43 siguen abiertos.
- Modelo de datos: `aviso.id_estudio` admite nulo (ajuste 13).
- Guías: `docs/guias/integraciones.md` §2 (módulo 7) y §6 (la credencial real de Avisos fue rechazada el 2026-12-06).

No se consultó a `analista-requerimientos` ni se pasó por `revisor-backend` y `revisor-calidad`: el usuario no usa Claude Code (06-pacientes, 2026-11-29). La verificación se hace con la salida de tests y build que pega el usuario.

**Skills aplicadas:** `django-ninja-api` (§§5, 6, 12), `pytest-ninja`, `react-feature-ui`.

**Estado:** implementado el 2026-12-07. Pendientes: la salida de tests y build del repositorio (ver «Evidencia»), la decisión del usuario sobre el reenvío (§Decisiones) y una credencial vigente del módulo de avisos para la prueba real.

## Criterios técnicos derivados (CT, no son decisiones del PO)

**Cuándo y a quién**
1. **Momento del envío:** después del commit del alta (`transaction.on_commit`). Si la transacción se revierte (409, 422, falla de la base), el callback no se registra y no sale ningún correo.
2. **Solo altas nuevas:** el Paciente existente (decisión del 2026-11-28) no recibe credenciales nuevas, no se regenera su contraseña y no se crea otro `Aviso`.
3. **Todas las altas nuevas:** incluida la sospecha familiar asintomática (feature 6, P-01 provisorio), que también crea la cuenta del Paciente.
4. **Destinatario:** el correo de la `Persona` del Paciente (`Usuario.email`), que el alta exige (aprobación del 2026-11-29). Si el Paciente es menor, el envío al Tutor depende de P-29 y es la feature 10. **Actualización 2026-12-08:** la feature 10 envía el mismo correo en copia al Tutor del menor (`plan-tutor.md`, CT 8, pendiente de confirmación del usuario).
5. **Canal:** solo correo (P-30). `Aviso.canal = "correo"`; al módulo 7 se envía el canal `email`.

**Qué se envía**
6. **Contenido:** saludo con el nombre, usuario (el DNI, CT del 2026-11-28), contraseña inicial e instrucción de cambiarla en el primer acceso (ESC-05). Asunto: `ASUNTO_CREDENCIALES`. No incluye datos clínicos.
7. **Referencia al módulo:** `PACIENTE-<id_usuario>`, sin DNI ni nombre. Los avisos con Estudio siguen usando `EST-<id>`.
8. **Idempotencia:** clave `credenciales-paciente-<id_usuario>` (GenLab §13.5). El alta crea la cuenta una sola vez, así que la clave es única por Paciente.

**Seguridad (Análisis §3)**
9. La contraseña inicial es aleatoria (`secrets.token_urlsafe(12)`, 16 caracteres) y se guarda solo hasheada, con `debe_cambiar_contrasena=True`.
10. Solo viaja en el cuerpo del correo que se entrega al módulo 7: no se guarda en `Aviso`, no aparece en el log (`avisar` registra solo evento, referencia y error) y la respuesta de `POST /api/pacientes/` no la contiene.
11. `ResultadoAlta.contrasena_inicial` existe solo para los tests del servicio; el controller no la expone.

**Fallas del envío**
12. Si el módulo de avisos no acepta el pedido (`avisar` devuelve False: caído, rechazo, idempotencia con otro contenido) o hay un error inesperado (cualquier excepción), el alta **no** se revierte y la respuesta sigue siendo 201. Se registra en el log el id de la cuenta y la clase del error; no se crea `Aviso`.
13. Consecuencia conocida: mientras no se decida el reenvío (§Decisiones), un Paciente cuyo correo no salió no puede ingresar. Con la credencial real de Avisos rechazada (integraciones §6), hoy esto pasa con todas las altas en modo `http`.
14. «Aceptado» no es «entregado» (GenLab §13). El `Aviso` local registra la aceptación del pedido, no la entrega.

**Pantalla**
15. El aviso de éxito de `AltaPaciente.tsx` dice que el envío «quedó programado» (no que llegó). (Sustituido el 2026-12-14: hay un solo botón de alta, ver `plan-un-boton-alta-paciente.md`.) El toast de «Guardar y crear estudio» ahora también lo menciona, porque al navegar no se ve el aviso de éxito.

## Decisiones que necesito del usuario

1. **Resuelto provisoriamente el 2026-12-07: opción (a). Ver plan-reenvio-credenciales.md.** Hoy no hay manera de volver a enviarlas: la contraseña no se guarda en claro y el alta no se repite (el Paciente existente se selecciona sin cambios). Opciones:
   - (a) acción del Médico tratante que dio el alta (`POST /api/pacientes/{id}/credenciales`, alcance D-32), permitida solo mientras `debe_cambiar_contrasena=True`: genera una contraseña nueva, invalida la anterior y envía con una clave de idempotencia nueva;
   - (b) lo mismo, pero como acción del Administrativo del laboratorio central;
   - (c) un comando de gestión para el equipo técnico, sin pantalla;
   - (d) no agregar nada hasta tener la credencial vigente de Avisos y el CT de estado de envío de la fase 12 (12 §3.7).

   Cualquiera de (a) a (c) agrega una acción que las fuentes no nombran: se registraría como criterio provisorio del proyecto, no como decisión del PO.
2. **Tutor (P-29):** si el Paciente es menor, ¿las credenciales van al correo del Tutor? Se decide en la feature 10; esta feature no lo presupone. **Resuelto provisoriamente el 2026-12-08:** van al Paciente y, en copia, al Tutor (`plan-tutor.md`, CT 8; pendiente de confirmación).

## Cambios de esta iteración (2026-12-07)

| Archivo | Cambio |
|---|---|
| `pacientes/services.py` | El envío pasa a funciones con nombre: `_clave_credenciales`, `_mensaje_credenciales` y `_enviar_credenciales_iniciales`, con la constante `ASUNTO_CREDENCIALES`. Un error inesperado del envío ya no se propaga desde el `on_commit` (antes podía devolver 500 con el alta ya confirmada). Logger `pacientes`. Docstring de `dar_alta_paciente` actualizado (ya no dice «hasta la feature 9 el Paciente no puede ingresar») |
| `notificaciones/services.py` | `avisar` calcula la referencia una vez y la usa en el log: el aviso sin Estudio ya no se registra como «del estudio None». El texto del correo nunca se registra |
| `pacientes/controller.py` | Docstring del `POST`: el 201 programa el envío y una falla no cambia la respuesta |
| `pacientes/tests_credenciales.py` | Reorganizado y ampliado: de 4 a 13 tests (ver «Tests») |
| `frontend/src/pages/medico/AltaPaciente.tsx` | Toast de «Guardar y crear estudio» (sustituido el 2026-12-14 por un solo botón de alta: ver `plan-un-boton-alta-paciente.md`) |

Sin migraciones ni cambios de contrato: la respuesta de `POST /api/pacientes/` no cambia, y los tests que fijan su forma (`tests_p01.py`, `tests_sintomas.py`) siguen valiendo.

## Checklist de pasos
- [x] Lectura de fuentes (V01 p.11–12, ESC-03/05/35/51/52, Análisis §3, P-30, D-33).
- [x] `notificaciones.services.avisar` con `estudio=None` y log por referencia.
- [x] `pacientes/services.py`: envío después del commit, sin la contraseña en `Aviso` ni en el log, fallas que no revierten el alta.
- [x] Tests (`pacientes/tests_credenciales.py`).
- [x] Frontend (toast).
- [x] Documentación: este plan, `06-pacientes.md`, `12-notificaciones.md`, `plan-global-implementacion.md`, `plan-alta-paciente.md`, `DECISIONES.md` (v1.28) y `docs/guias/integraciones.md` §10.
- [ ] Salida de `poetry run python manage.py test --settings=config.test_settings` y `makemigrations --check --dry-run`.
- [ ] Salida de `npm run typecheck`, `npm run lint` y `npm run build`.
- [X] **Resuelto provisoriamente.** Decisión del usuario sobre el reenvío (§Decisiones 1).
- [ ] Prueba real con una credencial vigente del módulo de avisos.
- [ ] Recorrido manual: alta → correo → primer acceso → cambio de contraseña (ESC-03 → ESC-05).
- [ ] WBS t-3-4 sincronizado, sin cambiar responsables ni plazos.

## Tests (`pacientes/tests_credenciales.py`)

| Clase | Test | Traza |
|---|---|---|
| `CredencialesPacienteTests` | envía DNI y contraseña inicial sin Estudio; `Aviso` con `id_estudio` nulo, canal correo, sin la contraseña | ESC-03 ep. 13, P-30, ajuste 13 |
| | el Paciente usa la contraseña del correo y debe cambiarla; después la anterior deja de servir | ESC-05 |
| | la sospecha familiar asintomática también recibe credenciales | ESC-38, P-01 |
| | el Paciente existente no regenera ni reenvía | decisión 2026-11-28 |
| | la respuesta HTTP no expone la contraseña (y el correo sí salió) | Análisis §3 |
| `FallasDelEnvioTests` | Avisos caído: el alta sigue, sin `Aviso`, log con la referencia y sin la contraseña | CT 12 |
| | error inesperado: el alta sigue, log `pacientes` con la clase del error | CT 12 |
| | envío exitoso: ningún logger registra la contraseña | Análisis §3 |
| | un alta rechazada (422) no envía nada | ESC-36 |
| | una transacción revertida no envía nada | CT 1 |
| `AvisarSinEstudioTests` | `avisar(estudio=None)` registra `Aviso` con `id_estudio` nulo y referencia `PACIENTE-<id>` | 06 §1, 12 §1 |
| | misma clave y contenido: idempotente en el proveedor | GenLab §13.5 |
| | rechazo del proveedor (misma clave, otro contenido): False y sin registro | GenLab §13.5 |

Los tests de `pacientes/tests.py` que usan `contrasena_inicial` no cambian: llaman al servicio dentro de `TestCase` sin ejecutar los callbacks de `on_commit`.

## Checklist del endpoint `POST /api/pacientes/` (solo lo que cambia)
- **Contrato:** sin cambios en `AltaPacienteOut`; la contraseña sigue fuera de la respuesta.
- **Capas:** el controller no participa del envío; el servicio lo programa y `notificaciones.services.avisar` usa `obtener_cliente("avisos")`.
- **Acceso:** sin cambios (`requiere_rol(MEDICO_TRATANTE)`).
- **Transacciones:** el envío es externo y va después del commit, fuera de la transacción (como el Familiograma).
- **Errores:** ninguna falla del envío cambia el código de respuesta.
- **Privacidad:** el correo contiene DNI y contraseña inicial (lo exige ESC-03); el log y la referencia al módulo no.

## Evidencia
- Pendiente: el código se escribió sin acceso al repositorio y no se ejecutó. Hace falta la salida de los comandos de «Cómo se verifica».
- `pyflakes` sobre los archivos tocados: sin advertencias nuevas. Las de `enviar_codigo_2fa` en `notificaciones/services.py` (importaciones y variables sin usar) son anteriores y no se tocaron.

## Archivos que toca
- sistema/app/pacientes/: services.py, controller.py, tests_credenciales.py
- sistema/app/notificaciones/services.py
- sistema/frontend/src/pages/medico/AltaPaciente.tsx
- sistema/app/plans/features/pacientes/plan-credenciales-iniciales.md (este plan), sistema/app/plans/fases/06-pacientes.md, sistema/app/plans/fases/12-notificaciones.md, sistema/app/plans/plan-global-implementacion.md, sistema/app/plans/features/pacientes/plan-alta-paciente.md
- sistema/DECISIONES.md, sistema/app/docs/guias/integraciones.md

## Cómo se verifica
- Tests de la feature: `poetry run python manage.py test pacientes.tests_credenciales --settings=config.test_settings`.
- Suite completa: `poetry run python manage.py test --settings=config.test_settings`, más `makemigrations --check --dry-run --settings=config.test_settings` (debe decir «No changes detected»).
- Frontend: `npm run typecheck`, `npm run lint` y `npm run build`.
- Prueba real (cuando haya credencial vigente): alta con `INTEGRACION_AVISOS_MODO=http` y un correo del equipo; comprobar la llegada, el primer acceso y el cambio de contraseña.

## Notas
- `CONTEXTO_DOMINIO.md` no cambia: no hay decisión nueva de dominio, solo criterios técnicos.
- `sistema/app/AGENTS.md` no se tocó en esta iteración (no estaba disponible). Si tiene un criterio técnico de avisos, conviene sumar ahí el CT 12.
- Divergencia de seguimiento corregida: `plan-global-implementacion.md` daba la feature 9 por implementada con D-33 y `06-pacientes.md` la daba «sin empezar». Las dos quedan alineadas con este plan.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados (2026-12-07), sin evidencia de ejecución todavía.
- [ ] WBS compartido sincronizado (t-3-4).
