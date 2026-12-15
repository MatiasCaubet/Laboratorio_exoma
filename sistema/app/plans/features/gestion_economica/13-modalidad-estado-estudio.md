# Plan — Feature Estado del Estudio al elegir modalidad y recorrido del Paciente

**Fase:** 08

**Objetivo:** el Estudio sale de Creado al pagar (Por pagar) o al pedir cobertura (Pendiente de autorización), y «Historial e informe» muestra el pago resuelto. Corrige que el recorrido quedara en «Estudio registrado» después de pagar.

**Análisis:** LEL v3.2 E01 I1-I2, E02, E03; ESC-11, ESC-13; D-16, D-28 (P-13 sin estado nuevo), D-35, D-38, D-52.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (schema de historial), `exoma-ux-ui` (línea de tiempo).

**Estado:** aprobado

## Checklist de pasos
- [x] Transiciones en pago particular, Mercado Pago, Solicitud y decisión de obra social.
- [x] Almacén: retorno D-16 = Por pagar posterior a un Turno sacado; pipeline incluye Pendiente de autorización.
- [x] Bandeja y tablero: la decisión de obra social no se pide para un Estudio pagado ni con la última Solicitud desistida.
- [x] `HistorialOut.habilitado` (derivado) y línea de tiempo del Paciente.
- [x] Seed de la demo (`demo/constructor.py`, `metricas/demo_historia.py`).
- [x] Datos de `exoma_demo`: 4 Estudios pagados pasaron de Creado a Por pagar (script de una vez, no versionado).

## Archivos que toca
- sistema/app/gestion_economica/{services,services_mercadopago,tests_modalidad}.py
- sistema/app/almacen/{extraccion,proxima_accion,etl}.py
- sistema/app/notificaciones/queries.py, resultados/schemas.py
- sistema/app/demo/constructor.py, metricas/{demo_historia,tests}.py
- sistema/app/metricas/pestanas.py (textos de lo no medible)
- sistema/frontend/src/{lib/estados.ts,pages/paciente/Turno.tsx,types/index.ts,components/estudios/LineaDeTiempoEstudio.tsx,pages/paciente/Historial.tsx}

## Cómo se verifica
- Tests: suite completa con `config.test_settings` (los 16 fallos que quedan existen sin el cambio); `npm run typecheck` y `npm run build`.
- Revisión: revisor-backend APROBADO (iteración 2); revisor-calidad APROBADO (iteración 2).

## Notas
- Interpretación (D-52): el Pago registrado y la Solicitud creada equivalen a elegir la modalidad; no hay un paso propio de elección.
- Efecto: asociar Patologías o agregar Genes solo acepta Creado, así que queda bloqueado desde que se paga o se pide cobertura.
- Sin definir: Pendiente de autorización → Por pagar; P-10, P-14, P-65.

## Cierre de seguimiento
- Sincronización del WBS compartido: pendiente.
