# Plan — Fase 0: conciliación del modelo de datos v1.3 y de los módulos externos

**Objetivo:** antes de implementar el Sistema core (WBS t-3), conciliar el modelo de datos v1.3 y los diez módulos de la cátedra con la documentación de nivel 0, que prevalece.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-07, con 28 ajustes al modelo, estados O01/O33/O35 y contraste de los módulos con el LEL. Decisiones del usuario registradas: D-23 (CDSS), D-24 (FedEx) y D-25 (Obras sociales). Pendientes nuevos: P-26 a P-32, y P-19 reformulado. P-13 queda bloqueante.

**Estado:** aprobado (revisor-calidad APROBADO, iteración 3, 2026-11-07)

## Checklist de pasos
- [x] Consulta a `analista-requerimientos`
- [x] Decisiones D-23 a D-25, pendientes P-26 a P-32 y P-19 reformulado en `sistema/DECISIONES.md` v1.5, con v1.4 en `historial/`
- [x] Propagación a `CONTEXTO_DOMINIO.md` v1.6, `ESPECIFICACION_VIGENTE.md`, `AGENTS.md` v1.3 (frontend y fuente de la cátedra) y `Estructura_Repositorio_Exoma.md` (frontend), con copias en `historial/`
- [x] `docs/guias/modelo_datos.md`
- [x] `docs/guias/integraciones.md`
- [x] WBS compartido: hojas de t-3-11 alineadas con los 10 módulos, hoja nueva t-3-11-11 y t-3-1-5 con React + Vite
- [x] `revisor-calidad` APROBADO (iteración 3)

## Archivos que toca
- `sistema/DECISIONES.md`
- `sistema/historial/DECISIONES_v1.4_2026-11-01.md`, `CONTEXTO_DOMINIO_v1.5_2026-11-01.md`, `AGENTS_v1.2_2026-11-07.md` y `app_AGENTS_v1.1_2026-11-07.md`
- `sistema/CONTEXTO_DOMINIO.md`, `sistema/AGENTS.md` y `sistema/Estructura_Repositorio_Exoma.md`
- `sistema/Documentación de requerimientos/Productos de especificación de requerimientos/ESPECIFICACION_VIGENTE.md`
- `sistema/app/docs/guias/modelo_datos.md`
- `sistema/app/docs/guias/integraciones.md`
- `sistema/app/docs/README.md`
- `sistema/app/AGENTS.md` v1.2 (lista de guías, sección «Criterios técnicos derivados», nota sobre `migrate` y «Qué no tocar»)

## Cómo se verifica
- Tests: N/A (no hay código).
- Revisión: `revisor-calidad`.

## Notas
- Sin código ni migraciones: el equipo está armando el modelado básico en la base. Las fases siguientes (base técnica, modelos, integraciones, frontend y módulos) esperan el aviso del equipo.
- Pendiente de propagar (declarado también en el encabezado de DECISIONES v1.5): revisar la redacción de V14 pasos 3–4, S17 I2, O35 I8/I16, ESC-21 ep. 4 (y su recurso) y ESC-22 ep. 1–2 por D-24.
- Uso de TypeScript en el frontend: pendiente de confirmación del equipo.
