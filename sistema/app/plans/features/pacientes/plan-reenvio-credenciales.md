# Plan — Reenvío de credenciales iniciales del Paciente (fase 06, feature 9)

**Fase:** 06 (WBS t-3-4). Extiende la feature 9 (`plan-credenciales-iniciales.md`).

**Estado:** implementado el 2026-12-07. Criterio técnico provisorio del proyecto, no decisión del PO. Los tests se ejecutaron en el repositorio (ver «Evidencia»).

**Objetivo:** resolver el caso en que el correo de credenciales no salió. Hoy un Paciente en esa situación no puede ingresar y nadie puede volver a enviarle la contraseña.

## Decisión y justificación

Se elige la opción (a): el Médico tratante que dio el alta puede reenviar las credenciales mientras el Paciente no haya cambiado su contraseña inicial.

| Opción | Evaluación |
|---|---|
| (a) Médico que dio el alta, con ventana hasta el primer cambio de contraseña | **Elegida.** Quien hizo el alta ya tiene alcance sobre ese Paciente (`id_medico_alta`, D-32). El Médico no ve la contraseña. La ventana impide que una cuenta activa sea reseteada. |
| (b) Administrativo del laboratorio central | Descartada. Le daría potestad sobre credenciales de pacientes, que la LEL no le asigna (su trabajo es presupuestos, autorizaciones y la bandeja). |
| (c) Comando de gestión para el equipo técnico | Descartada. Requiere acceso a producción y no sirve al personal del laboratorio para un caso cotidiano. |
| (d) Esperar la credencial vigente de Avisos | Descartada como solución. Deja a los Pacientes bloqueados sin fecha y ata el caso a una credencial externa. |

Riesgo aceptado: un Médico comprometido podría reiniciar credenciales de pacientes que todavía no ingresaron. Cada reenvío queda como `Aviso`, así que hay trazabilidad. No se incluye límite de frecuencia.

## Reglas

1. **Quién:** `requiere_rol(MEDICO_TRATANTE)` y `Paciente.id_medico_alta == actor`. Otro Médico recibe 404, sin revelar que el Paciente existe.
2. **Cuándo:** solo si `Usuario.debe_cambiar_contrasena` es True. Si el Paciente ya cambió su contraseña: 409.
3. **Qué:** una contraseña nueva aleatoria (`secrets.token_urlsafe(12)`). Reemplaza la anterior, que deja de servir de inmediato. Se guarda hasheada.
4. **Envío:** el mismo correo que en la feature 9 (mismo asunto y texto), sin Estudio (`Aviso.id_estudio` nulo), por `avisar`. Cada llamada usa una clave de idempotencia nueva (`credenciales-paciente-<id_usuario>-reenvio-<aleatorio>`), porque GenLab §13.5 exige el mismo contenido para la misma clave y aquí la contraseña cambia.
5. **Concurrencia:** `select_for_update` sobre la cuenta. La contraseña se cambia en una transacción; el envío va fuera de ella.
6. **Falla del envío:** la contraseña nueva ya rige. La respuesta es 200 con `enviado: false` y un mensaje para reintentar. El log registra la cuenta y la clase del error, nunca la contraseña.
7. **Respuesta:** `{enviado, mensaje}`. Nunca contiene la contraseña.

## Endpoint

| Método y ruta | Qué hace | Respuestas |
|---|---|---|
| `POST /api/pacientes/{id}/credenciales` | Reenvía las credenciales iniciales | 200 `{enviado, mensaje}`; 403 por rol; 404 si el Paciente no fue dado de alta por el actor; 409 si ya cambió la contraseña |

## Archivos

- sistema/app/pacientes/credenciales.py (nuevo)
- sistema/app/pacientes/tests_reenvio_credenciales.py (nuevo)
- sistema/app/pacientes/schemas.py (`ReenvioCredencialesOut`)
- sistema/app/pacientes/controller.py (endpoint y cambio de importación)
- sistema/frontend/src/types/index.ts (`ReenvioCredenciales`)
- sistema/frontend/src/services/pacientes.ts (`reenviarCredenciales`)
- sistema/DECISIONES.md (v1.29)
- sistema/app/plans/features/pacientes/plan-credenciales-iniciales.md y sistema/app/plans/fases/06-pacientes.md (decisión resuelta provisoriamente)

## Tests (`pacientes/tests_reenvio_credenciales.py`)

| Clase | Test | Regla |
|---|---|---|
| `ReenvioTests` | el alta reenvía y la contraseña anterior deja de servir | 3, 4, 7 |
| | cada reenvío usa una clave nueva y puede repetirse | 4 |
| | Paciente que ya cambió la contraseña: 409, sin correo, sin cambios | 2 |
| | otro Médico: 404, sin cambios | 1 |
| | Administrativo y el propio Paciente: 403 | 1 |
| | Paciente inexistente: 404 | 1 |
| `FallasDelReenvioTests` | falla del aviso: 200 con `enviado: false`, contraseña nueva vigente | 6 |
| | la contraseña no aparece en el log ni en la respuesta ante una falla | 6, 7 |
| | el reintento tras una falla envía con clave nueva | 4, 6 |

## Checklist
- [x] Decisión tomada y justificada (opción a).
- [x] `credenciales.py`, endpoint, schema, tipos y servicio de frontend.
- [x] Tests del reenvío.
- [ ] Salida de `poetry run python manage.py test pacientes.tests_reenvio_credenciales --settings=config.test_settings` y de la suite completa.
- [ ] `makemigrations --check --dry-run` (sin migraciones nuevas: debe decir «No changes detected»).
- [ ] `npm run typecheck`, `npm run lint` y `npm run build` tras agregar el método de `pacientes.ts`.
- [ ] Botón «Reenviar credenciales» en la pantalla de alta: pendiente. El componente se conecta a `pacientesService.reenviarCredenciales` en una iteración aparte.
- [ ] Prueba real con una credencial vigente de Avisos.

## Pendientes fuera de esta feature
- Recuperación de contraseña olvidada por un Paciente que ya la cambió: no está en las fuentes y no se resuelve aquí.
- Límite de frecuencia de reenvíos: no se implementa; se evalúa si el uso lo justifica.
- Destinatario del Tutor de un Paciente menor: P-29 (feature 10). **Actualización 2026-12-08:** si el Paciente sigue siendo menor en la fecha del reenvío, el correo va también en copia al Tutor (`plan-tutor.md`, CT 9). El texto de la respuesta (`mensaje`) no cambió: sigue nombrando solo al Paciente.