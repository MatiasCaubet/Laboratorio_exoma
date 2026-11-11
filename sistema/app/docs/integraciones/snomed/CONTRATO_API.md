> Documento rescatado de la API SNOMED original. Código completo en tag git archivo-api-snomed. API desplegada en Supabase.

# Contrato de la API de terminología SNOMED CT

**Versión 2.3 · 2026-11-02 · Decisiones API-15 a API-23 (equipo y cátedra).** La v2.3 cambia la base URL (proyecto nuevo en `sa-east-1`) y el valor recomendado de `x-region` a `us-east-1` (API-23), sin cambiar la interfaz ni las claves. La v2.2 baja el mínimo de similitud de la estrategia `lexica` de 0,50 a 0,35 (API-20) y completa los resultados exactos con los de prefijo (API-21), sin cambiar la interfaz. La v2.1 agrega el ejemplo real, la nota sobre resultados vacíos, la latencia y el encabezado recomendado `x-region`, sin cambiar la interfaz de la v2.0 del mismo día. La v2.0 reemplazó a la v1.0 del 2026-10-23 (API-13), que definía tres endpoints. D-09 deja el contrato a cargo del equipo; esto **no** es una confirmación del Product Owner.

## Alcance

- La API devuelve **síntomas** (LEL O17; S13.I1–I2): conceptos de la curaduría CUR-01 o de la lista cerrada CUR-02 con clasificación vigente aprobada (RN01), dentro del subconjunto de trabajo CUR-05.
- **No** sugiere patologías ni diagnósticos. Esa función es de la API de patologías a partir de síntomas (D-10, S22, P-19).
- **No** asigna códigos automáticamente: devuelve candidatos y el Médico tratante confirma la selección en el core (RN02, RN03).
- **Consumidores:** el core del laboratorio (`app/integraciones/`) y los grupos de la cátedra que la prueban con Swagger o Postman. Cada consumidor tiene su propia API key: `orquestador` (el core), `grupo1` a `grupo10` (los 10 grupos de la cátedra, según el usuario el 2026-10-28) y `calentador` (el ping de API-18). Se pueden rotar o revocar una por una. Uso privado, de investigación, dentro de la materia (API-14, API-16).

## Convenciones

- **Base:** `https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1` (desde el 2026-11-02, API-23; antes `https://svxmwjvsnaqjhowilzgw.supabase.co/functions/v1`, hoy restringida). La API corre como Edge Function `terminologia` (API-16). En local se puede levantar con la imagen `supabase/edge-runtime`, y entonces la base es `http://127.0.0.1:9000`.
- **Prueba de punta a punta:** `python scripts/prueba_punta_a_punta.py <base> <API key>`, que solo usa la biblioteca estándar.
- Los nombres van en español, como en el core (API-04, API-12).
- Los **SCTID son texto** en la salida (RN04).
- Codificación UTF-8. Se aceptan tildes y ñ. Las capas exacta, prefijo y léxica comparan contra `termino_normalizado` (API-06). La semántica usa el texto tal cual (SEM-01).
- **Acceso:** encabezado `X-API-Key` con la clave del consumidor.
- **Región (API-19, API-23), recomendado:** encabezado `x-region: us-east-1`, o `?forceFunctionRegion=us-east-1` si no se pueden agregar encabezados. Se configura una vez en el cliente. Sin él la respuesta es la misma, pero casi toda búsqueda que llega a la capa semántica tarda ≈ 8 s.
- **CORS** (API-17): la búsqueda responde a cualquier origen (`Access-Control-Allow-Origin: *`), con los métodos `GET` y `OPTIONS` y los encabezados `X-API-Key`, `Content-Type` y `x-region`. Swagger y Postman no lo necesitan; sirve para que un frontend llame desde el navegador. **Riesgo:** en ese caso la API key queda visible en el navegador. Conviene llamar desde el backend de cada grupo; si se expone una clave, se rota esa sola.
- `publicacion`: fecha efectiva (AAAA-MM-DD) de la release cargada. Hay una sola publicación (RN05), así que no se puede elegir versión.

## Endpoint único

### `GET {base}/terminologia/sintomas`

Busca síntomas por lo que escribe el Médico tratante y devuelve el resultado exacto o los candidatos más cercanos.

| Parámetro | Tipo | Regla |
|---|---|---|
| `q` | texto | Obligatorio; mínimo 3 caracteres después de quitar espacios a los costados. |
| `limite` | entero | Opcional; 10 por defecto, de 1 a 50. |

**Cascada de estrategias** (API-15). Cada concepto aparece una sola vez, con la estrategia que lo encontró primero. Se consideran las descripciones activas **preferidas o aceptables** del refset 450828004.

1. `exacta`: término normalizado igual a la consulta. Si hay resultados, se completan con los de `prefijo` (términos que empiezan con la consulta, por ejemplo «fiebre» → «fiebre baja», «fiebre continua»), hasta el `limite`, y la búsqueda termina ahí: no corren `lexica` ni `semantica` (API-21).
2. Si no hubo exactos: `prefijo` (término que empieza con la consulta) y `lexica` (similitud por trigramas, `pg_trgm`, de al menos 0,35; API-20), combinadas, con el prefijo primero.
3. `semantica` (embeddings, SEM-01): corre si los pasos anteriores no devolvieron nada o si la mejor similitud léxica es menor a 0,80. El prefijo no tiene similitud, así que no corta la cascada.

```http
GET /functions/v1/terminologia/sintomas?q=tengo%20chuchos%20de%20fr%C3%ADo&limite=2
X-API-Key: <clave del grupo>
x-region: us-east-1
```

Respuesta, medida el 2026-10-28 contra la función desplegada (modelo q8):

```json
{
  "publicacion": "2026-08-20",
  "resultados": [
    {
      "sctid": "43724002",
      "termino_preferido": "escalofríos",
      "termino_coincidente": "chuchos de frío",
      "estrategia": "semantica",
      "similitud": 0.9684,
      "origen": "coloquial"
    },
    {
      "sctid": "102997000",
      "termino_preferido": "psicroalgia",
      "termino_coincidente": "psicroalgia",
      "estrategia": "semantica",
      "similitud": 0.9173,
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
| 200 | Búsqueda correcta. Una búsqueda sin resultados devuelve 200 con `resultados: []`. Mientras el umbral semántico siga en 0 (sin calibrar, SEM-01), la capa semántica casi siempre devuelve candidatos, aunque sean de baja similitud: una lista vacía es rara. |
| 400 | Falta `q` o tiene menos de 3 caracteres; `limite` no es un entero o está fuera de 1–50. |
| 401 | Falta `X-API-Key` o la clave no es válida. |
| 404 | La ruta no existe. |
| 405 | Método distinto de `GET`. |
| 500 | Error inesperado. El cuerpo no expone detalles internos. |
| 503 | La base de datos no responde. |

## Latencia

Medida el 2026-11-02 contra el proyecto de `sa-east-1` (API-23), llamando desde Argentina. Son 12 búsquedas semánticas por columna, con 2 s entre una y otra:

| | Con `x-region: us-east-1` | Con `x-region: sa-east-1` | Sin región |
|---|---|---|---|
| Media | **≈ 2,6 s** | ≈ 7,0 s | ≈ 8,5 s |
| Mediana | **≈ 1,2 s** | ≈ 8,2 s | ≈ 8,2 s |
| Respuestas en menos de 3 s | 8 de 12 | 2 de 12 | 0 de 12 |

- Búsquedas exactas, sin capa semántica (10 por columna, misma fecha): con `x-region: us-east-1`, media ≈ 1,9 s y mediana ≈ 2,3 s, probablemente porque cada consulta cruza a São Paulo; sin encabezado, media ≈ 0,7 s y mediana ≈ 0,6 s. Es el costo de `us-east-1`: se recomienda igual porque la diferencia en la capa semántica es mayor.
- La base está en `sa-east-1`, pero en esa región Supabase apagó los workers apenas terminaron, en los logs revisados (`EarlyDrop`), y el worker nuevo vuelve a descargar y cargar el modelo (≈ 8 s). En `us-east-1` los workers se reutilizan más, y en caliente una búsqueda semántica tarda ≈ 1,2 s, aunque cada consulta cruce a São Paulo.
- La función caliente (API-18) está apagada desde el 2026-11-02 (API-22).
- Las mediciones del proyecto anterior (`us-west-2`, 2026-10-28: ≈ 0,46–0,83 s en caliente) quedan como antecedente.

## Documentación interactiva

- Swagger UI: abrir [`docs/swagger.html`](swagger.html) con doble clic. Supabase entrega el HTML de las Edge Functions como `text/plain`, así que `{base}/terminologia/docs` en `*.supabase.co` muestra el código fuente en vez de la página. Esa ruta solo sirve en local.
- Especificación OpenAPI: `{base}/terminologia/openapi.json`, con CORS abierto y el servidor como URL absoluta, así que la puede leer cualquier Swagger UI. Postman la importa con *Import → Link*.

Ninguna de las dos pide API key; las búsquedas sí. `swagger.html` recuerda la clave en el navegador (`localStorage`) para no pedirla en cada recarga: no la uses en equipos compartidos y, al terminar, tocá **Authorize → Logout**. La URL del proyecto está escrita en ese archivo: si el proyecto se migra (API-19), hay que actualizarla.

## Fuera de este contrato

- Los endpoints `/sintomas/autocompletar` y `/sintomas/{sctid}` de la v1.0, retirados por API-15. **Consecuencia aceptada:** el core ya no puede consultar a la API si un SCTID sigue ofrecible. Recibe el SCTID en el momento de la búsqueda.
- La gestión de clasificaciones (aprobar o rechazar), que es el paso 3 del plan.
- La paginación más allá de `limite`.
