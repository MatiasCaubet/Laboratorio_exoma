> Documento rescatado de la API SNOMED original. Código completo en tag git archivo-api-snomed. API desplegada en Supabase.

# Instructivo para los grupos: API de síntomas SNOMED CT

**Versión 1.1 · 2026-11-02** (URL nueva y `x-region: us-east-1`, API-23) · Contrato completo: [CONTRATO_API.md](CONTRATO_API.md) v2.3

Esta API recibe lo que escribe un Médico tratante («me falta el aire», «cefal», «fiebrre») y devuelve los síntomas de **SNOMED CT Edición Argentina** que más se parecen. Ya está publicada en Supabase: **no hay que instalar nada**. Cada grupo la usa con una petición HTTP `GET` desde su código.

> Los resultados son **sugerencias**: el médico elige. Una similitud alta no es un diagnóstico ni una equivalencia clínica.

---

## 1. Lo que necesitás

| Qué | Dónde se consigue |
|---|---|
| **La URL** | Está en la sección 2 de este documento. |
| **La API key de tu grupo** | Te la pasa el equipo de la API en privado. Es un texto de unos 32 a 43 caracteres. |
| Un cliente HTTP | El de tu lenguaje (`requests`, `fetch`, `axios`, `HttpClient`…), Postman o Swagger. |

Cada grupo tiene **su propia clave**. No la compartas con otros grupos ni la subas al repositorio: si se filtra, avisá y se rota solo la tuya.

---

## 2. El endpoint

```
GET https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas?q={texto}&limite={n}
```

### Parámetros (en la URL)

| Parámetro | Obligatorio | Valores |
|---|---|---|
| `q` | Sí | Lo que escribió el médico, de 3 caracteres como mínimo. Mayúsculas y tildes no importan. |
| `limite` | No | Entero de 1 a 50. Por defecto, 10. |

### Encabezados

| Encabezado | Obligatorio | Valor |
|---|---|---|
| `X-API-Key` | **Sí** | La clave de tu grupo. |
| `x-region` | Recomendado | `us-east-1`. Sin él la respuesta es la misma, pero casi toda búsqueda por significado tarda ≈ 8 s en vez de ≈ 1,2 s. Si tu cliente no puede agregar encabezados, sumá `&forceFunctionRegion=us-east-1` a la URL. |

---

## 3. Probarla antes de programar

### Opción A: Swagger, en el navegador

1. Abrí con doble clic el archivo [`docs/swagger.html`](docs/swagger.html) de este repositorio. Si no tenés acceso al repo, pedíselo al equipo de la API: es un solo archivo y no contiene claves.
2. Tocá **Authorize**, pegá tu clave y tocá **Authorize** de nuevo.
3. Abrí **GET /sintomas**, tocá **Try it out**, escribí un `q` y tocá **Execute**. `x-region` ya viene completo.
4. Al terminar, tocá **Authorize → Logout**. La página recuerda la clave en ese navegador: no la uses en una computadora compartida.

> La ruta `.../terminologia/docs` de Supabase muestra código en vez de la página, porque Supabase entrega el HTML como texto plano. Usá `swagger.html`.

### Opción B: Postman

1. *Import → Link* y pegá: `https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/openapi.json`
2. En la colección, agregá el encabezado `X-API-Key` con tu clave.
3. El botón `</>` de Postman genera el código de la petición en tu lenguaje.

### Opción C: curl

```bash
curl -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" \
     --data-urlencode "q=me falta el aire" -d "limite=5" \
     -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1"
```

### Consultas para ver cada estrategia

| `q` | Qué esperar |
|---|---|
| `fiebre` | `exacta` → fiebre, y después `prefijo` → fiebre baja, fiebre continua… |
| `cefal` | `prefijo` → cefalea |
| `fiebrre` | `lexica` (error de tipeo) → fiebre |
| `me falta el aire` | `semantica` → disnea |
| `tengo chuchos de frío` | `semantica` → escalofríos, con `origen: coloquial` |
| `ab` | 400: tiene menos de 3 caracteres |

---

## 4. Integrarla en tu código

**Llamala desde tu backend, no desde el navegador.** Si el frontend llama directo, la clave queda visible para cualquiera que abra las herramientas del navegador. El flujo correcto es: frontend → tu backend → esta API.

Guardá la clave en una variable de entorno (por ejemplo, `SNOMED_API_KEY` en tu `.env`, que no se versiona).

### Python

```python
import os
import requests

URL = "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas"

def buscar_sintomas(texto, limite=10):
    respuesta = requests.get(
        URL,
        params={"q": texto, "limite": limite},  # requests codifica espacios y tildes
        headers={"X-API-Key": os.environ["SNOMED_API_KEY"], "x-region": "us-east-1"},
        timeout=15,  # una búsqueda que cae en un worker nuevo puede tardar unos 8 s
    )
    if respuesta.status_code == 200:
        return respuesta.json()["resultados"]
    if respuesta.status_code == 400:
        raise ValueError(respuesta.json()["detalle"])
    respuesta.raise_for_status()  # 401, 500, 503
```

### JavaScript / TypeScript (Node, Deno o backend)

```js
async function buscarSintomas(texto, limite = 10) {
  const url = new URL("https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas");
  url.search = new URLSearchParams({ q: texto, limite: String(limite) });
  const r = await fetch(url, {
    headers: { "X-API-Key": process.env.SNOMED_API_KEY, "x-region": "us-east-1" },
    signal: AbortSignal.timeout(15_000),
  });
  const cuerpo = await r.json();
  if (!r.ok) throw new Error(`${r.status}: ${cuerpo.detalle}`);
  return cuerpo.resultados;
}
```

### Autocompletado mientras el médico escribe

La API no necesita nada especial para mostrar resultados mientras se tipea, al estilo de un buscador: responde a cualquier texto de 3 caracteres o más, y la estrategia `prefijo` resuelve lo que todavía está incompleto («cefal» → cefalea). Lo que define cada grupo, en su frontend, es **cuándo** llamar.

**No llames en cada tecla.** Escribir «dolor abdominal» serían 13 pedidos, y casi todos inútiles. Cada búsqueda tarda entre 1 y 2 s, a veces hasta 8 s (sección 7), las respuestas pueden llegar desordenadas (la de «dolo» después que la de «dolor») y el plan gratuito de Supabase tiene un cupo mensual de invocaciones que comparten todos los grupos.

| Técnica | Qué hace |
|---|---|
| **Debounce** (unos 300 ms) | Espera a que el médico deje de tipear un instante antes de buscar. Así 13 pedidos se reducen a 1 o 2. |
| **Cancelar el pedido anterior** (`AbortController`) | Si llega una tecla nueva, aborta la búsqueda que estaba en curso. |
| **Descartar respuestas viejas** | Muestra la respuesta solo si corresponde a lo que hay escrito ahora. |
| **Mínimo de 3 caracteres** | Con menos no llames: la API respondería 400. |
| **Caché local** (opcional) | Si se borra y se vuelve a escribir lo mismo, no repitas el pedido. |

El flujo es: **frontend (debounce y cancelación) → tu backend (agrega la API key) → esta API**. El backend solo reenvía `q` y `limite`.

Ejemplo de frontend en JavaScript, que también sirve como base para React, Vue o Angular. `/api/sintomas` es la ruta de **tu** backend:

```js
const input = document.querySelector("#sintoma");
let temporizador = null;
let pedidoEnCurso = null;

input.addEventListener("input", () => {
  const texto = input.value.trim();
  clearTimeout(temporizador);
  pedidoEnCurso?.abort();                                // tecla nueva: cancela la búsqueda en curso
  if (texto.length < 3) return mostrar([]);            // la API exige 3 o más caracteres

  temporizador = setTimeout(async () => {                // debounce: 300 ms sin teclas
    pedidoEnCurso = new AbortController();
    try {
      const r = await fetch(`/api/sintomas?q=${encodeURIComponent(texto)}&limite=8`,
                            { signal: pedidoEnCurso.signal });
      if (!r.ok) return;                                 // 400, 401, 503…: no romper la lista
      const { resultados } = await r.json();
      if (input.value.trim() === texto) mostrar(resultados);   // descarta respuestas viejas
    } catch (e) {
      if (e.name !== "AbortError") console.error(e);
    }
  }, 300);
});

function mostrar(resultados) {
  // Lista desplegable con r.termino_preferido. Al elegir una opción, guardar r.sctid como texto.
}
```

Recomendaciones para la interfaz:
- **Mostrá `termino_preferido`** en cada opción. Si `origen` es `coloquial`, podés agregar «coincidió con: …» usando `termino_coincidente`.
- **Mostrá un indicador de carga**: una búsqueda puede tardar hasta unos 8 s cuando la función recarga el modelo.
- **Usá un `limite` chico** (5 a 10): en un desplegable no entran 50 opciones.
- **Que el médico elija siempre.** No completes el campo solo con el primer resultado: son sugerencias, no un diagnóstico.

---

## 5. La respuesta

```json
{
  "publicacion": "2026-08-20",
  "resultados": [
    {
      "sctid": "267036007",
      "termino_preferido": "disnea",
      "termino_coincidente": "falta de aire",
      "estrategia": "semantica",
      "similitud": 0.93,
      "origen": "snomed"
    }
  ]
}
```

Los valores del ejemplo son ilustrativos.

| Campo | Qué es | Cómo usarlo |
|---|---|---|
| `publicacion` | Fecha de la release de SNOMED cargada. | Guardala junto al síntoma, para saber de qué versión vino. |
| `sctid` | Identificador del concepto en SNOMED. | **Guardalo como texto, nunca como número**: puede tener 18 dígitos y un tipo numérico lo corrompe. |
| `termino_preferido` | El nombre oficial del síntoma. | **Es el que se le muestra al médico.** |
| `termino_coincidente` | El texto que coincidió con la búsqueda. | Sirve para explicar por qué apareció. Con `origen: coloquial` es una expresión del glosario («chuchos de frío»), no un término de SNOMED. |
| `estrategia` | Cómo se encontró: `exacta`, `prefijo`, `lexica` o `semantica`. | Informativo. |
| `similitud` | De 0 a 1 en `lexica` y `semantica`; `null` en `exacta` y `prefijo`. | No es una probabilidad. No compares similitudes de estrategias distintas. |
| `origen` | `snomed` o `coloquial`. | Indica si coincidió con un término de SNOMED o con el glosario coloquial. |

`resultados: []` con código 200 **no es un error**: significa que no se encontró nada.

---

## 6. Códigos HTTP

Todos los errores tienen el cuerpo `{"detalle": "..."}`.

| Código | Cuándo | Qué hacer |
|---|---|---|
| **200** | Búsqueda correcta, también sin resultados. | Mostrar los resultados. |
| **400** | Falta `q`, tiene menos de 3 caracteres o `limite` no es un entero de 1 a 50. | Corregir la petición; `detalle` dice qué falló. |
| **401** | Falta `X-API-Key` o la clave no es válida. | Revisar que pegaste solo la clave, sin espacios ni prefijos. |
| **404** | La ruta no existe. | Revisar la URL: la ruta es `/terminologia/sintomas`. |
| **405** | Se usó un método distinto de `GET`. | Usar `GET`. |
| **500** | Error inesperado de la API. | Reintentar más tarde y avisar al equipo de la API. |
| **503** | La base de datos no responde. | Reintentar más tarde. |

Si falla solo el modelo semántico, la API responde 200 con las estrategias exacta, prefijo y léxica.

---

## 7. Tiempos de respuesta

| Situación | Tiempo aproximado, con `x-region: us-east-1` |
|---|---|
| Búsqueda exacta (el término tal cual) | ≈ 1 a 2,5 s |
| Búsqueda por significado (cuando la función ya cargó el modelo) | ≈ 1,2 s |
| A veces, sobre todo después de un rato sin uso | ≈ 5 a 8 s, porque la función vuelve a cargar el modelo |

Usá un *timeout* de 15 s como mínimo y, si querés, mostrá un indicador de carga.

---

## 8. Problemas frecuentes

| Síntoma | Causa probable |
|---|---|
| 401 con la clave correcta | Copiaste también el nombre de la variable, `=`, una coma o un espacio. La clave es solo el valor. |
| Tarda ≈ 8 s siempre | Falta el encabezado `x-region: us-east-1`. Si lo tenés, es normal que pase de vez en cuando (sección 7). |
| Error de CORS en el navegador | La API acepta cualquier origen, así que el error indica un encabezado no permitido (solo se aceptan `X-API-Key`, `Content-Type` y `x-region`), un método distinto de `GET` o una URL equivocada. Igual, conviene llamar desde el backend, para no exponer la clave (sección 4). |
| `SyntaxError` al leer el JSON | Supabase puede devolver un cuerpo que no es JSON (por ejemplo, un error 546 de la plataforma). Revisá el código HTTP antes de parsear. |
| `.../terminologia/docs` muestra código | Es una limitación de Supabase. Usá `docs/swagger.html` o Postman. |
| El SCTID cambió de valor | Lo guardaste como número. Usá texto. |

---

## 9. Límites que conviene conocer

- El catálogo es un **subconjunto de trabajo de 1500 síntomas**, de 15 777 posibles, aprobado por la cátedra. Algunos síntomas muy específicos no están.
- El glosario coloquial (86 expresiones argentinas) **no tiene validación clínica** todavía.
- La API **no entiende negaciones**: «no tengo fiebre» puede devolver fiebre.
- La URL puede cambiar si el proyecto se migra a la región de São Paulo. Si pasa, se avisa.

**Contacto:** el equipo de la API SNOMED (Matías Caubet).
