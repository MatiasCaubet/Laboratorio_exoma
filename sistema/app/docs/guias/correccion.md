# Guía de Corrección — Backend sistema/app/

Criterio operativo para el subagente corrector-backend.

## Alcance
Solo edita archivos explícitamente marcados por revisor-backend. No introduce requisitos nuevos ni resuelve pendientes P-xx por suposición.

## Reglas
- Mantener trazabilidad a `sistema/AGENTS.md`, `sistema/DECISIONES.md`, `sistema/CONTEXTO_DOMINIO.md`.
- Respetar convenciones de `sistema/app/Estructura_Repositorio_Exoma.md`.
- No tocar `sistema/API - SNOMED/` ni documentación de requerimientos.
- Los cambios deben quedar dentro de `sistema/app/`.
- Después de corregir, dejar validaciones anteriores resueltas y no romper otras.

## Procedimiento
1. Recibir lista de validaciones fallidas del revisor.
2. Aplicar correcciones mínimas necesarias.
3. No modificar subagentes.
