# Plan — Feature buscador de síntomas del Médico tratante (SNOMED + CDSS)

**Fase:** 07 (estudios) y 06 (pacientes, pantalla de alta); solo frontend.

**Objetivo:** pedido del usuario del 2026-11-25. Según el usuario, el buscador SNOMED del Médico tratante «no tiene una interfaz accesible y complejiza mucho la experiencia de usuario». Pide que «vaya completando sugerencias a medida que se escribe», como el del Gerente médico, y señala que «no deja seleccionar síntomas luego de visualizarlos».

**Diagnóstico:**
- En Alta de estudio, la búsqueda se disparaba recién al salir del campo (`onBlur`). Los resultados se mostraban como chips sin acción, que no se podían elegir.
- En Alta de paciente, el campo «Buscar síntoma…» no tenía funcionalidad.
- El servicio `consultarCDSS` (`POST /api/estudios/cdss/sintomas`, P-19 decisión (b)) existía, pero ninguna pantalla lo usaba.

**Análisis:**
- Los síntomas se eligen con la terminología de SNOMED (LEL O-Síntoma; ESC-03 ep. 3; S13 I1; D-09).
- El sistema consulta la API con los síntomas y autocompleta la Patología sospechada (D-10, AGENTS §7). Las coincidencias del CDSS se devuelven tal cual, cero, una o varias (P-19); la estrategia es P-28.
- No se agrega backend ni persistencia. El alta de Estudio no recibe síntomas (`AltaEstudioIn`). El alta de Paciente no tiene backend todavía: es de la fase 06, de otro integrante.

**Skills aplicadas:** `react-feature-ui`, `exoma-ux-ui`.

## Checklist
- [x] `components/sintomas/BuscadorSintomas.tsx`, combobox accesible (patrón ARIA 1.2):
  - sugerencias a partir de 3 letras, 300 ms después del último tecleo, descartando respuestas viejas;
  - se recorre con flechas, Enter elige y Esc cierra; también se puede elegir con el mouse;
  - los síntomas elegidos quedan como chips removibles, con el SCTID;
  - indica cuando busca, cuando los resultados son de prueba y cuando hay un error.
- [x] Alta de estudio (iteración 2, según `revisor-calidad` y la decisión del usuario sobre P-19 del 2026-11-25):
  - al elegir o quitar síntomas, El sistema consulta el CDSS solo (400 ms después del último cambio, descartando respuestas viejas);
  - agrega a «Patologías incluidas» todas las sugeridas que están en el catálogo (D-10, CA-01); el Médico puede quitar alguna, y una consulta nueva no repone las que quitó;
  - muestra cada sugerencia tal cual y su situación («En Patologías incluidas», «Quitada por vos», «No está en el catálogo del laboratorio»);
  - sin sugerencias o «no compatible»: muestra el mensaje del CDSS tal cual o, si no hay, uno propio (un solo texto).
- [x] Relación entre el CDSS y el catálogo **por código** (criterio técnico, GenLab P05): FABRY, POMPE, GAUCHER, ASMD y MPS1. Los códigos se confirmaron el 2026-11-25 con `GET /api/v1/patologias` del CDSS real.
- [x] Correcciones del buscador:
  - al acortar el texto se limpian «Buscando…» y el error;
  - «Sin coincidencias» va en la región de estado y no como opción;
  - el botón de quitar de cada chip dice «Quitar <término>» y devuelve el foco a la entrada.
- [x] Alta de paciente: el mismo buscador. La selección no se guarda, porque la pantalla todavía no tiene backend (fase 06).
- [x] Verificación:
  - `tsc`, `lint` y `build` sin errores;
  - por API contra los servicios reales: SNOMED con texto parcial y CDSS con tres síntomas, que sugirió ASMD y Gaucher.
- [x] `revisor-calidad` APROBADO (iteración 2).
- [ ] Pendiente para el equipo o el PO, dentro del «tratamiento de la respuesta» de P-19: qué pasa con las Patologías autocompletadas cuando se quitan los síntomas que las originaron (hoy siguen incluidas).
