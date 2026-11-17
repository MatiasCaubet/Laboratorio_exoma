# Checklist por endpoint — skill `django-ninja-api`

Para el implementador antes de pedir revisión y para `revisor-backend` como apoyo de V5, V8, V11, V12 y V14 (`sistema/app/docs/guias/revision.md`). Cada ítem remite a la sección de `../SKILL.md`.

## Contrato
- [ ] El endpoint corresponde a una operación de un **rol** del core respaldada por el análisis (no es un ítem de §9 de la skill).
- [ ] La ruta y los nombres usan el vocabulario del LEL v3.2 (§3).
- [ ] La entrada usa un `Schema` explícito, no `ModelSchema` con `fields="__all__"` (§4).
- [ ] Fechas y horas usan tipos reales, no `str` (§4).
- [ ] No se fijan en el schema validaciones que dependen de un P-xx (p. ej. el mínimo de síntomas, P-01) (§4).
- [ ] La salida no expone datos que el rol no debe ver (§4).
- [ ] `response={...}` declara los códigos de éxito; los errores los traducen `auth`, la validación y los handlers (§5, §7).

## Capas
- [ ] El controller llama a un servicio y no contiene reglas de negocio (§2, §5).
- [ ] El servicio recibe `actor` y datos, no `request` (§2).
- [ ] Las consultas reutilizables y el orden de los listados están en `queries.py` (§10).
- [ ] Las APIs externas se usan solo por `integraciones/` (§11).

## Acceso
- [ ] El router o el endpoint tiene `auth=django_auth`; sin él, `request.auth` es `None` (§6.1).
- [ ] El middleware `DebeCambiarContrasenaMiddleware` no bloquea el endpoint indebidamente (§6.1).
- [ ] El servicio chequea el rol con las constantes de `usuarios/roles.py`, iguales a modelo_datos ítem 28 / D-22, y lanza una excepción de dominio, no `HttpError` (§6.2, §6.3).
- [ ] Se filtra por pertenencia, y las reglas CT están marcadas como CT en el código (§6.4).
- [ ] No se resuelve el alcance de «Estudios de mis pacientes» ni otro P-xx por suposición (§6.4).

## Estados y concurrencia
- [ ] Las transiciones validan el estado de origen y, en el Estudio, registran `CambioDeEstado` en la misma transacción (§8).
- [ ] No hay endpoint que modifique `estado` directamente (§8).
- [ ] Las operaciones que compiten por recursos usan `transaction.atomic` + `select_for_update` (CT-04 a CT-07, toma de estudio) (§8).

## Errores
- [ ] Los códigos son coherentes con la tabla de §7 (401, 403, 404, 409, 422, 503).
- [ ] Los mensajes no contienen datos clínicos ni genéticos ni excepciones internas (§7).
- [ ] Se usan las excepciones de `config/errores.py` (PermisoDenegado, TransicionInvalida, ErrorDeDominio, RecursoNoEncontrado) y no `HttpError` directo en servicios (§7).

## Tests (§12)
- [ ] Caso feliz.
- [ ] 403 por rol.
- [ ] 404 por recurso ajeno.
- [ ] 422 por entrada inválida.
- [ ] 409 por regla violada, si aplica.
- [ ] Un test por excepción documentada (D-04).
- [ ] Los nombres de los tests llevan ESC-xx, R-xx o D-xx.
- [ ] La salida real de `poetry run python manage.py test --settings=config.test_settings` se adjunta para los revisores.

## Trazabilidad
- [ ] Hay comentarios con ESC-xx, símbolo LEL o D-xx en las reglas implementadas.
- [ ] Los pendientes P-xx que afectan la funcionalidad están visibles en el plan o en el docstring del servicio.
