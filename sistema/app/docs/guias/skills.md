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

## Skills disponibles

| Skill | Cuándo usarla | Recursos |
|---|---|---|
| [`django-ninja-api/`](../../../../.claude/skills/django-ninja-api/SKILL.md) | Al crear o modificar endpoints, schemas o servicios; también es criterio de revisión técnica (`revision.md`, `correccion.md`) y está incorporada al flujo de `sistema/app/AGENTS.md` | `recursos/checklist_endpoint.md`, `recursos/plantilla_modulo.md` |
| [`django-api/`](../../../../.claude/skills/django-api/SKILL.md) | Guía general de Django Ninja (estructura, routers, schemas, filtros, paginación, errores, ORM) | — |

`django-api` y `django-ninja-api` cubren temas superpuestos. **Pendiente del equipo:** unificarlas o delimitar el alcance de cada una. Mientras tanto, `sistema/app/AGENTS.md` y las guías de revisión y corrección referencian `django-ninja-api`.

## Nuevas skills

Crea una skill por patrón transversal, por ejemplo:
- `modelos-con-auditoria`
- `integraciones-externas`

Referenciala desde `sistema/app/AGENTS.md` («Skills del backend») y agregala a la tabla de «Skills disponibles» cuando esté lista.
