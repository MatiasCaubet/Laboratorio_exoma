# Guía — Integraciones con sistemas externos

**Versión 1.5 · 2026-12-02.** Agrega §9: uso de SNOMED en la carga del catálogo clínico inicial y contrato con los mapeos del CDSS y de Apigen (fase 06, feature 4), sin cambiar los adaptadores. **Versión 1.4 · 2026-11-30.** Agrega §7: uso del CDSS en el alta de Paciente (fase 06, feature 3), sin cambiar el adaptador. **Versión 1.3 · 2026-12-01.** Agrega §7: Módulo de familiograma integrado al flujo de Pacientes y verificado contra el servicio real. **Versión 1.2 · 2026-11-19.** Agrega §6: integraciones conectadas a las APIs reales con las credenciales del Grupo 4 (instrucción del usuario del 2026-11-19) y pruebas de humo. **Versión 1.1 · 2026-11-17.** Agrega §5 con el estado implementado en la fase 03 (variables, errores, operaciones expuestas y divergencias), sin cambiar el patrón de §1. **Versión 1.0 · 2026-11-07.** Documento técnico del nivel 1, subordinado a `sistema/AGENTS.md` y `sistema/DECISIONES.md` (D-09, D-23 a D-25). Fuente de los contratos: `Documentación de requerimientos/Fuentes/TTPS 2026 - Módulos adicionales.pdf` (cátedra) y, para SNOMED, `sistema/app/docs/integraciones/snomed/INSTRUCTIVO_GRUPOS.md`.

## 1. Patrón (Criterio técnico derivado)

Cada API vive en `integraciones/<api>/`, un paquete Python que no es una app Django (`Estructura_Repositorio_Exoma.md`), con tres piezas:
- `protocolo.py`: la interfaz que usan los servicios del core.
- `cliente_http.py`: la implementación real.
- `stub.py`: una implementación simulada, determinista, con datos plausibles. Todo lo que devuelve va marcado como simulado.

La fábrica `integraciones.obtener_cliente("<api>")` elige la implementación con estas variables de `.env`:

```
INTEGRACION_<API>_MODO=stub|http   # por defecto: stub
INTEGRACION_<API>_URL=...
INTEGRACION_<API>_KEY=...          # nunca se versiona
```

Reglas:
- Las claves solo las usa el backend. El frontend llama al backend, y el backend llama a la API externa.
- Los servicios reciben el cliente y no conocen HTTP.
- Las respuestas se adaptan en `integraciones/` al vocabulario del LEL. Los paquetes se nombran según el módulo de la cátedra (`vouchers`, `cdss`, `apigen`), pero lo que exponen al core usa los términos del LEL: Cupón (S15/O29), Patología sospechada (S22) y Bioinformática API (S12).
- No se implementa al tercero (V7 de `docs/guias/revision.md`).

Cuando un grupo entregue su clave y su URL: se completa `cliente_http.py` con el contrato real, se cambia `MODO=http` y se registra el cambio en esta guía.

## 2. Módulos de la cátedra

La columna «Modo» indica el modo **por defecto del código**. El modo configurado en el `.env` local está en §6.

| # | Módulo | `<api>` | LEL / ESC | Operaciones | Modo | Diferencias con el nivel 0 |
|---|---|---|---|---|---|---|
| 1 | Familiograma | `familiograma` | S14, O22, O46; ESC-04/65/66 | Recibe la información familiar y devuelve el familiograma | stub | Cambiar la información familiar lo desactualiza (D-11, CT-01). Momento de la nueva consulta: P-20 |
| 2 | Términos médicos SNOMED (grupo 4) | `snomed` | S13; D-09; ESC-03 ep. 3 | `GET /terminologia/sintomas?q=&limite=` | **http** (real) | Ninguna. Solo sugiere Síntomas, no Patologías (D-09). La consigna de la cátedra pide «considerar paginación», pero el contrato vigente (API-15) no pagina |
| 3 | Vouchers | `vouchers` | S15, O29, V04; ESC-30/33/58/60/63 | Listar, generar lote, asignar a médico, asignar a paciente, canjear (contrato `explicaciones-APIs/explicaciones-individual/CUPONES-API.md` v2) | http (Grupo 4) | El módulo es la fuente del estado; `Cupon` es su reflejo local (CT v1.7). Asignar no es aplicar al Pago: el canje ocurre al pagar (D-19). Un gerente por grupo y vencimiento a 30 días los fija el contrato; límites, importe fijo y vigencias siguen en P-07 |
| 4 | CDSS | `cdss` | S22; V01; ESC-03/35/51/52 | Lista de síntomas → patología, o «no compatible con patologías lisosomales»; estrategia configurable | stub | D-23: el core conserva V01 (cardinal o dos secundarios) y solo toma de acá la Patología sospechada. P-19, P-01, P-28 |
| 5 | Apigen | `apigen` | S12; V02, V17; ESC-06 | Genes por patología, genes de hallazgos secundarios (ACMG SF), variantes por gen (ClinVar), `confirmaDiagnostico`, `hallazgosSecundarios` | stub | `confirmaDiagnostico` solo es apoyo: el core no infiere diagnóstico (O38). Uso de ambas: P-31. Catálogo de hallazgos: P-22. El PDF no menciona la clasificación de variantes que exigen S12 I3/I6: a confirmar con el grupo del módulo |
| 6 | Obras sociales | `obras_sociales` | S21; ESC-14/39/49 | Lista con % de cobertura; alta de estudio; decisión en su web | stub | D-25: solo se usa el catálogo. La decisión la registra el Administrativo; el core no la lee de la web del módulo. El % no se aplica (P-06). El alta del estudio no se invoca hasta resolver P-32 |
| 7 | Avisos | `avisos` | O41 | Envío por WhatsApp, Telegram o mail | **http** | Solo correo mientras siga abierto P-30. Eventos: P-12. La credencial HTTP debe ser válida para el grupo; el servicio rechaza credenciales incorrectas. |
| 8 | Chatbot | `chatbot` | S20; ESC-34 | Chatbot especializado en estudios genéticos | http (Grupo 5) | Proxy `POST /api/chatbot/` solo para el Paciente (desde 2026-11-25). 429: un reintento con `Retry-After` (máx. 10 s); 503: `detail` tal cual. Sin historial en el core (zona 23) ni derivación a una persona (zona 29) |
| 9 | Optimización de recorrido | `recorridos` | O34; P-11 (deseable) | Direcciones → orden del recorrido | stub | Deseable. El orden queda fijo después (ESC-19). Faltan direcciones (P-27). P-26 |
| 10 | FedEx | `fedex` | S17, V14; ESC-21/22 | Programar retiro (día, hora, lugar) → URL de estado; el estado cambia a la hora programada | stub | D-24: se adopta este contrato. Franja de 9 a 18 |

## 3. Simuladores internos (sin módulo de la cátedra)

Siguen el mismo patrón de protocolo y stub reemplazable (CT). La simulación de los datos crudos ACTG está respaldada por R-05, y la del pago particular por ESC-12. Simular al Ministerio y al Bot es CT, porque el sistema real no está disponible.

| Simulador | LEL | Comportamiento | Pendientes |
|---|---|---|---|
| Ministerio de Salud | S16, V13 | Recibe el CSV del Sample set y devuelve el PDF de autorización | Rechazo o falla: zona 17 |
| Facility de secuenciación | S18, V15 | Entrega datos crudos por estudio en texto ACTG | Señal de inicio del procesamiento: P-03 |
| Bot de mensajería del laboratorio | S19, V09 | Aviso de muestra lista para retirar | Origen, formato y duplicados: P-16 |
| Pago particular | V04, ESC-12 | Pago simulado en una sola operación, sin pasarela real | — |

Los endpoints que reciben estos avisos son simulaciones del core. Su autenticación es un CT por definir en la fase de cada módulo.

## 4. SNOMED (detalle)

- URL: `https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas`.
- Encabezados: `X-API-Key` con el valor de `INTEGRACION_SNOMED_KEY` (el instructivo lo llama `SNOMED_API_KEY`; en el core se usa el patrón común de §1) y `x-region: us-east-1`. Timeout de 15 s.
- Respuesta: `publicacion` y `resultados[]`, con `sctid` como **texto**, `termino_preferido`, `termino_coincidente`, `estrategia`, `similitud` y `origen`.
- Errores: el cuerpo es `{"detalle": ...}` con 400, 401, 500 o 503.
- Hay que guardar el `sctid` y la `publicacion` con el Síntoma.
- El frontend usa un proxy del backend con debounce de unos 300 ms y un mínimo de 3 caracteres.
- Contrato completo: `sistema/app/docs/integraciones/snomed/CONTRATO_API.md`.


Actualización 2026-11-15: consultar la conciliación `docs/guias/conciliacion_genlab.md` (desde app) y GenLab secciones 0–16 según servicio. Contratos técnicos subordinados al dominio; Vouchers no incluido en GenLab: su contrato es `explicaciones-APIs/explicaciones-individual/CUPONES-API.md` v2 (divergencia 7). No copiar credenciales ni activar flujos incompatibles.


## 5. Estado implementado en la fase 03 (2026-11-17)

Plan: `plans/fases/03-integraciones.md`. Código: `integraciones/`.

**Variables (CT).** Además de `_MODO`, `_URL` y `_KEY`, cada integración admite `INTEGRACION_<API>_TIMEOUT` (segundos). Valores por defecto: SNOMED 15 s, Apigen 5 s, Chatbot 20 s, FedEx 15 s y el resto 10 s. Extras por proveedor: `INTEGRACION_SNOMED_REGION` (por defecto `us-east-1`), `INTEGRACION_APIGEN_GRUPO_ID`, `INTEGRACION_CHATBOT_TOKEN`, `INTEGRACION_FEDEX_USER` y `INTEGRACION_FEDEX_PASSWORD`. SNOMED usa `http` por defecto (D-09), toma como URL la base pública del contrato si `_URL` está vacío y acepta la clave también como `SNOMED_API_KEY` (nombre del instructivo y del plan de la fase).

**Errores (CT).** `IntegracionNoDisponible` → 503 (red, timeout, 5xx, 429, credenciales inválidas o configuración faltante) e `IntegracionRechazada` → 502 (otro 4xx del proveedor). El mensaje al cliente es genérico; `detalle_proveedor` queda solo para depuración. Las lecturas se reintentan una vez solo donde el contrato lo sugiere (SNOMED); las altas nunca se reintentan solas (GenLab §5.3).

**Operaciones expuestas.** La tabla del plan de la fase resume qué ofrece cada adaptador y qué queda fuera por P-xx. En particular, CDSS no expone el cambio de estrategia (P-28), Apigen no expone diagnóstico ni hallazgos (P-31) y Obras sociales solo expone el catálogo (D-25, P-32).

**Simuladores.** `integraciones/simuladores.py`: Ministerio, Facility, Bot de mensajería y pago particular, solo en modo stub, con los límites de §3.

**Proxy de síntomas.** `GET /api/sintomas/?q=&limite=`, para el Médico tratante y, desde la v1.7 de app/AGENTS.md, para el Gerente médico al configurar el catálogo de Síntomas (P-33) (S13 I1, ESC-03 ep. 3). Devuelve `publicacion`, `resultados[]` y `simulado`.

**Divergencias GenLab ↔ nivel 0** (prevalece el nivel 0; no se resuelven en el código):
1. Obras sociales: autorizar o rechazar por URL de simulación y cargar demandas (GenLab §4.4) contradice D-20, D-25 y ESC-14.
2. CDSS: ranking y cambio de estrategia (GenLab §4.1) quedan subordinados a P-19 y P-28.
3. Apigen: la reevaluación anual de VUS (GenLab §4.2) no está en el nivel 0 (P-05, P-14). Apigen tiene seis patologías base; el core se limita a las cinco de D-01.
4. Familiograma: el módulo devuelve SVG y el LEL nombra PDF (O22). Registrado como P-34.
5. FedEx: `RETIRADO` solo indica que se alcanzó la fecha, no el retiro físico. CT: el estado se consulta con la base configurada más el id del retiro (equivalente a `url_seguimiento`, GenLab §11.3), para no consultar una URL arbitraria recibida del proveedor; la `url_seguimiento` se conserva igual (D-24). La redacción de V14, S17, ESC-21 y ESC-22 sigue pendiente de revisión por D-24.
6. SNOMED y CDSS no tienen equivalencia de catálogos demostrada (GenLab P04): sigue abierta en P-33. El catálogo del Gerente médico usa SCTID de SNOMED y el Gerente los elige en el buscador (P-33, decisiones del usuario del 2026-11-22 y 2026-11-25).
7. Vouchers tiene contrato publicado (CUPONES-API.md v2) y se usa en modo http desde el 2026-11-25. Su rango 0 < % ≤ 100 es CT; los límites, el importe fijo y las vigencias siguen en P-07.
8. La clasificación de variante (S12 I3/I6) no figura como servicio de Apigen: a confirmar con el grupo del módulo.
9. El grupo de integración lo fijó el usuario el 2026-11-19: **Grupo 4** (GenLab P18 queda resuelto por instrucción del usuario, no deducido). No se usan `grupo3` ni el token del `G10`.
10. El stub de Apigen usa GLA, GBA1 e IDUA para Fabry, Gaucher y MPS I: son genes de referencia conocidos, no surgen de GenLab (que solo documenta GAA y SMPD1). Están marcados como simulados; el catálogo válido sale de Apigen.

**Verificación remota.** En la fase 03 ningún adaptador se probó contra el servicio real: los tests usan `httpx.MockTransport`. Las pruebas de humo contra los servicios reales se hicieron el 2026-11-19 (§6).

## 6. APIs reales con credenciales del Grupo 4 (2026-11-19)

Fix de la capa de integración incorporado a la etapa 04 (WBS t-3-1-8). Plan: `plans/features/integraciones/plan-fix-capa-integracion-apis-reales.md`.

Instrucción del usuario del 2026-11-19: dejar de depender de los stubs y usar las credenciales del **Grupo 4** (GenLab §17). Las claves se copiaron al `.env` local con un script que no las muestra (`app/AGENTS.md` v1.4); no figuran en archivos versionados. `config/test_settings.py` fuerza `stub` en todas las integraciones, así la suite no llama a la red aunque el `.env` tenga `http`.

| `<api>` | Modo en el `.env` local | Prueba de humo (solo lectura) |
|---|---|---|
| snomed | http | `buscar_sintomas` OK |
| cdss | http, `INTEGRACION_CDSS_TIMEOUT=60` | `obtener_configuracion` y `sugerir_patologias` OK; la primera llamada tras inactividad dio 503 por el arranque en frío de Render |
| apigen | http (`INTEGRACION_APIGEN_GRUPO_ID` vacío: solo patologías base) | genes por patología, búsqueda de genes, hallazgos secundarios y variantes OK |
| familiograma | http | `obtener_parentescos` OK; `generar_familiograma` OK el 2026-12-01 (ver §7) |
| obras_sociales | http | `listar_obras_sociales` OK |
| fedex | http | `GET /retiros` con Basic Auth 200 (sin retiros propios); `programar_retiro` no probado porque crea un retiro real |
| chatbot | http | Token propio del Grupo 4 entregado por el Grupo 5 el 2026-11-25 (archivo de conexión en `.gitignore`); stub para tests y sin credenciales |
| avisos | http | La prueba real del 2026-12-06 rechazó la credencial configurada (401/403). Debe solicitarse una clave vigente al equipo de Avisos; no se sustituye por stub en ejecución normal. |
| recorridos | stub | Autenticación no documentada (GenLab §17.9) |
| vouchers | http | Contrato CUPONES-API.md v2 (§5, divergencia 7); stub para tests y sin credenciales |

Los simuladores internos (§3) no cambian.

**Operaciones con efecto real.** Con el `.env` en `http`, el backend de demo opera sobre servicios de terceros: programar el retiro de un lote crea un retiro real en FedEx para el Grupo 4, y generar un familiograma consume el servicio real. No usarlas para pruebas sin acordarlo con el equipo.

## 7. Módulo de familiograma (2026-12-01)

Integración completa pedida por el usuario el 2026-12-01. Contrato: `docs/integraciones/familiograma/CONTRATO_API.md` (transcripción de `explicaciones-APIs/Modulo de familiograma.pptx` más la verificación contra el servicio). Plan: `plans/features/pacientes/plan-familiograma.md`.

| Operación del core | Adaptador | Uso |
|---|---|---|
| Catálogo de parentescos | `obtener_parentescos()` → `GET BASE/parentescos` | `GET /api/pacientes/parentescos`, sin el 0 |
| Generar el Familiograma | `generar_familiograma(personas)` → `POST BASE` con `{personas}` | Alta del Paciente y `PUT`/`POST` de la Información familiar |

- **Errores:**
  - 422 del módulo → `InformacionFamiliarNoRepresentable` (subclase de `DatosInvalidos`), con los `detalles` sin el código técnico. El servicio no la propaga: la informa como `no_generado`.
  - 401, 5xx, 429 y timeout → `IntegracionNoDisponible`, por `ClienteHttpBase`.
- **Sin `opciones.reglaSospecha`.** Con síntomas, el evaluador del módulo responde 502 `EVALUADOR_NO_DISPONIBLE`, y la validación es V01 del core (D-23).
- **Reglas de deducción de vínculos:** las aplica el módulo (CONTRATO_API.md §11). El core no las duplica; muestra el mensaje del módulo.
- **Prueba de humo del 2026-12-01** (clave del Grupo 4):
  - `GET /salud` y `GET /parentescos`: 200.
  - `POST` con paciente y dos progenitores: 200, SVG.
  - Sin clave: 401. `Content-Type` incorrecto: 415. Vínculos no deducibles: 422.
  - Desde el core, `obtener_cliente("familiograma")` en modo http generó el SVG.
- **Datos personales:** el pedido contiene nombres de familiares. No se registran en el log, solo el servicio y el estado HTTP.

## 8. CDSS en el alta de Paciente (fase 06, feature 3, 2026-11-30)

Plan: `plans/features/pacientes/plan-patologia-sospechada.md`. Código: `pacientes/services.py` (`_sugerencia_cdss`). El adaptador `integraciones/cdss/` no cambia.

- **Operación usada:** `sugerir_patologias(sctids)`. El core no usa `obtener_configuracion` ni cambia la estrategia (P-28). No evalúa V01 con el CDSS (D-23).
- **Cuándo se llama:** (1) la vista previa `POST /api/pacientes/patologias-sugeridas/` y (2) el alta `POST /api/pacientes/`, que vuelve a consultar. Ambas solo con Síntomas. Con el Paciente existente no se llama.
- **Clasificación (P-19 provisorio):** `compatible=False` → `no_compatible`; compatible sin ninguna Patología en el catálogo local → `sin_coincidencias`; una → `una`; varias → `varias`. El core no reenvía el `mensaje` del CDSS ni la estrategia.
- **Mapeo a `Patologia`:** por nombre normalizado, con el código como palabra del nombre y el alias `mps1`; ante ambigüedad no se elige ninguna (`modelo_datos.md`, nota de la fase 06 feature 3). El adaptador sigue tolerando elementos como texto u objeto con `codigo`/`nombre` (GenLab P17).
- **Errores:** 503 (red, timeout, 5xx, 429, credenciales o configuración faltante) y 502 (otro 4xx), con mensaje genérico. No hay alta ni sugerencia simulada si falla (GenLab §16.1.7). Con el `.env` en `http`, la primera llamada tras inactividad puede tardar por el arranque en frío de Render (`INTEGRACION_CDSS_TIMEOUT=60`, §6).
- **Tests:** `config/test_settings.py` fuerza `stub`; los tests de la feature usan un cliente falso (`_cdss_falso`) o parchean `pacientes.services._sugerencia_cdss`. El stub devuelve Fabry solo para el SCTID `247398009` y «no compatible» para el resto.

## 9. Catálogo clínico inicial: SNOMED, CDSS y Apigen (fase 06, feature 4, 2026-12-02)

Plan: `plans/features/pacientes/plan-catalogo-clinico.md`. Guía: `docs/guias/catalogo_clinico.md`. Código: `estudios/catalogo_clinico.py` y el comando `cargar_catalogo_clinico`. Los adaptadores de `integraciones/` no cambian.

- **SNOMED.** La carga confirma cada SCTID que falta localmente con `buscar_sintomas(termino, LIMITE_MAXIMO)` y solo lo registra si SNOMED devuelve ese mismo SCTID (P-33). Reutiliza `estudios.services._registrar_sintomas_snomed`: la misma regla que el catálogo del Gerente médico. Se guardan el término preferido y la publicación que informa SNOMED, no los del archivo. La llamada va fuera de la transacción. SNOMED caído o no configurado: 503 y no se escribe ninguna relación. Con `--sin-confirmar-snomed` (solo desarrollo) no se llama.
- **Con el stub.** Un stub devuelve datos simulados que no tienen por qué incluir los SCTID reales del equipo médico: la confirmación puede fallar. Para cargar los datos reales se usa el modo `http` (por defecto para SNOMED, D-09).
- **CDSS.** No se llama al CDSS. La carga solo exige que las Patologías sembradas sigan relacionándose por nombre con el código del CDSS (`pacientes.services._patologia_local`, alias `mps1`). Se asume que los códigos reales del CDSS son los mismos de Apigen (FABRY, POMPE, MPS1, GAUCHER, ASMD): lo respaldan el stub y el alias, pero GenLab P04/P17 sigue abierto.
- **Apigen.** No se llama a Apigen: los Genes obligatorios los registra el alta del Paciente (D-30). Los códigos de Apigen se relacionan con las Patologías sembradas por `estudios.services._CODIGOS_APIGEN`.
- **Test de contrato.** `ContratoConLosMapeosDeLaSemillaTests` (`estudios/tests_catalogo_clinico.py`) falla si se renombra una Patología sembrada (D-01) y deja de coincidir con alguno de los dos mapeos.

## 10. Avisos: credenciales iniciales del Paciente (fase 06, feature 9, 2026-12-07)

Plan: `plans/features/pacientes/plan-credenciales-iniciales.md`. Código: `pacientes/services.py` (`_enviar_credenciales_iniciales`) y `notificaciones/services.py` (`avisar`). El adaptador `integraciones/avisos/` no cambia.

- **Operación usada:** `enviar_aviso` (Email 2.1.0, GenLab §13), siempre a través de `notificaciones.services.avisar`. Canal `email` (P-30). No se usa `consultar_aviso`.
- **Cuándo se llama:** una vez por alta nueva de Paciente, después del commit (`transaction.on_commit`). Con el Paciente existente no se llama.
- **Pedido:** asunto `ASUNTO_CREDENCIALES`; mensaje con el DNI (usuario) y la contraseña inicial; un destinatario (el correo del Paciente); referencia `PACIENTE-<id_usuario>`, sin DNI; `Idempotency-Key` `credenciales-paciente-<id_usuario>`.
- **Datos sensibles:** el mensaje lleva la contraseña inicial. `avisar` registra en el log solo evento, referencia y error; nunca el mensaje. El `Aviso` local guarda evento, canal, fecha y usuario, con `id_estudio` nulo.
- **Errores:** `IntegracionNoDisponible` (red, timeout, 5xx, 401/403, configuración faltante) e `IntegracionRechazada` (otro 4xx, incluido el 409 por clave reutilizada con otro contenido) hacen que `avisar` devuelva False. Un error inesperado lo captura `_enviar_credenciales_iniciales`. En ningún caso se revierte el alta ni cambia la respuesta (201); no se crea `Aviso`. No hay reintento automático: el reenvío espera la decisión del usuario.
- **Estado real:** la credencial de Avisos fue rechazada el 2026-12-06 (§6). Con el `.env` en `http`, toda alta queda sin correo de credenciales hasta tener una clave vigente.
- **Tests:** `config/test_settings.py` fuerza `stub`. `pacientes/tests_credenciales.py` usa `StubAvisos` (estado en memoria; `reiniciar()` en cada test) y simula fallas con un `Mock` de `enviar_aviso`.

## 11. Calendario oficial de feriados (D-42, 2026-12-07)

Instrucción del usuario del 2026-12-07. Plan: `plans/features/extracciones/plan-feriados-y-mapa-centros.md`.

- Fuente: el JSON-LD que usa https://www.argentina.gob.ar/feriados, uno por año: `<URL>/holidays-<año>-es.json` (`mainEntity.itemListElement[].item`: `startDate`, `name`, `additionalProperty.value` = tipo). Es un archivo público, sin clave.
- `obtener_cliente("feriados").calendario(año)` → `CalendarioAnual(anio, publicado, feriados, simulado)`. Un 404 es «año todavía no publicado», no un error; 5xx, red o formato inválido son `IntegracionNoDisponible`.
- Modo **http por defecto**, igual que SNOMED, con `INTEGRACION_FERIADOS_URL` por defecto `https://www.argentina.gob.ar/sites/default/files`. El stub (tests y sin red) no inventa feriados.
- La copia local por año vive en `extracciones.CalendarioFeriados` (migración `extracciones/0005`). Se renueva cada 24 h y, tras una falla, se espera 1 h antes de reintentar. Qué tipos bloquean y qué pasa sin datos está en `extracciones/calendario.py` (D-42).
- El comando `actualizar_feriados [--anio N ...]` fuerza la descarga. Prueba real del 2026-12-07: 2026 con 34 fechas (20 bloquean) y 2027 todavía no publicado (404).
