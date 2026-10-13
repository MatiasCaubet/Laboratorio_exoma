# Prototipo de pantallas — Sistema core del laboratorio de exoma clínico

Maqueta de las pantallas de frontend por actor, **sin funcionalidad**. Cada pantalla dibuja junto a la interfaz el flujo de datos: fuentes, APIs externas consumidas, consultas a la BD interna, salidas a otros sistemas y pendientes (P-xx de `DECISIONES.md`).

**Versión editable y visible:** https://claude.ai/artifact/7JrgvXEa8yD5cSgGUGS8YE (privado; se comparte desde el menú Compartir del lienzo).

Los archivos `.dc.html` son el código fuente del lienzo. Dependen del motor del editor (`support.js`), por lo que abiertos directamente en un navegador pueden no verse igual. `canvas.json` guarda la disposición de las pantallas en el lienzo.

## Pantallas

| Actor | Archivo | Pantalla |
|---|---|---|
| — | `Main.dc.html` | Índice, leyenda y mapa de integraciones |
| Médico tratante | `Medico_AltaPaciente.dc.html` | Alta de paciente |
| Médico tratante | `Medico_AltaEstudio.dc.html` | Alta de estudio |
| Médico tratante | `Medico_MisEstudios.dc.html` | Mis estudios e informes |
| Paciente / Tutor | `Paciente_Presupuesto.dc.html` | Presupuesto y habilitación económica |
| Paciente / Tutor | `Paciente_Turno.dc.html` | Turno de extracción |
| Paciente / Tutor | `Paciente_Historial.dc.html` | Historial e informe |
| Paciente / Tutor | `Paciente_Perfil.dc.html` | Mi perfil |
| Administrativo | `Admin_Presupuestos.dc.html` | Presupuestos y obras sociales |
| Administrativo | `Admin_Muestras.dc.html` | Muestras y sample sets |
| Administrativo | `Admin_Envios.dc.html` | Ministerio, FedEx y Corea |
| Transportista (mobile) | `Transportista_Ruta.dc.html` | Orden del día |
| Transportista (mobile) | `Transportista_Parada.dc.html` | Detalle de parada |
| Bioinformático | `Bio_Bandeja.dc.html` | Bandeja de estudios |
| Bioinformático | `Bio_Variantes.dc.html` | Registro de variantes e informe |
| Bioinformático | `Bio_Informados.dc.html` | Estudios informados |
| Gerente médico | `Gerente_Catalogo.dc.html` | Patologías y síntomas |
| Gerente médico | `Gerente_Cupones.dc.html` | Cupones |

Todos los datos son marcadores (`[EST-0001]`, `[Nombre]`). Lo no definido en la documentación figura como pendiente o "a confirmar"; no se asumió respuesta.
