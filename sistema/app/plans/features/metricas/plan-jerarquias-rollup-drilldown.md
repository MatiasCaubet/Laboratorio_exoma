# Plan — Feature Jerarquías, roll-up y drill-down del tablero y del almacén

**Fase:** tablero de la Dirección (D-41)

**Objetivo:** responder a la crítica del profesor: almacén justificado tabla por tabla y campo por campo, y roll-up/drill-down en todos los gráficos y tarjetas.

**Análisis:** instrucción del usuario del 2026-12-10 (criterio técnico derivado, no decisión del PO). Se verificó en la documentación que los estados (N-01), el corte de 4 meses de Pompe urgente (D-28/D-16) y la mayoría de edad del Tutor (P-29) no cambian. El core no guarda domicilio del Paciente: la «provincia del Paciente» es la del centro de su primer turno. Regiones INDEC, grupos bioquímicos, fases del laboratorio y clasificación ACMG son clasificaciones de referencia (CT). La consulta formal a `analista-requerimientos` quedó pendiente por el límite de uso de los subagentes.

**Skills aplicadas:** `django-ninja-api`, `ninja-react-contract`, `exoma-ux-ui`.

**Estado:** en curso (implementado; pendiente revisión de `revisor-backend` y `revisor-calidad`).

## Decisiones
- Interacción: botones ▲/▼ con miga de pan y clic en una categoría, serie o período para bajar dentro de ella.
- Jerarquías: geografía, patología, circuito (estado → etapa → fase), edad (rangos), médico, transportista, forma de pago, cuotas, variantes (ACMG), muestras, lotes, horas, tramos, bandeja, avisos, cupones, tiempo hasta semestre y año.
- **Desviación del plan original:** en lugar de crear una dimensión nueva por cada atributo (medio de pago, cuotas, clasificación, estado de muestra, hora), se aplicó el criterio de dimensión conformada: solo `DimEdad` y `DimRol` son tablas nuevas (las comparten varios hechos). El resto son dimensiones degeneradas en el hecho, con sus niveles al lado. Está justificado en el informe.
- Navegar no guarda nada; solo se guarda la elección de nivel sin miembro elegido ni período acotado.

## Checklist de pasos
- [x] `almacen/jerarquias.py` (clasificaciones) y `almacen/models.py` + migración `0002_jerarquias_rollup`.
- [x] ETL con los niveles nuevos; `DimFecha` con semestre y claves que no mezclan años.
- [x] Motor `metricas/jerarquias.py`; `pestanas.py` con ejes por gráfico; `desglose.py` para indicadores; tarjetas propias.
- [x] Endpoints `GET /graficos/{clave}`, `GET /indicadores/{clave}/desglose`, `GET /tarjetas/{id}` y `/desglose`; `PUT .../nivel` con `jerarquia` y `nivel_cat`.
- [x] Frontend: `ControlJerarquia.tsx`, clic en `GraficoMetrica.tsx`, desglose en `TarjetaMetrica.tsx` y tarjetas propias.
- [x] Tests: `metricas/tests_jerarquias.py` (cobertura de todas las jerarquías y niveles, conservación del total, entradas inválidas, navegar no guarda, sin fecha de nacimiento).
- [x] Informe `docs/tableros y visualizaciones/INFORME_TABLERO_ALMACEN.md`.
- [ ] Revisión de `revisor-backend` y `revisor-calidad`; sincronizar WBS.
- [ ] Test de contrato OpenAPI↔TypeScript de las respuestas nuevas.

## Archivos que toca
- `sistema/app/almacen/` (models, migración 0002, etl, consultas, jerarquias)
- `sistema/app/metricas/` (jerarquias, pestanas, desglose, tarjetas, services, controller, schemas, armado, tests)
- `sistema/frontend/src/components/metricas/`, `pages/director/Tablero.tsx`, `services/metricas.ts`, `types/metricas.ts`

## Cómo se verifica
- Tests: `poetry run python manage.py test almacen metricas --settings=config.test_settings`. Barrido con datos de demostración de todos los gráficos e indicadores en todos sus niveles (532 pedidos, 0 fallas).
- Frontend: `npm run lint` y `npx vite build`; recorrido en el navegador (roll-up, clic y detalle de tarjeta).
- Revisión: revisor-backend (iteraciones hasta APROBADO) y luego revisor-calidad.

## Notas
- `npm run build` falla por un error previo ajeno a esta feature (`pages/gerente/Cupones.tsx`, prop `size` en `Tag`).
- Las tablas `dw_*` se recrean: la migración vacía el almacén y hay que correr `actualizar_almacen`.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
