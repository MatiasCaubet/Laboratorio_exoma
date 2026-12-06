# API FedEx: retiros programados y seguimiento
*Integración de sistemas · REST / JSON · Supabase · Postman*

**Grupo 3:** Gabriel Enrique Guas Córdova, Sofia Spazzarini, Nicolas Montanari, Nicolas Quiñones

---

## 01 · Contexto: ¿qué resuelve esta API?

El cliente indica dónde y cuándo debe retirarse el paquete.

1. **Programar un retiro:** el cliente especifica el lugar y la fecha del retiro del paquete.
2. **Consultar el estado:** consultar por UUID si un retiro continúa programado o ya alcanzó su fecha.
3. **Listar los retiros:** consultar el historial del cliente autenticado, con paginación.

La API registra las solicitudes y permite consultar su estado.

---

## 02 · Flujo del retiro

1. **Datos del retiro:** el cliente indica el lugar y la fecha en la que debe realizarse el retiro.
2. **Registro de la solicitud:** la API registra la solicitud y devuelve un identificador único.
3. **Consulta de estado:** el cliente puede consultar el estado del retiro, que puede ser `PROGRAMADO` o `RETIRADO`.

El cliente conserva el UUID y consulta `GET /retiros/{uuid}`. La API recibe únicamente lugar y fecha; no requiere el contenido ni los datos del paquete.

---

## 03 · Arquitectura: una integración HTTP sencilla

El backend del cliente consume una Edge Function desplegada en Supabase.

- **Solicita:** sistema cliente (backend cliente / Postman)
- **Valida y procesa:** API FedEx (Edge Function · Deno / TypeScript)
- **Almacena:** PostgreSQL (Supabase · persistencia)

Autenticación: Basic Auth + bcrypt. Validaciones: JSON · fecha · lugar · UUID. Tablas: `clientes_api` · `retiros`.

---

## 04 · Contrato REST: los 3 endpoints

| Método | Ruta | Descripción | Autenticación |
| --- | --- | --- | --- |
| POST | `/retiros` | Programar un retiro nuevo | Sí · Basic Auth |
| GET | `/retiros` | Listar retiros del cliente | Sí · Basic Auth |
| GET | `/retiros/{uuid}` | Consultar estado por ID | No · seguimiento |

**BASE:** `https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex`

`GET /retiros`: `pagina` 1–100000 (por defecto 1) · `limite` 1–50 (por defecto 10).

---

## 05 · Reglas de datos: fechas simples para los consumidores

La API toma el horario argentino como contrato de entrada y salida.

Solicitud POST (JSON de entrada, **sin sufijo horario**):

```json
{
  "lugar": "La Plata, Buenos Aires",
  "fecha_programada": "2026-11-10T15:00:00"
}
```

Normalización: la API interpreta UTC−3. 15:00 Argentina = 18:00 UTC en base. Respuesta: `2026-11-10T15:00:00-03:00`.

El backend valida que la fecha exista, esté en el futuro y respete el formato `YYYY-MM-DDTHH:mm:ss`.

---

## 06 · Postman · caso real: POST /retiros, alta exitosa

*(Captura de Postman en la diapositiva original.)*

- `201 Created`: retiro registrado correctamente.
- JSON de entrada con lugar y fecha.
- Respuesta con UUID y URL de seguimiento.
- Fecha devuelta con UTC−3.

## 07 · Postman · seguimiento: GET /retiros/{uuid}

*(Captura de Postman en la diapositiva original.)*

Un único identificador permite consultar el retiro, sin listar datos de otros clientes.

- `200 OK`: la URL incorpora el UUID generado.
- La respuesta expone `id`, `estado` y fecha.
- En la captura: `RETIRADO` por fecha. `RETIRADO` significa que se alcanzó la fecha.
- Seguimiento público por UUID.

## 08 · Postman · historial: GET /retiros

*(Captura de Postman en la diapositiva original.)*

Cada cliente autenticado obtiene solamente sus propios retiros.

- `200 OK`: la respuesta incluye `pagina` y `limite`.
- `total`: 11 retiros. `total_paginas`: 2 con límite 10.
- Filtro por cliente autenticado.

## 09 · Postman · validación: 400 Bad Request (fecha pasada)

*(Captura de Postman en la diapositiva original.)*

La API rechaza datos inválidos antes de intentar registrar un retiro.

- La fecha enviada ya había pasado.
- La API valida el horario y su formato.
- El error explica qué corregir.
- No se crea ningún retiro.

## 10 · Postman · seguridad: 401 Unauthorized

*(Captura de Postman en la diapositiva original.)*

La API exige Basic Auth para crear retiros y listar los del cliente autenticado.

- El servidor verifica usuario y contraseña.
- La contraseña se contrasta con un hash bcrypt.
- Sin credenciales válidas, no hay acceso.
- Usar siempre HTTPS.

---

## 11 · Errores HTTP: respuestas de error implementadas

Los errores se devuelven como JSON: `{ "error": "Descripción del problema" }`.

| HTTP | Significado | Cuándo ocurre |
| --- | --- | --- |
| 400 | Bad Request | Datos inválidos: JSON, lugar, fecha, UUID o paginación. |
| 401 | Unauthorized | Credenciales Basic Auth ausentes, incorrectas o usuario inactivo. |
| 404 | Not Found | Retiro inexistente o ruta no implementada. |
| 405 | Method Not Allowed | Método incorrecto. El servidor informa los permitidos. |
| 500 | Internal Server Error | Error interno, acceso a BD o fallo inesperado. |

---

## 12 · Detalle de errores: qué valida cada endpoint

**POST /retiros · 400: validaciones de entrada**

- JSON válido y objeto con campos requeridos.
- `lugar`: texto obligatorio, no vacío y hasta 500 caracteres.
- `fecha_programada`: texto `YYYY-MM-DDTHH:mm:ss`.
- No se acepta sufijo de zona horaria (`Z`, `-03:00`, etc.).
- Debe ser una fecha real y posterior al momento actual.

**GET: consultas y rutas**

- `GET /retiros`: `pagina` entre 1 y 100000.
- `GET /retiros`: `limite` entre 1 y 50.
- `GET /retiros/{uuid}`: UUID con formato válido.
- 404: UUID correcto pero no registrado.
- 405: método HTTP no permitido.

500: consultar o guardar en PostgreSQL falla, o se produce un error inesperado.

---

## 13 · Lógica de negocio: dos estados, sin tareas programadas

El estado se calcula en el momento de cada consulta.

- **Antes de la fecha:** `PROGRAMADO`
- **Al llegar a la fecha:** `RETIRADO`

```javascript
Date.now() >= new Date(fechaProgramada).getTime()
  ? "RETIRADO" : "PROGRAMADO"
```

No hay confirmación manual, cron jobs ni cambio persistido de estado.

---

## 14 · Integración desde Node.js

Variables de entorno: `FEDEX_URL`, `FEDEX_USER`, `FEDEX_PASS`.

```javascript
// Node.js 18+ · fetch
const base = process.env.FEDEX_URL;
const user = process.env.FEDEX_USER;
const pass = process.env.FEDEX_PASS;
const auth = Buffer.from(`${user}:${pass}`).toString("base64");

const r = await fetch(`${base}/retiros`, {
  method: "POST",
  headers: { "Content-Type": "application/json",
             Authorization: `Basic ${auth}` },
  body: JSON.stringify({
    lugar: "La Plata, Buenos Aires",
    fecha_programada: "2026-12-15T15:00:00"
  })
});
const data = await r.json();
if (!r.ok) throw Error(data.error ?? `HTTP ${r.status}`);
console.log(data.retiro.id);
```

Respuesta 201: UUID del retiro y URL de seguimiento.

---

## 15 · Integración desde Python

Preparación: `pip install requests`

```python
import os
import requests

base = os.environ["FEDEX_URL"]
auth = (os.environ["FEDEX_USER"],
        os.environ["FEDEX_PASS"])
r = requests.get(
    f"{base}/retiros",
    auth=auth,
    params={"pagina": 1, "limite": 10},
    timeout=15,
)
r.raise_for_status()
for retiro in r.json()["retiros"]:
    print(retiro["id"], retiro["estado"])
```

`GET /retiros` con Basic Auth solo recupera los retiros del cliente autenticado. Para seguimiento por UUID no se necesita Basic Auth.

---

## 16 · Guía rápida: cómo empezar a usar la API

**URL base:** `https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex`

1. **Autenticación:** Basic Auth, con usuario y contraseña asignados a tu grupo.
2. **Endpoints:**
   - `POST /retiros`: crear un retiro · Basic Auth
   - `GET /retiros`: listar retiros propios · Basic Auth
   - `GET /retiros/{uuid}`: consultar estado · público por UUID

`POST /retiros` · Body JSON:

```json
{
  "lugar": "La Plata, Buenos Aires",
  "fecha_programada": "2026-12-15T15:00:00"
}
```

Fecha futura · horario argentino · sin sufijo de zona. Listado: `pagina=1` y `limite=10` por defecto (máx. 50).

Si el POST devuelve 201, guardá el UUID recibido para consultar el seguimiento.

---

## 17 · Preguntas

¿Dudas? Consultas sobre los endpoints, la autenticación o el seguimiento de retiros.

## 18 · Cierre

Muchas gracias. API FedEx · Retiros programados y seguimiento. Grupo 3.

---

## 19 · Accesos de grupos: credenciales

Usuarios habilitados para consumir la API · Grupo 00 reservado para pruebas.

| Grupo | Usuario | Contraseña |
| --- | --- | --- |
| Grupo 00 | grupo00 | 7c5e7111e7d4ec5ea8451aba099105bcc200 |
| Grupo 01 | grupo01 | ca0beef3f61d89528a1671d9400403fae71e |
| Grupo 02 | grupo02 | 3dd3365b084bda8349f1bcc928be8550ccf3 |
| Grupo 03 | grupo03 | 2e401d3ac2cd9e1e513c206721b12db0cbce |
| Grupo 04 | grupo04 | 861822f06cb11206b38a55962f27f8ac507d |
| Grupo 05 | grupo05 | e5fbfa1489868380e283ea822389d26e0951 |
| Grupo 06 | grupo06 | f9afe8e887e3ef84477345c7eaf47518c4d2 |
| Grupo 07 | grupo07 | 03b51e2338622d98449e4bdca4d27d478bf6 |
| Grupo 08 | grupo08 | 557b731e86e978e953e5e0981e1c234282bf |
| Grupo 09 | grupo09 | d8587486051da3302d394af4b0d3b9b0360a |
| Grupo 10 | grupo10 | 3ee93c5477c960e27ec38ca1f2aee47321fa |
