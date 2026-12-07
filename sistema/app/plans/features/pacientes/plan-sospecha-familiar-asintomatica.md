# Plan — Sospecha familiar asintomática (Feature 6 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** dejar cerrada, nombrada, probada y visible en la pantalla la única alta de Paciente que se registra sin Síntomas: la **sospecha familiar asintomática** (P-01, ESC-38). Se conservan los datos del caso (tipo de sospecha, resumen e Información familiar) sin exigir V01, sin consultar al CDSS ni a Apigen y sin Diagnóstico presuntivo. La sospecha Clínica sin Síntomas sigue bloqueada (ESC-37).

**Numeración:** feature 6 = P-01, según `06-pacientes.md` (numeración inferida de los planes de feature). Las features 1 a 5, 7 y 8 ya estaban hechas; la regla ya funcionaba desde D-31 pero estaba implícita (una comparación suelta con `"Clínica"`), sin tests propios y sin ayuda en la pantalla.

**Análisis:** ESC-38 (escenario parcial: captura de tipo de sospecha, Información familiar y ausencia de Síntomas, «sin decidir su aceptación o rechazo»), ESC-37 (el caso familiar asintomático se excluye expresamente), ESC-36; LEL O17–O20, O21, O46 y V01; D-10 (la Patología no se escribe a mano), D-30, D-31; P-01 y P-19 (abiertos). Consulta a `analista-requerimientos`: **pendiente** (el usuario no usa Claude Code; ver «Pendientes»).

**Decisión del usuario (proyecto, no del PO), 2026-11-28 — P-01 sigue abierto:** la sospecha familiar asintomática se exime de V01 y de la consulta al CDSS, y el alta se hace sin Diagnóstico presuntivo. Actualización D-31 (2026-12-04): la exención se limita a ese caso; la sospecha Clínica exige Síntomas.

**Decisiones técnicas (CT, no documentadas por el PO):**
1. **Regla nombrada.** `pacientes.services._es_sospecha_familiar_asintomatica(tipo_sospecha, sintomas)` es verdadera solo con tipo `Familiar` y **sin** Síntomas. Reemplaza la comparación suelta con `"Clínica"` de `dar_alta_paciente`. Constantes `TIPO_SOSPECHA_CLINICA` y `TIPO_SOSPECHA_FAMILIAR`; `TIPOS_SOSPECHA` conserva sus dos valores (contrato con el tipo TypeScript `TipoSospecha`).
2. **Lo que la exención NO cubre:** (a) sospecha Clínica sin Síntomas: 422; (b) sospecha Familiar **con** Síntomas: sigue la regla general V01 ∩ CDSS ∩ D-01 y puede bloquearse con 400 (P-19 provisorio); (c) Patologías enviadas sin Síntomas: 422 (D-10); (d) un Paciente existente: se selecciona sin revalidar (200).
3. **La Información familiar sigue siendo opcional**, también en este caso. ESC-38 dice «registra la Información familiar disponible»: no la hace obligatoria. La pantalla solo lo sugiere, sin bloquear. No se inventa una exigencia que ningún documento respalda.
4. **La ausencia de Síntomas no se persiste como dato**: es la ausencia de filas `Presentar`. No hay migración ni campo nuevo.
5. **Mensaje de 422 más claro** para la sospecha Clínica sin Síntomas: «Ingresá síntomas para evaluar la sospecha clínica. Sin síntomas solo se admite la sospecha familiar.» El código y el estado HTTP no cambian.
6. **Pantalla.** (a) Prevalidación del cliente: Clínica sin Síntomas muestra el error junto al buscador y lleva el foco ahí, antes de llamar al servidor (el backend lo repite). (b) Con Familiar sin Síntomas se explica qué se guardará y que las Patologías se eligen al crear el Estudio (D-30). (c) Texto de ayuda bajo «Tipo de sospecha». (d) Cambiar el tipo de sospecha limpia el error y el aviso de éxito anterior. **No se muestran códigos P-xx ni ESC en la interfaz** (regla de no exponer identificadores internos).
7. **Efecto en Alta Estudio (D-30).** Sin Diagnóstico presuntivo, `GET /api/pacientes/{id}/preconfiguracion-estudio` devuelve `patologias: []` (200). El Médico elige las Patologías de D-01 en Alta Estudio. **A verificar** que Alta Estudio acepte ese Paciente sin Patologías precargadas (ver «Pendientes»).

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `ninja-react-contract`, `react-feature-ui`, `exoma-ux-ui`.

**Estado:** implementado el 2026-12-06. **Pendiente de ejecución en el repositorio:** esta sesión no tuvo acceso al repositorio; los archivos se compilaron (Python con `py_compile`, TSX con el transpilador de TypeScript, sin errores de sintaxis), pero **no se ejecutaron** los tests de Django, `typecheck`, `lint` ni `build`. Las revisiones de `revisor-backend` y `revisor-calidad` no se realizan: el usuario no usa Claude Code; la verificación se hace con la salida que pega el usuario.

## Checklist de pasos
- [x] Regla nombrada y constantes de tipo de sospecha en `pacientes/services.py`.
- [x] Mensaje 422 más claro para la sospecha Clínica sin Síntomas.
- [x] `pacientes/tests_p01.py` (18 tests, ver «Tests»).
- [x] `AltaPaciente.tsx`: prevalidación, aviso de sospecha familiar sin Síntomas y ayuda del tipo de sospecha.
- [x] Documentación: este plan, `06-pacientes.md`, `DECISIONES.md` (fila P-01), `CONTEXTO_DOMINIO.md`, `app/AGENTS.md`.
- [ ] Tests de `pacientes` y suite completa en verde (pegar la salida).
- [ ] `makemigrations --check --dry-run`: sin cambios.
- [ ] Frontend: `typecheck`, `lint` y `build` en verde (pegar la salida).
- [ ] Recorrido manual: sospecha familiar sin Síntomas con y sin Información familiar; sospecha clínica sin Síntomas (error y foco); cambio de tipo con el error visible.
- [ ] Verificar el efecto en Alta Estudio (Paciente sin Patologías precargadas).
- [ ] Consulta a `analista-requerimientos` (no se hace en esta sesión).
- [ ] Cierre de seguimiento (WBS t-3-4).

## Archivos que toca
- `sistema/app/pacientes/services.py` (constantes, regla nombrada, mensaje y docstrings).
- `sistema/app/pacientes/tests_p01.py` (nuevo).
- `sistema/frontend/src/pages/medico/AltaPaciente.tsx`.
- Documentación: `plans/fases/06-pacientes.md`, `sistema/DECISIONES.md`, `sistema/CONTEXTO_DOMINIO.md`, `sistema/app/AGENTS.md` y este plan.

No cambian `models.py`, `schemas.py`, `controller.py`, `types/index.ts`, `services/pacientes.ts` ni las integraciones. **Sin migración.**

## Cómo se verifica
```
poetry run python manage.py test pacientes.tests_p01 --settings=config.test_settings
poetry run python manage.py test pacientes --settings=config.test_settings
poetry run python manage.py test --settings=config.test_settings
poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```
En `frontend/`: `npm run typecheck`, `npm run lint`, `npm run build`.

## Checklist del endpoint `POST /api/pacientes/` (cambios de esta feature)
- [x] Contrato: sin cambios de schema ni de campos; el cliente React usa las mismas rutas y `snake_case`.
- [x] Capas: la regla vive en el servicio; el controller no cambia.
- [x] Acceso: `auth=django_auth` y rol Médico tratante (403 antes de validar datos).
- [x] 201 sospecha familiar asintomática, con o sin Información familiar. 200 Paciente existente sin revalidar.
- [x] 422: sospecha Clínica sin Síntomas (mensaje nuevo); Patologías sin Síntomas; datos obligatorios faltantes aun en el caso eximido (ESC-36).
- [x] 400: sospecha Familiar **con** Síntomas que no cumple V01 o con CDSS «no compatible» (P-19 provisorio).
- [x] Sin llamadas a CDSS, Apigen ni SNOMED en el caso eximido (los tests fallan si se consulta alguno).
- [x] La respuesta no expone Patologías ni contraseña.

## Checklist de UI (`react-feature-ui`)
- [x] Errores junto al campo y foco en el primero (el error de Síntomas lleva el foco a la sección).
- [x] Estados loading/error/empty/data del panel de Patologías sin cambios; el estado «vacío» ahora explica el caso familiar.
- [x] Doble envío bloqueado (sin cambios); peticiones solo por `services/pacientes.ts`.
- [x] Sin identificadores internos ni códigos P-xx/ESC en pantalla.

## Tests (`pacientes/tests_p01.py`)
`SospechaFamiliarAsintomaticaTests`: `test_esc38_se_conservan_tipo_de_sospecha_resumen_e_informacion_familiar`, `test_esc38_la_ausencia_de_sintomas_no_crea_sintomas_ni_diagnostico_presuntivo`, `test_p01_no_consulta_ni_al_cdss_ni_a_apigen_ni_a_snomed` (`sintomas` ausente y `[]`), `test_p01_la_informacion_familiar_sigue_siendo_opcional`, `test_p01_la_respuesta_no_expone_patologias_ni_credenciales`, `test_p01_el_alta_deja_credenciales_con_cambio_obligatorio`, `test_d30_la_preconfiguracion_del_estudio_queda_vacia_sin_error`, `test_p01_paciente_existente_se_selecciona_sin_modificarlo`, `test_esc36_la_excepcion_no_exime_los_datos_obligatorios` (7 campos).

`LimitesDeLaExencionTests`: `test_esc37_sospecha_clinica_sin_sintomas_422_y_no_se_crea_nada` (ausente y `[]`), `test_d10_no_se_admite_escribir_la_patologia_aun_en_la_sospecha_familiar_asintomatica`, `test_la_sospecha_familiar_con_sintomas_sigue_la_regla_general_y_guarda_la_interseccion`, `test_la_sospecha_familiar_con_sintomas_que_no_cumplen_v01_se_bloquea_400`, `test_la_sospecha_familiar_con_sintomas_y_cdss_no_compatible_se_bloquea_400`, `test_la_vista_previa_sigue_exigiendo_sintomas_y_no_consulta_al_cdss`, `test_solo_el_medico_tratante_puede_registrar`.

`ReglaDeLaExencionTests` (sin base de datos): tabla de 7 combinaciones de tipo y Síntomas; contrato de `TIPOS_SOSPECHA` con el tipo TypeScript.

Los SCTID son ficticios. Los tests existentes `test_p01_familiar_sin_sintomas_el_alta_sigue_funcionando` (`tests_sintomas.py`) y `test_sospecha_familiar_sin_sintomas_201_sin_consultar_al_cdss` (`tests_validacion_clinica.py`) se conservan; no se modifican.

## Pendientes
- **Consulta a `analista-requerimientos`:** si la sospecha familiar asintomática debe exigir Información familiar (ESC-38 ep. 2 la nombra, pero ningún documento la hace obligatoria) y si debe poder completarse luego con Síntomas (edición del Paciente, fuera de alcance). P-01 y P-19 siguen abiertos; ESC-38 puede requerir una definición formal del PO.
- **Verificar en Alta Estudio (fase 07):** que un Paciente sin Diagnóstico presuntivo pueda continuar con Patologías elegidas a mano de D-01 (D-30). No se revisó `estudios/services.py` en esta sesión.
- **Numeración de DECISIONES.md:** el archivo tiene dos filas **D-31** (intersección clínica; solicitud a la obra social) y dos **D-32** (búsqueda del Paciente; bloqueo de pagos), de dos líneas de trabajo distintas, y el encabezado v1.17 atribuye D-31 a D-37 al flujo de obras sociales. Esta feature cita **«D-31 (intersección clínica)»** por su nombre. Conviene renumerar una de las dos series; no se hizo aquí.
- **Resto histórico:** el tipo TypeScript `PatologiaSugeridaPrevia` (con `cumple_validacion`) no representa el contrato actual; no se tocó porque no es de esta feature.
- El aviso de éxito de la pantalla todavía dice que el envío de credenciales por correo no está disponible: lo resuelve la feature 9.

## Notas
- Esta feature **no resuelve** P-01 ni P-19: formaliza el criterio provisorio y lo deja probado.
- No hay edición del Paciente: un Paciente registrado sin Síntomas no los puede completar después desde esta pantalla.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia del repositorio.
- [ ] WBS compartido sincronizado (t-3-4), sin cambiar responsables ni plazos.
