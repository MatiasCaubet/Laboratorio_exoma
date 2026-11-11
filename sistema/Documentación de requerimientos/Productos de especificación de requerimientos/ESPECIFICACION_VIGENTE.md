# Especificación vigente del laboratorio de exoma clínico

**Revisión documental 2026-10-21.** Los once cambios aportados por el usuario se incorporan como aclaraciones posteriores del PO y sustituyen las reglas incompatibles. Las revisiones completas siguientes son la referencia de trabajo. No se sobrescriben PDF ni se modifica código de la aplicación.

**Actualización 2026-11-07.** Se incorpora la fuente de la cátedra [«TTPS 2026 - Módulos adicionales.pdf»](../Fuentes/), con diez módulos externos (no es aclaración del PO). Se registran tres decisiones del proyecto: D-23 (CDSS y validación V01), D-24 (contrato de FedEx) y D-25 (obras sociales). Se agregan los pendientes P-26 a P-32 y se reformula P-19. Quedan Decisiones v1.5, Contexto v1.6 e Instrucciones v1.3. Falta revisar la redacción de V14, S17, O35, ESC-21 y ESC-22 por D-24. Los inventarios del LEL y de los escenarios no cambian.

**Actualización 2026-11-01.** Se incorporan dos decisiones:
- **D-21:** fechas de creación y de actualización para auditoría. Es un cambio de requerimiento del PO (PO-20261101), comunicado por el usuario.
- **D-22:** entidad Rol y modelo en tercera forma normal. Es una decisión del equipo.

Se agregan el Modelo de datos v1.1, Decisiones v1.4 y Contexto v1.5. Los inventarios del LEL y de los escenarios no cambian.

**Actualización 2026-10-28.** El equipo y la cátedra, no el PO, definieron el contrato de la API SNOMED (D-09): un endpoint único de búsqueda de síntomas, desplegado en Supabase ([contrato](../../../app/docs/integraciones/snomed/CONTRATO_API.md)). Se reflejó en Decisiones v1.3, Contexto v1.4, la noción de S13 del LEL v3.2 y el Análisis v1.1 (§1 y §5). Los inventarios no cambian.

| Documento vigente | Función | Antecedente conservado |
|---|---|---|
| [Análisis v1.1](Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md) | Requisitos completos por etapa, límites y treinta zonas grises actualizadas | [Análisis PDF](Analisis_Requerimientos_Laboratorio_Exoma%20(1).pdf), 6 pp. |
| [LEL v3.2](LEL_Laboratorio_Exoma_Clinico_v3.2.md) | 108 símbolos; conserva 105 IDs de v3.1 y agrega S22/O46/O47; 19 Estados | [LEL v3.1 PDF](LEL_Laboratorio_Exoma_Clinico_v3.1.pdf), 58 pp. |
| [Escenarios v1.1](Escenarios_Leite_v1.1.md) | 74 escenarios; conserva ESC-01–64 y agrega diez alternativas | [Escenarios PDF](Escenarios_Leite.pdf), 27 pp. |
| [Aclaraciones posteriores](ACLARACIONES_PO_2026-10-21.md) | Evidencia PO-20261021 §§1–11, reglas sustituidas, criterios derivados y aceptación | Instrucción del usuario en esta sesión; reunión sin fecha ni transcripción identificada |
| [Decisiones v1.5](../../DECISIONES.md) | D-01–D-25, N-01, CT-01–07 y P-01–P-32; D-09 con el contrato de la API SNOMED; D-21 (auditoría, PO-20261101) y D-22 (Rol, 3NF); D-23–D-25 sobre módulos de la cátedra | [v1.4](../../historial/DECISIONES_v1.4_2026-11-01.md), [v1.3](../../historial/DECISIONES_v1.3_2026-10-28.md), [v1.2](../../historial/DECISIONES_v1.2_2026-10-21.md), [v1.1](../../historial/DECISIONES_v1.1_2026-10-20.md) |
| [Contexto v1.6](../../CONTEXTO_DOMINIO.md) | Mapa de dominio y recorrido completo | [v1.5](../../historial/CONTEXTO_DOMINIO_v1.5_2026-11-01.md), [v1.4](../../historial/CONTEXTO_DOMINIO_v1.4_2026-10-28.md), [v1.3](../../historial/CONTEXTO_DOMINIO_v1.3_2026-10-21.md), [v1.2](../../historial/CONTEXTO_DOMINIO_v1.2_2026-10-20.md) |
| [Modelo conceptual v1.1](Modelo%20de%20datos/Modelo_Conceptual_Core_v1.1.md) y [texto para CasER v1.1](Modelo%20de%20datos/Especificacion_Core_CasER_v1.1.md) | Modelo de datos ER: Rol (D-22), auditoría (D-21), 3NF; proyecto CasER "Modelo conceptual - Core Exoma v1.1" | [v1.0](Modelo%20de%20datos/Modelo_Conceptual_Core_v1.0.md), [texto v1.0](Modelo%20de%20datos/Especificacion_Core_CasER_v1.0.md) |
| [Trazabilidad](TRAZABILIDAD_CAMBIOS_2026-10-21.md) | Episodios, símbolos/impactos, fuente y comprobaciones | Identificadores históricos conservados |
| [Instrucciones v1.3](../../AGENTS.md) | Reglas de trabajo, precedencia y jerarquía padre (dominio) → hija (`app/AGENTS.md`); frontend React + Vite | [v1.2](../../historial/AGENTS_v1.2_2026-11-07.md), [v1.1](../../historial/AGENTS_v1.1_2026-10-21.md), [v1.0](../../historial/AGENTS_v1.0_2026-10-08.md) |
| [Guion v1.2](../Prototipo/GUION_VIDEO_BIOINFORMATICO_GERENTE_MEDICO.md) | Narración y referencias actualizadas | Historial de cambios al pie |
| [WBS v2.0 compartido](https://claude.ai/artifact/88rDUvbdJ2Wj6KfiVuyd1R) | Desglose del trabajo restante por módulos y capas ([Estructura del repositorio](../../Estructura_Repositorio_Exoma.md)), API SNOMED en tres capas, plazos con control jerárquico y vínculos a escenarios y LEL embebidos. Lo edita el equipo en vivo e incluye el gráfico de progreso semanal programado contra real; [WBS.html](WBS.html) es una copia estática del 21/10/2026, sin ese gráfico | [v1.0](../../historial/WBS_v1.0_2026-10-21.html) |

## Fuentes disponibles y límites

Se leyeron AGENTS, CONTEXTO, DECISIONES, los tres PDF de especificación, guion, README de maquetas y contenido documental del WBS. También están accesibles el PDF de módulos adicionales de la cátedra (2026-11-07; contratos funcionales de los diez módulos externos, sin endpoints) y el artículo de WBS; no es metodología de LEL o escenarios ni sustento de los cambios clínicos. Audio [`Entrevista_Product Owner.m4a`](../Fuentes/) disponible en «Documentación de requerimientos/Fuentes/», sin transcribir ni usar como evidencia directa en esta revisión. Las fuentes nuevas son los once apartados suministrados por el usuario; su fecha de incorporación es 21/10/2026, sin inventar fecha de reunión.

No están disponibles los seis archivos que AGENTS §2 ubica en «Documentación de requerimientos/Fuentes/»: metodología `download.pdf`, artículo `EBNF LEL (2).pdf`, entrevista etiquetada DOCX, destilación PDF, resumen de etiquetas XLSX y LEL kernel v2 DOCX. La búsqueda en el repositorio no encontró equivalentes metodológicos. El PDF `Escenarios_Leite.pdf` es una especificación de escenarios, no el artículo de Leite. F1–F5/A1–A3 se conservan como referencias heredadas del LEL, sin afirmar consulta actual de sus originales.

Las revisiones aplican las correcciones autorizadas y conservan la estructura accesible. Queda pendiente contrastar formalmente EBNF y Leite con las fuentes originales ausentes. No se declara una validación metodológica o clínica integral ni se inventan segmentos de entrevista.

## Presentación y maquetas

Las maquetas de «Documentación de requerimientos/Prototipo/» (`.dc.html`) se adecuaron el 21/10/2026 a D-10–D-20 y N-01, con dos pantallas nuevas: `Admin_Bandeja` (D-17) y `Medico_Cupones` (D-19). El detalle por pantalla está en el [README del prototipo](../Prototipo/README.md). Son maquetas sin funcionalidad y no especificación normativa: ante una diferencia prevalecen los documentos de la tabla anterior. [`Prototipo_Laboratorio_Exoma_v2.html`](Prototipo_Laboratorio_Exoma_v2.html), en esta misma carpeta, y el lienzo publicado siguen siendo antecedentes visuales sin estas adecuaciones. Las referencias de presentación usan **Estudios de mis pacientes** y **Facility de secuenciación**.

## Criterio de lectura y conservación

Confirmaciones del PO, normalizaciones del equipo, criterios técnicos derivados y pendientes están separados. Una regla incompatible de los PDF o maquetas históricos no recupera vigencia por estar en esos archivos. Las etapas restantes del circuito, diecinueve Estados, remuestreo y Pompe urgente se conservan. Las cifras de kernel v2 (100/373), v3.1 (105/579 declarados) y v3.2 (108 símbolos) no se confunden ni se usan para recortar funcionalidad.
