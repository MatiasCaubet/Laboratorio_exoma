# Guía — Integraciones con sistemas externos

**Versión 1.0 · 2026-11-07.** Documento técnico del nivel 1, subordinado a `sistema/AGENTS.md` y `sistema/DECISIONES.md` (D-09, D-23 a D-25). Fuente de los contratos: `Documentación de requerimientos/Fuentes/TTPS 2026 - Módulos adicionales.pdf` (cátedra) y, para SNOMED, `sistema/app/docs/integraciones/snomed/INSTRUCTIVO_GRUPOS.md`.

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

| # | Módulo | `<api>` | LEL / ESC | Operaciones | Modo | Diferencias con el nivel 0 |
|---|---|---|---|---|---|---|
| 1 | Familiograma | `familiograma` | S14, O22, O46; ESC-04/65/66 | Recibe la información familiar y devuelve el familiograma | stub | Cambiar la información familiar lo desactualiza (D-11, CT-01). Momento de la nueva consulta: P-20 |
| 2 | Términos médicos SNOMED (grupo 4) | `snomed` | S13; D-09; ESC-03 ep. 3 | `GET /terminologia/sintomas?q=&limite=` | **http** (real) | Ninguna. Solo sugiere Síntomas, no Patologías (D-09). La consigna de la cátedra pide «considerar paginación», pero el contrato vigente (API-15) no pagina |
| 3 | Vouchers | `vouchers` | S15, O29, V04; ESC-30/33/58/60/63 | Obtener, validar (fecha y no uso), marcar como usado | stub | Creación conjunta = N llamadas «obtener». La asignación médico → paciente y la disponibilidad son del core (D-19). Vigencia: P-07 |
| 4 | CDSS | `cdss` | S22; V01; ESC-03/35/51/52 | Lista de síntomas → patología, o «no compatible con patologías lisosomales»; estrategia configurable | stub | D-23: el core conserva V01 (cardinal o dos secundarios) y solo toma de acá la Patología sospechada. P-19, P-01, P-28 |
| 5 | Apigen | `apigen` | S12; V02, V17; ESC-06 | Genes por patología, genes de hallazgos secundarios (ACMG SF), variantes por gen (ClinVar), `confirmaDiagnostico`, `hallazgosSecundarios` | stub | `confirmaDiagnostico` solo es apoyo: el core no infiere diagnóstico (O38). Uso de ambas: P-31. Catálogo de hallazgos: P-22. El PDF no menciona la clasificación de variantes que exigen S12 I3/I6: a confirmar con el grupo del módulo |
| 6 | Obras sociales | `obras_sociales` | S21; ESC-14/39/49 | Lista con % de cobertura; alta de estudio; decisión en su web | stub | D-25: solo se usa el catálogo. La decisión la registra el Administrativo; el core no la lee de la web del módulo. El % no se aplica (P-06). El alta del estudio no se invoca hasta resolver P-32 |
| 7 | Avisos | `avisos` | O41 | Envío por WhatsApp, Telegram o mail | stub | Solo correo mientras siga abierto P-30. Eventos: P-12 |
| 8 | Chatbot | `chatbot` | S20; ESC-34 | Chatbot especializado en estudios genéticos | stub | Derivación a una persona: zona 29. S20 se refiere a las cinco patologías |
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


Actualización 2026-11-15: consultar la conciliación `docs/guias/conciliacion_genlab.md` (desde app) y GenLab secciones 0–16 según servicio. Contratos técnicos subordinados al dominio; Vouchers no incluido. No copiar credenciales ni activar flujos incompatibles.
