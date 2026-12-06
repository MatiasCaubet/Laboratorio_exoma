# Matriz del físico v1.3 y modelos
Fecha: 2026-11-15. Aplican los 28 ajustes de modelo_datos.md; el nivel 0 prevalece.

| Grupo físico | Modelos actuales | Integridad / evidencia |
|---|---|---|
| usuario, rol, persona, especialidad, declara | usuarios | Rol único y seis valores D-22; Auditable D-21; enlace único |
| paciente, familiar, familiograma | pacientes | Ajustes 12/14/15; información distinta de representación D-11 |
| sintoma, patologia, gen, variante | estudios | SCTID texto, publicación; cardinal por patología, genes incluidos |
| estudio, cambio_de_estado, reanalisis | estudios | Enum N-01; historial transaccional solo Estudio; P-13/P-14 visibles |
| se_caracteriza, se_asocia, investiga, incluye, se_registran, presentar, manifiesta, diagnostico_presuntivo, tiene_un_diagnostico_conocido_de | estudios | Enlaces únicos; tipo cardinal/secundario; CT-02; clasificación libre P-08 |
| presupuesto, pago, cupon, obra_social, autorizacion | gestion_economica | Ajustes 1–8; cupón aplicado una vez; autorizado/rechazado; cobertura solo catálogo |
| provincia, centro_de_extraccion, turno, muestra | extracciones | Horario único activo, cancelación excluye inasistencia; estados muestra; origen transportista y lote FK |
| orden_del_dia, recorre, sample_set | logistica | Orden por transportista/fecha y posición únicas; asignación interna bloquea muestra/lote y capacidad 10 |
| informe | resultados | Archivo individual y estudio; D-21 |
| aviso | notificaciones | D-21 se aplica como CT a entidad transaccional |
| telefono, asigna_una_cantidad, asigna_digitalmente, aplicar, traslada, agrupa, toma, queda_asociado, relacionado | Campos/FK conciliados | No crear tablas redundantes: ajustes 7–9/13/16 y guía de fase 0 |

CT: conservar ubicación actual de Sintoma/Variante/relaciones en estudios; Estructura describe distribución propuesta. Auditable conserva columnas en entidades ya auditadas; Aviso incorpora fechas. Enlaces e historial no heredan Auditable. Catálogos externos Sintoma/Gen/Variante/ObraSocial conservan esquema hasta decidir mantenimiento.

Semillas: seis roles y Fabry, Pompe, Mucopolisacaridosis I, Gaucher, ASMD. --catalogos recibe JSON con especialidades y provincias (listas de objetos con nombre). Sin archivo, ambas quedan pendientes. No habilita catálogo clínico sin cardinal/genes.

Persistencia no resuelta: registro financiero de cobertura, resultados de hallazgos secundarios/reanálisis y granularidad de historial de muestras/lotes; no afirmar cobertura completa del dominio. No incorporar tablas recomendadas de proveedores por inferencia.

Cierre estructural2026-11-15: O26 representado por RegistroFinanciero con XOR de fuente; CambioEstadoMuestra y CambioEstadoSampleSet complementan CambioDeEstado. E18/E19 y cantidad de lote derivadas. La frase histórica de persistencia no resuelta queda sustituida para O26 e historiales; continúan pendientes hallazgos/reanálisis. Evidencia: plans/features/completar-modelo-dominio.md.
