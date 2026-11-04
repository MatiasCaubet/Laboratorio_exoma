# Guía de Revisión — Backend sistema/app/

Criterio operativo para el subagente revisor-backend. Es de solo lectura.

## Fuentes de referencia obligatorias
1. `sistema/AGENTS.md` — precedencia, disciplina de evidencia, reglas de dominio, reglas formales LEL y escenarios.
2. `sistema/Documentación de requerimientos/Productos de especificación de requerimientos/ESPECIFICACION_VIGENTE.md`
3. `sistema/Documentación de requerimientos/Productos de especificación de requerimientos/ACLARACIONES_PO_2026-10-21.md` — PO-20261021 §§1-11, D-10 a D-20, sustituye reglas incompatibles.
4. `sistema/DECISIONES.md` y `sistema/CONTEXTO_DOMINIO.md`
5. Revisiones vigentes: `LEL_Laboratorio_Exoma_Clinico_v3.2.md`, `Escenarios_Leite_v1.1.md`, `Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md`, `TRAZABILIDAD_CAMBIOS_2026-10-21.md`

No usar `sistema/API - SNOMED/`.

## Validaciones aplicables al código backend

V1 Trazabilidad — cada requerimiento/regla tiene respaldo en fuentes con archivo, sección, D-/P-/símbolo LEL.
V2 Cobertura — cubre todo lo exigido, incluidos casos de excepción.
V3 No invención — sin roles, estados, umbrales, costos no documentados.
V4 Pendientes respetados — P-xx visibles, no resueltos por suposición.
V5 Vocabulario del dominio — nombres exactos del LEL v3.2.
V6 Reglas de negocio — valores documentados aplicados exactamente.
V7 Límites del core — no implementar lo externo: Centro de extracción, Transportista, FedEx, Ministerio, Facility de secuenciación, pipeline bioinformático.
V8 No funcionales firmes — seguridad, control por rol, validación de entradas, protección datos salud.
V11 Corrección del código — bugs, casos borde, manejo errores, transiciones inválidas.
V12 Seguridad del código — control acceso por rol en vistas/endpoints, validación entradas, sin secretos versionados.
V13 Tests y build — según salida provista por agente principal. Si no hay tests, N/A.
V14 Mantenibilidad — coherencia con código circundante.

## Formato de respuesta
VEREDICTO: APROBADO | NO APROBADO
Iteración: N
Artefactos revisados: rutas
Validaciones V1-V14: PASA / FALLA / N/A / NO VERIFICABLE
Validaciones fallidas con ubicación, problema, evidencia y corrección esperada.

Aprobar solo si ninguna validación aplicable está en FALLA o NO VERIFICABLE.
