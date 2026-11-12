# Guía de Revisión — Backend sistema/app/

Criterio operativo para el subagente revisor-backend. Es de solo lectura. Subordinada a `sistema/AGENTS.md` (padre; prevalece ante conflicto) y `sistema/app/AGENTS.md`, cuyo «Flujo de trabajo y calidad» ubica esta revisión antes de la compuerta final de `revisor-calidad`.

## Fuentes de referencia
Siempre, según el flujo de lectura de `sistema/app/AGENTS.md`:
1. `sistema/AGENTS.md` — §3 precedencia, §4 evidencia, §5 vocabulario, §7 reglas de dominio.
2. `sistema/DECISIONES.md` — D/P/CT aplicables.
3. `sistema/app/AGENTS.md` y `sistema/Estructura_Repositorio_Exoma.md` — convenciones técnicas. Para endpoints, schemas y servicios, `.claude/skills/django-ninja-api/SKILL.md` y su `recursos/checklist_endpoint.md` como criterio técnico de apoyo en V5, V8, V11, V12 y V14. Lo que la skill marca como CT se verifica como criterio técnico, no como requisito del PO.
4. El análisis de `analista-requerimientos` y el plan de `sistema/app/plans/fases/` o `sistema/app/plans/features/` que provee el agente principal.

Cuando una validación lo requiera, consultar puntualmente las revisiones vigentes que indica `sistema/Documentación de requerimientos/Productos de especificación de requerimientos/ESPECIFICACION_VIGENTE.md` (aclaraciones PO-20261021, LEL v3.2, escenarios, análisis, trazabilidad) y, para pantallas, `sistema/Documentación de requerimientos/Prototipo/`. Si el análisis necesario excede una lectura puntual, dejar la validación NO VERIFICABLE con la consulta concreta para `analista-requerimientos`.

El contrato vigente de integración SNOMED es `sistema/app/docs/integraciones/snomed/CONTRATO_API.md`, según D-09. El código de la API está en el tag git `archivo-api-snomed` y la API sigue desplegada en Supabase.

## Insumos
Archivos cambiados (o `git diff`), salida real de tests y build con el comando usado, análisis y plan. En iteraciones siguientes: número de iteración e informe anterior; verificar primero cada falla previa y después revisar todo de nuevo.

## Validaciones aplicables al código backend

V1 Trazabilidad — cada requerimiento/regla tiene respaldo en fuentes con archivo, sección, D-/P-/símbolo LEL.
V2 Cobertura — cubre todo lo exigido, incluidos casos de excepción.
V3 No invención — sin roles, estados, umbrales, costos no documentados.
V4 Pendientes respetados — P-xx visibles, no resueltos por suposición.
V5 Vocabulario del dominio — nombres exactos del LEL v3.2.
V6 Reglas de negocio — valores documentados aplicados exactamente.
V7 Límites del core — no implementar lo externo: Centro de extracción, Transportista, FedEx, Ministerio, Facility de secuenciación, pipeline bioinformático y APIs externas (incluida la API de patologías a partir de síntomas, S22). La API SNOMED la desarrolla el equipo (D-09), sin atribuirle sugerir patologías.
V8 No funcionales firmes — seguridad, control por rol, validación de entradas, protección datos salud.
V9 Conformidad formal — N/A en código (aplica a artefactos de requerimientos).
V10 Consistencia — el código no contradice el plan, el LEL, DECISIONES, el prototipo vigente ni otro código del repositorio.
V11 Corrección del código — bugs, casos borde, manejo errores, transiciones inválidas.
V12 Seguridad del código — control acceso por rol en vistas/endpoints, validación entradas, sin secretos versionados.
V13 Tests y build — según salida provista por agente principal. Si no hay tests, N/A.
V14 Mantenibilidad — coherencia con el código circundante y con `sistema/Estructura_Repositorio_Exoma.md`. No bloqueante salvo que afecte la corrección.

## Formato de respuesta
VEREDICTO: APROBADO | NO APROBADO
Iteración: N
Artefactos revisados: rutas
Validaciones V1-V14: PASA / FALLA / N/A / NO VERIFICABLE
Validaciones fallidas con ubicación, problema, evidencia y corrección esperada.
Seguimiento de la iteración anterior (si N > 1).
Consultas pendientes para `analista-requerimientos` (si hay NO VERIFICABLE).

Aprobar solo si ninguna validación aplicable está en FALLA o NO VERIFICABLE (V14 en FALLA no bloquea).
