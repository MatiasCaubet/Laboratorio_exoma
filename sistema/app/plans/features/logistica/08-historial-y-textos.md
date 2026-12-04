# Plan — Feature Historial del Transportista y textos de la interfaz de Logística

**Fase:** 10

**Objetivo:** reemplazar los restos de las maquetas en las pantallas de Logística por contenido real (instrucción del usuario del 2026-12-04): el Historial del Transportista pasa de datos fijos a la API, y los textos con identificadores internos se reescriben en lenguaje de uso.

**Análisis:** consulta a `analista-requerimientos` (2026-12-04).
- No hay respaldo en el LEL (S07, O34), en los escenarios (ESC-19, ESC-20) ni en el Análisis §2.6 para que el Transportista consulte Órdenes del día anteriores. La maqueta `Transportista_Ruta.dc.html` solo trae el link. El usuario decidió conectarlo con datos reales: se registra P-54 en `DECISIONES.md` y un CT en `app/AGENTS.md` v1.19.
- «Recorrido completado» no existe en el dominio. `OrdenDelDia` no tiene estado y Muestra no tiene FK a la Orden; se cuenta por fecha de recogida, como `recogidas` de la Orden del día.
- Textos: P-02, P-03, P-11, P-17, P-23, P-24, P-26, P-27 y P-37 siguen abiertos. Se quitan de la interfaz sin cerrarlos. Se describe el comportamiento real: CT provisorios de P-24 y P-37, autorización automática del Ministerio (D-17) y orden fijado de la Orden del día (ESC-19).

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (endpoint, schema, servicio, permisos, paginación, tests) y `.claude/skills/ninja-react-contract/` (tipos TypeScript, verificados por `ContratosNinjaTypeScriptTests`).

**Estado:** aprobado (revisor-backend APROBADO iteración 1; revisor-calidad APROBADO iteración 2, 2026-12-04)

## Checklist de pasos
- [x] `logistica/queries.py::historial_ordenes`: Órdenes anteriores a hoy del actor, conteos por subconsulta y paradas precargadas (sin N+1).
- [x] `logistica/services.py::historial_recorridos`: solo Transportista (`requiere_rol`).
- [x] `logistica/schemas.py`: `ParadaHistorialOut` y `RecorridoHistorialOut`.
- [x] `GET /api/logistica/historial`, paginado con `TAMANIO_PAGINA`.
- [x] Tests `HistorialRecorridosTests`: excluye hoy, orden descendente, conteo por fecha y por Transportista, solo propio, 401/403 y paginación; contrato OpenAPI↔TypeScript.
- [x] Frontend: `logisticaService.historial`, tipos `ParadaHistorial`/`RecorridoHistorial` y `pages/transportista/Historial.tsx` sin datos fijos, columna «Estado» ni «Ver detalle».
- [x] Textos: `components/logistica/MapaRecorrido.tsx`, `pages/admin/Muestras.tsx` y `pages/admin/Envios.tsx` sin identificadores internos.
- [x] `DECISIONES.md` v1.17 (P-54) y `app/AGENTS.md` v1.19 (CT).
- [x] revisor-backend APROBADO y revisor-calidad APROBADO.
- [x] Correcciones de revisión: espaciado PEP8, P-54 aclara que cuenta Muestras de Centros fuera de la Orden, «Fuera de alcance» de la fase 10 actualizado, texto de En viaje según D-24 en Envíos, clase CSS `.badge-maqueta` eliminada y copias de DECISIONES v1.16 y app/AGENTS v1.18 en `sistema/historial/`.

## Archivos que toca
- sistema/app/logistica/{queries,services,schemas,controller,tests}.py
- sistema/frontend/src/{types/index.ts,services/logistica.ts}
- sistema/frontend/src/pages/transportista/Historial.tsx
- sistema/frontend/src/components/logistica/MapaRecorrido.tsx
- sistema/frontend/src/pages/admin/{Muestras,Envios}.tsx
- sistema/DECISIONES.md, sistema/app/AGENTS.md

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` (logística y suite completa).
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para `GET /api/logistica/historial` (en Notas).
- Frontend: `eslint` y `tsc -b` sin errores nuevos (los de `useAuth.tsx` y `Login.tsx` del 2FA son anteriores a este cambio).
- Revisión: revisor-backend (hasta APROBADO) y luego revisor-calidad.

## Notas
Checklist del endpoint `GET /api/logistica/historial`:
- Router con `auth=django_auth`; la lógica está en el servicio, que recibe el actor y no el request.
- Rol verificado en el servicio (`requiere_rol(actor, TRANSPORTISTA)`): anónimo 401 y otros roles 403. La pertenencia la impone el filtro por `id_usuario=actor`: otro Transportista no ve Órdenes ajenas.
- Solo lectura: sin transacción ni transiciones de estado.
- Listado paginado (`PageNumberPagination`, 20) con orden estable (`-fecha`, `-id_orden`), conteos en subconsulta y `prefetch_related` de paradas.
- Schema de salida explícito, sin datos de Pacientes ni volumen (consistente con lo que ve el Transportista en la Orden del día).
- Errores: no agrega errores de dominio propios.

## Cierre de seguimiento
- [x] Documentación actualizada con evidencia (DECISIONES v1.17, app/AGENTS v1.19, fase 10).
- [x] WBS compartido sincronizado (t-3-8-3 y t-3-8-4, solo notas; 2026-12-04).
