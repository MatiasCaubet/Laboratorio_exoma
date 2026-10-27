# Contrato de la API de terminología SNOMED CT

**Versión 1.0 · 2026-10-23 · Decisión API-13 (equipo).** D-09 deja el contrato a cargo del equipo; esto **no** es una confirmación del Product Owner. La implementación corresponde al paso 5 del plan y todavía no existe.

## Alcance

- La API devuelve **síntomas** (LEL O17; S13.I1–I2): conceptos de la curaduría CUR-01 o de la lista cerrada CUR-02 con clasificación vigente aprobada (RN01).
- **No** sugiere patologías ni diagnósticos. Esa función es de la API de patologías a partir de síntomas (D-10, S22, P-19).
- **No** asigna códigos automáticamente: devuelve candidatos y el Médico tratante confirma la selección en el core (RN02, RN03).
- Es una API **interna**: la consume el core del laboratorio (`app/integraciones/`).

## Convenciones

- Prefijo: `/api/terminologia/`. Los nombres van en español, como en el core (API-04, API-12).
- Los **SCTID son texto** en la entrada y en la salida (RN04).
- Codificación UTF-8. Se aceptan tildes y ñ, y la consulta se normaliza igual que `termino_normalizado` (API-06).
- **Acceso**: encabezado `X-API-Key` con una clave por cliente, configurada en el servidor.
- `publicacion`: fecha efectiva (AAAA-MM-DD) de la release cargada. Hay una sola publicación (RN05), así que no se puede elegir versión.

## Endpoints

### `GET /api/terminologia/sintomas`

Busca síntomas por término.

| Parámetro | Tipo | Regla |
|---|---|---|
| `q` | texto | Obligatorio; mínimo 3 caracteres después de quitar espacios a los costados. |
| `limite` | entero | Opcional; 10 por defecto, de 1 a 50. |

Orden de estrategias (capa 1): primero `exacta` (término normalizado igual a la consulta) y después `prefijo` (término que empieza con la consulta). Se consideran las descripciones activas **preferidas o aceptables** del refset 450828004. Cada concepto aparece una sola vez.

```json
{
  "publicacion": "2026-08-20",
  "resultados": [
    {
      "sctid": "386661006",
      "termino_preferido": "fiebre",
      "termino_coincidente": "fiebre",
      "estrategia": "exacta"
    }
  ]
}
```

- `termino_preferido`: la descripción activa preferida del refset, que es la que se muestra (RN07).
- `termino_coincidente`: la descripción que coincidió con la consulta. Puede ser un sinónimo aceptable.

### `GET /api/terminologia/sintomas/autocompletar`

Igual que la búsqueda, pero solo con la estrategia `prefijo`, pensado para sugerir mientras se escribe. Tiene los mismos parámetros y la misma respuesta.

### `GET /api/terminologia/sintomas/{sctid}`

Devuelve un síntoma ofrecible.

```json
{
  "publicacion": "2026-08-20",
  "sctid": "386661006",
  "termino_preferido": "fiebre",
  "sinonimos": ["pirexia"]
}
```

`sinonimos`: las demás descripciones activas aceptables o preferidas del refset, sin el FSN.

## Errores

Cuerpo `{"detalle": "<mensaje>"}`.

| Código | Cuándo |
|---|---|
| 400 | `q` tiene menos de 3 caracteres, o `limite` está fuera de rango, o el `sctid` tiene un formato inválido (`^[1-9][0-9]{5,17}$`). |
| 401 | Falta `X-API-Key` o la clave no es válida. |
| 404 | El `sctid` no existe, no está activo o no tiene una clasificación vigente aprobada. No se distingue entre esos casos. |

Una búsqueda sin resultados devuelve 200 con `resultados: []`.

## Fuera de este contrato

- Las capas 2 (léxica, `pg_trgm`) y 3 (semántica). Cuando se agreguen, `estrategia` tendrá valores nuevos.
- La gestión de clasificaciones (aprobar o rechazar), que es el paso 3 del plan.
- La paginación más allá de `limite`.
