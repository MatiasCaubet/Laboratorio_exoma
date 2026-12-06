# Contratos GenLab y dominio del core
Fecha: 2026-11-15. Criterio técnico derivado, subordinado a AGENTS padre y DECISIONES.

Fuente: [GenLab v2.0](../../explicaciones-APIs/Documentacion_integrada_APIs_GenLab.md).
Leer §§0–5, contrato del servicio (§§6–14), pendientes §15 y verificaciones §16.
Anexos §§18–19 solo ante evidencia puntual. No copiar credenciales a código, tests o resúmenes.
Los P01–P18 de esa guía no son los P-xx de DECISIONES.

| Tema | Aplicación al core |
|---|---|
| Nueve servicios documentados | Mantener los diez del proyecto; Vouchers sigue con contrato pendiente y stub en fase 03 |
| Obras sociales §§4.4/10 | D-25: catálogo, Administrativo registra decisión. Alta P-32, reclamo P-25; no activar demandas PDF ni cobertura parcial |
| CDSS §§4.1/7 | D-23 conserva cardinal o dos secundarios; ranking/estrategia no resuelven P-19/P-28 |
| Apigen §§4.2/8 | Cinco patologías D-01; seis del proveedor no amplían alcance. 84 genes no fijan catálogo P-22; diagnóstico P-31 y reevaluación anual P-05/P-14 requieren conciliación |
| Familiograma §§4.3/9 | SVG del proveedor frente a archivo_pdf local. Resolver adaptación en fase 03, mantener desactualización D-11 |
| Recorridos §12 | Disponibilidad técnica no convierte P-11 deseable en obligatorio |
| Avisos §13 | Idempotencia/seguimiento asíncrono requieren diseño de persistencia en su fase; solo correo P-30 |
| Credenciales y grupo | Configuración por proveedor; no deducir grupo del ejemplo grupo3 o G10 |

Se conserva INTEGRACION_<API>_MODO/URL/KEY. Mapear email→AVISOS y optimizacion→RECORRIDOS; FedEx agrega USER/PASSWORD, Chatbot TOKEN y Apigen GRUPO_ID. Solo backend. No hay llamadas externas implementadas en esta entrega.
