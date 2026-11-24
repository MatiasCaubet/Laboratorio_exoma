# Plan — Tests del módulo estudios

**Fase:** 07

**Objetivo:** Cobertura de tests para el módulo estudios: servicios de alta, transiciones, reglas de genes obligatorios, y endpoints Ninja (alta, listado, detalle). Trazados a ESC-06, ESC-29, D-12, D-16, D-28, R-01, P-01, P-21, ESC-67.

**Análisis:** `tests.py` (1-121) tiene `DominioTests` (estado e historial atómicos, valores estado y auditoría, D-12 cardinal+genes+variantes) y `ProxySintomasApiTests` (ESC-03, 401, 403, 422, 503, 502). No hay tests de alta de estudio ni de endpoints de estudios (no existen endpoints).

**Skills aplicadas:** `pytest-ninja` (TestCase + TestClient), `.claude/skills/django-ninja-api/` §12 tests.

**Estado:** completado

## Checklist de pasos

### Backend — Tests (`sistema/app/estudios/tests.py`)
- [x] `test_dar_alta_estudio_exitoso`: médico tratante, paciente válido, patologías → estudio en Creado, genes obligatorios sincronizados.
- [x] `test_dar_alta_estudio_rol_no_medico_403`: paciente/administrativo → PermisoDenegado.
- [x] `test_genes_obligatorios_no_se_quedan_D12`: intentar quitar gen obligatorio → ErrorDeDominio.
- [x] `test_transicion_por_pagar_a_turno_sacado_D28`: transición POR_PAGAR → TURNO_SACADO (D-28, habilitación vigente).
- [x] `test_estado_integridad_auditoria`: CambioDeEstado creado en cada transición (ya existe, verificar que siga pasando).
- [x] `test_buscar_sintomas_503_integracion_caida`: ya existe, verificar que sigue pasando.
- [x] `test_esc06_post_alta_estudio_201`: endpoint POST /estudios/ → 201.
- [x] `test_r01_post_alta_rol_no_medico_403`: endpoint rol no médico → 403.
- [x] `test_422_post_alta_payload_invalido`: payload inválido → 422.
- [x] `test_esc29_get_listado_estudios_medico`: listado paginado → 200.
- [x] `test_404_get_detalle_estudio_ajeno`: estudio ajeno → 404.
- [x] `test_esc68_patologia_sin_cardinal_rechazada`: patología sin síntoma cardinal → ErrorDeDominio (CT-02).
- [x] `test_gen_compartido_no_se_puede_quitar_ct02`: gen obligatorio para 2 patologías no se puede agregar como adicional.
- [x] `test_esc67_desactivar_hallazgos_secundarios`: ESC-67 desactivar hallazgos secundarios conserva genes obligatorios.

## Archivos que toca
- `sistema/app/estudios/tests.py` (modificar, agregar tests)

## Cómo se verifica
- `poetry run python manage.py test estudios --settings=config.test_settings`.
- Mínimo por endpoint: feliz, 403, 404, 422, 409, excepción documentada (pytest-ninja §2).
- `revisor-backend` → `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

## Notas
- No usar pytest (proyecto usa django.test.TestCase + ninja.testing.TestClient).
- Tests de servicios no mutan config.api (TestClient sobre router).
- Pendientes P-xx visibles en docstrings, no resueltos por suposición.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (`informe_revisor-backend_iteracion5.md`, `checklist_endpoint_gerente_catalogo.md`).
- [x] WBS compartido sincronizado (t-3-5), sin cambiar responsables ni plazos.

---
