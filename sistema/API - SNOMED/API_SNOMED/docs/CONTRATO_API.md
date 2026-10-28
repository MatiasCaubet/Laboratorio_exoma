# Contrato de la API de terminología SNOMED CT

**Versión 2.0 · 2026-10-28 · Decisiones API-15 a API-17 (equipo y cátedra).** Reemplaza la v1.0 del 2026-10-23 (API-13), que definía tres endpoints. D-09 deja el contrato a cargo del equipo; esto **no** es una confirmación del Product Owner.

## Alcance

- La API devuelve **síntomas** (LEL O17; S13.I1–I2): conceptos de la curaduría CUR-01 o de la lista cerrada CUR-02 con clasificación vigente aprobada (RN01), dentro del subconjunto de trabajo CUR-05.
- **No** sugiere patologías ni diagnósticos. Esa función es de la API de patologías a partir de síntomas (D-10, S22, P-19).
- **No** asigna códigos automáticamente: devuelve candidatos y el Médico tratante confirma la selección en el core (RN02, RN03).
- **Consumidores:** el core del laboratorio (`app/integraciones/`, a través del orquestador) y los grupos de la cátedra que la prueban con Swagger o Postman. Cada consumidor tiene su propia API key. Uso privado, de investigación, dentro de la materia (API-14, API-16).

## Convenciones

- **Base:** `https://svxmwjvsnaqjhowilzgw.supabase.co/functions/v1`. La API corre como Edge Function `terminologia` (API-16). En local se puede levantar con el edge-runtime (ver README).
- **Prueba de punta a punta:** `python scripts/prueba_punta_a_punta.py <base> <API key>`, que solo usa la biblioteca estándar.
- Los nombres van en español, como en el core (API-04, API-12).
- Los **SCTID son texto** en la salida (RN04).
- Codificación UTF-8. Se aceptan tildes y ñ. Las capas exacta, prefijo y léxica comparan contra `termino_normalizado` (API-06). La semántica usa el texto tal cual (SEM-01).
- **Acceso:** encabezado `X-API-Key` con la clave del consumidor.
- `publicacion`: fecha efectiva (AAAA-MM-DD) de la release cargada. Hay una sola publicación (RN05), así que no se puede elegir versión.

## Endpoint único

### `GET {base}/terminologia/sintomas`

Busca síntomas por lo que escribe el Médico tratante y devuelve el resultado exacto o los candidatos más cercanos.

| Parámetro | Tipo | Regla |
|---|---|---|
| `q` | texto | Obligatorio; mínimo 3 caracteres después de quitar espacios a los costados. |
| `limite` | entero | Opcional; 10 por defecto, de 1 a 50. |

**Cascada de estrategias** (API-15). Cada concepto aparece una sola vez, con la estrategia que lo encontró primero. Se consideran las descripciones activas **preferidas o aceptables** del refset 450828004.

1. `exacta`: término normalizado igual a la consulta. Si hay resultados, la búsqueda termina ahí.
2. Si no hubo exactos: `prefijo` (término que empieza con la consulta) y `lexica` (similitud por trigramas, `pg_trgm`, de al menos 0,50), combinadas, con el prefijo primero.
3. `semantica` (embeddings, SEM-01): corre si los pasos anteriores no devolvieron nada o si la mejor similitud léxica es menor a 0,80. El prefijo no tiene similitud, así que no corta la cascada.

```http
GET /functions/v1/terminologia/sintomas?q=me%20falta%20el%20aire&limite=5
X-API-Key: <clave del grupo>
```

Respuesta (forma real; `termino_coincidente` y `similitud` son ilustrativos):

```json
{
  "publicacion": "2026-08-20",
  "resultados": [
    {
      "sctid": "267036007",
      "termino_preferido": "disnea",
      "termino_coincidente": "falta de aire",
      "estrategia": "semantica",
      "similitud": 0.9312,
      "origen": "snomed"
    }
  ]
}
```

| Campo | Significado |
|---|---|
| `sctid` | Identificador del concepto, como texto. |
| `termino_preferido` | La descripción activa preferida del refset. **Es la que se muestra** (RN07). |
| `termino_coincidente` | El texto que coincidió con la consulta. Puede ser un sinónimo aceptable o, si `origen` es `coloquial`, una expresión del glosario. |
| `estrategia` | `exacta`, `prefijo`, `lexica` o `semantica`. |
| `similitud` | `null` en `exacta` y `prefijo`. En `lexica` es la similitud por trigramas (0 a 1). En `semantica` es el coseno entre vectores. **No es una probabilidad, y no es comparable entre estrategias.** |
| `origen` | `snomed` o `coloquial`. Una expresión `coloquial` es curaduría del equipo (SEM-02), **no** un término de SNOMED: no se muestra como término oficial. |

**Degradación:** si el modelo semántico no está disponible, la respuesta trae solo las estrategias `exacta`, `prefijo` y `lexica`, con 200. La respuesta **no lo indica**: también es normal que no haya resultados `semantica` cuando hubo exactos o una similitud léxica de 0,80 o más. El error queda solo en el registro (log) de la función.

## Códigos de respuesta (API-17)

Los errores tienen cuerpo `{"detalle": "<mensaje>"}`.

| Código | Cuándo |
|---|---|
| 200 | Búsqueda correcta. Una búsqueda sin resultados devuelve 200 con `resultados: []`. |
| 400 | Falta `q` o tiene menos de 3 caracteres; `limite` no es un entero o está fuera de 1–50. |
| 401 | Falta `X-API-Key` o la clave no es válida. |
| 404 | La ruta no existe. |
| 405 | Método distinto de `GET`. |
| 500 | Error inesperado. El cuerpo no expone detalles internos. |
| 503 | La base de datos no responde. |

## Documentación interactiva

- Swagger UI: `{base}/terminologia/docs`.
- Especificación OpenAPI: `{base}/terminologia/openapi.json`. Postman la importa con *Import → Link*.

Ninguna de las dos pide API key; las búsquedas sí.

## Fuera de este contrato

- Los endpoints `/sintomas/autocompletar` y `/sintomas/{sctid}` de la v1.0, retirados por API-15. **Consecuencia aceptada:** el core ya no puede consultar a la API si un SCTID sigue ofrecible. Recibe el SCTID en el momento de la búsqueda.
- La gestión de clasificaciones (aprobar o rechazar), que es el paso 3 del plan.
- La paginación más allá de `limite`.
