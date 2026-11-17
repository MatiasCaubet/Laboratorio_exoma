---
name: find-skills
description: Busca e instala agent skills del ecosistema abierto cuando el usuario pide una skill nueva o pregunta si existe una herramienta para resolver una tarea en el proyecto.
---

# Buscador e Instalador de Skills

Esta skill le indica al agente cómo buscar e instalar skills compatibles con Claude Code y OpenCode dentro de este repositorio.

## Cuándo usar esta skill

- Cuando el usuario pide buscar una skill para React, Django Ninja, Python, testing o documentación.
- Cuando el usuario pregunta si existe una skill para resolver una tarea específica.

## Reglas obligatorias para este proyecto

1. **Nunca instalar global (`-g`):** Ejecutar siempre `npx skills add` sin el flag `-g`, para que la skill quede guardada dentro del repositorio y le sirva a todo el equipo.
2. **Guardar siempre en `.claude/skills/`:** Si el instalador descarga la skill dentro de `.agents/skills/<nombre>/`, moverla inmediatamente a `.claude/skills/<nombre>/` y borrar la carpeta `.agents/` si queda vacía.
3. **Verificar calidad antes de instalar:** Priorizar skills de fuentes oficiales o reconocidas (`vercel-labs`, `anthropics`) y revisar su `SKILL.md` antes de usarla.

## Pasos para buscar e instalar

1. Ejecutar en terminal: `npx skills find <palabra-clave>` (o revisar `https://skills.sh/`).
2. Instalar en el proyecto con: `npx skills add <owner/repo> --skill <nombre-skill>`.
3. Confirmar que el archivo final quede en `.claude/skills/<nombre-skill>/SKILL.md`.