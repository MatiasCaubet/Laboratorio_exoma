# Skills del backend

Las skills reutilizables del proyecto se gestionan con Claude Code en `.claude/skills/`.

Una skill es una instrucción reutilizable que se carga en el contexto principal, no un subagente aislado. Útil para patrones repetitivos sin necesidad de delegar.

Estructura sugerida:
```
.claude/skills/
  <nombre>/
    SKILL.md
    recursos/
```

Criterio de skill real:
* Carpeta `<nombre>` dentro de `.claude/skills/`.
* Archivo `SKILL.md` con frontmatter YAML que incluya `name` y `description`.
* `name` debe coincidir con el nombre de la carpeta.
* `description` clara que permita descubrimiento automático.

Crea una skill por patrón transversal, por ejemplo:
- `django-ninja-router`
- `modelos-con-auditoria`
- `integraciones-externas`

Referencia desde `sistema/app/AGENTS.md` cuando esté lista.
