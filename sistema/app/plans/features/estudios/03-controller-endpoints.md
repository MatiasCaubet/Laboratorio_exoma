# Plan — Controller: endpoints Ninja (estudios)

**Fase:** 07

**Objetivo:** Exponer endpoints Ninja del módulo estudios: `POST /estudios/` (alta de estudio), `GET /estudios/` (listado con filtros, "estudios de mis pacientes"), `GET /estudios/{id}` (detalle). Trazados a ESC-06, ESC-29, D-15, R-01, S02. Sin endpoints para actores pendientes (P-02, P-10, P-17, P-18) — django-ninja-api §9.

**Análisis:** `controller.py` (1-15) solo tiene `sintomas_router` con `GET /` (proxy SNOMED). `estudios_router` declarado sin endpoints. `config/api.py:45` registra `/estudios/`. No hay endpoint de alta ni listado.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (controller, endpoints, checklist_endpoint.md), `ninja-react-contract` (sincronizar con frontend), `api-error-handling` (códigos HTTP).

**Estado:** completado

## Checklist de pasos

### Backend — Controller (`sistema/app/estudios/controller.py`)
- [ ] `POST /` → `201 EstudioOut`, body `AltaEstudioIn`, auth `django_auth`, llama `services.dar_alta_estudio(actor=request.auth, ...)`. Trazado R-01/S02 I2.
- [ ] `GET /` → lista `EstudioListOut`, query params opcionales `estado`, `paciente`, `patologia`; paginación `PageNumberPagination page_size=20` (CT, django-ninja-api §10). Filtro por pertenencia según rol (D-15 alcance pendiente).
- [ ] `GET /{id_estudio}` → `200 EstudioOut`, 404 si no existe o es ajeno (no revelar existencia, CT).

### Backend — Tests (`sistema/app/estudios/tests.py`)
- [ ] `test_esc06_dar_alta_estudio_exitoso`: médico tratante, paciente válido, patologías → 201, estudio en Creado, genes obligatorios sincronizados.
- [ ] `test_r01_rol_no_medico_no_puede_dar_alta_403`: paciente/administrativo → 403.
- [ ] `test_esc29_listado_estudios_medico`: listado filtrado por pertenencia.
- [ ] `test_422_entrada_invalida_alta`: payload inválido → 422.
- [ ] `test_404_estudio_no_encontrado_404`: id inexistente → 404.

## Archivos que toca
- `sistema/app/estudios/controller.py` (modificar)
- `sistema/app/estudios/schemas.py` (schemas del plan 01)
- `sistema/app/estudios/services.py` (servicios del plan 02)
- `sistema/app/estudios/tests.py` (modificar, agregar tests de endpoint)

## Cómo se verifica
- `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo por endpoint (feliz, 401, 403, 404, 422, 409).
- `ninja.testing.TestClient` sobre el router (no muta config.api).
- `revisor-backend` → `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

## Notas
- `POST /estudios/` no existe hoy.
- No usar `PATCH /estudios/{id}` con campo `estado` (django-ninja-api §9 antipatrones).
- No se expone endpoint para actores pendientes (P-02, P-10, P-17, P-18).

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.

---
