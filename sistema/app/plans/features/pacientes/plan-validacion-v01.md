# Antecedente histórico — Primera implementación paralela de V01

> **No usar como guía de nuevos desarrollos.** La especificación vigente es
> [`plan-validacion-clinica-autoinclusion.md`](plan-validacion-clinica-autoinclusion.md).
> Este documento solo explica la implementación inicial y cómo fue reemplazada por D-31.

**Fase:** 06 (WBS t-3-4)

**Estado:** histórico, superado por D-31. La primera implementación paralela fue retirada del código; no debe reintroducirse.

## Implementación vigente

- `_patologias_que_cumplen_v01` evalúa cada Patología con `se_caracteriza`: su Cardinal o al menos dos Secundarios distintos de esa misma Patología.
- No se suman Secundarios de Patologías diferentes y el Cardinal de una no valida otra. Una Patología sin catálogo no cumple.
- `_sugerencia_cdss` calcula **V01 local ∩ CDSS ∩ D-01**. La vista previa y el alta autoincluyen todas las coincidencias, sin elegir ni descartar un subconjunto.
- En altas nuevas con sospecha Clínica se exige ingresar Síntomas. La exención provisoria de P-01 queda limitada a la sospecha familiar asintomática.
- Un Paciente existente se selecciona sin revalidar su alta anterior.
- La intersección vacía y la respuesta «no compatible» conservan el bloqueo provisorio de P-19.
- La instantánea D-30 de Patologías y Genes y la precarga del Estudio no cambian.

## Contrato vigente de la vista previa

`POST /api/pacientes/patologias-sugeridas/` devuelve por cada Patología únicamente:

- `id_patologia`
- `nombre`
- `genes_obligatorios`

**No devuelve** `cumple_validacion` ni `mensaje_validacion`. Esos campos pertenecieron a la primera implementación y fueron retirados. El tipo TypeScript `PatologiaSugeridaPrevia` quedó como resto histórico y no debe usarse como contrato de desarrollos nuevos.

## Implementaciones retiradas

Las siguientes funciones pertenecieron a la primera implementación paralela y ya no forman parte del código vigente:

- `_evaluar_v01`
- `evaluar_validacion_clinica`
- `validar_diagnostico_presuntivo`
- `validacion_clinica_de_sugerencia`
- `catalogo_clinico_de`

También se retiró la exigencia de validar por separado cada Patología elegida por el Médico y la posibilidad de descartar sugerencias antes de guardar. D-31 reemplaza ese flujo por la autoinclusión de todas las coincidencias.

`tests_helpers.catalogo_v01` quedó sin referencias y no debe presentarse como helper necesario de la implementación actual.

## Cobertura vigente

`pacientes/tests_validacion_clinica.py` conserva pruebas útiles para:

- Cardinal y dos Secundarios.
- No mezclar Secundarios entre Patologías.
- Patologías sin catálogo.
- Intersección y autoinclusión.
- Patologías explícitas ajenas a la intersección.
- Sospecha clínica sin Síntomas y sospecha familiar asintomática.

Los SCTID usados en tests son ficticios y no constituyen datos clínicos reales.

## Cronología resumida

- `80a165f` y `cd9961b5`: agregan la primera implementación paralela, incluidos los campos de vista previa que ya no existen.
- `b81d0659`: documenta esa primera versión.
- `4985c09c`: resuelve parte de los conflictos y retira los campos del backend, pero deja restos de contrato y documentación.
- `ef96bc6d` y `1fb5a935`: integran el trabajo con development.
- `f26739a2`: elimina la duplicación y vuelve a la regla D-31 ya existente.
- `ad33908c`: incorpora esa simplificación final a development.

## Reglas que no deben reintroducirse

- Que el Médico elija o descarte Patologías sugeridas cuando hay varias coincidencias.
- Campos `cumple_validacion` y `mensaje_validacion` en la vista previa.
- Una segunda evaluación V01 independiente de `_patologias_que_cumplen_v01`.
- La afirmación de que una sospecha Clínica sin Síntomas puede continuar: actualmente se exige ingresar Síntomas.
- La consulta `catalogo_clinico_de`, eliminada junto con la implementación paralela.

## Referencias actuales

- `plans/features/pacientes/plan-validacion-clinica-autoinclusion.md`
- `sistema/DECISIONES.md`, D-31
- `sistema/app/AGENTS.md`, «Pacientes, validación V01 vigente»
- `sistema/app/docs/guias/catalogo_clinico.md`, §9
