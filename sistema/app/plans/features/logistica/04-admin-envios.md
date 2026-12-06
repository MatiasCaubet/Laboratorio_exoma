# Plan — Administrativo: Envíos, Sellado y FedEx

**Fase:** 10 · **WBS:** t-3-8-4 y t-3-8-5 · **Feature:** 04

**Objetivo:** completar CSV/PDF, sellado posterior a Autorización, programación de FedEx y seguimiento hasta **En viaje a la Facility de secuenciación**, sin callback y sin duplicar recursos externos.

**Análisis:** D-24/D-27, D-02, D-14, N-01, ESC-21/22/23/24/25, V13–V14, E13–E16, R-04; zona 17 y P-03. La URL de estado la devuelve FedEx y RETIRADO significa fecha alcanzada, no confirmación física.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** **APROBADO**. `revisor-backend` APROBADO en iteración 2 y `revisor-calidad` APROBADO en iteración 1. Implementación, pruebas automatizadas y recorrido manual completados; WBS pendiente.

## Evidencia actual
- CSV/PDF, sellado, programación y actualización de retiros en `services.py`.
- Endpoints CSV, PDF, sellado y retiro en `controller.py`.
- `pages/admin/Envios.tsx` conectada y comando `consultar_retiros_fedex`.
- Consulta a `analista-requerimientos` del 2026-12-03: las cuatro cantidades son un criterio técnico de presentación sobre `Estudio.estado`, no nuevas actividades ni estados; el acceso es de solo lectura y P-03 impide agregar E13→E14.
- No se creará un endpoint de resumen: `GET /api/estudios/administrativo?estado=<N-01>&pagina=1&por_pagina=1` ya devuelve `count` global para el Administrativo. `Envios.tsx` reutilizará `listarEstudiosAdministrativo` cuatro veces, sin exponer datos clínicos adicionales ni acciones sobre las cuatro situaciones.
- Las precondiciones, la validación https de la URL devuelta y la conciliación de Ministerio ya tienen implementación y pruebas en `logistica/services.py` y `logistica/tests.py`.
- La auditoría detectó una brecha en FedEx: si el proveedor creaba el retiro y fallaba el guardado local, el reintento podía crear otro porque solo se verificaba `id_retiro_fedex`. Antes de invocar al proveedor se persistirá `fecha_hora_retiro_fedex` como marca técnica de solicitud iniciada; una respuesta incierta o una falla posterior conserva esa marca y bloquea reemisiones hasta conciliar. No agrega campos, migraciones ni estados de dominio.
- `revisor-backend`, iteración 1: NO APROBADO porque la UI solo recargaba tras éxito y podía conservar el formulario después de un 502/503 con marca ya persistida. Se corrige recargando también tras el error de programación y restaurando después el mensaje original.

## Checklist de pasos
- [x] Validar URL https y sellado antes de llamar a FedEx; impedir retiros duplicados ante fallo de guardado o reintento.
- [x] Revisar generación de autorización de Ministerio y archivos, sin dejar autorizaciones externas inconciliables con rollback local.
- [x] Verificar sellado posterior a Autorización y no reapertura.
- [x] Verificar retiro único, URL devuelta, franja 9–18 y `retiro_fedex_simulado` propagado.
- [x] Completar el seguimiento de estudios en solo lectura con las cuatro situaciones: **En viaje a la Facility de secuenciación**, **Siendo procesado en la Facility de secuenciación**, **Datos crudos recibidos desde la Facility de secuenciación** y **En análisis de un bioinformático**, usando los estados ya existentes en `Estudio`, sin botones ni acciones administrativas y sin agregar E13→E14 mientras P-03 siga abierto.
- [x] Verificar etiquetas N-01 completas, cantidades y ausencia de acciones administrativas en las cuatro situaciones, con contratos `Estudio`/consultas y pruebas de listado.
- [x] Revisar rótulos P-23/zona 17/P-03 y ausencia de callback, luego revisión técnica y compuerta de calidad.

## Evidencia de aceptación (2026-12-03)
- **507 tests OK, 14 skips** explícitos; **46 tests de Logística OK, 4 skips** por PostgreSQL; 26 tests focalizados de envíos y listado administrativo OK. `makemigrations --check --dry-run`: **No changes detected**.
- `npm.cmd run typecheck`, `lint` y `build`: exitosos (132 módulos). Contrato verificado contra `estudios/controller.py`, `EstudioPageOut` y los valores de `EstadoEstudio`; no se agregó ningún endpoint.
- Recorrido manual en Chrome con SQLite y archivos temporales aislados: las cuatro consultas devolvieron HTTP 200 y las cantidades **2 / 1 / 1 / 1**, independientes de la página. La sección tiene cuatro tarjetas y **cero** botones, enlaces, inputs o selectores.
- CSV (465 bytes) y PDF de Autorización (822 bytes) descargados. Sellado HTTP 200 y retiro simulado HTTP 201, con URL https devuelta y marca «Simulado». No se ejecutó la transición a En viaje ni se tocó el retiro real preexistente.
- Caso de error posterior a la creación externa: POST de retiro HTTP 503; la interfaz recargó, mantuvo «Servicio externo no disponible», ocultó el formulario y mostró «Solicitud de retiro pendiente de conciliación». El registro del cliente simulado confirmó **una sola llamada externa**.
- Base SQLite, semilla, media y servidores temporales eliminados/detenidos. No se modificó `.env` ni PostgreSQL compartido.

## Archivos que toca
- `logistica/services.py`, `schemas.py`, `controller.py`, `queries.py`, `tests.py`.
- `integraciones/fedex/`, `integraciones/simuladores.py` y comandos relacionados.
- `frontend/src/pages/admin/Envios.tsx`, `services/logistica.ts`, `types/index.ts`.

## Cómo se verifica
- Tests D-27, ESC-21/22, URL inválida, retiro duplicado, rollback y conciliación externa.
- Verificar lote, Muestras y Estudios en **En viaje a la Facility de secuenciación** mediante comando.
- Typecheck, lint, build y recorrido manual.

## Cierre de seguimiento
- [x] `revisor-backend` APROBADO (iteración 2); el hallazgo de recarga tras 502/503 quedó corregido y verificado en Chrome.
- [x] `revisor-calidad` APROBADO (iteración 1), sin hallazgos bloqueantes.
- [ ] Evidencia vinculada en WBS o impedimento registrado (pendiente; no se marca como sincronizado).
