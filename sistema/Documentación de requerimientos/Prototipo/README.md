# Prototipo de pantallas — Sistema core del laboratorio de exoma clínico

**Estado 21/10/2026: maqueta adecuada a PO-20261021.** Los `.dc.html` de esta carpeta proyectan las aclaraciones D-10–D-20 y la normalización N-01 de la [especificación vigente](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ESPECIFICACION_VIGENTE.md), con [aclaraciones posteriores](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/ACLARACIONES_PO_2026-10-21.md) y [escenarios revisados](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Escenarios_Leite_v1.1.md). [`Prototipo_Laboratorio_Exoma_v2.html`](../Productos%20de%20especificaci%C3%B3n%20de%20requerimientos/Prototipo_Laboratorio_Exoma_v2.html) y el lienzo publicado siguen siendo antecedentes visuales sin estas adecuaciones. La versión anterior de estas pantallas queda en el historial de Git.

## Adecuación aplicada a requisitos confirmados

- Médico: ingresa Síntomas (API SNOMED, D-09) y El sistema autocompleta la Patología sospechada desde la API de patologías a partir de síntomas, sin escritura manual ni atribución a SNOMED (D-10, P-19). En el alta de estudio, Genes obligatorios bloqueados por Patología, Genes adicionales opcionales y solicitud global del conjunto completo de Hallazgos secundarios (D-12/D-13, CT-02, P-21/P-22). Se agregan los datos del padre, madre o tutor para menores (Análisis v1.1 §2.2). — `Medico_AltaPaciente`, `Medico_AltaEstudio`.
- Información familiar separada del Familiograma PDF, con marca de desactualizado tras un cambio (D-11); momento de consulta P-20. — `Medico_AltaPaciente`.
- Acceso del médico: **Estudios de mis pacientes** en menú, título y tablero (D-15). El reanálisis se describe sin botón porque su iniciador sigue pendiente (P-05). — `Medico_MisEstudios`.
- **Facility de secuenciación** y sus cuatro estados N-01 separados (D-02/D-14); señal externa P-03. — `Main`, `Medico_MisEstudios`, `Paciente_Historial`, `Admin_Envios`, `Bio_Bandeja`, `Bio_Variantes`.
- Más de cinco inasistencias devuelve el Estudio a Por pagar y bloquea el turno; cinco no dispara, la sexta sí; la cancelación no cuenta (D-16); detalles P-10. — `Paciente_Turno`, `Paciente_Presupuesto`.
- Administrativo: nueva **Bandeja de actividades pendientes** como pantalla inicial (D-17, P-23). Sample sets generados automáticamente al registrar la llegada, mezclando Transportistas y conservando el origen; sin botón para armar ni sellar lotes (D-18, P-18, P-24). Ministerio automático y en solo lectura; recepción de datos crudos sin actor administrativo. — `Admin_Bandeja`, `Admin_Muestras`, `Admin_Envios`, `Transportista_Parada`.
- Cupones: el gerente crea unidades por cantidad y descuento porcentual y las asigna por grupo y cantidad a un médico registrado, sin Ministerio. Nueva pantalla del médico para asignar digitalmente una unidad al Paciente, que reduce su disponibilidad; la aplicación al Pago es separada (D-19, CT-06/07, P-07). — `Gerente_Cupones`, `Medico_Cupones`, `Paciente_Presupuesto`.
- Reclamo: el Paciente lo gestiona directamente ante su Obra social; se retiran la carga del PDF judicial y la sección de reclamos del Administrativo (D-20, P-25). — `Paciente_Presupuesto`, `Admin_Presupuestos`.
- Correcciones de consistencia con LEL v3.2 detectadas en la revisión: estados E03/E06/E08/E09/E18 con su nombre exacto; se retiran la opción «Parcial» de la decisión de obra social (P-06), la acción administrativa de remuestreo (P-17) y la de sellado (P-18), y en el mapa de integraciones el Módulo de obras sociales pasa a informar Obras sociales y porcentajes.

El rótulo de menú «Cupones» del médico es descriptivo y no está confirmado por el PO. Las decisiones abiertas se muestran como pendientes, no como resueltas.

Maqueta de las pantallas de frontend por actor, **sin funcionalidad**. Cada pantalla dibuja junto a la interfaz el flujo de datos: fuentes, APIs externas consumidas, consultas a la BD interna, salidas a otros sistemas y pendientes (P-xx de `DECISIONES.md`).

**Versión editable y visible:** https://claude.ai/artifact/7JrgvXEa8yD5cSgGUGS8YE (privado; se comparte desde el menú Compartir del lienzo).

Los archivos `.dc.html` son el código fuente del lienzo. Dependen del motor del editor (`support.js`), por lo que abiertos directamente en un navegador pueden no verse igual. `canvas.json` guarda la disposición de las pantallas en el lienzo.

## Pantallas

| Actor | Archivo | Pantalla |
|---|---|---|
| — | `Main.dc.html` | Índice, leyenda y mapa de integraciones |
| Médico tratante | `Medico_AltaPaciente.dc.html` | Alta de paciente |
| Médico tratante | `Medico_AltaEstudio.dc.html` | Alta de estudio |
| Médico tratante | `Medico_MisEstudios.dc.html` (nombre de archivo histórico) | Estudios de mis pacientes e informes — D-15 |
| Médico tratante | `Medico_Cupones.dc.html` | Cupones: asignación digital de unidades a pacientes — D-19 |
| Paciente / Tutor | `Paciente_Presupuesto.dc.html` | Presupuesto y habilitación económica |
| Paciente / Tutor | `Paciente_Turno.dc.html` | Turno de extracción |
| Paciente / Tutor | `Paciente_Historial.dc.html` | Historial e informe |
| Paciente / Tutor | `Paciente_Perfil.dc.html` | Mi perfil |
| Administrativo | `Admin_Bandeja.dc.html` | Bandeja de actividades pendientes (pantalla inicial) — D-17 |
| Administrativo | `Admin_Presupuestos.dc.html` | Presupuestos y obras sociales |
| Administrativo | `Admin_Muestras.dc.html` | Muestras y sample sets generados automáticamente — D-18 |
| Administrativo | `Admin_Envios.dc.html` | Ministerio, FedEx y Facility de secuenciación — D-14 |
| Transportista (mobile) | `Transportista_Ruta.dc.html` | Orden del día |
| Transportista (mobile) | `Transportista_Parada.dc.html` | Detalle de parada |
| Bioinformático | `Bio_Bandeja.dc.html` | Bandeja de estudios |
| Bioinformático | `Bio_Variantes.dc.html` | Registro de variantes e informe |
| Bioinformático | `Bio_Informados.dc.html` | Estudios informados |
| Gerente médico | `Gerente_Catalogo.dc.html` | Patologías y síntomas |
| Gerente médico | `Gerente_Cupones.dc.html` | Cupones |

Todos los datos son marcadores (`[EST-0001]`, `[Nombre]`). Lo no definido en la documentación figura como pendiente o "a confirmar"; no se asumió respuesta.
