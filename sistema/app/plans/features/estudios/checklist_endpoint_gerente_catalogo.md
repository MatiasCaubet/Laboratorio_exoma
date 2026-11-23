# Checklist por endpoint — Endpoints del catálogo del Gerente médico (estudios, Fase 07)

Basado en `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`.
Endpoints: `GET /patologias/{id}/sintomas` y `POST /patologias/{id}/sintomas`.
Actor: Gerente médico (GERENTE_MEDICO).
Trazabilidad: ESC-08, ESC-09, S08 I1–I4, O11.

## Contrato
- [x] El endpoint corresponde a una operación de un **rol** del core (Gerente médico configura síntomas de una Patología, ESC-08/09).
- [x] La ruta y los nombres usan el vocabulario del LEL v3.2 (`patologias`, `sintomas`, `sctid`, `Cardinal`, `Secundario`).
- [x] La entrada usa un `Schema` explícito (`ConfigurarSintomasPatologiaIn`), no `ModelSchema` con `fields="__all__"`.
- [x] Fechas y horas usan tipos reales (no aplica, no hay fechas en este endpoint).
- [x] No se fijan en el schema validaciones que dependen de un P-xx (P-33 sobre SCTID está abierto, no se asume).
- [x] La salida no expone datos que el rol no debe ver (`SintomaPatologiaOut` solo expone `sctid`, `termino_preferido`, `tipo`).
- [x] `response={...}` declara los códigos de éxito; los errores los traducen `auth`, la validación y los handlers.

## Capas
- [x] El controller llama a un servicio (`configurar_sintomas_patologia` / `configurar_sintomas_patologia_leer`) y no contiene reglas de negocio.
- [x] El servicio recibe `actor` y datos, no `request`.
- [x] Las consultas reutilizables están en el servicio (usa `_obtener`, `SeCaracteriza.objects.filter`).
- [x] Las APIs externas no se usan en este endpoint (es operación interna del core).

## Acceso
- [x] El router tiene `auth=django_auth` (heredado del router principal).
- [x] El middleware `DebeCambiarContrasenaMiddleware` no bloquea el endpoint indebidamente (no es `/usuarios/me`, `/usuarios/logout`, etc.).
- [x] El servicio chequea el rol con `requiere_rol(actor, GERENTE_MEDICO)`, lanza `PermisoDenegado` (excepción de dominio, no `HttpError`).
- [x] Se filtra por pertenencia (la Patología pertenece al catálogo del Gerente médico); reglas CT marcadas en el código.
- [x] No se resuelve el alcance de «Estudios de mis pacientes» ni otro P-xx por suposición.

## Estados y concurrencia
- [x] Las transiciones validan el estado de origen (la Patología existe) y registran cambios en `SeCaracteriza` en la misma transacción (`@transaction.atomic`, `select_for_update` sobre `Patologia`).
- [x] No hay endpoint que modifique `estado` de Estudio directamente (este endpoint modifica `SeCaracteriza`).
- [x] Las operaciones que compiten por recursos usan `transaction.atomic` + `select_for_update` (CT-04 a CT-07).

## Errores
- [x] Los códigos son coherentes con la tabla de §7 (401, 403, 404, 422).
- [x] Los mensajes no contienen datos clínicos ni genéticos ni excepciones internas.
- [x] Se usan excepciones de `config/errores.py` (`PermisoDenegado`, `RecursoNoEncontrado`, `ErrorDeDominio`) y no `HttpError` directo en servicios.

## Tests (§12)
- [x] Caso feliz: `test_esc08_gerente_configura_sintomas_patologia` (200), `test_esc08_gerente_obtiene_sintomas_patologia` (200).
- [x] 403 por rol: `test_esc08_rol_no_gerente_no_puede_configurar` (PermisoDenegado).
- [x] 404 por recurso ajeno: `test_esc08_patologia_inexistente_recurso_no_encontrado` (RecursoNoEncontrado).
- [x] 422 por entrada inválida: validación de schema (cardinal requerido, secundarios distintos, síntomas existentes).
- [x] 409 por regla violada: no aplica (no hay regla de transición de estado).
- [x] Un test por excepción documentada: `RecursoNoEncontrado` para patología inexistente.
- [x] Los nombres de los tests llevan ESC-xx (`test_esc08_*`).
- [x] La salida real de `poetry run python manage.py test estudios` se adjunta (35 tests OK).

## Trazabilidad
- [x] Hay comentarios con ESC-xx (`ESC-08/09`), símbolo LEL (`S08 I1-I4`, `O11`) en los servicios implementados.
- [x] Los pendientes P-xx que afectan la funcionalidad están visibles (P-33 sobre SCTID no resuelto por suposición).

---

**Estado:** Completo para los endpoints del catálogo del Gerente médico.
**Revisor-backend:** APROBADO (iteración 5, V1–V14 PASA/N/A).
