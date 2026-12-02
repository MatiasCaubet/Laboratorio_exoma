# Plan — Administrativo: Envíos, Sellado y FedEx

**Fase:** 10 · **WBS:** t-3-8-4 y t-3-8-5 · **Feature:** 04

**Objetivo:** completar CSV/PDF, sellado posterior a Autorización, programación de FedEx y seguimiento hasta **En viaje a la Facility de secuenciación**, sin callback y sin duplicar recursos externos.

**Análisis:** D-24/D-27, D-02, D-14, N-01, ESC-21/22/23/24/25, V13–V14, E13–E16, R-04; zona 17 y P-03. La URL de estado la devuelve FedEx y RETIRADO significa fecha alcanzada, no confirmación física.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** circuito implementado; faltan compensación externa y secciones Facility.

## Evidencia actual
- CSV/PDF, sellado, programación y actualización de retiros en `services.py`.
- Endpoints CSV, PDF, sellado y retiro en `controller.py`.
- `pages/admin/Envios.tsx` conectada y comando `consultar_retiros_fedex`.

## Checklist de pasos
- [ ] Validar URL https y sellado antes de llamar a FedEx; impedir retiros duplicados ante fallo de guardado o reintento.
- [ ] Revisar generación de autorización de Ministerio y archivos, sin dejar autorizaciones externas inconciliables con rollback local.
- [ ] Verificar sellado posterior a Autorización y no reapertura.
- [ ] Verificar retiro único, URL devuelta, franja 9–18 y `retiro_fedex_simulado` propagado.
- [ ] Completar el seguimiento de estudios en solo lectura con las cuatro situaciones: **En viaje a la Facility de secuenciación**, **Siendo procesado en la Facility de secuenciación**, **Datos crudos recibidos desde la Facility de secuenciación** y **En análisis de un bioinformático**, usando los estados ya existentes en `Estudio`, sin botones ni acciones administrativas y sin agregar E13→E14 mientras P-03 siga abierto.
- [ ] Verificar etiquetas N-01 completas, cantidades y ausencia de acciones administrativas en las cuatro situaciones, con contratos `Estudio`/consultas y pruebas de listado.
- [ ] Revisar rótulos P-23/zona 17/P-03 y ausencia de callback, luego revisión técnica y compuerta de calidad.

## Archivos que toca
- `logistica/services.py`, `schemas.py`, `controller.py`, `queries.py`, `tests.py`.
- `integraciones/fedex/`, `integraciones/simuladores.py` y comandos relacionados.
- `frontend/src/pages/admin/Envios.tsx`, `services/logistica.ts`, `types/index.ts`.

## Cómo se verifica
- Tests D-27, ESC-21/22, URL inválida, retiro duplicado, rollback y conciliación externa.
- Verificar lote, Muestras y Estudios en **En viaje a la Facility de secuenciación** mediante comando.
- Typecheck, lint, build y recorrido manual.

## Cierre de seguimiento
- [ ] Evidencia vinculada en WBS o impedimento registrado.
