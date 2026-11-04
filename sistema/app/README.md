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
Ver `sistema/app/AGENTS.md` para cómo correr, testear, convenciones y qué no tocar.

## Estructura
Ver `sistema/app/Estructura_Repositorio_Exoma.md`.

Módulos propuestos: `usuarios`, `pacientes`, `estudios`, `gestion_economica`, `extracciones`, `logistica`, `resultados`, `notificaciones`, `integraciones`.

## Documentación técnica
`sistema/app/docs/guias/revision.md`
`sistema/app/docs/guias/correccion.md`

## Skills
`sistema/app/skills/` para instrucciones reutilizables del backend.

## Planes
`sistema/app/plans/` — usa `plantilla.md` para cada cambio. Flujo: plan → implementación → revisor-backend → corrector-backend.
