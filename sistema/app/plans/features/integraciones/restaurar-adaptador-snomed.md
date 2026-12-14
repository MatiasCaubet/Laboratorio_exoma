# Plan — Feature Restaurar el adaptador SNOMED

**Fase:** 03

**Objetivo:** que `GET /api/sintomas/` (proxy del Médico tratante, ESC-03 ep. 3, S13 I1, D-09) vuelva a responder. Daba 500 por `ModuleNotFoundError: integraciones.snomed`. La regla `snomed/` de `sistema/app/.gitignore`, pensada para los datos RF2, también ignoraba `integraciones/snomed/`, así que el adaptador nunca se versionó y sus tests quedaron con `@skip`.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-24.
- **Firme:** S13 I1/I2 y ESC-03 ep. 3–4. SNOMED proporciona Síntomas estandarizados al Médico tratante, que elige entre los candidatos.
- **Aclaración del proyecto (D-09, D-10, PO-20261021 §1):** SNOMED no sugiere Patologías. Eso le corresponde a S22/CDSS (D-23, P-19).
- **Criterio técnico (no PO):** se muestra `termino_preferido` (RN07); `origen` coloquial no es término oficial (SEM-02); `sctid` es texto (RN04); se conservan `sctid` y `publicacion`.
- El adaptador no filtra, no valida V01, no persiste y no interpreta negaciones (no documentadas).
- **Pendientes visibles:** P-33 (identidad de Síntomas entre el catálogo del Gerente médico, SNOMED y CDSS), P-19, P-28, P-01 y zona 26 (paginación: API-15 no pagina).

**Skills aplicadas:** `.claude/skills/django-ninja-api/` §11 (integraciones: stub/HTTP, `simulado`, errores 503/502). No cambia endpoints, schemas ni servicios.

**Estado:** aprobado (2026-11-24: revisor-backend APROBADO en la iteración 1, revisor-calidad APROBADO en la iteración 1)

## Checklist de pasos
- [x] `sistema/app/.gitignore`: `snomed/` → `/snomed/` (ignora solo los datos RF2 en la raíz de `app`).
- [x] `integraciones/snomed/protocolo.py`: constantes que usa `estudios/services.py::buscar_sintomas`, dataclasses y `Protocol`.
- [x] `integraciones/snomed/cliente_http.py`: `GET {url}/sintomas?q=&limite=` con `X-API-Key` y `x-region` (extra `REGION`, por defecto `us-east-1`), un reintento de lectura y `sctid` normalizado a texto.
- [x] `integraciones/snomed/stub.py`: determinista, con `simulado=True` y estrategias `exacta`/`prefijo`, sin términos coloquiales ni patologías.
- [x] `integraciones/tests.py`: sin los `@skip` de SNOMED y con `SnomedTests` completo.
- [x] Revisión: `revisor-backend` APROBADO (iteración 1; se aplicaron sus 2 observaciones menores) y `revisor-calidad` APROBADO (iteración 1).

## Archivos que toca
- `sistema/app/.gitignore`
- `sistema/app/integraciones/snomed/__init__.py`, `protocolo.py`, `cliente_http.py`, `stub.py` (nuevos)
- `sistema/app/integraciones/tests.py`

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings`. Resultado: 320 tests OK (3 saltados ajenos a SNOMED).
- Checklist: no aplica, porque no hay endpoints nuevos ni modificados. Los tests del proxy en `estudios/tests.py::ProxySintomasApiTests` vuelven a correr.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

## Notas
- La clave va solo en el `.env` local (`INTEGRACION_SNOMED_KEY`), nunca en código, tests ni planes (regla del 2026-11-19).
- El 2026-11-24, la clave aportada recibió 401 de la API real en las dos bases del contrato. Hay que confirmarla con el equipo de la API.
- Las variables de entorno no cambian. El registro de `integraciones/__init__.py` ya tenía la URL por defecto, el alias `SNOMED_API_KEY` y el extra `REGION`.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
