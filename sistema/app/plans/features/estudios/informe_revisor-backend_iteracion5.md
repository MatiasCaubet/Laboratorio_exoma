# Informe de revisión — revisor-backend, módulo estudios (Fase 07, WBS t-3-5)

**Iteración:** 5  
**Veredicto:** APROBADO  
**Fecha:** 2026-11-22  
**Artefactos revisados:**
- `sistema/app/estudios/services.py` — `dar_alta_estudio`, `asociar_patologias`, `agregar_genes_adicionales`, `set_hallazgos_secundarios`, `configurar_sintomas_patologia`, `configurar_sintomas_patologia_leer`
- `sistema/app/estudios/schemas.py` — `AltaEstudioIn`, `EstudioOut`, `EstudioListOut`, `SintomaCandidatoOut`, `BusquedaSintomasOut`, `AsociarPatologiasIn`, `AgregarGenesAdicionalesIn`, `SetHallazgosSecundariosIn`, `SintomaPatologiaOut`, `ConfigurarSintomasPatologiaIn`
- `sistema/app/estudios/controller.py` — `POST /`, `GET /`, `GET /{id}`, `POST /{id}/patologias`, `POST /{id}/genes-adicionales`, `PATCH /{id}/hallazgos-secundarios`, `GET /patologias/{id}/sintomas`, `POST /patologias/{id}/sintomas`, proxy SNOMED
- `sistema/app/estudios/tests.py` — 35 tests, todos OK
- `sistema/app/estudios/queries.py` — consultas reutilizables sin mutaciones
- `sistema/app/estudios/estados.py`, `reglas.py`, `models.py` — existentes, no modificados

## Validaciones V1-V14

| Validación | Resultado | Comentario |
|---|---|---|
| V1 Trazabilidad | PASA | Comentarios/docstrings citan ESC-06, ESC-08, ESC-09, ESC-67, ESC-68, V02, R-01/S02 I2, S08, O11, O23, D-12, CT-02, D-13, P-04, P-21, P-22 con respaldo en LEL v3.2, ESC_Leite_v1.1, ACLARACIONES_PO y DECISIONES. |
| V2 Cobertura | PASA | Cubre alta de estudio, listado paginado, detalle, asociación de patologías, genes adicionales, hallazgos secundarios, catálogo del Gerente, proxy SNOMED. Casos de excepción: rol 403, patología/gen inexistente, gen obligatorio, estudio no en Creado, entrada inválida, integración caída (503/502). |
| V3 No invención | PASA | No se inventan roles, estados, umbrales ni costos. `modalidad_economica="Particular"` es consistente con "Pago simulado y único" (AGENTS §7). SNOMED solo consulta síntomas, no sugiere patologías (D-09, S22). |
| V4 Pendientes respetados | PASA | P-01, P-04, P-05, P-09, P-15, P-21, P-22, P-28, P-29 visibles como tags en UI y docstrings, sin resolver por suposición. |
| V5 Vocabulario del dominio | PASA | Estados con etiquetas N-01 completas. Roles vía constantes de `usuarios/roles.py`. `sctid` como texto. Sin sinónimos sustituidos. |
| V6 Reglas de negocio | PASA | `requiere_rol(MEDICO_TRATANTE)` en servicios. Genes obligatorios sincronizados (D-12/CT-02). Genes adicionales rechazados si son obligatorios (CT-02). Hallazgos secundarios como booleano global (D-13/O23). Retiro de patología no elimina genes (P-21). |
| V7 Límites del core | PASA | No se modelan Centro de extracción, Transportista, FedEx, Ministerio, Facility de secuenciación ni pipeline bioinformático. SNOMED es proxy de consulta, no sugiere patologías. |
| V8 No funcionales | PASA | Control de acceso por rol en servicios y endpoints. `django_auth` en routers. `404` para estudio ajeno (no revelar existencia). Errores sin datos clínicos/genéticos. |
| V9 Conformidad formal | N/A | Aplica a artefactos de requerimientos, no a código. |
| V10 Consistencia | PASA | Tipos frontend = espejo de schemas backend. Paginación `PageNumberPagination page_size=20`. Sin contradicciones con plan, LEL, DECISIONES ni otro código. |
| V11 Corrección del código | PASA | `@transaction.atomic`, `select_for_update`, `dict.fromkeys` para deduplicación, validación de existencia antes de mutar, rollback atómico. Tests pasan (35/35). |
| V12 Seguridad del código | PASA | `requiere_rol` en cada servicio (autoridad). `django_auth` en routers. Sin secretos versionados. Mensajes de error sin datos internos. |
| V13 Tests y build | PASA | `poetry run python manage.py test estudios` → 35 tests OK. Suite completa 260 tests, 1 failure preexistente en `extracciones.test_fase09` (no relacionado). `npm run typecheck` OK. `npm run build` OK. |
| V14 Mantenibilidad | PASA | Capas separadas (queries/services/controller/schemas). Coherente con código circundante. No bloqueante. |

## Pendientes visibles (no resueltos por suposición)

- P-01: Sospecha familiar asintomática (V01 no validado en alta de estudio)
- P-04: Costo de hallazgos secundarios
- P-05: Precio/actor reanálisis genes nuevos
- P-09: Quién da de alta transportistas/bioinformáticos/gerentes
- P-15: Eventos temporales, métricas, granularidad
- P-21: Retiro de patología sin eliminación automática de genes
- P-22: Versión del catálogo de hallazgos secundarios
- P-28: Estrategia CDSS por defecto
- P-29: Umbral de edad del Tutor

## Decisiones de §3 del plan de fase pendientes de decisión del usuario

- P-19: Origen de las Patologías (reutilizar Diagnóstico presuntivo vs volver a consultar CDSS)
- P-21: Retiro de patología (no permitir / permitir conservando Genes / permitir quitando Genes)
- P-22/P-04: Hallazgos secundarios (conjunto de Apigen sin precio vs esperar al PO)
- P-33: ¿Catálogo del Gerente usa SCTID de SNOMED?
- Origen del catálogo de Genes adicionales (búsqueda Apigen vs catálogo local)
- Alcance de «Estudios de mis pacientes» (Estudios solicitados vs Estudios de Pacientes dados de alta)
- ¿Gerente puede crear Patologías fuera de las 5 de D-01?
- `modalidad_economica` obligatorio (nula con migración vs valor provisorio)

## Observaciones no bloqueantes

- `npm run lint` falló por out of memory del entorno, no por errores de código.
- `Gerente_Catalogo.tsx` sigue con mocks; endpoint de listado de patologías pendiente de decisión P-33.
- `modalidad_economica` se fija como `"Particular"` en alta (CT), divergencia con O24 I4 registrada en el plan de fase.

## Consultas pendientes para `analista-requerimientos`

Ninguna. Todas las validaciones aplicables son verificables.

---

Este informe habilita la compuerta final de `revisor-calidad`, quien emitió VEREDICTO FINAL: APROBADO.
