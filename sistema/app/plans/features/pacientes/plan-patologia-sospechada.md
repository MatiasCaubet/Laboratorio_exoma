# Plan — Patología sospechada por el CDSS en el alta (Feature 3 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** que el alta de Paciente obtenga la Patología sospechada del CDSS a partir de los Síntomas (D-10, D-23, S22) y la guarde como Diagnóstico presuntivo. Incluye una vista previa para el Médico (`POST /api/pacientes/patologias-sugeridas/`) y la revalidación del servidor en el alta (`POST /api/pacientes/`). Conecta el panel «Diagnóstico presuntivo · Patología sospechada» de `AltaPaciente.tsx`, que hasta ahora era un texto fijo.

**Numeración:** `06-pacientes.md` no numera las features 2 a 10 (ver `plan-sintomas-paciente.md`). Esta es la 3 = CDSS y P-19. La feature 4 sigue sin precisar: ver la propuesta en `06-pacientes.md`.

**Análisis:** D-10, D-23, CA-01; S22, O20; ESC-03 ep. 4–5, ESC-35; V01 p.4–6 (solo la parte del CDSS; la exigencia V01 es de la feature 5); P-19, P-28 y P-33 (abiertos). Decisiones del usuario (proyecto, no del PO) del 2026-11-28 y 2026-11-30:
- P-19 provisorio: una o varias coincidencias permiten el alta (con varias, el Médico elige una o más); ninguna o «no compatible» la bloquean. En ningún caso el ingreso manual es el origen. ESC-51 y ESC-52 quedan **no ejecutables**.
- P-28: no se expone el cambio de estrategia.
- 2026-11-30: flujo en dos pasos (vista previa + alta que revalida contra el CDSS sin confiar en el cliente) y consulta al CDSS solo cuando hay Síntomas.

**Decisiones técnicas (CT, no documentadas por el PO):**
- **Dos pasos.** La vista previa no escribe nada. El alta vuelve a consultar al CDSS y valida que cada `patologias[i]` esté entre las sugeridas para esos Síntomas; el cliente nunca es el origen del Diagnóstico presuntivo (D-10).
- **Estados de la sugerencia:** `una`, `varias`, `sin_coincidencias` y `no_compatible`. `puede_continuar` es verdadero con `una` o `varias`.
- **Una sola sugerida y ninguna elegida:** se autocompleta con esa. **Varias y ninguna elegida:** 422. **Elegida no sugerida o inexistente:** 400.
- **Bloqueo del alta (sin coincidencias o «no compatible»):** 400 (`ErrorDeDominio`, regla de dominio, CT-O1). Sin alta ni escritura alguna.
- **Sin Síntomas:** no se consulta al CDSS (P-01 provisorio: la sospecha familiar asintomática se exime). Enviar `patologias` sin Síntomas: 422 (D-10: no se escribe a mano). Lo exigible a una sospecha clínica sin Síntomas es V01 (feature 5): hasta entonces sigue pasando.
- **Mapeo CDSS → `Patologia`.** `Patologia` no tiene columna de código y el CDSS informa un código (p. ej. `FABRY`) y a veces un nombre. Se compara con `Patologia.nombre` sin tildes, mayúsculas ni signos: nombre exacto, o el código como palabra completa dentro del nombre (≥ 3 letras), con el alias `mps1` → «Mucopolisacaridosis I». Si hay más de una candidata no se elige ninguna. Las sugeridas que no están en el catálogo se descartan (CA-01: «las que están en el catálogo»). **A verificar** con los nombres que siembra `cargar_datos_iniciales` (D-01) y con los códigos reales del CDSS (GenLab P04/P17).
- **No se reenvía el `mensaje` del CDSS** (texto de un tercero): la respuesta usa mensajes propios del core. Tampoco se expone la estrategia (P-28) ni los códigos.
- **Orden en el alta:** CDSS (solo lee) → confirmación de Síntomas nuevos en SNOMED → transacción (Persona, Usuario, Paciente, `Presentar`, `DiagnosticoPresuntivo`). Un bloqueo del CDSS no deja Síntomas nuevos en el catálogo local. Ninguna llamada HTTP sostiene una transacción abierta.
- **Paciente existente (DNI ya registrado):** no se consulta al CDSS ni se modifica su Diagnóstico presuntivo (coherente con la feature 1).
- **CDSS caído o rechazo:** 503 / 502 con mensaje genérico; no hay alta ni sugerencia simulada (GenLab §16.1.7). El CDSS real tiene arranque en frío (`INTEGRACION_CDSS_TIMEOUT=60`, `integraciones.md` §6): la pantalla muestra «Consultando…».
- **Frontend:** la consulta se dispara desde los handlers de agregar y quitar síntomas (debounce de 400 ms, descarte de respuestas viejas con un contador), no desde un efecto. Con varias sugeridas aparecen casillas, todas marcadas por defecto; con una, la casilla queda fija. Sin coincidencias o «no compatible» se muestra el mensaje y «Guardar» no avanza.
- **No hay migración:** `DiagnosticoPresuntivo` y `Patologia` ya existen.

**Skills aplicadas:** `django-ninja-api`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`, `react-feature-ui`.

**Estado:** implementado y **verificado en ejecución por el usuario (2026-12-02)**: tests de `pacientes`, suite completa, `makemigrations --check`, typecheck, lint y build, todos en verde. El usuario informó el resultado sin pegar las salidas, por lo que no se registran cifras. Pendientes: el recorrido manual y el cierre en el WBS. Las revisiones por subagente no se hacen: el usuario no usa Claude Code.

**Actualización 2026-12-04:** D-31 sustituye la elección de subconjuntos por la autoinclusión de todas las coincidencias V01 local ∩ CDSS ∩ D-01. Las decisiones técnicas de selección de los puntos 17 y 25 y los tests «elige una/dos» de este documento quedan superados; el bloqueo provisorio para intersección vacía/«no compatible» se conserva. Implementación y evidencia nuevas: `plan-validacion-clinica-autoinclusion.md`.

## Checklist de pasos
- [x] Decisiones de flujo y de compatibilidad aprobadas por el usuario (2026-11-30).
- [x] `pacientes/schemas.py`: `AltaPacienteIn.patologias`, `SugerirPatologiasIn`, `PatologiaSugeridaOut`, `PatologiasSugeridasOut`.
- [x] `pacientes/services.py`: `SugerenciaPaciente`, `MENSAJES_CDSS`, `_normalizar`, `_patologia_local`, `_sugerencia_cdss`, `sugerir_patologias_paciente`, `_patologias_elegidas`; `dar_alta_paciente(..., cliente_cdss=None)`.
- [x] `pacientes/controller.py`: `POST /api/pacientes/patologias-sugeridas/`.
- [x] `pacientes/tests_patologias.py` (nuevo, 41 tests) y `tests_sintomas.py` adaptado (el alta con síntomas ahora consulta al CDSS, simulado).
- [x] Frontend: `types/index.ts`, `services/pacientes.ts`, `pages/medico/AltaPaciente.tsx`.
- [x] Tests de `pacientes` y suite completa en verde (verificado por el usuario, 2026-12-02; sin cifras registradas).
- [x] `makemigrations --check --dry-run`: sin cambios (verificado por el usuario, 2026-12-02).
- [x] Frontend: typecheck, lint y build en verde (verificado por el usuario, 2026-12-02).
- [ ] Recorrido manual con el stub (`247398009` → Fabry; otro síntoma → «no compatible») y, si el equipo lo acuerda, con el CDSS real.
- [ ] Cierre de seguimiento (WBS t-3-4).

## Archivos que toca
`sistema/app/pacientes/{schemas,services,controller,tests_patologias,tests_sintomas}.py`, `frontend/src/{types/index.ts, services/pacientes.ts, pages/medico/AltaPaciente.tsx}`, y la documentación: `06-pacientes.md`, `app/AGENTS.md` (v1.9), `docs/guias/modelo_datos.md`, `docs/guias/integraciones.md` y `DECISIONES.md` (v1.13). No cambian `estudios/` ni `integraciones/`.

## Cómo se verifica
```
poetry run python manage.py test pacientes --settings=config.test_settings
poetry run python manage.py test --settings=config.test_settings
poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```
En `frontend/`: `npm run typecheck`, `npm run lint`, `npm run build`.

## Checklist del endpoint `POST /api/pacientes/patologias-sugeridas/`
- [x] Contrato: operación del Médico tratante (S22, D-10); `Schema` explícito; salida sin datos de pacientes, sin estrategia ni códigos del tercero.
- [x] Capas: controller → servicio; el servicio recibe `actor`; el CDSS solo por `integraciones.obtener_cliente("cdss")`.
- [x] Acceso: `auth=django_auth`; `requiere_rol(MEDICO_TRATANTE)` antes de validar datos. No devuelve datos del core que filtrar por pertenencia (solo el catálogo de Patologías).
- [x] Estados: no aplica (no persiste).
- [x] Errores: 401, 403, 422 (sin síntomas o síntoma inválido), 503 (CDSS caído o no configurado), 502 (rechazo); mensajes genéricos.
- [x] Tests: feliz (una y varias), «no compatible», sin coincidencias, alias, duplicados, 401, 403, 422, 503, 502, sin escritura y sin filtrar el detalle del proveedor.
- La URL lleva barra final, como `POST /api/pacientes/` (la ruta del router se arma con el prefijo del router): **verificar en la primera corrida** que los tests no den 404.

## Checklist de los cambios de `POST /api/pacientes/`
- [x] 201 con Diagnóstico presuntivo guardado; 200 de Paciente existente sin consultar al CDSS.
- [x] 400: «no compatible», sin coincidencias en el catálogo, patología elegida no sugerida o inexistente.
- [x] 422: `patologias` sin síntomas. El antiguo 422 por varias sin elección fue sustituido por la autoinclusión D-31.
- [x] 503: CDSS caído, sin detalle del proveedor y sin alta.
- [x] Atomicidad: si falla `DiagnosticoPresuntivo`, no quedan Persona, Usuario ni Paciente.
- [x] La respuesta no expone patologías ni contraseña.

## Tests (nombres con ESC/D)
Vista previa (`SugerirPatologiasApiTests`): `test_esc03_una_coincidencia`, `test_varias_coincidencias`, `test_no_compatible_bloquea_y_no_reenvia_el_texto_del_tercero`, `test_compatible_pero_ninguna_esta_en_el_catalogo_es_sin_coincidencias`, `test_compatible_con_lista_vacia_es_sin_coincidencias`, `test_el_codigo_mps1_se_relaciona_con_mucopolisacaridosis_i`, `test_los_sintomas_repetidos_se_envian_una_sola_vez_y_en_orden`, `test_la_respuesta_no_expone_estrategia_ni_codigos`, `test_la_vista_previa_no_escribe_nada`, `test_esc36_sin_sintomas_422_y_no_consulta_al_cdss`, `test_sintoma_con_codigo_invalido_422`, `test_403_si_no_es_medico_tratante`, `test_401_sin_sesion`, `test_cdss_caido_503_sin_detalle_del_proveedor`, `test_cdss_rechaza_502_sin_detalle_del_proveedor`.

Alta (`PatologiaEnAltaPacienteTests`): `test_esc03_una_patologia_se_autocompleta_aunque_el_cliente_no_la_envie`, `test_el_alta_revalida_contra_el_cdss_y_no_confia_en_la_vista_previa`, `test_varias_el_medico_elige_una`, `test_varias_el_medico_elige_dos`, `test_la_respuesta_del_alta_no_expone_patologias`, `test_varias_sin_elegir_422_y_no_se_crea_nada`, `test_patologia_no_sugerida_por_el_cdss_400_y_no_se_crea_nada`, `test_patologia_inexistente_400_y_no_se_crea_nada`, `test_no_compatible_400_y_no_se_crea_nada`, `test_sin_coincidencias_en_el_catalogo_400_y_no_se_crea_nada`, `test_el_ingreso_manual_nunca_es_el_origen_aunque_el_cdss_bloquee`, `test_cdss_caido_503_sin_alta_ni_detalle_del_proveedor`, `test_un_bloqueo_del_cdss_no_registra_sintomas_nuevos_en_el_catalogo`, `test_sin_sintomas_no_se_consulta_al_cdss_y_el_alta_sigue_funcionando`, `test_patologias_sin_sintomas_422`, `test_paciente_existente_no_consulta_al_cdss_ni_cambia_su_diagnostico`, `test_atomicidad_si_falla_el_diagnostico_no_quedan_persona_ni_usuario_ni_paciente`, `test_servicio_acepta_un_cliente_cdss_inyectado`, `test_servicio_el_bloqueo_del_cdss_es_error_de_dominio`.

Mapeo (`RelacionCdssConCatalogoTests`): normalización, nombre exacto, código como palabra, alias, ambigüedad, sin relación y código corto.

## Notas históricas al cierre de la feature 3 (2026-11-30; superadas por D-30/D-31)
- ESC-51 y ESC-52 (dos secundarios y sin cardinal) siguen **no ejecutables**: el CDSS puede responder «no compatible» (D-23) y P-19 provisorio bloquea el alta.
- Esta feature no resuelve V01 (feature 5) ni P-01 completo (feature 6). Con Síntomas insuficientes el alta sigue siendo válida mientras el CDSS sugiera una Patología.
- El alta del Estudio (fase 07) puede reutilizar el Diagnóstico presuntivo del Paciente o volver a consultar al CDSS: sigue abierto en P-19.
- `estudios.services.obtener_patologias_desde_cdss` devuelve códigos del CDSS sin mapearlos a `Patologia`. Esta feature no lo toca; si la fase 07 necesita el mapeo, conviene mover `_patologia_local` a un lugar común.
- Si se agrega una columna de código a `Patologia` (migración), el mapeo por nombre se reemplaza por una búsqueda exacta; hoy no hay decisión que lo pida.
- Fuera de alcance: edición del Diagnóstico presuntivo de un Paciente existente y cambio de estrategia del CDSS (P-28).

## Cierre de seguimiento
- [x] Documentación de la feature y `06-pacientes.md` actualizados.
- [x] Verificación en ejecución (2026-12-02).
- [ ] WBS compartido sincronizado (t-3-4), sin cambiar responsables ni plazos.