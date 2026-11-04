# AGENTS.md — Backend Django sistema/app/

**Versión:** 1.0 · **Fecha:** 2026-11-04
Fuente única de instrucciones de trabajo para el backend del laboratorio de exoma clínico.

## Cómo correr
```bash
cd sistema/app
poetry install
poetry run python manage.py migrate
poetry run python manage.py runserver
```
Configuración local en `.env`, plantilla en `.env.example`. `config/settings.py` carga variables con python-dotenv.

## Cómo testear
`pyproject.toml` no define suite de tests ni dependencias de test. El proyecto es Django+Ninja.
Cuando exista suite, el runner estándar es Django:
```
poetry run python manage.py test
```
No inventar comandos de test que no estén verificados en el repositorio.

## Convenciones de código
Ver `sistema/app/Estructura_Repositorio_Exoma.md` para arquitectura y distribución funcional propuesta.

Estructura interna de un módulo Django:
- `apps.py` configuración de app
- `models.py` entidades persistentes, relaciones y restricciones
- `controller.py` Router Ninja, rutas HTTP, llama a servicios
- `schemas.py` contratos de entrada/salida
- `services.py` operaciones de negocio, permisos, reglas, transiciones
- `queries.py` opcional, consultas reutilizables
- `admin.py`, `tests.py`, `migrations/`

Reglas de mantenibilidad:
1. Controladores pequeños, negocio en servicios.
2. Separar estado de cada entidad y condiciones de prioridad.
3. Usar transacciones y restricciones para recursos concurrentes.
4. Aislar APIs externas en `integraciones/`.
5. No crear capa Repository que replique el ORM.

## Qué no tocar
- `sistema/API - SNOMED/` — proyecto no usado, no modificar ni tomar como referencia.
- `sistema/Documentación de requerimientos/` — documentación de requerimientos, solo leer.
- `sistema/historial/` — versiones anteriores, solo referencia.
- `sistema/frontend/` — tecnología pendiente, no asumir.

## Fuentes de dominio
Precedencia operativa:
- `sistema/AGENTS.md`, `sistema/DECISIONES.md`, `sistema/CONTEXTO_DOMINIO.md`
- `sistema/Documentación de requerimientos/Productos de especificación de requerimientos/`

## Guías técnicas del backend
Documentación técnica en `sistema/app/docs/guias/`:
- `docs/guias/revision.md` — criterio de revisión
- `docs/guias/correccion.md` — criterio de corrección

## Sincronización de agentes
Si se modifica un subagente revisor o corrector, se actualizan ambas copias en el mismo cambio:
- `.claude/agents/` en raíz del repositorio
- `.opencode/agents/` en raíz del repositorio

Las rutas en los agentes usan rutas relativas a la raíz del repositorio, como los agentes existentes.
