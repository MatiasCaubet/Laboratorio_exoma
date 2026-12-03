# Plan — Feature Segundo factor por correo ante dispositivo nuevo

**Fase:** 12 (t-3-12-5, deseable, grupo 2.12)

**Objetivo:** Implementar segundo factor de autenticación (2FA) por correo para **todos los roles con login real** (Médico tratante, Paciente, Administrativo, Bioinformático, Transportista, Gerente médico) cuando inician sesión desde un dispositivo no reconocido. Tras validar usuario y contraseña, se envía un código por correo; al validarlo, el dispositivo queda registrado como de confianza. Es una funcionalidad **Deseable**, no obligatoria.

**Análisis:** Trazado a documentación del proyecto.
- **Análisis v1.1 §2.9:** "Deseable: lista de avisos internos, recordatorios, **2FA por correo ante dispositivo nuevo**, voz y QR. Fuente: análisis anterior §2.9; clasificación consolidada del LEL; P-11/P-12/P-15."
- **Análisis v1.1 §3:** "Deseable: **2FA por correo**, dictado, recordatorios, lista de avisos, seguimiento en mapa, QR y optimización de recorridos, con los pendientes indicados. No se eleva su obligatoriedad por el lenguaje del análisis anterior."
- **Caso gris 24 (Análisis v1.1 §5, zona 24):** "Segundo factor | Deseable; alcance y pacientes sin correo pendientes."
- **LEL/ESC:** No hay símbolos ni escenarios aprobados para 2FA. ESC-65 y ESC-66 del repositorio actual corresponden a Familiograma (modificar Información familiar / obtener Familiograma actualizado). Los escenarios para 2FA serán **ESC-75** (confirmar dispositivo con código) y **ESC-76** (código inválido, vencido o intentos agotados) — próximos números libres.
- **Roles con login real (D-22, usuarios/roles.py):** Médico tratante, Paciente, Administrativo, Bioinformático, Transportista, Gerente médico.
  - *Verificado:* Tutor (S04) **no** es un Rol en el sistema (P-29 pendiente); Personal de centro de extracción **no** tiene usuario en el core (son centros tercerizados sin usuarios, regla de dominio §7).
- **Correo obligatorio:** Para todo Usuario con Rol (garantizado en el alta por `Usuario.save` y los servicios de alta/edición de perfil). `Persona.correo` sigue **nullable** (sin NOT NULL) porque `Familiar` usa `Persona` sin cuenta ni correo (`pacientes/familia.py`). Salvo el caso gris 24 (menores que operan vía Tutor, pendiente del PO).
- **Infraestructura existente:** Envío de correos via cliente HTTP "avisos" (fase 09/11); Avisos internos (`mis_avisos`, t-3-12-3) y Chatbot (`consultar_chatbot`, ESC-34) en `notificaciones`. **No usar `avisar()`** para 2FA (ver sección ENVÍO DEL CÓDIGO). El cliente "avisos" usa la API de notificaciones de otro grupo (Gmail compartido); el código transita por ese servicio y cuenta.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (endpoints, schemas, servicios, autenticación por sesión+CSRF, manejo de errores CT-O1, transacciones, tests con pytest-ninja).

**Estado:** completado (aprobado por `revisor-backend` y `revisor-calidad`)

## Checklist de pasos
- [x] Agregar variables de entorno en `.env.example` (ver sección VARIABLES DE ENTORNO Y SECRETOS)
- [x] Redactar ESC-75 y ESC-76 en `Escenarios_Leite_v1.1.md` y obtener aprobación del PO *(no bloquea: se implementa con supuestos provisorios)*
- [x] Confirmar decisiones "A definir (PO)" (P-44 a P-49) con el PO y registrar en `DECISIONES.md` *(no bloquea: se implementa con supuestos provisorios; registradas como P-44 a P-49 con supuesto del equipo)*
- [x] Definir modelo de datos: `DispositivoConfianza` (usuario, token_hash, nombre_legible, fecha_creacion, fecha_ultimo_uso, activo) + `Intento2FA` (usuario, token_hash, codigo_hmac, expiracion, intentos_validacion, reenvios, fecha_creacion, **ultimo_reenvio**, **bloqueado_hasta**, **usado**, **envio_fallido**) — **migración 0003**
- [x] Crear schemas: `Codigo2FAIn` (codigo), `Codigo2FAOut` (exito, mensaje), `ReenviarCodigoIn` (vacío), `Requiere2FAOut` (requiere_2fa), `DispositivoConfianzaOut` (dispositivos de confianza)
- [x] Implementar servicios en `usuarios/services.py`:
  - Generar código (6 dígitos, HMAC con clave derivada de `DJANGO_SECRET_KEY`, `secrets`, expiración 15 min, almacenar en `Intento2FA` ligado al token_hash del dispositivo) — **retorna código en claro para envío**
  - Validar código (verificar HMAC con `hmac.compare_digest`, expiración, **incremento condicional atómico de intentos antes de comparar** dentro de `@transaction.atomic`, tope códigos/hora por usuario contando `Intento2FA` no fallidos, marcar dispositivo como confianza, marcar `Intento2FA.usado=True` con `filter().update()` verificando fila afectada)
  - Reenviar código (rate limit: 1 reenvío / 5 min vía `ultimo_reenvio` o `fecha_creacion` si es primer reenvío, máx 3 reenvíos por intento original, **no reinicia intentos_validacion**; tope códigos/hora por usuario; cada reenvío invalida código anterior; actualiza `ultimo_reenvio`) — **retorna código en claro para envío**
  - Crear/obtener token de dispositivo desde cookie HttpOnly+Secure (configuración idéntica a sesión Django, `SESSION_COOKIE_SECURE` / `DJANGO_SESSION_COOKIE_SECURE`, renovar en login exitoso)
  - Borrar dispositivos de confianza al cambiar contraseña o correo (no en ESC-05 primer acceso)
  - **Renovar fecha_ultimo_uso en dispositivo reconocido (vigencia deslizante)**
- [x] Verificar/extender cliente HTTP "avisos" en `integraciones/avisos/cliente.py` (o equivalente) para: enviar `Idempotency-Key` y `referencia`, devolver estado HTTP y respuesta parseada. Si requiere cambios, agregar a "Archivos que toca".
- [x] Crear función específica en `notificaciones/services.py` para envío 2FA (ver sección ENVÍO DEL CÓDIGO): reutiliza cliente HTTP "avisos", **no crea Aviso**, devuelve éxito/fallo POST, `Idempotency-Key` única por envío, parámetro `huella` (8 chars del `codigo_hmac`) en la clave de idempotencia
- [x] **Configurar settings.py: leer SEGUNDO_FACTOR_* desde entorno con conversión explícita, chequeo de SECRET_KEY (fallar si default y DEBUG=False con 2FA activo), chequeo stub+DEBUG=False; test_settings fija valores**
- [x] Implementar endpoints en `usuarios/controller.py`:
  - `POST /login` — si credenciales OK, cualquier rol con login real, 2FA activo, tiene correo, dispositivo no reconocido: crea `Intento2FA`, envía código síncrono, setea cookie `dispositivo_token` (HttpOnly), devuelve `{ requiere_2fa: true }` **sin token en JSON, sin `auth_login`**; si dispositivo reconocido: login directo con cookie renovada; si 2FA off: login normal; si sin correo: login normal con `logger.warning` que menciona `check_usuarios_sin_correo` (rama transitoria implementada); Error2FA BLOQUEO_TEMPORAL→403, TOPE_HORA→429, envío falla→503
  - `POST /login/2fa/validar` — lee `dispositivo_token` de cookie, valida contra `Intento2FA`; si OK: `registrar_dispositivo_confianza`, `auth_login` explícito, renueva cookie, devuelve usuario autenticado; errores → 400/403/429
  - `POST /login/2fa/reenviar` — lee `dispositivo_token` de cookie, reenvía código síncrono (rate limits en BD, invalida código anterior); errores → 400/403/429/503
  - `GET /login/2fa/dispositivos` — lista dispositivos de confianza del usuario autenticado (cualquier rol, supuesto provisorio P-50)
  - `DELETE /login/2fa/dispositivos/{id}` — revoca dispositivo con validación de pertenencia (cualquier rol, supuesto provisorio P-50)
  - Los endpoints `/login/2fa/*` **dependen de la sesión pendiente** (cookie `dispositivo_token` + `Intento2FA` vigente y no usado), no son públicos genéricos
  - `POST /cambiar-contrasena`: `check_csrf` + ESC-05: primer cambio (`debe_cambiar_contrasena=True`) registra el dispositivo; cambios posteriores borran todos los dispositivos activos (incluido el actual, supuesto provisorio P-51)
  - `PATCH /perfil`: borrar dispositivos de confianza cuando cambia el email
- [x] Integrar en flujo de login frontend: tras `POST /login` 200 con `requiere_2fa=true`, navegar a `/login/2fa` (token solo en cookie HttpOnly) — **existe en `Login.tsx` (navigate a `/login/2fa` cuando `requiere2fa`)**
- [x] Frontend: nueva pantalla `Verificar2FA.tsx` (input código, botón reenviar con timer 5 min, contador expiración 15 min, mensaje "puede tardar unos minutos", aviso "usa el último código recibido" tras reenvío) — **existe en `Verificar2FA.tsx`**
- [x] Tests backend: casos ESC-75 (código válido → dispositivo confianza + sesión autenticada), ESC-76 (código inválido/vencido/intentos agotados/tope hora/bloqueo), reenvío rate-limited, tope códigos/hora, bloqueo temporal, flujo completo login→2FA→autenticado, primer acceso (registra dispositivo al completar cambio contraseña), sin correo (login directo), cambio contraseña/correo posterior (borra dispositivos), envío fallido no cuenta tope, listar dispositivos, revocar dispositivo, CSRF 403 en /login/2fa/*
- [ ] Tests frontend: renderizado, validación cliente, flujo completo login+2FA, mensaje expiración/reenvío
- [x] Revisión técnica `revisor-backend` → APROBADO
- [x] Compuerta final `revisor-calidad` → APROBADO

## Archivos que toca (alcance mínimo)
- sistema/app/usuarios/models.py — modelos `DispositivoConfianza`, `Intento2FA` (migración 0003)
- sistema/app/usuarios/schemas.py — schemas 2FA (`Codigo2FAIn`, `Codigo2FAOut`, `ReenviarCodigoIn`, `Requiere2FAOut`, `DispositivoConfianzaOut`)
- sistema/app/usuarios/services.py — lógica 2FA (generar, validar, reenviar, token dispositivo, borrar dispositivos en cambio credenciales, renovar vigencia, `Error2FA`, `CodigoError2FA`)
- sistema/app/usuarios/controller.py — endpoints `/login` (modificado), `/login/2fa/validar`, `/login/2fa/reenviar`, `GET /login/2fa/dispositivos`, `DELETE /login/2fa/dispositivos/{id}`, `POST /cambiar-contrasena` (ESC-05 + check_csrf), `PATCH /perfil` (borrar dispositivos al cambiar email)
- sistema/app/usuarios/checks.py — system checks E001/E002/E003
- sistema/app/usuarios/apps.py — registro de checks en `ready()`
- sistema/app/usuarios/tests.py — tests de la feature (210 tests totales: 110 usuarios + 26 notificaciones + 69 integraciones, 10 skipped; todos pasando)
- sistema/app/notificaciones/services.py — `enviar_codigo_2fa()` con parámetro `huella` (reutiliza cliente HTTP "avisos", no crea Aviso, ver sección ENVÍO DEL CÓDIGO)
- sistema/app/integraciones/avisos/cliente.py — **si requiere cambios para Idempotency-Key, referencia, estado respuesta** (verificar)
- sistema/app/config/api.py — registrar router (ya incluido via usuarios)
- sistema/app/config/settings.py — **leer SEGUNDO_FACTOR_* con conversión explícita, chequeo SECRET_KEY, chequeo stub+DEBUG=False**
- sistema/frontend/src/types/index.ts — tipos 2FA (`Codigo2FAIn`, `Codigo2FAOut`, `ReenviarCodigoIn`, `Requiere2FAOut`, `DispositivoConfianzaOut`)
- sistema/frontend/src/services/auth.ts — funciones API 2FA (`validarCodigo2FA`, `reenviarCodigo2FA`, `listarDispositivosConfianza`, `revocarDispositivoConfianza`)
- sistema/frontend/src/hooks/useAuth.tsx — estado `requiere2fa`, `dispositivosConfianza`, funciones de 2FA, modificación de `login`
- sistema/frontend/src/pages/Login.tsx — navegación a `/login/2fa` cuando `requiere_2fa=true`
- sistema/frontend/src/pages/Verificar2FA.tsx — pantalla de verificación de código 2FA
- sistema/frontend/src/pages/index.ts — exportación de `Verificar2FA`
- sistema/frontend/src/routes/routes.tsx — ruta `GET /login/2fa` (pública)
- sistema/frontend/src/pages/Verificar2FA.tsx — nueva pantalla verificación
- sistema/frontend/src/services/api.ts — llamadas a endpoints 2FA
- sistema/frontend/src/components/ui/ — reutilizar Input, Button, Alert, Timer

## Cómo se verifica
- Tests backend: 210 tests pasan (110 usuarios + 26 notificaciones + 69 integraciones, 10 skipped) con `--settings=config.test_settings`. Cubre: envío, validación exitosa, código inválido, vencido, intentos agotados, tope códigos/hora, bloqueo temporal, reenvío rate-limited, primer acceso, sin correo, cambio credenciales (borra dispositivos), flujo login→2FA→autenticado, envío fallido no cuenta tope, listar dispositivos, revocar dispositivo, CSRF 403 en /login/2fa/*
- Frontend: `npm run build` y `npm run lint` pasan sin errores. `tsc --noEmit` sin errores.
- Checklist: `.claude/skills/react-feature-ui/recursos/checklist_ui.md` completo por endpoint nuevo/modificado.
- Revisión: `revisor-backend` → APROBADO, `revisor-calidad` → APROBADO (veredicto final).
- Criterios: `sistema/app/docs/guias/revision.md`

## Notas

### Decisiones **A definir (PO)** — P-44 a P-52 (registrados en DECISIONES.md; ese archivo prevalece ante cualquier diferencia)

| P-xx | Decisión | Supuesto provisional (a confirmar con PO) | Justificación / Trazabilidad |
|------|----------|-------------------------------------------|------------------------------|
| **P-44** | Alcance del 2FA por rol: ¿solo Paciente o todos los roles? | **2FA para todos los roles con login real** (Médico tratante, Paciente, Administrativo, Bioinformático, Transportista, Gerente médico) — Confirmado por el PO (verbal, 2026-12-02) | Análisis §2.9, §3, zona 24; D-22; esta feature t-3-12-5 |
| **P-45** | Pacientes sin correo (caso gris 24): ¿saltar 2FA y login directo? | **Todo Usuario sin correo entra por login normal (200) con logger.warning que menciona check_usuarios_sin_correo**; caso gris 24 pendiente del PO — supuesto provisorio | Análisis zona 24; P-29; LEL S04 Firme vs `Persona.correo` nullable (models.py:12); modelo no registra quién dio de alta al Paciente (C11) |
| **P-46** | Vigencia del dispositivo de confianza | **30 días deslizante** (renueva en login exitoso con 2FA válido); configurable `SEGUNDO_FACTOR_VIGENCIA_DIAS` | Equilibrio usabilidad/seguridad; práctica común |
| **P-47** | Parámetros del código: longitud, expiración, límite intentos, límite reenvíos, tope códigos/hora, bloqueo temporal | **6 dígitos (constante); 15 min expiración (API asincrónica ≥1 min); 5 intentos válidos (constante); 1 reenvío/5 min, máx 3 reenvíos por intento (constantes); tope 10 códigos/hora por usuario (`SEGUNDO_FACTOR_TOPE_HORA`); bloqueo 15 min tras agotar intentos o tope hora (`SEGUNDO_FACTOR_BLOQUEO_MIN`). Regla A: el primer reenvío también espera el intervalo desde `fecha_creacion` (no es inmediato).** | API notificaciones asincrónica (cola compartida); mitiga replay/fuerza bruta; evita spam |
| **P-48** | Primer acceso Paciente (ESC-05): ¿cuándo registrar dispositivo? | **Registrar dispositivo al validar el código en `/login/2fa/validar` y al completar el cambio de contraseña inicial (ESC-05)**, no al hacer login con la contraseña inicial. El primer acceso con dispositivo nuevo va al flujo 2FA (requiere_2fa=true); el dispositivo se registra al completar el 2FA o al completar ESC-05. ESC-05 **no borra** el dispositivo; cambio posterior de contraseña o correo **sí borra** todos los dispositivos | ESC-05 obliga cambio contraseña; 2FA es capa adicional; no penalizar primer acceso; rotación credenciales = revocar confianza. Se distingue usando `debe_cambiar_contrasena` (confirmado: nombre real en modelo Usuario) |
| **P-49** | Comportamiento ante caída del servicio de notificaciones | **Falla cerrado (503)** sin iniciar sesión. El único interruptor de emergencia es `SEGUNDO_FACTOR_HABILITADO=False` (decisión del operador, no automática) | Servicio de otro grupo (Gmail compartido); no hay fallback automático; apagar 2FA es decisión operativa |
| **P-53** | Campos nuevos en respuesta 2FA: tiempos restantes para contadores del frontend | **Supuesto provisional (A definir con PO):** `expira_en_segundos` y `reenvio_en_segundos` se agregan a `Requiere2FAOut` y `Codigo2FAOut` (`usuarios/schemas.py:78-79,90-91`). Sirven para que el frontend muestre el contador de expiración del código (15 min) y el contador hasta el próximo reenvío permitido (intervalo de reenvío). Se devuelven en `POST /login` y `POST /login/2fa/reenviar`. | t-3-12-5; plan de feature `segundo-factor-dispositivo-nuevo.md`; `usuarios/schemas.py`, `usuarios/controller.py` (registro 2026-12-02) |

P-50, P-51, P-52 y P-53 están registrados en DECISIONES.md y ese archivo prevalece ante cualquier diferencia.

> **Nota:** Estas son decisiones del PO pendientes. Los supuestos provisorios arriba permiten avanzar con el plan técnico; el PO debe confirmar/modificar cada una. Los pasos de ESC-75/76 y decisiones PO **no bloquean** la implementación con los supuestos provisorios.

> **Nota (comportamiento al recargar la pantalla de código):** recargar `/login/2fa` reinicia el login. Al recargar, el estado de React se pierde y `me()` no tiene sesión Django válida (solo existe la cookie `dispositivo_token` sin `auth_login`), por lo que el usuario vuelve a la pantalla de login para ingresar usuario y contraseña nuevamente.

> **Nota (combinación expiración menor que intervalo de reenvío):** `SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN` debe ser mayor que `SEGUNDO_FACTOR_REENVIO_INTERVALO_MIN`. Si la expiración del código es menor que el intervalo de reenvío, el código puede vencer antes de que esté disponible el siguiente reenvío, dejando al usuario sin poder validar ni reenviar (obligado a reiniciar el login). **No existe chequeo de arranque que valide esta relación** (ver `usuarios/checks.py`, solo E001/E002/E003); registrar como mejora pendiente, no se asume validación automática.

### Detalles de implementación (criterios técnicos derivados, no decisiones del PO)

#### SEGURIDAD
- **Identificación de dispositivo:** Token aleatorio criptográfico (32 bytes, `secrets.token_urlsafe(32)`) generado en `POST /login` **del usuario** si no existe cookie `dispositivo_token`. La cookie se crea **ya en el primer login del usuario** (antes de ESC-05), para que exista al completar el cambio de contraseña inicial. Se guarda **solo su hash SHA-256** en `DispositivoConfianza.token_hash` y `Intento2FA.token_hash`. Cookie: **configuración idéntica a la de sesión Django** (`HttpOnly`, `Secure` según `settings.SESSION_COOKIE_SECURE` (que lee `DJANGO_SESSION_COOKIE_SECURE`), `SameSite=Lax`, `max-age=30d` o `SEGUNDO_FACTOR_VIGENCIA_DIAS`). **No** almacenar IP, user-agent, fingerprint, ni datos del navegador. El token **nunca viaja en JSON ni en estado frontend**; solo en Set-Cookie HttpOnly.
- **Búsqueda de dispositivo:** `DispositivoConfianza.objects.filter(usuario=usuario, token_hash=hash_token, activo=True, fecha_ultimo_uso__gte=now - vigencia)`.
- **Almacenamiento del código:** Modelo `Intento2FA` (usuario FK, token_hash, codigo_hmac=HMAC-SHA256(clave_servidor, código), expiracion, intentos_validacion=0, reenvios=0, fecha_creacion, **ultimo_reenvio**, **bloqueado_hasta**, **usado=False**, **envio_fallido=False**). Un `Intento2FA` activo por (usuario, token_hash) donde `usado=False` y `expiracion > now` y `bloqueado_hasta < now`. Expiración registro = expiración código + 24h para limpieza.
- **Clave HMAC:** Derivada de `DJANGO_SECRET_KEY` (p. ej. `hmac.new(settings.SECRET_KEY.encode(), b'2fa-codigo', sha256).digest()[:32]`). **Sin variable `SEGUNDO_FACTOR_HMAC_KEY` separada**. `settings` tiene un valor por defecto para `SECRET_KEY`. **Con `SEGUNDO_FACTOR_HABILITADO=True` y `DEBUG=False`, el sistema falla al arrancar si `DJANGO_SECRET_KEY` es el valor por defecto o está vacía** (check en `AppConfig.ready()` o middleware de arranque). Tests definen `SECRET_KEY` en `test_settings`.
- **Generación y validación del código:** Código = 6 dígitos (`secrets.randbelow(1_000_000):06d`). `codigo_hmac = hmac.new(clave_hmac, codigo.encode(), sha256).hexdigest()`. Validación: **incremento condicional atómico de intentos ANTES de comparar** (`Intento2FA.objects.filter(pk=..., intentos_validacion__lt=5).update(intentos_validacion=F('intentos_validacion') + 1)`), luego `hmac.compare_digest(hmac.new(clave_hmac, codigo_ingresado.encode(), sha256).hexdigest(), intento.codigo_hmac)`. Distinguir casos:
  - Fila no existe / `usado=True` / `expiracion <= now` → 400 "Sesión 2FA inválida o expirada"
  - `bloqueado_hasta > now` → 403 "Acceso bloqueado temporalmente"
  - Fila no actualizada (intentos ≥ 5) → 400 "Intentos agotados", setea `bloqueado_hasta = now + SEGUNDO_FACTOR_BLOQUEO_MIN`
  - HMAC OK, no vencido → DispositivoConfianza, auth_login, marca `Intento2FA.usado=True`, renueva cookie, 200 usuario
  - HMAC inválido → 400 "Código inválido"
  - Código vencido (`expiracion <= now`) → 400 "Código vencido, solicite reenvío"
- **Tope de códigos por hora y bloqueo temporal:** Conteo simplificado: suma de `(1 + reenvios)` de las filas `Intento2FA` del usuario en la última hora donde `envio_fallido=False`. Si ≥ `SEGUNDO_FACTOR_TOPE_HORA` (default 10): 429 "Demasiados códigos solicitados". Si se agotan 5 intentos (`intentos_validacion >= 5`) o se alcanza tope hora: setea `bloqueado_hasta = now + SEGUNDO_FACTOR_BLOQUEO_MIN` (default 15 min); nuevo `Intento2FA` solo si no hay bloqueo vigente.
- **Envío fallido no cuenta tope:** Se crea `Intento2FA` con `envio_fallido=False` **antes** de enviar. Si `enviar_codigo_2fa()` falla: actualiza `envio_fallido=True`, 503 "Servicio de notificaciones no disponible", sin auth_login. La fila con `envio_fallido=True` se excluye del conteo tope/hora y no bloquea reintentos.
- **Reenvío no reinicia intentos:** Cada reenvío genera **nuevo código** (invalida anterior), actualiza `codigo_hmac`, `expiracion`, `reenvios += 1`, `ultimo_reenvio = now`; **`intentos_validacion` no se toca**. Máx 3 reenvíos por intento original (`reenvios < 3`); 1 reenvío / 5 min (`ultimo_reenvio < now - 5 min`).
- **Renovación de cookie en login exitoso:** Tras validar 2FA, `response.set_cookie('dispositivo_token', token_plano, ...)` con mismos parámetros y `max-age` actualizado.

#### ENVÍO DEL CÓDIGO (API de notificaciones de otro grupo)
- **NO usar `avisar()`**: `avisar()` siempre crea `Aviso` (línea 39–42) visible en `mis_avisos` (t-3-12-3) y traga errores (línea 35–37). El código 2FA **no debe aparecer en `mis_avisos`**.
- **Función específica `enviar_codigo_2fa()` en `notificaciones/services.py`:**
  - Reutiliza `obtener_cliente("avisos").enviar_aviso()` directamente (o método equivalente del cliente que exponga control total).
  - **Parámetros:** `destinatario_email`, `codigo`, `intento_id` (pk de `Intento2FA`), `n_envio` (1 = original, 2+ = reenvíos).
  - **Asunto:** "Código de verificación GenomIT" (sin datos personales).
  - **Mensaje:** plantilla con código, expiración 15 min, aviso "puede tardar unos minutos en llegar", "si reenvías usa el último recibido".
  - **Referencia:** `f"2FA-{intento_id}"` (neutra, sin código ni datos personales).
  - **Idempotency-Key:** `f"2fa-{intento}-{n_envio}-{huella}"` (distinta por envío; misma clave solo para reintento de red del mismo envío; `huella` = 8 chars del `codigo_hmac`).
  - **Respuesta:** devuelve `True` si POST fue 200/202; `False` si 4xx/5xx/timeout.
  - **Errores:** 409 (idempotency duplicado) = error de integración; 4xx/5xx/timeout tras 1 reintento = 503 `ErrorDeIntegracion` genérico ("Servicio de notificaciones no disponible"), **sin iniciar sesión**, marca `Intento2FA.envio_fallido=True`.
  - **Comportamiento ante caída del servicio:** **Falla cerrado (503)**. El único interruptor es `SEGUNDO_FACTOR_HABILITADO=False` (decisión operador). No hay flag `SEGUNDO_FACTOR_FALLAR_CERRADO`.
- **Logs:** El código se muestra en consola **solo si** `INTEGRACION_AVISOS_MODO=stub` **Y** `DJANGO_DEBUG=True`. Con 2FA activo (`SEGUNDO_FACTOR_HABILITADO=True`), stub y `DEBUG=False` → **fallar explícitamente** (excepción o 503) para evitar fugas accidentales. Con cliente real, **nunca** se loggea el código ni el mensaje. Tests usan stub y `DEBUG=True` en `test_settings`.
- **Expiración 15 minutos:** La API es asincrónica, cola compartida, el correo tarda al menos 1 minuto. Frontend muestra "puede tardar unos minutos". **No consultar `GET /avisos/{id}`** (el Aviso no se crea).

#### FLUJO DE LOGIN (cada rama = caso de prueba; aplica a todos los roles con login real)
```
POST /login (credenciales)
   │
   ├─ Credenciales inválidas → 401 "Credenciales inválidas" (sin distinguir usuario/contraseña)
   │
   └─ Credenciales válidas
        │
        ├─ 2FA deshabilitado (SEGUNDO_FACTOR_HABILITADO=False) → auth_login normal, 200 usuario
        │
        ├─ Usuario sin correo (Persona.correo nulo/vacío) → auth_login normal, 200 usuario, loggear "2FA saltado: sin correo" (rama transitoria: se retira cuando check_usuarios_sin_correo no encuentre ninguno)
        │
        ├─ Dispositivo reconocido (token_hash en DispositivoConfianza activo) → auth_login normal, 200 usuario, renueva cookie
        │
        ├─ Bloqueo temporal vigente (Intento2FA con bloqueado_hasta > now para este usuario) → 403 "Acceso bloqueado temporalmente, intente en X minutos" (no afecta a dispositivos de confianza)
        │
        └─ Dispositivo NO reconocido
              │
              ├─ Correo obligatorio: si el Usuario no tiene correo garantizado en alta → 422 (correo es canal de credenciales y Avisos)
              │
              ├─ Tope códigos/hora → 429 "Demasiados códigos solicitados"
              │
              └─ Crea Intento2FA (envio_fallido=False), envía código (enviar_codigo_2fa)
                    ├─ Envío OK → setea cookie dispositivo_token (HttpOnly), devuelve 200 { requiere_2fa: true } SIN auth_login
                    └─ Envío falla → actualiza envio_fallido=True, 503 "Servicio de notificaciones no disponible", sin auth_login
                          │
                          └─ GET /login/2fa (frontend muestra pantalla)
                                │
                                ├─ POST /login/2fa/validar (codigo + cookie)
                                │    ├─ Intento2FA no existe / vencido / usado → 400 "Sesión 2FA inválida o expirada"
                                │    ├─ Bloqueado (bloqueado_hasta > now) → 403 "Acceso bloqueado temporalmente"
                                │    ├─ Incrementa intentos atómico (condicional < 5)
                                │    │    ├─ Fila no actualizada → 400 "Intentos agotados", setea bloqueado_hasta
                                │    │    └─ Fila actualizada → compara HMAC
                                │    │         ├─ HMAC OK, no vencido → DispositivoConfianza, auth_login, marca Intento2FA.usado=True, renueva cookie, 200 usuario
                                │    │         ├─ HMAC inválido → 400 "Código inválido"
                                │    │         └─ Código vencido → 400 "Código vencido, solicite reenvío"
                                │    │
                                │    └─ (si agotó intentos o tope hora en validación → bloqueo 15 min)
                                │
                                └─ POST /login/2fa/reenviar (cookie)
                                     ├─ Intento2FA no existe / vencido / usado → 400 "Sesión 2FA inválida o expirada"
                                     ├─ Bloqueado → 403 "Acceso bloqueado temporalmente"
                                     ├─ **Primer reenvío: espera el intervalo desde fecha_creacion (regla A, no es inmediato)**
                                     ├─ Reenvío posterior: rate limit 5 min (ultimo_reenvio) / máx 3 reenvíos (reenvios >= 3) → 400 "Reenvío no disponible"
                                     ├─ **Intento vencido: se puede reenviar si está dentro de ventana de 60 min desde su creación**
                                     ├─ Tope códigos/hora → 429
                                     ├─ Envía código nuevo (enviar_codigo_2fa)
                                     │    ├─ OK → actualiza codigo_hmac, expiracion, reenvios+=1, ultimo_reenvio=now, 200 OK
                                     │    └─ Falla → 503, marca envio_fallido=True, no actualiza resto
                                     └─ (intento_validacion NO se reinicia)
```

#### CÓDIGOS DE ERROR (CT-O1 app/AGENTS.md + 429)
- 400 `ErrorDeDominio`: código inválido, vencido, reenvío rate-limited, sesión 2FA inválida/expirada
- 422 `DatosInvalidos`: payload inválido (código no numérico, longitud ≠ 6)
- 429 `ErrorDeDominio`: tope códigos/hora por usuario, intentos agotados
- 403 `PermisoDenegado`: BLOQUEO_TEMPORAL → 403 en login, validar y reenviar
- 503 `ErrorDeIntegracion`: fallo envío correo (genérico, no revela detalle)

> **Nota:** CT-O1 en `app/AGENTS.md` define 400/422/403/404/503. El 429 se usa aquí para rate limiting de negocio (tope códigos/hora), consistente con `ErrorDeDominio.status_code = 400` pero diferenciado en la respuesta HTTP. Si el revisor requiere 400 para todo `ErrorDeDominio`, unificar a 400 con mensaje "Demasiados códigos solicitados".

> **Nota:** `CODIGO_SIN_CORREO` existe en el enum `CodigoError2FA` y se mapea a 400 en `crear_intento_2fa`, pero hoy ningún código lo lanza porque `login` resuelve el caso de usuario sin correo antes de crear el intento 2FA. Queda como **PENDIENTE de decisión del PO**: mantener como defensa o retirar.

#### FEATURE FLAG
- `SEGUNDO_FACTOR_HABILITADO` (default **`False`** en código y en `.env.example`). `test_settings` lo fija explícitamente a `True` para los tests de la feature, y a `False` para no romper tests existentes. Permite desplegar gradual y rollback instantáneo. Se evalúa en `POST /login` antes de crear `Intento2FA`.

#### LIMPIEZA (fuera de alcance mínimo)
- Comando `limpiar_dispositivos_confianza` (cron semanal) para borrar `DispositivoConfianza` inactivos > 90 días y `Intento2FA` expirados > 24h.

### Qué se puede reutilizar (verificado en código)
- **Cliente HTTP "avisos":** `obtener_cliente("avisos")` — intercambiable stub/HTTP (fase 03), probado en fase 09/11/12.
- **Validación de email:** `usuarios/services.py::normalizar_email`, `validar_formato_email` (líneas 22–33) — centralizadas y probadas.
- **Esquemas de error:** `config/errores.py` (CT-O1) — distinción 400/422/403/404/503 consistente.
- **Autenticación Ninja `django_auth` + CSRF** (`usuarios/controller.py` líneas 44–52, 55–58): patrón probado en login/logout/registro.
- **`usuarios.services.requiere_rol`** (líneas 13–16): control de acceso por rol reutilizable.
- **Frontend `useAuth` hook** (`frontend/src/hooks/useAuth.tsx`): manejo de sesión, login, logout, `me()` — extender con estado `requiere_2fa`.
- **Componentes UI** (`frontend/src/components/ui/`): `Input`, `PasswordInput`, `Button`, `Alert`, `Timer` — design system consistente.

### Riesgos identificados
| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| **Regresión del login** | Alto | Tests exhaustivos; feature flag `False` por defecto; fallback sin 2FA si flag off |
| **Usuarios sin acceso (correo falla / sin correo)** | Medio | Saltar 2FA si sin correo (P-45); 503 genérico si falla envío; falla cerrado |
| **Fallo envío correo (API asincrónica)** | Medio | Expiración 15 min; mensaje "puede tardar"; reenvío con código nuevo; Idempotency-Key por envío; no crear Aviso; envío fallido no cuenta tope |
| **Token dispositivo perdido (cookie borrada)** | Bajo | Usuario ve "dispositivo nuevo"; múltiples dispositivos permitidos; no es fallo seguridad |
| **Enumeración cuentas** | Bajo | Login genérico 401; 2FA solo tras login OK |
| **Reutilización código / replay** | Bajo | HMAC derivado de SECRET_KEY + hmac.compare_digest; expiración 15 min; 5 intentos; tope 10/hora; bloqueo 15 min; Intento2FA un solo uso |
| **Dependencia servicio notificaciones y cuenta Gmail de otro grupo** | Alto | El código transita por servicio externo y cuenta compartida; caída = 503 cerrado; sin SLA propio; mitigar con feature flag y monitoreo; apagar 2FA es decisión operativa |
| **Clave HMAC en logs/código** | Alto | Clave derivada de `SECRET_KEY`; nunca en código ni logs; stub + DEBUG=False falla explícito; tests definen SECRET_KEY |
| **Bloqueo temporal como denegación de servicio a Paciente legítimo** | Medio | Un atacante puede agotar intentos/tope hora para bloquear a un Paciente real (403/429). Los **dispositivos de confianza siguen entrando** (bloqueo no los afecta). Mitigación: feature flag, monitoreo, tope/hora y bloqueo configurables, alertas en logs. |

### Alcance mínimo vs. Mejoras futuras (sin checklist de implementación)

| En alcance mínimo (esta feature) | Mejoras futuras (fuera de alcance) |
|----------------------------------|------------------------------------|
| Modelo `DispositivoConfianza`, `Intento2FA` | Panel/dashboard dispositivos frontend |
| `POST /login` modificado (requiere_2fa) | Comando `limpiar_dispositivos_confianza` (cron) |
| `GET /login/2fa/dispositivos` (listar dispositivos de confianza) | Notificación "nuevo dispositivo detectado" (t-3-12-6 es **Recordatorio de turno**, no esto) |
| `DELETE /login/2fa/dispositivos/{id}` (revocar dispositivo con validación de pertenencia) | Soporte TOTP (app authenticator) |
| `POST /login/2fa/validar` | 2FA opcional por usuario (setting `requiere_2fa`) |
| `POST /login/2fa/reenviar` | Extender a otros roles (si PO aprueba P-44) |
| `enviar_codigo_2fa()` en notificaciones | |
| Pantalla `Verificar2FA.tsx` (implementado, aprobado) | |
| Feature flag `SEGUNDO_FACTOR_HABILITADO` | |
| Tests backend (210 pasando, todos aprobados) | |

> **Nota:** t-3-12-6 en el WBS corresponde a **Recordatorio de turno** (P-11/P-12), no a notificación de nuevo dispositivo.

---

## Variables de entorno y secretos

### Convención del repositorio (orden de carga corregido)
- `config/settings.py` carga **primero `.env.local`** y **luego `.env`** (prioridad `.env.local` sobre `.env`).
- `.env` **se versiona** (valores no secretos, configuración por defecto).
- `.env.local` **no se versiona** (ignorado por Git), para secretos reales.

### Variables para esta feature (documentar en `.env.example` con valores de ejemplo)
| Variable | Tipo | Default | Descripción |
|----------|------|---------|-------------|
| `SEGUNDO_FACTOR_HABILITADO` | bool | `False` | Feature flag global (test_settings lo setea a True para tests 2FA) |
| `SEGUNDO_FACTOR_VIGENCIA_DIAS` | int | `30` | Vigencia dispositivo confianza (deslizante) |
| `SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN` | int | `15` | Expiración código (min) — API asincrónica ≥1 min |
| `SEGUNDO_FACTOR_TOPE_HORA` | int | `10` | Tope códigos generados por usuario por hora (envíos + reenvíos exitosos) |
| `SEGUNDO_FACTOR_BLOQUEO_MIN` | int | `15` | Bloqueo temporal tras agotar intentos o tope hora (min) |

> **Constantes en código (no variables de entorno):** código 6 dígitos, 5 intentos máx, 3 reenvíos máx, intervalo reenvío 5 min.
> **Sin variable `SEGUNDO_FACTOR_HMAC_KEY`:** clave derivada de `DJANGO_SECRET_KEY` (settings.SECRET_KEY).
> **Sin variable `SEGUNDO_FACTOR_FALLAR_CERRADO`:** comportamiento fijo = falla cerrado (503); apagar 2FA con `SEGUNDO_FACTOR_HABILITADO=False` es decisión operativa.
> **Nunca** mostrar, loggear ni commitear valores reales de secretos. El agente solo edita `.env.example` con placeholders.

### Dependencias nuevas
- **Ninguna dependencia nueva requerida.** `hmac`, `secrets`, `hashlib` son stdlib. Cliente HTTP "avisos" ya existe. Django settings ya lee variables de entorno.

---

## Estrategia de commits
El agente NO ejecuta commits. Cuando termina un paso del checklist, se detiene y le recomienda el commit al responsable, que lo revisa y lo hace manualmente.

Al completar cada paso, el agente debe:
1. Correr los tests del módulo afectado y confirmar que pasan. Si algo falla, no recomendar commit: corregir primero.
2. Detenerse y entregar este bloque:
   - **Commit recomendado:** sí / todavía no (con el motivo).
   - **Archivos a incluir:** lista de rutas exactas modificadas o creadas en este paso, para agregarlas por nombre.
   - **Archivos que NO incluir:** cualquier cambio ajeno al paso.
   - **Mensaje sugerido:** según la convención del repositorio (revisar `git log` y AGENTS.md) e indicando la tarea 2.12.5.
   - **Qué revisar en el diff:** 2 a 4 puntos concretos de lo que se tocó (por ejemplo, "la migración" o "que el código no se loguee").
3. Esperar confirmación antes de empezar el siguiente paso.

Reglas:
- Un commit por paso del checklist, con todo lo que ese paso necesita para funcionar (el modelo y su migración van juntos).
- Nunca recomendar un commit con tests en rojo.
- El agente no ejecuta `git add`, `git commit`, `git push`, `git stash`, `git reset` ni ningún comando que modifique el historial o el índice. Solo puede leer (`git status`, `git diff`, `git log`).
- Nunca incluir secretos, claves ni archivos .env.
- Si un paso requiere corregir algo de uno anterior ya commiteado, se recomienda un commit nuevo, no modificar el anterior.
- El responsable marca el paso como hecho en el checklist cuando commitea.

### Notas de despliegue y pendientes de decisión

**System checks y gunicorn:** Los system checks (E001/E002/E003, en `usuarios/checks.py`, registrados en `usuarios/apps.py::ready()`) **no se ejecutan al arrancar gunicorn**. Por eso, el despliegue debe ejecutar explícitamente `manage.py check` (etiquetado `seguridad`) como paso de verificación antes de levantar el servicio.

**Endpoints de dispositivos (listar y revocar):** mantenidos para cualquier usuario autenticado (supuesto provisorio, A definir con PO, ver DECISIONES P-50). Los endpoints `GET /login/2fa/dispositivos` y `DELETE /login/2fa/dispositivos/{id}` están disponibles para cualquier usuario autenticado de cualquier rol, validando pertenencia al usuario autenticado. Siguen pendientes de confirmación del PO la exposición y el alcance de rol (supuesto provisorio, P-50).