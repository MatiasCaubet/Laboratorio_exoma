# Plan — Feature skill de API con Django Ninja e incorporación al flujo

**Fase:** transversal (herramienta de trabajo; la aplican las features de la fase 01 en adelante).

**Objetivo:** crear una skill reutilizable para implementar la API del sistema e incorporarla al flujo de trabajo y calidad del backend. Instrucción del usuario del 2026-11-11. El usuario pidió tomar como referencia Django REST Framework, pero al señalarse el conflicto con el stack vigente eligió una skill para **Django Ninja**.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-11 sobre roles (D-22), acceso por rol y pertenencia (R-01, D-15, D-19, E15), RNF (Análisis v1.1 §3, D-21), transiciones (O01, R-04, CT-02 a CT-07, PO-20261021 §9), límites del core (D-17, D-18, D-20, D-23, D-24 y P-02, P-03, P-10, P-16, P-17, P-18, P-25) y listados (D-17, D-08, S07 I8, P-23, P-26). Lo no documentado (autenticación, formato de errores, paginación) queda como CT o pendiente técnico.

**Skills aplicadas:** no aplica: este plan crea la skill.

**Estado:** aprobado (v1.0: revisor-calidad, iteración 4; adaptación post-merge v1.1: revisor-calidad, iteración 1; 2026-11-11)

## Checklist de pasos
- [x] Verificar versiones instaladas (django-ninja 1.7.1, Django 6.1.2, Pydantic 2.14.1) y el comportamiento de `TestClient`, `SessionAuth` y la paginación en el código instalado.
- [x] Crear `SKILL.md`, `recursos/checklist_endpoint.md` y `recursos/plantilla_modulo.md`.
- [x] Pasar `app/AGENTS.md` a v1.3: archivar v1.2 en `historial/`, agregar el paso 5 del flujo de lectura, los pasos 2–4 del flujo de calidad, la sección «Skills del backend» y dos criterios técnicos (framework de API; autenticación como pendiente técnico).
- [x] Referenciar la skill en `docs/guias/revision.md`, `docs/guias/correccion.md`, `plans/plantilla.md` y `skills/README.md` (hoy `plantilla-feature.md` y `docs/guias/skills.md`).
- [x] Agregar el puntero `.claude/skills/django-ninja-api/SKILL.md` en la raíz del repositorio.
- [x] Revisión de `revisor-calidad` hasta APROBADO (v1.0, iteración 4).
- [x] Merge de `origin/development`: mover la skill completa a `.claude/skills/django-ninja-api/` (se elimina el puntero y `sistema/app/skills/`), mover este plan a `plans/features/`, resolver conflictos en `app/AGENTS.md`, `revision.md`, `correccion.md` y `docs/guias/skills.md`, y actualizar `plantilla-feature.md`.
- [x] Skill v1.1: adoptar la autenticación (`django_auth`) y el helper `requiere_rol` en `usuarios/services.py` que fija `plans/fases/01-base-tecnica.md`; el criterio de autenticación de `app/AGENTS.md` deja de ser pendiente.
- [x] Revisión de `revisor-calidad` de la adaptación hasta APROBADO (iteración 1).

## Archivos que toca
- .claude/skills/django-ninja-api/ (nuevo; SKILL.md y recursos/)
- sistema/app/AGENTS.md, sistema/historial/app_AGENTS_v1.2_2026-11-07.md
- sistema/app/docs/guias/revision.md, sistema/app/docs/guias/correccion.md
- sistema/app/plans/plantilla-feature.md, sistema/app/plans/features/plan-skill-django-ninja-api-matias-caubet.md
- sistema/app/docs/guias/skills.md

## Cómo se verifica
- Tests: no aplica, porque no hay cambios de código ejecutable.
- Revisión: `revisor-calidad`. No hay cambios de código ejecutable para `revisor-backend`.

## Notas
- No se modifica código existente. La skill señala que `logistica/schemas.py` usa `str` para fechas. Además, `logistica/controller.py` hoy no declara `auth` ni aplica el control de rol (tiene comentarios pendientes). Ambos se corrigen al trabajar en ese módulo, con su propio plan.
- Valor persistido de `Rol.nombre`: la skill sigue modelo_datos ítem 28 / D-22 («Administrativo») y señala la diferencia con la denominación del LEL S05.
- Iteración 1 de revisor-calidad: NO APROBADO (P-01 en el schema, alcance de la Facility y del Bot en §9, `auth` en los ejemplos, literal del rol Administrativo). Corregido en la iteración 2.
- Iteración 2: NO APROBADO (el bloque «Sí se reciben» partía la tabla de §9). Corregido en la iteración 3, junto con la cita de la zona gris 10 y la reubicación de un ítem del checklist.
- Iteración 3: NO APROBADO (dos ítems del checklist unidos en una línea). Iteración 4: APROBADO.
- Autenticación: en v1.0 figuraba como pendiente técnico; tras el merge se adopta lo que fija la fase 01 (CT del equipo, no requisito del PO).
- `.claude/skills/django-api/` (de otro integrante, llegó con el merge) se superpone con esta skill. Pendiente del equipo: unificarlas o delimitar alcances (registrado en `docs/guias/skills.md`).
