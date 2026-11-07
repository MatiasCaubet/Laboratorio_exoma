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

Crea una skill por patrón transversal, por ejemplo:
- `django-ninja-router`
- `modelos-con-auditoria`
- `integraciones-externas`

Referencia desde `sistema/app/AGENTS.md` cuando esté lista.
