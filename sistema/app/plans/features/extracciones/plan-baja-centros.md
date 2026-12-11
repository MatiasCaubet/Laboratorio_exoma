# Plan — Feature Desactivación de Centros de extracción

**Fase:** 09 (extracciones), extensión de D-45

**Objetivo:** que el Administrativo pueda dar de baja un Centro de extracción sin perder su historial, y que vea qué Transportista recorre cada Centro. Instrucción del usuario del 2026-12-09: baja como desactivación reversible y Transportista de la Provincia en solo lectura (descartó varios Transportistas por Provincia).

**Análisis:** `analista-requerimientos` (2026-12-09).
- **Firme:** S07 y ESC-19 (un Transportista por Provincia); O34 y ESC-19 (Orden del día fija una vez emitida); O30 I4 y V08 (solo el Paciente cancela); S10 (Centro externo, sin estados).
- **Decisión del proyecto:** D-48, que modifica D-45 («No hay baja»).
- **Pendiente:** P-72 (efectos de un Centro desactivado), con criterio provisorio. Siguen abiertos P-27, P-26, P-16 y P-63.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `.claude/skills/exoma-ux-ui/`.

**Estado:** aprobado (revisor-backend y revisor-calidad, iteración 1, 2026-12-09).

## Diseño
- **Modelo:** `CentroDeExtraccion.fecha_desactivacion` (nula = activo), migración `extracciones/0007`.
- **Servicios** (`extracciones/services.py`):
  - `desactivar_centro` y `reactivar_centro` (Administrativo, `select_for_update`, 409 si ya está en ese estado, 404 si no existe);
  - `_validar_centro_para_turno`: disponibilidad y reserva rechazan un Centro desactivado (400) e inexistente (404);
  - `centros` del Paciente usa `queries.centros_activos()`.
- **Consultas** (`extracciones/queries.py`): `centros_activos`, `centros_admin` (con el Transportista de la Provincia y la cantidad de Turnos futuros no cancelados) y `centros_para_orden_del_dia` (activos o desactivados con Muestras Listo para retirar).
- **Orden del día:** `cargar_orden_del_dia` usa `centros_para_orden_del_dia`. En esta feature también la usaba `generar_orden_del_dia_de_provincia`; desde el 2026-12-09 el botón usa `centros_con_muestras_por_retirar`, que incluye los desactivados con Muestras (ver `plans/features/logistica/plan-orden-por-cercania.md`).
- **API:** `POST /api/extracciones/admin/centros/{id}/desactivar` y `/reactivar`. `CentroAdminOut` para el Administrativo; el Paciente conserva `CentroOut` sin el Transportista.
- **Frontend:** `pages/admin/Centros.tsx`:
  - columna Transportista, con «Sin transportista» si la Provincia no tiene;
  - marca «Desactivado»;
  - botón Desactivar/Reactivar. Desactivar pide confirmación con la cantidad de turnos reservados que se conservan.

## Qué no hace (P-72)
- No cancela Turnos ni avisa a Pacientes o Médicos.
- No rechaza el aviso del Centro de un Turno existente.
- No modifica Órdenes del día ya emitidas.
- No bloquea nada si la Provincia no tiene Transportista: solo lo muestra.
- No permite elegir otro Transportista para el Centro (uno por Provincia, S07; reasignación: P-69).

## Checklist
- [x] Consulta a `analista-requerimientos`.
- [x] Modelo, migración, servicios, consultas, endpoints y frontend.
- [x] Tests `extracciones/tests_centros.py` (`DesactivarCentrosTests`).
- [x] DECISIONES (D-48, P-72, anotaciones en D-45 y P-27) y `app/AGENTS.md` v1.39.
- [x] `revisor-backend` (APROBADO en la iteración 1; sus 4 observaciones aplicadas).
- [x] `revisor-calidad` (APROBADO en la iteración 1).

## Cómo se verifica
- **Tests** (`DesactivarCentrosTests`):
  - desactivar conserva el Turno futuro, lo informa en `turnos_futuros`, saca el Centro del listado y de la disponibilidad del Paciente, y lo deja en el listado del Administrativo;
  - reactivar lo vuelve a ofrecer; repetir la misma acción da 409;
  - solo el Administrativo (403 para el Paciente) y 404 si el Centro no existe;
  - Transportista de la Provincia o null, y el Paciente no lo recibe;
  - Orden del día sin desactivados salvo con Muestras por recoger.
- Suite completa, `makemigrations --check`, build y lint del frontend.
- Checklist de endpoints: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`.

## Cierre de seguimiento
- [x] WBS compartido sincronizado (t-3-7-2, 2026-12-09).
