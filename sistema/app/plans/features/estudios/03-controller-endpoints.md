# Plan — Controller: endpoints Ninja (estudios)

**Fase:** 07

**Objetivo:** Exponer endpoints Ninja del módulo estudios: `POST /estudios/` (alta de estudio), `GET /estudios/` (listado con filtros, "estudios de mis pacientes"), `GET /estudios/{id}` (detalle), `GET /estudios/administrativo` (listado completo para Administrativo), `GET /estudios/patologias/` (catálogo de patologías). Trazados a ESC-06, ESC-29, D-15, R-01, S02. Sin endpoints para actores pendientes (P-02, P-10, P-17, P-18) — django-ninja-api §9.

**Análisis:** `controller.py` (1-15) solo tiene `sintomas_router` con `GET /` (proxy SNOMED). `estudios_router` declarado sin endpoints. `config/api.py:45` registra `/estudios/`. No hay endpoint de alta ni listado.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (controller, endpoints, checklist_endpoint.md), `ninja-react-contract` (sincronizar con frontend), `api-error-handling` (códigos HTTP).

**Estado:** completado

## Checklist de pasos

### Backend — Controller (`sistema/app/estudios/controller.py`)
- [x] `POST /` → `201 EstudioOut`, body `AltaEstudioIn`, auth `django_auth`, llama `services.dar_alta_estudio(actor=request.auth, ...)`. Trazado R-01/S02 I2.
- [x] `GET /` → lista `EstudioListOut`, query params opcionales `estado`, `patologia`; paginación `PageNumberPagination page_size=20` (CT, django-ninja-api §10). Filtro por pertenencia según rol (D-15 alcance pendiente).
- [x] `GET /{id_estudio}` → `200 EstudioOut`, 404 si no existe o es ajeno (no revelar existencia, CT).
- [x] `GET /administrativo` → lista paginada `EstudioPageOut` con filtro opcional por `estado`. Solo ADMINISTRATIVO. Usa `services.listar_estudios`.
- [x] `POST /patologias/{id_patologia}/sintomas` — Gerente médico configura síntomas (cardinal + secundarios) de una Patología. Usa `services.configurar_sintomas_patologia`. Trazado ESC-08/09, S08.
- [x] `GET /patologias/{id_patologia}/sintomas` — Gerente médico lee síntomas de una Patología. Usa `services.configurar_sintomas_patologia_leer`. Trazado ESC-08/09, S08.
- [x] `GET /patologias/` — Lista catálogo de patologías. Médico tratante y Gerente médico. Usa `services.listar_patologias`.

### Backend — Tests (`sistema/app/estudios/tests.py`)
- [x] `test_esc06_dar_alta_estudio_exitoso`: médico tratante, paciente válido, patologías → 201, estudio en Creado, genes obligatorios sincronizados.
- [x] `test_r01_rol_no_medico_no_puede_dar_alta_403`: paciente/administrativo → 403.
- [x] `test_esc29_listado_estudios_medico`: listado filtrado por pertenencia.
- [x] `test_422_entrada_invalida_alta`: payload inválido → 422.
- [x] `test_404_estudio_no_encontrado_404`: id inexistente → 404.
- [x] `test_esc68_patologia_sin_cardinal_rechazada`: patología sin síntoma cardinal → ErrorDeDominio (CT-02).
- [x] `test_gen_compartido_no_se_puede_quitar_ct02`: gen obligatorio para 2 patologías no se puede agregar como adicional.
- [x] `test_esc08_gerente_configura_sintomas_patologia`: gerente configura síntomas → 200.
- [x] `test_esc08_gerente_obtiene_sintomas_patologia`: gerente lee síntomas → 200.
- [x] `test_esc08_rol_no_gerente_no_puede_configurar`: rol no gerente → PermisoDenegado.
- [x] `test_esc08_patologia_inexistente_recurso_no_encontrado`: patología inexistente → RecursoNoEncontrado.
- [x] `test_transicion_por_pagar_a_turno_sacado_D28`: transición válida POR_PAGAR → TURNO_SACADO (D-28).
- [x] `test_esc67_desactivar_hallazgos_secundarios`: desactivar hallazgos secundarios (ESC-67).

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
- [x] Documentación e índice global actualizados con evidencia (`informe_revisor-backend_iteracion5.md`, `checklist_endpoint_gerente_catalogo.md`).
- [x] WBS compartido sincronizado (t-3-5), sin cambiar responsables ni plazos.

---
