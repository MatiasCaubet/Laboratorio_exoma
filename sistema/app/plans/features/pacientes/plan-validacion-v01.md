# Plan — Validación V01 del Diagnóstico presuntivo (Feature 5 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** que el alta de Paciente valide cada Patología elegida como Diagnóstico presuntivo con el catálogo propio del core: el Paciente debe tener registrado el Síntoma Cardinal de la Patología o al menos dos de sus Síntomas Secundarios (V01 p.9, D-23, O17 I4–I7, O18, O19, O20 I2–I5). Si no, el alta se rechaza sin registrar nada (ESC-37). La vista previa de Patologías indica por Patología si V01 se cumple, y la pantalla `AltaPaciente.tsx` lo muestra y no deja avanzar.

**Numeración:** 5 = V01, según `06-pacientes.md` (checklist de pasos). Se apoya en la feature 4, que carga el catálogo (`se_caracteriza`).

**Análisis:** D-10, D-23, CA-01; LEL v3.2 V01 p.9, O17 I4–I7, O18, O19, O20 I2–I5; ESC-37 (no cumple), ESC-03 (cardinal), ESC-51 y ESC-52 (dos secundarios sin cardinal); P-01, P-19, P-28 y P-33 (abiertos). Consulta a `analista-requerimientos`: **pendiente** (el usuario no usa Claude Code; ver «Estado»). Se leyeron directamente LEL v3.2, Escenarios v1.1 y ACLARACIONES_PO_2026-10-21 §1.

**Decisiones técnicas (CT, no documentadas por el PO; confirmar con el usuario):**
1. **Cada Patología elegida debe cumplir V01.** Con varias elegidas ningún documento dice si basta una o deben cumplir todas. Se adopta «todas»: así ningún Diagnóstico presuntivo guardado queda sin respaldo en los Síntomas. El Médico puede desmarcar la que no cumple (ya existe la casilla). Alternativa: «al menos una». **A confirmar.**
2. **Solo cuentan los Síntomas del catálogo de ESA Patología.** El Cardinal de otra Patología no sirve (O18). Secundario es todo Síntoma de la Patología que no es su Cardinal (O19); el código no depende del valor literal de `TipoSintoma.SECUNDARIO`.
3. **Mínimo de secundarios = 2** (`MIN_SECUNDARIOS_V01`; O17 I6, O19 I2). Un mismo Síntoma no cuenta dos veces.
4. **Patología sin catálogo (sin `se_caracteriza`): se rechaza (400) con un mensaje propio.** V01 no puede satisfacerse sin Síntomas clasificados. Mensaje aparte («no tiene configurado su catálogo…») para que el Médico no crea que sus Síntomas están mal.
5. **Error 400 (`ErrorDeDominio`), CT-O1.** Es una regla de dominio violada con datos bien formados, igual que el bloqueo del CDSS (feature 3). El mensaje es del core, nombra la Patología y no revela el catálogo clínico.
6. **Orden en el alta.** CDSS (solo lee) → elección de Patologías → **V01 (solo lee la base local)** → confirmación de Síntomas en SNOMED (los del Paciente y los de la Información familiar) → Apigen → transacción. Un rechazo por el CDSS o por V01 no llama a SNOMED ni a Apigen y no deja Síntomas nuevos en el catálogo. **Corregido el 2026-12-03:** la versión inicial dejaba la confirmación SNOMED de `familia.asegurar_sintomas_familiares` antes del CDSS y de V01; lo detectó `test_el_rechazo_de_v01_no_llama_a_apigen_ni_a_snomed_ni_registra_sintomas_nuevos`.
   **Consecuencia (decisión (a), del usuario, 2026-12-03):** los Síntomas que no están en el catálogo local no pueden estar en `se_caracteriza` (clave foránea), por lo que nunca cuentan para V01. Un alta con Patología sugerida solo se acepta si V01 se cumple con Síntomas ya locales; un Síntoma nuevo puede acompañarlos y entonces se confirma en SNOMED (P-33). No se confirma en SNOMED antes de V01 (opción (b), descartada: reintroduce llamadas externas en un alta que V01 rechaza).
7. **Vista previa.** Cada Patología de `POST /api/pacientes/patologias-sugeridas/` trae `cumple_validacion` y `mensaje_validacion`. Son campos nuevos con valores por defecto (`true` / `null`): no rompe a los clientes existentes. No escribe nada. El alta repite V01: el cliente nunca es la fuente de verdad.
8. **Sin migración, sin endpoints nuevos.** Una consulta nueva en `pacientes/queries.py` (`catalogo_clinico_de`, una sola consulta para todas las Patologías).
9. **Fuera de alcance (no se cambia el comportamiento actual):**
   - **Sin Síntomas no se evalúa V01** (P-01 provisorio: no hay Diagnóstico presuntivo que validar). Una sospecha **clínica** sin Síntomas hoy sigue pasando; qué se exige entonces es P-01 y se resuelve en la feature 6 junto con la exención de la sospecha familiar asintomática. Cambiarlo acá rompería los tests de la feature 1.
   - **Paciente existente:** no se vuelve a validar (coherente con las features 1 y 3).
   - **ESC-51/52 siguen condicionados por P-19:** V01 admite dos secundarios sin cardinal, pero el CDSS puede responder «no compatible» y entonces el alta se bloquea antes de llegar a V01 (D-23, plan-patologia-sospechada.md).
   - No se valida contra el catálogo la Información familiar (sus Síntomas no son del Paciente).

**Skills aplicadas:** `django-ninja-api` (§§2, 4, 5, 7, 10, 12), `ninja-react-contract`, `api-error-handling`, `pytest-ninja`, `react-feature-ui`.

**Estado:** implementado; verificado parcialmente por el usuario (2026-12-03). `makemigrations --check` sin cambios y typecheck, lint y build en verde. La primera suite completa (566 tests) falló en 23 tests de `tests_patologias.py` y `tests_sintomas.py` por la exigencia nueva de V01, más un error de `integraciones/snomed/test_stub.py` ajeno a este cambio. Se adaptaron ambos archivos (decisión (a), abajo). **Segunda suite completa (usuario, 2026-12-03): 566 tests, `errors=1`, `skipped=13`; el único error es `integraciones/snomed/test_stub.py` (ImportError de `RespuestaSintomas`), ajeno a esta feature. Los tests de `pacientes` y `tests_validacion_clinica` no figuran entre los fallos.** Las revisiones de `revisor-backend` y `revisor-calidad` no se hacen: el usuario no usa Claude Code.

## Actualización del 2026-12-05: merge con `development` (D-31)
Al fusionar `feature/pacientes` en `development` apareció D-31 (development, 2026-12-04), que sustituye dos de mis criterios técnicos: (1) con varias Patologías no se elige un subconjunto, se autoincluye la intersección V01 local ∩ CDSS ∩ D-01, por lo que «todas las elegidas deben cumplir» (decisión 1) y la vista previa con `cumple_validacion` (decisión 7) quedan sin efecto; (2) la sospecha Clínica exige Síntomas, por lo que «sin Síntomas no se evalúa V01» (decisión 9) rige solo para la sospecha familiar asintomática (P-01 provisorio). Se conserva sin cambios lo demás: V01 con el catálogo propio, V01 antes de SNOMED y Apigen, y el error 400. Las decisiones 1, 7 y 9 se leen con esta salvedad. El usuario confirmó el 2026-12-05 que las decisiones técnicas de este plan le sirven, pero D-31 prevalece. Resolución de conflictos: `resolucion-merge-v01.md`. Pendiente tras el merge: adaptar `tests_validacion_clinica.py` a D-31 y eliminar las implementaciones duplicadas de V01.

## Checklist de pasos
- [x] Lectura de V01, O17–O20, ESC-37/51/52 y ACLARACIONES §1.
- [x] `pacientes/queries.py`: `catalogo_clinico_de`.
- [x] `pacientes/services.py`: `ResultadoV01`, `_evaluar_v01`, `evaluar_validacion_clinica`, `mensaje_v01`, `validar_diagnostico_presuntivo`, `validacion_clinica_de_sugerencia`; llamada en `dar_alta_paciente`.
- [x] `pacientes/schemas.py`: `PatologiaSugeridaOut.cumple_validacion` y `mensaje_validacion`.
- [x] `pacientes/controller.py`: la vista previa devuelve la validación por Patología.
- [x] `pacientes/tests_helpers.py` y `pacientes/tests_validacion_clinica.py` (nuevos).
- [x] Frontend: `types/index.ts` (`PatologiaSugeridaPrevia`), `pages/medico/AltaPaciente.tsx`.
- [x] Documentación: `06-pacientes.md`, `app/AGENTS.md` (v1.13), `DECISIONES.md` (v1.17), `docs/guias/catalogo_clinico.md` (v1.1).
- [ ] Copiar los archivos al repositorio.
- [x] Adaptar los tests existentes: `tests_sintomas.py` y `tests_patologias.py` (ver «Impacto en tests existentes»).
- [x] Suite completa tras adaptar los tests: 566 tests, solo el error de `test_stub.py` (usuario, 2026-12-03).
- [ ] Resolver el error de `integraciones/snomed/test_stub.py` (`RespuestaSintomas` no existe en `protocolo.py`). No se tocó `integraciones/`; falta confirmar con `git log`/`git status` si es previo y arreglarlo aparte, fuera de la feature 5.
- [x] `makemigrations --check --dry-run`: sin cambios (usuario, 2026-12-03).
- [x] Frontend: `npm run typecheck`, `npm run lint`, `npm run build`: OK (usuario, 2026-12-03).
- [ ] Recorrido manual con el catálogo real cargado (feature 4) y el stub o el CDSS real.
- [ ] El usuario confirma las decisiones 1 y 4 (arriba).
- [ ] Consulta a `analista-requerimientos` (no se hace en esta sesión).
- [ ] Cierre de seguimiento (WBS t-3-4).

## Archivos que toca
Backend (`sistema/app/pacientes/`): `queries.py`, `services.py`, `schemas.py`, `controller.py`, `tests_helpers.py` (nuevo), `tests_validacion_clinica.py` (nuevo).
Frontend: `sistema/frontend/src/types/index.ts`, `sistema/frontend/src/pages/medico/AltaPaciente.tsx`. `services/pacientes.ts` no cambia.
Documentación: `06-pacientes.md`, `app/AGENTS.md`, `DECISIONES.md`, `docs/guias/catalogo_clinico.md` y este plan.
No cambian `models.py`, migraciones, `estudios/`, `integraciones/` ni `config/`.

## Impacto en tests existentes (resuelto el 2026-12-03, pendiente de correr)
V01 es una exigencia nueva del alta con Síntomas: todo test que daba de alta con una Patología sugerida sin catálogo pasó a recibir 400. La suite del usuario lo mostró en `tests_patologias.py` y `tests_sintomas.py`. Se adaptaron sin relajar V01:
- `tests_patologias.py`: en `setUp`, el Síntoma 1001 (el que envían los tests) es el Cardinal de Fabry, Pompe y Gaucher (`catalogo_v01`; el Cardinal es único por Patología, no por Síntoma). La vista previa de Fabry y de Mucopolisacaridosis I espera ahora `cumple_validacion: true` y `mensaje_validacion: null`.
- `tests_sintomas.py`: Fabry tiene un Cardinal ficticio (`800000001`) y `_datos` lo agrega a todo alta con Síntomas, de modo que V01 se cumple y los Síntomas bajo prueba son los demás. Siguen probándose la confirmación en SNOMED de Síntomas nuevos, el 400 cuando SNOMED no confirma, el 503 y el 422 por término faltante. Cambian los conteos de `Presentar` (se suma el Cardinal) y los datos de los dos tests de servicio.
- Los tests de la feature 1 (sin Síntomas) no cambiaron.
- No se encontró otro archivo con altas con Síntomas en la salida del usuario; si al volver a correr aparece otro, se resuelve igual con `catalogo_v01`.

## Cómo se verifica
```
poetry run python manage.py test pacientes.tests_validacion_clinica --settings=config.test_settings
poetry run python manage.py test pacientes --settings=config.test_settings
poetry run python manage.py test --settings=config.test_settings
poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```
En `frontend/`: `npm run typecheck`, `npm run lint`, `npm run build`.
Tras adaptar los tests, la suite completa debe quedar solo con el error previo de `integraciones/snomed/test_stub.py`, si se confirma que es ajeno.
Manual: cargar el catálogo real (`cargar_catalogo_clinico`, feature 4), dar de alta un Paciente con el Cardinal (201), con un solo Secundario (400 y mensaje) y con dos Secundarios (201 si el CDSS sugiere la Patología).

## Checklist de los cambios de `POST /api/pacientes/` y `POST /api/pacientes/patologias-sugeridas/`
- [x] Contrato: la vista previa agrega campos con valores por defecto; el alta no cambia su salida (no expone validación ni catálogo).
- [x] Capas: controller → servicio; la consulta reutilizable está en `queries.py` (§10); el servicio no usa `request`.
- [x] Acceso: `requiere_rol(MEDICO_TRATANTE)` antes de evaluar (403 sin tocar V01).
- [x] Errores: 400 (V01, mensaje propio); sin cambios en 401, 403, 409, 422, 502 y 503.
- [x] Sin datos sensibles en el mensaje: nombra la Patología, no el catálogo ni los Síntomas.
- [x] Atomicidad: V01 corre antes de la transacción y de las llamadas externas; si falla no se escribe nada.

## Tests (nombres con ESC/D)
`ReglaV01PuraTests` (sin base): `test_esc03_el_cardinal_alcanza`, `test_esc51_dos_secundarios_sin_cardinal_alcanzan`, `test_esc37_un_solo_secundario_no_alcanza`, `test_esc37_ningun_sintoma_del_catalogo_no_alcanza`, cardinal más secundario, tres secundarios, sin catálogo, tipo distinto de Cardinal cuenta como secundario (O19).
`MensajeV01Tests`: nombra la Patología sin exponer el catálogo; distingue «sin catálogo».
`EvaluacionConCatalogoTests`: solo cuentan los Síntomas de esa Patología (O18); evaluación por Patología; SCTID numérico como texto; una sola consulta; sin Patologías no consulta; 400 con `ErrorDeDominio`.
`AltaConV01Tests`: ESC-03, ESC-51, ESC-52; ESC-37 (un secundario, síntomas ajenos, cardinal de otra Patología); Patología sin catálogo; el rechazo no llama a Apigen ni a SNOMED ni registra Síntomas nuevos; varias (deben cumplir todas, se puede descartar la que no cumple, cumplen todas); sin Síntomas no se evalúa (P-01); Paciente existente no se revalida; la respuesta no expone la validación; 403 antes de evaluar.
`VistaPreviaConV01Tests`: `cumple_validacion` por Patología; no escribe; «no compatible» sin Patologías; el servicio devuelve vacío si el alta no puede continuar.

## Pendientes
- **A confirmar por el usuario:** decisión 1 (todas las elegidas deben cumplir) y decisión 4 (Patología sin catálogo se rechaza).
- **Feature 6 / P-01:** qué se exige a una sospecha sin Síntomas; hoy no se valida.
- **P-19 / P-28 / P-33:** siguen abiertos. ESC-51/52 dependen de que el CDSS no responda «no compatible» con dos secundarios.
- **Tensión señalada en la feature 4, sin resolver:** el Gerente médico exige exactamente un Cardinal, V01 admite dos Secundarios sin Cardinal.
- **Orden previo al CDSS:** `familia.asegurar_sintomas_familiares(..., adicionales=sintomas)` corre antes del CDSS y de V01 (código de las features 7 y 8). Verificar en el repositorio que, sin Información familiar, no consulte a SNOMED por los Síntomas del Paciente: si lo hiciera, un rechazo de V01 podría dejar Síntomas nuevos en el catálogo.
- Fuera de alcance: edición del Diagnóstico presuntivo de un Paciente existente.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia del repositorio.
- [ ] WBS compartido sincronizado (t-3-4), sin cambiar responsables ni plazos.