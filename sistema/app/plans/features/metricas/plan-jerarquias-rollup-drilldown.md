# Plan — Feature Jerarquías, roll-up y drill-down del tablero y del almacén

**Fase:** tablero de la Dirección (D-41)

**Objetivo:** responder a la crítica del profesor: almacén justificado tabla por tabla y campo por campo, y roll-up/drill-down en todos los gráficos y tarjetas.

**Análisis:** instrucción del usuario del 2026-12-10 (criterio técnico derivado, no decisión del PO). Se verificó en la documentación que los estados (N-01), el corte de 4 meses de Pompe urgente (D-28/D-16) y la mayoría de edad del Tutor (P-29) no cambian. El core no guarda domicilio del Paciente: la «provincia del Paciente» es la del centro de su primer turno. Regiones INDEC, grupos bioquímicos, fases del laboratorio y clasificación ACMG son clasificaciones de referencia (CT). La consulta formal a `analista-requerimientos` quedó pendiente por el límite de uso de los subagentes.

**Skills aplicadas:** `django-ninja-api`, `ninja-react-contract`, `exoma-ux-ui`.

**Estado:** aprobado (`revisor-backend` iteración 4 y `revisor-calidad` iteración 3, 2026-12-12). Suite completa: 1379 OK, 16 omitidos. Integrado en `development`. La migración `0002` se probó en PostgreSQL y el WBS quedó sincronizado (2026-12-13; ver Notas). Pendientes: aplicar la migración en la base compartida (con aviso al equipo), consultar a `analista-requerimientos` y decidir los límites de privacidad (D-41).

## Decisiones
- Interacción: botones ▲/▼ con miga de pan y clic en una categoría, serie o período para bajar dentro de ella.
- Jerarquías: geografía, patología, circuito (estado → etapa → fase), edad (rangos), médico, transportista, forma de pago, cuotas, variantes (ACMG), muestras, lotes, horas, tramos, bandeja, avisos, cupones, tiempo hasta semestre y año.
- **Desviación del plan original:** en lugar de crear una dimensión nueva por cada atributo (medio de pago, cuotas, clasificación, estado de muestra, hora), se aplicó el criterio de dimensión conformada: solo `DimEdad` y `DimRol` son tablas nuevas (las comparten varios hechos); `DimEstado` ya existía y tiene tabla por sus niveles y su orden, aunque la use un solo hecho. El resto son dimensiones degeneradas en el hecho, con sus niveles al lado. Está justificado en el informe.
- Navegar no guarda nada; solo se guarda la elección de nivel sin miembro elegido ni período acotado.

## Checklist de pasos
- [x] `almacen/jerarquias.py` (clasificaciones) y `almacen/models.py` + migración `0002_jerarquias_rollup`.
- [x] ETL con los niveles nuevos; `DimFecha` con semestre y claves que no mezclan años.
- [x] Motor `metricas/jerarquias.py`; `pestanas.py` con ejes por gráfico; `desglose.py` para indicadores; tarjetas propias.
- [x] Endpoints `GET /graficos/{clave}`, `GET /indicadores/{clave}/desglose`, `GET /tarjetas/{id}` y `/desglose`; `PUT .../nivel` con `jerarquia` y `nivel_cat`.
- [x] Frontend: `ControlJerarquia.tsx`, clic en `GraficoMetrica.tsx`, desglose en `TarjetaMetrica.tsx` y tarjetas propias.
- [x] Tests: `metricas/tests_jerarquias.py` (cobertura de todas las jerarquías y niveles, conservación del total, entradas inválidas, navegar no guarda, sin fecha de nacimiento).
- [x] Informe `docs/tableros y visualizaciones/INFORME_TABLERO_ALMACEN.md`.
- [x] Revisión de `revisor-backend` y `revisor-calidad`.
- [x] Página `docs/tableros y visualizaciones/almacen_explicado.html`, publicada en privado: https://claude.ai/artifact/AF6uNqmhH2YZe8Zo13GzTn
- [x] Test de contrato OpenAPI↔TypeScript de las respuestas nuevas (`metricas/tests_contratos.py`, 2026-12-12).
- [x] Correcciones de `revisor-backend`, iteración 1 (2026-12-12): supresión sobre la jerarquía completa, desgloses de tarjetas según D-41, 422 en filtros inválidos, primer turno no cancelado, «Sin dato» navegable, detalle que no queda con datos viejos, migración `0002` sin transacción única y tests (`metricas/tests_privacidad_jerarquias.py`).

## Archivos que toca
- `sistema/app/almacen/` (models, migración 0002, etl, consultas, jerarquias)
- `sistema/app/metricas/` (jerarquias, pestanas, desglose, tarjetas, services, controller, schemas, armado, tests)
- `sistema/frontend/src/components/metricas/`, `pages/director/Tablero.tsx`, `services/metricas.ts`, `types/metricas.ts`

## Cómo se verifica
- Tests: `poetry run python manage.py test almacen metricas --settings=config.test_settings`. Barrido con datos de demostración de todos los gráficos e indicadores en todos sus niveles (532 pedidos, 0 fallas).
- Frontend: `npm run lint` y `npx vite build`; recorrido en el navegador (roll-up, clic y detalle de tarjeta).
- Revisión: revisor-backend (iteraciones hasta APROBADO) y luego revisor-calidad.

## Notas
- Migración `0002` probada el 2026-12-13 en un PostgreSQL 18 descartable y local (no en la base compartida): almacén cargado con el código anterior a la mejora (982 estudios de demostración), `migrate` con el código actual y `actualizar_almacen` (31 tablas). La reversión a `0001` fallaba y, por `atomic = False`, dejaba la base a medias: se corrigió vaciando las tablas también al revertir, con SQL directo (el borrado del ORM falla con los modelos históricos). Verificado subir, bajar y volver a subir en PostgreSQL y SQLite, y que el código anterior recarga su almacén tras revertir. Suite completa: 1379 OK, 16 omitidos. No se probó con `ALMACEN_DATABASE_URL` en una base aparte.
- Límite conocido de privacidad: la comparación entre rangos de fechas o niveles de tiempo distintos no está cubierta.
- Las tablas `dw_*` se recrean: la migración vacía el almacén y hay que correr `actualizar_almacen`.

## Cierre de seguimiento
- [x] Documentación actualizada con evidencia (informe, `app/AGENTS.md`, D-41).
- [x] WBS compartido sincronizado el 2026-12-13 a pedido del usuario (tarea `t-3-12-9`, «Tablero de la Dirección»: avance de las jerarquías, prueba de la migración y pendiente de privacidad; sin cambios de responsable ni plazo).
