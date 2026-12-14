# Plan — Feature Orden del día ordenada con la API de Recorridos

**Fase:** 10 (Logística)

**Objetivo:** que el armado de la Orden del día (D-49) ordene las paradas con el módulo de Optimización de recorrido de la cátedra (módulo 9, O34) en lugar de la cercanía en línea recta, y que ningún Centro sin coordenadas llegue al Transportista.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-14.
- No hay regla Firme ni del PO que impida consultar la API al armar. O34 («su orden queda fijo una vez establecido»), ESC-19 y D-49 (2) y (3) siguen vigentes.
- La optimización era Deseable (Análisis v1.1 §2.6, P-11). P-26 y P-11 siguen abiertos ante el PO.
- Qué pasa si la API falla o falta el punto de un Centro no estaba documentado. Lo definió el usuario el 2026-12-14: todo Centro debe tener coordenadas; si no las tiene, el Administrativo se las asigna y el Transportista no lo ve. No hay respaldo local: la Orden sale de la API o no se arma.
- Registro en `sistema/DECISIONES.md`: D-51 y P-75.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `exoma-ux-ui`.

**Estado:** aprobado (2026-12-14). Pendientes: sincronizar el WBS y que el usuario decida el seed de demo.

## Decisiones (instrucción del usuario del 2026-12-14)
- El armado (`generar_orden_del_dia_de_provincia`, botón «Armar órdenes» y comando `armar_ordenes_del_dia`) manda a la API el laboratorio central como origen y destino y los Centros con Muestras Listo para retirar como paradas. Guarda el orden devuelto con `orden_por_cercania=False` y `optimizacion_simulada` según el adaptador (False con HTTP).
- Sin respaldo: si la API falla, la Provincia queda sin Orden con el motivo visible y el Administrativo reintenta (el armado es idempotente). No se usa la cercanía local.
- Un Centro con Muestras y sin coordenadas no entra en la Orden. El resultado del armado y la pantalla de Órdenes lo nombran para que el Administrativo cargue sus coordenadas en Centros.
- Alta y edición de Centros exigen latitud y longitud (cambia el criterio técnico de D-45, que las hacía opcionales). No se restringe a una provincia: la API ordena puntos de todo el país (verificado el 2026-12-14).
- El Administrativo no puede agregar a una Orden un Centro sin coordenadas (400). La vista del Transportista omite paradas sin coordenadas como defensa.
- Editar una Orden no vuelve a consultar la API: se conserva el orden que eligió el Administrativo (D-49 (2), criterio v1.18).
- `ordenar_por_cercania` deja de usarse en el armado. Lo sigue usando el seed de demo, que es parte del inventario de simulaciones pendiente de decisión.

## Checklist de pasos
- [x] `logistica/services.py`: armado con `optimizar_paradas_para_orden`, Centros sin coordenadas excluidos e informados, errores de integración informados por Provincia.
- [x] `logistica/services.py`: `editar_orden_del_dia` rechaza Centros sin coordenadas; `orden_del_dia` omite paradas sin coordenadas.
- [x] `logistica/schemas.py`: `ResultadoArmadoProvinciaOut.centros_sin_coordenadas`, `OrdenRevisionOut.optimizacion_simulada`.
- [x] `extracciones/services.py` y comando `cargar_centros`: coordenadas obligatorias.
- [x] Frontend: `OrdenesDelDia.tsx` (aviso de Centros sin coordenadas con enlace a Centros, sin agregarlos, textos), `MapaRecorrido.tsx` (laboratorio como inicio y fin también en la Orden optimizada), `Centros.tsx` (punto obligatorio), tipos.
- [x] Tests: armado con API (orden devuelto, falla, Centros sin coordenadas), edición, vista del Transportista, Centros y contrato OpenAPI↔TypeScript.
- [x] Documentación: D-51 y P-75 en DECISIONES, criterio técnico en `app/AGENTS.md`, guía de estudio.
- [x] Revisión: `revisor-backend` APROBADO (iteración 1); `revisor-calidad` NO APROBADO en la iteración 1 (D-45, P-27, CONTEXTO_DOMINIO y AGENTS desactualizados) y APROBADO en la iteración 2 (2026-12-14).

## Archivos que toca
- `sistema/app/logistica/services.py`, `schemas.py`, `tests_ordenes.py`
- `sistema/app/extracciones/services.py`, `management/commands/cargar_centros.py` y sus tests
- `sistema/frontend/src/pages/admin/OrdenesDelDia.tsx`, `pages/admin/Centros.tsx`, `components/logistica/MapaRecorrido.tsx`, `types/index.ts`
- `sistema/DECISIONES.md`, `sistema/app/AGENTS.md`, `sistema/app/docs/Guia_estudio_GenomIT.md`

## Cómo se verifica
- Tests: `poetry run python manage.py test logistica extracciones --settings=config.test_settings` y la suite completa.
- Prueba real: armar las Órdenes contra la API HTTP en la base local.
- Frontend: `npm run lint` y `npx tsc -b`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para `POST /api/logistica/admin/ordenes-del-dia/armar`, `PUT .../{id_orden}`, `GET /api/logistica/orden-del-dia` y los endpoints de Centros.
- Revisión: revisor-backend (iteraciones hasta APROBADO) y luego revisor-calidad. Criterios: `sistema/app/docs/guias/revision.md`.

## Notas
- Ampliación del 2026-12-14 (pedido del usuario: el mapa del Transportista seguía igual porque mostraba la Orden de hoy que el seed había armado por cercanía): el seed `cargar_demo` arma la Orden con `generar_orden_del_dia_de_provincia` después del commit, sin forzar el stub de Recorridos, y `GUIA_DEMO.md` lo describe. La Orden de hoy de la base local de desarrollo se reordenó una vez con la API (corrección de datos del seed, no una función de la app). `.env.example` deja `INTEGRACION_RECORRIDOS_MODO=stub` como valor de ejemplo (el `.env` versionado usa `http`).
- La instrucción «nada simulado ni stub» se analiza aparte: varias simulaciones chocan con reglas documentadas (ESC-12, R-05, D-25/P-60, D-29) y no se quitan sin decisión expresa.

## Cierre de seguimiento
- [x] Documentación actualizada: DECISIONES v1.40, CONTEXTO_DOMINIO v1.22, app/AGENTS v1.47 y guía de estudio (.md y .docx).
- [ ] WBS compartido: sincronización pendiente (registrada el 2026-12-14; no se editó el WBS en vivo).
