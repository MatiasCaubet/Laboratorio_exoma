# Backend Django – Laboratorio de exoma clínico

Backend del sistema core en `sistema/app/`.

## Arranque rápido
```bash
cd sistema/app
poetry install
cp .env.example .env
poetry run python manage.py migrate  # solo base local; nunca compartida sin aviso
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

## Verificación aislada y datos iniciales

poetry run python manage.py test --settings=config.test_settings usa SQLite en memoria. La configuración test_postgres_settings está reservada a la instancia desechable local del puerto 55441, usuario exoma_test; no usa DATABASE_URL.

Después de migrar una base local: poetry run python manage.py cargar_datos_iniciales --catalogos catalogos.json. Archivo: {"especialidades":[{"nombre":"valor del equipo"}],"provincias":[{"nombre":"valor del equipo"}]}. Sin archivo, solo seis roles y cinco patologías. No habilita un catálogo clínico incompleto.

Integraciones: leer docs/guias/conciliacion_genlab.md antes del contrato particular.
