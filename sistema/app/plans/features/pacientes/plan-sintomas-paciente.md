# Plan — Síntomas del Paciente en el alta (Feature 2 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** que `POST /api/pacientes/` reciba los Síntomas que el Médico tratante eligió en el buscador de SNOMED, los confirme contra SNOMED cuando todavía no están en el catálogo local (P-33) y los guarde como `Presentar` en la misma transacción del alta. Conecta el `BuscadorSintomas` de `AltaPaciente.tsx`, que hasta ahora no enviaba nada.

**Numeración:** `06-pacientes.md` no numera las features 2 a 10. Esta numeración se infiere de las referencias cruzadas de `plan-alta-paciente.md` y del docstring de `dar_alta_paciente`: 2 = Síntomas (SNOMED), 3 = CDSS y P-19, 5 = V01, 6 = P-01, 7 y 8 = Información familiar y Familiograma, 9 = credenciales por correo, 10 = Tutor y P-29. **A confirmar por el usuario.**

**Análisis:** S02 I12; D-09; V01 (solo la parte de captura; la exigencia se hace en la feature 5); ESC-03 ep. 3; ESC-36; P-33 (el Síntoma usa el SCTID de SNOMED, decisiones del 2026-11-22 y 2026-11-25). Se reutiliza la regla de confirmación del catálogo del Gerente (`estudios.services._registrar_sintomas_snomed`).

**Decisiones técnicas (CT, no documentadas por el PO):**
- Los síntomas son **opcionales** en esta feature: V01 (un cardinal o dos secundarios) y la excepción P-01 son de las features 5 y 6. Lista ausente o vacía = alta sin síntomas.
- Duplicados dentro del pedido: se descartan (gana el primero).
- Tope de 50 síntomas por alta (`MAX_SINTOMAS_ALTA`), para acotar las consultas a SNOMED.
- `sctid`: solo dígitos ASCII, ≤ 50 caracteres. Un síntoma que falta en el catálogo exige `termino_preferido` de al menos 3 caracteres (mínimo del contrato SNOMED); si no, 422 sin llamar a SNOMED.
- Se guarda lo que confirma SNOMED (término preferido y publicación), no lo que envía el cliente.
- La confirmación en SNOMED se hace **antes** de abrir la transacción: una llamada HTTP no sostiene una transacción abierta. Si falla, no se crea nada.
- Paciente existente (DNI ya registrado): se ignoran los síntomas enviados, no se consulta SNOMED y no se modifica nada (coherente con la feature 1).
- La respuesta no expone síntomas (`AltaPacienteOut` no cambia).
- No hay migración: `Presentar` y `Sintoma` ya existen.

**Skills aplicadas:** `django-ninja-api`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`.

**Estado:** implementado y verificado en backend el 2026-11-29: tests de `pacientes` y suite completa en verde (el usuario informó «OK» en ambos) y `makemigrations --check --dry-run` con «No changes detected». `npm run typecheck`, `npm run lint` y `npm run build` también en verde (el build falló una vez por un error TS2322 en el `onChange` del `SegmentedControl` de «Tipo de sospecha», corregido con un cast a `TipoSospecha`). Las revisiones por subagente no se hacen: el usuario no usa Claude Code.

## Checklist de pasos
- [x] `pacientes/schemas.py`: `SintomaAltaIn(sctid, termino_preferido)` y `AltaPacienteIn.sintomas: list[SintomaAltaIn] | None`.
- [x] `pacientes/services.py`:
  - `_sintomas_validados(datos)`: normaliza, valida y deduplica (422 con `detail`).
  - `_asegurar_sintomas_en_catalogo(sintomas, cliente=None)`: confirma en SNOMED los que faltan (importación diferida de `estudios` para evitar el ciclo `pacientes` ↔ `estudios`).
  - `dar_alta_paciente(..., cliente_snomed=None)`: crea `Presentar` con `bulk_create` dentro de `transaction.atomic`.
- [x] `frontend/src/types/index.ts`: `SintomaAltaPayload` y `AltaPacientePayload.sintomas?`.
- [x] `frontend/src/pages/medico/AltaPaciente.tsx`: envía `sintomas` (sctid + término preferido) desde el estado del buscador.
- [x] `pacientes/tests_sintomas.py`: 16 tests nuevos.
- [x] Tests de `pacientes` y suite completa en verde (2026-11-29).
- [x] `makemigrations --check --dry-run`: «No changes detected» (2026-11-29).
- [x] Frontend: typecheck, lint y build en verde (2026-11-29), tras corregir el TS2322 del `SegmentedControl`.

## Archivos que toca
`sistema/app/pacientes/schemas.py`, `sistema/app/pacientes/services.py`, `sistema/app/pacientes/tests_sintomas.py` (nuevo), `frontend/src/types/index.ts`, `frontend/src/pages/medico/AltaPaciente.tsx`. El controller no cambia: pasa `payload` completo al servicio.

## Cómo se verifica
```
poetry run python manage.py test pacientes --settings=config.test_settings
poetry run python manage.py test --settings=config.test_settings
poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```
En `frontend/`: `npm run typecheck`, `npm run lint`, `npm run build`.

## Checklist del endpoint `POST /api/pacientes/` (cambios de esta feature)
- [x] Auth: `django_auth`; rol Médico tratante (403 para el resto, antes de validar datos).
- [x] 201 alta nueva / 200 Paciente existente.
- [x] 422 (`detail` en texto): síntoma sin código, código no numérico, síntoma nuevo sin término, más de 50 síntomas.
- [x] 400: SNOMED no confirma el SCTID.
- [x] 503: SNOMED no disponible, sin exponer el detalle del proveedor.
- [x] Atomicidad: si falla `Presentar`, no quedan Persona, Usuario ni Paciente.
- [x] La respuesta no incluye síntomas ni contraseña.

## Tests (nombres con ESC/D)
- `test_esc03_sintoma_del_catalogo_se_asocia_sin_consultar_snomed`
- `test_esc03_sintoma_nuevo_se_confirma_en_snomed_y_se_registra`
- `test_esc03_se_guarda_lo_que_confirma_snomed_no_lo_que_envia_el_cliente`
- `test_sintomas_repetidos_se_asocian_una_sola_vez`
- `test_sin_sintomas_el_alta_sigue_funcionando`
- `test_la_respuesta_no_expone_los_sintomas`
- `test_esc36_sintoma_sin_codigo_422`, `..._codigo_snomed_no_numerico_422`, `..._sintoma_nuevo_sin_termino_422_y_sin_consultar_snomed`, `..._demasiados_sintomas_422`
- `test_snomed_no_confirma_el_codigo_400_y_no_se_crea_nada`
- `test_snomed_caido_503_sin_detalle_del_proveedor_y_sin_alta`
- `test_paciente_existente_ignora_los_sintomas_y_no_consulta_snomed`
- `test_atomicidad_si_falla_presentar_no_quedan_persona_ni_usuario_ni_paciente`
- `test_servicio_acepta_un_cliente_snomed_inyectado`, `test_servicio_el_error_de_dominio_de_snomed_es_error_de_dominio`

## Notas
- Esta feature no resuelve V01 ni P-01: con síntomas insuficientes el alta sigue siendo válida hasta la feature 5.
- `dar_alta_paciente` importa `estudios` dentro de las funciones porque `estudios.models` ya importa `pacientes.models`.
- Si el término de un síntoma cambia en SNOMED entre la búsqueda y el alta, SNOMED puede no devolver el SCTID: el usuario recibe 400 y debe volver a elegir el síntoma.
- Fuera de alcance: edición de síntomas de un Paciente existente, CDSS (feature 3).

## Cierre de seguimiento
- [x] Documentación de la feature y `06-pacientes.md` actualizados con evidencia.
- [x] Verificación del frontend y cierre de la feature.
- [ ] WBS compartido sincronizado (t-3-4), sin cambiar responsables ni plazos.