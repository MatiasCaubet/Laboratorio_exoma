# Skills del backend

Carpeta para skills reutilizables del backend `sistema/app/`.

Una skill es una instrucción reutilizable que se carga en el contexto principal, no un subagente aislado. Útil para patrones repetitivos sin necesidad de delegar.

Estructura sugerida:
```
skills/
  <nombre>/
    SKILL.md
    recursos/
```

## Skills disponibles

| Skill | Cuándo usarla | Recursos |
|---|---|---|
| [`django-ninja-api/`](django-ninja-api/SKILL.md) | Al crear o modificar endpoints, schemas o servicios; también es criterio de revisión técnica | `recursos/checklist_endpoint.md`, `recursos/plantilla_modulo.md` |

En Claude Code también se puede invocar como `/django-ninja-api`: el puntero está en `.claude/skills/django-ninja-api/SKILL.md`, en la raíz del repositorio, y remite a este archivo sin duplicarlo.

## Nuevas skills

Crea una skill por patrón transversal. Candidatas:
- `modelos-con-auditoria`
- `integraciones-externas`

Referenciala desde `sistema/app/AGENTS.md` («Skills del backend») cuando esté lista. Si además querés invocarla desde Claude Code, agregá un puntero en `.claude/skills/<nombre>/SKILL.md` que solo remita al archivo de esta carpeta.
