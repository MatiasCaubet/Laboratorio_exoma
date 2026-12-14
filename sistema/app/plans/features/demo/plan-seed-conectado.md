# Plan — Feature Seed de la demo conectado a los módulos reales

**Fase:** transversal (seed de demostración; antecedente `plan-seed-demo.md`)

**Objetivo:** que `cargar_demo` no fuerce ningún stub y que los escenarios con nombre pasen por los módulos reales; donde no hay API, un dato simulado que no afecte el flujo real. Los correos van a la casilla de prueba del grupo.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-14. Ninguna regla impide crear solicitudes de obra social y su decisión por las URL de simulación (D-25/P-60), programar el retiro a futuro en FedEx (D-24), enviar los avisos (D-43, D-46, D-50) ni conservar los simuladores sin API (R-05, P-02, P-03, P-16). Tensiones: idempotencia de cargas repetidas (P-76 nuevo), fecha de hoy en los módulos (P-58) y lotes pasados fuera de la consulta a FedEx.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (servicios, integraciones fuera de transacciones, tests).

**Estado:** aprobado (revisor-backend iteración 2 y revisor-calidad iteración 2, 2026-12-14).

## Decisiones (instrucción del usuario del 2026-12-14)
- Escenarios reales; la historia del tablero queda local.
- Sin API (Ministerio, Facility, bot): simulador interno, sin presentarlo como sistema externo.
- Correos de personal, Pacientes de los escenarios y Tutores: alias `notificacionesgrupo04+<etiqueta>@gmail.com`.

## Checklist de pasos
- [x] `demo/externos.py`: `catalogo_externo` (lecturas antes de la transacción) y `conectar` (después del commit).
- [x] `demo/constructor.py`: correos con alias, Tutor del menor, solicitudes y retiros futuros pendientes, avisos pendientes.
- [x] `demo/escenarios.py`: avisos por tipo (plazo vencido, remuestreo, inutilizable, datos crudos, informe).
- [x] `cargar_demo.py`: sin `STUBS`, catálogos reales, SNOMED confirmado, `conectar` en `_despues`.
- [x] `demo/datos.py`: sin catálogos del stub; `CASILLA_DEMO` y `correo()`.
- [x] Tests: `demo/tests.py` sin forzar modos, verifica conexión con los stubs de `test_settings`.
- [x] Documentación: DECISIONES v1.41 (aclaración, «Datos de demostración», P-76), app/AGENTS v1.48, `GUIA_DEMO.md`.
- [x] Corrección de la revisión 1 (`revisor-backend`): decisiones históricas de obra social sin aviso (`avisar=False`) y aviso de la vigente con clave de la demo; SNOMED y obras sociales leídos antes de la transacción; test con `captureOnCommitCallbacks`; retiro FedEx incierto; fecha P-58 del core; retiros pasados sin URL.
- [x] Revisión: `revisor-backend` APROBADO (iteración 2) y `revisor-calidad` APROBADO (iteración 2). Suite completa: 1387 OK (16 omitidos).

## Archivos que toca
- `sistema/app/demo/externos.py` (nuevo), `constructor.py`, `escenarios.py`, `datos.py`, `tests.py`, `management/commands/cargar_demo.py`
- `sistema/DECISIONES.md`, `sistema/app/AGENTS.md`, `sistema/app/docs/demo/GUIA_DEMO.md`

## Cómo se verifica
- Tests: `poetry run python manage.py test demo --settings=config.test_settings`.
- SNOMED real confirma los 21 SCTID del catálogo de demo (prueba del 2026-12-14).
- Carga real: requiere una base local vacía; no se corrió sobre la base actual del usuario.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido: sincronización pendiente.
