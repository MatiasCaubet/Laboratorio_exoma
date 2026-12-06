# Guía de Corrección — Backend sistema/app/

Criterio operativo para el subagente corrector-backend, o para el agente principal cuando corrige directamente. Subordinada a `sistema/AGENTS.md` (padre; prevalece ante conflicto) y `sistema/app/AGENTS.md` («Flujo de trabajo y calidad», paso 5).

## Alcance
Solo edita archivos explícitamente marcados por revisor-backend o revisor-calidad. No introduce requisitos nuevos ni resuelve pendientes P-xx por suposición.

## Reglas
- Mantener trazabilidad a `sistema/AGENTS.md` y `sistema/DECISIONES.md`.
- Respetar convenciones de `sistema/Estructura_Repositorio_Exoma.md` y de las skills aplicadas (API: `.claude/skills/django-ninja-api/SKILL.md`).
- No tocar la API SNOMED externa ni documentación de requerimientos. El contrato de integración está en `sistema/app/docs/integraciones/snomed/CONTRATO_API.md`; el código de la API está en el tag `archivo-api-snomed`.
- Los cambios deben quedar dentro de `sistema/app/`.
- Resolver las validaciones fallidas sin romper otras.
- No modificar subagentes.

## Procedimiento
1. Recibir la lista de validaciones fallidas y el número de iteración.
2. Aplicar las correcciones mínimas necesarias.
3. Informar al agente principal qué archivos cambiaron y qué falla resuelve cada cambio.
4. El agente principal vuelve a invocar a revisor-backend con el número de iteración siguiente y el informe anterior. El ciclo se repite hasta APROBADO; luego sigue la compuerta final de revisor-calidad.
