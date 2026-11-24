# Plan — Feature bandeja del Administrativo, Avisos internos y dictado por voz

**Fase:** 12

**Objetivo:** incorporar sin stubs ni mocks tres tareas de t-3-12 elegidas por el usuario el 2026-11-24:
- t-3-12-1, bandeja de actividades pendientes del Administrativo (Firme: D-17, O47, ESC-70);
- t-3-12-3, lista de Avisos internos (Deseable: ESC-48, O41 I3);
- t-3-12-4, dictado por voz del resumen de historia clínica (Deseable: ESC-64, Análisis v1.1 §2.2).

El resto de t-3-12 queda fuera: Chatbot, segundo factor y recordatorio necesitan credenciales o SMTP que no hay; el mapa de seguimiento, las direcciones de los centros (P-27); la optimización de recorridos, la API 9 y P-11; el QR de cupones no se eligió.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-24.
- La bandeja respeta las restricciones de O47 y ESC-70: no es del Administrador general; sin reparto, prioridades ni vencimientos; no convierte en trámite manual la integración con el Ministerio ni altera el armado automático (D-18).
- Grupos: generación de presupuesto (Firme, ESC-70); decisión de obra social (ESC-14, ESC-39); sellado (D-27); retiro de FedEx (ESC-21, D-24); y, solo de lectura, lotes esperando al Ministerio. El catálogo y que sea compartida son criterio provisorio de P-23.
- Avisos: cada usuario ve los suyos (ESC-48 «cualquier rol»). Leído/no leído no está documentado y no se agrega (P-12).
- Dictado: el motor no está definido; el procesamiento del audio por el navegador se registra como P-42.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (backend), `react-feature-ui` y `ninja-react-contract` (frontend).

**Estado:** código aprobado el 2026-11-24 (`revisor-backend` iteración 1 y `revisor-calidad` iteración 2). Falta el recorrido manual en Chrome.

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-11-24).
- [x] `notificaciones/queries.py`: grupos de la bandeja y Avisos del usuario.
- [x] Servicios con `requiere_rol(ADMINISTRATIVO)` para la bandeja y sesión para los Avisos.
- [x] Endpoints `GET /api/notificaciones/bandeja`, `/bandeja/{grupo}` (paginado, 404 si el grupo no existe) y `/mis-avisos` (paginado).
- [x] Pantallas: Bandeja del Administrativo conectada (grupos, elementos, detalle con circuito del Estudio y enlace a la pantalla que resuelve), «Mis avisos» para todos los roles y botón «Dictar» en el resumen de AltaPaciente.
- [x] Tests: conteo de cada grupo, solo lectura del grupo del Ministerio, no transiciona estados, 404, paginación, 401/403 y Avisos propios.
- [x] DECISIONES v1.10 (P-23 y P-12 provisorios, P-42) y `app/AGENTS.md` v1.6 (CT).
- [x] `revisor-backend` (iteración 1) y `revisor-calidad` (iteración 2) en APROBADO. En la iteración 1 de calidad se corrigió el circuito del Estudio (alternativa Por pagar / Pendiente de autorización, D-28), se mostró P-14 y se arreglaron las filas P-12 y P-23 de DECISIONES.
- [ ] Recorrido manual en Chrome.

## Archivos que toca
- sistema/app/notificaciones/: queries.py (nuevo), services.py, schemas.py, controller.py y tests.py
- sistema/frontend/src/: pages/admin/Bandeja.tsx, pages/Avisos.tsx (nuevo), pages/medico/AltaPaciente.tsx, hooks/useDictado.ts (nuevo), services/notificaciones.ts (nuevo), types/index.ts, routes/routes.tsx y layout/Sidebar.tsx
- sistema/DECISIONES.md y sistema/app/AGENTS.md

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` y `makemigrations --check --dry-run` (sin migraciones).
- Frontend: `npm run typecheck`, `npm run lint` (sin errores nuevos) y `npm run build`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`, ver abajo.
- Revisión: revisor-backend (iteraciones hasta APROBADO) y luego revisor-calidad.
- Criterios: sistema/app/docs/guias/revision.md.

### Checklist de endpoints
| Punto | bandeja | bandeja/{grupo} | mis-avisos |
|---|---|---|---|
| Auth (`django_auth`) y rol en el servicio | Administrativo | Administrativo | cualquier usuario autenticado |
| Pertenencia | bandeja compartida (P-23) | ídem | solo Avisos propios |
| Errores | 401, 403 | 401, 403, 404 | 401 |
| Mutaciones | ninguna | ninguna | ninguna |
| Paginación | no (5 grupos) | `PageNumberPagination`, 20 | `PageNumberPagination`, 20 |
| Consultas | un `count()` por grupo | `select_related` del Paciente; lotes con `Count("muestras")` | `select_related("id_estudio")` |
| Tests | sí | sí | sí |

## Notas
- La fase 12 y la pantalla AltaPaciente (fase 06) son de otros colegas; el usuario eligió estas tareas sabiendo eso. Hay que avisarles.
- AltaPaciente sigue siendo la maqueta de la fase 04: el resumen dictado queda en el estado local hasta que la fase 06 conecte el alta.
- Caso borde heredado de la fase 08 (revisor-backend, iteración 1): `registrar_decision_autorizacion` admite una decisión Autorizada sobre un Estudio en Creado sin cambiar su estado. Si ese Estudio no tiene Presupuesto, sigue contando en «Generación de presupuesto». Es un defecto de la fase 08, no de la bandeja; queda informado a su responsable.
- El grupo de decisión de obra social incluye los Estudios rechazados, porque después de un rechazo se puede registrar una decisión favorable (ESC-39).

## Cierre de seguimiento
- [x] Plan global y plan de la fase 12 actualizados.
- [x] WBS compartido sincronizado (t-3-12-1, t-3-12-3 y t-3-12-4), en curso hasta el recorrido manual.
- [ ] Avisar a los responsables: fase 12 (bandeja), fase 06 (dictado en AltaPaciente; ESC-64 ep. 5 depende del alta conectada) y fase 08 (caso borde de la decisión Autorizada sobre un Estudio Creado).
- [ ] Maquetas desalineadas con decisiones posteriores: Admin_Bandeja.dc.html línea 66 (Ministerio) frente al criterio provisorio de P-23, y README del Prototipo línea 12 (sellado) frente a D-27.
