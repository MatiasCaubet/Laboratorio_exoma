# Módulo de familiograma — contrato de la API

**Versión 1.0 · 2026-12-01.** Transcripción a Markdown de `sistema/app/explicaciones-APIs/Modulo de familiograma.pptx` (10 diapositivas, «Laboratorio · TTPS»), módulo adicional 1 de la cátedra. Se agrega la §11 con lo observado contra el servicio real el 2026-12-01 usando la clave del Grupo 4. Es un documento técnico del nivel 1 y se subordina a `sistema/AGENTS.md` y `sistema/DECISIONES.md` (D-11, P-20, P-34, CT-01). Uso en el core: `docs/guias/integraciones.md` §7 y `plans/features/pacientes/plan-familiograma.md`.

Este documento no copia las claves de los diez grupos de la diapositiva 10. La del Grupo 4 está solo en `INTEGRACION_FAMILIOGRAMA_KEY`, dentro del `.env` (app/AGENTS.md, «Cómo correr»).

---

## 1. Portada (diapositiva 1)

**Módulo de familiograma.** API para los grupos de Laboratorio. Cómo llamar a los endpoints y usar la imagen devuelta.

## 2. Dos endpoints principales (diapositiva 2)

| Método | Ruta respecto de BASE | Resultado |
|---|---|---|
| GET | `/parentescos` | Catálogo para armar el selector |
| POST | BASE, sin sufijo | Imagen SVG codificada en base64 |

**BASE:** `https://cnylfdemauswqeqmvwmz.supabase.co/functions/v1/familiograma`

Además, `GET BASE + /salud` es público y devuelve `{"estado":"disponible"}`.

## 3. Una clave por grupo (diapositiva 3)

Hay 10 claves, una para cada grupo. Cada clave se asocia al nombre de un grupo, y el validador la comprueba y reconoce ese cliente.

```
x-api-key: CLAVE_DEL_GRUPO
Content-Type: application/json
```

- La clave se usa desde el servidor del grupo y se conserva como secreto.
- La identidad se reconoce al validar. Hoy no se guarda un historial de llamadas.

## 4. `GET /parentescos` (diapositiva 4)

No recibe cuerpo. Devuelve 16 elementos con `id` y `parentesco`.

| id | parentesco | id | parentesco |
|---|---|---|---|
| 0 | paciente | 8 | primo/a paterno/a |
| 1 | progenitor | 9 | hijo/a |
| 2 | hermano/a | 10 | medio hermano/a materno/a |
| 3 | abuelo/a materno/a | 11 | medio hermano/a paterno/a |
| 4 | abuelo/a paterno/a | 12 | pareja del paciente |
| 5 | tío/a materno/a | 13 | suegro/a |
| 6 | tío/a paterno/a | 14 | sobrino/a |
| 7 | primo/a materno/a | 15 | nieto/a |

El selector usa `id` como valor y `parentesco` como etiqueta. El 0 corresponde al paciente y se excluye al agregar familiares.

## 5. `POST` a BASE: qué recibe (diapositiva 5)

```json
{"personas": [
  {"parentesco": 0, "nombre": "Tomás",
   "apellido": "Ruiz", "sexo": "hombre",
   "edad": 9},
  {"parentesco": 1, "nombre": "Carolina",
   "apellido": "Ruiz", "sexo": "mujer",
   "edad": 36},
  {"parentesco": 1, "nombre": "Martín",
   "apellido": "Ruiz", "sexo": "hombre",
   "edad": 43, "fallecido": true}
]}
```

- Obligatorios por persona: `parentesco`, `nombre` y `apellido`.
- Debe haber exactamente un paciente, con código 0.
- Los vínculos se deducen a partir de los códigos. Si faltan referencias o hay ambigüedad, devuelve 422.

## 6. Datos opcionales del POST (diapositiva 6)

| Campo | Qué se envía / valor por defecto |
|---|---|
| `sexo` | `hombre`, `mujer` o `no_identificado` (por defecto) |
| `edad` | Años; admite fracciones. Omitida o `null`: desconocida |
| `fallecido` | `true` o `false`. Por defecto: `false` |
| `sintomas` | Lista de `{codigo, nombre}`. Por defecto: `[]` |
| `diagnosticos` | Lista de `{codigo, nombre}`. Por defecto: `[]` |
| `opciones.reglaSospecha` | `desactivada` o `un_cardinal_o_dos_secundarios` |

Ejemplo: el diagnóstico confirmado de Carolina.

```json
"diagnosticos": [{"codigo":"SIM-FABRY", "nombre":"Fabry"}]
```

## 7. Qué devuelve el POST (diapositiva 7)

```json
{
  "advertencias": [],
  "imagen": {
    "tipo": "image/svg+xml",
    "base64": "PHN2Zy..."
  }
}
```

El SVG puede mostrarse, guardarse o convertirse al formato que necesite cada grupo.

```js
img.src = "data:" + datos.imagen.tipo +
          ";base64," + datos.imagen.base64;
```

La diapositiva incluye este ejemplo de imagen ([ejemplo_familiograma_diapositiva7.png](ejemplo_familiograma_diapositiva7.png)):

![Familiograma de ejemplo: Carolina Ruiz (progenitor, 36 años, Dx Fabry), Martín Ruiz (progenitor, fallecido a los 43) y Tomás Ruiz (paciente, 9 años)](ejemplo_familiograma_diapositiva7.png)

Simbología de la imagen:
- Flecha: paciente.
- Diagonal: fallecimiento.
- Relleno sólido: diagnóstico.
- Rayado: sospecha.
- Vacío: sin diagnóstico ni sospecha representados.

El rayado es una propuesta del equipo del módulo y no representa un diagnóstico confirmado.

## 8. Cómo llamarla desde el servidor (diapositiva 8)

```js
const respuesta = await fetch(BASE, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    "x-api-key": process.env.FAMILIOGRAMA_API_KEY
  },
  body: JSON.stringify({ personas })
});
const datos = await respuesta.json();
if (!respuesta.ok) throw new Error(datos.error.mensaje);
```

Para el catálogo se usa `BASE + "/parentescos"`, con método GET y la misma clave. El servidor del grupo entrega después la imagen a su frontend.

## 9. Errores y alcance (diapositiva 9)

| HTTP | Qué revisar |
|---|---|
| 401 | Falta `x-api-key` o la clave no es válida |
| 400 / 415 | JSON mal formado / Content-Type incorrecto |
| 422 | Campos inválidos, paciente incorrecto o vínculos ambiguos |
| 413 | La entrada supera 1 MiB |
| 500 / 502 | Error interno / fallo del evaluador conectado |

- Un error incluye `codigo`, `mensaje` y los detalles de los campos afectados.
- El módulo devuelve la imagen; cada grupo decide dónde guardarla y cómo mostrarla.
- La evaluación de síntomas usa, por ahora, un catálogo provisorio.

## 10. Swagger y claves (diapositiva 10)

- Swagger: <https://laboratorio-navy-eta.vercel.app/familiograma-api/index.html>
- Claves por grupo: no se transcriben (ver el encabezado). La del Grupo 4 va en `INTEGRACION_FAMILIOGRAMA_KEY`.

---

## 11. Verificación contra el servicio real (2026-12-01, clave del Grupo 4)

Esto es lo que se observó con llamadas reales. No es parte de la presentación, sino evidencia técnica que completa lo que las diapositivas no precisan.

**Respuestas generales**

| Caso | Resultado observado |
|---|---|
| `GET /salud` | 200 `{"estado":"disponible"}` |
| `GET /parentescos` | 200, los mismos 16 elementos de §4 |
| Sin `x-api-key` | 401 `NO_AUTORIZADO` |
| `Content-Type: text/plain` | 415 `TIPO_NO_ADMITIDO` |
| Paciente + dos progenitores con `diagnosticos` | 200, SVG de unos 3,9 KB, `advertencias: []` |
| Solo el paciente | 200 (no hacen falta familiares para generar el gráfico) |
| `opciones.reglaSospecha` en la raíz del cuerpo (`{"personas": […], "opciones": {…}}`) | Se acepta. Con `un_cardinal_o_dos_secundarios` y personas con `sintomas`: **502 `EVALUADOR_NO_DISPONIBLE`** |

**Formato de error**

`{"error": {"codigo": "...", "mensaje": "...", "detalles": [{"ruta": "personas.1.parentesco", "mensaje": "CODIGO: texto"}]}}`.

En los 422, `error.codigo` es `ENTRADA_INVALIDA` y el texto útil para el usuario está en `detalles[].mensaje`.

**Reglas de deducción de vínculos observadas (422 `ENTRADA_INVALIDA`)**

| Parentesco | Requiere en la lista |
|---|---|
| 2 hermano/a | Al menos un progenitor (1) |
| 3 abuelo/a materno/a, 10 medio hermano/a materno/a | Exactamente un progenitor (1) de sexo `mujer` |
| 4 abuelo/a paterno/a, 11 medio hermano/a paterno/a | Exactamente un progenitor (1) de sexo `hombre` |
| 5 tío/a materno/a | Al menos un abuelo/a materno/a (3) |
| 6 tío/a paterno/a | Al menos un abuelo/a paterno/a (4) |
| 7 primo/a materno/a | Un tío/a materno/a (5) |
| 8 primo/a paterno/a | Un tío/a paterno/a (6) |
| 13 suegro/a | La pareja del paciente (12) |
| 14 sobrino/a | Un hermano/a (2) |
| 15 nieto/a | Un hijo/a del paciente (9) |
| 1 progenitor, 9 hijo/a, 12 pareja | Nada (solo el paciente) |

Otras validaciones observadas:
- Más de dos progenitores: `MAS_DE_DOS_PROGENITORES`.
- Ningún paciente: `PACIENTE_REQUERIDO`.
- Dos pacientes: `PACIENTE_REPETIDO`.
- `sexo` fuera de la lista: `VALOR_NO_ADMITIDO`.
- `edad` < 0: `VALOR_FUERA_DE_RANGO`.
- `nombre` vacío: `TEXTO_VACIO`.
- `parentesco` fuera de 0–15: `PARENTESCO_NO_RECONOCIDO`.

Los mensajes nombran a la persona afectada («"Ana Uno" (abuelo/a materno/a) necesita…»).

**Consecuencias para el core**

Se aplican en el plan de la feature y son criterio técnico derivado, no decisiones del PO:
- El 422 del módulo se muestra al Médico tratante con el texto de `detalles`, para que corrija la Información familiar. No es una falla del servicio.
- No se envía `opciones.reglaSospecha`. La validación del core es V01 con su propio catálogo (D-23), y el evaluador del módulo hoy responde 502.
- El SVG contiene nombres de familiares: es un dato de salud. Se guarda sin ruta pública y se descarga solo por un endpoint con control de acceso (como los archivos de la fase 11).
