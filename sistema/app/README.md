# Backend Django – Laboratorio de exoma clínico

Backend del sistema core en `sistema/app/`.

## Arranque rápido
```bash
cd sistema/app
poetry install
cp .env.example .env
poetry run python manage.py migrate
poetry run python manage.py runserver
```

## Instrucciones de trabajo
Ver `sistema/app/AGENTS.md` para cómo correr, testear, convenciones, flujo de trabajo y calidad, y qué no tocar.

## Estructura
Ver `sistema/Estructura_Repositorio_Exoma.md`.

## Documentación técnica
`sistema/app/docs/guias/revision.md`
`sistema/app/docs/guias/correccion.md`

## Skills
Las skills reutilizables se gestionan con Claude Code en `.claude/skills/<nombre>/SKILL.md`. Guía: `sistema/app/docs/guias/skills.md`.

## Planes
`sistema/app/plans/` — usa `plantilla-fase.md` para fases y `plantilla-feature.md` para features. Flujo: ver «Flujo de trabajo y calidad» en `sistema/app/AGENTS.md`.
