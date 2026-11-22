# Plan — Módulo logistica - Luciano Varalli

**Fase:** 10

**Objetivo:** Implementar módulo logistica del sistema core para gestión de Orden del día del Transportista, recogida/llegada de Muestras, armado automático de Sample sets, Pompe urgente, Ministerio, FedEx y seguimiento en Facility de secuenciación. Trazado a D-08, D-18, D-24, N-01, V10-V14, S05,S07,S16,S17,S18, O34,O35,O36,O45,O47, E08-E14,E19 y ESC-19,ESC-20,ESC-21,ESC-22,ESC-23,ESC-44,ESC-45,ESC-71,ESC-72.

**Análisis:** Consulta a analista-requerimientos 2026-11-09. Documentos accesibles: sistema/AGENTS.md v1.3, DECISIONES.md v1.5, CONTEXTO_DOMINIO.md v1.6, ESPECIFICACION_VIGENTE.md, ACLARACIONES_PO_2026-10-21.md, LEL v3.2, Escenarios v1.1, Analisis v1.1, TRAZABILIDAD_CAMBIOS_2026-10-21.md, WBS estático. Fuentes metodológicas EBNF/Leite ausentes. Reglas aplicables: precedencia AGENTS §3, evidencia §4, LEL §5, Escenarios §6, excepciones como escenarios independientes D-04. Dominio: Transportista uno por provincia, Orden del día fija lunes-viernes sin feriados, armado automático de Sample sets a 10 conservando origen D-18, Pompe urgente <4 meses D-08, FedEx contrato D-24 devuelve URL de estado, estados N-01. Pendientes que afectan: P-03 señal recepción/inicio Facility, P-11 optimización rutas, P-18 cierre físico/sellado, P-23 bandeja/catalogo/intervención ministerial, P-24 orden selección muestras, P-26 quién arma Orden del día, P-27 alta Centros/Provincias, P-02 volumen muestra, P-17 muestra inutilizable, P-16 aviso extracción. Divergencia documentada: D-24 cambia contrato FedEx vs redacción V14/O35/ESC-21/ESC-22 en LEL v3.2.

**Estado:** pendiente

## Checklist de pasos
- [ ] Confirmar trazabilidad con analista-requerimientos y registrar pendientes visibles
- [ ] Crear estructura de módulo logistica según Estructura_Repositorio_Exoma.md
- [ ] Persistencia: schemas y queries - f 2026-11-08 - responsable Luciano Varalli
- [ ] Servicios: reglas de negocio - f 2026-11-12 - responsable Luciano Varalli
- [ ] Controller: endpoints Ninja - f 2026-11-14 - responsable Luciano Varalli
- [ ] Frontend pantallas - f 2026-11-18 - responsable Luciano Varalli
- [ ] Tests del módulo - f 2026-11-20 - responsable Luciano Varalli
- [ ] Revisión técnica revisor-backend hasta APROBADO
- [ ] Compuerta final revisor-calidad

## Archivos que toca
- sistema/app/logistica/__init__.py
- sistema/app/logistica/apps.py
- sistema/app/logistica/models.py según modelo conceptual v1.1
- sistema/app/logistica/schemas.py
- sistema/app/logistica/services.py
- sistema/app/logistica/controller.py
- sistema/app/logistica/queries.py opcional
- sistema/app/logistica/tests.py
- sistema/app/config/api.py registro router
- sistema/app/config/urls.py

## Cómo se verifica
- Tests: casos por ESC-19, ESC-20, ESC-44, ESC-45, ESC-71, ESC-72, ESC-21, ESC-22, ESC-23 con permisos por rol y límites CT-04/05
- Revisión: revisor-backend con docs/guias/revision.md y salida de tests
- Corrección con corrector-backend si NO APROBADO
- Compuerta final revisor-calidad

## Notas
Rama de trabajo: feature/logistica. No resolver P-03, P-18, P-23, P-24, P-26, P-27 por suposición. Mantener criterios técnicos derivados CT-04/05. Frontend React+Vite se inicializa en fase frontend, pantallas a implementar según maquetas Prototipo/Transportista_Ruta.dc.html, Transportista_Parada.dc.html, Admin_Muestras.dc.html, Admin_Envios.dc.html.

## Nota 2026-11-21
La implementación completa del módulo continuó en `plans/fases/10-logistica.md`. Ese plan registra:
- el análisis del 2026-11-17;
- las decisiones del usuario (D-27, criterio provisorio de P-24);
- la revisión técnica de 2026-11-21.

Este plan conserva el trabajo inicial: modelos y primitiva de integridad de lotes. Los responsables del WBS no cambian.
