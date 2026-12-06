# API de Obras Sociales
*Grupo 9: Castro Carlo, Conde Nicolás, Gatica Catalina, Rivas Luca*

---

## URL base y OpenAPI

- **URL base:** `https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api`
- **OpenAPI** con la documentación de la API: `https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api/openapi.json` (insertar la URL en la sección *File* de editor.swagger.io).

`GET /` devuelve:

```json
{
  "servicio": "API del módulo 6 · Obras Sociales",
  "version": "1.0.0",
  "documentacion": "https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api/openapi.json"
}
```

Resumen de la documentación: permite listar obras sociales (con su porcentaje de cobertura), dar de alta la solicitud de autorización de un estudio, consultar su estado y, si fue rechazada, presentar una demanda. La autorización o el rechazo se simulan llamando a la URL que devuelve la solicitud. Estados de una solicitud: `pendiente` → `autorizada` | `rechazada`; una rechazada puede pasar a `demanda_en_curso` (al presentar la demanda) y desde ahí volver a resolverse como `autorizada` o `rechazada`. Errores: `{ "error": { "codigo", "mensaje", "detalle" } }`.

---

## El acceso: la API Key

La API key provista para cada grupo es necesaria para el acceso a la API y debe enviarse en el header `x-api-key`. En caso contrario se obtiene el error 401:

```json
{
  "error": {
    "codigo": "API_KEY_INVALIDA",
    "mensaje": "Falta la API key o no es válida (header x-api-key)",
    "detalle": {}
  }
}
```

### API Keys

| Grupo | API key |
| --- | --- |
| Grupo 01 | osk_Pn6LPMR56wp-iipOcdhoEieLlrCsV_UI |
| Grupo 02 | osk_50Dnj_1G2rYwSKFGIGkzwc4GwgsA9EWZ |
| Grupo 03 | osk_fNCuEURLz3lrk3c4cTziCGhaMEZMRWZZ |
| Grupo 04 | osk_ti_HqZaLcAlG6keepRaBtkvTDtbkd2Nf |
| Grupo 05 | osk_fPERIKHBT-rUAkMmfXWz2hzCvjDUxVdc |
| Grupo 06 | osk_aikS4fsci0UXkB7RUAgR-mhvEJU1zAA8 |
| Grupo 07 | osk_gDw5u5Tm60AmMIyoz_Z1L6dxiHy4PpAi |
| Grupo 08 | osk_gXOy_3o4d4KzcPI5Cmffwi7kqmnZkFDh |
| Grupo 09 | osk_01Co96COen2D1LIqjiwvJ18BG-WocwSp |
| Grupo 10 | osk_JvmH1tJIBzY_4oeiS55yVcDt-1_qAVeQ |

---

## Listado de obras sociales

`GET <base_url>/obras-sociales?por_pagina=3`

Se indica en la URL la cantidad de resultados por página. Respuesta `200 OK`:

```json
{
  "datos": [
    { "id": "48ecf090-fa25-4eb3-969b-be3138ad9d9a",
      "rnos_codigo": "DEMO-006", "nombre": "Accord Salud",
      "sigla": null, "porcentaje_cobertura": 50 },
    { "id": "680245de-7915-4f6e-8af6-3fac3bb11abd",
      "rnos_codigo": "DEMO-010", "nombre": "Federada Salud",
      "sigla": null, "porcentaje_cobertura": 40 },
    { "id": "d0447b10-75b9-4a0c-96e5-203817bd0afd",
      "rnos_codigo": "DEMO-003", "nombre": "Galeno",
      "sigla": null, "porcentaje_cobertura": 70 }
  ],
  "pagina": 1,
  "por_pagina": 3,
  "total": 20,
  "total_paginas": 7
}
```

### Error en el listado

Si se envía un parámetro inválido (por ejemplo `por_pagina=abc`) se obtiene `400 Bad Request`:

```json
{
  "error": {
    "codigo": "VALIDACION",
    "mensaje": "Los datos enviados no son válidos",
    "detalle": {
      "campos": [
        { "campo": "por_pagina", "problema": "debe ser un entero entre 1 y 100" }
      ]
    }
  }
}
```

---

## Búsqueda de una obra social

Se busca por nombre, sigla o código RNOS (código del Registro Nacional de Obras Sociales). El dato se envía como parámetro en la URL. Por ejemplo "osde":

`GET <base_url>/obras-sociales?buscar=osde`

```json
{
  "datos": [
    { "id": "e49f6b78-b4f7-4cbe-b82a-403e86f53daa",
      "rnos_codigo": "DEMO-001", "nombre": "OSDE",
      "sigla": "OSDE", "porcentaje_cobertura": 80 }
  ],
  "pagina": 1,
  "por_pagina": 20,
  "total": 1,
  "total_paginas": 1
}
```

---

## Crear una solicitud de cobertura

`POST {{base_url}}/solicitudes`

Body (JSON): id de obra social, nombre del paciente, fecha (formato Año-Mes-Día) y referencia al estudio.

```json
{
  "obra_social_id": "{{obra_social_id}}",
  "paciente_nombre": "Ana Pérez",
  "fecha": "2026-11-02",
  "referencia_externa": "estudio-123"
}
```

Respuesta `201 Created`: la solicitud en estado `pendiente` y las dos URL para simular la autorización o el rechazo.

```json
{
  "id": "18f5c467-8a64-4acb-b621-3bec228c8d7f",
  "estado": "pendiente",
  "obra_social": {
    "id": "680245de-7915-4f6e-8af6-3fac3bb11abd",
    "rnos_codigo": "DEMO-010",
    "nombre": "Federada Salud"
  },
  "paciente_nombre": "Ana Pérez",
  "fecha": "2026-11-02",
  "referencia_externa": "estudio-123",
  "porcentaje_cobertura": null,
  "motivo_rechazo": null,
  "resuelta_at": null,
  "creada_at": "2026-11-03T15:04:17.074Z",
  "demandas_presentados": 0,
  "urls_simulacion": {
    "autorizar": "https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api/simulacion/9294c080-9279-4bf6-89da-a08b7f3f7120/autorizar",
    "rechazar": "https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api/simulacion/9294c080-9279-4bf6-89da-a08b7f3f7120/rechazar"
  }
}
```

> Nota: en la captura original el campo se llama `demandas_presentadas`.

### Error en la creación

Si no se envían todos los parámetros, o la fecha es inválida (formato Año-Mes-Día), se obtiene `400` con el detalle del campo. Ejemplo si falta el nombre del paciente:

```json
{
  "error": {
    "codigo": "VALIDACION",
    "mensaje": "Los datos enviados no son válidos",
    "detalle": {
      "campos": [
        { "campo": "paciente_nombre", "problema": "es obligatorio" }
      ]
    }
  }
}
```

---

## Consultar el estado de una solicitud

`GET {{base_url}}/solicitudes/18f5c467-8a64-4acb-b621-3bec228c8d7f`

Se indica el id de la solicitud en la URL. Respuesta `200 OK` con la misma estructura de la creación (`estado: "pendiente"`, `porcentaje_cobertura: null`, `urls_simulacion`, etc.).

---

## Autorización de la solicitud

`POST {{base_url}}/simulacion/<token>/autorizar`

Al usar la URL para autorizar, la API actualiza el estado a `autorizada` y devuelve de nuevo toda la información (`porcentaje_cobertura: 40`, `resuelta_at` con fecha).

---

## Rechazo de la solicitud

`POST {{base_url}}/simulacion/<token>/rechazar`

Se envía una request a la URL obtenida en la creación, con el motivo en el body:

```json
{
  "motivo": "No hay evidencia suficiente de que el estudio mejore la salud del paciente"
}
```

La API actualiza el estado a `rechazada` y registra el motivo (`motivo_rechazo`). Respuesta `200 OK`.

---

## Carga de una demanda

`POST {{base_url}}/solicitudes/{{solicitud_id}}/demanda`

La demanda debe ser un **PDF de hasta 5 MB**, cargado en un campo llamado `archivo` dentro del `form-data` del body de la request.

Respuesta `201 Created`: la solicitud pasa a `estado: "demanda_en_curso"` y `demandas_presentadas: 1`.

### Error al cargar otra demanda

Si la solicitud tiene una demanda cargada que no se resolvió (sin fecha de resolución), no se puede cargar otra: `409 Conflict`.

```json
{
  "error": {
    "codigo": "ESTADO_INVALIDO",
    "mensaje": "Ya hay una demanda en curso para esta solicitud",
    "detalle": { "estado_actual": "demanda_en_curso" }
  }
}
```

---

## Autorización o rechazo de la demanda de una solicitud

- **Autorizar la demanda** (y la solicitud que la tiene registrada): `POST` a la URL de autorizar recibida al cargar la demanda, con el porcentaje de cobertura en el body.

  ```json
  { "porcentaje": 60 }
  ```

  Respuesta `200 OK`: `estado: "autorizada"`, `porcentaje_cobertura: 60`.

- **Rechazar la demanda**: mismo procedimiento con la URL de rechazo, agregando el `motivo` en el body. Luego se puede cargar otra demanda para intentar autorizar la solicitud de nuevo.

Todas las obras sociales tienen un porcentaje por defecto, pero ante una demanda este puede variar y por eso se envía en el body.

### Error al autorizar

Se genera un error si la request no es a una URL válida o si la solicitud ya está autorizada. Ejemplo (`409 Conflict`):

```json
{
  "error": {
    "codigo": "ESTADO_INVALIDO",
    "mensaje": "La solicitud ya fue autorizada",
    "detalle": { "estado_actual": "autorizada" }
  }
}
```

---

## ¡Gracias por su atención!

Grupo 9: Castro Carlo, Conde Nicolás, Gatica Catalina, Rivas Luca
