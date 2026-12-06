# Configuración Mercado Pago + ARCA (Feature 5 Extensión)

Documentación técnica para levantar la rama `feat/mercadopago-arca` que integra facturación electrónica ARCA (Factura C) con pagos de Mercado Pago y visualiza el comprobante en el historial del paciente.

---

## 1. Levantar la rama

### Backend (Django + Django Ninja)

```bash
cd sistema/app
poetry install
cp .env.example .env   # completar variables locales
poetry run python manage.py migrate   # solo base local
poetry run python manage.py runserver
```

### Frontend (React + Vite)

```bash
cd sistema/frontend
npm install
npm run dev   # puerto 5173
```

### Verificación

```bash
# Backend
poetry run python manage.py test gestion_economica --settings=config.test_settings

# Frontend
npm run typecheck && npm run build
```

---

## 2. Variables de entorno (`.env`)

El archivo `.env.example` ya contiene los placeholders. Copiar a `.env` y completar:

### Mercado Pago

| Variable | Descripción | Valor por defecto |
|---|---|---|
| `MERCADOPAGO_ACCESS_TOKEN` | Token de acceso de Mercado Pago | (vacío) |
| `MERCADOPAGO_PUBLIC_KEY` | Clave pública de Mercado Pago | (vacío) |
| `MERCADOPAGO_WEBHOOK_SECRET` | Secreto para validar webhooks | (vacío) |
| `MERCADOPAGO_SANDBOX` | `true` = sandbox, `false` = producción | `false` |
| `MERCADOPAGO_CUOTAS_MAX` | Máximo de cuotas permitidas | `12` |
| `MERCADOPAGO_USD_ARS_RATE` | Cotización USD → ARS para cálculo de importe ARS | `1000` |

### ARCA (AFIP / Facturación electrónica)

| Variable | Descripción | Valor por defecto |
|---|---|---|
| `ARCA_MODO` | `stub` o `homologacion`. En `stub` se usa facturación simulada sin certificados. | `stub` |
| `ARCA_CUIT` | CUIT del emisor (11 dígitos). Formateado como `XX-XXXXXXXX-X` en el comprobante. Fallback `"20-12345678-9"` si está vacío en modo `stub`. | (vacío) |
| `ARCA_CERT` | Ruta al certificado `.crt` de AFIP (requerido solo en `homologacion`) | (vacío) |
| `ARCA_KEY` | Ruta a la clave privada `.key` de AFIP (requerido solo en `homologacion`) | (vacío) |
| `ARCA_PUNTO_VENTA` | Punto de venta para comprobantes | `1` |
| `ARCA_CBTE_TIPO` | Tipo de comprobante (11 = Factura C) | `11` |
| `ARCA_HOMOLOGACION_URL` | URL del servicio WSFEv1 de homologación | `https://wswhomo.afip.gov.ar/wsfev1/service.asmx` |

> **Nota:** Con `ARCA_MODO=stub` (valor por defecto) funciona **sin certificados** `.crt`/`.key`. Se genera un CAE simulado de 14 dígitos y número correlativo. Solo en modo `homologacion` se requieren certificados reales y se conecta al servicio WSAA + WSFEv1 de AFIP.

### Prueba de Mercado Pago Sandbox en local

Para probar el checkout de MP Sandbox en entorno local:

1. Setear `MERCADOPAGO_SANDBOX=true` en `.env`.
2. Solicitar internamente al equipo el `MERCADOPAGO_ACCESS_TOKEN` de prueba (`TEST-...`) para credenciales de Sandbox.
3. Configurar `MERCADOPAGO_WEBHOOK_URL` con una URL pública (ej. vía `ngrok`) que apunte a `/api/gestion-economica/pagos/mercadopago/webhook`.
4. Usar tarjetas de prueba MP (aprobado: `5031 7557 3453 0604`, rechazado: `5031 7557 3453 0612`).

> `ARCA_CUIT`, `ARCA_CERT` y `ARCA_KEY` pueden quedar vacíos usando `ARCA_MODO=stub` — no son necesarios para probar MP Sandbox.

---

## 3. Librerías usadas

### Mercado Pago

El backend **no usa un SDK oficial de Mercado Pago**. La integración se implementa con llamadas HTTP directas mediante `httpx` (ya dependencia del proyecto) en `gestion_economica/services_mercadopago.py`:

- `crear_preferencia_mp()` — crea preferencia de pago (checkout redirect)
- `procesar_webhook_mp()` — procesa notificaciones de webhook
- `confirmar_retorno_mp()` — confirma retorno de pago desde el frontend
- `obtener_cliente_mp()` — selecciona cliente HTTP o stub según `MERCADOPAGO_SANDBOX`

### ARCA

El backend usa `cryptography` (PKCS#7 CMS firmado para WSAA LoginCms) y `httpx` (llamadas SOAP a WSFEv1) en `gestion_economica/services_facturacion.py`:

- `emitir_comprobante_pago()` — emisión idempotente con bloqueo `select_for_update()`
- `StubFacturacionARCA` — facturación simulada (modo `stub`)
- `HttpFacturacionARCA` — cliente real WSAA + WSFEv1 (modo `homologacion`)
- Lógica de `DocTipo`: `80` = CUIT (11 dígitos), `96` = DNI (8 dígitos), `99` = Consumidor Final

### Frontend

- `qrcode` + `@types/qrcode` — generación de Data URL del código QR fiscal (RG 4892) para el comprobante ARCA. Instalado en `sistema/frontend/package.json`.
- No hay SDK de Mercado Pago en el frontend; se usa `fetch` nativo contra los endpoints `/api/gestion-economica/pagos/mercadopago/*`.

---

## 4. Endpoints principales

| Endpoint | Método | Rol | Descripción |
|---|---|---|---|
| `/api/gestion-economica/pagos/particular` | POST | PACIENTE / ADMINISTRATIVO | Registra pago particular (dispara emisión ARCA automática) |
| `/api/gestion-economica/pagos/mercadopago/preferencia` | POST | PACIENTE / ADMINISTRATIVO | Crea preferencia de pago MP |
| `/api/gestion-economica/pagos/mercadopago/confirmar-retorno` | POST | PACIENTE / ADMINISTRATIVO | Confirma retorno de pago MP (dispara emisión ARCA) |
| `/api/gestion-economica/pagos/mercadopago/webhook` | POST | webhook | Procesa webhook de MP (dispara emisión ARCA) |
| `/api/gestion-economica/pagos/{id_pago}/comprobante-arca` | GET | PACIENTE dueño / ADMINISTRATIVO | Obtiene comprobante ARCA de un pago |
| `/api/gestion-economica/pagos/{id_pago}/comprobante-arca/reintentar` | POST | ADMINISTRATIVO | Reintenta emisión de comprobante ARCA |

---

## 5. Management command

```bash
poetry run python manage.py reintentar_facturacion_arca
```

Reintenta emisión de todos los `ComprobanteARCA` en estado `pendiente_reintento`.

---

## 6. Feature 6 — Pago con tarjeta simulada en cuotas y Factura C ARCA

### Alcance

**Backend (`gestion_economica`):**
- `POST /api/gestion-economica/pagos/` acepta `cuotas_totales` (`1`, `3`, `6` o `12`) en el payload (`PagoIn`), con validación Pydantic que devuelve `422` para cualquier otro valor (P-40).
- `Pago.cuotas_totales` se persiste en la creación del pago; el cálculo `monto_por_cuota = importe / cuotas_totales` se expone en `PagoOut` y se muestra en el historial como `X cuotas · USD Y/cuota`, consistente con el formato de Mercado Pago.
- Emisión automática de `ComprobanteARCA` (Factura C) tras cada pago, sin revertir el cobro si falla la facturación (estado `pendiente_reintento`, reintento manual por Administrativo).
- `origen="particular_tarjeta"` distingue este flujo del pago simulado simple (`particular_simulado`) y de Mercado Pago (`mercadopago`) (P-38).

**Frontend (`Presupuesto.tsx`):**
- Botón `"Pagar con tarjeta"` reemplaza a `"Pagar (simulado)"` (P-41).
- Modal con campos de tarjeta (número, titular, vencimiento MM/AA, CVV) y botón `"Autocompletar tarjeta de prueba"`.
- Validación **solo en cliente**: Luhn para número, titular no vacío, vencimiento futuro, CVV 3-4 dígitos. **Nunca se envían ni guardan datos de tarjeta al backend.**
- Selector de cuotas `1`, `3`, `6`, `12` con preview en USD y ARS (cotización de referencia `MERCADOPAGO_USD_ARS_RATE` = 1000 por defecto, P-39).
- Al confirmar, se captura el `id_pago` del pago creado y se muestra un banner con botón `"Ver Factura C (ARCA)"` que abre directamente el modal del comprobante recién emitido.
- Auto-refresco del historial de pagos tras confirmar (sin F5).
- Estilos del modal en archivo CSS separado (`Presupuesto.module.css`), sin inline styles en los componentes nuevos.

### Prueba manual

1. Levantar backend y frontend (`poetry run python manage.py runserver` + `npm run dev`).
2. Como Paciente, ir a Presupuesto de un estudio en estado "Por pagar".
3. Clic en "Pagar con tarjeta" → se abre el modal.
4. Clic en "Autocompletar tarjeta de prueba" → se llenan los campos con datos de prueba.
5. Seleccionar cuotas (ej. 3) → se ve preview USD por cuota y total en ARS.
6. Clic en "Confirmar pago con tarjeta" → se crea el pago, se emite ComprobanteARCA (stub), se muestra banner con "Ver Factura C (ARCA)".
7. Clic en "Ver Factura C (ARCA)" → se abre el modal del comprobante del pago recién creado.
8. El historial de pagos se actualiza automáticamente mostrando la columna "Cuotas" con el formato `3 cuotas · USD 166.67/cuota`.
