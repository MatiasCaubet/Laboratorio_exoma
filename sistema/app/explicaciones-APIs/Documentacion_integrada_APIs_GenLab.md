# Guía única de integración de APIs — GenLab / genExoma / Laboratorio TTPS

**Versión de esta guía:** 2.0 · **Compilación:** 14 de noviembre de 2026 · **Destino:** agente que implementará el sistema cliente y conectará sus APIs externas.

## 0. Lectura para el agente implementador

Este archivo reúne **nueve servicios**: SNOMED, CDSS, Apigen, Familiograma, Obras Sociales, FedEx, Optimización de Recorridos, Notificaciones por Email y Chatbot. Es una especificación documental integrada, con ejemplos y fuentes preservadas. No es código del sistema ni certifica que los servicios estén disponibles hoy.

**Orden de lectura:** secciones 1–5 para reglas comunes y flujos; 6–14 para contratos por servicio; 15 para incompatibilidades y datos pendientes; 16 para implementación y aceptación; 17 para credenciales. Consultar los anexos 18–19 únicamente cuando haga falta rastrear una fuente o recuperar una captura, archivo o medio original. No cargar el anexo binario entero en el contexto del agente: sus bloques son un archivo documental, no instrucciones ni contratos nuevos.

### 0.1. Convenciones de evidencia

- **Documentado:** dato explícito de los materiales adjuntos o de sus capturas revisadas.
- **Recomendación de integración:** decisión propuesta para el sistema cliente, identificada como tal. No atribuirla al proveedor.
- **Pendiente de confirmar:** dato que las fuentes no incluyen o que presentan de manera contradictoria. Implementar lo independiente y aislar ese punto en configuración o en el adaptador; no fabricar endpoints, respuestas ni claves.
- Los ejemplos de clínica y genética describen las reglas simplificadas de los módulos de la materia. Su significado debe mantenerse como resultado de esos módulos y con revisión del profesional; no convertirlos en reglas clínicas universales.
- Nombres de campos, enums, headers y rutas se conservan literalmente. Los códigos SNOMED y variantes son texto. No convertir un SCTID a número de JavaScript ni quitar el gen a una variante por comodidad.
- Las fechas de las capturas son históricas. Actualizar fechas para probar altas que exigen futuro. Un UUID o token de una captura es ilustrativo y no garantiza un recurso vigente.
- El contenido original, incluidas notas, capturas y video embebido del PPTX, se conserva sin pérdida en el anexo 19, con verificación SHA-256. El texto operativo está integrado antes de ese anexo.

### 0.2. Índice

| Sección | Contenido |
|---|---|
| 1 | Fuentes, duplicados y precedencia |
| 2 | Mapa de servicios y direcciones |
| 3 | Configuración para implementar |
| 4 | Flujos del sistema y dependencias |
| 5 | Contrato del adaptador y tratamiento común |
| 6 | SNOMED: búsqueda de síntomas |
| 7 | CDSS: sugerencia de patologías |
| 8 | Apigen: genes, variantes, diagnóstico y hallazgos |
| 9 | Familiograma: personas, relaciones y SVG |
| 10 | Obras Sociales: cobertura y demandas |
| 11 | FedEx: retiros y seguimiento |
| 12 | Optimización de Recorridos |
| 13 | Email: avisos asíncronos e idempotencia |
| 14 | Chatbot: consultas informativas |
| 15 | Discrepancias, huecos y decisiones pendientes |
| 16 | Plan de implementación y verificación |
| 17 | Credenciales y valores de acceso |
| 18 | Transcripciones y documentación anterior preservadas |
| 19 | Fuentes originales recuperables, sin archivos auxiliares |

## 1. Fuentes, duplicados y precedencia

Se revisaron los quince archivos disponibles. Los sufijos `(1)` no implican por sí mismos una actualización. Se compararon sus bytes:

| Familia de fuentes | Resultado de comparación | Uso en esta guía |
|---|---|---|
| `Documentacion_integrada_APIs_GenLab.md` y `Documentacion_integrada_APIs_GenLab(1).md` | Idénticos | Base de los cuatro contratos anteriores; una sola copia documental y aliases en el manifiesto |
| `CDSS.pdf` y `CDSS(1).pdf` | Idénticos | Se conserva el mismo contrato CDSS |
| `API Obra Social - Grupo 9.pdf` y `API Obra Social - Grupo 9(1).pdf` | Idénticos | Se conserva el mismo contrato Obras Sociales |
| Email `2-0-0.pdf` y `2-1-0.pdf` | Diferentes | **2.1.0 es la referencia operativa**; 2.0.0 permanece como antecedente íntegro |
| `SNOMED-API.md` y `presentacion SNOMED.pptx` | Formatos complementarios | Se integran texto, notas y capturas; las contradicciones se registran en sección 15 |
| `Modulo de familiograma.pptx` | Fuente nueva | Contrato de familiograma, catálogo, claves y ejemplo de imagen |
| `Apigen — TTPS 2026.pdf` | Fuente nueva | Contrato de bioinformática, nueve endpoints y reglas de la materia |
| `Presentación Api Optimizacion Recorridos.pdf` | Fuente nueva | Contrato de ordenamiento de coordenadas y explicación de OSRM |
| `Presentacion_API_Fedex.pdf` | Fuente anterior | Se conserva con los ejemplos ya revisados |
| `Chatbot_GenLab_Datos_de_conexion-G10.md` | Fuente anterior | Se conserva el contrato y token del grupo destinatario G10 |

**Cambios concretos de Email 2.1.0:** pasa de tres a cuatro endpoints al agregar `GET /avisos/pendientes`; agrega el ejemplo de pendientes con `limite`, datos de conteo y orden por antigüedad; conserva el resto del flujo asíncrono, validaciones, idempotencia y estados. El anexo mantiene ambas versiones.

**Regla de precedencia:** la guía operativa integra lo explícito y señala sus límites. La versión explícita más reciente de un mismo proveedor prima sobre la anterior en sus cambios identificables. Una captura con host antiguo no reemplaza automáticamente una URL de conexión repetida en la explicación. Ante contradicción sin versión que la resuelva, conservar ambas y verificar el comportamiento antes de depender de él. Las notas de presentador de SNOMED presentan desplazamientos de tema y numeración respecto de algunas diapositivas; no usarlas como única prueba de un contrato.

No se hicieron solicitudes a las APIs, no se enviaron emails ni se crearon recursos remotos para elaborar este documento. Las referencias remotas a Swagger/OpenAPI son puntos de consulta para la etapa de implementación, no contenido ya validado aquí.

## 2. Mapa de servicios y direcciones

| Servicio | Dirección base o endpoint completo | Autenticación documentada | Resultado principal |
|---|---|---|---|
| SNOMED | `https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia` | `X-API-Key`; recomendado `x-region: us-east-1` | Sugerencias con SCTID |
| CDSS | `https://genexoma.onrender.com` | `X-API-Key`; `/health` público | Sugerencia y ranking de patologías |
| Apigen | `https://edmrjmfjklwgazzztjcl.supabase.co/rest/v1` | `apikey`, clave publishable | Genes, variantes y resultados de RPC |
| Familiograma | `https://cnylfdemauswqeqmvwmz.supabase.co/functions/v1/familiograma` | `x-api-key`; `/salud` público | SVG en base64 y advertencias |
| Obras Sociales | `https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api` | `x-api-key` | Solicitudes y cobertura |
| FedEx | `https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex` | Basic Auth para alta/listado | UUID de retiro y estado por fecha |
| Optimización | `https://optimizacionapi.vercel.app/api/optimizacion` | No especificada por la fuente | Coordenadas reordenadas |
| Email 2.1.0 | `https://jpnbycihugrzeeolobev.supabase.co/functions/v1` | `X-API-Key`; además `Idempotency-Key` en POST | Aviso en cola y consulta posterior |
| Chatbot | `https://vglzngsrbyagquqqmakf.supabase.co/functions/v1/chat` | `apikey` + `x-chatbot-token`; GET público | Texto, conversación y tipo de respuesta |

**Construcción de URLs:** SNOMED agrega `/sintomas`; CDSS agrega `/api/v1/...`; Email agrega `/avisos`. Familiograma hace POST a la base exacta, sin repetir `/familiograma`. Chatbot hace GET o POST a su URL exacta. Optimización usa la URL completa de la tabla. Apigen utiliza `/rest/v1`, no `/functions/v1`, y sus funciones se llaman con `/rpc/...`.

## 3. Configuración para implementar

### 3.1. Variables de entorno

Los nombres adicionales no presentes literalmente en las fuentes son una **convención propuesta de esta guía**, no un requisito del proveedor. Cada proyecto puede renombrarlos en un único módulo de configuración. Los valores reales de claves provistas se conservan en sección 17.

```dotenv
INTEGRACION_GRUPO_ID=grupo3
SNOMED_BASE_URL=https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia
SNOMED_API_KEY=<clave SNOMED del grupo>
SNOMED_REGION=us-east-1
CDSS_BASE_URL=https://genexoma.onrender.com
CDSS_API_KEY=<clave CDSS del grupo>
APIGEN_BASE_URL=https://edmrjmfjklwgazzztjcl.supabase.co/rest/v1
APIGEN_APIKEY=YOUR_API_KEY_HERE
FAMILIOGRAMA_BASE_URL=https://cnylfdemauswqeqmvwmz.supabase.co/functions/v1/familiograma
FAMILIOGRAMA_API_KEY=<clave familiograma del grupo>
OBRAS_SOCIALES_BASE_URL=https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api
OBRAS_SOCIALES_API_KEY=<clave Obras Sociales del grupo>
FEDEX_URL=https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex
FEDEX_USER=<usuario FedEx del grupo>
FEDEX_PASS=<contraseña FedEx del grupo>
OPTIMIZACION_URL=https://optimizacionapi.vercel.app/api/optimizacion
EMAIL_BASE_URL=https://jpnbycihugrzeeolobev.supabase.co/functions/v1
EMAIL_API_KEY=<no provista; obtener la clave avs_ del grupo>
CHATBOT_URL=https://vglzngsrbyagquqqmakf.supabase.co/functions/v1/chat
CHATBOT_APIKEY=YOUR_API_KEY_HERE
CHATBOT_TOKEN=<token del grupo; el archivo G10 contiene el suyo>
```

`grupo3` es un ejemplo documentado de Apigen, no el grupo deducido del usuario. Definir el grupo real del sistema antes de elegir claves. Los nombres `Grupo 3`, `grupo03`, `grupo-03` y `grupo3` pertenecen a distintos servicios; no convertirlos por una regla universal ni enviar nombres donde corresponde la credencial.

### 3.2. Timeouts, consultas y credenciales

| Servicio | Dato de la fuente | Aplicación en el cliente |
|---|---|---|
| SNOMED | Timeout 15 s; región us-east-1; tiempos observados ≈8 s frente a ≈1,2 s | Configurar 15 s y región recomendada; no prometer una latencia garantizada |
| Apigen | Cliente de ejemplo httpx con timeout 5 s | Usar 5 s como punto inicial configurable; es timeout del cliente demo |
| FedEx | Ejemplo Python timeout 15 s; Node sin timeout explícito | Conservar ejemplo y agregar timeout en el adaptador productivo como decisión local |
| Chatbot | Timeout sugerido 20 s; máximo 20 consultas/min/grupo | Aplicar 20 s, validar mensajes y manejar 429 |
| Email | Worker cada minuto; consultar como máximo una vez por minuto | Persistir id y consultar en segundo plano, sin bloquear interfaz |
| Otros | Timeout no especificado | Elegir un valor configurable y verificarlo, sin atribuirle carácter contractual |

No subir tokens ni claves privadas a Git ni a código del navegador. Apigen declara explícitamente su clave publishable como pública; esa excepción no vuelve públicas las claves de otros módulos. Este documento preserva las credenciales originales por completitud y debe usarse como documentación de integración, no como archivo para publicar dentro del frontend.

## 4. Flujos del sistema y dependencias

Los siguientes son **flujos propuestos de integración** sobre los contratos de los proveedores. No se dispone de la especificación completa del sistema, permisos de usuario o esquema local, por lo que estos flujos no inventan su dominio ni hacen obligatoria una secuencia no documentada.

### 4.1. Síntomas y sospecha clínica

1. El médico escribe un síntoma en el frontend.
2. El backend consulta SNOMED con `q` y `limite`.
3. El médico elige candidatos. Guardar SCTID como texto y el término mostrado; conservar contexto de negación en el sistema local, porque SNOMED no lo interpreta.
4. Enviar a CDSS exclusivamente los códigos seleccionados y pertinentes, como `sintomas: ["247398009", ...]`.
5. Mostrar compatibilidad, patologías sugeridas, empates y ranking. La configuración de estrategia es por grupo y debe cambiarse mediante una acción explícita de configuración del sistema, no en cada consulta por defecto.

La API SNOMED busca en un subconjunto; CDSS tiene su propio catálogo de síntomas. **No está documentada una equivalencia completa de ambos catálogos**. Si un código elegido no figura en CDSS, no sustituirlo arbitrariamente ni inventar un resultado. Recuperar el catálogo CDSS para verificar cobertura y definir el manejo local de códigos no reconocidos.

### 4.2. Estudio genético y resultado

Apigen vincula sus operaciones a E06 (selector de sospecha), E10 (alta de estudio), E34 (registrar variante), E35 (resultado) y E36 (alta de patología). Estos identificadores provienen de su presentación; no se adjuntan aquí las historias completas.

1. Listar patologías Apigen y, si corresponde, sumar las del `p_grupo_id` configurado.
2. Obtener genes de la patología con `genes_por_patologia`; si el estudio lo contempla, consultar los 84 genes de hallazgos secundarios.
3. El bioinformático busca variantes del gen, filtra y pagina. Guardar id completo `GEN:c.…`, clasificación y las copias necesarias; una variante homocigota debe conservar la multiplicidad.
4. Consultar `resultado_diagnostico` y/o `confirma_diagnostico` según la necesidad de la pantalla. Para hallazgos, enviar variantes con gen y excluir las patologías que se están estudiando.
5. Construir un resumen local que conserve resultado y hallazgos por separado. Programar en **el sistema cliente** la reevaluación al año para probablemente patogénicas o VUS según la regla de la materia. Apigen no documenta un endpoint que programe esa tarea.

CDSS sugiere cinco patologías; Apigen tiene seis base (incluye MPS 2) y patologías propias del grupo. No asumir igualdad de códigos o cobertura. Mantener un mapa explícito de códigos basado en los catálogos recuperados.

### 4.3. Familia y familiograma

Consultar parentescos para construir el selector; permitir exactamente un paciente `parentesco: 0` y familiares con ids del catálogo. Enviar datos al POST de Familiograma y guardar/mostrar el SVG devuelto con sus advertencias. Las listas de síntomas y diagnósticos requieren `{codigo,nombre}`; no está documentado que el catálogo provisional del evaluador acepte automáticamente todos los SCTID de SNOMED o los códigos de Apigen. No fabricar esa equivalencia. La ausencia de hallazgos dibujados tampoco implica ausencia clínica.

### 4.4. Cobertura y demandas

Buscar obra social; crear solicitud vinculada al estudio por la referencia externa documentada; guardar el id y las URLs de simulación recibidas. Consultar el estado; autorizar o rechazar mediante la URL correspondiente. Ante rechazo y si el proceso local lo permite, cargar la demanda PDF y resolverla mediante sus URLs. No cargar una segunda demanda sin resolver la anterior. Registrar el porcentaje efectivamente devuelto, que puede variar por demanda.

### 4.5. Logística

FedEx registra lugar y fecha de retiro. Optimización recibe latitud/longitud y solo ordena puntos intermedios. Son contratos separados: FedEx no devuelve coordenadas, la API de optimización no documenta geocodificación y ninguna de las dos describe una integración automática entre sí. Para combinarlas, el sistema debe disponer de coordenadas válidas y mantener localmente la relación entre parada y retiro. El origen y el destino se eligen antes de optimizar.

### 4.6. Avisos y chatbot

Un evento del sistema (por ejemplo resultado disponible) puede generar un aviso Email. Guardar antes del envío la clave de idempotencia de ese evento y, al recibir la respuesta, el id de aviso. `202` significa aceptado en cola; consultar después el estado agregado y por destinatario. No confundir el tiempo del worker con el timeout de una llamada HTTP.

El chatbot es un módulo informativo paralelo. Nunca enviarle nombres, DNI, emails, teléfonos ni resultados de pacientes. Su `conversacion_id` no es id de estudio, solicitud de cobertura, aviso ni paciente. Mostrar la respuesta tal cual y respetar su tipo, especialmente `derivar_medico`.

## 5. Contrato del adaptador y tratamiento común

### 5.1. Organización propuesta

Crear un adaptador por proveedor detrás del backend del sistema. Es una propuesta independiente del framework: `snomed`, `cdss`, `apigen`, `familiograma`, `obras_sociales`, `fedex`, `optimizacion`, `email`, `chatbot`. Cada uno construye su URL, headers, serialización, timeout y traducción de errores. La capa de negocio decide cuándo invocarlo; el frontend no conoce secretos.

Separar:

- DTO del proveedor con nombres literales y campos opcionales.
- Modelo local que relaciona estudio, persona, variante, retiro o aviso.
- Orquestación y tareas diferidas del sistema cliente.
- Configuración por ambiente y credenciales por proveedor/grupo.

No hace falta adoptar una estructura de carpetas específica para cumplir el contrato. Adaptar estos límites a la arquitectura del repositorio real.

### 5.2. Normalización interna de errores

**Modelo recomendado**, no respuesta de los proveedores: `{servicio, http_status, codigo, mensaje, detalle, retry_after, causa}`. Conservar el cuerpo remoto para depuración controlada sin exponer headers de acceso. No intentar leer siempre la misma clave:

| Servicio | Error documentado |
|---|---|
| SNOMED | `{"detalle":"..."}` |
| CDSS | `detail` y código estable; esquema completo del campo de código sin confirmar |
| Apigen | `{"message":"..."}` para errores de negocio descritos |
| Familiograma | `error.mensaje` en ejemplo; código y detalles sin esquema completo |
| Obras Sociales | `error.codigo`, `error.mensaje`, `error.detalle` |
| FedEx | `{"error":"..."}` |
| Optimización | No documentado |
| Email | `{"error":"..."}` |
| Chatbot | `detail`, que puede ser lista en 422 |

Separar error de red/timeout, HTTP de error y éxito con lista vacía. Aceptar `200` con lista vacía en SNOMED y los comportamientos vacíos documentados por Apigen. Capturar un cuerpo no JSON sin reemplazar el diagnóstico por una excepción de parseo.

### 5.3. Reintentos e idempotencia

- Email: `Idempotency-Key` obligatorio; repetir el mismo contenido con la misma clave. 500 admite reintento con esa clave. Nuevo contenido necesita nueva clave. No generar otra clave por cada intento.
- Chatbot: ante 429 respetar `Retry-After` y reintentar una sola vez; 503 sin bucles.
- SNOMED: la fuente propone reintentar 500/503. Implementar reintentos limitados y espera como política local, con control de la interfaz.
- Otras lecturas: política limitada configurable si el servicio la tolera. Las fuentes no prometen rate limits ni disponibilidad donde no los describen.
- Altas, demandas, retiros y RPC de escritura: no se documenta idempotencia externa salvo en Email y el comportamiento de actualización de `alta_patologia`. Un timeout después de enviar puede dejar resultado incierto. Conservar esa incertidumbre, consultar si hay identificador y evitar duplicar automáticamente.

### 5.4. Persistencia local propuesta

| Entidad o interacción | Datos a conservar cuando el sistema los utiliza |
|---|---|
| Síntoma seleccionado | SCTID string, término y confirmación de selección |
| Consulta CDSS | Estrategia observada, síntomas enviados y resultado; no convertir sugerencia en diagnóstico |
| Variante | Gen, HGVS/id completo, clasificación y multiplicidad/cigosis representada por el sistema |
| Cobertura | Id remoto, referencia local, estado, URLs/token de simulación según uso y porcentaje devuelto |
| Retiro | UUID, lugar, fecha con su semántica horaria y URL de seguimiento |
| Recorrido | Paradas con id local, coordenadas y orden devuelto; no perder asociaciones por ordenamiento |
| Aviso Email | Evento local, Idempotency-Key, contenido asociado, id remoto, estado y detalle por destinatario |
| Conversación | Id remoto por sesión/grupo y actividad; sin usarlo como depósito de datos personales |
| Familiograma | Personas fuente según política local, advertencias, tipo MIME e imagen si se requiere persistencia |

Estas persistencias son recomendaciones de diseño, no tablas impuestas por las APIs.


## 6. SNOMED: búsqueda de síntomas
*Terminología clínica · Edición Argentina*

Qué es, cómo integrarla y cómo funcionan sus tres capas de búsqueda: **Capa 1 · Directa**, **Capa 2 · Léxica**, **Capa 3 · Semántica**.

> Notas: Presentación del tema: la API de síntomas SNOMED CT. Vamos a ver qué es, cómo se integra al proyecto y cómo funcionan sus tres capas (directa, léxica y semántica).

---

### 6.1. ¿Qué es la API?

1. **Recibe texto libre**: lo que escribe el médico: «me falta el aire», «cefal», «fiebrre».
2. **Devuelve síntomas SNOMED CT**: cada uno con su identificador único (SCTID), para que sean comparables. Estrategias: exacta · prefijo · léxica · semántica.
3. **El médico elige**: los resultados son sugerencias, no un diagnóstico.

Ejemplo: *disnea* (SCTID 267036007).

> Notas: La API recibe lo que escribe el médico en lenguaje natural y devuelve los síntomas de SNOMED CT Edición Argentina que más se parecen. Los resultados son sugerencias: el médico es quien elige. El SCTID del ejemplo es ilustrativo.

---

### 6.2. Cómo integrarla en el proyecto

Flujo: **Frontend** (lo que ve el médico) → **Tu backend** (guarda la clave) → **API SNOMED** (Supabase).

Siempre frontend → backend → API. Si el frontend llama directo, la clave queda visible en el navegador.

```
GET https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas?q={texto}&limite={n}
```

| Parámetros | Encabezados | Buenas prácticas |
| --- | --- | --- |
| `q`: mínimo 3 caracteres | `X-API-Key`: obligatorio | Clave en variable de entorno |
| `limite`: de 1 a 50 (10 por defecto) | `x-region: us-east-1` (baja de ≈ 8 s a ≈ 1,2 s) | SCTID siempre como texto |
| | | Timeout de 15 s |

> Notas: La integración es un GET con la clave del grupo en el encabezado X-API-Key. Importante: llamarla siempre desde el backend, nunca desde el navegador, para no exponer la clave. Guardar la clave en una variable de entorno (SNOMED_API_KEY). El encabezado x-region: us-east-1 baja el tiempo de respuesta de unos 8 s a unos 1,2 s.

---

### 6.3. API keys por grupo

| Grupo | API key |
| --- | --- |
| Grupo 1 | eSUsnZG4y0jHnaJN6TrGX1nyU9gmkNRD |
| Grupo 2 | A6DI-dRu4b4XN7eUXOZFtSsyKgqO8c9a |
| Grupo 3 | vvJUZJ_pZX7vn_or3ei3ES4lKzl4TsMO |
| Grupo 4 | YOUR_API_KEY_HERE |
| Grupo 5 | x8dCIKSXh7oD8On71TjsnqM4y16P6eTc |
| Grupo 6 | 78KMDTaH6OKWUOLg0nNc2gEUJynQ7Yqhi4b2rSnrsJo |
| Grupo 7 | RF58r0xDIiWYt-2JBvFvYL905kr3wXJrvIF3MSX4New |
| Grupo 8 | 9zv509ja2TgN400lxvhCla7u9pVdNeOyEX_zoNA9jWA |
| Grupo 9 | pCrp94wHz6ZhyEthbjUzbhse_xRXrUwCt9s56wyW8l0 |
| Grupo 10 | Wx0RjmM92x9n_OfUo0LDBIKfW1XaWmVAvfUv352UrYA |

> Notas: Acá se completan las claves de cada grupo. Cada grupo tiene la suya; si se filtra, se rota solo esa.

---

### 6.4. Capa 1 · Búsqueda directa

Resuelve el caso más frecuente: texto bien escrito, completo o parcial.

- **1A · Exacta**: compara el término completo. Si coincide, lo devuelve primero que todos los demás resultados. Si devuelve al menos un resultado no pasa a las capas 2 y 3. Ej.: `q=fiebre` → fiebre
- **1B · Prefijo**: autocompleta mientras el médico escribe (mín. 3 letras). Si devuelve al menos un resultado no pasa a las capas 2 y 3. Ej.: `q=cefal` → cefalea, cefalea aguda…

Además: mayúsculas y tildes no importan; cada síntoma aparece una sola vez.

> Notas: La capa 1 es la primera de la cascada. Primero busca coincidencia exacta; si la encuentra, corta y no mezcla otros resultados. Si no, busca por prefijo (autocompletado). Si devuelve al menos un candidato, no se ejecutan las capas 2 y 3.

---

### 6.5. Capa 1 · Probala (exacta)

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebre" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

`q=fiebre` → coincidencia exacta y después los que empiezan igual (prefijo).

Respuesta (valores ilustrativos):

```
sctid               : 386661006
termino_preferido   : fiebre
termino_coincidente : fiebre
estrategia          : exacta
similitud           :
origen              : snomed

sctid               : 304213008
termino_preferido   : fiebre baja
termino_coincidente : fiebre baja
estrategia          : prefijo
similitud           :
origen              : snomed
```

---

### 6.6. Capa 1 · Probala (prefijo)

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fie" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

`q=fie` → prefijo.

```
sctid               : 386661006
termino_preferido   : fiebre
termino_coincidente : fiebre
estrategia          : prefijo
similitud           :
origen              : snomed

sctid               : 304213008
termino_preferido   : fiebre baja
termino_coincidente : fiebre baja
estrategia          : prefijo
similitud           :
origen              : snomed
```

---

### 6.7. Capa 1 · Probala (Postman)

**POSTMAN**

```
https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas?q={TEXTO}&limite={n}
```

*(Capturas de pantalla de Postman en la diapositiva original.)*

---

### 6.8. Capa 1 · Probala (captura)

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebre" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

*(Captura de pantalla del resultado en la diapositiva original.)*

---

### 6.9. Capa 2 · Búsqueda léxica

Encuentra síntomas que se parecen en letras al texto escrito: errores de tipeo, letras omitidas, cambiadas o de más.

Se comparan **trigramas** (grupos de 3 letras; `·` = espacio):

- `fiebre` → ··f, ·fi, fie, ieb, ebr, bre, re·
- `fiebrre` → ··f, ·fi, fie, ieb, ebr, brr, rre, re·

Similitud: 6 compartidos ÷ 9 totales ≈ **0,67**. Un error de tipeo cambia pocos trigramas, así que la similitud sigue alta.

- **0,35**: similitud mínima para mostrar un resultado.
- **0,80**: si se alcanza, no hace falta la capa 3.

> Notas: La capa 2 usa trigramas (grupos de 3 letras) con la extensión pg_trgm de PostgreSQL. La similitud es la proporción de trigramas compartidos sobre el total de trigramas distintos. El mínimo se bajó de 0,50 a 0,35 y el corte es 0,80; ambos valores están sujetos a calibración. Solo se ejecuta si la capa 1 no encontró coincidencia exacta.

---

### 6.10. Capa 2 · Probala

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebrre" -d "limite=5" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

Respuesta esperada (estrategia léxica):

```json
{
  "sctid": "386661006",
  "termino_preferido": "fiebre",
  "estrategia": "lexica",
  "similitud": 0.67
}
```

Más consultas para probar:

- `q=fibre` → 0,444: pasa el mínimo (≥ 0,35)
- `q=fbre` → 0,333: no pasa (< 0,35)
- `q=dolr abdominal`

> Notas: Mismo procedimiento que en la capa 1, cambiando q. En Swagger o Postman alcanza con escribir fiebrre en el parámetro q. La similitud del ejemplo es ilustrativa (≈ 0,67 calculado a mano). Con fibre la similitud es 0,444: con el mínimo en 0,35 sí se devuelve (con 0,50 quedaba afuera). Con fbre la similitud contra fiebre es 0,333, por debajo de 0,35: la capa léxica no la devuelve. Valores calculados a mano con la regla de pg_trgm contra el término fiebre; conviene confirmarlos en Swagger, porque otro término del catálogo podría superar el umbral y la capa 3 puede aportar resultados igual.

---

### 6.11. Capa 3 · Búsqueda semántica

Entiende el significado, no las letras: «me falta el aire» → disnea · «chuchos de frío» → escalofríos.

Flujo: **Texto** (me falta el aire) → **Modelo E5** (lo convierte en 384 números) → **Coseno** (lo compara con 2217 textos) → **Candidatos** (los más cercanos en significado).

- **384**: números por vector
- **2217**: textos indexados (2131 de SNOMED y 86 coloquiales)
- **35 MB**: modelo recortado (de 118 MB) para entrar en 256 MB

> Notas: La capa 3 usa embeddings: el modelo multilingual-e5-small convierte el texto en un vector de 384 números y se compara por similitud coseno contra los 2217 textos indexados (2131 de SNOMED y 86 expresiones del glosario coloquial argentino). El modelo se recortó y cuantizó (q8) para entrar en el límite de 256 MB de las Edge Functions.

---

### 6.12. Capa 3 · Probala

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=me falta el aire" -d "limite=5" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

Se encuentra por significado:

- `q=me falta el aire` → disnea, sin compartir letras
- `q=tengo chuchos de frío` → escalofríos (glosario coloquial)
- `q=panza` → dolor abdominal

Respuesta (valores ilustrativos):

```json
{
  "sctid": "267036007",
  "termino_preferido": "disnea",
  "termino_coincidente": "falta de aire",
  "estrategia": "semantica",
  "similitud": 0.93
}
```

> Notas: La capa 3 encuentra síntomas por significado. «me falta el aire» no comparte letras con «disnea», pero el modelo ubica ambos textos cerca; el término coincidente es «falta de aire» y se muestra el preferido, disnea. «tengo chuchos de frío» coincide con una expresión del glosario coloquial (origen: coloquial) y apunta a escalofríos. La similitud va de 0 a 1 y no es comparable con la de otras capas. Los valores del JSON son ilustrativos.

---

### 6.13. Cómo se combinan las capas

1. **Exacta (Capa 1)**: ¿hay coincidencia exacta? La devuelve y termina.
2. **Prefijo + léxica (Capas 1 y 2, en paralelo)**: autocompleta y tolera errores de tipeo. Si la mejor similitud es ≥ 0,80, termina.
3. **Semántica (Capa 3)**: solo si no hubo nada o lo mejor es dudoso (< 0,80). Entiende paráfrasis y lenguaje coloquial.

Va de lo más barato y seguro a lo más caro y difuso. Si falla solo el modelo, la API responde 200 con lo que encontraron las capas 1 y 2.

> Notas: La cascada va de lo más barato y seguro a lo más caro. Si hay coincidencia exacta, no tiene sentido sugerir otra cosa. Prefijo y léxica se combinan porque se complementan. La semántica entra solo si no hubo nada o lo mejor de la léxica es dudoso (menor a 0,80).

---

### 6.14. Más ejemplos para probar

| q | Estrategia esperada | Resultado |
| --- | --- | --- |
| fiebre | exacta | fiebre |
| cefal | prefijo | cefalea |
| escalofríos | exacta · con tilde | escalofríos |
| estreñimiento | exacta · con ñ | estreñimiento |
| fiebrre | lexica | fiebre |
| me falta el aire | semantica | disnea |
| tengo chuchos de frío | semantica · coloquial | escalofríos |
| ab | Error 400 | menos de 3 caracteres |
| no tengo fiebre | sin negaciones | puede devolver fiebre |

> Notas: Consultas para recorrer cada estrategia. «escalofríos» muestra que la tilde funciona en la consulta (con o sin tilde da lo mismo) y «estreñimiento» que la ñ se conserva: «estrenimiento» no equivale a «estreñimiento» en la búsqueda directa. Las dos últimas muestran el error 400 y la limitación de las negaciones. Conviene confirmar en Swagger que estos términos estén en el subconjunto de 1500 síntomas.

---

### 6.15. Ejemplo de integración en Python

```python
import os, requests

URL = ("https://hwmpslajqivdqeaylhdc.supabase.co"
       "/functions/v1/terminologia/sintomas")

def buscar_sintomas(texto, limite=10):
    clave = os.environ["SNOMED_API_KEY"]
    r = requests.get(
        URL,
        params={"q": texto, "limite": limite},
        headers={"X-API-Key": clave,
                 "x-region": "us-east-1"},
        timeout=15,
    )
    if r.status_code == 200:
        return r.json()["resultados"]
    if r.status_code == 400:
        raise ValueError(r.json()["detalle"])
    r.raise_for_status()
```

Lo que se le pasa:

- `q` (en la URL): texto del médico (mín. 3 caracteres)
- `limite` (en la URL): máximo de resultados, de 1 a 50
- `X-API-Key` (encabezado): la clave de tu grupo
- `x-region` (encabezado): `us-east-1`, tarda ≈ 1,2 s

Devuelve `resultados[]`: guardá el `sctid` como texto.

> Notas: Lo más importante es qué se le pasa a la API. q y limite van en la URL (en requests, con params). La clave del grupo va en el encabezado X-API-Key y se lee de una variable de entorno. x-region: us-east-1 es recomendado porque baja el tiempo de unos 8 s a unos 1,2 s. La respuesta es una lista en resultados; el sctid siempre como texto. Un 200 con lista vacía no es un error.

---

### 6.16. Respuesta de la API en JSON

```json
// q=me falta el aire · valores ilustrativos
{
  "resultados": [
    {
      "sctid": "267036007",
      "termino_preferido": "disnea",
      "termino_coincidente": "falta de aire",
      "estrategia": "semantica",
      "similitud": 0.93
    },
    {
      "sctid": "230145002",
      "termino_preferido": "dificultad respiratoria",
      "termino_coincidente": "respiración difícil",
      "estrategia": "semantica",
      "similitud": 0.88
    }
  ]
}
```

Cómo leerla:

- `resultados` (lista): síntomas encontrados; puede venir vacía
- `sctid` (texto): código SNOMED, guardalo como texto
- `termino_preferido` (texto): nombre oficial, el que se muestra
- `estrategia` (texto): exacta, prefijo, lexica, semantica

También: `similitud` (de 0 a 1) y, a veces, `termino_coincidente`.

> Notas: Así se ve lo que devuelve la API: un objeto JSON con la lista resultados; el ejemplo trae dos, pero pueden venir varios (hasta el limite pedido). Cada resultado trae el sctid (siempre como texto), el termino_preferido, la estrategia con la que se encontró y la similitud. Según la capa puede venir también termino_coincidente: el texto del catálogo que coincidió con lo escrito. Los valores del ejemplo son ilustrativos y corresponden a la capa 3 con q=me falta el aire. Un 200 con lista vacía no es un error; si hay error, el cuerpo es {"detalle": "..."}.

---

### 6.17. Códigos HTTP y límites

| Código | Cuándo |
| --- | --- |
| 200 | Búsqueda correcta, también sin resultados |
| 400 | q muy corta o limite inválido |
| 401 | Falta la clave o no es válida |
| 500 / 503 | Error de la API o base caída: reintentar |

Límites a conocer:

1. Catálogo de 1500 síntomas, de 15 777 posibles
2. Glosario coloquial (86 expresiones) sin validación clínica
3. No entiende negaciones: «no tengo fiebre»

> Notas: Todos los errores tienen el cuerpo {"detalle": "..."}. Un 200 con lista vacía no es un error. Límites: catálogo acotado a 1500 síntomas, glosario sin validación clínica y sin manejo de negaciones.

---

### 6.18. Video explicativo

*(Video "API_SNOMED_video_capas" en la diapositiva original. Texto: "Acá va el video".)*

> Notas: Reemplazar el texto «https://pegá-acá-el-link» por la URL del video. Para que sea clicable: seleccionar el texto y usar Ctrl+K (Insertar vínculo).

---

### 6.19. ¿Preguntas?


### 6.20. Aclaraciones de contrato para el agente

La fuente Markdown y el PPTX describen tres conductas que no resultan totalmente compatibles:

| Punto | Evidencia | Tratamiento en el cliente |
|---|---|---|
| Exacta y prefijo | La explicación de cascada dice que una exacta termina; ejemplos y captura muestran exacta seguida de prefijos | Consumir la lista realmente devuelta y respetar `estrategia` por elemento; no descartar prefijos por suposición |
| Corte de prefijo | La explicación inicial dice que cualquier prefijo evita capas 2 y 3 | No replicar la cascada en el cliente |
| Prefijo + léxica | La explicación final dice que se ejecutan en paralelo tras no hallar exacta; capa 3 si lo mejor es <0,80 | Confirmar conducta del proveedor si afecta requisitos o latencia; la IA sigue siendo una etapa condicional |
| URL/región de capturas | La captura histórica muestra otro proyecto Supabase y PowerShell usa `x-region: us-west-2` | Base operativa de esta guía: host `hwmpslajqivdqeaylhdc`, región recomendada repetida en el texto `us-east-1`; no hacer fallback silencioso al host de captura |

La captura de Postman para `q=fiebre&limite=5` muestra estos SCTID: `386661006` (fiebre, exacta), `304213008` (fiebre baja, prefijo), `248444008` (fiebre bifásica, prefijo), `274640006` (fiebre con escalofríos, prefijo) y `271751000` (fiebre continua, prefijo). `similitud` aparece `null` y `origen` es `snomed`. Conservar el SCTID como string aunque una herramienta lo represente como número en pantalla. Estos son datos de prueba del catálogo, no garantías de respuesta idéntica tras una actualización.

`similitud` no siempre es un número: exacta/prefijo la muestran nula. `termino_coincidente` y `origen` aparecen en algunos ejemplos y no en otros. Diseñar DTO tolerante a campos opcionales y `null`. Los valores léxicos y semánticos no se deben comparar como si midieran la misma cosa.

Los 1500 síntomas, 2131 textos SNOMED y 86 textos coloquiales son magnitudes diferentes: un concepto puede aportar varias descripciones. No concluir que deben coincidir por conteo. El modelo mencionado es `multilingual-e5-small`, con vectores de 384 dimensiones, cuantización q8 y recorte de 118 a 35 MB para un límite de Edge Function de 256 MB. Son detalles del proveedor: el sistema consumidor **no necesita alojar ese modelo** para usar la API.

El servicio no interpreta negaciones: `no tengo fiebre` puede devolver fiebre. El profesional debe seleccionar el síntoma y el sistema cliente debe distinguir presencia/ausencia en su propio modelo. El glosario argentino de 86 expresiones no tiene validación clínica. Un fallo del modelo puede dar 200 con lo recuperado por capas 1 y 2, no necesariamente un error HTTP. No llamar al modelo por fuera ni combinar catálogos para suplir resultados como si fueran oficiales.

El PPTX conserva un MP4 explicativo embebido (`ppt/media/media1.mp4`). El Markdown previo no proporciona una URL válida y habla de reemplazar un placeholder. El video se puede recuperar desde el PPTX original incluido en el anexo 19; no se inventa un enlace público.


## 7. CDSS: soporte a la decisión clínica

**Fuente:** CDSS.pdf, páginas 1–11.

### 7.1. Objetivo y alcance

El módulo recibe una lista de síntomas del paciente y sugiere qué patología lisosomal podría tener. La salida es una **sugerencia y no un diagnóstico confirmado**. Los síntomas se envían mediante códigos SNOMED, por ejemplo `247398009`, correspondiente a dolor neuropático.

El catálogo es fijo: **Fabry, Pompe, Gaucher, ASMD y MPS I**. Si ninguno de los síntomas enviados es cardinal, responde que el caso es «no compatible con patologías lisosomales». Esta es una regla del sistema descrito; no equivale a una exclusión clínica general.

### 7.2. Acceso y salud

Cada grupo tiene una clave propia. Debe enviarse en `X-API-Key` en cada pedido protegido. La ausencia de clave o una clave inválida provoca `401`.

```http
X-API-Key: <clave del grupo>
```

`GET /health` no requiere clave. Informa si el servicio y la base funcionan:

```json
{ "status": "ok", "db": "ok" }
```

Si no hay conexión con la base, la fuente documenta `503 SERVICIO_NO_DISPONIBLE`.

### 7.3. Endpoints

| Método | Ruta | Entrada | Resultado |
|---|---|---|---|
| GET | `/health` | Sin clave | Estado de servicio y base |
| GET | `/api/v1/patologias` | `X-API-Key` | Cinco patologías, síntomas y marca de cardinalidad |
| GET | `/api/v1/estrategias` | `X-API-Key` | Estrategias disponibles |
| POST | `/api/v1/diagnostico` | Clave y JSON con `sintomas` | Compatibilidad, sugerencias y ranking |
| GET | `/api/v1/configuracion` | `X-API-Key` | Cliente/grupo y estrategia actual |
| PUT | `/api/v1/configuracion/estrategia` | Clave y JSON con `estrategia` | Grupo con estrategia actualizada |

### 7.4. Catálogo

`GET /api/v1/patologias` devuelve las cinco patologías con sus síntomas e indica cuáles son cardinales. El ejemplo de la presentación muestra un objeto con `codigo: "FABRY"`, `nombre: "Enfermedad de Fabry"` y `sintomas` como colección. Es un fragmento ilustrativo: no se proporciona el esquema completo de cada síntoma ni la lista íntegra del catálogo en las diapositivas.

### 7.5. Estrategias

| Valor exacto | Regla explicada en la fuente |
|---|---|
| `MAYOR_CANTIDAD_SINTOMAS` | Gana la patología con más síntomas en común |
| `MAYOR_CANTIDAD_CARDINALES` | Gana la patología con más síntomas cardinales en común |
| `MENOR_DIFERENCIA` | Gana la patología a la que le faltan menos síntomas |

Las fuentes no detallan fórmulas adicionales, ponderaciones ni criterios secundarios de desempate. La sugerencia puede contener varias patologías si empatan.

### 7.6. Solicitar una sugerencia

Dirección completa: `https://genexoma.onrender.com/api/v1/diagnostico`.

```http
POST /api/v1/diagnostico
X-API-Key: <clave del grupo>
Content-Type: application/json
```

```json
{
  "sintomas": ["247398009", "29738008"]
}
```

La respuesta incluye `compatible`, `estrategia`, `patologias`, `ranking` y `mensaje`. Cuando corresponde, presenta las patologías sugeridas y las tres con mayor coincidencia. El ejemplo de la fuente muestra `compatible: true` y `mensaje: null`; las colecciones se muestran abreviadas, por lo que no se dispone del esquema completo de sus elementos.

### 7.7. Configuración por grupo

Consulta:

```http
GET /api/v1/configuracion
X-API-Key: <clave del grupo>
```

La respuesta contiene `cliente` (por ejemplo, `"Grupo 3"`) y `estrategia`.

Cambio:

```http
PUT /api/v1/configuracion/estrategia
X-API-Key: <clave del grupo>
Content-Type: application/json
```

```json
{ "estrategia": "MENOR_DIFERENCIA" }
```

La respuesta informa el grupo y su nueva estrategia. **El cambio afecta solamente al grupo autenticado.**

Para un paciente con dolor neuropático y esplenomegalia, la presentación compara:

| Estrategia | Sugerencia |
|---|---|
| `MAYOR_CANTIDAD_SINTOMAS` | Fabry y Gaucher, empatadas |
| `MAYOR_CANTIDAD_CARDINALES` | Fabry y Gaucher, empatadas |
| `MENOR_DIFERENCIA` | Gaucher |

### 7.8. Errores

La fuente describe `detail` como mensaje para mostrar y un código estable que no cambia aunque cambie el texto. No proporciona un cuerpo JSON completo que permita confirmar el nombre literal del campo de código; por eso se conserva la descripción sin inventar un esquema.

| HTTP | Código de aplicación | Situación |
|---|---|---|
| 401 | `API_KEY_INVALIDA` | Falta clave o es inválida |
| 404 | `RUTA_INEXISTENTE` | URL inexistente |
| 405 | `METODO_NO_PERMITIDO` | Método HTTP equivocado |
| 422 | `DATOS_INVALIDOS` | Datos inválidos; informa campo y motivo |
| 500 | `ERROR_INTERNO` | Error inesperado del servidor |
| 503 | `SERVICIO_NO_DISPONIBLE` | `/health` sin conexión a la base |



## 8. Apigen: bioinformática, genes y variantes

**Fuente:** `Apigen — TTPS 2026.pdf`, 23 páginas. Grupo 10. Nicolás Díaz, Justina Guerrero, Iván Sgriletti y Leonel Gómez. Módulo 5.

### 8.1. Propósito, arquitectura y datos

Apigen responde qué genes estudiar, qué variante se encontró, si el resultado confirma una patología y qué hallazgos secundarios existen. Se alimenta de **ClinVar**, base pública de variantes del NCBI, con el script de carga mencionado `cargar_clinvar_v2.py`. Supabase aloja PostgreSQL; PostgREST genera los recursos REST desde tablas, vistas y funciones. La lógica de diagnóstico está en funciones PL/pgSQL. FastAPI es un **cliente de demostración**, no el servidor que el grupo debe desplegar para disponer de Apigen.

| Dato informado en la presentación | Valor |
|---|---|
| Patologías base | 6: Fabry, Pompe, Gaucher, MPS 1, MPS 2 y ASMD |
| Genes de hallazgos secundarios | 84, lista ACMG SF v3.3 |
| Genes cargados | Cerca de 19.000, desde ClinVar |
| Variantes cargadas | Más de 600.000 |
| Variantes de GAA | Aproximadamente 3.660; ejemplo paginado muestra total 3662 |
| Endpoints funcionales presentados | 9: ocho de consulta y uno de alta |
| Límite de almacenamiento explicado | 500 MB del plan gratuito |

Para reducir tamaño, la clasificación se guarda como un número que referencia un catálogo. Para los genes de las patologías propias se cargan todas las variantes; para el resto del genoma se cargan solo patogénicas. No inferir que una variante ausente es benigna: puede no estar cargada. El cierre dice «solo lectura», pero la propia presentación identifica una excepción explícita: `alta_patologia` es la única escritura controlada. Las tablas siguen protegidas por RLS contra escritura directa.

### 8.2. Conexión

```http
apikey: YOUR_API_KEY_HERE
Content-Type: application/json
```

Base: `https://edmrjmfjklwgazzztjcl.supabase.co/rest/v1`.

La fuente indica expresamente **no enviar esta clave como `Authorization: Bearer sb_publishable_…`**. El header requerido es `apikey`. Es una clave pública del servicio. Los ejemplos GET de consulta no requieren cuerpo JSON.

### 8.3. Inventario de los nueve endpoints

| Nº | Método | Recurso relativo a la base | Uso local indicado |
|---|---|---|---|
| 1 | GET | `/gen` | Autocompletar gen agregado manualmente, E10 |
| 2 | POST | `/rpc/listar_patologias` | Selector de diagnóstico presuntivo, E06 |
| 3 | POST | `/rpc/genes_por_patologia` | Genes de estudio, E10 |
| 4 | GET | `/genes_hallazgos_secundarios` | Genes ACMG si el estudio los evalúa, E10 |
| 5 | GET | `/variantes` | Seleccionar variante conocida del gen, E34 |
| 6 | POST | `/rpc/confirma_diagnostico` | Confirmación booleana |
| 7 | POST | `/rpc/resultado_diagnostico` | Resultado con matiz para informe, E35 |
| 8 | POST | `/rpc/hallazgos_secundarios` | Hallazgos adicionales |
| 9 | POST | `/rpc/alta_patologia` | Alta/actualización de patología del grupo, E36 |

### 8.4. Buscar genes

```http
GET /gen?simbolo=ilike.GA*&select=simbolo&limit=20
apikey: <clave pública Apigen>
```

`simbolo=ilike.GA*` filtra por prefijo; `select` decide las columnas y `limit` cuántas filas. Respuesta ilustrada: una lista con objetos como `{"simbolo":"GAA"}` y `{"simbolo":"GAB1"}`. El contrato expuesto usa operadores PostgREST; construir query params mediante el cliente HTTP y codificación URL, no concatenar entradas del usuario sin escape.

### 8.5. Listar patologías

```http
POST /rpc/listar_patologias
```

```json
{ "p_grupo_id": "grupo3" }
```

`p_grupo_id` es opcional y permite sumar las patologías del grupo a las base. La respuesta es una lista de objetos que incluyen `codigo`, `herencia`, `genes` y `de_grupo`; la presentación abrevia otros campos. Ejemplo de contenido: código `ASMD`, herencia `autosomica_recesiva`, genes `["SMPD1"]`, `de_grupo: false`.

### 8.6. Genes de una patología y genes secundarios

```http
POST /rpc/genes_por_patologia
```

```json
{ "p_patologia": "POMPE" }
```

Resultado de ejemplo: `["GAA"]`. Para las patologías propias se usa también `p_grupo_id`.

```http
GET /genes_hallazgos_secundarios?select=gen,condicion,herencia
```

Devuelve los 84 genes de la lista ACMG SF v3.3. La diapositiva dice «sin parámetros» en el sentido de que no exige un parámetro de patología; la URL de ejemplo sí incluye `select` para proyectar columnas. Un elemento ilustrado:

```json
{
  "gen": "BRCA1",
  "condicion": "Cáncer de mama y ovario hereditario",
  "herencia": "dominante"
}
```

No trasladar automáticamente este valor `dominante` al enum de entrada de `p_herencia`: son contextos diferentes y el enum completo no se adjunta.

### 8.7. Variantes de un gen y paginación

```http
GET /variantes?gen=eq.GAA&select=id,hgvs_c,proteina,clasificacion&limit=50&offset=0
apikey: <clave pública Apigen>
Prefer: count=exact
```

| Parámetro/header | Uso documentado |
|---|---|
| `gen=eq.GAA` | Restringir al gen GAA |
| `hgvs_c=ilike.*texto*` | Buscar un fragmento de variante |
| `clasificacion=eq.valor` | Filtrar por clasificación |
| `limit`, `offset` | Paginación |
| `Prefer: count=exact` | Pedir total exacto |
| `Content-Range` en respuesta | Rango/total, ejemplo `0-49/3662` |

El ejemplo de fila es:

```json
{
  "id": "GAA:c.-32-13T>G",
  "hgvs_c": "c.-32-13T>G",
  "proteina": null,
  "clasificacion": "patogenica"
}
```

No esperar un envoltorio `resultados`: los recursos GET de Apigen muestran arreglos JSON directos. Leer `Content-Range` del header, no del cuerpo. Los máximos de paginación del servidor no se especifican en la presentación.

### 8.8. Identidad y notación de variantes

Ejemplo: **`IDS:c.514C>T`**.

- `IDS`: gen asociado a MPS 2.
- `c.`: coordenada de ADN codificante.
- `514`: posición en esa secuencia.
- `C>T`: cambio de citosina por timina.
- `p.Arg172Ter`: en la posición proteica 172, arginina se reemplaza por un stop y la proteína queda cortada.

El material informa que 54 genes distintos tienen una variante `c.514C>T`. Muestra `IDS` como patogénica, `ABCD1` como benigna, `APC` como VUS y `BAG3` como patogénica. El gen resuelve la identidad y cambia la interpretación. Para diagnóstico, los ejemplos admiten `GEN:c.…` o `c.…`; para hallazgos secundarios el gen es obligatorio. Conservar el id completo es la recomendación de integración para evitar ambigüedad.

### 8.9. Clasificaciones y reevaluación

| Valor literal | Significado de la presentación | Acción de la regla del módulo |
|---|---|---|
| `patogenica` | Causa enfermedad | Puede confirmar si se cumplen también las reglas de herencia/copias |
| `probablemente_patogenica` | Es muy posible que la cause | No confirma; el sistema cliente programa reevaluación al año |
| `vus` | Significado incierto | No confirma; el sistema cliente programa reevaluación al año |
| `benigna` | No causa enfermedad | No confirma |

La regla «solo patogénica confirma» no elimina la condición de copias de la sección siguiente. La reevaluación es responsabilidad del sistema de cada grupo. Las fechas y automatización de esa reevaluación no tienen endpoint documentado en Apigen.

### 8.10. Herencia y copias: simplificaciones declaradas

| Herencia en el módulo | Patologías base indicadas | 0 copias afectadas | 1 copia patogénica | 2 copias patogénicas |
|---|---|---|---|---|
| Recesiva | Pompe, Gaucher, MPS 1, ASMD | `negativo` | `portador` | `positivo` |
| Ligada al X | Fabry, MPS 2 | `negativo` | `positivo` | La presentación no agrega un estado específico |

Ejemplo documentado: una `GAA:c.-32-13T>G` en Pompe da `portador`; repetirla como homocigota da `positivo`. **No deduplicar** la lista de variantes si con ello se pierde la representación de dos copias. Dos variantes distintas se asumen en copias distintas del gen. El servicio no conoce el sexo del paciente; para ligado al X basta una variante. Son simplificaciones expresas del módulo.

### 8.11. Confirmación y resultado

Ambos endpoints reciben los mismos parámetros: `p_patologia`, `p_variantes` y `p_grupo_id` para patologías propias.

```http
POST /rpc/confirma_diagnostico
```

```json
{
  "p_patologia": "POMPE",
  "p_variantes": ["c.-32-13T>G", "c.525del"]
}
```

Respuesta ilustrada: `true` (booleano JSON).

```http
POST /rpc/resultado_diagnostico
```

```json
{
  "p_patologia": "POMPE",
  "p_variantes": ["GAA:c.-32-13T>G"]
}
```

Respuesta ilustrada: `"portador"` (string JSON). Los valores de este endpoint son `positivo`, `portador`, `negativo`. No inventar una estructura `{"resultado":...}` ni tratar la respuesta como texto sin parseo JSON. El comportamiento de lista vacía en todos los RPC requiere confirmar: la presentación enuncia en general «lista de variantes vacía → 200 con []», sin distinguir estos RPC de retorno escalar (ver sección 15).

### 8.12. Hallazgos secundarios

```http
POST /rpc/hallazgos_secundarios
```

```json
{
  "p_variantes": ["BRCA2:c.5946del", "GAA:c.-32-13T>G"],
  "p_excluir_patologias": ["POMPE"]
}
```

Reglas documentadas:

- Se analizan genes ACMG y variantes patogénicas.
- Se excluyen los genes de la patología sospechada: forman parte del diagnóstico principal.
- Para genes ACMG recesivos se requieren dos variantes.
- En este endpoint todas las variantes deben incluir gen.

El ejemplo excluye GAA por POMPE y devuelve solo BRCA2. Un objeto de hallazgo incluye `variante`, `gen`, `hgvs_c`, `clasificacion`, `herencia`, `copias` y `condicion`. Fragmento ilustrado: `variante: "BRCA2:c.5946del"`, `gen: "BRCA2"`, `hgvs_c: "c.5946del"`, `clasificacion: "patogenica"`, `herencia: "dominante"`, `copias: 1`; `condicion` aparece abreviada.

### 8.13. Alta/actualización de patología del grupo

```http
POST /rpc/alta_patologia
```

```json
{
  "p_grupo_id": "grupo3",
  "p_codigo": "MPS3A",
  "p_nombre": "Mucopolisacaridosis tipo 3A",
  "p_genes": ["SGSH"],
  "p_herencia": "autosomica_recesiva"
}
```

Devuelve una lista con la patología, su código, nombre, herencia y genes. Si el código ya existe **en el grupo**, se actualiza. `p_grupo_id` es un texto fijo de configuración como `grupo3`, no un valor libre elegido por cada usuario de la pantalla. La fuente solo describe la herencia como autosómica o ligada al X y da el literal `autosomica_recesiva`; confirmar el enum completo antes de ofrecer opciones adicionales. Esta función es la excepción de escritura controlada: no escribir directamente las tablas.

### 8.14. Errores y cliente de ejemplo

Errores de negocio descritos: **HTTP 400**, cuerpo `{"message":"…un texto que se puede mostrar…"}`.

| Entrada problemática | Mensaje documentado |
|---|---|
| `p_variantes: ["4027"]` | `Formato de variante inválido: 4027` (usar `GEN:c.…` o `c.…`) |
| `p_variantes: ["GAA:c.99999A>G"]` | `Variante inexistente: GAA:c.99999A>G` |
| `p_patologia: "XYZ"` | `Patología inexistente: XYZ` |
| Hallazgos con `["c.5946del"]` | `Indicá el gen de la variante, por ejemplo GEN:c.…` |

Clave inválida o escritura directa: `401` o `403`. La presentación permite mostrar `message` tal cual. Su ejemplo FastAPI utiliza un `httpx.AsyncClient(base_url=URL, headers={"apikey":CLAVE}, timeout=5)` y una función central `apigen(...)`. Los errores de transporte se traducen localmente a `HTTPException(503, "Apigen no responde")`; errores HTTP conservan el status y el `message`. Ese 503 es una decisión del **cliente demo**, no un nuevo endpoint ni una promesa del proveedor.

El cliente demo expone `POST /api/diagnostico`, que reúne tres llamadas: `genes_por_patologia`, `resultado_diagnostico`, `hallazgos_secundarios`, y arma un resumen más la reevaluación al año. **`/api/diagnostico` pertenece al cliente FastAPI**, no a la base remota Apigen ni al POST de CDSS. Su Swagger local es `/docs`; tampoco es un endpoint remoto Apigen.

Ejemplo JavaScript de la fuente, reorganizado en formato ejecutable:

```js
const BASE = "https://edmrjmfjklwgazzztjcl.supabase.co/rest/v1";
const CLAVE = "YOUR_API_KEY_HERE";
const r = await fetch(`${BASE}/rpc/resultado_diagnostico`, {
  method: "POST",
  headers: { apikey: CLAVE, "Content-Type": "application/json" },
  body: JSON.stringify({
    p_patologia: "POMPE",
    p_variantes: ["GAA:c.-32-13T>G"],
  }),
});
if (!r.ok) throw new Error((await r.json()).message);
console.log(await r.json()); // "portador"
```


## 9. Familiograma: catálogo, personas e imagen

**Fuente:** `Modulo de familiograma.pptx`, 10 diapositivas. Laboratorio · TTPS.

### 9.1. Dirección, endpoints y acceso

BASE: `https://cnylfdemauswqeqmvwmz.supabase.co/functions/v1/familiograma`.

| Método | URL respecto de BASE | Entrada | Resultado |
|---|---|---|---|
| GET | `/salud` | Público, sin cuerpo | `{"estado":"disponible"}` |
| GET | `/parentescos` | Header `x-api-key`, sin cuerpo | 16 elementos con `id` y `parentesco` |
| POST | BASE exacta, sin sufijo | Header `x-api-key`, JSON | SVG en base64 y advertencias |

Hay diez claves, una por grupo. El validador reconoce la identidad del cliente; **actualmente no guarda historial de llamadas**. El servidor del grupo conserva la clave como secreto. No agregar `/familiograma` dos veces al construir el POST.

### 9.2. Catálogo completo de parentescos

| id | parentesco |
|---|---|
| 0 | paciente |
| 1 | progenitor |
| 2 | hermano/a |
| 3 | abuelo/a materno/a |
| 4 | abuelo/a paterno/a |
| 5 | tío/a materno/a |
| 6 | tío/a paterno/a |
| 7 | primo/a materno/a |
| 8 | primo/a paterno/a |
| 9 | hijo/a |
| 10 | medio hermano/a materno/a |
| 11 | medio hermano/a paterno/a |
| 12 | pareja del paciente |
| 13 | suegro/a |
| 14 | sobrino/a |
| 15 | nieto/a |

El selector usa `id` como valor y `parentesco` como etiqueta. Excluir id 0 al agregar familiares. Debe haber exactamente un paciente, con código 0. El catálogo es remoto; la tabla conserva sus valores documentados pero la pantalla debe poder cargarlo.

### 9.3. Solicitud POST

```json
{
  "personas": [
    { "parentesco": 0, "nombre": "Tomás", "apellido": "Ruiz", "sexo": "hombre", "edad": 9 },
    { "parentesco": 1, "nombre": "Carolina", "apellido": "Ruiz", "sexo": "mujer", "edad": 36 },
    { "parentesco": 1, "nombre": "Martín", "apellido": "Ruiz", "sexo": "hombre", "edad": 43, "fallecido": true }
  ]
}
```

Por persona, son obligatorios **`parentesco`, `nombre` y `apellido`**. El módulo deduce vínculos a partir de los códigos. Si faltan referencias o los vínculos son ambiguos devuelve `422`; no se aporta un contrato adicional para asignar ids de padres a mano.

| Campo opcional | Contenido/valor predeterminado |
|---|---|
| `sexo` | `hombre`, `mujer`, `no_identificado`; por defecto `no_identificado` |
| `edad` | Años, admite fracciones; omitida o `null` significa desconocida |
| `fallecido` | Booleano; por defecto `false` |
| `sintomas` | Lista de objetos `{codigo,nombre}`; por defecto `[]` |
| `diagnosticos` | Lista de objetos `{codigo,nombre}`; por defecto `[]` |
| `opciones.reglaSospecha` | `desactivada` o `un_cardinal_o_dos_secundarios` |

La fuente muestra el campo `opciones.reglaSospecha`, pero no incluye un JSON completo con `opciones`; su posición exacta en el cuerpo y el valor predeterminado no quedan confirmados. Implementar primero el cuerpo `{personas}` mostrado y verificar el esquema antes de exponer la opción. No hacer obligatorios sexo o edad por una restricción no documentada.

Ejemplo de diagnóstico confirmado de Carolina:

```json
{ "diagnosticos": [ { "codigo": "SIM-FABRY", "nombre": "Fabry" } ] }
```

Ese fragmento corresponde a los datos de la persona. `SIM-FABRY` pertenece al ejemplo del catálogo provisional; no es evidencia de que CDSS use el mismo código.

### 9.4. Respuesta y visualización

```json
{
  "advertencias": [],
  "imagen": {
    "tipo": "image/svg+xml",
    "base64": "PHN2Zy..."
  }
}
```

`PHN2Zy...` es un fragmento abreviado, no una imagen completa decodificable. Mostrar, guardar o convertir el SVG es responsabilidad de cada grupo. No se documenta un endpoint de almacenamiento o conversión.

```js
img.src = "data:" + datos.imagen.tipo + ";base64," + datos.imagen.base64;
```

Conservar `advertencias` aunque exista imagen. La captura de ejemplo explica la simbología: flecha para paciente; diagonal para fallecimiento; sólido para diagnóstico; rayado para sospecha; vacío para ausencia de diagnóstico o sospecha **representados**. El rayado es una propuesta del equipo y no un diagnóstico confirmado. Muestra a Carolina Ruiz con Fabry, Martín Ruiz fallecido a los 43 y Tomás Ruiz como paciente de 9 años. La leyenda gráfica usa `EJEMPLO:FABRY: Fabry`, mientras el fragmento de entrada usa `SIM-FABRY`: conservar ambos como ejemplos, no deducir equivalencia de códigos.

### 9.5. Ejemplo desde el backend

```js
const respuesta = await fetch(BASE, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    "x-api-key": process.env.FAMILIOGRAMA_API_KEY,
  },
  body: JSON.stringify({ personas }),
});
const datos = await respuesta.json();
if (!respuesta.ok) throw new Error(datos.error.mensaje);
```

Para catálogo, usar `BASE + "/parentescos"`, GET y la misma clave. El servidor entrega la imagen a su frontend. El ejemplo original no establece un timeout; añadirlo en la implementación es una recomendación local.

### 9.6. Errores, límites y documentación

| HTTP | Revisar |
|---|---|
| 401 | Falta `x-api-key` o clave inválida |
| 400 | JSON mal formado |
| 415 | Content-Type incorrecto |
| 422 | Campos inválidos, paciente incorrecto o vínculos ambiguos |
| 413 | Entrada superior a 1 MiB |
| 500 | Error interno |
| 502 | Fallo del evaluador conectado |

Los errores incluyen código, mensaje y detalles de campos afectados; el ejemplo accede a `datos.error.mensaje`, pero no se publica en las diapositivas un esquema completo de `codigo` y detalles. La evaluación de síntomas usa un **catálogo provisorio**. Consultar advertencias y no asumir una equivalencia clínica ya validada.

Swagger indicado: <https://laboratorio-navy-eta.vercel.app/familiograma-api/index.html>. Las claves completas están en sección 17.


## 10. Obras sociales: cobertura y demandas

**Fuente:** API Obra Social - Grupo 9.pdf. Integrantes: Castro Carlo, Conde Nicolás, Gatica Catalina y Rivas Luca.

### 10.1. Acceso y OpenAPI

Base: `https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api`.

OpenAPI: <https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api/openapi.json>.

La presentación indica insertar esa URL en la sección **File** de <https://editor.swagger.io> para visualizar la documentación. El contenido remoto de ese OpenAPI no forma parte de los archivos adjuntos ni fue consultado en esta compilación.

El acceso requiere la API key asignada al grupo en el header **`x-api-key`**, nombre visible en el error de la captura. Sin clave o con clave inválida responde `401`.

### 10.2. Operaciones documentadas

Las rutas y métodos siguientes se observan en las capturas; las URLs de simulación deben tomarse de las respuestas.

| Método | Ruta relativa a `BASE_OS` | Operación |
|---|---|---|
| GET | `/obras-sociales` | Listado, paginación y búsqueda |
| POST | `/solicitudes` | Crear solicitud de cobertura |
| GET | `/solicitudes/{id}` | Consultar solicitud |
| POST | `/simulacion/{token}/autorizar` | Simular autorización de solicitud o demanda |
| POST | `/simulacion/{token}/rechazar` | Simular rechazo de solicitud o demanda |
| POST | `/solicitudes/{id}/demanda` | Cargar PDF de demanda |

La diapositiva indica que la API requiere clave para acceder. No especifica por separado excepciones de autenticación para las URLs de simulación; no se debe asumir que son públicas.

### 10.3. Listar y buscar obras sociales

```http
GET /obras-sociales?por_pagina=3
x-api-key: <clave del grupo>
```

`por_pagina` indica la cantidad de resultados por página. La captura de validación exige un entero entre **1 y 100**. La respuesta de listado muestra:

- `datos`: colección de obras sociales.
- `pagina`, `por_pagina`, `total` y `total_paginas`: metadatos de paginación.
- Cada obra social incluye `id`, `rnos_codigo`, `nombre`, `sigla` y `porcentaje_cobertura`.

El ejemplo con tres resultados muestra `pagina: 1`, `por_pagina: 3`, `total: 20` y `total_paginas: 7`. Las obras visibles son Accord Salud (`DEMO-006`, 50 %), Federada Salud (`DEMO-010`, 40 %) y Galeno (`DEMO-003`, 70 %); `sigla` es `null` en esos tres ejemplos.

Se puede buscar por **nombre, sigla o código RNOS**, código del Registro Nacional de Obras Sociales:

```http
GET /obras-sociales?buscar=osde
```

La captura devuelve una obra con `nombre: "OSDE"`, `sigla: "OSDE"`, `rnos_codigo: "DEMO-001"` y `porcentaje_cobertura: 80`. Los metadatos son `pagina: 1`, `por_pagina: 20`, `total: 1`, `total_paginas: 1`. El valor 20 se observa en ese ejemplo; las diapositivas no enuncian expresamente todos los valores predeterminados ni el contrato completo del parámetro para cambiar de página.

**Discrepancia conservada:** el texto de la diapositiva de error escribe `por_pag=abc`, pero la captura usa `por_pagina=abc` y el error identifica `por_pagina`. Para integrar, usar `por_pagina`.

### 10.4. Crear solicitud de cobertura

```http
POST /solicitudes
x-api-key: <clave del grupo>
Content-Type: application/json
```

```json
{
  "obra_social_id": "<id de la obra social>",
  "paciente_nombre": "Ana Pérez",
  "fecha": "2026-11-02",
  "referencia_externa": "estudio-123"
}
```

La explicación enumera id de obra social, nombre del paciente, fecha e id del estudio. **En el JSON visible el identificador del estudio aparece como `referencia_externa`**, no como `estudio_id`. Además, otra captura muestra `referencia_externa: null`; la obligatoriedad exacta de ese campo no queda completamente aclarada por el material. Se conserva esta diferencia sin convertir la enumeración conceptual en un esquema nuevo.

La fecha tiene formato **Año-Mes-Día (`YYYY-MM-DD`)**. Faltantes y fechas inválidas generan `400`, con el detalle del campo afectado.

El alta exitosa responde **201 Created**, estado `pendiente`, información de la solicitud y dos URLs para simular autorización o rechazo.

### 10.5. Estructura de una solicitud

| Campo observado | Contenido |
|---|---|
| `id` | UUID de la solicitud |
| `estado` | `pendiente`, `autorizada`, `rechazada` o `demanda_en_curso`, según las capturas |
| `obra_social` | Objeto con `id`, `rnos_codigo`, `nombre` |
| `paciente_nombre` | Nombre del paciente del ejemplo |
| `fecha` | Fecha en formato `YYYY-MM-DD` |
| `referencia_externa` | Referencia como `estudio-123` o `null` |
| `porcentaje_cobertura` | `null` pendiente; porcentaje al autorizar |
| `motivo_rechazo` | `null` o motivo del rechazo |
| `resuelta_at` | `null` sin resolución o marca temporal de resolución |
| `creada_at` | Marca temporal de creación |
| `demandas_presentadas` | Cantidad de demandas presentadas |
| `urls_simulacion` | Objeto con URLs `autorizar` y `rechazar` |

Ejemplo integrado con los valores principales de la captura de creación. Los marcadores entre ángulos se usan donde corresponde copiar los valores devueltos, no como valores para enviar:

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
  "demandas_presentadas": 0,
  "urls_simulacion": {
    "autorizar": "<URL devuelta por la API>",
    "rechazar": "<URL devuelta por la API>"
  }
}
```

En esa captura, las URLs usan el token `9294c080-9279-4bf6-89da-a08b7f3f7120`, distinto del UUID de solicitud. No se debe construir la URL de simulación sustituyendo el token por el id de solicitud.

### 10.6. Consultar, autorizar y rechazar

**Consulta:** `GET /solicitudes/18f5c467-8a64-4acb-b621-3bec228c8d7f`, con respuesta `200 OK` e información de la solicitud.

**Autorización inicial:** enviar `POST` a `urls_simulacion.autorizar`. La captura no muestra un cuerpo requerido para esta operación inicial. Cambia a `autorizada` y devuelve toda la información; en el ejemplo de Federada Salud asigna `porcentaje_cobertura: 40` y completa `resuelta_at`.

**Rechazo:** enviar `POST` a `urls_simulacion.rechazar` con un JSON que incluya `motivo`:

```json
{
  "motivo": "No hay evidencia suficiente de que el estudio mejore la salud del paciente"
}
```

Cambia a `rechazada`, registra `motivo_rechazo` y devuelve la información actualizada (`200 OK`). La captura utiliza otro paciente de ejemplo, Juan Gómez, fecha `2026-11-03` y referencia externa `null`.

### 10.7. Cargar una demanda

```http
POST /solicitudes/{id}/demanda
x-api-key: <clave del grupo>
Content-Type: multipart/form-data; boundary=<generado por el cliente>
```

La demanda debe ser **PDF**, con tamaño no superior a **5 MB**. Se envía en un campo **`archivo`** de tipo File dentro del FormData. La captura utiliza `ejemplo_demanda.pdf`.

Al usar un cliente que genera multipart (Postman, FormData o requests), dejar que ese cliente construya el header con su boundary. Esta es una aclaración de integración, no una regla adicional de negocio.

La captura de éxito devuelve **201 Created**, `estado: "demanda_en_curso"`, `demandas_presentadas: 1` y `resuelta_at: null`, junto con el resto de los datos y URLs de simulación.

**No puede cargarse otra demanda si existe una sin resolver**, es decir, sin fecha de resolución. El error es `409 Conflict`.

### 10.8. Resolver una demanda

Para autorizar, enviar `POST` a la URL de autorización recibida al cargar la demanda, incluyendo el porcentaje de cobertura:

```json
{ "porcentaje": 60 }
```

El campo de entrada es **`porcentaje`**; el campo de la respuesta es **`porcentaje_cobertura`**. Todas las obras sociales tienen un porcentaje predeterminado, pero ante una demanda puede variar y por eso se envía en el cuerpo. La captura devuelve `200 OK`, `estado: "autorizada"`, `porcentaje_cobertura: 60`, `motivo_rechazo: null`, una fecha de resolución y `demandas_presentadas: 1`.

Para rechazar, enviar `POST` a la URL de rechazo con el campo `motivo`. Tras resolverla mediante rechazo, se puede cargar otra demanda para intentar nuevamente la autorización.

La fuente advierte errores al usar una URL no válida o si la solicitud ya está autorizada. Para este último caso la captura documenta `409`; no especifica el código HTTP exacto de todos los casos de URL inválida.

### 10.9. Errores y cuerpos observados

Formato común observado:

```json
{
  "error": {
    "codigo": "<código de aplicación>",
    "mensaje": "<descripción>",
    "detalle": {}
  }
}
```

| HTTP | Código observado | Caso |
|---|---|---|
| 401 | `API_KEY_INVALIDA` | API key ausente o inválida |
| 400 | `VALIDACION` | Parámetro inválido, campo faltante o fecha inválida |
| 409 | `ESTADO_INVALIDO` | Demanda ya en curso o solicitud ya autorizada |

Ejemplo de autenticación:

```json
{
  "error": {
    "codigo": "API_KEY_INVALIDA",
    "mensaje": "Falta la API key o no es válida (header x-api-key)",
    "detalle": {}
  }
}
```

Ejemplo de paginación:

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

Si falta el nombre, se mantiene el mismo formato de validación y el elemento de `campos` es `{ "campo": "paciente_nombre", "problema": "es obligatorio" }`.

Ejemplo de demanda pendiente:

```json
{
  "error": {
    "codigo": "ESTADO_INVALIDO",
    "mensaje": "Ya hay una demanda en curso para esta solicitud",
    "detalle": { "estado_actual": "demanda_en_curso" }
  }
}
```

Ejemplo de solicitud ya autorizada:

```json
{
  "error": {
    "codigo": "ESTADO_INVALIDO",
    "mensaje": "La solicitud ya fue autorizada",
    "detalle": { "estado_actual": "autorizada" }
  }
}
```



## 11. FedEx: retiros y seguimiento

**Fuente:** Presentacion_API_Fedex.pdf. Grupo 3: Gabriel Enrique Guas Córdova, Sofia Spazzarini, Nicolas Montanari y Nicolas Quiñones.

### 11.1. Función y arquitectura

El cliente indica **dónde y cuándo** retirar un paquete. La API registra la solicitud, devuelve un UUID y permite consultar su estado o listar el historial del cliente. Recibe únicamente lugar y fecha; no requiere contenido ni datos del paquete.

El backend cliente o Postman consume una Edge Function desplegada en Supabase, implementada con Deno / TypeScript. Los datos se almacenan en PostgreSQL de Supabase, en las tablas `clientes_api` y `retiros`. La autenticación utiliza Basic Auth y contrasta la contraseña con un hash bcrypt. Se validan JSON, lugar, fecha y UUID.

### 11.2. Endpoints y autenticación

| Método | Ruta | Propósito | Basic Auth |
|---|---|---|---|
| POST | `/retiros` | Programar retiro nuevo | Sí |
| GET | `/retiros` | Listar retiros propios | Sí |
| GET | `/retiros/{uuid}` | Consultar estado por identificador | No |

Basic Auth utiliza usuario y contraseña asignados al grupo:

```http
Authorization: Basic <base64(usuario:contraseña)>
```

La codificación Base64 y el hash bcrypt cumplen funciones distintas: Base64 construye el header; bcrypt se usa en el servidor para verificar la contraseña. La presentación indica usar siempre HTTPS. Grupo 00 está reservado para pruebas.

### 11.3. Crear un retiro

```json
{
  "lugar": "La Plata, Buenos Aires",
  "fecha_programada": "2026-12-15T15:00:00"
}
```

| Campo | Reglas |
|---|---|
| `lugar` | Texto obligatorio, no vacío, hasta 500 caracteres |
| `fecha_programada` | Texto obligatorio con formato `YYYY-MM-DDTHH:mm:ss`, fecha real y posterior al momento actual |

El cuerpo debe ser JSON válido y un objeto con los campos requeridos. **No se aceptan sufijos horarios** como `Z` o `-03:00` en el POST. La API interpreta la entrada como horario argentino UTC−3; almacena el instante en UTC y devuelve la fecha con `-03:00`.

Ejemplo de la presentación: `2026-11-10T15:00:00` representa las 15:00 en Argentina y las 18:00 UTC; la respuesta expresa `2026-11-10T15:00:00-03:00`. Es un ejemplo histórico de conversión, no una fecha futura válida al compilar este documento.

El alta exitosa responde **201 Created**. La captura muestra:

```json
{
  "mensaje": "Retiro programado correctamente",
  "retiro": {
    "id": "f274b15b-c227-4211-a554-4f367bb4e1ae",
    "lugar": "La Plata, Buenos Aires",
    "fecha_programada": "2026-10-27T20:13:00-03:00",
    "url_seguimiento": "https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex/retiros/f274b15b-c227-4211-a554-4f367bb4e1ae"
  }
}
```

Se conserva el UUID para consultas posteriores. La fecha de esa captura corresponde a una prueba anterior; no debe reutilizarse como alta futura.

### 11.4. Seguimiento y estado

`GET /retiros/{uuid}` responde **200 OK** sin Basic Auth. La captura devuelve:

```json
{
  "id": "f274b15b-c227-4211-a554-4f367bb4e1ae",
  "estado": "RETIRADO",
  "fecha_programada": "2026-10-27T20:13:00-03:00"
}
```

| Condición al consultar | Estado |
|---|---|
| Aún no llegó la fecha programada | `PROGRAMADO` |
| Se alcanzó o superó la fecha programada | `RETIRADO` |

La lógica expuesta es:

```js
Date.now() >= new Date(fechaProgramada).getTime()
  ? "RETIRADO"
  : "PROGRAMADO"
```

**RETIRADO significa que se alcanzó la fecha.** No hay confirmación manual, cron jobs ni cambio persistido de estado. El estado se calcula en cada consulta; por tanto, no acredita por sí mismo que un operador haya retirado físicamente el paquete.

### 11.5. Historial paginado

`GET /retiros?pagina=1&limite=10`, con Basic Auth, lista exclusivamente los retiros del cliente autenticado.

| Parámetro | Valor predeterminado | Rango |
|---|---|---|
| `pagina` | 1 | 1–100000 |
| `limite` | 10 | 1–50 |

La respuesta contiene `pagina`, `limite`, `total`, `total_paginas` y `retiros`. Cada retiro mostrado en la captura incluye `id`, `lugar`, `fecha_programada`, `estado` y `url_seguimiento`. La prueba muestra `total: 11`, `limite: 10` y `total_paginas: 2`. La captura es parcial y no enumera los once objetos completos.

### 11.6. Errores

Formato común:

```json
{ "error": "Descripción del problema" }
```

| HTTP | Significado | Causas documentadas |
|---|---|---|
| 400 | Bad Request | JSON, lugar, fecha, UUID o paginación inválidos |
| 401 | Unauthorized | Credenciales ausentes/incorrectas o usuario inactivo |
| 404 | Not Found | Retiro inexistente o ruta no implementada |
| 405 | Method Not Allowed | Método incorrecto; informa los permitidos |
| 500 | Internal Server Error | Fallo interno, acceso a BD o error inesperado |

Un UUID con formato inválido produce `400`; un UUID válido pero no registrado, `404`. Una fecha pasada se rechaza antes de registrar el retiro: no se crea ningún registro.

Mensajes observados en las capturas:

```json
{ "error": "La fecha programada debe ser posterior a la fecha y hora actual" }
```

```json
{ "error": "Credenciales inválidas o faltantes" }
```

### 11.7. Ejemplos de integración originales

Variables de entorno: `FEDEX_URL`, `FEDEX_USER`, `FEDEX_PASS`.

**Node.js 18+ / fetch:**

```js
const base = process.env.FEDEX_URL;
const user = process.env.FEDEX_USER;
const pass = process.env.FEDEX_PASS;
const auth = Buffer.from(`${user}:${pass}`).toString("base64");

const r = await fetch(`${base}/retiros`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Basic ${auth}`,
  },
  body: JSON.stringify({
    lugar: "La Plata, Buenos Aires",
    fecha_programada: "2026-12-15T15:00:00",
  }),
});
const data = await r.json();
if (!r.ok) throw Error(data.error ?? `HTTP ${r.status}`);
console.log(data.retiro.id);
```

**Python / requests**, preparación: `pip install requests`.

```python
import os
import requests

base = os.environ["FEDEX_URL"]
auth = (os.environ["FEDEX_USER"], os.environ["FEDEX_PASS"])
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



## 12. Optimización de Recorridos

**Fuente:** `Presentación Api Optimizacion Recorridos.pdf`, 9 páginas. Contactos mostrados: Male Carrasco Dattoli, Marian Alfonso, Dani Calizaya Villamonte y Juan Escudero. Página indicada: <https://optimizacionapi.vercel.app/>.

### 12.1. Función y contrato documentado

Una aplicación web entrega coordenadas desordenadas a la API. La API consulta OSRM y devuelve coordenadas ordenadas/recorrido optimizado. El endpoint es:

```http
POST https://optimizacionapi.vercel.app/api/optimizacion
Content-Type: application/json
```

```json
{
  "coordenadas": [
    { "lat": -34.6037, "lon": -58.3816 },
    { "lat": -34.5700, "lon": -58.4300 },
    { "lat": -34.5900, "lon": -58.3900 },
    { "lat": -34.5450, "lon": -58.4500 }
  ]
}
```

La primera coordenada es siempre el **origen** y la última el **destino**. Solo se ordenan las coordenadas intermedias. No enviar una lista arbitraria esperando que el servicio elija origen y destino.

La extracción de texto del PDF duplica tokens y llaves dentro de los ejemplos (`{{`, claves repetidas). Se revisó la imagen de las diapositivas y aquí se reconstruye el JSON visible con sintaxis válida. La transcripción cruda queda en el anexo, y el PDF original se preserva exactamente en el anexo 19.

### 12.2. Ejemplo completo de entrada y salida

Entrada:

```json
{
  "coordenadas": [
    { "lat": -38.7196, "lon": -62.2724 },
    { "lat": -38.0055, "lon": -57.5562 },
    { "lat": -37.3217, "lon": -59.1332 },
    { "lat": -34.6037, "lon": -58.3816 },
    { "lat": -34.9214, "lon": -57.9545 }
  ]
}
```

Salida mostrada:

```json
{
  "coordenadas": [
    { "lat": -38.7196, "lon": -62.2724 },
    { "lat": -37.3217, "lon": -59.1332 },
    { "lat": -38.0055, "lon": -57.5562 },
    { "lat": -34.6037, "lon": -58.3816 },
    { "lat": -34.9214, "lon": -57.9545 }
  ]
}
```

| Orden | Entrada ilustrada | Salida ilustrada |
|---|---|---|
| 1 | Bahía Blanca | Bahía Blanca (origen fijo) |
| 2 | Mar del Plata | Tandil |
| 3 | Tandil | Mar del Plata |
| 4 | Buenos Aires / AMBA | Buenos Aires / AMBA |
| 5 | La Plata | La Plata (destino fijo) |

La captura de mapa muestra esos órdenes. No afirma una distancia o duración numérica que se deba inventar en el cliente.

### 12.3. OSRM: explicación de la fuente

OSRM usa datos de OpenStreetMap para modelar el mapa como un grafo: intersecciones como nodos, calles como aristas y tiempo/distancia como peso. Calcula caminos por red vial con algoritmos de enrutamiento como CH (Contraction Hierarchies) o MLD (Multi-Level Dijkstra) para acelerar consultas. Su servicio `trip` determina el orden de visitas buscando minimizar el costo total del recorrido.

La presentación no especifica qué algoritmo/configuración está desplegado, qué costo exacto prima, perfil de vehículo ni garantía de óptimo global. No derivar esas capacidades de la explicación general de OSRM.

### 12.4. Huecos del contrato y adaptación

No se documentan autenticación, códigos de éxito/error, formato de error, número mínimo/máximo de puntos, manejo de duplicados, ausencia de ruta, timeout, rate limit, geocodificación ni campos de distancia, duración o geometría. La ausencia de credenciales en las diapositivas **no prueba** que el endpoint sea público.

Recomendaciones del cliente: verificar que cada punto tenga `lat`/`lon` numéricos antes de enviarlo, mantener la identidad local de cada parada y comprobar que la respuesta conserve origen/destino y corresponda a las paradas esperadas. Estas verificaciones no sustituyen confirmar las validaciones del servidor. Si hay puntos iguales y la respuesta no trae ids, no emparejarlos solo por un mapa coordenada→id que pierda duplicados. No convertir silenciosamente `lon` en `lng` ni enviar el orden de arrays que OSRM use internamente: el contrato externo expuesto usa objetos `{lat,lon}`.


## 13. Notificaciones por Email: contrato operativo 2.1.0

**Fuentes:** `API de Notificaciones por Email 2-1-0.pdf` (17 páginas, principal) y `API de Notificaciones por Email 2-0-0.pdf` (16 páginas, antecedente). Equipo proveedor: grupo07; consultas indicadas por Telegram a cualquier integrante del grupo07.

### 13.1. Modelo asíncrono y conexión

URL base: `https://jpnbycihugrzeeolobev.supabase.co/functions/v1`.

Cada sistema de grupo tiene una API key de formato **`avs_<16 hex>_<64 hex>`** y una cuenta Gmail remitente. Los archivos proporcionan el formato y ejemplos truncados como `avs_3f9c…`, pero **no una clave completa usable de ningún grupo**. Obtenerla del proveedor; no completar una clave ficticia.

El sistema hace POST; la API valida y responde al instante; una cola compartida entre grupos atiende por orden de llegada; Gmail envía desde la cuenta del grupo. La respuesta del POST significa **recibido**, no enviado. Si se cambia la contraseña de Gmail o se revoca la autorización de la app, los envíos esperan hasta renovar autorización. Gmail limita envíos diarios: al alcanzar el tope se pausa y reintenta automáticamente. La presentación no fija una cifra diaria universal.

### 13.2. Cuatro endpoints

| Método | Ruta | Uso |
|---|---|---|
| GET | `/avisos` | Verificar API key |
| POST | `/avisos` | Solicitar un correo a uno o varios destinatarios |
| GET | `/avisos/{id}` | Consultar estado agregado y por destinatario |
| GET | `/avisos/pendientes` | Listar avisos propios con envíos sin terminar; agregado en 2.1.0 |

Todos los pedidos usan `X-API-Key`. El POST agrega `Idempotency-Key` y `Content-Type: application/json`. La API key identifica al sistema y no debe estar en navegador/app ni en Git. La documentación no presenta estos endpoints como públicos.

### 13.3. Probar autenticación

```bash
curl "$EMAIL_BASE_URL/avisos" -H "X-API-Key: $EMAIL_API_KEY"
```

Respuesta `200` de ejemplo:

```json
{
  "mensaje": "Autenticación exitosa",
  "sistema": { "nombre": "grupo07" }
}
```

El nombre reflejará el sistema autenticado. Sin clave o mal copiada: `401`, `{"error":"Credenciales inválidas"}`.

### 13.4. Crear un aviso

```http
POST /avisos
X-API-Key: <clave del sistema>
Idempotency-Key: YOUR_API_KEY_HERE
Content-Type: application/json
```

```json
{
  "asunto": "Tu resultado está listo para ser consultado en la web",
  "mensaje": "Ya podés ver tu resultado ingresando a la web.",
  "referencia": "RESULTADO-123",
  "destinatarios": [
    { "canal": "email", "destino": "paciente@mail.com" },
    { "canal": "email", "destino": "medico@mail.com" }
  ]
}
```

| Campo/header/límite | Regla documentada | Error si falla |
|---|---|---|
| `asunto` | Obligatorio, no vacío; hasta 200 caracteres | 400 |
| `mensaje` | Obligatorio; hasta 10.000 caracteres; texto plano | 400 |
| `referencia` | Opcional, texto o `null` | 400 |
| `destinatarios` | Entre 1 y 50 | 400 |
| `destinatarios[].canal` | Siempre `email` | 400 |
| `destinatarios[].destino` | Email válido; hasta 320 caracteres | 400 |
| `Idempotency-Key` | Obligatoria; hasta 200 caracteres; única por aviso | 400 |
| `Content-Type` | `application/json` | 415 |
| Cuerpo | JSON válido, hasta 64 KB | 400 / 413 |

La fuente expresa 64 KB sin precisar si corresponde a 64.000 o 65.536 bytes: usar un margen conservador y verificar el contrato antes de depender del borde. No enviar HTML esperando que se renderice: `mensaje` es texto plano.

### 13.5. Tres resultados del POST e idempotencia

| HTTP | Caso | `creado` | Comportamiento |
|---|---|---|---|
| 202 Accepted | Aviso nuevo | `true` | Se encola; guardar id |
| 200 OK | Misma clave y mismo contenido | `false` | Se devuelve aviso existente; no se duplica |
| 409 Conflict | Misma clave con contenido distinto | No especificado | Rechaza reutilización |

El estado del aviso repetido puede ser `enviado` u otro estado ya alcanzado. No resetearlo a pendiente por recibir 200. Ejemplos de la presentación usan ids abreviados; el siguiente UUID completo aparece en su consulta de estado y es un dato de prueba:

```json
{
  "id": "696a0cfc-4925-4ee1-8426-41eb5040a0ea",
  "estado": "pendiente",
  "creado": true
}
```

Error de conflicto:

```json
{ "error": "Idempotency-Key utilizada con otro contenido" }
```

**Implementación recomendada:** asignar la clave al evento de negocio y persistirla con el payload. Un reintento de transporte reutiliza clave y contenido, no crea otro evento. No se documentan duración de retención de claves, algoritmo de comparación ni normalización de destinatarios; no depender de esos detalles sin verificar.

### 13.6. Consultar estado por id

```http
GET /avisos/696a0cfc-4925-4ee1-8426-41eb5040a0ea
X-API-Key: <clave del sistema>
```

La respuesta 200 contiene id, asunto y otros datos, `estado` agregado y lista `envios`. Campos de cada envío mostrados: `destino`, `estado`, `intentos`, `ultimo_error` y, cuando enviado, `enviado_en`. Ejemplo de fecha enviada: `2026-11-02 14:24:01+00:00`. No interpretar esa marca como la fecha sin zona del POST FedEx.

Solo se ven avisos propios: un id ajeno responde **404**, igual que un inexistente. El worker corre **cada minuto** y la guía exige consultar **como máximo una vez por minuto**. Un envío tarda al menos un minuto y puede demorar más por cola. No bloquear al usuario esperando envío.

### 13.7. Estados agregados y por destinatario

| `estado` del aviso | Significado |
|---|---|
| `pendiente` | Algún envío sigue en cola o procesándose |
| `enviado` | Salieron todos los correos |
| `parcial` | Todos terminaron: algunos se enviaron y otros fallaron |
| `fallido` | No se envió ningún correo, según la definición del aviso terminado |

Por destinatario: `pendiente` → `procesando` → `enviado` o `fallido`.

Un envío **pendiente con `ultimo_error` no es todavía fallido**: puede estar esperando por límite de Gmail o por falta de autorización, y el servicio reintenta solo. Ante falta de autorización, la guía dice que si pasan **48 h** los envíos fallan. No reemplazar esta lógica por un fallo instantáneo al ver `ultimo_error`.

Ejemplo de aviso parcial de la fuente: `paciente@mail.com` enviado con un intento y sin último error; `medico@mail.com` fallido con un intento y `ultimo_error` que comienza por `Gmail HTTP 400: …`. El texto está abreviado por la presentación; no inventar la causa completa.

### 13.8. Pendientes: agregado en 2.1.0

```http
GET /avisos/pendientes?limite=10
X-API-Key: <clave del sistema>
```

`limite` es opcional, de **1 a 100**, predeterminado **25**. Solo aparecen avisos con envíos sin terminar, ordenados **del más viejo al más nuevo**.

La respuesta contiene `total` y `avisos`. Cada objeto mostrado puede incluir `id`, `asunto`, `referencia`, `creado_en`, `total_envios`, `envios_pendientes`, `envios_enviados`, `envios_fallidos`. La captura muestra `total: 2`; el primer aviso tiene referencia `RESULTADO-125`, fecha `2026-11-09 14:23:23+00:00`, dos envíos totales, uno pendiente, uno enviado y cero fallidos. El segundo tiene otro id abreviado y un pendiente.

La presentación no especifica si `total` cuenta toda la cola elegible o solo los elementos devueltos cuando se aplica límite. Conservarlo como metadato remoto hasta verificarlo. No se documenta `offset`, `pagina` ni cursor en este recurso.

Si el servidor cliente define rutas proxy dinámicas, hacer que `/pendientes` sea una ruta fija y no se trate accidentalmente como UUID en `/avisos/{id}`; es una recomendación de enrutamiento local.

### 13.9. Errores

Todas las respuestas de error descritas tienen `{"error":"…"}`.

| HTTP | Causa | Mensaje ejemplo |
|---|---|---|
| 400 | Datos inválidos, falta Idempotency-Key, JSON mal formado o id no UUID | `El asunto no puede estar vacío` |
| 401 | API key ausente o incorrecta | `Credenciales inválidas` |
| 403 | Clave revocada/vencida o sistema desactivado | `Credencial deshabilitada` |
| 404 | Aviso inexistente o de otro sistema | `Aviso no encontrado` |
| 409 | Idempotency-Key usada con otro contenido | `Idempotency-Key utilizada con otro contenido` |
| 413 | Cuerpo supera 64 KB | `Solicitud demasiado grande` |
| 415 | Content-Type diferente de application/json | `Content-Type debe ser application/json` |
| 500 | Falla de servidor | `Error interno`; reintentar con la misma Idempotency-Key |

Un pedido con primer destino `paciente.mail.com` y segundo válido devuelve `400`, `El destinatario 1 debe tener un email válido`. **No se registra nada, tampoco para el destinatario válido**. Corregir el dato y reenviar; no interpretar el 400 como alta parcial.

### 13.10. Responsabilidades del sistema cliente

Usar backend, variables de entorno, una clave de idempotencia por aviso, persistencia del id y consulta pausada del estado. Cuidar autorización Gmail y avisar al proveedor si cambia la contraseña. No duplicar la cola del proveedor enviando un aviso nuevo cada minuto: consultar el aviso existente. La cola de envíos del proveedor no programa la reevaluación genética del sistema cliente.

La presentación cita **`openapi.yaml`** como contrato completo, pero no adjunta ese archivo ni una URL exacta para él. No asumir `/openapi.yaml` en producción sin evidencia.


## 14. Chatbot de GenLab

**Fuente:** Chatbot_GenLab_Datos_de_conexion-G10.md, módulo adicional 8 (M11). El texto completo se incorpora a continuación, conservando sus ejemplos, límites y recomendaciones. Se normalizan únicamente los corchetes de presentación alrededor de los valores de conexión: no forman parte de la URL ni de las claves.


Módulo adicional 8 (M11). Este archivo tiene lo que necesitan para usar el chatbot en el sistema de su grupo.

### 14.1. Datos de acceso

| Dato | Valor | Dónde va |
|---|---|---|
| URL | `https://vglzngsrbyagquqqmakf.supabase.co/functions/v1/chat` | Variable de entorno `CHATBOT_URL` |
| Clave publishable | `YOUR_API_KEY_HERE` | Header `apikey` (variable `CHATBOT_APIKEY`) |
| Token de su grupo | `70e841e8f9f02286a452ae1025033858a6e98d9efdb8c6fcd1618c695750dd1e` | Header `x-chatbot-token` (variable `CHATBOT_TOKEN`) |

- La URL y la clave publishable son iguales para todos los grupos.
- El **token es solo de su grupo**. Si se pierde o se filtra, avísennos y emitimos uno nuevo: el anterior deja de servir.
- **No suban el token a Git** ni lo usen en código que corra en el navegador. Guárdenlo en un archivo `.env` que esté en el `.gitignore`.

### 14.2. Verificar que el servicio está activo

Hagan un `GET` a la URL, sin credenciales (alcanza con abrirla en el navegador). Tiene que responder:

```json 
{"estado": "ok"}
```

Si responde `503`, el servicio está apagado por el momento.

### 14.3. Primera consulta

`POST` a la misma URL, con los dos headers y un JSON.

En macOS, Linux o Git Bash:

```bash
curl -X POST "$CHATBOT_URL" \
  -H "apikey: $CHATBOT_APIKEY" \
  -H "x-chatbot-token: $CHATBOT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "¿Qué es un exoma clínico?", "conversacion_id": null}'
```

En PowerShell (usen `curl.exe`, todo en una línea y con las comillas del JSON escapadas):

```powershell
curl.exe -X POST $env:CHATBOT_URL -H "apikey: $env:CHATBOT_APIKEY" -H "x-chatbot-token: $env:CHATBOT_TOKEN" -H "Content-Type: application/json" -d '{\"mensaje\": \"¿Qué es un exoma clínico?\", \"conversacion_id\": null}'
```

#### Qué manda el pedido

| Campo | Obligatorio | Detalle |
|---|---|---|
| `mensaje` | Sí | De 1 a 1000 caracteres, y no puede ser solo espacios. Sin datos personales. |
| `conversacion_id` | No | El que devolvió la respuesta anterior. Sin él se abre una conversación nueva. Hasta 200 caracteres. |

#### Qué devuelve (200)

```json
{
  "respuesta": "El exoma es la parte del ADN que tiene las instrucciones para fabricar proteínas...",
  "conversacion_id": "6ba1b3fd-9a65-48d7-8c8c-a805cd6e7239",
  "tipo": "respuesta"
}
```

El `tipo` tiene cuatro valores posibles:

| `tipo` | Cuándo | Qué hacer |
|---|---|---|
| `respuesta` | La consulta es del tema y hay información. También saludos y agradecimientos. | Mostrar la respuesta. |
| `fuera_de_alcance` | No es sobre estudios genéticos. | Mostrar la respuesta. |
| `derivar_medico` | Pide un diagnóstico, interpretar su resultado, o habla de síntomas propios o tratamientos. | Mostrar la respuesta. **No ofrecer contacto con el laboratorio.** |
| `sin_informacion` | Es del tema, pero la base no tiene lo necesario. | Mostrar la respuesta. |

En los cuatro casos, muestren el texto de `respuesta` tal cual.

### 14.4. Seguir una conversación

Guarden el `conversacion_id` de la primera respuesta y mándenlo en los mensajes siguientes. Así el servicio entiende preguntas como «¿y cómo se hereda?».

- Se recuerdan los últimos 6 intercambios.
- La conversación se olvida a los 30 minutos sin mensajes.
- Es solo de su grupo: otro grupo no la puede ver aunque use el mismo identificador.

### 14.5. Errores y qué hacer

Todos devuelven un JSON con la clave `detail`.

| Código | Cuándo | Qué hacer |
|---|---|---|
| `401` | Falta la `apikey` o el token, o son incorrectos | Es un error de configuración de ustedes. Revisen los dos valores. No se lo muestren al paciente. |
| `422` | Mensaje vacío, solo espacios, de más de 1000 caracteres, o con formato incorrecto | Validen el mensaje en su pantalla antes de enviarlo. El `detail` es una lista que dice qué campo falló. |
| `429` | Pasaron el límite de consultas | Esperen los segundos del header `Retry-After` y reintenten **una sola vez**. |
| `503` | El chatbot está apagado | Muestren el `detail` tal cual y no reintenten en bucle. |
| `500` | Falla interna del servicio | Muestren un mensaje genérico y reintenten más tarde. |
| `405` | Método distinto de `GET` o `POST` | Revisen el método del pedido. |

Si la inteligencia artificial del servicio falla, **no hay error**: el chatbot responde igual con la información de su base y devuelve `200`. El formato de la respuesta es el mismo.

### 14.6. Ejemplo en código (desde su servidor)

Un solo archivo conoce el chatbot, así si algo cambia se arregla en un único lugar. Siempre con timeout, para que su aplicación no se cuelgue.

```js
// src/api/chatbot.js: único archivo que conoce el chatbot
const CHATBOT_URL = process.env.CHATBOT_URL;
const CHATBOT_APIKEY = process.env.CHATBOT_APIKEY;
const CHATBOT_TOKEN = process.env.CHATBOT_TOKEN;

export async function askChatbot(message, conversationId = null) {
  const response = await fetch(CHATBOT_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      apikey: CHATBOT_APIKEY,
      "x-chatbot-token": CHATBOT_TOKEN,
    },
    body: JSON.stringify({ mensaje: message, conversacion_id: conversationId }),
    signal: AbortSignal.timeout(20000),
  });

  if (response.status === 429) {
    const seconds = Number(response.headers.get("Retry-After")) || 5;
    throw Object.assign(new Error("Demasiadas consultas"), { retryAfter: seconds });
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw Object.assign(new Error("Chatbot no disponible"), {
      status: response.status,
      detail: body.detail,
    });
  }
  return response.json(); // { respuesta, conversacion_id, tipo }
}
```

Para trabajar sin depender del servicio, hagan una versión falsa de `askChatbot` que devuelva `{ respuesta, conversacion_id, tipo }`.

### 14.7. Reglas importantes

1. **Llamen siempre desde su backend.** El frontend le habla a su backend, y el backend al chatbot. El token en el navegador queda a la vista de cualquiera.
2. **No manden datos personales:** ni nombre, ni DNI, ni mail, ni teléfono, ni resultados de un paciente. El servicio tapa mails y números largos, pero **no nombres**.
3. **Respeten los límites:** 1000 caracteres por mensaje y 20 consultas por minuto por grupo. No hagan consultas automáticas en bucle.
4. **Usen siempre un timeout** (por ejemplo, 20 segundos).
5. **Muestren que es un asistente automático** y que no reemplaza a un médico.

### 14.8. Limitaciones

- Responde **solo** sobre estudios genéticos y las patologías lisosomales: Fabry, Pompe, mucopolisacaridosis tipo 1, Gaucher y ASMD. Lo demás da `fuera_de_alcance`.
- No da diagnósticos, no interpreta resultados de una persona y no habla de tratamientos.
- Usa servicios de IA gratuitos, sin garantía de disponibilidad. Cuando fallan, responde con reglas y con el texto de su base, que es más literal.
- La base de conocimiento está en estado borrador, pendiente de validación. Las preguntas sobre plazos, precios o trámites dan `sin_informacion`.

### 14.9. Material y ayuda

- Presentación con probador interactivo: https://santiagoc1.github.io/GenLab_Presentacion/#10

Si algo no anda, escríbannos con el **código de estado y el mensaje** que ven.



## 15. Discrepancias y puntos pendientes antes de cerrar la integración

Esta lista no impide implementar los contratos completos. Aísla dependencias concretas que no deben completarse con supuestos.

| ID | Servicio/relación | Dato pendiente o conflicto | Acción para el agente |
|---|---|---|---|
| P01 | Email | No se adjunta API key completa ni cuenta Gmail del grupo | Obtener y configurar credencial/autorizar remitente; usar un mock de contrato mientras tanto |
| P02 | SNOMED | Exacta sola frente a exacta + prefijos; corte de prefijo frente a léxica paralela | Consumir resultados del proveedor y verificar casos de exacta/prefijo antes de fijar expectativas estrictas |
| P03 | SNOMED | Host y región históricos en capturas distintos del texto de integración | Configurar host textual `hwmpslajqivdqeaylhdc` y `us-east-1`; confirmar si el proveedor informa una migración |
| P04 | SNOMED → CDSS | No se demuestra cobertura idéntica de síntomas | Comparar SCTID elegidos con catálogo CDSS; no sustituir códigos |
| P05 | CDSS → Apigen | Cinco patologías CDSS frente a seis base y extensiones Apigen | Mapear por códigos de catálogos reales; no asumir MPS I/MPS 1 o nombres humanos como ids idénticos |
| P06 | Familiograma | Catálogo de sospecha provisional y códigos de ejemplo `SIM-FABRY` / `EJEMPLO:FABRY` | Confirmar catálogo/evaluador y equivalencia con síntomas/diagnósticos de otros módulos |
| P07 | Familiograma | Posición exacta/default de `opciones.reglaSospecha`; esquema completo de error | Verificar Swagger; mientras, usar el POST `{personas}` documentado |
| P08 | Obras Sociales | Enumeración conceptual «id del estudio» frente a campo JSON `referencia_externa`; obligatoriedad no clara | Usar nombres observados y verificar OpenAPI antes de imponer campo obligatorio |
| P09 | Obras Sociales | Texto dice `por_pag` pero captura y error usan `por_pagina` | Usar `por_pagina`; documentar el error tipográfico |
| P10 | Obras Sociales | Autenticación de simulación y códigos de URL inválida no detallados por operación | Verificar contrato; usar siempre URL devuelta, sin reconstruir token desde id |
| P11 | Apigen | Nota general «variantes vacías → []» frente a retornos escalar boolean/string de diagnóstico | Verificar por RPC; no aceptar un solo tipo genérico ni convertir `[]` en negativo automáticamente |
| P12 | Apigen | Enum completo de `p_herencia` no listado | Implementar valor documentado y obtener enum antes de ampliar selector |
| P13 | Apigen | `p_grupo_id` texto y clave pública no demuestran aislamiento de escritura entre grupos | Configurar grupo fijo en backend; no exponer selector libre para escribir en otros grupos; confirmar autorización del proveedor |
| P14 | Optimización | Auth, errores, límites, timeout, duplicados y rutas imposibles no especificados | Implementar DTO documentado, aislar transporte y verificar casos de borde antes de declarar soporte completo |
| P15 | Logística | No hay geocodificación ni asociación automática entre FedEx y coordenadas | Usar coordenadas del sistema y tabla local de paradas; no inventar un endpoint |
| P16 | Email | Se menciona `openapi.yaml`, sin archivo/URL; semántica exacta de `total` en pendientes y KB sin precisión | Solicitar contrato completo o verificar con proveedor; no inferir página/cursor ni tamaño exacto al borde |
| P17 | CDSS | No hay esquema completo de patologías, ranking, síntomas ni campo literal del código de error | Confirmar respuesta de contrato; no generar campos de puntuación inventados |
| P18 | Grupo de integración | No se especifica qué grupo ejecutará el sistema | Configurar grupo real y usar credencial específica de cada módulo; G10 solo identifica el token del archivo chatbot |

**Estado de esta guía:** lista para implementar adaptadores y flujos documentados, con verificaciones pendientes identificadas. No equivale a que la integración remota haya pasado pruebas ni a que los datos pendientes estén resueltos. Las confirmaciones futuras deben registrarse con fecha, servicio, petición de prueba, respuesta depurada y versión para no convertir observaciones temporales en garantías.

## 16. Implementación y criterios de aceptación

### 16.1. Secuencia propuesta de trabajo

1. Leer configuración del proyecto real y alinear estos nombres sin introducir un framework nuevo solo por los ejemplos. Definir grupo y ambiente.
2. Implementar clientes HTTP con DTO por servicio, timeout, parser de errores y credenciales desde configuración. Las URLs de bases deben ser configurables.
3. Incorporar SNOMED, catálogo CDSS y búsqueda de patologías/genes Apigen como lecturas. Mantener selección profesional e ids como strings.
4. Conectar las operaciones de negocio: CDSS, registro de variantes/resultado Apigen y familiograma. Resolver los mapas de códigos con catálogos y no por similitud textual.
5. Incorporar cobertura/demandas con persistencia de ids y URLs remotas, sin adelantar estados locales no confirmados.
6. Incorporar retiros y optimización como adaptadores separados. Conservar fechas y asociación de paradas.
7. Incorporar Email con idempotencia persistida y consulta diferida de resultados. Implementar pendientes según 2.1.0. La falta de clave se muestra como configuración incompleta, no como éxito simulado.
8. Incorporar chatbot con sesiones, validación, timeout, límites y tratamiento de tipos sin datos de pacientes.
9. Implementar reevaluación local al año donde exige Apigen. No hay un servicio remoto de agenda documentado para resolverla.
10. Ejecutar pruebas de contrato y flujos con datos de prueba. Mantener reporte de las preguntas P01–P18 que sigan abiertas y distinguir mocks de resultados reales.

### 16.2. Matriz mínima de verificaciones con valor de contrato

| Área | Casos | Criterio esperado |
|---|---|---|
| Configuración | Credenciales faltantes y grupo sin definir | Fallo local explicable; no enviar claves de otro servicio ni elegir grupo por defecto oculto |
| SNOMED | `fiebre`, `fie`, `cefal`, `fiebrre`, `fibre`, `fbre`, `me falta el aire`, `tengo chuchos de frío`, `panza` | Lista de candidatos, `estrategia` por candidato, sin forzar secuencia interna contradictoria |
| SNOMED límites | `ab`, límite inválido, tildes, ñ, `no tengo fiebre` | 400 cuando documentado; ñ no se reduce a n en búsqueda directa; negación no se toma como síntoma confirmado |
| SNOMED disponibilidad | 200 vacío; fallo solo del modelo; 500/503 | Vacío es válido; posible fallback 200; reintento limitado de lectura |
| CDSS | Health público, clave inválida, catálogos, empates y cambio de estrategia | 401 sin clave; resultado como sugerencia; cambio aislado al grupo |
| CDSS cardinales | Síntomas sin cardinal reconocido | Mensaje de no compatibilidad del módulo, sin convertirlo en exclusión clínica universal |
| Apigen lectura | Genes por prefijo, listar patologías de grupo, genes POMPE, 84 ACMG | Tipos array conservados y grupo configurado correctamente |
| Apigen paginación | 50 variantes, filtros HGVS/clase, count=exact | Leer total desde Content-Range; no esperar paginación JSON de otros módulos |
| Apigen resultado | Una copia POMPE, repetida homocigota, dos distintas, ligada al X, VUS/probable/benigna | Preservar copias y aplicar reglas documentadas; no confirmar solo por tener una cadena de variante |
| Apigen errores | `4027`, gen ausente en hallazgos, variante y patología inexistentes, listas vacías por RPC | Conservar message y tipo de retorno; verificar P11 sin inventar fallback negativo |
| Apigen hallazgos/alta | Excluir POMPE al evaluar BRCA2+GAA; alta MPS3A y actualización en el grupo | GAA no aparece como secundario de la patología estudiada; escritura solo por RPC |
| Familiograma catálogo | 16 relaciones, id 0 excluido del selector de familiares | Valores numéricos y etiquetas correctas |
| Familiograma cuerpo | 0/1/2 pacientes, edad fraccionaria/null, sexo omitido, vínculo ambiguo | Exactamente un paciente; defaults documentados; 422 para inválidos |
| Familiograma salida | SVG base64 válido y advertencias, error del evaluador | Renderizar/guardar imagen sin perder advertencias; distinguir 502 de 500 |
| Obras Sociales | Listado, buscar OSDE, por_pagina no entero, faltante paciente, fecha inválida | DTO/error objeto documentado y 400 con campos |
| Obras Sociales ciclo | Pendiente→autorizada; rechazo→demanda→resolución | Usar URLs recibidas, porcentaje devuelto y resuelta_at |
| Obras Sociales demanda | PDF, tamaño, segunda sin resolver, autorizar ya autorizada | Campo archivo multipart; hasta 5 MB; 409 en conflictos documentados |
| FedEx alta | Fecha futura sin zona; pasada; sufijo Z/-03:00; lugar vacío/largo | Alta 201 y rechazo 400 según contrato; interpretación Argentina UTC−3 |
| FedEx lectura | UUID mal formado/válido inexistente, público por UUID, historial propio y límites | 400/404; sin Basic en seguimiento; listado autenticado aislado |
| FedEx estado | Consulta antes, en y después de fecha | PROGRAMADO antes; RETIRADO al alcanzar fecha, sin afirmar retiro físico |
| Optimización | Ejemplo Bahía Blanca→La Plata y conservación de extremos | Solo intermedios reordenados; no perder paradas ni duplicados |
| Email creación | Aviso válido, repetido idéntico, misma clave con otro contenido | 202/creado true; 200/creado false; 409 respectivamente |
| Email validación | Un destinatario inválido entre dos; id no UUID; Content-Type; cuerpo/límites | No se crea aviso parcial por 400; errores según tabla |
| Email seguimiento | Pendiente con error, enviado, parcial, fallido, id ajeno, pendientes | No confundir ultimo_error con terminal; 404 ajeno; consultas ≤1/min |
| Email autorización | Cuenta sin autorización y límite diario | El cliente conserva pendiente y no genera avisos nuevos duplicados; contempla fallo tras 48 h sin autorización |
| Chatbot | Continuidad, cuatro tipos, mensaje vacío/largo, token incorrecto | Texto respuesta sin alterar; datos personales no enviados; 401 como configuración |
| Chatbot límites | 429, Retry-After, 503, 500, fallback IA | Un solo reintento para 429; sin bucle 503; fallback puede ser 200 |
| Flujo local | Referencias cruzadas y caídas parciales | No convertir error de integración en diagnóstico, cobertura o envío exitosos |

### 16.3. Criterio de finalización del trabajo del agente

La integración estará verificable cuando cada adaptador use su contrato real, los flujos mantengan ids y semánticas por servicio, los estados asíncronos no se adelanten y el comportamiento con error sea reproducible. Si una credencial falta, un contrato está incompleto o un proveedor no responde, registrar el bloqueo específico y permitir seguir con los módulos independientes. No presentar una respuesta mock como una prueba remota exitosa.

No se prescribe una aplicación, repositorio, esquema de base ni interfaz final ausentes de los materiales. Esta guía ofrece el contrato de conexión y la orquestación propuesta; el agente debe integrarlos a los requisitos del proyecto que reciba.


## 17. Inventario de credenciales

Se transcriben las credenciales incluidas en las fuentes, sin verificar su vigencia. Este documento contiene esos valores; para la implementación usar las variables de entorno y el tratamiento de tokens indicado en el material del chatbot.

### 17.1. CDSS — header `X-API-Key`

| Grupo | API key |
|---|---|
| 1 | `Pj_wcj-77uN5IeDvFbMNjvsyxNVT6y1smZKrFJdizQI` |
| 3 | `mCHCqJhA0bezo9DZWyS0T7VRSC25dwMKPS-obKD-i4c` |
| 4 | `gYRDxslCoTwNL6tsnozKebtEaS7tFJyelsX6HzfIOtg` |
| 5 | `_Zyko_Uajl4-PWFLplUfYvApTjR0OUG0lbu413zOAYA` |
| 6 | `KC9iJ-deOj0hjeBd1zxTU_4Ozm1SaZIbgxlmiJy4QDg` |
| 7 | `dBbhwUQ66CLq6YqIbxNkKE6NcKBHcBmhrxIXqS9OtJ0` |
| 8 | `1TtNXo-eI4TSPbbf0wZzAPlyysHw9zSwsdToEw847cM` |
| 9 | `JfjvtBNseFEIHV-FjdXU5HZ0cvQ0LrXknW3e_l0sI9A` |
| 10 | `USVoyBjpVWNJjw1-eTyPb0ZVfUybL4MfzT3r6Zb0M6A` |

La fuente no incluye una clave para el grupo 2 ni para el grupo 00; no se completan valores ausentes.

### 17.2. FedEx — Basic Auth

| Grupo | Usuario | Contraseña |
|---|---|---|
| 00 | `grupo00` | `7c5e7111e7d4ec5ea8451aba099105bcc200` |
| 01 | `grupo01` | `ca0beef3f61d89528a1671d9400403fae71e` |
| 02 | `grupo02` | `3dd3365b084bda8349f1bcc928be8550ccf3` |
| 03 | `grupo03` | `2e401d3ac2cd9e1e513c206721b12db0cbce` |
| 04 | `grupo04` | `861822f06cb11206b38a55962f27f8ac507d` |
| 05 | `grupo05` | `e5fbfa1489868380e283ea822389d26e0951` |
| 06 | `grupo06` | `f9afe8e887e3ef84477345c7eaf47518c4d2` |
| 07 | `grupo07` | `03b51e2338622d98449e4bdca4d27d478bf6` |
| 08 | `grupo08` | `557b731e86e978e953e5e0981e1c234282bf` |
| 09 | `grupo09` | `d8587486051da3302d394af4b0d3b9b0360a` |
| 10 | `grupo10` | `3ee93c5477c960e27ec38ca1f2aee47321fa` |

Grupo 00 está reservado para pruebas.

### 17.3. Obras sociales — header `x-api-key`

| Grupo | API key |
|---|---|
| 01 | `osk_Pn6LPMR56wp-iipOcdhoEieLlrCsV_UI` |
| 02 | `osk_50Dnj_1G2rYwSKFGIGkzwc4GwgsA9EWZ` |
| 03 | `osk_fNCuEURLz3lrk3c4cTziCGhaMEZMRWZZ` |
| 04 | `osk_ti_HqZaLcAlG6keepRaBtkvTDtbkd2Nf` |
| 05 | `osk_fPERIKHBT-rUAkMmfXWz2hzCvjDUxVdc` |
| 06 | `osk_aikS4fsci0UXkB7RUAgR-mhvEJU1zAA8` |
| 07 | `osk_gDw5u5Tm60AmMIyoz_Z1L6dxiHy4PpAi` |
| 08 | `osk_gXOy_3o4d4KzcPI5Cmffwi7kqmnZkFDh` |
| 09 | `osk_01Co96COen2D1LIqjiwvJ18BG-WocwSp` |
| 10 | `osk_JvmH1tJIBzY_4oeiS55yVcDt-1_qAVeQ` |

### 17.4. Chatbot — headers `apikey` y `x-chatbot-token`

| Dato | Valor |
|---|---|
| `CHATBOT_URL` | `https://vglzngsrbyagquqqmakf.supabase.co/functions/v1/chat` |
| `CHATBOT_APIKEY` | `YOUR_API_KEY_HERE` |
| `CHATBOT_TOKEN` | `70e841e8f9f02286a452ae1025033858a6e98d9efdb8c6fcd1618c695750dd1e` |

La fuente se identifica como G10. La URL y la clave publishable son comunes a todos los grupos; el token suministrado corresponde al grupo destinatario del archivo, no debe reutilizarse como token universal. Si se pierde o filtra, el equipo proveedor puede emitir otro e invalidar el anterior.



### 17.5. SNOMED — header `X-API-Key`

La tabla provista por el Markdown y PPTX coincide.



| Grupo | API key |
| --- | --- |
| Grupo 1 | eSUsnZG4y0jHnaJN6TrGX1nyU9gmkNRD |
| Grupo 2 | A6DI-dRu4b4XN7eUXOZFtSsyKgqO8c9a |
| Grupo 3 | vvJUZJ_pZX7vn_or3ei3ES4lKzl4TsMO |
| Grupo 4 | YOUR_API_KEY_HERE |
| Grupo 5 | x8dCIKSXh7oD8On71TjsnqM4y16P6eTc |
| Grupo 6 | 78KMDTaH6OKWUOLg0nNc2gEUJynQ7Yqhi4b2rSnrsJo |
| Grupo 7 | RF58r0xDIiWYt-2JBvFvYL905kr3wXJrvIF3MSX4New |
| Grupo 8 | 9zv509ja2TgN400lxvhCla7u9pVdNeOyEX_zoNA9jWA |
| Grupo 9 | pCrp94wHz6ZhyEthbjUzbhse_xRXrUwCt9s56wyW8l0 |
| Grupo 10 | Wx0RjmM92x9n_OfUo0LDBIKfW1XaWmVAvfUv352UrYA |



### 17.6. Familiograma — header `x-api-key`

| Grupo | API key |
|---|---|
| 01 | `lab_KGehGBVylaUf2zyQ_bIlejkJQv6ogcuY6bZYKvbuH-Y` |
| 02 | `lab_tU6h9RvB5b3j1vXqZbNtrgWInJw7T8FeTffcJ3cpYKw` |
| 03 | `lab_l9aU7ZibIIzAOIcium214H14HWfDH1y8bBgqx3sw6Zg` |
| 04 | `lab_J9aB_4cwuffil1hJkoIfl5YpozT_TbugsIjfnSqgvvg` |
| 05 | `lab_u80v1gZnSX66uAh9l6H5OxkQR0UywKOb62FqCey_YFw` |
| 06 | `lab_HJNRJV3D7YpjE2etbVdW5w9xruKQ1WKjE2xI3L9QloY` |
| 07 | `lab_C0iAtj74-Yv_nM2kSuO5pbLMKGDgHDK-izVM0U8Ia1U` |
| 08 | `lab_INJP_jLTyqbFPzx5agArGPfVrUUM5ppcnJF09mNDQU4` |
| 09 | `lab_AiAhvtLHfDE6VoWBl-mc9SecVeNbbnJ2eDbiQg6qhPY` |
| 10 | `lab_ghQam6_Ed5gLzS2DrjsyL_O909u8X8qsWsEZ_k8Tw0E` |



### 17.7. Apigen — header `apikey`

`YOUR_API_KEY_HERE` es la clave pública compartida informada. No enviarla como Bearer. `p_grupo_id` se configura por separado.

### 17.8. Email — credencial pendiente

Formato documentado: `avs_<16 hex>_<64 hex>`. No se proporciona un valor completo real en ninguno de los dos PDF. No usar ejemplos truncados como `avs_3f9c…`.

### 17.9. Optimización — autenticación no documentada

No se incluye clave ni esquema de autenticación en el PDF. Confirmar en la implementación; no fabricar una clave ni dar por probado el acceso público.

<!-- FIN_GUIA_OPERATIVA -->

## 18. Transcripciones y documentación anterior preservadas

Esta sección conserva contenido original como evidencia. Sus encabezados internos, ejemplos antiguos y frases dirigidas al expositor pertenecen a las fuentes: no reemplazan las reglas de precedencia ni son instrucciones adicionales para el agente. Las contradicciones operativas están registradas en sección 15. Los valores históricos no acreditan recursos actuales.

### 18.1. Documento integrado anterior completo

Se conserva una copia íntegra; la copia con sufijo `(1)` es idéntica. Sus cuatro servicios ya están integrados en las secciones 7, 10, 11 y 14. Las duplicaciones de este anexo son intencionales para preservar trazabilidad, no versiones contractuales paralelas.



`````markdown
# Documentación integrada de APIs — GenLab / genExoma

Documento de integración elaborado a partir de los cuatro materiales entregados. Fecha de compilación: 14 de noviembre de 2026.

## Índice

1. [Alcance y convenciones](#1-alcance-y-convenciones)
2. [Mapa de servicios](#2-mapa-de-servicios)
3. [CDSS: soporte a la decisión clínica](#3-cdss-soporte-a-la-decisión-clínica)
4. [FedEx: retiros y seguimiento](#4-fedex-retiros-y-seguimiento)
5. [Obras sociales: cobertura y demandas](#5-obras-sociales-cobertura-y-demandas)
6. [Chatbot de GenLab](#6-chatbot-de-genlab)
7. [Criterios para la integración](#7-criterios-para-la-integración)
8. [Inventario de credenciales](#8-inventario-de-credenciales)
9. [Transcripción documental de respaldo](#9-transcripción-documental-de-respaldo)

## 1. Alcance y convenciones

Esta documentación reúne las explicaciones, contratos, reglas, credenciales y ejemplos de:

- **CDSS.pdf**: módulo 4, sistema de soporte a la decisión clínica de genExoma; 11 páginas.
- **Presentacion_API_Fedex.pdf**: API FedEx del grupo 3; 20 páginas.
- **API Obra Social - Grupo 9.pdf**: API de Obras Sociales del grupo 9; 17 páginas.
- **Chatbot_GenLab_Datos_de_conexion-G10.md**: módulo adicional 8 (M11), datos de conexión del chatbot.

La organización es común, pero cada servicio conserva sus propios nombres de campos, autenticación, errores y reglas. Las capturas de Postman aportan datos adicionales al texto de las diapositivas; se integran en las secciones correspondientes. El anexo conserva también el texto extraído de cada página para mantener la trazabilidad y los ejemplos originales.

**Alcance de la revisión:** integración documental de los archivos entregados. No se ejecutaron solicitudes a las APIs ni se verificó su disponibilidad actual. Los ejemplos históricos no representan estados actuales. Las aclaraciones de integración se distinguen de los datos explícitos de las fuentes; cuando falta un dato, se indica y no se inventa.

**Convenciones:** `BASE_CDSS`, `BASE_FEDEX`, `BASE_OS` y `CHATBOT_URL` representan las direcciones completas indicadas abajo. `{uuid}`, `{id}` y `{token}` deben sustituirse por valores reales. Las credenciales se conservan en el inventario porque forman parte de los materiales. Los ejemplos con fechas futuras requieren actualizarse si se ejecutan después de esas fechas.

## 2. Mapa de servicios

| Servicio | Función | Acceso | Formato principal | Particularidad |
|---|---|---|---|---|
| CDSS | Sugerir patologías lisosomales a partir de síntomas SNOMED | Header `X-API-Key` por grupo | JSON | Estrategia configurable por grupo; sugerencia, no diagnóstico confirmado |
| FedEx | Crear retiros, listar historial y consultar estado | Basic Auth para alta/listado; seguimiento público por UUID | JSON | Estado calculado por fecha, sin confirmación física de retiro |
| Obras sociales | Buscar obras sociales, gestionar cobertura y demandas | Header `x-api-key` por grupo | JSON; multipart para PDF | URLs de simulación para autorizar o rechazar |
| Chatbot | Información sobre estudios genéticos y patologías lisosomales | Headers `apikey` y `x-chatbot-token` | JSON | Conversación por grupo, límites y respuesta alternativa si falla la IA |

### Direcciones

| Servicio | URL base |
|---|---|
| CDSS | `https://genexoma.onrender.com` |
| FedEx | `https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex` |
| Obras sociales | `https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api` |
| Chatbot | `https://vglzngsrbyagquqqmakf.supabase.co/functions/v1/chat` |

## 3. CDSS: soporte a la decisión clínica

**Fuente:** CDSS.pdf, páginas 1–11.

### 3.1. Objetivo y alcance

El módulo recibe una lista de síntomas del paciente y sugiere qué patología lisosomal podría tener. La salida es una **sugerencia y no un diagnóstico confirmado**. Los síntomas se envían mediante códigos SNOMED, por ejemplo `247398009`, correspondiente a dolor neuropático.

El catálogo es fijo: **Fabry, Pompe, Gaucher, ASMD y MPS I**. Si ninguno de los síntomas enviados es cardinal, responde que el caso es «no compatible con patologías lisosomales». Esta es una regla del sistema descrito; no equivale a una exclusión clínica general.

### 3.2. Acceso y salud

Cada grupo tiene una clave propia. Debe enviarse en `X-API-Key` en cada pedido protegido. La ausencia de clave o una clave inválida provoca `401`.

```http
X-API-Key: <clave del grupo>
```

`GET /health` no requiere clave. Informa si el servicio y la base funcionan:

```json
{ "status": "ok", "db": "ok" }
```

Si no hay conexión con la base, la fuente documenta `503 SERVICIO_NO_DISPONIBLE`.

### 3.3. Endpoints

| Método | Ruta | Entrada | Resultado |
|---|---|---|---|
| GET | `/health` | Sin clave | Estado de servicio y base |
| GET | `/api/v1/patologias` | `X-API-Key` | Cinco patologías, síntomas y marca de cardinalidad |
| GET | `/api/v1/estrategias` | `X-API-Key` | Estrategias disponibles |
| POST | `/api/v1/diagnostico` | Clave y JSON con `sintomas` | Compatibilidad, sugerencias y ranking |
| GET | `/api/v1/configuracion` | `X-API-Key` | Cliente/grupo y estrategia actual |
| PUT | `/api/v1/configuracion/estrategia` | Clave y JSON con `estrategia` | Grupo con estrategia actualizada |

### 3.4. Catálogo

`GET /api/v1/patologias` devuelve las cinco patologías con sus síntomas e indica cuáles son cardinales. El ejemplo de la presentación muestra un objeto con `codigo: "FABRY"`, `nombre: "Enfermedad de Fabry"` y `sintomas` como colección. Es un fragmento ilustrativo: no se proporciona el esquema completo de cada síntoma ni la lista íntegra del catálogo en las diapositivas.

### 3.5. Estrategias

| Valor exacto | Regla explicada en la fuente |
|---|---|
| `MAYOR_CANTIDAD_SINTOMAS` | Gana la patología con más síntomas en común |
| `MAYOR_CANTIDAD_CARDINALES` | Gana la patología con más síntomas cardinales en común |
| `MENOR_DIFERENCIA` | Gana la patología a la que le faltan menos síntomas |

Las fuentes no detallan fórmulas adicionales, ponderaciones ni criterios secundarios de desempate. La sugerencia puede contener varias patologías si empatan.

### 3.6. Solicitar una sugerencia

Dirección completa: `https://genexoma.onrender.com/api/v1/diagnostico`.

```http
POST /api/v1/diagnostico
X-API-Key: <clave del grupo>
Content-Type: application/json
```

```json
{
  "sintomas": ["247398009", "29738008"]
}
```

La respuesta incluye `compatible`, `estrategia`, `patologias`, `ranking` y `mensaje`. Cuando corresponde, presenta las patologías sugeridas y las tres con mayor coincidencia. El ejemplo de la fuente muestra `compatible: true` y `mensaje: null`; las colecciones se muestran abreviadas, por lo que no se dispone del esquema completo de sus elementos.

### 3.7. Configuración por grupo

Consulta:

```http
GET /api/v1/configuracion
X-API-Key: <clave del grupo>
```

La respuesta contiene `cliente` (por ejemplo, `"Grupo 3"`) y `estrategia`.

Cambio:

```http
PUT /api/v1/configuracion/estrategia
X-API-Key: <clave del grupo>
Content-Type: application/json
```

```json
{ "estrategia": "MENOR_DIFERENCIA" }
```

La respuesta informa el grupo y su nueva estrategia. **El cambio afecta solamente al grupo autenticado.**

Para un paciente con dolor neuropático y esplenomegalia, la presentación compara:

| Estrategia | Sugerencia |
|---|---|
| `MAYOR_CANTIDAD_SINTOMAS` | Fabry y Gaucher, empatadas |
| `MAYOR_CANTIDAD_CARDINALES` | Fabry y Gaucher, empatadas |
| `MENOR_DIFERENCIA` | Gaucher |

### 3.8. Errores

La fuente describe `detail` como mensaje para mostrar y un código estable que no cambia aunque cambie el texto. No proporciona un cuerpo JSON completo que permita confirmar el nombre literal del campo de código; por eso se conserva la descripción sin inventar un esquema.

| HTTP | Código de aplicación | Situación |
|---|---|---|
| 401 | `API_KEY_INVALIDA` | Falta clave o es inválida |
| 404 | `RUTA_INEXISTENTE` | URL inexistente |
| 405 | `METODO_NO_PERMITIDO` | Método HTTP equivocado |
| 422 | `DATOS_INVALIDOS` | Datos inválidos; informa campo y motivo |
| 500 | `ERROR_INTERNO` | Error inesperado del servidor |
| 503 | `SERVICIO_NO_DISPONIBLE` | `/health` sin conexión a la base |

## 4. FedEx: retiros y seguimiento

**Fuente:** Presentacion_API_Fedex.pdf. Grupo 3: Gabriel Enrique Guas Córdova, Sofia Spazzarini, Nicolas Montanari y Nicolas Quiñones.

### 4.1. Función y arquitectura

El cliente indica **dónde y cuándo** retirar un paquete. La API registra la solicitud, devuelve un UUID y permite consultar su estado o listar el historial del cliente. Recibe únicamente lugar y fecha; no requiere contenido ni datos del paquete.

El backend cliente o Postman consume una Edge Function desplegada en Supabase, implementada con Deno / TypeScript. Los datos se almacenan en PostgreSQL de Supabase, en las tablas `clientes_api` y `retiros`. La autenticación utiliza Basic Auth y contrasta la contraseña con un hash bcrypt. Se validan JSON, lugar, fecha y UUID.

### 4.2. Endpoints y autenticación

| Método | Ruta | Propósito | Basic Auth |
|---|---|---|---|
| POST | `/retiros` | Programar retiro nuevo | Sí |
| GET | `/retiros` | Listar retiros propios | Sí |
| GET | `/retiros/{uuid}` | Consultar estado por identificador | No |

Basic Auth utiliza usuario y contraseña asignados al grupo:

```http
Authorization: Basic <base64(usuario:contraseña)>
```

La codificación Base64 y el hash bcrypt cumplen funciones distintas: Base64 construye el header; bcrypt se usa en el servidor para verificar la contraseña. La presentación indica usar siempre HTTPS. Grupo 00 está reservado para pruebas.

### 4.3. Crear un retiro

```json
{
  "lugar": "La Plata, Buenos Aires",
  "fecha_programada": "2026-12-15T15:00:00"
}
```

| Campo | Reglas |
|---|---|
| `lugar` | Texto obligatorio, no vacío, hasta 500 caracteres |
| `fecha_programada` | Texto obligatorio con formato `YYYY-MM-DDTHH:mm:ss`, fecha real y posterior al momento actual |

El cuerpo debe ser JSON válido y un objeto con los campos requeridos. **No se aceptan sufijos horarios** como `Z` o `-03:00` en el POST. La API interpreta la entrada como horario argentino UTC−3; almacena el instante en UTC y devuelve la fecha con `-03:00`.

Ejemplo de la presentación: `2026-11-10T15:00:00` representa las 15:00 en Argentina y las 18:00 UTC; la respuesta expresa `2026-11-10T15:00:00-03:00`. Es un ejemplo histórico de conversión, no una fecha futura válida al compilar este documento.

El alta exitosa responde **201 Created**. La captura muestra:

```json
{
  "mensaje": "Retiro programado correctamente",
  "retiro": {
    "id": "f274b15b-c227-4211-a554-4f367bb4e1ae",
    "lugar": "La Plata, Buenos Aires",
    "fecha_programada": "2026-10-27T20:13:00-03:00",
    "url_seguimiento": "https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex/retiros/f274b15b-c227-4211-a554-4f367bb4e1ae"
  }
}
```

Se conserva el UUID para consultas posteriores. La fecha de esa captura corresponde a una prueba anterior; no debe reutilizarse como alta futura.

### 4.4. Seguimiento y estado

`GET /retiros/{uuid}` responde **200 OK** sin Basic Auth. La captura devuelve:

```json
{
  "id": "f274b15b-c227-4211-a554-4f367bb4e1ae",
  "estado": "RETIRADO",
  "fecha_programada": "2026-10-27T20:13:00-03:00"
}
```

| Condición al consultar | Estado |
|---|---|
| Aún no llegó la fecha programada | `PROGRAMADO` |
| Se alcanzó o superó la fecha programada | `RETIRADO` |

La lógica expuesta es:

```js
Date.now() >= new Date(fechaProgramada).getTime()
  ? "RETIRADO"
  : "PROGRAMADO"
```

**RETIRADO significa que se alcanzó la fecha.** No hay confirmación manual, cron jobs ni cambio persistido de estado. El estado se calcula en cada consulta; por tanto, no acredita por sí mismo que un operador haya retirado físicamente el paquete.

### 4.5. Historial paginado

`GET /retiros?pagina=1&limite=10`, con Basic Auth, lista exclusivamente los retiros del cliente autenticado.

| Parámetro | Valor predeterminado | Rango |
|---|---|---|
| `pagina` | 1 | 1–100000 |
| `limite` | 10 | 1–50 |

La respuesta contiene `pagina`, `limite`, `total`, `total_paginas` y `retiros`. Cada retiro mostrado en la captura incluye `id`, `lugar`, `fecha_programada`, `estado` y `url_seguimiento`. La prueba muestra `total: 11`, `limite: 10` y `total_paginas: 2`. La captura es parcial y no enumera los once objetos completos.

### 4.6. Errores

Formato común:

```json
{ "error": "Descripción del problema" }
```

| HTTP | Significado | Causas documentadas |
|---|---|---|
| 400 | Bad Request | JSON, lugar, fecha, UUID o paginación inválidos |
| 401 | Unauthorized | Credenciales ausentes/incorrectas o usuario inactivo |
| 404 | Not Found | Retiro inexistente o ruta no implementada |
| 405 | Method Not Allowed | Método incorrecto; informa los permitidos |
| 500 | Internal Server Error | Fallo interno, acceso a BD o error inesperado |

Un UUID con formato inválido produce `400`; un UUID válido pero no registrado, `404`. Una fecha pasada se rechaza antes de registrar el retiro: no se crea ningún registro.

Mensajes observados en las capturas:

```json
{ "error": "La fecha programada debe ser posterior a la fecha y hora actual" }
```

```json
{ "error": "Credenciales inválidas o faltantes" }
```

### 4.7. Ejemplos de integración originales

Variables de entorno: `FEDEX_URL`, `FEDEX_USER`, `FEDEX_PASS`.

**Node.js 18+ / fetch:**

```js
const base = process.env.FEDEX_URL;
const user = process.env.FEDEX_USER;
const pass = process.env.FEDEX_PASS;
const auth = Buffer.from(`${user}:${pass}`).toString("base64");

const r = await fetch(`${base}/retiros`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Basic ${auth}`,
  },
  body: JSON.stringify({
    lugar: "La Plata, Buenos Aires",
    fecha_programada: "2026-12-15T15:00:00",
  }),
});
const data = await r.json();
if (!r.ok) throw Error(data.error ?? `HTTP ${r.status}`);
console.log(data.retiro.id);
```

**Python / requests**, preparación: `pip install requests`.

```python
import os
import requests

base = os.environ["FEDEX_URL"]
auth = (os.environ["FEDEX_USER"], os.environ["FEDEX_PASS"])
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

## 5. Obras sociales: cobertura y demandas

**Fuente:** API Obra Social - Grupo 9.pdf. Integrantes: Castro Carlo, Conde Nicolás, Gatica Catalina y Rivas Luca.

### 5.1. Acceso y OpenAPI

Base: `https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api`.

OpenAPI: <https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api/openapi.json>.

La presentación indica insertar esa URL en la sección **File** de <https://editor.swagger.io> para visualizar la documentación. El contenido remoto de ese OpenAPI no forma parte de los archivos adjuntos ni fue consultado en esta compilación.

El acceso requiere la API key asignada al grupo en el header **`x-api-key`**, nombre visible en el error de la captura. Sin clave o con clave inválida responde `401`.

### 5.2. Operaciones documentadas

Las rutas y métodos siguientes se observan en las capturas; las URLs de simulación deben tomarse de las respuestas.

| Método | Ruta relativa a `BASE_OS` | Operación |
|---|---|---|
| GET | `/obras-sociales` | Listado, paginación y búsqueda |
| POST | `/solicitudes` | Crear solicitud de cobertura |
| GET | `/solicitudes/{id}` | Consultar solicitud |
| POST | `/simulacion/{token}/autorizar` | Simular autorización de solicitud o demanda |
| POST | `/simulacion/{token}/rechazar` | Simular rechazo de solicitud o demanda |
| POST | `/solicitudes/{id}/demanda` | Cargar PDF de demanda |

La diapositiva indica que la API requiere clave para acceder. No especifica por separado excepciones de autenticación para las URLs de simulación; no se debe asumir que son públicas.

### 5.3. Listar y buscar obras sociales

```http
GET /obras-sociales?por_pagina=3
x-api-key: <clave del grupo>
```

`por_pagina` indica la cantidad de resultados por página. La captura de validación exige un entero entre **1 y 100**. La respuesta de listado muestra:

- `datos`: colección de obras sociales.
- `pagina`, `por_pagina`, `total` y `total_paginas`: metadatos de paginación.
- Cada obra social incluye `id`, `rnos_codigo`, `nombre`, `sigla` y `porcentaje_cobertura`.

El ejemplo con tres resultados muestra `pagina: 1`, `por_pagina: 3`, `total: 20` y `total_paginas: 7`. Las obras visibles son Accord Salud (`DEMO-006`, 50 %), Federada Salud (`DEMO-010`, 40 %) y Galeno (`DEMO-003`, 70 %); `sigla` es `null` en esos tres ejemplos.

Se puede buscar por **nombre, sigla o código RNOS**, código del Registro Nacional de Obras Sociales:

```http
GET /obras-sociales?buscar=osde
```

La captura devuelve una obra con `nombre: "OSDE"`, `sigla: "OSDE"`, `rnos_codigo: "DEMO-001"` y `porcentaje_cobertura: 80`. Los metadatos son `pagina: 1`, `por_pagina: 20`, `total: 1`, `total_paginas: 1`. El valor 20 se observa en ese ejemplo; las diapositivas no enuncian expresamente todos los valores predeterminados ni el contrato completo del parámetro para cambiar de página.

**Discrepancia conservada:** el texto de la diapositiva de error escribe `por_pag=abc`, pero la captura usa `por_pagina=abc` y el error identifica `por_pagina`. Para integrar, usar `por_pagina`.

### 5.4. Crear solicitud de cobertura

```http
POST /solicitudes
x-api-key: <clave del grupo>
Content-Type: application/json
```

```json
{
  "obra_social_id": "<id de la obra social>",
  "paciente_nombre": "Ana Pérez",
  "fecha": "2026-11-02",
  "referencia_externa": "estudio-123"
}
```

La explicación enumera id de obra social, nombre del paciente, fecha e id del estudio. **En el JSON visible el identificador del estudio aparece como `referencia_externa`**, no como `estudio_id`. Además, otra captura muestra `referencia_externa: null`; la obligatoriedad exacta de ese campo no queda completamente aclarada por el material. Se conserva esta diferencia sin convertir la enumeración conceptual en un esquema nuevo.

La fecha tiene formato **Año-Mes-Día (`YYYY-MM-DD`)**. Faltantes y fechas inválidas generan `400`, con el detalle del campo afectado.

El alta exitosa responde **201 Created**, estado `pendiente`, información de la solicitud y dos URLs para simular autorización o rechazo.

### 5.5. Estructura de una solicitud

| Campo observado | Contenido |
|---|---|
| `id` | UUID de la solicitud |
| `estado` | `pendiente`, `autorizada`, `rechazada` o `demanda_en_curso`, según las capturas |
| `obra_social` | Objeto con `id`, `rnos_codigo`, `nombre` |
| `paciente_nombre` | Nombre del paciente del ejemplo |
| `fecha` | Fecha en formato `YYYY-MM-DD` |
| `referencia_externa` | Referencia como `estudio-123` o `null` |
| `porcentaje_cobertura` | `null` pendiente; porcentaje al autorizar |
| `motivo_rechazo` | `null` o motivo del rechazo |
| `resuelta_at` | `null` sin resolución o marca temporal de resolución |
| `creada_at` | Marca temporal de creación |
| `demandas_presentadas` | Cantidad de demandas presentadas |
| `urls_simulacion` | Objeto con URLs `autorizar` y `rechazar` |

Ejemplo integrado con los valores principales de la captura de creación. Los marcadores entre ángulos se usan donde corresponde copiar los valores devueltos, no como valores para enviar:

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
  "demandas_presentadas": 0,
  "urls_simulacion": {
    "autorizar": "<URL devuelta por la API>",
    "rechazar": "<URL devuelta por la API>"
  }
}
```

En esa captura, las URLs usan el token `9294c080-9279-4bf6-89da-a08b7f3f7120`, distinto del UUID de solicitud. No se debe construir la URL de simulación sustituyendo el token por el id de solicitud.

### 5.6. Consultar, autorizar y rechazar

**Consulta:** `GET /solicitudes/18f5c467-8a64-4acb-b621-3bec228c8d7f`, con respuesta `200 OK` e información de la solicitud.

**Autorización inicial:** enviar `POST` a `urls_simulacion.autorizar`. La captura no muestra un cuerpo requerido para esta operación inicial. Cambia a `autorizada` y devuelve toda la información; en el ejemplo de Federada Salud asigna `porcentaje_cobertura: 40` y completa `resuelta_at`.

**Rechazo:** enviar `POST` a `urls_simulacion.rechazar` con un JSON que incluya `motivo`:

```json
{
  "motivo": "No hay evidencia suficiente de que el estudio mejore la salud del paciente"
}
```

Cambia a `rechazada`, registra `motivo_rechazo` y devuelve la información actualizada (`200 OK`). La captura utiliza otro paciente de ejemplo, Juan Gómez, fecha `2026-11-03` y referencia externa `null`.

### 5.7. Cargar una demanda

```http
POST /solicitudes/{id}/demanda
x-api-key: <clave del grupo>
Content-Type: multipart/form-data; boundary=<generado por el cliente>
```

La demanda debe ser **PDF**, con tamaño no superior a **5 MB**. Se envía en un campo **`archivo`** de tipo File dentro del FormData. La captura utiliza `ejemplo_demanda.pdf`.

Al usar un cliente que genera multipart (Postman, FormData o requests), dejar que ese cliente construya el header con su boundary. Esta es una aclaración de integración, no una regla adicional de negocio.

La captura de éxito devuelve **201 Created**, `estado: "demanda_en_curso"`, `demandas_presentadas: 1` y `resuelta_at: null`, junto con el resto de los datos y URLs de simulación.

**No puede cargarse otra demanda si existe una sin resolver**, es decir, sin fecha de resolución. El error es `409 Conflict`.

### 5.8. Resolver una demanda

Para autorizar, enviar `POST` a la URL de autorización recibida al cargar la demanda, incluyendo el porcentaje de cobertura:

```json
{ "porcentaje": 60 }
```

El campo de entrada es **`porcentaje`**; el campo de la respuesta es **`porcentaje_cobertura`**. Todas las obras sociales tienen un porcentaje predeterminado, pero ante una demanda puede variar y por eso se envía en el cuerpo. La captura devuelve `200 OK`, `estado: "autorizada"`, `porcentaje_cobertura: 60`, `motivo_rechazo: null`, una fecha de resolución y `demandas_presentadas: 1`.

Para rechazar, enviar `POST` a la URL de rechazo con el campo `motivo`. Tras resolverla mediante rechazo, se puede cargar otra demanda para intentar nuevamente la autorización.

La fuente advierte errores al usar una URL no válida o si la solicitud ya está autorizada. Para este último caso la captura documenta `409`; no especifica el código HTTP exacto de todos los casos de URL inválida.

### 5.9. Errores y cuerpos observados

Formato común observado:

```json
{
  "error": {
    "codigo": "<código de aplicación>",
    "mensaje": "<descripción>",
    "detalle": {}
  }
}
```

| HTTP | Código observado | Caso |
|---|---|---|
| 401 | `API_KEY_INVALIDA` | API key ausente o inválida |
| 400 | `VALIDACION` | Parámetro inválido, campo faltante o fecha inválida |
| 409 | `ESTADO_INVALIDO` | Demanda ya en curso o solicitud ya autorizada |

Ejemplo de autenticación:

```json
{
  "error": {
    "codigo": "API_KEY_INVALIDA",
    "mensaje": "Falta la API key o no es válida (header x-api-key)",
    "detalle": {}
  }
}
```

Ejemplo de paginación:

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

Si falta el nombre, se mantiene el mismo formato de validación y el elemento de `campos` es `{ "campo": "paciente_nombre", "problema": "es obligatorio" }`.

Ejemplo de demanda pendiente:

```json
{
  "error": {
    "codigo": "ESTADO_INVALIDO",
    "mensaje": "Ya hay una demanda en curso para esta solicitud",
    "detalle": { "estado_actual": "demanda_en_curso" }
  }
}
```

Ejemplo de solicitud ya autorizada:

```json
{
  "error": {
    "codigo": "ESTADO_INVALIDO",
    "mensaje": "La solicitud ya fue autorizada",
    "detalle": { "estado_actual": "autorizada" }
  }
}
```

## 6. Chatbot de GenLab

**Fuente:** Chatbot_GenLab_Datos_de_conexion-G10.md, módulo adicional 8 (M11). El texto completo se incorpora a continuación, conservando sus ejemplos, límites y recomendaciones. Se normalizan únicamente los corchetes de presentación alrededor de los valores de conexión: no forman parte de la URL ni de las claves.


Módulo adicional 8 (M11). Este archivo tiene lo que necesitan para usar el chatbot en el sistema de su grupo.

### 6.1. Datos de acceso

| Dato | Valor | Dónde va |
|---|---|---|
| URL | `https://vglzngsrbyagquqqmakf.supabase.co/functions/v1/chat` | Variable de entorno `CHATBOT_URL` |
| Clave publishable | `YOUR_API_KEY_HERE` | Header `apikey` (variable `CHATBOT_APIKEY`) |
| Token de su grupo | `70e841e8f9f02286a452ae1025033858a6e98d9efdb8c6fcd1618c695750dd1e` | Header `x-chatbot-token` (variable `CHATBOT_TOKEN`) |

- La URL y la clave publishable son iguales para todos los grupos.
- El **token es solo de su grupo**. Si se pierde o se filtra, avísennos y emitimos uno nuevo: el anterior deja de servir.
- **No suban el token a Git** ni lo usen en código que corra en el navegador. Guárdenlo en un archivo `.env` que esté en el `.gitignore`.

### 6.2. Verificar que el servicio está activo

Hagan un `GET` a la URL, sin credenciales (alcanza con abrirla en el navegador). Tiene que responder:

```json 
{"estado": "ok"}
```

Si responde `503`, el servicio está apagado por el momento.

### 6.3. Primera consulta

`POST` a la misma URL, con los dos headers y un JSON.

En macOS, Linux o Git Bash:

```bash
curl -X POST "$CHATBOT_URL" \
  -H "apikey: $CHATBOT_APIKEY" \
  -H "x-chatbot-token: $CHATBOT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "¿Qué es un exoma clínico?", "conversacion_id": null}'
```

En PowerShell (usen `curl.exe`, todo en una línea y con las comillas del JSON escapadas):

```powershell
curl.exe -X POST $env:CHATBOT_URL -H "apikey: $env:CHATBOT_APIKEY" -H "x-chatbot-token: $env:CHATBOT_TOKEN" -H "Content-Type: application/json" -d '{\"mensaje\": \"¿Qué es un exoma clínico?\", \"conversacion_id\": null}'
```

#### Qué manda el pedido

| Campo | Obligatorio | Detalle |
|---|---|---|
| `mensaje` | Sí | De 1 a 1000 caracteres, y no puede ser solo espacios. Sin datos personales. |
| `conversacion_id` | No | El que devolvió la respuesta anterior. Sin él se abre una conversación nueva. Hasta 200 caracteres. |

#### Qué devuelve (200)

```json
{
  "respuesta": "El exoma es la parte del ADN que tiene las instrucciones para fabricar proteínas...",
  "conversacion_id": "6ba1b3fd-9a65-48d7-8c8c-a805cd6e7239",
  "tipo": "respuesta"
}
```

El `tipo` tiene cuatro valores posibles:

| `tipo` | Cuándo | Qué hacer |
|---|---|---|
| `respuesta` | La consulta es del tema y hay información. También saludos y agradecimientos. | Mostrar la respuesta. |
| `fuera_de_alcance` | No es sobre estudios genéticos. | Mostrar la respuesta. |
| `derivar_medico` | Pide un diagnóstico, interpretar su resultado, o habla de síntomas propios o tratamientos. | Mostrar la respuesta. **No ofrecer contacto con el laboratorio.** |
| `sin_informacion` | Es del tema, pero la base no tiene lo necesario. | Mostrar la respuesta. |

En los cuatro casos, muestren el texto de `respuesta` tal cual.

### 6.4. Seguir una conversación

Guarden el `conversacion_id` de la primera respuesta y mándenlo en los mensajes siguientes. Así el servicio entiende preguntas como «¿y cómo se hereda?».

- Se recuerdan los últimos 6 intercambios.
- La conversación se olvida a los 30 minutos sin mensajes.
- Es solo de su grupo: otro grupo no la puede ver aunque use el mismo identificador.

### 6.5. Errores y qué hacer

Todos devuelven un JSON con la clave `detail`.

| Código | Cuándo | Qué hacer |
|---|---|---|
| `401` | Falta la `apikey` o el token, o son incorrectos | Es un error de configuración de ustedes. Revisen los dos valores. No se lo muestren al paciente. |
| `422` | Mensaje vacío, solo espacios, de más de 1000 caracteres, o con formato incorrecto | Validen el mensaje en su pantalla antes de enviarlo. El `detail` es una lista que dice qué campo falló. |
| `429` | Pasaron el límite de consultas | Esperen los segundos del header `Retry-After` y reintenten **una sola vez**. |
| `503` | El chatbot está apagado | Muestren el `detail` tal cual y no reintenten en bucle. |
| `500` | Falla interna del servicio | Muestren un mensaje genérico y reintenten más tarde. |
| `405` | Método distinto de `GET` o `POST` | Revisen el método del pedido. |

Si la inteligencia artificial del servicio falla, **no hay error**: el chatbot responde igual con la información de su base y devuelve `200`. El formato de la respuesta es el mismo.

### 6.6. Ejemplo en código (desde su servidor)

Un solo archivo conoce el chatbot, así si algo cambia se arregla en un único lugar. Siempre con timeout, para que su aplicación no se cuelgue.

```js
// src/api/chatbot.js: único archivo que conoce el chatbot
const CHATBOT_URL = process.env.CHATBOT_URL;
const CHATBOT_APIKEY = process.env.CHATBOT_APIKEY;
const CHATBOT_TOKEN = process.env.CHATBOT_TOKEN;

export async function askChatbot(message, conversationId = null) {
  const response = await fetch(CHATBOT_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      apikey: CHATBOT_APIKEY,
      "x-chatbot-token": CHATBOT_TOKEN,
    },
    body: JSON.stringify({ mensaje: message, conversacion_id: conversationId }),
    signal: AbortSignal.timeout(20000),
  });

  if (response.status === 429) {
    const seconds = Number(response.headers.get("Retry-After")) || 5;
    throw Object.assign(new Error("Demasiadas consultas"), { retryAfter: seconds });
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw Object.assign(new Error("Chatbot no disponible"), {
      status: response.status,
      detail: body.detail,
    });
  }
  return response.json(); // { respuesta, conversacion_id, tipo }
}
```

Para trabajar sin depender del servicio, hagan una versión falsa de `askChatbot` que devuelva `{ respuesta, conversacion_id, tipo }`.

### 6.7. Reglas importantes

1. **Llamen siempre desde su backend.** El frontend le habla a su backend, y el backend al chatbot. El token en el navegador queda a la vista de cualquiera.
2. **No manden datos personales:** ni nombre, ni DNI, ni mail, ni teléfono, ni resultados de un paciente. El servicio tapa mails y números largos, pero **no nombres**.
3. **Respeten los límites:** 1000 caracteres por mensaje y 20 consultas por minuto por grupo. No hagan consultas automáticas en bucle.
4. **Usen siempre un timeout** (por ejemplo, 20 segundos).
5. **Muestren que es un asistente automático** y que no reemplaza a un médico.

### 6.8. Limitaciones

- Responde **solo** sobre estudios genéticos y las patologías lisosomales: Fabry, Pompe, mucopolisacaridosis tipo 1, Gaucher y ASMD. Lo demás da `fuera_de_alcance`.
- No da diagnósticos, no interpreta resultados de una persona y no habla de tratamientos.
- Usa servicios de IA gratuitos, sin garantía de disponibilidad. Cuando fallan, responde con reglas y con el texto de su base, que es más literal.
- La base de conocimiento está en estado borrador, pendiente de validación. Las preguntas sobre plazos, precios o trámites dan `sin_informacion`.

### 6.9. Material y ayuda

- Presentación con probador interactivo: https://santiagoc1.github.io/GenLab_Presentacion/#10

Si algo no anda, escríbannos con el **código de estado y el mensaje** que ven.

## 7. Criterios para la integración

Estas indicaciones organizan el uso de los contratos anteriores; no agregan endpoints ni capacidades a los servicios.

### 7.1. Configuración y separación por servicio

Mantener una configuración por servicio: URL base, credenciales, timeout y tratamiento de errores. Las claves de CDSS y Obras Sociales son distintas aunque correspondan al mismo grupo. La clave publishable del chatbot no sustituye su token, y ninguna de ellas sustituye Basic Auth de FedEx.

| Servicio | Datos de configuración |
|---|---|
| CDSS | URL base y clave de grupo para `X-API-Key` |
| FedEx | `FEDEX_URL`, `FEDEX_USER`, `FEDEX_PASS` |
| Obras sociales | URL base y clave de grupo para `x-api-key` |
| Chatbot | `CHATBOT_URL`, `CHATBOT_APIKEY`, `CHATBOT_TOKEN` |

El chatbot exige llamadas desde el backend. En FedEx también se presenta una integración desde el backend cliente. Para los otros adaptadores, centralizar el acceso en el backend es una recomendación de integración que evita dispersar las credenciales en el frontend.

### 7.2. Fechas y parámetros: diferencias que deben conservarse

| Aspecto | CDSS | FedEx | Obras sociales | Chatbot |
|---|---|---|---|---|
| Entrada principal | `sintomas`, códigos como strings | `lugar`, `fecha_programada` | Datos de solicitud y PDF de demanda | `mensaje`, `conversacion_id` |
| Fechas de entrada documentadas | No corresponde | `YYYY-MM-DDTHH:mm:ss`, futuro, UTC−3 implícito, sin sufijo | `YYYY-MM-DD` | No se envía fecha como campo del mensaje |
| Paginación documentada | No detallada | `pagina`, `limite` | `por_pagina`; respuesta con `pagina` | No corresponde |
| Validación de entrada | 422 | 400 | 400 | 422 |
| Error principal | `detail` y código estable, esquema completo no incluido | `error` como texto | `error` como objeto | `detail` |

No aplicar una única transformación de fechas o un único lector de errores a los cuatro servicios. Para JSON usar `Content-Type: application/json`; la demanda de Obras Sociales requiere multipart con archivo binario.

### 7.3. Identificadores y resultados

- CDSS: conservar códigos SNOMED como cadenas y contemplar empates. Una sugerencia no debe convertirse en diagnóstico confirmado.
- FedEx: guardar el UUID y la URL de seguimiento devueltos. `RETIRADO` se calcula por fecha.
- Obras sociales: guardar id de solicitud y URLs de simulación. El token de simulación y el id de solicitud son identificadores diferentes. Diferenciar porcentaje de entrada (`porcentaje`) y de respuesta (`porcentaje_cobertura`).
- Chatbot: guardar el `conversacion_id` por conversación, enviarlo en mensajes sucesivos y mostrar `respuesta` tal cual para los cuatro tipos documentados.

### 7.4. Errores, reintentos y pruebas

Conservar HTTP, código de aplicación y mensaje cuando estén disponibles. Un `401` requiere corregir credenciales; repetir sin cambios no resuelve la configuración. Para el chatbot se debe respetar `Retry-After` ante `429` y reintentar una sola vez; no realizar bucles ante `503`. Los materiales no definen una política general de reintentos para los otros servicios ni mecanismos de idempotencia. No asumir que repetir un POST de alta evita duplicados.

Casos útiles de verificación, derivados de los ejemplos documentados:

| Servicio | Casos |
|---|---|
| CDSS | Health sin clave; clave inválida; catálogo; consulta con SNOMED; comparación de estrategias; cambio aislado por grupo; síntomas sin cardinales |
| FedEx | Alta futura válida; fecha pasada; sufijo de zona rechazado; lugar vacío o demasiado largo; listado propio; paginación fuera de rango; UUID inválido/inexistente; seguimiento sin Basic Auth |
| Obras sociales | Listado y búsqueda; `por_pagina` inválido; solicitud incompleta; autorización/rechazo; PDF de demanda; segunda demanda sin resolver; porcentaje al autorizar; solicitud ya autorizada |
| Chatbot | GET de salud; mensaje válido; seguimiento de conversación; cuatro valores de `tipo`; mensaje vacío/largo; credenciales incorrectas; 429 y Retry-After; 503; respuesta alternativa con 200 |

## 8. Inventario de credenciales

Se transcriben las credenciales incluidas en las fuentes, sin verificar su vigencia. Este documento contiene esos valores; para la implementación usar las variables de entorno y el tratamiento de tokens indicado en el material del chatbot.

### 8.1. CDSS — header `X-API-Key`

| Grupo | API key |
|---|---|
| 1 | `Pj_wcj-77uN5IeDvFbMNjvsyxNVT6y1smZKrFJdizQI` |
| 3 | `mCHCqJhA0bezo9DZWyS0T7VRSC25dwMKPS-obKD-i4c` |
| 4 | `gYRDxslCoTwNL6tsnozKebtEaS7tFJyelsX6HzfIOtg` |
| 5 | `_Zyko_Uajl4-PWFLplUfYvApTjR0OUG0lbu413zOAYA` |
| 6 | `KC9iJ-deOj0hjeBd1zxTU_4Ozm1SaZIbgxlmiJy4QDg` |
| 7 | `dBbhwUQ66CLq6YqIbxNkKE6NcKBHcBmhrxIXqS9OtJ0` |
| 8 | `1TtNXo-eI4TSPbbf0wZzAPlyysHw9zSwsdToEw847cM` |
| 9 | `JfjvtBNseFEIHV-FjdXU5HZ0cvQ0LrXknW3e_l0sI9A` |
| 10 | `USVoyBjpVWNJjw1-eTyPb0ZVfUybL4MfzT3r6Zb0M6A` |

La fuente no incluye una clave para el grupo 2 ni para el grupo 00; no se completan valores ausentes.

### 8.2. FedEx — Basic Auth

| Grupo | Usuario | Contraseña |
|---|---|---|
| 00 | `grupo00` | `7c5e7111e7d4ec5ea8451aba099105bcc200` |
| 01 | `grupo01` | `ca0beef3f61d89528a1671d9400403fae71e` |
| 02 | `grupo02` | `3dd3365b084bda8349f1bcc928be8550ccf3` |
| 03 | `grupo03` | `2e401d3ac2cd9e1e513c206721b12db0cbce` |
| 04 | `grupo04` | `861822f06cb11206b38a55962f27f8ac507d` |
| 05 | `grupo05` | `e5fbfa1489868380e283ea822389d26e0951` |
| 06 | `grupo06` | `f9afe8e887e3ef84477345c7eaf47518c4d2` |
| 07 | `grupo07` | `03b51e2338622d98449e4bdca4d27d478bf6` |
| 08 | `grupo08` | `557b731e86e978e953e5e0981e1c234282bf` |
| 09 | `grupo09` | `d8587486051da3302d394af4b0d3b9b0360a` |
| 10 | `grupo10` | `3ee93c5477c960e27ec38ca1f2aee47321fa` |

Grupo 00 está reservado para pruebas.

### 8.3. Obras sociales — header `x-api-key`

| Grupo | API key |
|---|---|
| 01 | `osk_Pn6LPMR56wp-iipOcdhoEieLlrCsV_UI` |
| 02 | `osk_50Dnj_1G2rYwSKFGIGkzwc4GwgsA9EWZ` |
| 03 | `osk_fNCuEURLz3lrk3c4cTziCGhaMEZMRWZZ` |
| 04 | `osk_ti_HqZaLcAlG6keepRaBtkvTDtbkd2Nf` |
| 05 | `osk_fPERIKHBT-rUAkMmfXWz2hzCvjDUxVdc` |
| 06 | `osk_aikS4fsci0UXkB7RUAgR-mhvEJU1zAA8` |
| 07 | `osk_gDw5u5Tm60AmMIyoz_Z1L6dxiHy4PpAi` |
| 08 | `osk_gXOy_3o4d4KzcPI5Cmffwi7kqmnZkFDh` |
| 09 | `osk_01Co96COen2D1LIqjiwvJ18BG-WocwSp` |
| 10 | `osk_JvmH1tJIBzY_4oeiS55yVcDt-1_qAVeQ` |

### 8.4. Chatbot — headers `apikey` y `x-chatbot-token`

| Dato | Valor |
|---|---|
| `CHATBOT_URL` | `https://vglzngsrbyagquqqmakf.supabase.co/functions/v1/chat` |
| `CHATBOT_APIKEY` | `YOUR_API_KEY_HERE` |
| `CHATBOT_TOKEN` | `70e841e8f9f02286a452ae1025033858a6e98d9efdb8c6fcd1618c695750dd1e` |

La fuente se identifica como G10. La URL y la clave publishable son comunes a todos los grupos; el token suministrado corresponde al grupo destinatario del archivo, no debe reutilizarse como token universal. Si se pierde o filtra, el equipo proveedor puede emitir otro e invalidar el anterior.

## 9. Transcripción documental de respaldo

Este anexo conserva el texto extraído de cada página de los PDF, incluidos ejemplos, credenciales, créditos y cierres. Se mantiene separado de la guía organizada para permitir contrastar las fuentes sin perder expresiones originales. Las capturas de Postman se desarrollan en las secciones 4 y 5 porque su contenido gráfico no está íntegramente incluido en la capa de texto. Los espacios y saltos propios de las diapositivas se conservan en bloques de texto; las ligaduras tipográficas pueden reflejar la codificación del PDF.

### CDSS.pdf

#### Página 1

```text
Módulo 4: CDSS
Sistema de soporte a la decisión clínica · genExoma
```

#### Página 2

```text
Objetivo del módulo

Dada la lista de síntomas de un paciente,
sugiere qué patología lisosomal puede
tener.
●   Es una sugerencia, no un diagnóstico conﬁrmado.
●   Los síntomas entran como códigos SNOMED (ej.: 247398009 = Dolor neuropático).
●   Si ningún síntoma es cardinal, responde “no compatible con patologías lisosomales”.
●   Catálogo ﬁjo: Fabry, Pompe, Gaucher, ASMD y MPS I.
```

#### Página 3

```text
Acceso: dirección y clave
 ●   La dirección base es https://genexoma.onrender.com
     Guárdenla en su código y súmenle el endpoint:
     https://genexoma.onrender.com/api/v1/diagnostico

 ●   Cada grupo tiene su clave y la manda en el header de cada pedido. Sin clave → 401.

 ●   GET /health no pide clave: dice si el servicio y la base funcionan.



Dato de entrada (header):                        Datos de salida de GET /health:

X-API-Key: <clave del grupo>                     { "status": "ok", "db": "ok" }
```

#### Página 4

```text
Endpoints
   Método   Endpoint

   GET      /health

   GET      /api/v1/patologias

   GET      /api/v1/estrategias

   POST     /api/v1/diagnostico

   GET      /api/v1/configuracion

   PUT      /api/v1/configuracion/estrategia
```

#### Página 5

```text
Ver el catálogo de patologías
GET    /api/v1/patologias


 Datos de entrada               Datos de salida
 Solo tu clave, en el header.   Las 5 patologías, cada una con sus
                                síntomas y cuáles son cardinales.


                                { "codigo": "FABRY",
 X-API-Key: <clave>               “nombre”: “Enfermedad de
                                Fabry”,
                                  "sintomas": [ … ] }
```

#### Página 6

```text
Ver las estrategias
GET    /api/v1/estrategias


 Datos de entrada               Datos de salida
 Solo tu clave, en el header.   MAYOR_CANTIDAD_SINTOMAS
                                Gana la de más síntomas en común.

                                MAYOR_CANTIDAD_CARDINALES
                                Gana la de más cardinales en común.
 X-API-Key: <clave>
                                MENOR_DIFERENCIA
                                Gana a la que le faltan menos síntomas.
```

#### Página 7

```text
Pedir una sugerencia
POST    /api/v1/diagnostico


 Datos de entrada                       Datos de salida
 Tu clave y los síntomas del paciente   La patología sugerida (varias si
 (códigos SNOMED).                      empatan) y las 3 que más coinciden.

                                        { "compatible": true,
                                          "estrategia": "…",
 { "sintomas": [
                                          "patologias": [ … ],
   "247398009",
                                          "ranking": [ … ],
   "29738008" ] }
                                          "mensaje": null }
```

#### Página 8

```text
Ver y cambiar la estrategia
Ver                                 Cambiar
GET /api/v1/configuracion           PUT /api/v1/configuracion/
                                    estrategia

Entrada: tu clave.                  Entrada: tu clave y la nueva estrategia.
Salida: tu grupo y su estrategia.   Salida: tu grupo con la nueva.


{ "cliente": "Grupo 3",             { "estrategia":
  "estrategia": "…" }                 "MENOR_DIFERENCIA" }
```

#### Página 9

```text
Misma consulta, distinta estrategia
Paciente con dolor neuropático y esplenomegalia:

Estrategia del grupo                              El CDSS sugiere

MAYOR_CANTIDAD_SINTOMAS                           Fabry y Gaucher (empatan)

MAYOR_CANTIDAD_CARDINALES                         Fabry y Gaucher (empatan)

MENOR_DIFERENCIA                                  Gaucher



El cambio de estrategia afecta solo a tu grupo.
```

#### Página 10

```text
Códigos de respuesta
Si hay error: detail (mensaje para mostrar) · código (no cambia aunque cambie el texto)

Código    código                              Cuándo

401       API_KEY_INVALIDA                    Sin clave o clave inválida

404       RUTA_INEXISTENTE                    La URL no existe

405       METODO_NO_PERMITIDO                 Método equivocado

422       DATOS_INVALIDOS                     Datos mal enviados (dice qué campo y por qué)

500       ERROR_INTERNO                       Error inesperado del servidor

503       SERVICIO_NO_DISPONIBLE              /health sin conexión a la base
```

#### Página 11

```text
Claves de cada grupo
Grupo      API key (header X-API-Key)

Grupo 1    Pj_wcj-77uN5IeDvFbMNjvsyxNVT6y1smZKrFJdizQI

Grupo 3    mCHCqJhA0bezo9DZWyS0T7VRSC25dwMKPS-obKD-i4c

Grupo 4    gYRDxslCoTwNL6tsnozKebtEaS7tFJyelsX6HzfIOtg

Grupo 5    _Zyko_Uajl4-PWFLplUfYvApTjR0OUG0lbu413zOAYA

Grupo 6    KC9iJ-deOj0hjeBd1zxTU_4Ozm1SaZIbgxlmiJy4QDg

Grupo 7    dBbhwUQ66CLq6YqIbxNkKE6NcKBHcBmhrxIXqS9OtJ0

Grupo 8    1TtNXo-eI4TSPbbf0wZzAPlyysHw9zSwsdToEw847cM

Grupo 9    JfjvtBNseFEIHV-FjdXU5HZ0cvQ0LrXknW3e_l0sI9A

Grupo 10   USVoyBjpVWNJjw1-eTyPb0ZVfUybL4MfzT3r6Zb0M6A
```

### Presentacion_API_Fedex.pdf

#### Página 1

```text
I N T E G R AC I Ó N D E S I ST E M AS




API FedEx
Retiros programados
y seguimiento


 REST / JSON            SUPABASE         POSTMAN



GRUPO 3 · INTEGRANTES


Gabriel Enrique Guas Córdova             Sofia Spazzarini


Nicolas Montanari                        Nicolas Quiñones

Presentación API FedEx· 2026
```

#### Página 2

```text
0 1 / C O N T E XTO



¿Qué resuelve esta API?
El cliente indica dónde y cuándo debe retirarse el paquete.



      01                                               02                                   03


    Programar un retiro                              Consultar el estado                   Listar los retiros
    El cliente especifica el lugar y la fecha        Consultar por UUID si un retiro       Consultar el historial del cliente
    del retiro del paquete.                          continúa programado o ya alcanzó su   autenticado, con paginación.
                                                     fecha.




   La API registra las solicitudes y permite consultar su estado.



API FEDEX / SERVICIO DE RETIROS                                                                                                 02
```

#### Página 3

```text
02 / FLUJO DEL RETIRO



Cómo funciona el retiro
El cliente indica dónde y cuándo debe retirarse el paquete.



   0 1 / E TA PA                                    0 2 / E TA PA                                0 3 / E TA PA



   Datos del retiro                                 Registro de la solicitud                     Consulta de estado
   El cliente indica el lugar y la fecha            La API registra la solicitud de retiro       El cliente puede consultar el estado
   en la que debe realizarse el retiro              y devuelve un identificador único.           del retiro, que puede ser
   del paquete.                                                                                  PROGRAMADO o RETIRADO.




    El cliente conserva el UUID y consulta GET /retiros/{uuid}.
    La API recibe únicamente lugar y fecha; no requiere el contenido ni los datos del paquete.




API FEDEX / SERVICIO DE RETIROS                                                                                                         03
```

#### Página 4

```text
03 / ARQUITECTURA



Una integración HTTP sencilla
El backend del cliente consume una Edge Function desplegada en Supabase.




    S O L I C I TA                               VA L I DA Y P R O C E S A                           A L M AC E N A


    Sistema cliente                              API FedEx                                           PostgreSQL
    Backend cliente / Postman                    Edge Function · Deno / TypeScript                   Supabase · Persistencia




    Autenticación                     Validaciones                                   Tablas
    Basic Auth + bcrypt               JSON · fecha · lugar · UUID                    clientes_api · retiros




API FEDEX / SERVICIO DE RETIROS                                                                                                04
```

#### Página 5

```text
0 4 / C O N T R ATO R E S T



Los 3 endpoints
Rutas HTTP disponibles y sus requisitos de autenticación.



      POST
                      /retiros                          Programar un retiro nuevo    Sí · Basic Auth




      GET
                      /retiros                          Listar retiros del cliente   Sí · Basic Auth




      GET
                      /retiros/{uuid}                   Consultar estado por ID      No · seguimiento




   BASE       https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex

   GET /retiros: pagina 1–100000 (pred. 1) · limite 1–50 (pred. 10)

API FEDEX / SERVICIO DE RETIROS                                                                         05
```

#### Página 6

```text
0 5 / R E G L A S D E DATO S



Fechas simples para los consumidores
La API toma el horario argentino como contrato de entrada y salida.


    SOLICITUD POST                                                             N O R M A L I Z AC I Ó N



    JSON de entrada                                                            La API interpreta UTC−3

       {
           "lugar": "La Plata, Buenos Aires",
           "fecha_programada": "2026-11-10T15:00:00"
                                                                                15:00                      18:00
       }                                                                         Argentina                 UTC en base




     Sin sufijo horario en el POST                                             Respuesta: 2026-11-10T15:00:00-03:00




   El backend valida que la fecha exista, esté en el futuro y respete el formato YYYY-MM-DDTHH:mm:ss.




API FEDEX / SERVICIO DE RETIROS                                                                                          06
```

#### Página 7

```text
0 6 / P O S T M A N · CA S O R E A L



POST /retiros: alta exitosa
El cliente envía lugar y fecha, y la API devuelve un identificador único.


                                                                            P U N TO C L AV E



                                                                            201 Created

                                                                                JSON de entrada con
                                                                                lugar y fecha.


                                                                                Respuesta con UUID y
                                                                                URL de seguimiento.


                                                                                Fecha devuelta con
                                                                                UTC−3.

                                                                            Retiro registrado
                                                                            correctamente




API FEDEX / SERVICIO DE RETIROS                                                                        07
```

#### Página 8

```text
07 / P O S T M A N · S E G U I M I E N TO



GET /retiros/{uuid}: consultar estado
Un único identificador permite consultar el retiro, sin listar datos de otros clientes.


                                                                                          P U N TO C L AV E



                                                                                          200 OK

                                                                                              La URL incorpora el
                                                                                              UUID generado.


                                                                                              La respuesta expone
                                                                                              id, estado y fecha.


                                                                                              En la captura:
                                                                                              RETIRADO por fecha.
      RETIRADO significa que se alcanzó la fecha.
                                                                                          Seguimiento público por UUID




API FEDEX / SERVICIO DE RETIROS                                                                                          08
```

#### Página 9

```text
0 8 / P O S T M A N · H I S TO R I A L



GET /retiros: listado paginado
Cada cliente autenticado obtiene solamente sus propios retiros.


                                                                  P U N TO C L AV E



                                                                  200 OK

                                                                      La respuesta incluye
                                                                      pagina y limite.


                                                                      total: 11 retiros.




                                                                      total_paginas: 2 con
                                                                      límite 10.


                                                                  Filtro por cliente autenticado




API FEDEX / SERVICIO DE RETIROS                                                                    09
```

#### Página 10

```text
0 9 / P O S T M A N · VA L I DAC I Ó N



400 Bad Request: fecha pasada
La API rechaza datos inválidos antes de intentar registrar un retiro.


                                                                        P U N TO C L AV E



                                                                        400

                                                                            La fecha enviada ya
                                                                            había pasado.


                                                                            La API valida el
                                                                            horario y su formato.


                                                                            El error explica qué
                                                                            corregir.


                                                                        No se crea ningún retiro




API FEDEX / SERVICIO DE RETIROS                                                                     10
```

#### Página 11

```text
1 0 / P O S T M A N · S E G U R I DA D



401 Unauthorized: credenciales inválidas
La API exige Basic Auth para crear retiros y listar los del cliente autenticado.


                                                                                   P U N TO C L AV E



                                                                                   401

                                                                                       El servidor verifica
                                                                                       usuario y contraseña.


                                                                                       La contraseña se
                                                                                       contrasta con un hash
                                                                                       bcrypt.

                                                                                       Sin credenciales
                                                                                       válidas, no hay
                                                                                       acceso.

                                                                                   Usar siempre HTTPS




API FEDEX / SERVICIO DE RETIROS                                                                                11
```

#### Página 12

```text
11 / ERRORES HTTP



Respuestas de error implementadas
Los errores se devuelven como JSON: { "error": "Descripción del problema" }.


   HTTP              S I G N I F I CA D O        C UÁ N D O O C U R R E



   400               Bad Request                 Datos inválidos: JSON, lugar, fecha, UUID o paginación.



   401               Unauthorized                Credenciales Basic Auth ausentes, incorrectas o usuario inactivo.



   404               Not Found                   Retiro inexistente o ruta no implementada.



   405               Method Not Allowed          Método incorrecto. El servidor informa los permitidos.



   500               Internal Server Error       Error interno, acceso a BD o fallo inesperado.




API FEDEX / SERVICIO DE RETIROS                                                                                      12
```

#### Página 13

```text
1 2 / D E TA L L E D E E R R O R E S



Qué valida cada endpoint
Casos concretos que podemos reproducir en Postman.


    POST /RETIROS · 400                                                                G E T · VA L I DAC I O N E S


    Validaciones de entrada                                                            Consultas y rutas
          JSON válido y objeto con campos requeridos.                                      GET /retiros: pagina entre 1 y 100000.

          lugar: texto obligatorio, no vacío y hasta 500 caracteres.                       GET /retiros: limite entre 1 y 50.

          fecha_programada: texto YYYY-MM-DDTHH:mm:ss.                                     GET /retiros/{uuid}: UUID con formato válido.

          No se acepta sufijo de zona horaria (Z, -03:00, etc.).                           404: UUID correcto pero no registrado.

          Debe ser una fecha real y posterior al momento actual.                           405: método HTTP no permitido.




     500: consultar o guardar en PostgreSQL falla, o se produce un error inesperado.


API FEDEX / SERVICIO DE RETIROS                                                                                                            13
```

#### Página 14

```text
1 3 / LÓ G I CA D E N E G O C I O



Dos estados, sin tareas programadas
El estado se calcula en el momento de cada consulta.



     ANTES DE LA FECHA                                                          A L L L E GA R A L A F E C H A



     PROGRAMADO                                                                 RETIRADO



                                    Date.now() >= new Date(fechaProgramada).getTime()
                                                ? "RETIRADO" : "PROGRAMADO"




                                    No hay confirmación manual, cron jobs ni cambio persistido de estado.



API FEDEX / SERVICIO DE RETIROS                                                                                  14
```

#### Página 15

```text
1 4 / E J E M P LO D E I N T E G R AC I Ó N



Integración desde Node.js
El backend del cliente solicita retiros mediante HTTP y Basic Auth.


     E J E M P LO · N O D E . J S 1 8 + · F E TC H                     VA R I A B L E S D E E N TO R N O

     const base = process.env.FEDEX_URL;
     const user = process.env.FEDEX_USER;                                FEDEX_URL
     const pass = process.env.FEDEX_PASS;
     const auth = Buffer.from(`${user}:${pass}`).toString("base64");
                                                                         FEDEX_USER

     const r = await fetch(`${base}/retiros`, {
       method: "POST",                                                   FEDEX_PASS
       headers: { "Content-Type": "application/json",
                   Authorization: `Basic ${auth}` },
       body: JSON.stringify({
          lugar: "La Plata, Buenos Aires",
          fecha_programada: "2026-12-15T15:00:00"                      Respuesta 201:
       })
     });                                                               UUID del retiro y URL de
     const data = await r.json();                                      seguimiento.
     if (!r.ok) throw Error(data.error ?? `HTTP ${r.status}`);
     console.log(data.retiro.id);




API FEDEX / SERVICIO DE RETIROS                                                                            15
```

#### Página 16

```text
1 5 / E J E M P LO D E I N T E G R AC I Ó N



Integración desde Python
También se puede consultar el historial del cliente con requests.


     E J E M P LO · P Y T H O N · R E Q U E S T S                   P R E PA R AC I Ó N

     import os
     import requests                                                pip install requests

     base = os.environ["FEDEX_URL"]
     auth = (os.environ["FEDEX_USER"],
             os.environ["FEDEX_PASS"])                              GET /retiros
     r = requests.get(
         f"{base}/retiros",
                                                                    Basic Auth: solo recupera
         auth=auth,                                                 los retiros del cliente
         params={"pagina": 1, "limite": 10},                        autenticado.
         timeout=15,
     )
     r.raise_for_status()
     for retiro in r.json()["retiros"]:                             Para seguimiento por UUID
         print(retiro["id"], retiro["estado"])                      no se necesita Basic Auth.




API FEDEX / SERVICIO DE RETIROS                                                                  16
```

#### Página 17

```text
16 / GUÍA RÁPIDA



Cómo empezar a usar la API
Datos mínimos para consumir FedEx desde Postman o desde el backend de cada grupo.

   URL BASE         https://blcecvxqrkvotawkunxk.supabase.co/functions/v1/fedex




    01 AUTENTICACIÓN                                                                 02 ENDPOINTS

    Basic Auth                                                                         POST      /retiros
    Usuario y contraseña asignados a tu grupo.                                                   Crear un retiro · Basic Auth



      POST /retiros · BODY JSON
                                                                                       GET       /retiros
                                                                                                 Listar retiros propios · Basic Auth
       {
           "lugar": "La Plata, Buenos Aires",
           "fecha_programada": "2026-12-15T15:00:00"                                   GET       /retiros/{uuid}
       }                                                                                         Consultar estado · público por UUID


    Fecha futura · horario argentino · sin sufijo de zona.                           Listado: pagina=1 y limite=10 por defecto (máx. 50).



   Si el POST devuelve 201, guardá el UUID recibido para consultar el seguimiento.

API FEDEX / SERVICIO DE RETIROS                                                                                                             17
```

#### Página 18

```text
17 / PREGUNTAS




                                                        ?




¿Dudas?
 Consultas sobre los endpoints, la autenticación o el
 seguimiento de retiros.




API FEDEX / SERVICIO DE RETIROS                             18
```

#### Página 19

```text
18 / CIERRE




                                    Muchas gracias
                                  API FedEx · Retiros programados y seguimiento


                                                     GRUPO 3




API FEDEX / SERVICIO DE RETIROS                                                   19
```

#### Página 20

```text
19 / ACCESOS DE GRUPOS



Credenciales para los grupos
Usuarios habilitados para consumir la API · Grupo 00 reservado para pruebas.

   NOMBRE DEL GRUPO               USUARIO                  CONTRASEÑA


   Grupo 00                       grupo00                  7c5e7111e7d4ec5ea8451aba099105bcc200

   Grupo 01                       grupo01                  ca0beef3f61d89528a1671d9400403fae71e

   Grupo 02                       grupo02                  3dd3365b084bda8349f1bcc928be8550ccf3

   Grupo 03                       grupo03                  2e401d3ac2cd9e1e513c206721b12db0cbce

   Grupo 04                       grupo04                  861822f06cb11206b38a55962f27f8ac507d

   Grupo 05                       grupo05                  e5fbfa1489868380e283ea822389d26e0951

   Grupo 06                       grupo06                  f9afe8e887e3ef84477345c7eaf47518c4d2

   Grupo 07                       grupo07                  03b51e2338622d98449e4bdca4d27d478bf6

   Grupo 08                       grupo08                  557b731e86e978e953e5e0981e1c234282bf

   Grupo 09                       grupo09                  d8587486051da3302d394af4b0d3b9b0360a

   Grupo 10                       grupo10                  3ee93c5477c960e27ec38ca1f2aee47321fa



API FEDEX / SERVICIO DE RETIROS                                                                   20
```

### API Obra Social - Grupo 9.pdf

#### Página 1

```text
API de Obras Sociales
Grupo 9: Castro Carlo, Conde Nicolás, Gatica Catalina, Rivas Luca
```

#### Página 2

```text
URL base y openAPI
●   URL base:                                                   ●    URL de openAPI con documentación de la API*:
    https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api        https://bxsvmfesrtjrqubblgws.supabase.co/functions/v1/api/openapi.json




                                                                    *insertar la URL en la sección File de la página editor.swagger.io
```

#### Página 3

```text
El acceso? La API Key
●   La API key provista para cada grupo es necesaria para el acceso a la API, y
    debe enviarse como dato en el header. En caso contrario se obtiene el error
    401.
```

#### Página 4

```text
API Keys:
Grupo 01: osk_Pn6LPMR56wp-iipOcdhoEieLlrCsV_UI

Grupo 02: osk_50Dnj_1G2rYwSKFGIGkzwc4GwgsA9EWZ

Grupo 03: osk_fNCuEURLz3lrk3c4cTziCGhaMEZMRWZZ

Grupo 04: osk_ti_HqZaLcAlG6keepRaBtkvTDtbkd2Nf

Grupo 05: osk_fPERIKHBT-rUAkMmfXWz2hzCvjDUxVdc

Grupo 06: osk_aikS4fsci0UXkB7RUAgR-mhvEJU1zAA8

Grupo 07: osk_gDw5u5Tm60AmMIyoz_Z1L6dxiHy4PpAi

Grupo 08: osk_gXOy_3o4d4KzcPI5Cmffwi7kqmnZkFDh

Grupo 09: osk_01Co96COen2D1LIqjiwvJ18BG-WocwSp

Grupo 10: osk_JvmH1tJIBzY_4oeiS55yVcDt-1_qAVeQ
```

#### Página 5

```text
Listado de obras sociales
●   Pueden solicitar un listado de obras
    sociales indicando en la URL la cantidad
    de resultados que quieran mostrar en la
    página. Esta cantidad se ingresa como
    parámetro en la URL.
    Por ejemplo solicitar 3 obras sociales por
    página:

<base_url>/obras-sociales?por_pagina=3
```

#### Página 6

```text
Error en el listado de
    obras sociales!
●    Si se envía un parámetro
     inválido, se obtiene el
     error 400.

Por ejemplo: por_pag= abc
```

#### Página 7

```text
Búsqueda de una obra social
 ●     Pueden solicitar información de una obra social
       específica buscándola por su nombre, sigla o
       código RNOS*. El dato buscado se envía como
       parámetro en la URL.

       Por ejemplo “osde”:
       <base_url>/obras-sociales?buscar=osde




* El código RNOS es el código del Registro Nacional de Obras Sociales
```

#### Página 8

```text
Crear una solicitud de cobertura
●    Para realizar una solicitud de
     cobertura, se debe enviar un request
     con los siguientes parámetros en el
     body:
      ○   id de obra social
      ○   nombre del paciente
      ○   fecha
      ○   id del estudio
●    La api va a devolver la información de
     la solicitud en estado “pendiente” y
     las dos url para simular la
     autorización o el rechazo de la
     misma.
```

#### Página 9

```text
Error en la creación de la solicitud!
 ●     Si no se envían todos los
       parámetros, se obtiene el error 400
       y en el body del response se
       obtiene el informe del parámetro
       faltante. Va a pasar lo mismo si se
       ingresa una fecha inválida*.
       Por ejemplo si falta el nombre del
       paciente en el body:




*El formato de las fechas es Año-Mes-Día
```

#### Página 10

```text
Consultar el estado de una solicitud
●    Pueden consultar el estado de una
     solicitud ya creada indicando el id de
     la solicitud como parámetro en la URL.
     Por ejemplo queremos consultar la
     solicitud creada previamente con id

“18f5c467-8a64-4acb-b621-3bec228c8d7f”
```

#### Página 11

```text
Autorización de la solicitud
●    Cuando usen la URL para autorizar
     la solicitud, la api va a actualizar el
     estado de la misma a “autorizada” y
     va a devolver de nuevo toda su
     información
```

#### Página 12

```text
Rechazo de la solicitud
●    Para simular el rechazo de la solicitud,
     se debe enviar una request a la URL
     obtenida en la creación de la solicitud,
     y agregar el motivo como dato en el
     body.
     Luego la api va a actualizar el estado
     de la solicitud a “rechazada”, y va a
     registrar el motivo del rechazo.
```

#### Página 13

```text
Carga de una demanda
●   Cuando se vaya a enviar una
    demanda a la API, debe ser en
    formato pdf y no debe superar los
    5MB. Este pdf lo deben cargar en
    un campo llamado “archivo” dentro
    del formData que va a ir en el body
    de la request, como se puede ver
    en la imagen.
```

#### Página 14

```text
Error al cargar otra demanda!
●    Si la solicitud tiene una demanda
     cargada, pero esta no se resolvió
     (o sea que no tiene fecha de
     resolución), no se va a poder
     cargar otra, y la api va a devolver
     un error 409
```

#### Página 15

```text
Autorización o rechazo de la demanda de una solicitud
 ●     Para simular que se autoriza la demanda y
       la solicitud que la tiene registrada, se debe
       enviar una request a la URL que recibieron
       al cargar la demanda. Esta request debe
       tener el porcentaje de la cobertura* como
       dato en el body.
 ●     Para simular que se rechaza la demanda y
       la solicitud, es el mismo procedimiento
       enviando una request a la url de rechazo,
       agregando el motivo como dato en el
       body. Luego se puede cargar otra
       demanda para intentar autorizar la
       solicitud de nuevo
*Todas las obras sociales tienen un porcentaje por defecto, pero ante una demanda,
este puede variar y por eso se envía como body.
```

#### Página 16

```text
Error al autorizar la solicitud
●    Se puede generar un error al
     querer autorizar una demanda si no
     se realiza la request a una URL
     válida, o si la solicitud ya está
     autorizada.
     Por ejemplo si la solicitud ya está
     autorizada:
```

#### Página 17

```text
Gracias por su atención!
Grupo 9: Castro Carlo, Conde Nicolás, Gatica Catalina, Rivas Luca
```

### Archivo Markdown original del chatbot

Se conserva también el archivo original, incluidos los corchetes de presentación de los valores de acceso y el ejemplo original de PowerShell. La sección 6 normaliza únicamente esos corchetes.

````markdown
# Chatbot de GenLab: cómo conectarse

Módulo adicional 8 (M11). Este archivo tiene lo que necesitan para usar el chatbot en el sistema de su grupo.

## 1. Datos de acceso

| Dato | Valor | Dónde va |
|---|---|---|
| URL | `[https://vglzngsrbyagquqqmakf.supabase.co/functions/v1/chat]` | Variable de entorno `CHATBOT_URL` |
| Clave publishable | `[YOUR_API_KEY_HERE]` | Header `apikey` (variable `CHATBOT_APIKEY`) |
| Token de su grupo | `[70e841e8f9f02286a452ae1025033858a6e98d9efdb8c6fcd1618c695750dd1e]` | Header `x-chatbot-token` (variable `CHATBOT_TOKEN`) |

- La URL y la clave publishable son iguales para todos los grupos.
- El **token es solo de su grupo**. Si se pierde o se filtra, avísennos y emitimos uno nuevo: el anterior deja de servir.
- **No suban el token a Git** ni lo usen en código que corra en el navegador. Guárdenlo en un archivo `.env` que esté en el `.gitignore`.

## 2. Verificar que el servicio está activo

Hagan un `GET` a la URL, sin credenciales (alcanza con abrirla en el navegador). Tiene que responder:

```json 
{"estado": "ok"}
```

Si responde `503`, el servicio está apagado por el momento.

## 3. Primera consulta

`POST` a la misma URL, con los dos headers y un JSON.

En macOS, Linux o Git Bash:

```bash
curl -X POST "$CHATBOT_URL" \
  -H "apikey: $CHATBOT_APIKEY" \
  -H "x-chatbot-token: $CHATBOT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "¿Qué es un exoma clínico?", "conversacion_id": null}'
```

En PowerShell (usen `curl.exe`, todo en una línea y con las comillas del JSON escapadas):

```powershell
curl.exe -X POST $env:CHATBOT_URL -H "apikey: $env:CHATBOT_APIKEY" -H "x-chatbot-token: $env:CHATBOT_TOKEN" -H "Content-Type: application/json" -d '{\"mensaje\": \"¿Qué es un exoma clínico?\", \"conversacion_id\": null}'
```

### Qué manda el pedido

| Campo | Obligatorio | Detalle |
|---|---|---|
| `mensaje` | Sí | De 1 a 1000 caracteres, y no puede ser solo espacios. Sin datos personales. |
| `conversacion_id` | No | El que devolvió la respuesta anterior. Sin él se abre una conversación nueva. Hasta 200 caracteres. |

### Qué devuelve (200)

```json
{
  "respuesta": "El exoma es la parte del ADN que tiene las instrucciones para fabricar proteínas...",
  "conversacion_id": "6ba1b3fd-9a65-48d7-8c8c-a805cd6e7239",
  "tipo": "respuesta"
}
```

El `tipo` tiene cuatro valores posibles:

| `tipo` | Cuándo | Qué hacer |
|---|---|---|
| `respuesta` | La consulta es del tema y hay información. También saludos y agradecimientos. | Mostrar la respuesta. |
| `fuera_de_alcance` | No es sobre estudios genéticos. | Mostrar la respuesta. |
| `derivar_medico` | Pide un diagnóstico, interpretar su resultado, o habla de síntomas propios o tratamientos. | Mostrar la respuesta. **No ofrecer contacto con el laboratorio.** |
| `sin_informacion` | Es del tema, pero la base no tiene lo necesario. | Mostrar la respuesta. |

En los cuatro casos, muestren el texto de `respuesta` tal cual.

## 4. Seguir una conversación

Guarden el `conversacion_id` de la primera respuesta y mándenlo en los mensajes siguientes. Así el servicio entiende preguntas como «¿y cómo se hereda?».

- Se recuerdan los últimos 6 intercambios.
- La conversación se olvida a los 30 minutos sin mensajes.
- Es solo de su grupo: otro grupo no la puede ver aunque use el mismo identificador.

## 5. Errores y qué hacer

Todos devuelven un JSON con la clave `detail`.

| Código | Cuándo | Qué hacer |
|---|---|---|
| `401` | Falta la `apikey` o el token, o son incorrectos | Es un error de configuración de ustedes. Revisen los dos valores. No se lo muestren al paciente. |
| `422` | Mensaje vacío, solo espacios, de más de 1000 caracteres, o con formato incorrecto | Validen el mensaje en su pantalla antes de enviarlo. El `detail` es una lista que dice qué campo falló. |
| `429` | Pasaron el límite de consultas | Esperen los segundos del header `Retry-After` y reintenten **una sola vez**. |
| `503` | El chatbot está apagado | Muestren el `detail` tal cual y no reintenten en bucle. |
| `500` | Falla interna del servicio | Muestren un mensaje genérico y reintenten más tarde. |
| `405` | Método distinto de `GET` o `POST` | Revisen el método del pedido. |

Si la inteligencia artificial del servicio falla, **no hay error**: el chatbot responde igual con la información de su base y devuelve `200`. El formato de la respuesta es el mismo.

## 6. Ejemplo en código (desde su servidor)

Un solo archivo conoce el chatbot, así si algo cambia se arregla en un único lugar. Siempre con timeout, para que su aplicación no se cuelgue.

```js
// src/api/chatbot.js: único archivo que conoce el chatbot
const CHATBOT_URL = process.env.CHATBOT_URL;
const CHATBOT_APIKEY = process.env.CHATBOT_APIKEY;
const CHATBOT_TOKEN = process.env.CHATBOT_TOKEN;

export async function askChatbot(message, conversationId = null) {
  const response = await fetch(CHATBOT_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      apikey: CHATBOT_APIKEY,
      "x-chatbot-token": CHATBOT_TOKEN,
    },
    body: JSON.stringify({ mensaje: message, conversacion_id: conversationId }),
    signal: AbortSignal.timeout(20000),
  });

  if (response.status === 429) {
    const seconds = Number(response.headers.get("Retry-After")) || 5;
    throw Object.assign(new Error("Demasiadas consultas"), { retryAfter: seconds });
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw Object.assign(new Error("Chatbot no disponible"), {
      status: response.status,
      detail: body.detail,
    });
  }
  return response.json(); // { respuesta, conversacion_id, tipo }
}
```

Para trabajar sin depender del servicio, hagan una versión falsa de `askChatbot` que devuelva `{ respuesta, conversacion_id, tipo }`.

## 7. Reglas importantes

1. **Llamen siempre desde su backend.** El frontend le habla a su backend, y el backend al chatbot. El token en el navegador queda a la vista de cualquiera.
2. **No manden datos personales:** ni nombre, ni DNI, ni mail, ni teléfono, ni resultados de un paciente. El servicio tapa mails y números largos, pero **no nombres**.
3. **Respeten los límites:** 1000 caracteres por mensaje y 20 consultas por minuto por grupo. No hagan consultas automáticas en bucle.
4. **Usen siempre un timeout** (por ejemplo, 20 segundos).
5. **Muestren que es un asistente automático** y que no reemplaza a un médico.

## 8. Limitaciones

- Responde **solo** sobre estudios genéticos y las patologías lisosomales: Fabry, Pompe, mucopolisacaridosis tipo 1, Gaucher y ASMD. Lo demás da `fuera_de_alcance`.
- No da diagnósticos, no interpreta resultados de una persona y no habla de tratamientos.
- Usa servicios de IA gratuitos, sin garantía de disponibilidad. Cuando fallan, responde con reglas y con el texto de su base, que es más literal.
- La base de conocimiento está en estado borrador, pendiente de validación. Las preguntas sobre plazos, precios o trámites dan `sin_informacion`.

## 9. Material y ayuda

- Presentación con probador interactivo: https://santiagoc1.github.io/GenLab_Presentacion/#10

Si algo no anda, escríbannos con el **código de estado y el mensaje** que ven.

````

`````



### 18.2. API de Notificaciones por Email 2-0-0.pdf



#### Página 1

````text
TTPS · Guía para los grupos
API de Notificaciones
por Email

Cómo mandar correos desde el sistema de tu grupo: un pedido, un id y
una consulta de estado.
````



#### Página 2

````text
Antes de empezar
Cómo funciona




  1                             2                             3                             4

  Tu sistema               La API                   La cola                   Gmail
  Hace POST /avisos con  →    Valida el pedido y   →   Por orden de llegada,  →    El correo sale desde la
  su API Key                       responde al instante               compartida por todos              cuenta de tu grupo
                                                                                 los grupos




   Es asíncrono: la respuesta del POST quiere decir «recibido», no «enviado». Si salió o no, lo
   consultás después con GET /avisos/{id}.





API de Notificaciones por Email · TTPS                                                                                     02
````



#### Página 3

````text
Antes de empezar
Lo que necesita tu grupo



  URL base

  https://jpnbycihugrzeeolobev.supabase.co/functions/v1




         API Key por grupo                              cuenta Gmail por grupo Una                       Una
   avs_<16 hex>_<64 hex>                                Es el remitente de todos los correos de tu sistema. Si
                                                                                  le cambian la contraseña o le quitan el acceso a la app,   Va en el encabezado X-API-Key de cada pedido.
                                                                      tus envíos quedan en espera hasta que se renueve    Identifica a tu sistema: no la compartas ni la subas
                                                                                 la autorización.   a GitHub/GitLab.





API de Notificaciones por Email · TTPS                                                                                     03
````



#### Página 4

````text
Antes de empezar
Tres endpoints, una sola ruta



  Método        Ruta                               Para qué sirve


  GET             /avisos                               Probar que tu API Key funciona


  POST            /avisos                                   Pedir el envío de un correo


  GET              /avisos/{id}                           Ver el estado de ese pedido




  Primera prueba
   curl https://…/functions/v1/avisos -H "X-API-Key: avs_…"

  200 {"mensaje": "Autenticación exitosa", "sistema": {"nombre": "grupo07"}}





API de Notificaciones por Email · TTPS                                                                                     04
````



#### Página 5

````text
Enviar un aviso
El pedido: POST /avisos


Encabezados                           Cuerpo (JSON)


  POST /avisos                                {
  X-API-Key: avs_…                              "asunto": "Tu resultado está listo para ser consultado en
  Idempotency-Key: YOUR_API_KEY_HERE            la web",
  Content-Type: application/json                "mensaje": "Ya podés ver tu resultado ingresando a la web.",
                                                "referencia": "RESULTADO-123",
                                                "destinatarios": [
  Idempotency-Key es obligatoria: un valor             { "canal": "email", "destino": "paciente@mail.com" },
   único por aviso. Si reintentás, mandá                 { "canal": "email", "destino": "medico@mail.com" }
   el mismo.                                      ]
                                              }





API de Notificaciones por Email · TTPS                                                                                     05
````



#### Página 6

````text
Enviar un aviso
Las reglas del pedido



  Campo                              Regla                                                                            Si falla


  asunto                                    Obligatorio · hasta 200 caracteres                                      400


  mensaje                                  Obligatorio · hasta 10.000 caracteres · texto plano                          400


  referencia                             Opcional · texto o null                                               400


  destinatarios                           Entre 1 y 50 por aviso                                                400


  canal                              Siempre "email"                                                    400


  destino                               Email válido · hasta 320 caracteres                                      400


  Idempotency-Key                         Obligatoria · hasta 200 caracteres                                      400


  Content-Type                            application/json                                                    415


  Cuerpo completo                 JSON válido · hasta 64 KB                                             400 / 413




API de Notificaciones por Email · TTPS                                                                                     06
````



#### Página 7

````text
Enviar un aviso
Las tres respuestas posibles

 202        200        409

  Aviso nuevo                      Pedido repetido                   Clave reutilizada

  Quedó en la cola. Guardá el id.              Misma clave y mismo contenido: no          Misma clave con otro contenido. Para
                                           se duplica.                               un aviso nuevo, usá una clave nueva.
     "id": "696a0cfc-…"
    "estado": "pendiente"                      "id": "696a0cfc-…"                         "error": "Idempotency-Key
    "creado": true                         "estado": "enviado"                     utilizada con otro
                                         "creado": false                        contenido"





API de Notificaciones por Email · TTPS                                                                                     07
````



#### Página 8

````text
Seguir el envío
La consulta: GET /avisos/{id}


  GET /avisos/696a0cfc-…                      200 {
  X-API-Key: avs_…                              "id": "696a0cfc-…",
                                                "asunto": "Tu resultado está listo para ser consultado en la
                                                   web", …
estado resume el aviso; envios trae el detalle         "estado": "parcial",
de cada destinatario.                              "envios": [
                                              { "destino": "paciente@mail.com",
Solo ves los avisos de tu sistema: un id ajeno             "estado": "enviado", "intentos": 1,
responde 404.                                        "ultimo_error": null },
                                              { "destino": "medico@mail.com",
El worker corre cada minuto: consultá una vez                                                    "estado": "fallido", "intentos": 1,
por minuto como mucho.                              "ultimo_error": "Gmail HTTP 400: …" }
                                                ]
                                              }





API de Notificaciones por Email · TTPS                                                                                     08
````



#### Página 9

````text
Seguir el envío
Qué significa cada estado


El aviso (campo estado)


   pendiente                enviado                  parcial                  fallido

  Algún correo sigue en cola o        Salieron todos los correos         Terminaron: unos salieron y      No salió ningún correo
  se está enviando                                                      otros fallaron



Cada envío (envios[].estado)

                 procesando                                              o  fallido pendiente →              →  enviado



   Un envío pendiente con ultimo_error no falló: está esperando (límite de Gmail o cuenta sin autorización) y se
    reintenta solo.





API de Notificaciones por Email · TTPS                                                                                     09
````



#### Página 10

````text
Errores y ejemplos
Códigos de error



  Código     Cuándo pasa                                            Mensaje de ejemplo

  400         Datos inválidos, falta Idempotency-Key, JSON mal formado o id     El asunto no puede estar vacío
              que no es UUID

  401          Falta la API Key o es incorrecta                                  Credenciales inválidas

  403         Clave revocada o vencida, o sistema desactivado                  Credencial deshabilitada

  404          El aviso no existe o es de otro sistema                            Aviso no encontrado

  409         Idempotency-Key reutilizada con otro contenido                 Idempotency-Key utilizada con otro contenido

  413          El cuerpo supera los 64 KB                                            Solicitud demasiado grande

  415          El Content-Type no es application/json                          Content-Type debe ser application/json

  500          Falla del servidor: reintentá con la misma Idempotency-Key         Error interno





API de Notificaciones por Email · TTPS · Todas las respuestas de error son {"error": "…"}                                                10
````



#### Página 11

````text
Ejemplo 1 de 4 · Cliente HTTP
Probar la API Key



  GET  {{URL_BASE}}/avisos                                                                                        Enviar


  Headers                       Respuesta  200 OK
  X-API-Key avs_3f9c…                                      {
  Body                                 "mensaje": "Autenticación exitosa",
  Sin cuerpo                              "sistema": {
                                           "nombre": "grupo07",
                                        }
     Sin la clave o con una                 }
     clave mal copiada: 401
     «Credenciales inválidas».                    Si aparece el nombre de tu sistema, la clave está bien cargada.





API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     11
````



#### Página 12

````text
Ejemplo 2 de 4 · Cliente HTTP
Enviar un aviso



  POST  {{URL_BASE}}/avisos                                                                                       Enviar


  Headers                                                          Respuesta  202 Accepted
  X-API-Key avs_3f9c…
                                                                              {  Idempotency-Key YOUR_API_KEY_HERE
                                                                                 "id": "696a0cfc-4925-…",  Content-Type application/json
                                                                                 "estado": "pendiente",
  Body · JSON                                                                     "creado": true
  {                                                                           }
    "asunto": "Tu resultado está listo para ser consultado en la web",
    "mensaje": "Ya podés ver tu resultado ingresando a la web.",
    "destinatarios": [
      { "canal": "email", "destino": "paciente@mail.com" },
      { "canal": "email", "destino": "medico@mail.com" }                                                                                  Guardá el id: con él se consulta el
    ]
                                                                                         estado de los dos correos.
  }




API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     12
````



#### Página 13

````text
Ejemplo 3 de 4 · Cliente HTTP
Consultar el estado, un minuto después



  GET  {{URL_BASE}}/avisos/696a0cfc-4925-4ee1-8426-41eb5040a0ea                                           Enviar


  Headers                     Respuesta  200 OK
  X-API-Key avs_3f9c…                                   {
                                      "id": "696a0cfc-4925-…",  Body
                                      "asunto": "Tu resultado está listo para ser consultado en la web", …
  Sin cuerpo                                      "estado": "enviado",
                                      "envios": [
                                     { "destino": "paciente@mail.com",
                                          "estado": "enviado", "intentos": 1,
                                          "enviado_en": "2026-11-02 14:24:01+00:00",
                                          "ultimo_error": null },
                                     { "destino": "medico@mail.com", "estado": "enviado", … }     El id es el que devolvió el 202
                                      ]
     del ejemplo 2.
                                   }




API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     13
````



#### Página 14

````text
Ejemplo 4 de 4 · Cliente HTTP
Un pedido con un error



  POST  {{URL_BASE}}/avisos                                                                                       Enviar


  Headers                                                          Respuesta  400 Bad Request
  X-API-Key avs_3f9c…
                                                                              {  Idempotency-Key YOUR_API_KEY_HERE
                                                                                 "error": "El destinatario 1 debe  Content-Type application/json
                                                                             tener un email válido"
  Body · JSON                                                                 }
  {
    "asunto": "Tu resultado está listo para ser consultado en la web",
    "mensaje": "Ya podés ver tu resultado ingresando a la web.",
    "destinatarios": [
      { "canal": "email", "destino": "paciente.mail.com" },
      { "canal": "email", "destino": "medico@mail.com" }                                                                      No se registró nada, ni para el médico:
    ]
                                                                                                corregí el dato y volvé a enviar.
  }




API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     14
````



#### Página 15

````text
Para llevarse
Seis buenas prácticas



  Llamala desde el backend         Una clave por aviso               Guardá el id

  La API Key no va en el navegador, en la       Armá la Idempotency-Key con un dato        Es lo único que necesitás para
  app ni en Git: usá variables de entorno.          tuyo, como YOUR_API_KEY_HERE, y            comprobar si el correo se envió.
                                                 reusala al reintentar.



  Consultá sin apuro                 Cuidá la cuenta Gmail              Respetá los límites

  Un correo tarda al menos un minuto,           Sin autorización, los envíos esperan;          Gmail limita los envíos diarios: si tu
  más si hay cola. No bloquees al                     si pasan 48 h, fallan. Avisá si cambiás          cuenta llega al tope, se pausa y
   usuario esperándolo.                               la contraseña.                                   reintenta sola.





API de Notificaciones por Email · TTPS                                                                                     15
````



#### Página 16

````text
¿Preguntas?


Contrato completo   openapi.yaml

URL base            https://jpnbycihugrzeeolobev.supabase.co/functions/v1

Consultas            Por Telegram a cualquier integrante del grupo07





API de Notificaciones por Email · TTPS
````



### 18.3. API de Notificaciones por Email 2-1-0.pdf



#### Página 1

````text
TTPS · Guía para los grupos
API de Notificaciones
por Email

Cómo mandar correos desde el sistema de tu grupo: un pedido, un id y
una consulta de estado.
````



#### Página 2

````text
Antes de empezar
Cómo funciona




  1                             2                             3                             4

  Tu sistema               La API                   La cola                   Gmail
  Hace POST /avisos con  →    Valida el pedido y   →   Por orden de llegada,  →    El correo sale desde la
  su API Key                       responde al instante               compartida por todos              cuenta de tu grupo
                                                                                 los grupos




   Es asíncrono: la respuesta del POST quiere decir «recibido», no «enviado». Si salió o no, lo
   consultás después con GET /avisos/{id}.





API de Notificaciones por Email · TTPS                                                                                     02
````



#### Página 3

````text
Antes de empezar
Lo que necesita tu grupo



  URL base

  https://jpnbycihugrzeeolobev.supabase.co/functions/v1




         API Key por grupo                              cuenta Gmail por grupo Una                       Una
   avs_<16 hex>_<64 hex>                                Es el remitente de todos los correos de tu sistema. Si
                                                                                  le cambian la contraseña o le quitan el acceso a la app,   Va en el encabezado X-API-Key de cada pedido.
                                                                      tus envíos quedan en espera hasta que se renueve    Identifica a tu sistema: no la compartas ni la subas
                                                                                 la autorización.   a GitHub/GitLab.





API de Notificaciones por Email · TTPS                                                                                     03
````



#### Página 4

````text
Antes de empezar
Cuatro endpoints, una sola ruta


  Método        Ruta                               Para qué sirve

  GET             /avisos                               Probar que tu API Key funciona

  POST            /avisos                                   Pedir el envío de un correo

  GET              /avisos/{id}                           Ver el estado de ese pedido

  GET            /avisos/pendientes                         Listar tus avisos que siguen sin terminar



  Primera prueba
   curl https://…/functions/v1/avisos -H "X-API-Key: avs_…"

  200 {"mensaje": "Autenticación exitosa", "sistema": {"nombre": "grupo07"}}





API de Notificaciones por Email · TTPS                                                                                     04
````



#### Página 5

````text
Enviar un aviso
El pedido: POST /avisos


Encabezados                           Cuerpo (JSON)


  POST /avisos                                {
  X-API-Key: avs_…                              "asunto": "Tu resultado está listo para ser consultado en
  Idempotency-Key: YOUR_API_KEY_HERE            la web",
  Content-Type: application/json                "mensaje": "Ya podés ver tu resultado ingresando a la web.",
                                                "referencia": "RESULTADO-123",
                                                "destinatarios": [
  Idempotency-Key es obligatoria: un valor             { "canal": "email", "destino": "paciente@mail.com" },
   único por aviso. Si reintentás, mandá                 { "canal": "email", "destino": "medico@mail.com" }
   el mismo.                                      ]
                                              }





API de Notificaciones por Email · TTPS                                                                                     05
````



#### Página 6

````text
Enviar un aviso
Las reglas del pedido



  Campo                              Regla                                                                            Si falla


  asunto                                    Obligatorio · hasta 200 caracteres                                      400


  mensaje                                  Obligatorio · hasta 10.000 caracteres · texto plano                          400


  referencia                             Opcional · texto o null                                               400


  destinatarios                           Entre 1 y 50 por aviso                                                400


  canal                              Siempre "email"                                                    400


  destino                               Email válido · hasta 320 caracteres                                      400


  Idempotency-Key                         Obligatoria · hasta 200 caracteres                                      400


  Content-Type                            application/json                                                    415


  Cuerpo completo                 JSON válido · hasta 64 KB                                             400 / 413




API de Notificaciones por Email · TTPS                                                                                     06
````



#### Página 7

````text
Enviar un aviso
Las tres respuestas posibles

 202        200        409

  Aviso nuevo                      Pedido repetido                   Clave reutilizada

  Quedó en la cola. Guardá el id.              Misma clave y mismo contenido: no          Misma clave con otro contenido. Para
                                           se duplica.                               un aviso nuevo, usá una clave nueva.
     "id": "696a0cfc-…"
    "estado": "pendiente"                      "id": "696a0cfc-…"                         "error": "Idempotency-Key
    "creado": true                         "estado": "enviado"                     utilizada con otro
                                         "creado": false                        contenido"





API de Notificaciones por Email · TTPS                                                                                     07
````



#### Página 8

````text
Seguir el envío
La consulta: GET /avisos/{id}


  GET /avisos/696a0cfc-…                      200 {
  X-API-Key: avs_…                              "id": "696a0cfc-…",
                                                "asunto": "Tu resultado está listo para ser consultado en la
                                                   web", …
estado resume el aviso; envios trae el detalle         "estado": "parcial",
de cada destinatario.                              "envios": [
                                              { "destino": "paciente@mail.com",
Solo ves los avisos de tu sistema: un id ajeno             "estado": "enviado", "intentos": 1,
responde 404.                                        "ultimo_error": null },
                                              { "destino": "medico@mail.com",
El worker corre cada minuto: consultá una vez                                                    "estado": "fallido", "intentos": 1,
por minuto como mucho.                              "ultimo_error": "Gmail HTTP 400: …" }
                                                ]
                                              }





API de Notificaciones por Email · TTPS                                                                                     08
````



#### Página 9

````text
Seguir el envío
Qué significa cada estado


El aviso (campo estado)


   pendiente                enviado                  parcial                  fallido

  Algún correo sigue en cola o        Salieron todos los correos         Terminaron: unos salieron y      No salió ningún correo
  se está enviando                                                      otros fallaron



Cada envío (envios[].estado)
 pendiente →  procesando →  enviado   o  fallido



   Un envío pendiente con ultimo_error no falló: está esperando (límite de Gmail o cuenta sin autorización) y se
    reintenta solo.





API de Notificaciones por Email · TTPS                                                                                     09
````



#### Página 10

````text
Errores y ejemplos
Códigos de error



  Código     Cuándo pasa                                            Mensaje de ejemplo

  400         Datos inválidos, falta Idempotency-Key, JSON mal formado o id     El asunto no puede estar vacío
              que no es UUID

  401          Falta la API Key o es incorrecta                                  Credenciales inválidas

  403         Clave revocada o vencida, o sistema desactivado                  Credencial deshabilitada

  404          El aviso no existe o es de otro sistema                            Aviso no encontrado

  409         Idempotency-Key reutilizada con otro contenido                 Idempotency-Key utilizada con otro contenido

  413          El cuerpo supera los 64 KB                                            Solicitud demasiado grande

  415          El Content-Type no es application/json                          Content-Type debe ser application/json

  500          Falla del servidor: reintentá con la misma Idempotency-Key         Error interno





API de Notificaciones por Email · TTPS · Todas las respuestas de error son {"error": "…"}                                                10
````



#### Página 11

````text
Ejemplo 1 de 5 · Cliente HTTP
Probar la API Key



  GET  {{URL_BASE}}/avisos                                                                                        Enviar


  Headers                       Respuesta  200 OK
  X-API-Key avs_3f9c…                                      {
  Body                                 "mensaje": "Autenticación exitosa",
  Sin cuerpo                              "sistema": {
                                           "nombre": "grupo07"
                                        }
     Sin la clave o con una                 }
     clave mal copiada: 401
     «Credenciales inválidas».                    Si aparece el nombre de tu sistema, la clave está bien cargada.





API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     11
````



#### Página 12

````text
Ejemplo 2 de 5 · Cliente HTTP
Enviar un aviso



  POST  {{URL_BASE}}/avisos                                                                                       Enviar


  Headers                                                          Respuesta  202 Accepted
  X-API-Key avs_3f9c…
                                                                              {  Idempotency-Key YOUR_API_KEY_HERE
                                                                                 "id": "696a0cfc-4925-…",  Content-Type application/json
                                                                                 "estado": "pendiente",
  Body · JSON                                                                     "creado": true
  {                                                                           }
    "asunto": "Tu resultado está listo para ser consultado en la web",
    "mensaje": "Ya podés ver tu resultado ingresando a la web.",
    "destinatarios": [
      { "canal": "email", "destino": "paciente@mail.com" },
      { "canal": "email", "destino": "medico@mail.com" }                                                                                  Guardá el id: con él se consulta el
    ]
                                                                                         estado de los dos correos.
  }




API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     12
````



#### Página 13

````text
Ejemplo 3 de 5 · Cliente HTTP
Consultar el estado, un minuto después



  GET  {{URL_BASE}}/avisos/696a0cfc-4925-4ee1-8426-41eb5040a0ea                                           Enviar


  Headers                     Respuesta  200 OK
  X-API-Key avs_3f9c…                                   {
                                      "id": "696a0cfc-4925-…",  Body
                                      "asunto": "Tu resultado está listo para ser consultado en la web", …
  Sin cuerpo                                      "estado": "enviado",
                                      "envios": [
                                     { "destino": "paciente@mail.com",
                                          "estado": "enviado", "intentos": 1,
                                          "enviado_en": "2026-11-02 14:24:01+00:00",
                                          "ultimo_error": null },
                                     { "destino": "medico@mail.com", "estado": "enviado", … }     El id es el que devolvió el 202
                                      ]
     del ejemplo 2.
                                   }




API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     13
````



#### Página 14

````text
Ejemplo 4 de 5 · Cliente HTTP
Ver qué sigue en la cola



  GET  {{URL_BASE}}/avisos/pendientes?limite=10                                                              Enviar


  Headers                     Respuesta  200 OK
  X-API-Key avs_3f9c…                                   {
                                      "total": 2,  Params
                                      "avisos": [
  limite 10                                     { "id": "8b1f2c40-…",
   Opcional · de 1 a 100 · por defecto 25           "asunto": "Tu resultado está listo…",
                                          "referencia": "RESULTADO-125",  Body
                                          "creado_en": "2026-11-09 14:23:23+00:00",
  Sin cuerpo                                          "total_envios": 2, "envios_pendientes": 1,
                                          "envios_enviados": 1, "envios_fallidos": 0 },
     Solo aparecen avisos con                                     { "id": "53d3a587-…", "envios_pendientes": 1, … }
     envíos sin terminar, del más          ]
      viejo al más nuevo.                }




API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     14
````



#### Página 15

````text
Ejemplo 5 de 5 · Cliente HTTP
Un pedido con un error



  POST  {{URL_BASE}}/avisos                                                                                       Enviar


  Headers                                                          Respuesta  400 Bad Request
  X-API-Key avs_3f9c…
                                                                              {  Idempotency-Key YOUR_API_KEY_HERE
                                                                                 "error": "El destinatario 1 debe  Content-Type application/json
                                                                             tener un email válido"
  Body · JSON                                                                 }
  {
    "asunto": "Tu resultado está listo para ser consultado en la web",
    "mensaje": "Ya podés ver tu resultado ingresando a la web.",
    "destinatarios": [
      { "canal": "email", "destino": "paciente.mail.com" },
      { "canal": "email", "destino": "medico@mail.com" }
                                                                      No se registró nada, ni para el médico:
    ]
                                                                                                corregí el dato y volvé a enviar.
  }




API de Notificaciones por Email · TTPS · Ejemplo ilustrativo                                                                     15
````



#### Página 16

````text
Para llevarse
Seis buenas prácticas



  Llamala desde el backend         Una clave por aviso               Guardá el id

  La API Key no va en el navegador, en la       Armá la Idempotency-Key con un dato        Es lo único que necesitás para
  app ni en Git: usá variables de entorno.          tuyo, como YOUR_API_KEY_HERE, y            comprobar si el correo se envió.
                                                 reusala al reintentar.



  Consultá sin apuro                 Cuidá la cuenta Gmail              Respetá los límites

  Un correo tarda al menos un minuto,           Sin autorización, los envíos esperan;          Gmail limita los envíos diarios: si tu
  más si hay cola. No bloquees al                     si pasan 48 h, fallan. Avisá si cambiás          cuenta llega al tope, se pausa y
   usuario esperándolo.                               la contraseña.                                   reintenta sola.





API de Notificaciones por Email · TTPS                                                                                     16
````



#### Página 17

````text
¿Preguntas?


Contrato completo   openapi.yaml

URL base            https://jpnbycihugrzeeolobev.supabase.co/functions/v1

Consultas            Por Telegram a cualquier integrante del grupo07





API de Notificaciones por Email · TTPS
````



### 18.4. Apigen — TTPS 2026.pdf



#### Página 1

````text
  TTPS 2026  · GRUPO 10 · MÓDULO





La API de bioinformática





Nicolás Díaz, Justina Guerrero, Iván Sgriletti, Leonel Gómez
                                                                                                                                                                                                                                                  5Apigen
````



#### Página 2

````text
EL PROBLEMA
Qué le pregunta su sistema a Apigen


   E10  Dar de alta estudio          E34  Registrar variante           E35  Informar resultado          E36  Dar de alta patología
 ¿Qué genes        ¿Qué variante       ¿Se confirma el     ¿Y una patología
 estudio?           encontré?           diagnóstico?       nueva?
  Los de la patología          Una de las conocidas del       Positivo, portador o              El grupo la carga con sus
  sospechada y los de          gen, con su clasificación.       negativo, y los hallazgos      genes y su herencia.
  hallazgos secundarios.                                      secundarios.





  Endpoints 2 · 3 · 4                Endpoints 1 · 5                   Endpoints 6 · 7 · 8                Endpoint 9


  Gen: el tramo de ADN con la receta de una proteína.          Variante: una letra distinta a la del ADN de referencia.



Apigen · Grupo 10 · TTPS 2026
````



#### Página 3

````text
ARQUITECTURA
De ClinVar a sus sistemas, sin servidor propio


                          Supabase

                                         PostgREST
                                                          Sus sistemas
  ClinVar                           Genera la API REST sola, desde
                                               tablas, vistas y funciones.                                 Cualquier cliente HTTP con
  La base pública de             carga                                                    API REST      el header apikey.
   variantes genéticas del
                                          PostgreSQL  NCBI.                                                                                                                        El sistema de cada
                                     La lógica de diagnóstico, en                            grupo
  Carga con                                         funciones PL/pgSQL.
                                                                                                                 Cliente de ejemplo:  cargar_clinvar_v2.py
                                                                                                         FastAPI                                                Solo lectura (RLS). Única escritura:
                                                      alta_patologia





Apigen · Grupo 10 · TTPS 2026
````



#### Página 4

````text
LOS DATOS
Apigen en




  patologías base                     genes de hallazgos secundarios       genes cargados
   Fabry · Pompe · Gaucher · MPS 1 · MPS 2 ·        Lista ACMG SF                                Casi 19.000, todos desde





  variantes cargadas                     variantes solo en GAA                 endpoints
  Cada una con su                                     El gen de                               8 de consulta y 1 de alta





Apigen · Grupo 10 · TTPS 2026
   ASMD84                                                                                                                                                    v3.3~19.000                                                                                                                   ClinVar+600.000                               clasificación~3.660                         Pompe9          números6
````



#### Página 5

````text
EL DESAFÍO
Todo ClinVar no entra en 500 MB

Esquema, no a escala

                                             1  Tabla compacta

                                         La clasificación se guarda como un número que apunta a una tabla catálogo.

                   500 MB · plan gratuito
                                  clasificación: 1       1 = patogenica


                                   2  Carga selectiva

                                          Nuestros genes           todas las variantes

   ClinVar completo          Apigen             Resto del genoma          solo las patogénicas





Apigen · Grupo 10 · TTPS 2026
````



#### Página 6

````text
¿CÓMO CONECTARSE?
Una URL base y un header

  URL base      https://edmrjmfjklwgazzztjcl.supabase.co/rest/v1


  Header        apikey: YOUR_API_KEY_HERE


  No así        Authorization: Bearer sb_publishable_…



   Así se ve un pedido
  GET /gen?simbolo=ilike.GA*&select=simbolo&limit=20
  apikey: YOUR_API_KEY_HERE


     Clave pública: se puede mostrar       Todo es de solo lectura




Apigen · Grupo 10 · TTPS 2026
````



#### Página 7

````text
LA VARIANTE ESTRELLA
Cómo se lee una variante
   IDS:c.514C>TIDS c.514C>T



  El gen                ADN codificante          La posición                   El cambio
  IDS es el gen de la MPS 2     La posición se cuenta en        El lugar 514 de esa          Donde debería haber una
  (mucopolisacaridosis tipo        la parte del gen que se         secuencia.              C (citosina) hay una T
  2).                           traduce a proteína.                                                  (timina).


                  En la posición 172, en vez de arginina aparece un stop: la
  p.Arg172Ter                                                                  patogénica →     positivo · ligada al X                      proteína queda cortada.




Apigen · Grupo 10 · TTPS 2026
````



#### Página 8

````text
LA VARIANTE ESTRELLA
Por qué el gen va

          genes distintos
              tienen una variante c.514C>T

 IDS:c.514C>T                         patogénica

 ABCD1:c.514C>T                        benigna

 APC:c.514C>T                  VUS · incierta

 BAG3:c.514C>T                        patogénica





Apigen · Grupo 10 · TTPS 2026
                    adelante54
````



#### Página 9

````text
ENDPOINTS 1 Y 2 · PARA EMPEZAR
Buscar genes y listar patologías


   GET                                                 POST      Buscar genes                                 Listar patologías

   /gen?simbolo=ilike.GA*&select=simbolo&limit=20             /rpc/listar_patologias

  simbolo             filtro por prefijo                                p_grupo_id      opcional, ej. grupo3: suma las de tu grupo
  select · limit qué columnas y cuántas filas
                                                                  Pedido →respuesta
                                               {"p_grupo_id": "grupo3"}
    Respuesta                                               → [{"codigo": "ASMD", …,
   [{"simbolo":"GAA"},                                                 "herencia": "autosomica_recesiva",
    {"simbolo":"GAB1"}…]                                                 "genes": ["SMPD1"],
                                                 "de_grupo": false}, …]



    Para qué: autocompletar el gen cuando el médico lo agrega a
   mano (E10).                                                      Para qué: llenar el selector del diagnóstico presuntivo (E06).



Apigen · Grupo 10 · TTPS 2026
````



#### Página 10

````text
ENDPOINTS 3 Y 4 · QUÉ GENES ESTUDIAR
Genes de una patología y genes ACMG


   POST                                     GET      Genes de una patología        Genes de hallazgos secundarios

   /rpc/genes_por_patologia                       /genes_hallazgos_secundarios?select=gen,condicion,herencia

  p_patologia    código, por ejemplo POMPE            Sin parámetros  siempre devuelve los 84 de la lista ACMG SF v3.3
  p_grupo_id     para las de tu grupo
                                                     Respuesta (84 genes)
    Pedido →respuesta                       [{"gen": "BRCA1",
   {"p_patologia":"POMPE"}              "condicion":
   → ["GAA"]                              "Cáncer de mama y ovario hereditario",
                                        "herencia": "dominante"}, …]




    Para qué: cargar los genes del estudio al darlo de        Para qué: si el estudio evalúa hallazgos secundarios, saber qué genes mirar
     alta (E10).                                                     (E10).



Apigen · Grupo 10 · TTPS 2026
````



#### Página 11

````text
ENDPOINT 5 · REGISTRAR VARIANTE
Variantes de un gen

  GET  /variantes                                                          Pedido
 ?gen=eq.GAA                               GET /variantes?gen=eq.GAA&…
 &select=id,hgvs_c,proteina,clasificacion
                                         Prefer: count=exact &limit=50&offset=0

                                                         Respuesta
Parámetros                                  Content-Range: 0-49/3662
   gen              eq.GAA: el gen                [{"id": "GAA:c.-32-13T>G",
                                           "hgvs_c": "c.-32-13T>G",
   hgvs_c              ilike.*…*: buscar texto
                                           "proteina": null,
   clasificacion   eq.…: filtrar por clase              "clasificacion": "patogenica"}, …]

   limit · offset  paginación
                                                           Para qué lo usa tu sistema
   Prefer           header count=exact: el total            El bioinformático elige, entre las conocidas del gen, la variante que
                                                     encontró (E34).



Apigen · Grupo 10 · TTPS 2026
````



#### Página 12

````text
REGLAS DE NEGOCIO · CLASIFICACIONES
Solo patogénica confirma



 Patogénica        Probablemente       VUS               Benigna
  patogenica            patogénica                 vus                         benigna
  Causa la enfermedad.        probablemente_patogenica         Significado incierto:        No causa la enfermedad.
                            Es muy posible que la cause.      todavía no se sabe.




     Confirma el             No confirma. El sistema del grupo programa una            No confirma
     diagnóstico                  reevaluación al año.





Apigen · Grupo 10 · TTPS 2026
````



#### Página 13

````text
REGLAS DE NEGOCIO · HERENCIA
¿Cuántas copias afectadas hacen falta?

Tenemos dos copias de cada gen, una de cada progenitor.                                        copia con una variante patogénica

  Recesiva Pompe · Gaucher · MPS 1 · ASMD             Ligada al X Fabry · MPS 2

  Hacen falta las dos copias afectadas.                        Alcanza con una copia afectada.

                 →     negativo                        →     negativo

                 →     portador                        →     positivo

                 →     positivo





  Ejemplo real · Pompe GAA:c.-32-13T>G →     portador     · repetida (homocigota) →     positivo



Apigen · Grupo 10 · TTPS 2026
````



#### Página 14

````text
ENDPOINTS 6 Y 7 · DIAGNÓSTICO
Confirmar diagnóstico y resultado

  POST  6 /rpc/confirma_diagnostico                                              6 · confirma_diagnostico
  POST  7 /rpc/resultado_diagnostico         {"p_patologia": "POMPE",
                                       "p_variantes": ["c.-32-13T>G", "c.525del"]}
Parámetros (los mismos en los dos)                →  true
   p_patologia    código de la patología

   p_variantes     variantes del paciente                                                    7 · resultado_diagnostico
   p_grupo_id      tu grupo (sus patologías)       {"p_patologia": "POMPE",
                                       "p_variantes": ["GAA:c.-32-13T>G"]}
  Para qué lo usa tu sistema
  6: ¿se confirma la patología? Sí o no.           →  "portador"
  7: el matiz para el informe del resultado (E35).                                                           Valores posibles:    positivo     portador     negativo





Apigen · Grupo 10 · TTPS 2026
````



#### Página 15

````text
ENDPOINT 8 · LO QUE NO SE BUSCABA
Hallazgos secundarios

  POST  /rpc/hallazgos_secundarios                                                          Pedido
                                         {"p_variantes": ["BRCA2:c.5946del",
Parámetros                                                   "GAA:c.-32-13T>G"],
   p_variantes              todas, con el gen          "p_excluir_patologias": ["POMPE"]}

   p_excluir_patologias   lo que se estudia              Respuesta: solo BRCA2 (GAA queda afuera, es lo que se estudia)
                                         → [{"variante": "BRCA2:c.5946del",
  REGLAS                                      "gen": "BRCA2", "hgvs_c": "c.5946del",
     Solo genes ACMG y variantes patogénicas.           "clasificacion": "patogenica",
                                             "herencia": "dominante", "copias": 1,     Sin los genes de la patología sospechada: eso
     ya es diagnóstico.                            "condicion": …}]
    En genes ACMG recesivos hacen falta dos
      variantes.                                           Para qué lo usa tu sistema
                                                        Avisar lo importante que no se buscaba, como BRCA2.



Apigen · Grupo 10 · TTPS 2026
````



#### Página 16

````text
ENDPOINT 9 · LA ÚNICA ESCRITURA
Alta de una patología del grupo

  POST  /rpc/alta_patologia                                                         Pedido
                                         {"p_grupo_id": "grupo3",
Parámetros                                   "p_codigo": "MPS3A",
   p_grupo_id      texto fijo, ej. grupo3               "p_nombre": "Mucopolisacaridosis tipo 3A",
                                          "p_genes": ["SGSH"],
   p_codigo        código, por ejemplo MPS3A
                                          "p_herencia": "autosomica_recesiva"}
   p_nombre       nombre de la patología
                                                         Respuesta
   p_genes            lista de genes                                         → [{"codigo": "MPS3A", "nombre": …,
   p_herencia     autosómica o ligada al X              "herencia": "autosomica_recesiva",
                                            "genes": ["SGSH"]}]
  Para qué lo usa tu sistema
  Sumar una patología propia (E36). Si el código ya
                                                                 Función controlada: las tablas siguen siendo de solo lectura.  existe en tu grupo, se actualiza.



Apigen · Grupo 10 · TTPS 2026
````



#### Página 17

````text
ERRORES
Todos los errores responden igual

  HTTP 400  {"message": "…un texto que se puede mostrar…"}


  "p_variantes": ["4027"]                     "p_variantes": ["GAA:c.99999A>G"]
  → Formato de variante inválido: 4027        → Variante inexistente: GAA:c.99999A>G
  (usá GEN:c.… o c.…)


  "p_patologia": "XYZ"                        hallazgos: ["c.5946del"]
  → Patología inexistente: XYZ                → Indicá el gen de la variante, por
                                             ejemplo GEN:c.…


  Para qué: su sistema puede mostrar el message tal cual, ya está escrito para el usuario.
  Aparte: clave inválida o escritura directa →401 o 403. Lista de variantes vacía →200 con [].


Apigen · Grupo 10 · TTPS 2026
````



#### Página 18

````text
CÓMO LA USA UN CLIENTE · DEMO/MAIN.PY
Apigen es la API. FastAPI es un cliente.

 cliente = httpx.AsyncClient(                                                                                              Una sola función
     base_url=URL, headers={"apikey": CLAVE}, timeout=5)                            habla con
                                                                                                            Apigen
 async def apigen(metodo, ruta, *,
                   json=None, params=None, headers=None):                              httpx con
     try:                                                                                                       timeout de 5 s
         r = await cliente.request(
                                                                                                        Header apikey
             metodo, ruta, json=json, params=params, headers=headers)                                                                                                      en cada pedido
     except httpx.HTTPError:
         raise HTTPException(503, "Apigen no responde")                               Sin respuesta →
     if r.status_code >= 400:                                                          503
         raise HTTPException(r.status_code,
                              r.json().get("message", r.text))                400 →error
     return r                                                                                                propio con el
                                                                                                  message




Apigen · Grupo 10 · TTPS 2026
````



#### Página 19

````text
CÓMO LA USA UN CLIENTE · POST /API/DIAGNOSTICO
Tres llamadas a Apigen, un solo resumen

         Médico                             Sistema del grupo                            Apigen
            interfaz web                                            cliente FastAPI                                   Supabase

                         POST /api/diagnostico

                                                                    1 · genes_por_patologia



                                                                   2 · resultado_diagnostico



                                                                   3 · hallazgos_secundarios



                     un solo resumen + reevaluar al año





Apigen · Grupo 10 · TTPS 2026
````



#### Página 20

````text
CÓMO LA USA UN CLIENTE · JAVASCRIPT
¿No usan Python? Con fetch es igual

 const BASE = "https://edmrjmfjklwgazzztjcl.supabase.co/rest/v1";
 const CLAVE = "YOUR_API_KEY_HERE";
                                                                                            URL base y clave
 const r = await fetch(`${BASE}/rpc/resultado_diagnostico`, {                     pública
   method: "POST",
   headers: { apikey: CLAVE, "Content-Type": "application/json" },           Header apikey y
                                                                                                            Content-Type   body: JSON.stringify({                                                                                       JSON
     p_patologia: "POMPE",
     p_variantes: ["GAA:c.-32-13T>G"],                                                                                                                                       Si falla, leer el
   }),                                                                                         message
 });
 if (!r.ok) throw new Error((await r.json()).message);                             Devuelve
 console.log(await r.json()); // "portador"                                                  "portador"





Apigen · Grupo 10 · TTPS 2026
````



#### Página 21

````text
DEMO EN VIVO
Así lo usa un médico




                         2                     3                    4   1
                        Busca y agrega           Confirma el             Ve los hallazgos  Elige la patología                            variantes del gen          diagnóstico              secundarios
  listar_patologias
                                variantes                     resultado_diagnostico         hallazgos_secundarios





     Swagger en /docs: la documentación que FastAPI
                                                      Postman y .http: un caso por endpoint y los de error.
     genera sola.



Apigen · Grupo 10 · TTPS 2026
````



#### Página 22

````text
CIERRE
Simplificaciones que asumimos



  No conocemos el sexo del        Dos variantes distintas           Resto del genoma
  paciente                                   Asumimos que están en copias        No cargamos las VUS ni las
  En los genes ligados al X alcanza          distintas del gen.                        benignas.
  una variante.




  9 endpoints · solo lectura · +600.000 variantes
   Apigen está listo para que lo consuman sus sistemas. ¡Gracias!




Apigen · Grupo 10 · TTPS 2026
````



#### Página 23

````text
APIGEN  · GRUPO 10 · TTPS 2026
¿Preguntas?
https://edmrjmfjklwgazzztjcl.supabase.co/rest/v1





Nicolás Díaz · Justina Guerrero · Iván Sgriletti · Leonel Gómez
````



### 18.5. Presentación Api Optimizacion Recorridos.pdf



#### Página 1

````text
      API
OPTIMIZACIÓN DE
  RECORRIDOS
````



#### Página 2

````text
IDEA PRINCIPAL
````



#### Página 3

````text
       ENDPOINT

POST https://optimizacionapi.vercel.app/api/optimizacion

Body de la petición:

        {{
          "coordenadas":"coordenadas": [[
            {"lat":{"lat": -34.6037,-34.6037, "lon":"lon": -58.3816},-58.3816},
            {"lat":{"lat": -34.5700,-34.5700, "lon":"lon": -58.4300},-58.4300},
            {"lat":{"lat": -34.5900,-34.5900, "lon":"lon": -58.3900},-58.3900},
            {"lat":{"lat": -34.5450,-34.5450, "lon":"lon": -58.4500},-58.4500},
            ......
          ]]
        }}
````



#### Página 4

````text
  IMPORTANTE


Siempre la primer coordenada va a ser el
punto de partida y la última coordenada
el punto de destino.
Solo ordena los puntos intermedios.
````



#### Página 5

````text
EJEMPLO
             Entrada
        {{
          "coordenadas":"coordenadas": [[
            {"lat":{"lat": -38.7196,-38.7196, "lon":"lon": -62.2724},-62.2724},
            {"lat":{"lat": -38.0055,-38.0055, "lon":"lon": -57.5562},-57.5562},
            {"lat":{"lat": -37.3217,-37.3217, "lon":"lon": -59.1332},-59.1332},
            {"lat":{"lat": -34.6037,-34.6037, "lon":"lon": -58.3816},-58.3816},
            {"lat":{"lat": -34.9214,-34.9214, "lon":"lon": -57.9545}-57.9545}
          ]]
        }}
````



#### Página 6

````text
EJEMPLO
              Salida
        {{
          "coordenadas":"coordenadas": [[
            {"lat":{"lat": -38.7196,-38.7196, "lon":"lon": -62.2724},-62.2724},
            {"lat":{"lat": -37.3217,-37.3217, "lon":"lon": -59.1332},-59.1332},
            {"lat":{"lat": -38.0055,-38.0055, "lon":"lon": -57.5562},-57.5562},
            {"lat":{"lat": -34.6037,-34.6037, "lon":"lon": -58.3816},-58.3816},
            {"lat":{"lat": -34.9214,-34.9214, "lon":"lon": -57.9545}-57.9545}
          ]]
        }}
````



#### Página 7

````text
EJEMPLO
````



#### Página 8

````text
  COMO FUNCIONA OSRM?

 Modela el mapa como un       Calcula rutas entre puntos      Determina el orden de las
          grafo                                                                   visitas

                                  Busca caminos por la red vial,    OSRM utiliza datos de                                                                                       El servicio trip de OSRM
                                              utilizando algoritmos deOpenStreetMap para representar                                                                       determina el orden de visita
          →                     enrutamiento como      intersecciones   nodos                                                                 buscando minimizar el costo
        →               CH (Contraction Hierarchies) o          calles    aristas                                                                                               total del recorrido.
          →            MLD (Multi-Level Dijkstra)    tiempo/distancia   peso de
                                    para acelerar el cálculo de rutas.              la arista
````



#### Página 9

````text
CUALQUIER DUDA O
   SUGERENCIA


          Male Carrasco Dattoli
           Marian Alfonso
           Dani Calizaya Villamonte
           Juan Escudero



       https://optimizacionapi.vercel.app/
````



### 18.6. Modulo de familiograma.pptx



#### Diapositiva 1

````text
Módulo de
familiograma
API para los grupos de Laboratorio
Cómo llamar a los endpoints y usar la imagen devuelta
Laboratorio · TTPS
NOTAS:

ENLACES:
../notesSlides/notesSlide1.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 2

````text
Dos endpoints principales
02
Método
Ruta respecto de BASE
Resultado
GET
/parentescos
Catálogo para armar el selector
POST
BASE, sin sufijo
Imagen SVG codificada en base64
BASE
https://cnylfdemauswqeqmvwmz.supabase.co/functions/v1/familiograma
Además: GET BASE + /salud es público y devuelve {"estado":"disponible"}.
NOTAS:

ENLACES:
../notesSlides/notesSlide2.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 3

````text
Una clave por grupo
03
10 claves, una para cada grupo
Cada clave se asocia al nombre de un grupo.
El validador comprueba la clave y reconoce ese cliente.
x-api-key: CLAVE_DEL_GRUPO
Content-Type: application/json
La clave se usa desde el servidor del grupo y se conserva como secreto.
La identidad se reconoce al validar; hoy no se guarda un historial de llamadas.
NOTAS:

ENLACES:
../notesSlides/notesSlide3.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 4

````text
GET /parentescos
04
No recibe cuerpo. Devuelve 16 elementos con id y parentesco.
id
parentesco
id
parentesco
0
paciente
8
primo/a paterno/a
1
progenitor
9
hijo/a
2
hermano/a
10
medio hermano/a materno/a
3
abuelo/a materno/a
11
medio hermano/a paterno/a
4
abuelo/a paterno/a
12
pareja del paciente
5
tío/a materno/a
13
suegro/a
6
tío/a paterno/a
14
sobrino/a
7
primo/a materno/a
15
nieto/a
El selector usa id como valor y parentesco como etiqueta.
El 0 corresponde al paciente; se excluye al agregar familiares.
NOTAS:

ENLACES:
../notesSlides/notesSlide4.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 5

````text
POST /familiograma: qué recibe
05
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
Obligatorios por persona
parentesco
nombre
apellido
Debe haber exactamente
un paciente: código 0.
Los vínculos se deducen a partir de los códigos. Si faltan referencias o hay ambigüedad, devuelve 422.
NOTAS:

ENLACES:
../notesSlides/notesSlide5.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 6

````text
Datos opcionales del POST
06
Campo
Qué se envía / valor por defecto
sexo
hombre, mujer o no_identificado (por defecto)
edad
Años; admite fracciones. Omitida o null: desconocida
fallecido
true o false. Por defecto: false
sintomas
Lista de {codigo, nombre}. Por defecto: []
diagnosticos
Lista de {codigo, nombre}. Por defecto: []
opciones.reglaSospecha
desactivada o un_cardinal_o_dos_secundarios
Ejemplo de diagnóstico confirmado de Carolina:
"diagnosticos": [{"codigo":"SIM-FABRY", "nombre":"Fabry"}]
NOTAS:

ENLACES:
../notesSlides/notesSlide6.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 7

````text
Qué devuelve el POST
07
{
  "advertencias": [],
  "imagen": {
    "tipo": "image/svg+xml",
    "base64": "PHN2Zy..."
  }
}
El SVG puede mostrarse, guardarse o convertirse al formato que necesite cada grupo.
img.src = "data:" + datos.imagen.tipo +
          ";base64," + datos.imagen.base64;
NOTAS:

ENLACES:
../media/image1.png
../notesSlides/notesSlide7.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 8

````text
Cómo llamarla desde el servidor
08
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
Para el catálogo: usar BASE + "/parentescos", método GET y la misma clave.
El servidor del grupo entrega después la imagen a su frontend.
NOTAS:

ENLACES:
../notesSlides/notesSlide8.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 9

````text
Errores y alcance
09
HTTP
Qué revisar
401
Falta x-api-key o la clave no es válida
400 / 415
JSON mal formado / Content-Type incorrecto
422
Campos inválidos, paciente incorrecto o vínculos ambiguos
413
La entrada supera 1 MiB
500 / 502
Error interno / fallo del evaluador conectado
Un error incluye codigo, mensaje y detalles de los campos afectados.
El módulo devuelve la imagen. Cada grupo decide dónde guardarla y cómo mostrarla.
La evaluación de síntomas usa, por ahora, un catálogo provisorio.
NOTAS:

ENLACES:
../notesSlides/notesSlide9.xml
../slideLayouts/slideLayout6.xml
````



#### Diapositiva 10

````text
Swagger de la API
10
https://laboratorio-navy-eta.vercel.app/familiograma-api/index.html
API keys por grupo
grupo
-01     lab_KGehGBVylaUf2zyQ_bIlejkJQv6ogcuY6bZYKvbuH-Y
grupo
-02     lab_tU6h9RvB5b3j1vXqZbNtrgWInJw7T8FeTffcJ3cpYKw
grupo
-03     lab_l9aU7ZibIIzAOIcium214H14HWfDH1y8bBgqx3sw6Zg
grupo
-04     lab_J9aB_4cwuffil1hJkoIfl5YpozT_TbugsIjfnSqgvvg
grupo
-05     lab_u80v1gZnSX66uAh9l6H5OxkQR0UywKOb62FqCey_YFw
grupo
-06     lab_HJNRJV3D7YpjE2etbVdW5w9xruKQ1WKjE2xI3L9QloY
grupo
-07     lab_C0iAtj74-Yv_nM2kSuO5pbLMKGDgHDK-izVM0U8Ia1U
grupo
-08     lab_INJP_jLTyqbFPzx5agArGPfVrUUM5ppcnJF09mNDQU4
grupo
-09     lab_AiAhvtLHfDE6VoWBl-mc9SecVeNbbnJ2eDbiQg6qhPY
grupo
-10     lab_ghQam6_Ed5gLzS2DrjsyL_O909u8X8qsWsEZ_k8Tw0E
NOTAS:

ENLACES:
https://laboratorio-navy-eta.vercel.app/familiograma-api/index.html
../notesSlides/notesSlide10.xml
../slideLayouts/slideLayout6.xml
````



### 18.7. presentacion SNOMED.pptx



#### Diapositiva 1

````text
TERMINOLOGÍA CLÍNICA · EDICIÓN ARGENTINA
API de síntomas SNOMED CT
Qué es, cómo integrarla y cómo funcionan sus tres capas de búsqueda
1
Capa 1 · Directa
2
Capa 2 · Léxica
3
Capa 3 · Semántica
NOTAS:
Presentación del tema: la API de síntomas SNOMED CT. Vamos a ver qué es, cómo se integra al proyecto y cómo funcionan sus tres capas (directa, léxica y semántica).
1
ENLACES:
../notesSlides/notesSlide1.xml
../slideLayouts/slideLayout3.xml
````



#### Diapositiva 2

````text
¿Qué es la API?
Recibe texto libre
Lo que escribe el médico: «me falta el aire», «cefal», «fiebrre».
Devuelve síntomas SNOMED CT
Cada uno con su identificador único (SCTID), para que sean comparables.
El médico elige
Los resultados son sugerencias, no un diagnóstico.
El médico escribe
«me falta el aire»
API de síntomas SNOMED CT
exacta · prefijo · léxica · semántica
Sugerencia
disnea  
SCTID 267036007
2
NOTAS:
La API recibe lo que escribe el médico en lenguaje natural y devuelve los síntomas de SNOMED CT Edición Argentina que más se parecen. Los resultados son sugerencias: el médico es quien elige. El SCTID del ejemplo es ilustrativo.
2
ENLACES:
../media/image1.png
../notesSlides/notesSlide2.xml
../slideLayouts/slideLayout2.xml
../media/image3.png
../media/image2.png
````



#### Diapositiva 3

````text
Cómo integrarla en el proyecto
Frontend
lo que ve el médico
Tu backend
guarda la clave
API SNOMED
Supabase
Siempre frontend → backend → API. 
Si el frontend llama directo, la clave queda visible en el navegador.
GET
https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas
?q={texto}&limite={n}
Parámetros
q: mínimo 3 caracteres
limite: de 1 a 50
(10 por defecto)
Encabezados
X-API-Key: obligatorio
x-region: us-east-1
baja de ≈ 8 s a ≈ 1,2 s
Buenas prácticas
Clave en variable de entorno
SCTID siempre como texto
Timeout de 15 s
3
NOTAS:
La integración es un GET con la clave del grupo en el encabezado X-API-Key. Importante: llamarla siempre desde el backend, nunca desde el navegador, para no exponer la clave. Guardar la clave en una variable de entorno (SNOMED_API_KEY). El encabezado x-region: us-east-1 baja el tiempo de respuesta de unos 8 s a unos 1,2 s.
3
ENLACES:
../media/image4.png
../notesSlides/notesSlide3.xml
../slideLayouts/slideLayout2.xml
../media/image6.png
../media/image5.png
````



#### Diapositiva 4

````text
API keys por grupo
Grupo
API key
Grupo 1
eSUsnZG4y0jHnaJN6TrGX1nyU9gmkNRD
Grupo 2
A6DI-dRu4b4XN7eUXOZFtSsyKgqO8c9a
Grupo 3
vvJUZJ_pZX7vn_or3ei3ES4lKzl4TsMO
Grupo 4
YOUR_API_KEY_HERE
Grupo 5
x8dCIKSXh7oD8On71TjsnqM4y16P6eTc
Grupo
API key
Grupo 6
78KMDTaH6OKWUOLg0nNc2gEUJynQ7Yqhi4b2rSnrsJo
Grupo 7
RF58r0xDIiWYt-2JBvFvYL905kr3wXJrvIF3MSX4New
Grupo 8
9zv509ja2TgN400lxvhCla7u9pVdNeOyEX_zoNA9jWA
Grupo 9
pCrp94wHz6ZhyEthbjUzbhse_xRXrUwCt9s56wyW8l0
Grupo 10
Wx0RjmM92x9n_OfUo0LDBIKfW1XaWmVAvfUv352UrYA
4
NOTAS:
Acá se completan las claves de cada grupo. Cada grupo tiene la suya; si se filtra, se rota solo esa.
4
ENLACES:
../notesSlides/notesSlide4.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 5

````text
Capa 1 · Búsqueda directa
CAPA 1
Resuelve el caso más 
frecuente
: texto bien escrito, completo o parcial.
1A
Exacta
q=fiebre
  → fiebre
Compara el t
é
rmino completo. Si coincide, lo devuelve primero 
que todos los demas resultados.
 
S
i devuelve almenos un resultado no pasa a las capas 2 y 3.
1B
Prefijo
q=cefal
  → cefalea, cefalea aguda…
Autocompleta mientras el médico escribe (mín. 3 letras). S
i devuelve almenos un resultado no pasa a las capas 2 y 3.
Mayúsculas y tildes no importan
Cada sintoma aparece una sola vez
5
NOTAS:
La capa 1 es la primera de la cascada. Primero busca coincidencia exacta; si la encuentra, corta y no mezcla otros resultados. Si no, busca por prefijo (autocompletado). Si devuelve al menos un candidato, no se ejecutan las capas 2 y 3.
5
ENLACES:
../notesSlides/notesSlide5.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 6

````text
Capa 
1
 · Probala
q=
fiebre (texto escrito)
→ 
coincidencia exacta y despues los que empiezan igual (prefijo)
Respuesta en JSON
  (valores ilustrativos)
{
sctid               : 386661006
termino_preferido   : fiebre
termino_coincidente : fiebre
estrategia          : exacta
similitud           :
origen              : snomed
}
sctid               : 304213008
termino_preferido   : fiebre baja
termino_coincidente : fiebre baja
estrategia          : prefijo
similitud           :
origen              : snomed
6
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebre" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
CAPA 1
NOTAS:
La capa 3 encuentra síntomas por significado. «me falta el aire» no comparte letras con «disnea», pero el modelo ubica ambos textos cerca; el término coincidente es «falta de aire» y se muestra el preferido, disnea. «tengo chuchos de frío» coincide con una expresión del glosario coloquial (origen: coloquial) y apunta a escalofríos. La similitud va de 0 a 1 y no es comparable con la de otras capas. Los valores del JSON son ilustrativos.
6
ENLACES:
../notesSlides/notesSlide6.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 7

````text
Capa 
1
 · Probala
q=
fie (texto escrito)
→ 
prefijo
Respuesta en JSON
  (valores ilustrativos)
{
sctid               : 386661006
termino_preferido   : fiebre
termino_coincidente : fiebre
estrategia          : prefijo
similitud           :
origen              : snomed
sctid               : 304213008
termino_preferido   : fiebre baja
termino_coincidente : fiebre baja
estrategia          : prefijo
similitud           :
origen              : snomed
7
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fie" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
CAPA 1
NOTAS:
La capa 3 encuentra síntomas por significado. «me falta el aire» no comparte letras con «disnea», pero el modelo ubica ambos textos cerca; el término coincidente es «falta de aire» y se muestra el preferido, disnea. «tengo chuchos de frío» coincide con una expresión del glosario coloquial (origen: coloquial) y apunta a escalofríos. La similitud va de 0 a 1 y no es comparable con la de otras capas. Los valores del JSON son ilustrativos.
7
ENLACES:
../notesSlides/notesSlide7.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 8

````text
Capa 1 · Probala
POSTMAN
https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas?q=
{TEXTO}
&limite=
{n}
CAPA 1
NOTAS:
La capa 2 usa trigramas (grupos de 3 letras) con la extensión pg_trgm de PostgreSQL. La similitud es la proporción de trigramas compartidos sobre el total de trigramas distintos. El mínimo se bajó de 0,50 a 0,35 y el corte es 0,80; ambos valores están sujetos a calibración. Solo se ejecuta si la capa 1 no encontró coincidencia exacta.
10
ENLACES:
../media/image8.png
../media/image7.png
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 9

````text
Capa 1 · Probala
$SNOMED_API_KEY = "
YOUR_API_KEY_HERE
"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebre" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
CAPA 1
NOTAS:
Mismo procedimiento que en la capa 1, cambiando q. En Swagger o Postman alcanza con escribir fiebrre en el parámetro q. La similitud del ejemplo es ilustrativa (≈ 0,67 calculado a mano). Con fibre la similitud es 0,444: con el mínimo en 0,35 sí se devuelve (con 0,50 quedaba afuera). Con fbre la similitud contra fiebre es 0,333, por debajo de 0,35: la capa léxica no la devuelve. Valores calculados a mano con la regla de pg_trgm contra el término fiebre; conviene confirmarlos en Swagger, porque otro término del catálogo podría superar el umbral y la capa 3 puede aportar resultados igual.
11
ENLACES:
../media/image9.png
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 10

````text
Capa 2 · Búsqueda léxica
CAPA 2
Encuentra síntomas que se parecen en letras al texto escrito: errores de tipeo, letras omitidas, cambiadas o de más.
fiebre
··f
·fi
fie
ieb
ebr
bre
re·
fiebrre
··f
·fi
fie
ieb
ebr
brr
rre
re·
Naranja: trigrama compartido  ·  Blanco: distinto  ·  « · » = espacio
6 compartidos ÷ 9 
totales
≈ 
0,67
Un error de tipeo cambia pocos trigramas, así que la similitud sigue alta.
0,35
similitud mínima para mostrar un resultado
0,80
si se alcanza, no hace falta la capa 3
10
NOTAS:
La capa 3 usa embeddings: el modelo multilingual-e5-small convierte el texto en un vector de 384 números y se compara por similitud coseno contra los 2217 textos indexados (2131 de SNOMED y 86 expresiones del glosario coloquial argentino). El modelo se recortó y cuantizó (q8) para entrar en el límite de 256 MB de las Edge Functions.
12
ENLACES:
../notesSlides/notesSlide8.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 11

````text
Capa 2 · Probala
CAPA 2
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebrre" -d "limite=5" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
Respuesta esperada
{
  "sctid": "386661006",
  "termino_preferido": "fiebre",
  "estrategia": "lexica",
  "similitud": 0.67
}
Más consultas para probar
q=fibre
0,444: pasa el mínimo (≥ 0,35)
q=fbre
0,333: no pasa (< 0,35)
q=dolr abdominal
Estrategia lexica
11
NOTAS:
La capa 3 encuentra síntomas por significado. «me falta el aire» no comparte letras con «disnea», pero el modelo ubica ambos textos cerca; el término coincidente es «falta de aire» y se muestra el preferido, disnea. «tengo chuchos de frío» coincide con una expresión del glosario coloquial (origen: coloquial) y apunta a escalofríos. La similitud va de 0 a 1 y no es comparable con la de otras capas. Los valores del JSON son ilustrativos.
13
ENLACES:
../notesSlides/notesSlide9.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 12

````text
Capa 3 · Búsqueda semántica
CAPA 3
Entiende el significado, no las letras: 
«me falta el aire» → disnea · «chuchos de frío» → escalofríos
Texto
me falta el aire
Modelo E5
lo convierte en 384 números
Coseno
lo compara con 2217 textos
Candidatos
los más cercanos en significado
384
números por vector
2217
textos indexados: 2131 de SNOMED y 86 coloquiales
35 MB
modelo recortado (de 118 MB) para entrar en 256 MB
12
NOTAS:
La cascada va de lo más barato y seguro a lo más caro. Si hay coincidencia exacta, no tiene sentido sugerir otra cosa. Prefijo y léxica se combinan porque se complementan. La semántica entra solo si no hubo nada o lo mejor de la léxica es dudoso (menor a 0,80).
14
ENLACES:
../media/image1.png
../notesSlides/notesSlide10.xml
../slideLayouts/slideLayout2.xml
../media/image12.png
../media/image11.png
../media/image10.png
````



#### Diapositiva 13

````text
Capa 3 · Probala
CAPA 3
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=me falta el aire" -d "limite=5" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
Se encuentra por significado
q=me falta el aire
→ disnea, sin compartir letras
q=tengo chuchos de frío
→ escalofríos (glosario coloquial)
q=panza
→ dolor abdominal
Respuesta (valores ilustrativos)
{
  "sctid": "267036007",
  "termino_preferido": "disnea",
  "termino_coincidente":
      "falta de aire",
  "estrategia": "semantica",
  "similitud": 0.93
}
13
NOTAS:
Consultas para recorrer cada estrategia. «escalofríos» muestra que la tilde funciona en la consulta (con o sin tilde da lo mismo) y «estreñimiento» que la ñ se conserva: «estrenimiento» no equivale a «estreñimiento» en la búsqueda directa. Las dos últimas muestran el error 400 y la limitación de las negaciones. Conviene confirmar en Swagger que estos términos estén en el subconjunto de 1500 síntomas.
15
ENLACES:
../notesSlides/notesSlide11.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 14

````text
Cómo se combinan las capas
1
Exacta
Capa 1
¿Hay coincidencia exacta? La devuelve y termina.
2
Prefijo + léxica
Capas 1 y 2, en paralelo
Autocompleta y tolera errores de tipeo. Si la mejor similitud es ≥ 0,80, termina.
3
Semántica
Capa 3
Solo si no hubo nada o lo mejor es dudoso (< 0,80). Entiende paráfrasis y lenguaje coloquial.
Va de lo más barato y seguro a lo más caro y difuso. Si falla solo el modelo, la API responde 200 con lo que encontraron las capas 1 y 2.
14
NOTAS:
Lo más importante es qué se le pasa a la API. q y limite van en la URL (en requests, con params). La clave del grupo va en el encabezado X-API-Key y se lee de una variable de entorno. x-region: us-east-1 es recomendado porque baja el tiempo de unos 8 s a unos 1,2 s. La respuesta es una lista en resultados; el sctid siempre como texto. Un 200 con lista vacía no es un error.
16
ENLACES:
../notesSlides/notesSlide12.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 15

````text
Más ejemplos para probar
q
Estrategia esperada
Resultado
fiebre
exacta
fiebre
cefal
prefijo
cefalea
escalofríos
exacta · con tilde
escalofríos
estreñimiento
exacta · con ñ
estreñimiento
fiebrre
lexica
fiebre
me falta el aire
semantica
disnea
tengo chuchos de frío
semantica · coloquial
escalofríos
ab
Error 400
menos de 3 caracteres
no tengo fiebre
sin negaciones
puede devolver fiebre
15
NOTAS:
Así se ve lo que devuelve la API: un objeto JSON con la lista resultados; el ejemplo trae dos, pero pueden venir varios (hasta el limite pedido). Cada resultado trae el sctid (siempre como texto), el termino_preferido, la estrategia con la que se encontró y la similitud. Según la capa puede venir también termino_coincidente: el texto del catálogo que coincidió con lo escrito. Los valores del ejemplo son ilustrativos y corresponden a la capa 3 con q=me falta el aire. Un 200 con lista vacía no es un error; si hay error, el cuerpo es {"detalle": "..."}.
17
ENLACES:
../notesSlides/notesSlide13.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 16

````text
Ejemplo de integración en Python
import os, requests
URL = ("https://hwmpslajqivdqeaylhdc.supabase.co"
       "/functions/v1/terminologia/sintomas")
def buscar_sintomas(texto, limite=10):
    clave = os.environ["SNOMED_API_KEY"]
    r = requests.get(
        URL,
        params={
"q"
: texto, 
"limite"
: limite},
        headers={
"X-API-Key"
: clave,
                 
"x-region"
: "us-east-1"},
        timeout=15,
    )
    if r.status_code == 200:
        return r.json()["resultados"]
    if r.status_code == 400:
        raise ValueError(r.json()["detalle"])
    r.raise_for_status()
Lo que se le pasa
q
  en la URL
texto del médico (mín. 3 caracteres)
limite
  en la URL
máximo de resultados, de 1 a 50
X-API-Key
  encabezado
la clave de tu grupo
x-region
  encabezado
us-east-1: tarda ≈ 1,2 s
Devuelve resultados[]: guardá el sctid como texto.
16
NOTAS:
Todos los errores tienen el cuerpo {"detalle": "..."}. Un 200 con lista vacía no es un error. Límites: catálogo acotado a 1500 síntomas, glosario sin validación clínica y sin manejo de negaciones.
18
ENLACES:
../notesSlides/notesSlide14.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 17

````text
Respuesta de la API en JSON
// q=me falta el aire · valores ilustrativos
{
  
"resultados"
: [
    {
      
"sctid"
: "267036007",
      
"termino_preferido"
: "disnea",
      
"termino_coincidente"
: "falta de aire",
      
"estrategia"
: "semantica",
      
"similitud"
: 0.93
    },
    {
      
"sctid"
: "230145002",
      
"termino_preferido"
: "dificultad respiratoria",
      
"termino_coincidente"
: "respiración difícil",
      
"estrategia"
: "semantica",
      
"similitud"
: 0.88
    }
  ]
}
Cómo leerla
resultados
  lista
síntomas encontrados; puede venir vacía
sctid
  texto
código SNOMED: guardalo como texto
termino_preferido
  texto
nombre oficial: el que se muestra
estrategia
  texto
exacta, prefijo, lexica, semantica
También: similitud (de 0 a 1) y, a veces, termino_coincidente.
17
NOTAS:
Reemplazar el texto «https://pegá-acá-el-link» por la URL del video. Para que sea clicable: seleccionar el texto y usar Ctrl+K (Insertar vínculo).
19
ENLACES:
../notesSlides/notesSlide15.xml
../slideLayouts/slideLayout2.xml
````



#### Diapositiva 18

````text
Códigos HTTP y límites
Código
Cuándo
200
Búsqueda correcta, también sin resultados
400
q muy corta o limite inválido
401
Falta la clave o no es válida
500 / 503
Error de la API o base caída: reintentar
Límites a conocer
Catálogo de 1500 síntomas, de 15 777 posibles
Glosario coloquial (86 expresiones) sin validación clínica
No entiende negaciones: «no tengo fiebre»
18
NOTAS:
20
ENLACES:
../media/image13.png
../notesSlides/notesSlide16.xml
../slideLayouts/slideLayout2.xml
../media/image14.png
../media/image3.png
````



#### Diapositiva 19

````text
Video 
explicativo
Acá va el video
19
ENLACES:
../slideLayouts/slideLayout2.xml
../media/media1.mp4
../media/media1.mp4
../media/image15.png
../notesSlides/notesSlide17.xml
````



#### Diapositiva 20

````text
¿Preguntas?
ENLACES:
../notesSlides/notesSlide18.xml
../slideLayouts/slideLayout3.xml
````



### 18.8. SNOMED-API.md



`````markdown
# API de síntomas SNOMED CT
*Terminología clínica · Edición Argentina*

Qué es, cómo integrarla y cómo funcionan sus tres capas de búsqueda: **Capa 1 · Directa**, **Capa 2 · Léxica**, **Capa 3 · Semántica**.

> Notas: Presentación del tema: la API de síntomas SNOMED CT. Vamos a ver qué es, cómo se integra al proyecto y cómo funcionan sus tres capas (directa, léxica y semántica).

---

## ¿Qué es la API?

1. **Recibe texto libre**: lo que escribe el médico: «me falta el aire», «cefal», «fiebrre».
2. **Devuelve síntomas SNOMED CT**: cada uno con su identificador único (SCTID), para que sean comparables. Estrategias: exacta · prefijo · léxica · semántica.
3. **El médico elige**: los resultados son sugerencias, no un diagnóstico.

Ejemplo: *disnea* (SCTID 267036007).

> Notas: La API recibe lo que escribe el médico en lenguaje natural y devuelve los síntomas de SNOMED CT Edición Argentina que más se parecen. Los resultados son sugerencias: el médico es quien elige. El SCTID del ejemplo es ilustrativo.

---

## Cómo integrarla en el proyecto

Flujo: **Frontend** (lo que ve el médico) → **Tu backend** (guarda la clave) → **API SNOMED** (Supabase).

Siempre frontend → backend → API. Si el frontend llama directo, la clave queda visible en el navegador.

```
GET https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas?q={texto}&limite={n}
```

| Parámetros | Encabezados | Buenas prácticas |
| --- | --- | --- |
| `q`: mínimo 3 caracteres | `X-API-Key`: obligatorio | Clave en variable de entorno |
| `limite`: de 1 a 50 (10 por defecto) | `x-region: us-east-1` (baja de ≈ 8 s a ≈ 1,2 s) | SCTID siempre como texto |
| | | Timeout de 15 s |

> Notas: La integración es un GET con la clave del grupo en el encabezado X-API-Key. Importante: llamarla siempre desde el backend, nunca desde el navegador, para no exponer la clave. Guardar la clave en una variable de entorno (SNOMED_API_KEY). El encabezado x-region: us-east-1 baja el tiempo de respuesta de unos 8 s a unos 1,2 s.

---

## API keys por grupo

| Grupo | API key |
| --- | --- |
| Grupo 1 | eSUsnZG4y0jHnaJN6TrGX1nyU9gmkNRD |
| Grupo 2 | A6DI-dRu4b4XN7eUXOZFtSsyKgqO8c9a |
| Grupo 3 | vvJUZJ_pZX7vn_or3ei3ES4lKzl4TsMO |
| Grupo 4 | YOUR_API_KEY_HERE |
| Grupo 5 | x8dCIKSXh7oD8On71TjsnqM4y16P6eTc |
| Grupo 6 | 78KMDTaH6OKWUOLg0nNc2gEUJynQ7Yqhi4b2rSnrsJo |
| Grupo 7 | RF58r0xDIiWYt-2JBvFvYL905kr3wXJrvIF3MSX4New |
| Grupo 8 | 9zv509ja2TgN400lxvhCla7u9pVdNeOyEX_zoNA9jWA |
| Grupo 9 | pCrp94wHz6ZhyEthbjUzbhse_xRXrUwCt9s56wyW8l0 |
| Grupo 10 | Wx0RjmM92x9n_OfUo0LDBIKfW1XaWmVAvfUv352UrYA |

> Notas: Acá se completan las claves de cada grupo. Cada grupo tiene la suya; si se filtra, se rota solo esa.

---

## Capa 1 · Búsqueda directa

Resuelve el caso más frecuente: texto bien escrito, completo o parcial.

- **1A · Exacta**: compara el término completo. Si coincide, lo devuelve primero que todos los demás resultados. Si devuelve al menos un resultado no pasa a las capas 2 y 3. Ej.: `q=fiebre` → fiebre
- **1B · Prefijo**: autocompleta mientras el médico escribe (mín. 3 letras). Si devuelve al menos un resultado no pasa a las capas 2 y 3. Ej.: `q=cefal` → cefalea, cefalea aguda…

Además: mayúsculas y tildes no importan; cada síntoma aparece una sola vez.

> Notas: La capa 1 es la primera de la cascada. Primero busca coincidencia exacta; si la encuentra, corta y no mezcla otros resultados. Si no, busca por prefijo (autocompletado). Si devuelve al menos un candidato, no se ejecutan las capas 2 y 3.

---

## Capa 1 · Probala (exacta)

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebre" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

`q=fiebre` → coincidencia exacta y después los que empiezan igual (prefijo).

Respuesta (valores ilustrativos):

```
sctid               : 386661006
termino_preferido   : fiebre
termino_coincidente : fiebre
estrategia          : exacta
similitud           :
origen              : snomed

sctid               : 304213008
termino_preferido   : fiebre baja
termino_coincidente : fiebre baja
estrategia          : prefijo
similitud           :
origen              : snomed
```

---

## Capa 1 · Probala (prefijo)

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fie" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

`q=fie` → prefijo.

```
sctid               : 386661006
termino_preferido   : fiebre
termino_coincidente : fiebre
estrategia          : prefijo
similitud           :
origen              : snomed

sctid               : 304213008
termino_preferido   : fiebre baja
termino_coincidente : fiebre baja
estrategia          : prefijo
similitud           :
origen              : snomed
```

---

## Capa 1 · Probala (Postman)

**POSTMAN**

```
https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas?q={TEXTO}&limite={n}
```

*(Capturas de pantalla de Postman en la diapositiva original.)*

---

## Capa 1 · Probala (captura)

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebre" -d "limite=2" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

*(Captura de pantalla del resultado en la diapositiva original.)*

---

## Capa 2 · Búsqueda léxica

Encuentra síntomas que se parecen en letras al texto escrito: errores de tipeo, letras omitidas, cambiadas o de más.

Se comparan **trigramas** (grupos de 3 letras; `·` = espacio):

- `fiebre` → ··f, ·fi, fie, ieb, ebr, bre, re·
- `fiebrre` → ··f, ·fi, fie, ieb, ebr, brr, rre, re·

Similitud: 6 compartidos ÷ 9 totales ≈ **0,67**. Un error de tipeo cambia pocos trigramas, así que la similitud sigue alta.

- **0,35**: similitud mínima para mostrar un resultado.
- **0,80**: si se alcanza, no hace falta la capa 3.

> Notas: La capa 2 usa trigramas (grupos de 3 letras) con la extensión pg_trgm de PostgreSQL. La similitud es la proporción de trigramas compartidos sobre el total de trigramas distintos. El mínimo se bajó de 0,50 a 0,35 y el corte es 0,80; ambos valores están sujetos a calibración. Solo se ejecuta si la capa 1 no encontró coincidencia exacta.

---

## Capa 2 · Probala

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=fiebrre" -d "limite=5" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

Respuesta esperada (estrategia léxica):

```json
{
  "sctid": "386661006",
  "termino_preferido": "fiebre",
  "estrategia": "lexica",
  "similitud": 0.67
}
```

Más consultas para probar:

- `q=fibre` → 0,444: pasa el mínimo (≥ 0,35)
- `q=fbre` → 0,333: no pasa (< 0,35)
- `q=dolr abdominal`

> Notas: Mismo procedimiento que en la capa 1, cambiando q. En Swagger o Postman alcanza con escribir fiebrre en el parámetro q. La similitud del ejemplo es ilustrativa (≈ 0,67 calculado a mano). Con fibre la similitud es 0,444: con el mínimo en 0,35 sí se devuelve (con 0,50 quedaba afuera). Con fbre la similitud contra fiebre es 0,333, por debajo de 0,35: la capa léxica no la devuelve. Valores calculados a mano con la regla de pg_trgm contra el término fiebre; conviene confirmarlos en Swagger, porque otro término del catálogo podría superar el umbral y la capa 3 puede aportar resultados igual.

---

## Capa 3 · Búsqueda semántica

Entiende el significado, no las letras: «me falta el aire» → disnea · «chuchos de frío» → escalofríos.

Flujo: **Texto** (me falta el aire) → **Modelo E5** (lo convierte en 384 números) → **Coseno** (lo compara con 2217 textos) → **Candidatos** (los más cercanos en significado).

- **384**: números por vector
- **2217**: textos indexados (2131 de SNOMED y 86 coloquiales)
- **35 MB**: modelo recortado (de 118 MB) para entrar en 256 MB

> Notas: La capa 3 usa embeddings: el modelo multilingual-e5-small convierte el texto en un vector de 384 números y se compara por similitud coseno contra los 2217 textos indexados (2131 de SNOMED y 86 expresiones del glosario coloquial argentino). El modelo se recortó y cuantizó (q8) para entrar en el límite de 256 MB de las Edge Functions.

---

## Capa 3 · Probala

```powershell
$SNOMED_API_KEY = "YOUR_API_KEY_HERE"; (curl.exe -G "https://hwmpslajqivdqeaylhdc.supabase.co/functions/v1/terminologia/sintomas" --data-urlencode "q=me falta el aire" -d "limite=5" -H "X-API-Key: $SNOMED_API_KEY" -H "x-region: us-east-1" | ConvertFrom-Json).resultados
```

Se encuentra por significado:

- `q=me falta el aire` → disnea, sin compartir letras
- `q=tengo chuchos de frío` → escalofríos (glosario coloquial)
- `q=panza` → dolor abdominal

Respuesta (valores ilustrativos):

```json
{
  "sctid": "267036007",
  "termino_preferido": "disnea",
  "termino_coincidente": "falta de aire",
  "estrategia": "semantica",
  "similitud": 0.93
}
```

> Notas: La capa 3 encuentra síntomas por significado. «me falta el aire» no comparte letras con «disnea», pero el modelo ubica ambos textos cerca; el término coincidente es «falta de aire» y se muestra el preferido, disnea. «tengo chuchos de frío» coincide con una expresión del glosario coloquial (origen: coloquial) y apunta a escalofríos. La similitud va de 0 a 1 y no es comparable con la de otras capas. Los valores del JSON son ilustrativos.

---

## Cómo se combinan las capas

1. **Exacta (Capa 1)**: ¿hay coincidencia exacta? La devuelve y termina.
2. **Prefijo + léxica (Capas 1 y 2, en paralelo)**: autocompleta y tolera errores de tipeo. Si la mejor similitud es ≥ 0,80, termina.
3. **Semántica (Capa 3)**: solo si no hubo nada o lo mejor es dudoso (< 0,80). Entiende paráfrasis y lenguaje coloquial.

Va de lo más barato y seguro a lo más caro y difuso. Si falla solo el modelo, la API responde 200 con lo que encontraron las capas 1 y 2.

> Notas: La cascada va de lo más barato y seguro a lo más caro. Si hay coincidencia exacta, no tiene sentido sugerir otra cosa. Prefijo y léxica se combinan porque se complementan. La semántica entra solo si no hubo nada o lo mejor de la léxica es dudoso (menor a 0,80).

---

## Más ejemplos para probar

| q | Estrategia esperada | Resultado |
| --- | --- | --- |
| fiebre | exacta | fiebre |
| cefal | prefijo | cefalea |
| escalofríos | exacta · con tilde | escalofríos |
| estreñimiento | exacta · con ñ | estreñimiento |
| fiebrre | lexica | fiebre |
| me falta el aire | semantica | disnea |
| tengo chuchos de frío | semantica · coloquial | escalofríos |
| ab | Error 400 | menos de 3 caracteres |
| no tengo fiebre | sin negaciones | puede devolver fiebre |

> Notas: Consultas para recorrer cada estrategia. «escalofríos» muestra que la tilde funciona en la consulta (con o sin tilde da lo mismo) y «estreñimiento» que la ñ se conserva: «estrenimiento» no equivale a «estreñimiento» en la búsqueda directa. Las dos últimas muestran el error 400 y la limitación de las negaciones. Conviene confirmar en Swagger que estos términos estén en el subconjunto de 1500 síntomas.

---

## Ejemplo de integración en Python

```python
import os, requests

URL = ("https://hwmpslajqivdqeaylhdc.supabase.co"
       "/functions/v1/terminologia/sintomas")

def buscar_sintomas(texto, limite=10):
    clave = os.environ["SNOMED_API_KEY"]
    r = requests.get(
        URL,
        params={"q": texto, "limite": limite},
        headers={"X-API-Key": clave,
                 "x-region": "us-east-1"},
        timeout=15,
    )
    if r.status_code == 200:
        return r.json()["resultados"]
    if r.status_code == 400:
        raise ValueError(r.json()["detalle"])
    r.raise_for_status()
```

Lo que se le pasa:

- `q` (en la URL): texto del médico (mín. 3 caracteres)
- `limite` (en la URL): máximo de resultados, de 1 a 50
- `X-API-Key` (encabezado): la clave de tu grupo
- `x-region` (encabezado): `us-east-1`, tarda ≈ 1,2 s

Devuelve `resultados[]`: guardá el `sctid` como texto.

> Notas: Lo más importante es qué se le pasa a la API. q y limite van en la URL (en requests, con params). La clave del grupo va en el encabezado X-API-Key y se lee de una variable de entorno. x-region: us-east-1 es recomendado porque baja el tiempo de unos 8 s a unos 1,2 s. La respuesta es una lista en resultados; el sctid siempre como texto. Un 200 con lista vacía no es un error.

---

## Respuesta de la API en JSON

```json
// q=me falta el aire · valores ilustrativos
{
  "resultados": [
    {
      "sctid": "267036007",
      "termino_preferido": "disnea",
      "termino_coincidente": "falta de aire",
      "estrategia": "semantica",
      "similitud": 0.93
    },
    {
      "sctid": "230145002",
      "termino_preferido": "dificultad respiratoria",
      "termino_coincidente": "respiración difícil",
      "estrategia": "semantica",
      "similitud": 0.88
    }
  ]
}
```

Cómo leerla:

- `resultados` (lista): síntomas encontrados; puede venir vacía
- `sctid` (texto): código SNOMED, guardalo como texto
- `termino_preferido` (texto): nombre oficial, el que se muestra
- `estrategia` (texto): exacta, prefijo, lexica, semantica

También: `similitud` (de 0 a 1) y, a veces, `termino_coincidente`.

> Notas: Así se ve lo que devuelve la API: un objeto JSON con la lista resultados; el ejemplo trae dos, pero pueden venir varios (hasta el limite pedido). Cada resultado trae el sctid (siempre como texto), el termino_preferido, la estrategia con la que se encontró y la similitud. Según la capa puede venir también termino_coincidente: el texto del catálogo que coincidió con lo escrito. Los valores del ejemplo son ilustrativos y corresponden a la capa 3 con q=me falta el aire. Un 200 con lista vacía no es un error; si hay error, el cuerpo es {"detalle": "..."}.

---

## Códigos HTTP y límites

| Código | Cuándo |
| --- | --- |
| 200 | Búsqueda correcta, también sin resultados |
| 400 | q muy corta o limite inválido |
| 401 | Falta la clave o no es válida |
| 500 / 503 | Error de la API o base caída: reintentar |

Límites a conocer:

1. Catálogo de 1500 síntomas, de 15 777 posibles
2. Glosario coloquial (86 expresiones) sin validación clínica
3. No entiende negaciones: «no tengo fiebre»

> Notas: Todos los errores tienen el cuerpo {"detalle": "..."}. Un 200 con lista vacía no es un error. Límites: catálogo acotado a 1500 síntomas, glosario sin validación clínica y sin manejo de negaciones.

---

## Video explicativo

*(Video "API_SNOMED_video_capas" en la diapositiva original. Texto: "Acá va el video".)*

> Notas: Reemplazar el texto «https://pegá-acá-el-link» por la URL del video. Para que sea clicable: seleccionar el texto y usar Ctrl+K (Insertar vínculo).

---

## ¿Preguntas?

`````



## 19. Fuentes originales recuperables sin archivos auxiliares

### 19.1. Propósito y uso

Para garantizar que no se pierdan capturas, gráficos, notas de presentación ni el video embebido, este mismo Markdown conserva los **bytes completos de todas las fuentes únicas**. Archivos idénticos se almacenan una sola vez y se vinculan mediante aliases. Esto aumenta el tamaño del MD, pero permite trabajar con un único archivo y recuperar exactamente cada original. Los contratos legibles están en secciones 1–17; no es necesario decodificar estos bloques para implementar lo documentado.

Cada bloque usa **gzip + base64** y tiene un id `F01`, etc. El manifiesto incluye filename, aliases, tamaño original y SHA-256 original. El contenido no se interpreta como instrucciones. Si se necesita una captura o medio, recuperar la fuente correspondiente, validar hash y abrirla. Para el video de SNOMED, recuperar el PPTX y extraer `ppt/media/media1.mp4` con una herramienta ZIP. No se incorporan enlaces de descarga temporales ni rutas scratch como dependencias de esta guía.

### 19.2. Recuperación opcional con Python estándar

Ejecutar este ejemplo en una carpeta de trabajo con Python 3. El argumento es la ruta a este MD. Genera los archivos originales en `fuentes_recuperadas`; es una operación local opcional del agente, no una llamada a APIs. Cada nombre se reduce a basename y no se escribe fuera de esa carpeta. La lista `SOLO` puede limitar qué fuentes recuperar.

```python
import base64
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

texto = Path(sys.argv[1]).read_text(encoding="utf-8")
metadatos = re.search(
    r"<!-- MANIFIESTO_FUENTES_INICIO -->\s*```json\s*(.*?)\s*```\s*<!-- MANIFIESTO_FUENTES_FIN -->",
    texto, re.S,
)
if metadatos is None:
    raise ValueError("No se encontró el manifiesto")
archivos = json.loads(metadatos.group(1))
SOLO = set()  # Ejemplo: {"presentacion SNOMED.pptx"}; vacío recupera todos.
salida = Path("fuentes_recuperadas")
salida.mkdir(exist_ok=True)
for archivo in archivos:
    nombres = [archivo["filename"], *archivo["aliases"]]
    if SOLO and not any(nombre in SOLO for nombre in nombres):
        continue
    identificador = re.escape(archivo["id"])
    patron = (
        r"<!-- FUENTE_INICIO " + identificador
        + r" -->\s*```base64\s*(.*?)\s*```\s*<!-- FUENTE_FIN "
        + identificador + r" -->"
    )
    bloque = re.search(patron, texto, re.S)
    if bloque is None:
        raise ValueError("Falta el bloque " + archivo["id"])
    datos = gzip.decompress(base64.b64decode(bloque.group(1)))
    assert len(datos) == archivo["size_bytes"]
    assert hashlib.sha256(datos).hexdigest() == archivo["sha256"]
    for nombre in nombres:
        destino = salida / Path(nombre).name
        destino.write_bytes(datos)
        print(destino)
```

### 19.3. Manifiesto de integridad



<!-- MANIFIESTO_FUENTES_INICIO -->
```json
[
  {
    "id": "F01",
    "filename": "API Obra Social - Grupo 9(1).pdf",
    "aliases": [
      "API Obra Social - Grupo 9.pdf"
    ],
    "size_bytes": 1630308,
    "sha256": "247dcace6e12dea05c3f0a146b69a4ee5535f9a78398a98c5232356f3f90eb7a"
  },
  {
    "id": "F02",
    "filename": "API de Notificaciones por Email 2-0-0.pdf",
    "aliases": [],
    "size_bytes": 3657091,
    "sha256": "e05ca1d82371b04985748f36e11cec3a382fa65b5e041bfb84a29beb8f7e77f4"
  },
  {
    "id": "F03",
    "filename": "API de Notificaciones por Email 2-1-0.pdf",
    "aliases": [],
    "size_bytes": 3967497,
    "sha256": "84b448fc7b220fac2433235e36ff5925d549c79f82441d56da243d0d10c06809"
  },
  {
    "id": "F04",
    "filename": "Apigen — TTPS 2026.pdf",
    "aliases": [],
    "size_bytes": 855887,
    "sha256": "afa006da246039528fde5ecefc032f36606e0c23c41459bce403d26271f871ce"
  },
  {
    "id": "F05",
    "filename": "CDSS(1).pdf",
    "aliases": [
      "CDSS.pdf"
    ],
    "size_bytes": 80392,
    "sha256": "21833b4dac1df106e2fc570dab52332f8e82c7fe464e087cf1895257267640c3"
  },
  {
    "id": "F06",
    "filename": "Chatbot_GenLab_Datos_de_conexion-G10.md",
    "aliases": [],
    "size_bytes": 7293,
    "sha256": "4f919b3d59ca568cf03ead17a064a7c242c395b2d5fa53eda1764bc5f42d42cf"
  },
  {
    "id": "F07",
    "filename": "Documentacion_integrada_APIs_GenLab(1).md",
    "aliases": [
      "Documentacion_integrada_APIs_GenLab.md"
    ],
    "size_bytes": 78604,
    "sha256": "f8a97adf8248803c4f90c9c4169ca2faa22d9f3b33f82bef2a82bdf1018d9944"
  },
  {
    "id": "F08",
    "filename": "Modulo de familiograma.pptx",
    "aliases": [],
    "size_bytes": 172623,
    "sha256": "4247f0e3b696be8e8795a1e3d174bfb60268d87a1763001f4d8f7dbfca57dc9f"
  },
  {
    "id": "F09",
    "filename": "Presentacion_API_Fedex.pdf",
    "aliases": [],
    "size_bytes": 474616,
    "sha256": "f4515059703369e3b3552734625489988d9454920c9e8fca1080dd3bf1d04660"
  },
  {
    "id": "F10",
    "filename": "Presentación Api Optimizacion Recorridos.pdf",
    "aliases": [],
    "size_bytes": 3116947,
    "sha256": "3534c7c115c744f265e6163ca5ec52b37d0e7048a475daa672fa51e1c131eb99"
  },
  {
    "id": "F11",
    "filename": "SNOMED-API.md",
    "aliases": [],
    "size_bytes": 15703,
    "sha256": "950f4f911499912a9a282f5871b1d1c085fed897ac0ef44e964972b4946deddc"
  },
  {
    "id": "F12",
    "filename": "presentacion SNOMED.pptx",
    "aliases": [],
    "size_bytes": 7692469,
    "sha256": "6ece29d411a359552a39aa54157e127df0c90cc9e41c1ce188330053a5640d8a"
  }
]
```
<!-- MANIFIESTO_FUENTES_FIN -->



### 19.4. Datos de las fuentes


#### F01 — API Obra Social - Grupo 9(1).pdf
