# Plan — Feature Órdenes del próximo día hábil revisadas por el Administrativo

**Fase:** 10 (logística)

**Objetivo:** el sistema arma la Orden del día de cada Transportista para el próximo día hábil, y el Administrativo la revisa y la ajusta, con motivo registrado, antes de que quede fija.

Instrucciones del usuario del 2026-12-09:
- «el sistema arme solo la Orden del día … para el próximo día hábil»;
- «que el administrativo pueda revisar la orden del día siguiente en una pestaña aparte … si edita, un diálogo que explique el motivo … y que queda registro; si no edita, se confirma tal cual»;
- ediciones permitidas: reordenar, quitar y agregar;
- la Orden queda fija al empezar su día.

**Análisis:** `analista-requerimientos` (2026-12-09). Se registra como D-49 (decisión del proyecto) sobre P-26.
- **Tensión registrada con O34:** «una vez establecido» se interpreta como el comienzo del día de la Orden, con apoyo en el Análisis §2.6 y en ESC-19, que solo restringe al Transportista.
- **Se modifica en D-48:** «ya emitida» pasa a «fijada».
- **Se abre P-73,** con criterios provisorios.
- **No cambian:** S07 (un Transportista por Provincia) ni Pompe urgente (D-08/E19, solo el lote).

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `.claude/skills/exoma-ux-ui/`.

**Estado:** aprobado (revisor-backend iteración 2, revisor-calidad iteración 2, 2026-12-09).

## Diseño
- **Modelo:** `CambioOrdenDelDia(RegistroInmutable)`, migración `logistica/0007`, con orden, usuario, motivo, antes y después.
- **Servicios** (`logistica/services.py`):
  - `proximo_dia_habil`;
  - `armar_ordenes_del_proximo_dia_habil`, idempotente;
  - `armar_ordenes_del_dia` (Administrativo);
  - `ordenes_para_revisar`: por Provincia, la Orden, si es editable, los cambios y los Centros que se pueden agregar, con coordenadas y el laboratorio;
  - `editar_orden_del_dia`: con `select_for_update`, 409 si la Orden es fija, 422 por validaciones, y registro del cambio.
  - El Transportista recibe 404 para una fecha futura y `ajustada_por_laboratorio`.
- **Comando:** `armar_ordenes_del_dia [--desde]`.
- **API:**
  - `GET /api/logistica/admin/ordenes-del-dia`;
  - `POST .../armar`;
  - `PUT .../{id_orden}`.
- **Frontend:**
  - `pages/admin/OrdenesDelDia.tsx`, con ruta y menú propios;
  - `MapaRecorrido`: prop `ajustada`;
  - `TareasSistema.tsx`: la tarjeta remite a la pantalla nueva y se quita el botón por Provincia y fecha.
- **Criterios provisorios (P-73):**
  - al menos una parada;
  - se pueden agregar Centros activos, con o sin Muestras, y desactivados solo si tienen Muestras;
  - no se crea una Orden desde cero;
  - un nuevo armado no pisa una Orden existente;
  - desactivar un Centro no lo quita solo de una Orden.

## Checklist
- [x] Consulta a `analista-requerimientos`.
- [x] Modelo, servicios, API, comando y frontend.
- [x] Tests: `logistica/tests_ordenes.py` y el contrato OpenAPI ↔ TypeScript.
- [x] DECISIONES v1.37 (D-49, P-73, D-48, P-26, P-68), `CONTEXTO_DOMINIO.md` v1.19, `app/AGENTS.md` v1.41, guía de la demo y planes relacionados.
- [x] `revisor-backend` (APROBADO en la iteración 2).
- [x] `revisor-calidad` (APROBADO en la iteración 2).
- [x] WBS (t-3-8-2 y t-3-8-4, 2026-12-09).

## Mejora posible (no aplicada)
- Concurrencia optimista: si dos Administrativos editan la misma Orden, el segundo guardado reemplaza al primero sin aviso. El registro antes/después deja la traza. Se podría sumar una versión esperada a `EdicionOrdenIn`.

## Cómo se verifica
- **`logistica/tests_ordenes.py`:**
  - próximo día hábil: viernes y sábado → lunes; con un lunes feriado → martes;
  - armado por Provincia: solo con Muestras e idempotente;
  - comando;
  - edición: reordenar, quitar y agregar registran el cambio, que es inmutable;
  - validaciones (422);
  - Orden fija (409) y permisos (403);
  - el Transportista no ve la Orden futura y la ve ajustada en su día;
  - listado del Administrativo;
  - botón de armado;
  - errores del armado por Provincia (antes, en `simulaciones`).
- Suite completa, `makemigrations --check`, build y lint del frontend.
