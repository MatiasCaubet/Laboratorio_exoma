# Importación de la release RF2

Documenta el comando `importar_rf2` (`apps/terminologia/importacion.py` y `curaduria.py`), como pide el AGENTS de la API antes de las cargas grandes. Las decisiones están en [DECISIONES.md](DECISIONES.md): API-08, API-11 y CUR-01 a CUR-04.

## Uso

```bash
poetry run python manage.py importar_rf2 [--release <carpeta con Snapshot/>] [--refset <refsetId>]
```

Por defecto usa `SNOMED_RELEASE_PATH` y `SNOMED_REFSET_IDIOMA` (450828004).

## Archivos que lee

Solo de `Snapshot/`; cada patrón debe coincidir con exactamente un archivo:

| Tabla | Archivo RF2 |
|---|---|
| concepto | `Terminology/sct2_Concept_Snapshot*.txt` |
| descripcion | `Terminology/sct2_Description_Snapshot*.txt` |
| relacion_entre_conceptos | `Terminology/sct2_Relationship_Snapshot*.txt` |
| miembro_de_refset_de_idioma | `Refset/Language/der2_cRefset_LanguageSnapshot*.txt` |

Los archivos son TSV sin comillas, en UTF-8. Si el encabezado no coincide exactamente con el esperado o una fila tiene otra cantidad de columnas, la importación se aborta.

## Selección (RN14)

1. **Grafo.** Se recorre `Relationship` y se toman solo las relaciones activas e **inferidas** (`characteristicTypeId` 900000000000011006): «es un» (padre → hijos) y destinos de los demás atributos.
2. **CUR-01.** Se toman los hallazgos clínicos activos (descendientes de 404684003) y se les aplica la regla completa de DECISIONES § CUR-01:
   - se descuentan las subjerarquías excluidas, la exclusión puntual y los atributos hacia trastornos, medicamentos u organismos;
   - se exige FSN preferido «(hallazgo)» que pase las reglas `TEXTO_EXCLUIDO` y `NO_MANIFESTACION` y que no sea un agrupador de navegación.
3. **CUR-02.** Se suman los SCTID de la lista cerrada que CUR-01 no incluyó. Si alguno no está activo, no desciende de 404684003 o no tiene FSN preferido en el refset, se aborta.
4. **Conceptos** = síntomas (CUR-01 ∪ CUR-02) + 2 auxiliares: 404684003 |hallazgo clínico| y 116680003 |es un|. Si falta un auxiliar en la release, se aborta.
5. **Relaciones** = solo «es un» inferidas, con origen en un síntoma y destino en un concepto cargado, activas o no (RN06). No se carga ninguna relación de atributo.
6. **Descripciones** = las de esos conceptos que tienen algún miembro en el refset configurado, de cualquier idioma y estado. No se filtra por `languageCode` (RN08).
7. **Miembros** = los del refset configurado que apuntan a esas descripciones.

## Carga (RN15)

Todo ocurre en **una transacción**, serializada con `pg_advisory_xact_lock`:

1. Para cada tabla, en orden concepto → descripcion → miembro → relacion:
   - `CREATE TEMP TABLE stg_* ON COMMIT DROP` y `COPY` de las filas seleccionadas.
   - Control de huérfanas: si alguna fila apunta a un componente que no existe, se aborta.
   - Upsert `INSERT … ON CONFLICT (id RF2) DO UPDATE … WHERE (…) IS DISTINCT FROM (…)`.
2. **Clasificaciones**, solo agregando registros (RN11). Cada sentencia usa un único `clock_timestamp()` como fecha de registro y de validación.
   - Síntomas sin aprobación vigente → `aprobado`, con el criterio de CUR-01 o de CUR-02 según por cuál entraron.
   - Conceptos con aprobación vigente que ya no cumplen ninguno de los dos → `rechazado` (CUR-03).
3. **Invariante «solo síntomas»**: todo concepto guardado es auxiliar o tiene clasificación. Si no se cumple, se aborta (lo prueba `test_invariante_aborta_con_concepto_no_clasificado`).
4. **Informe RN07**: `advertencias_sintomas(refset)` lista los síntomas aprobados que no se ofrecen.

Si algo falla, la transacción se revierte y la base queda como estaba. Las columnas inmutables según RF2 entran en el `SET` del upsert: si una publicación nueva las cambiara, el trigger `rechazar_cambio_inmutable` aborta la carga.

**No cubre bajas físicas.** Un componente que desaparece de una release posterior queda en la base. Si era síntoma, queda rechazado (CUR-03). El reemplazo completo de publicación sigue pendiente (V5 §7).

## Índices

Las migraciones los crean antes de la carga; con este volumen no hace falta quitarlos y recrearlos:

- `ix_descripcion_normalizado`: `termino_normalizado text_pattern_ops`, para búsqueda exacta y por prefijo.
- `ix_descripcion_concepto`, `ix_miembro_descripcion_refset` e `ix_relacion_origen` / `_destino` / `_tipo`.
- El índice `pg_trgm` de la capa 2 todavía no se crea.

## Resultado con la release 20260820 (2026-10-23, PostgreSQL 18 local)

| Tabla | Filas |
|---|---|
| concepto | 15 779 (15 777 síntomas + 2 auxiliares) |
| descripcion | 41 647 |
| miembro_de_refset_de_idioma | 78 793 |
| relacion_entre_conceptos | 14 598 (todas «es un» inferidas) |
| clasificacion_de_sintoma | 15 777 aprobadas (15 743 CUR-01 + 34 CUR-02) |

- Duración: alrededor de 1 min. Tamaño de las 5 tablas con índices: 39 MB.
- Una segunda ejecución escribió 0 filas y 0 clasificaciones (idempotente).
- `advertencias_sintomas`: 0.
- `sintomas_disponibles('450828004')`: 15 777 filas, una por síntoma.

### Curaduría: de 129 073 hallazgos clínicos activos a 15 777 síntomas

| Motivo | Conceptos |
|---|---|
| 64572001 enfermedad (trastorno) | −92 494 |
| Contexto, gestión y atención: procedimiento 6 212, administrativos 1 610, contexto social 419, equipamiento 173, dispositivo 45, nivel de riesgo 326, manejo de la salud 295, conocimientos 85, adherencia 11, dieta 338, embarazo/parto/puerperio 830, fetal 336, heridas CDC 5, piercing 19, restos humanos 36, donación 22, porcentaje de discapacidad 33, estomas 26, Apgar 49, incidente adverso 11, víctima 162, proceso de muerte 1 | −11 044 |
| Resultados de pruebas: hallazgo mediante un método 2 083, aquinesia cardíaca 28, susceptibilidad a caries 6 | −2 117 |
| Enfermedades: tumor - hallazgo 334, portador de un trastorno 92, condición de la enfermedad 10, convalecencia 7, afección 7, GOLD 4, arteria coronaria 1, muerte súbita del lactante 1, lesión tumoral cerebral 3 | −459 |
| Medicamentos y sustancias: alergias e intolerancias 1 410, hipersensibilidad 8, tratamiento farmacológico 117, acción de fármacos 12, respuesta a fármacos 18, interacciones 5, actividad enzimática 17, inmunización 4, agente anestésico 24, tabaco 97, alcohol 126, abuso de sustancias 92, adicción 3, obtención de medicamentos 1 | −1 934 |
| Exclusiones puntuales: 105721009 problema y/o enfermedad general y 871840004 episodio de depresión (solo los conceptos) | −2 |
| Atributo hacia trastorno | −185 |
| Atributo hacia sustancia, producto o medicamento | −52 |
| Atributo hacia organismo | −39 |
| FSN sin «(hallazgo)» en el refset | 0 |
| `TEXTO_EXCLUIDO` (enfermedad, trastorno, infección, organismo, fármaco, sustancia, síndrome, tumor, lesión ocupante, diverticulosis, prueba, puntaje, escalas de anestesia) | −670 |
| `NO_MANIFESTACION` (normal, presente, estable, intacto, simétrico, permeable, «capaz de», «cumple», lateralidad, «hallado», muerte; salvo 5 signos conservados) | −1 854 |
| Agrupadores de navegación | −2 480 |
| **CUR-01** | **15 743** |
| Lista cerrada CUR-02 | +34 |
| **Síntomas** | **15 777** |

El comando imprime el detalle por subjerarquía en cada ejecución.

### Verificación independiente

Un script de control recorre la release completa y la base cargada, sin usar `curaduria.py` (detalle en DECISIONES § Resultado y verificación):
- 0 trastornos fuera de la lista CUR-02;
- 0 conceptos en sustancia, producto, medicamento u otras jerarquías no clínicas;
- 0 atributos hacia medicamentos u organismos;
- solo relaciones «es un»;
- auxiliares sin clasificación.

Muestra de 300 clasificada a mano: 0 enfermedades fuera de CUR-02 y 0 medicamentos; 13,3 % no son manifestaciones (límite aceptado por el usuario con tope del 15 % sobre la estimación, CUR-04).

## Migración a Supabase (2026-10-23)

Se ejecutó con `DATABASE_URL` de `.env.supabase` (session pooler, puerto 5432) más `sslmode=require`, sin versionar credenciales. Supabase corre PostgreSQL 17, con la collation ICU `und-x-icu` disponible.

1. `manage.py migrate`: se aplicaron `terminologia.0001_initial` y `0002_reglas_v5` (además de `contenttypes` y `auth`).
2. `manage.py importar_rf2`: 42 s, con las mismas cifras que en local (concepto 15 779, descripcion 41 647, miembro 78 793, relacion 14 598 y 15 777 clasificaciones aprobadas). La segunda corrida escribió 0 filas.
3. Verificación:
   - `sintomas_disponibles('450828004')` devuelve 15 777 filas y ocupa 39 MB.
   - Las 5 tablas tienen RLS activado y la vista `clasificacion_vigente` tiene `security_invoker=true`.
   - Con `SET ROLE anon` y `SET ROLE authenticated`, las 5 tablas y la vista devuelven 0 filas, así que PostgREST no expone datos.
   - La normalización ICU da `FIÉBRE Ñandú` → `fiebre ñandu` y `termino_normalizado` coincide con el local.
   - El control independiente contra Supabase da los mismos resultados que en local: 0 trastornos fuera de CUR-02 y 0 medicamentos.
