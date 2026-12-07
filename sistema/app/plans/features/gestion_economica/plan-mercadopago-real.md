# Plan — Corrección de la integración con Mercado Pago

**Fase:** 08 (gestión económica). La fase es de otro integrante; el cambio lo pidió el usuario.

**Objetivo:** pedido del usuario del 2026-11-25: revisar la integración con Mercado Pago, porque «si quiero ir a pagar algo aparece bloqueado desde front». El usuario entregó las credenciales de Mercado Pago (access token, public key y secreto del webhook). Se cargaron en el `.env` con un script, sin mostrarlas.

**Diagnóstico (reproducido por API el 2026-11-25):**
1. **Pantalla bloqueada:** en `paciente/Presupuesto.tsx`, cualquier error del hook reemplazaba la página entera por un Alert. Se perdían los botones y el selector de estudio.
2. **Checkout que no llevaba a ningún lado:** con `MERCADOPAGO_SANDBOX=true` por defecto, siempre se usaba el stub, aunque hubiera token. El stub mandaba a una URL inventada de Mercado Pago, sin página real. La URL base de la API (`api.sandbox.mercadopago.com`) no existe.
3. **Sin validaciones en la preferencia:** un Paciente podía crear la preferencia de un Estudio ajeno, o de uno sin Presupuesto (cobraba USD 500 por defecto). Un Estudio inexistente daba 500.
4. **Retorno sin control:** la confirmación del retorno no validaba la pertenencia del Estudio. Con varias preferencias para el mismo Estudio, `get()` fallaba y respondía «preferencia_no_encontrada».
5. **Firma del webhook mal calculada:** el HMAC se calculaba sobre el body crudo. Mercado Pago lo calcula sobre el manifiesto `id:<data.id>;request-id:<x-request-id>;ts:<ts>;`.
6. Los errores al crear la preferencia no se mostraban: solo iban a `console.error`.

**Reglas aplicadas:** V04 y ESC-12, las mismas que en el pago particular simulado:
- Estudio del Paciente autenticado, en Por pagar (o Creado), con Presupuesto emitido.
- Pago único (AGENTS §7): no se acepta un pago nuevo si ya hay uno.
- Un Estudio ajeno da 404, para no revelar que existe.

**Análisis:** las reglas salen de V04, ESC-12, AGENTS §7 (pago único) y DECISIONES (P-38, P-39 y P-41), que ya estaban citadas en la fase 08. No se consultó a `analista-requerimientos` porque el cambio no agrega reglas: aplica a Mercado Pago las del pago particular.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `react-feature-ui`.

## Checklist
- [x] `services_mercadopago.py`:
  - modo real si hay `MERCADOPAGO_ACCESS_TOKEN`, con la URL base `https://api.mercadopago.com`; sin token, stub;
  - el stub simula el checkout y vuelve a la URL de éxito de la app con un `payment_id` simulado;
  - `_estudio_pagable_del_paciente` valida antes de crear la preferencia;
  - `sandbox_init_point` si el token es `TEST-…`;
  - `simulado` en la respuesta;
  - el retorno valida la pertenencia, busca la preferencia más reciente del Estudio y verifica que el `external_reference` del pago corresponda al Estudio;
  - la firma del webhook se valida con el manifiesto oficial (`x-request-id`, `data.id`).
- [x] `config/test_settings.py`: vacía las credenciales de Mercado Pago, para que los tests no llamen a la API real.
- [x] `Presupuesto.tsx`: el error se muestra arriba, con «Cerrar», sin reemplazar la pantalla; se limpia al cambiar de Estudio.
- [x] Tests (`tests_mercadopago.py`):
  - Estudio ajeno o inexistente, sin Presupuesto y ya pagado;
  - retorno de un Estudio ajeno;
  - checkout simulado de punta a punta;
  - firma con el manifiesto;
  - el test anterior se actualizó al checkout simulado.
- [x] Verificación contra la API real: preferencia creada (`simulado: False`, `preference_id` de Mercado Pago, `init_point` de www.mercadopago.com.ar); Estudio ajeno, sin Presupuesto e inexistente dan 404.
- [x] Iteración 2 (hallazgos de `revisor-backend`, 2026-11-25):
  - `_aprobar_pago_mp` es común al retorno y al webhook. Bloquea el Estudio y exige que esté en Por pagar o Creado.
  - Pago único: si ya hay un Pago de otro origen, no se crea otro y la preferencia queda rechazada, con un log para devolver el cobro a mano.
  - Si el Pago de MP ya existe, la respuesta es idempotente y actualiza las cuotas.
  - El retorno resuelve siempre el Estudio y exige la pertenencia (404).
  - El webhook toma el `external_reference` solo de la API de MP. Con secreto configurado, una firma inválida rechaza el evento siempre (se quitó `is_dev`).
  - El puente público `/retorno` solo redirige; ya no confirma pagos.
  - Las cuotas máximas de la preferencia salen de `MP_CUOTAS_MAX`.
  - El fallo del canje del cupón queda en el log. Difiere del pago simulado porque el dinero ya se cobró.
  - 6 tests nuevos. Suite: «Ran 364 tests … OK (skipped=13)».
- [x] Iteración 3 (hallazgos de `revisor-calidad`, 2026-11-25):
  - `MPPreference.external_reference` único por preferencia (migración `0007`, aplicada solo en la SQLite local); el retorno y el webhook registran la preferencia que identifica el pago en MP.
  - Se verifica `transaction_amount` contra `importe_neto_ars` (`monto_no_coincide`).
  - `Presupuesto.tsx`:
    - «Verificando el pago con Mercado Pago…» mientras se confirma; «Pago confirmado. Ya podés reservar el turno de extracción.» solo si el backend lo confirma;
    - un mensaje por cada rechazo (`no_aprobado`, `estudio_ya_pagado`, `monto_no_coincide`…) o «No se pudo verificar…» si se agotan los reintentos;
    - se quitó la mención a una autorización.
  - El webhook registra en el log los errores inesperados.
  - CT en `app/AGENTS.md`.
  - 3 tests nuevos. Suite: «Ran 367 tests … OK (skipped=13)».
- **Para el equipo:** aplicar la migración `gestion_economica.0007` en la base compartida cuando corresponda; el agente no ejecuta `migrate` contra ella.
- [ ] Pago de punta a punta con un comprador de prueba y una tarjeta de prueba de Mercado Pago. Lo hace el usuario: el agente no ejecuta pagos.
- [x] `revisor-backend` APROBADO (iteración 2) y `revisor-calidad` APROBADO (iteración 2).

## Notas
- Las `back_urls` apuntan a `localhost`, así que Mercado Pago no vuelve solo (`auto_return` exige https público). Después de pagar hay que tocar «Volver al sitio». Al volver, la app confirma el pago consultando la API de Mercado Pago. El webhook necesita una URL https pública (`MERCADOPAGO_WEBHOOK_URL`, por ejemplo con un túnel).
- La conversión USD→ARS usa `MERCADOPAGO_USD_ARS_RATE` (por defecto 1000). Es la P-39, que sigue abierta.
- **D-32 (bloqueo pagos):** validar solo al crear la preferencia MP (`_estudio_pagable_del_paciente` antes de crear la preferencia). Si hay solicitud de obra social pendiente o reclamo en curso, bloquear con mensaje claro. El webhook **no** valida D-32 porque el pago ya fue cobrado.
- **D-36 (cálculo importe):** aplicar al crear la preferencia MP: primero % de cobertura de obra social sobre el importe, luego cupón sobre el resto. El webhook usa el importe ya calculado en la preferencia, no reaplica D-36.
- **D-35 (exclusividad Pago/Autorizada):** al crear la preferencia, verificar que no exista `Autorizada` para el estudio. Si existe, bloquear con 409.
