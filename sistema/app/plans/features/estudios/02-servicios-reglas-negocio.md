# Plan — Servicios: reglas de negocio (estudios)

**Fase:** 07

**Objetivo:** Implementar `dar_alta_estudio` y los servicios de asociación patología/genes/hallazgos secundarios en `sistema/app/estudios/services.py`, con reglas de dominio: solo Médico tratante da de alta (R-01/S02 I2), V01 (síntoma cardinal o dos secundarios, tensión abierta P-01), genes obligatorios de patologías incluidas (D-12/CT-02), genes adicionales opcionales, hallazgos secundarios como solicitud global (D-13/P-04/P-22), retiro de patología sin eliminación automática (P-21), diagnóstico presuntivo no definitivo (O38/D-10/P-19).

**Análisis:** `services.py` (1-159) tiene primitivas (`tomar_estudio`, `registrar_variante`, `configurar_sintomas_patologia`, `_sincronizar_genes_obligatorios`, `_quitar_gen_adicional`, `buscar_sintomas`) pero **no tiene `dar_alta_estudio`** (búsqueda en `sistema/app/` devolvió "No matches found"). Las primitivas `_sincronizar_genes_obligatorios` (líneas 100-110) y `_quitar_gen_adicional` (líneas 113-122) ya implementan CT-02/D-12 y pueden reutilizarse. Pendientes visibles: P-01, P-04, P-05, P-21, P-22, P-28, P-29.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (services, transacciones, errores), `pytest-ninja` (tests de servicios).

**Estado:** completado

## Checklist de pasos

### Backend — Services (`sistema/app/estudios/services.py`)
- [x] `dar_alta_estudio(*, actor, id_paciente, patologias: list[int], genes_adicionales: list[int] = [], solicita_hallazgos_secundarios: bool = False) -> Estudio`:
  - [x] `requiere_rol(actor, MEDICO_TRATANTE)` (R-01/S02 I2).
  - [x] Valida `Paciente` existe (pertenencia D-15 pendiente de alcance: no resolver por suposición).
  - [x] `@transaction.atomic`: crea `Estudio(estado=Creado, id_usuario=actor, id_paciente=...)`.
  - [x] Crea `Investiga` para cada `patologias`.
  - [x] Invoca `_sincronizar_genes_obligatorios(id_estudio)` (CT-02/D-12): genes de `SeAsocia` de esas patologías → `Incluye` con `agregado_por_medico=False`.
  - [x] Agrega `genes_adicionales` a `Incluye` con `agregado_por_medico=True`, solo si no son obligatorios ya (CT-02).
  - [x] Setea `solicita_hallazgos_secundarios`.
  - [x] No valida V01 en este servicio (P-01 abierto: tensión sospecha familiar asintomática).
  - [x] No elimina genes ni patologías: retiro de patología sigue P-21.
  - [x] Comentarios de trazabilidad con ESC-xx, símbolo LEL o D-xx.
- [x] `asociar_patologias(*, actor, id_estudio, patologias: list[int])`: solo si estudio en `Creado`; re-sincroniza genes obligatorios.
- [x] `agregar_genes_adicionales(*, actor, id_estudio, genes: list[int])`: rechaza si el gen es obligatorio para una patología del estudio (CT-02).
- [x] `set_hallazgos_secundarios(*, actor, id_estudio, solicita: bool)` — ESC-67: desactivar conserva genes obligatorios.
- [x] Endpoint `POST /patologias/{id}/sintomas` y `GET /patologias/{id}/sintomas` para el catálogo del Gerente médico (usa `configurar_sintomas_patologia` / `configurar_sintomas_patologia_leer`).

### Modelo — Campo hallazgos secundarios (divergencia 2 fase 07)
- [x] `Incluye.es_hallazgo_secundario` (BooleanField, default=False) — CT para que ESC-67 pueda retirar genes de hallazgos secundarios con seguridad. Migración `0008_incluye_es_hallazgo_secundario`.

## Archivos que toca
- `sistema/app/estudios/services.py` (modificar)
- `sistema/app/estudios/schemas.py` (usar schemas del plan 01)
- `sistema/app/estudios/models.py` (campo `es_hallazgo_secundario`)
- `sistema/app/estudios/migrations/0008_incluye_es_hallazgo_secundario.py` (nuevo)

## Cómo se verifica
- Tests `test_dar_alta_estudio_medico_tratante_solo`, `test_genes_obligatorios_sincronizados_D12`, `test_gen_adicional_no_obligatorio`, `test_paciente_no_puede_dar_alta_403`.
- Test `test_esc67_desactivar_hallazgos_secundarios` (ESC-67).
- `revisor-backend` → `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

## Notas
- `dar_alta_estudio` no existe hoy (verificado en services.py líneas 1-159).
- V01 no se valida aquí (pendiente P-01, no asumir).
- P-21 (retiro de patología) no se resuelve: no eliminar genes automáticamente.
- Campo `es_hallazgo_secundario` en `Incluye` permite a futuro distinguir genes de hallazgos secundarios (población pendiente en fase 11/Apigen).

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (`informe_revisor-backend_iteracion5.md`, `checklist_endpoint_gerente_catalogo.md`).
- [x] WBS compartido sincronizado (t-3-5), sin cambiar responsables ni plazos.

---
