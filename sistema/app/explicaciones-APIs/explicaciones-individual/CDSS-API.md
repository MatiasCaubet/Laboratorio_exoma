# Módulo 4: CDSS
*Sistema de soporte a la decisión clínica · genExoma*

---

## Objetivo del módulo

Dada la lista de síntomas de un paciente, sugiere qué patología lisosomal puede tener.

- Es una sugerencia, no un diagnóstico confirmado.
- Los síntomas entran como códigos SNOMED (ej.: `247398009` = Dolor neuropático).
- Si ningún síntoma es cardinal, responde «no compatible con patologías lisosomales».
- Catálogo fijo: Fabry, Pompe, Gaucher, ASMD y MPS I.

---

## Acceso: dirección y clave

- La dirección base es `https://genexoma.onrender.com`. Guardarla en el código y sumarle el endpoint: `https://genexoma.onrender.com/api/v1/diagnostico`
- Cada grupo tiene su clave y la manda en el header de cada pedido. Sin clave → 401.
- `GET /health` no pide clave: dice si el servicio y la base funcionan.

Dato de entrada (header):

```
X-API-Key: <clave del grupo>
```

Datos de salida de `GET /health`:

```json
{ "status": "ok", "db": "ok" }
```

---

## Endpoints

| Método | Endpoint |
| --- | --- |
| GET | `/health` |
| GET | `/api/v1/patologias` |
| GET | `/api/v1/estrategias` |
| POST | `/api/v1/diagnostico` |
| GET | `/api/v1/configuracion` |
| PUT | `/api/v1/configuracion/estrategia` |

---

## Ver el catálogo de patologías: GET /api/v1/patologias

**Entrada:** solo tu clave, en el header `X-API-Key: <clave>`.

**Salida:** las 5 patologías, cada una con sus síntomas y cuáles son cardinales.

```json
{ "codigo": "FABRY",
  "nombre": "Enfermedad de Fabry",
  "sintomas": [ … ] }
```

---

## Ver las estrategias: GET /api/v1/estrategias

**Entrada:** solo tu clave, en el header.

**Salida:**

- `MAYOR_CANTIDAD_SINTOMAS`: gana la de más síntomas en común.
- `MAYOR_CANTIDAD_CARDINALES`: gana la de más cardinales en común.
- `MENOR_DIFERENCIA`: gana a la que le faltan menos síntomas.

---

## Pedir una sugerencia: POST /api/v1/diagnostico

**Entrada:** tu clave y los síntomas del paciente (códigos SNOMED).

```json
{ "sintomas": [
    "247398009",
    "29738008" ] }
```

**Salida:** la patología sugerida (varias si empatan) y las 3 que más coinciden.

```json
{ "compatible": true,
  "estrategia": "…",
  "patologias": [ … ],
  "ranking": [ … ],
  "mensaje": null }
```

---

## Ver y cambiar la estrategia

**Ver:** `GET /api/v1/configuracion`. Entrada: tu clave. Salida: tu grupo y su estrategia.

```json
{ "cliente": "Grupo 3",
  "estrategia": "…" }
```

**Cambiar:** `PUT /api/v1/configuracion/estrategia`. Entrada: tu clave y la nueva estrategia. Salida: tu grupo con la nueva.

```json
{ "estrategia": "MENOR_DIFERENCIA" }
```

---

## Misma consulta, distinta estrategia

Paciente con dolor neuropático y esplenomegalia:

| Estrategia del grupo | El CDSS sugiere |
| --- | --- |
| `MAYOR_CANTIDAD_SINTOMAS` | Fabry y Gaucher (empatan) |
| `MAYOR_CANTIDAD_CARDINALES` | Fabry y Gaucher (empatan) |
| `MENOR_DIFERENCIA` | Gaucher |

El cambio de estrategia afecta solo a tu grupo.

---

## Códigos de respuesta

Si hay error: `detail` (mensaje para mostrar) y `código` (no cambia aunque cambie el texto).

| Código HTTP | código | Cuándo |
| --- | --- | --- |
| 401 | `API_KEY_INVALIDA` | Sin clave o clave inválida |
| 404 | `RUTA_INEXISTENTE` | La URL no existe |
| 405 | `METODO_NO_PERMITIDO` | Método equivocado |
| 422 | `DATOS_INVALIDOS` | Datos mal enviados (dice qué campo y por qué) |
| 500 | `ERROR_INTERNO` | Error inesperado del servidor |
| 503 | `SERVICIO_NO_DISPONIBLE` | `/health` sin conexión a la base |

---

## Claves de cada grupo

| Grupo | API key (header `X-API-Key`) |
| --- | --- |
| Grupo 1 | Pj_wcj-77uN5IeDvFbMNjvsyxNVT6y1smZKrFJdizQI |
| Grupo 3 | mCHCqJhA0bezo9DZWyS0T7VRSC25dwMKPS-obKD-i4c |
| Grupo 4 | gYRDxslCoTwNL6tsnozKebtEaS7tFJyelsX6HzfIOtg |
| Grupo 5 | _Zyko_Uajl4-PWFLplUfYvApTjR0OUG0lbu413zOAYA |
| Grupo 6 | KC9iJ-deOj0hjeBd1zxTU_4Ozm1SaZIbgxlmiJy4QDg |
| Grupo 7 | dBbhwUQ66CLq6YqIbxNkKE6NcKBHcBmhrxIXqS9OtJ0 |
| Grupo 8 | 1TtNXo-eI4TSPbbf0wZzAPlyysHw9zSwsdToEw847cM |
| Grupo 9 | JfjvtBNseFEIHV-FjdXU5HZ0cvQ0LrXknW3e_l0sI9A |
| Grupo 10 | USVoyBjpVWNJjw1-eTyPb0ZVfUybL4MfzT3r6Zb0M6A |
