# Plan — Validación clínica local y autoinclusión en Alta Paciente

**Fases:** 06 y 07 (WBS t-3-4)

**Objetivo:** completar la instrucción del usuario del 2026-12-04: evaluar los Síntomas SNOMED seleccionados contra `se_caracteriza`, intersectar las Patologías que cumplen V01 con las sugeridas por CDSS, autoincluir todas las coincidencias dentro de las cinco de D-01, obtener sus Genes con Apigen y conservar la instantánea usada por Alta Estudio. Auditar además la ampliación manual de Patologías y el buscador HTTP de Genes adicionales.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-04. V01 se evalúa por Patología: su Cardinal seleccionado o al menos dos Secundarios distintos de esa misma Patología. El resultado final es `V01 local ∩ CDSS ∩ D-01`; no se mezclan Secundarios de Patologías distintas. La instrucción nueva sustituye la elección de subconjuntos de P-19 por la autoinclusión de todas las coincidencias. El servidor recalcula todo al guardar. P-19 conserva el bloqueo provisorio para intersección vacía/«no compatible»; P-01 conserva la excepción familiar asintomática; P-21 conserva el retiro; P-28/P-33 quedan abiertos. Pacientes anteriores a D-30 sin instantánea no se actualizan por suposición.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** **APROBADO**. `revisor-backend` aprobó en iteración 2 y `revisor-calidad` aprobó la compuerta final sin hallazgos bloqueantes.

## Checklist de pasos
- [x] Registrar la decisión de intersección y autoinclusión sin cerrar P-01/P-19/P-21/P-28/P-33.
- [x] Implementar V01 por Patología y la whitelist D-01 en la vista previa y en el alta.
- [x] Autoincluir todas las coincidencias en backend y presentarlas como tales en `AltaPaciente.tsx`.
- [x] Conservar Apigen y `DiagnosticoPresuntivoGen`; verificar que la precarga no reconsulte el conjunto previo.
- [x] Restringir las Patologías manuales de Estudio a D-01 y conservar CT-02 y la separación obligatorio/adicional.
- [x] Evitar respuestas viejas o consultas parciales al agregar Patologías en `AltaEstudio.tsx`.
- [x] Corregir el import roto del test SNOMED y verificar SNOMED/CDSS/Apigen reales por HTTP sin exponer claves.
- [x] Actualizar `.env.example` con las variables HTTP requeridas, sin credenciales.
- [x] Agregar pruebas de Cardinal, dos Secundarios, doble filtro, autoinclusión múltiple, whitelist y bloqueos.
- [x] Completar checklists de endpoints/contratos/UI; ejecutar suite backend, migraciones en seco, typecheck, lint y build.
- [x] Revisar con `revisor-backend` hasta APROBADO y luego `revisor-calidad`.

## Archivos que toca
- `sistema/DECISIONES.md`, `CONTEXTO_DOMINIO.md`, `AGENTS.md` y `sistema/app/AGENTS.md`.
- `sistema/app/pacientes/{services.py,tests_patologias.py,tests_sintomas.py}`.
- `sistema/app/estudios/{services.py,tests.py}` y `integraciones/snomed/test_stub.py`.
- `sistema/app/.env.example` (solo placeholders/URLs públicas; las claves locales no se documentan).
- `sistema/frontend/src/pages/medico/{AltaPaciente.tsx,AltaEstudio.tsx,altaEstudioUtils.ts,altaEstudioUtils.test.ts}` y `frontend/package.json`.
- Planes de las fases 06/07 y features afectadas.
- Corrección de regresión de compilación ya existente: `frontend/src/hooks/useAuth.tsx` y `pages/Login.tsx`, solo tipos/uso del resultado de login.

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` desde `sistema/app`.
- Migraciones: `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings`; no migrar PostgreSQL compartido.
- Frontend: `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd run build`.
- HTTP real de solo lectura: búsqueda SNOMED, sugerencia CDSS y genes/búsqueda Apigen, con `simulado=False`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`, `ninja-react-contract/recursos/checklist_contrato.md` y `react-feature-ui/recursos/checklist_ui.md`.
- Revisión: `revisor-backend` iterando hasta APROBADO y compuerta final `revisor-calidad`.

## Checklists técnicos
- [x] `POST /api/pacientes/patologias-sugeridas/`: contrato explícito, rol Médico, servicio sin `request`, integraciones solo por adaptador, salida sin estrategia/códigos externos, sin escritura y errores 401/403/422/502/503 cubiertos.
- [x] `POST /api/pacientes/`: revalidación V01 ∩ CDSS ∩ D-01 en servidor, Apigen fuera de la transacción, snapshot atómico, existente sin revalidar, exención P-01 y bloqueos 400/422/503.
- [x] `GET /api/pacientes/{id}/preconfiguracion-estudio`: pertenencia y 404, datos solo de la instantánea, sin llamadas externas.
- [x] `GET /api/estudios/patologias/` y `/{id}/genes`: whitelist D-01, rol Médico/Gerente según operación y Apigen por servicio.
- [x] `GET /api/estudios/genes/` y `POST /api/estudios/`: símbolos explícitos, validación HTTP de adicionales, CT-02, unión de obligatorios y separación `agregado_por_medico`.
- [x] Contrato React: mismas rutas y campos `snake_case`; no hubo cambios de schemas de salida. Typecheck, lint y build en verde.
- [x] UI: autoinclusión sin selección de subconjunto, loading/error/empty/data, doble envío bloqueado, consultas parciales y respuestas viejas de Patologías controladas; peticiones solo por servicios.

## Evidencia de ejecución (2026-12-04)
- `poetry run python manage.py test --settings=config.test_settings`: **670 tests, OK, 14 omitidos** (omitidos preexistentes).
- `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings`: **No changes detected**.
- `npm.cmd run test`: **2 pruebas OK**, incluida la precarga tardía que conserva una Patología manual y evita duplicados.
- `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build`: **OK**.
- SNOMED real: `fiebre` devolvió 5 candidatos, publicación `2026-08-20`, `simulado=False`.
- CDSS real: `247398009` devolvió FABRY, `simulado=False`.
- Apigen real: FABRY/GLA, POMPE/GAA, MPS1/IDUA, GAUCHER/GBA1 y ASMD/SMPD1; búsqueda `GA` devolvió candidatos; `simulado=False`.
- Aceptación integral HTTP con rollback: alta Fabry + GLA, preconfiguración sin reconsulta, Estudio con Pompe + GAA y adicionales BRCA1/BRCA2 separados. Resultado `ACEPTACION_HTTP_D31_OK` y `DATOS_DE_PRUEBA_REVERTIDOS`.

## Revisión técnica
- Iteración 1: NO APROBADO por una precarga que podía reemplazar una Patología manual y por el contador `0` renderizado. Se corrigió con fusión sin duplicados del snapshot y las entradas manuales, preservación de adicionales, guard `> 0`, prueba con promesas diferidas y conversión del test SNOMED a `SimpleTestCase`. También se actualizaron comentarios históricos señalados.
- Iteración 2: **APROBADO**. La observación documental no bloqueante restante en `dar_alta_paciente` también quedó corregida antes de la compuerta final.
- Compuerta final `revisor-calidad`: **APROBADO**, V1–V14 sin hallazgos bloqueantes. Observaciones operativas conservadas: configurar SCTID reales en la base y sincronizar WBS.

## Notas
- No se inventan Síntomas, SCTID ni clasificaciones clínicas para la base local. El catálogo real lo configura el Gerente médico con SNOMED. La SQLite actual conserva datos de demostración con códigos cortos (`111`, `222`, etc.); no son válidos para el recorrido HTTP real y no se modificaron. La aceptación usó una configuración real temporal con rollback.
- La intersección vacía no se resuelve ignorando al CDSS: se mantiene el criterio provisorio de bloqueo y la tensión P-19/ESC-51/52.
- No hay migraciones ni backfill supuesto de Diagnósticos anteriores a D-30.
- No se agregan retiro de Patologías, edición del Paciente desde Estudio ni consulta CDSS en Alta Estudio.

## Cierre de seguimiento
- [x] Documentación e índice actualizados con evidencia.
- [x] Sincronización del WBS compartido pendiente e impedimento registrado: no se editó el artefacto externo desde esta sesión; no se certifica su actualización ni se cambiaron responsables/plazos.

## Corrección 2026-12-15 — listado de Patologías y coherencia con el CDSS
- El commit `242e099` hizo que `listar_patologias` devolviera solo las Patologías con Síntomas, y que Apigen aceptara cualquier nombre como código. Con eso el Gerente médico no podía cargar Síntomas a una Patología vacía y las pantallas dejaban de ofrecer algunas de las cinco. Se restituye D-01/D-31: las cinco, con o sin Síntomas, y rechazo de Patologías ajenas. Se quitan los tests de «patologías nuevas» (no ejecutaban: rol inválido; la mayoría sin aserciones) y se reemplazan por `estudios/tests_listar_patologias.py` y `estudios/tests_simbolos_apigen.py`.
- Demo: el Cardinal local de Pompe pasa a `233873004` (miocardiopatía hipertrófica); «debilidad muscular» no es cardinal para el CDSS y el alta quedaba bloqueada en modo real.
- La pantalla del Gerente explica que la asignación exige además la sugerencia del sistema externo.
- Sin resolver: el catálogo del Gerente no se valida contra el del CDSS (P-33) y la estrategia del CDSS no se configura desde el sistema (P-28; el módulo 4 de la cátedra lo contempla).
- Evidencia: suite completa 1430 OK (18 omitidos); recorrido en SQLite descartable con CDSS, SNOMED y Apigen reales y Pacientes ficticios: las cinco Patologías asignadas y preconfiguradas.
