# Registro de decisiones de la API de terminología SNOMED CT

**Versión 1.0 · 2026-10-29.** Primera versión del registro. La API todavía no tiene una publicación (release), así que las revisiones de trabajo del 23 al 29 de octubre de 2026 se consolidan en esta versión, sin numeración propia. Contiene: la implementación del modelo V5 y el paso 1 (curaduría CUR-01, lista cerrada CUR-02, contrato, convención, refset y licencia), del 2026-10-23; los tres cambios de requerimientos que la cátedra y el equipo trajeron el 2026-10-28 (despliegue en Supabase, endpoint único con códigos HTTP y subconjunto de síntomas), la capa semántica, la función caliente y la región de los clientes (API-15 a API-19, CUR-05, SEM-01 y SEM-02), del 2026-10-28; y el mínimo de similitud léxica 0,35 (API-20) y los exactos completados con prefijo (API-21), del 2026-10-29. API-13 queda sustituida por API-15. Antes había una lista de propuestas sin fecha; sus puntos se conservan en «Antecedentes». Grados de certeza: **Decidido (equipo)**, **Criterio técnico**, **Provisional** y **Pendiente**. Ninguna de estas decisiones es una confirmación del Product Owner.

## Decisiones

| ID | Decisión | Grado | Procedencia |
|---|---|---|---|
| API-01 | Se adopta el **modelo V5 de versión única** (`MODELO_CONCEPTUAL_V5_VERSION_UNICA.md`). El diseño versionado (`TerminologyRelease`, clave `(release_id, component_id)`) queda como antecedente; V5 §5 explica cómo retomarlo. | Decidido (equipo) | Instrucción del usuario (Matías Caubet), 2026-10-23 |
| API-02 | La API es un **proyecto Django + Ninja propio** en `API - SNOMED/API_SNOMED/` (antes `snomed_api_prototipo`; renombrada el 2026-10-23 por pedido del usuario), separado del core. | Decidido (equipo) | WBS («Proyecto propio») y `app/Estructura_Repositorio_Exoma.md`; D-09 |
| API-03 | Se **retira `app/terminologia`** del core: duplicaba la API con otro modelo. El cliente del core va en `app/integraciones/` cuando exista contrato. | Decidido (equipo) | Instrucción del usuario, 2026-10-23. Avisar al autor del commit eaab3b7 |
| API-04 | Tablas, columnas y modelos llevan **nombres en español**, iguales a los del modelo físico de CasER y `snomed_v5_postgresql.sql`. | Decidido (equipo) | Instrucción del usuario, 2026-10-23 |
| API-05 | ~~Semilla provisional de 18 síntomas~~. **Sustituida por CUR-01** (2026-10-23): el CSV se eliminó y la importación selecciona los síntomas aplicando la regla sobre la release. | Sustituida | Instrucción del usuario, 2026-10-23 |
| API-06 | **Una sola normalización**: `normalizacion.normalizar()` replica la columna generada `termino_normalizado`, que pasa a minúsculas, quita tildes y conserva la ñ. No quita puntuación ni colapsa espacios. | Criterio técnico | Revisión de calidad 2026-10-23; corrige la divergencia con el antiguo `app/terminologia/normalizacion.py` |
| API-07 | `lower()` se aplica con la **collation ICU `und-x-icu`**. Con la collation por defecto, el resultado depende del locale de la base: con locale C, `lower('FIÉBRE')` da `fiÉbre`. Esto agrega una collation explícita a la expresión del SQL V5, sin cambiar lo que calcula en una base con locale UTF-8. | Criterio técnico | Comprobado en PostgreSQL 18 el 2026-10-23 (`tests/test_normalizacion.py`) |
| API-08 | Refset de idioma **450828004** («castellano para América Latina»), configurable con `SNOMED_REFSET_IDIOMA`. Es el único refset castellano que declara `release_package_information.json`; los otros dos son en-US y en-GB. El `languageCode` no decide preferencias (RN08). | Decidido (equipo) | Instrucción del usuario, 2026-10-23 (paso 1). Responde PO_PREGUNTAS 4 como decisión del equipo, no del PO |
| API-09 | El dominio `sctid` del script se implementa con `CHECK` por columna (`^[1-9][0-9]{5,17}$`), que el ORM puede expresar. Los triggers, la vista y las funciones van en la migración `0002_reglas_v5` (RunSQL reversible). | Criterio técnico | Equivalente al script V5 |
| API-10 | **Supabase** es el destino después de PostgreSQL local. Se usan las mismas migraciones, conectando por el session pooler (5432) o por conexión directa. Las 5 tablas tienen **RLS activado sin políticas** y la vista `clasificacion_vigente` usa `security_invoker`, para que PostgREST no las exponga. | Decidido (equipo) | Instrucción del usuario, 2026-10-23. Licencia: API-14 |
| API-11 | El importador usa staging con `COPY` y upsert en **una transacción**. Las columnas inmutables entran en el `SET` para que el trigger aborte si RF2 las cambiara, en lugar de ignorarlo. Una carga idéntica escribe 0 filas (RN15). | Criterio técnico | `docs/IMPORTACION.md` |
| API-12 | **Convención de módulos del core** (`app/Estructura_Repositorio_Exoma.md` § «Estructura interna de un módulo»): `controller.py` (router Ninja), `schemas.py`, `services.py` y `queries.py` opcional. `config/api.py` crea el `NinjaAPI`, igual que en el core. | Decidido (equipo) | Instrucción del usuario, 2026-10-23 (paso 1); resuelve la tarea del WBS «Unificar convenciones con el core» |
| API-13 | ~~**Contrato de la API** v1.0: tres endpoints de lectura de síntomas bajo `/api/terminologia/sintomas`, SCTID como texto, API key en encabezado. Se implementa en el paso 5.~~ **Sustituida por API-15** (2026-10-28); se conservan el SCTID como texto y la API key en encabezado. | Sustituida | Instrucción del usuario, 2026-10-23 (paso 1); D-09 deja el contrato al equipo. No es confirmación del PO |
| API-14 | **Licencia**: el equipo cuenta con licencia SNOMED CT para investigación, sin fines de lucro, y el repositorio es privado. Habilita alojar la terminología en Supabase (API-10). Los archivos RF2 siguen sin versionarse. | Decidido (equipo) | Declaración del usuario, 2026-10-23; responde PO_PREGUNTAS 9 |
| CUR-01 | **Curaduría de síntomas, regla general**: regla terminológica reproducible (`apps/terminologia/curaduria.py`), detallada abajo. Los conceptos que la cumplen se registran como clasificación **aprobada** con el criterio «CUR-01 v1: regla terminológica del equipo (2026-10-23), sin validación clínica individual». | Decidido (equipo) | Instrucción del usuario, 2026-10-23: «la curaduría la hacés vos, en base a las definiciones de la documentación y a los criterios de SNOMED»; «es central que las tablas solo referencien a síntomas y no a medicamentos o enfermedades» |
| CUR-02 | **Lista cerrada de manifestaciones lisosomales**: 34 manifestaciones de las cinco patologías (D-01) que CUR-01 excluye, casi siempre porque SNOMED las tipifica como «(trastorno)» (esplenomegalia, opacidad corneal, miocardiopatía, etc.). Nunca incluye las patologías en sí. Criterio «CUR-02 v1: manifestación de patología lisosomal (D-01), lista cerrada del equipo (2026-10-23), a validar por el Gerente médico». | Decidido (equipo), a validar | Elección del usuario, 2026-10-23, ante la tensión entre «sin enfermedades» y O17 detectada en la revisión de calidad. La lista y la asignación a patologías las armó el agente; no son confirmación clínica ni del PO |
| CUR-03 | **Ciclo de vida de las clasificaciones**: un síntoma aprobado que deja de cumplir CUR-01 y no está en CUR-02 recibe una clasificación **rechazada** (RN11) y deja de ofrecerse, pero el concepto permanece en `concepto` porque tiene historial. Así, en una publicación futura `concepto` podría contener un concepto que pasó a «(trastorno)», aunque no se ofrezca. | Criterio técnico | RN11 (las clasificaciones no se borran); señalado en la revisión de calidad 2026-10-23 |
| CUR-04 | **Límite residual aceptado**: la curaduría deja pasar conceptos que no son manifestaciones (hallazgos neutros, resultados de pruebas o escalas, contexto), sin enfermedades fuera de CUR-02 ni medicamentos. Medido en **13,3 %** (40/300, IC 95 % 9,5–17,2 %). Se acepta con **tope del 15 % sobre la estimación puntual** de una muestra pseudoaleatoria de 300: si en una publicación futura la estimación supera el 15 %, hay que volver a curar. Los que aparezcan se rechazan uno por uno (RN11) durante la validación clínica. | Decidido (usuario) | Aceptación del usuario, 2026-10-23, ante la consulta de la revisión de calidad (iteración 2); reconfirmada el mismo día con la cifra corregida (la primera se había basado en un 11 % subcontado) y con el tope medido sobre la estimación |
| API-15 | **Endpoint único** `GET /terminologia/sintomas?q=&limite=` ([CONTRATO_API.md](CONTRATO_API.md) v2.x): devuelve el resultado exacto o los candidatos más cercanos, para el Médico tratante a través del orquestador del core. Se retiran `/autocompletar` y `/{sctid}`; el core ya no puede consultar si un SCTID sigue ofrecible (consecuencia aceptada). **Cambios de comportamiento** respecto del código de las capas 1 y 2 (criterio técnico): (1) la cascada pasa a ser `exacta`; si no hay, `prefijo` + `lexica` combinadas; `semantica` si no hubo resultados o la mejor similitud léxica es < 0,80 (antes el prefijo solo estaba en autocompletar); (2) `estrategia` usa los valores del contrato (`exacta`, `prefijo`); el mapeo desde `directa_exacta`/`directa_prefijo` se hace en la capa del contrato; (3) `limite` fuera de 1–50 devuelve 400 (antes se recortaba en silencio a 25); (4) **propuesta, pendiente de acordar con el grupo**: retirar el orquestador y el endpoint Django cuando la Edge Function esté publicada, para no mantener dos implementaciones que diverjan. | Decidido (equipo) | Instrucción del usuario, 2026-10-28: «la api solo va a tener un endpoint (un metodo get para que le arroje al medico las palabras mas cercanas o el resultado exacto)», acordado con el equipo. No es confirmación del PO |
| API-16 | **Despliegue en Supabase como Edge Function** (Deno + TypeScript), porque Supabase no ejecuta Python. Se separan dos mitades: la **offline** (importación RF2, curaduría, subconjunto, glosario y cálculo de vectores) sigue en Django/Python y en scripts locales; la **online** (el endpoint) es la función `terminologia`. La lógica de las capas 1 y 2 se muda a funciones SQL que llaman la función y los servicios Python. Modifica la implementación de API-02 y API-12 (Django deja de servir el endpoint) y extiende API-10 (la función se conecta directo a PostgreSQL, no por PostgREST). Acceso con `X-API-Key`, **una clave por consumidor**; se despliega sin verificación de JWT de Supabase. **Licencia:** el usuario declaró (2026-10-28) que el uso es privado, en Supabase y en el marco de un proyecto de investigación de una materia de la facultad, cubierto por API-14; incluye el acceso de los grupos de la cátedra, los vectores derivados y el modelo recortado. | Decidido (equipo) | Instrucción del usuario, 2026-10-28 («la api debe estar subida a supabase»); el usuario eligió Edge Function en Deno el mismo día y declaró que la licencia no es un impedimento («es para consumo privado de supabase en el marco de un proyecto de investigación de una materia de la facu»). Límites medidos: 256 MB de memoria y 2 s de CPU por request |
| API-17 | **Códigos HTTP** para que otros grupos prueben con Swagger o Postman: 200 (también sin resultados), 400 (parámetros inválidos), 401 (API key), 404 (ruta), 405 (método), 500 (inesperado, sin detalles internos) y 503 (base caída). Cuerpo `{"detalle": ...}`. Se usa 400 y no el 422 por defecto de la validación. Si solo falla el modelo semántico, se responde 200 con las otras estrategias (criterio técnico). Swagger UI y OpenAPI sin clave. **CORS** abierto (`*`, `GET`/`OPTIONS`, encabezados `X-API-Key` y `Content-Type`), para que un frontend pueda llamar desde el navegador. Lo propuso el agente y el usuario lo confirmó el 2026-10-28 («Esta bien lo del cors»). Riesgo: una clave usada desde el navegador queda expuesta; se mitiga con una clave por grupo, rotación y llamadas desde el backend. | Decidido (equipo); CORS confirmado por el usuario; degradación: Criterio técnico | Instrucción del usuario, 2026-10-28. Corrige que el orquestador anterior tragaba cualquier error y devolvía 200 vacío |
| API-18 | **Función caliente**: un ping cada 30 s desde la base de Supabase (`pg_cron` + `pg_net`, `scripts/programar_calentamiento.py`) al endpoint único, con una búsqueda que llega a la capa semántica, para que el modelo y los vectores queden cargados y los usuarios casi no paguen el arranque en frío (4–7 s medidos). El ping fuerza la región que usan los clientes: primero `sa-east-1`, la más cercana a Argentina, y desde API-19 `us-west-2`. No se agregan rutas. La clave del ping (consumidor `calentador`) vive en Supabase Vault. Límites: un worker vive como máximo 150 s (hueco frío de hasta 30 s después de reciclarse), cada región tiene sus propios workers, y son ≈ 86 400 invocaciones al mes (el plan Free incluye 500 000). Se descartó juntar las consultas SQL. Forzar la región en los clientes se descartó al principio y se adoptó después en API-19, con datos medidos. Que el ping fuerce la región lo confirmó el usuario («Si esta bien lo del ping», 2026-10-28). Medido en Supabase: en `sa-east-1` el ping no alcanzaba, porque los requests se repartían entre workers que recargaban todo. | Decidido (usuario); detalles: Criterio técnico | Instrucción del usuario, 2026-10-28: «hace la mejora numero 3. La 1 y la 2 no», ante la medición de latencia (≈ 200 ms por viaje a la base y 4–7 s de arranque en frío) |
| API-19 | **Región de ejecución en los clientes**: cada cliente manda `x-region: us-west-2`, la región de la base y de Storage, o `?forceFunctionRegion=us-west-2` si no puede agregar encabezados. Se configura una vez en el cliente. Swagger lo trae por defecto, CORS acepta el encabezado y la función caliente calienta esa región. Sin él, la respuesta es correcta pero más lenta. **Medido en Supabase el 2026-10-28**: con `us-west-2`, ≈ 0,46–0,83 s por búsqueda en caliente y ≈ 3,4 s en frío; sin región, desde Argentina (`sa-east-1`), 5–8 s por búsqueda no exacta. Es provisional: el equipo va a evaluar migrar el proyecto a `sa-east-1`, que haría innecesario el encabezado, pero cambia la URL. | Decidido (usuario), provisional | Instrucción del usuario, 2026-10-28: «Vamos por A, si. Es prioridad la velocidad. Si agregalo a encabezados. Al menos por ahora. Después consulto con el equipo de migrar el proyecto al sv de sao paulo». Sustituye el descarte de la mejora 1 registrado en API-18 |
| API-20 | **Mínimo de similitud léxica 0,35** (antes 0,50): la capa léxica (`pg_trgm`) devuelve candidatos con similitud de al menos 0,35. Sigue el corte de 0,80: si el mejor candidato léxico no lo alcanza, corre la capa semántica. Se configura con `SNOMED_LEXICO_SIMILITUD_MIN` en Python y con `LEXICO_SIMILITUD_MIN` en la Edge Function (`orquestador.ts`), que deben coincidir. Efecto: aparecen candidatos más lejanos de la consulta, con más ruido; siguen siendo sugerencias que el Médico tratante confirma (RN02, RN03). La calibración con consultas representativas sigue pendiente. | Decidido (usuario), provisional | Instrucción del usuario, 2026-10-29: «Ahora está en 0.5, pero mejor que quede en 0.35». No es confirmación del PO |
| API-21 | **Los exactos se completan con prefijo**: si hay resultados `exacta`, se agregan después los de `prefijo` (términos que empiezan con la consulta) hasta el `limite`, sin repetir conceptos, y la búsqueda termina: no corren `lexica` ni `semantica`. Antes un exacto cortaba la cascada, y «fiebre» devolvía solo «fiebre», sin «fiebre baja» ni «fiebre continua». Modifica el punto (1) de API-15 y la regla de la especificación V5 (exacta sin otras capas). El espacio al final no cambia nada: la consulta se recorta antes de buscar. Solo en la Edge Function; el endpoint Django no se tocó (API-15, punto 4). | Decidido (usuario) | Elección del usuario, 2026-10-29, ante el reporte del equipo de que «fiebre » no traía «fiebre baja» o similares. No es confirmación del PO |
| CUR-05 | **Subconjunto de trabajo** de hasta `SNOMED_SINTOMAS_MAX` síntomas (1500 por defecto; 0 = sin límite), detallado abajo. Solo se elige entre conceptos ofrecibles por CUR-01 o CUR-02. Los que quedan afuera reciben una clasificación *rechazada* con un criterio propio, distinto de CUR-03, que se revierte registrando una aprobación nueva (RN11). El conjunto completo se exporta a `data/` (no versionado) y se regenera con `importar_rf2 --maximo 0` (RN15). | Decidido (equipo); semillas a validar | Instrucción del usuario, 2026-10-28: la cátedra permite limitar la tabla a unos 1000–1500 síntomas y el usuario delegó el criterio en el agente; conservar la tabla completa fuera del repositorio |
| SEM-01 | **Capa semántica**: modelo `intfloat/multilingual-e5-small` con prefijo `query: ` en los dos lados, vectores normalizados y similitud coseno, sin normalizar la consulta (diverge de API-06: el modelo entiende tildes). Para que entre en la Edge Function se **recorta el vocabulario** a los tokens del castellano y se usa **q8** (detalle abajo). fp16 da mejor calidad, pero no entra en Supabase. Los vectores de los síntomas se calculan con **el mismo archivo y el mismo codificador** que la consulta, y viven en la base, no en Git (API-14). El umbral queda **a calibrar** (hoy 0) con un conjunto de prueba distinto del glosario. | Provisional | Decisión del usuario, 2026-10-28 (recortar vocabulario), tras medir que E5 completo usa ≈ 285 MB. Paso a q8: criterio técnico del agente, ante la consigna del usuario «las 3 capas deben correr», porque fp16 da 546 en Supabase. La comparación de modelos y la prueba de viabilidad se hicieron en el laboratorio del usuario, fuera del repositorio. El recorte y su verificación están en `scripts/modelo/` |
| SEM-02 | **Glosario coloquial argentino** en el índice semántico: expresiones curadas («chuchos de frío», «me falta el aire») que apuntan al SCTID de un síntoma ofrecible, con `origen = coloquial`. No son sinónimos de SNOMED ni se muestran como término oficial. Para el lenguaje coloquial se descartan la capa léxica y los modelos generativos. Las 86 expresiones iniciales son una **propuesta del agente sin validación clínica** (`estado = sin_validar`) y se versionan en `apps/terminologia/glosario/coloquiales.tsv`. | Decidido (usuario); contenido a validar | Decisión del usuario, 2026-10-27: «El sistema es para usar especificamente aca (argentina) … modelo llm descartado … Perfecto que sean marcados como origen coloquial». Preguntas abiertas en PO_PREGUNTAS 11 y 12 |

## CUR-01 — Regla general de curaduría

**Base documental.** LEL v3.2 O17 *Síntoma*: «Manifestación clínica registrada para un Paciente. Se selecciona utilizando terminología provista por SNOMED»; S13.I1–I2 (SNOMED proporciona Síntomas estandarizados y sus denominaciones normalizadas). La API no sugiere patologías (D-10, P-19). CUR-01 responde, como decisión del equipo, PO_PREGUNTAS 5 (qué categorías de conceptos se incluyen).

**Base terminológica.** En SNOMED CT las manifestaciones clínicas (síntomas y signos) son *hallazgos clínicos* (404684003, etiqueta «(hallazgo)»); las enfermedades son el subtipo *trastorno* (64572001, etiqueta «(trastorno)»); medicamentos, sustancias y organismos son otras jerarquías.

**Regla.** Un concepto se ofrece como síntoma si:

1. está activo en la publicación;
2. desciende por «es un» **inferido** (`characteristicTypeId` 900000000000011006) y activo de **404684003 |hallazgo clínico|**;
3. no desciende de **64572001 |enfermedad (trastorno)|** ni de ninguna subjerarquía excluida (`SUBJERARQUIAS_EXCLUIDAS`), con polijerarquía estricta (basta un camino excluido), y no es una exclusión puntual (`EXCLUSIONES_PUNTUALES`, sin sus descendientes): 105721009 |problema y/o enfermedad general|, cuyos descendientes sí son síntomas (aura, sensación de pesadez), y 871840004 |episodio de depresión|, episodio de un trastorno del ánimo (se conservan los síntomas depresivos);
4. no tiene relaciones de atributo inferidas activas hacia **trastornos** (p. ej. «cefalea debida a neoplasia»), **sustancias, productos o medicamentos** (105590001, 373873005, 410942007) ni **organismos** (410607006);
5. su FSN preferido en el refset 450828004 termina en «(hallazgo)» y cumple tres reglas textuales. Se aplican a **todos los candidatos de CUR-01**; la lista cerrada CUR-02 es la excepción decidida (incluye, por ejemplo, «enfermedad pulmonar intersticial» y «síndrome del túnel carpiano»):
   - `TEXTO_EXCLUIDO`: el FSN no nombra una **enfermedad** ni un **trastorno** (término castellano de SNOMED para *disorder*), una infección («no infecciosa» no cuenta), un **organismo** (virus, bacteria, gusano, parásito, helminto, larva, piojo, ácaro), una intoxicación, un fármaco, una medicación, un analgésico o anestésico, una vacuna, un antibiótico, una sustancia (alcohol, tabaco, vitaminas, ingesta), un cáncer, una neoplasia, un tumor, una **lesión ocupante**, una **diverticulosis**, un síndrome, un embarazo, una prueba, un puntaje, un «rango de referencia» ni una escala de anestesia (**ASA**, **Cormack-Lehane**);
   - `NO_MANIFESTACION`: el FSN no describe un **hallazgo normal o neutro** («normal», «presente», «estable», «intacto», «simétrico», «permeable»), una **capacidad conservada** («capaz de…»), el **cumplimiento** de una indicación o criterio («cumple…»), la **lateralidad**, **cómo se halló** a la persona («hallado…») ni un **estado de muerte** («muerto», «muerte súbita», «muerte del tronco encefálico»). Un síntoma es una anormalidad: se conservan las incapacidades («incapaz de…», «dificultad para…»), la asimetría, lo «no permeable» (la negación exige la palabra «no»: «ano permeable» se excluye) y los temores o pensamientos sobre la muerte. También se conservan los signos patológicos de presencia de `SIGNOS_PRESENTES_CONSERVADOS`: nistagmo presente y los reflejos primitivos de Moro, succión y prensión palmar y plantar, normales en el lactante pero patológicos después;
   - `AGRUPADOR`: el FSN no es un agrupador de navegación («hallazgo relacionado con…», «… - hallazgo», «síntoma: …»).

   «Palpable» y «visible» no tienen regla porque mezclan signos relevantes (p. ej. «bazo palpable», «borde hepático palpable», signos de Gaucher y ASMD) con hallazgos neutros; esos neutros quedan dentro del límite CUR-04.

**Subjerarquías excluidas** (lista completa con motivo en `curaduria.py`):
- *Contexto, gestión y atención*: procedimientos, estados administrativos, contexto social, equipamiento, dispositivos, nivel de riesgo, manejo de la salud, conocimientos sobre la salud, adherencia, dieta, embarazo/parto/puerperio, hallazgo fetal, heridas CDC, piercing, restos humanos, donación, porcentaje de discapacidad, estomas, puntaje de Apgar, resultado de incidente adverso, clase de víctima (maltrato) y proceso de muerte.
- *Resultados de pruebas*: hallazgo mediante un método, aquinesia cardíaca (ecocardiografía) y susceptibilidad a las caries.
- *Enfermedades*: tumor - hallazgo, condición de la enfermedad, convalecencia, afección, portador de un trastorno, clasificaciones GOLD, enfermedad difusa de la arteria coronaria, muerte súbita del lactante y lesión tumoral cerebral.
- *Medicamentos y sustancias*: alergias e intolerancias, hipersensibilidad, tratamiento farmacológico, acción de fármacos, respuesta a fármacos y terapias, interacciones, actividad enzimática por fármacos, inmunización, agente anestésico, tabaco, alcohol, abuso de sustancias, adicción y obtención de medicamentos.

Las reglas textuales se aplican en las dos direcciones: también quedan afuera los temores, obsesiones y conductas que nombran una enfermedad o un trastorno (cancerofobia, miedo al VIH, aceptación de la enfermedad), los síndromes con nombre propio (Capgras, Fregoli, Diógenes, Bi, del psoas), la cinetosis («enfermedad del mar») y los hallazgos llamados «trastorno …» aunque SNOMED los etiquete «(hallazgo)» (55 en esta release, p. ej. «trastorno de la función articular»).

**Se conservan deliberadamente** las **tumoraciones y masas** («tumoración mamaria», «masa de rodilla»): son signos palpables (300848003 |tumoración de estructura corporal|), no neoplasias; la regla textual excluye «tumor», pero no «tumoración».

## CUR-02 — Lista cerrada de manifestaciones lisosomales

Ante la tensión entre «sin enfermedades» y O17, la revisión de calidad comprobó en la release que SNOMED tipifica como «(trastorno)» casi todas las manifestaciones clásicas de las cinco patologías. El usuario eligió (2026-10-23) una lista cerrada, que vive en `curaduria.MANIFESTACIONES_LISOSOMALES` con la patología asociada a cada SCTID:

| Patologías | Manifestaciones (SCTID) |
|---|---|
| Gaucher, ASMD | esplenomegalia 16294009, hepatomegalia 80515008, hepatoesplenomegalia 36760000, trombocitopenia 302215000, anemia 271737000, pancitopenia 127034005, osteopenia 312894000 |
| Gaucher | necrosis avascular ósea 397758007, fractura patológica 268029009 |
| ASMD | enfermedad pulmonar intersticial 233703007, hiperlipidemia 55822004 |
| Fabry | opacidad corneal 64634000, hipohidrosis 45004005, anhidrosis 39659002, angioqueratoma cutáneo 254788004, proteinuria 29738008, arritmia cardíaca 698247007 |
| Fabry, Pompe | miocardiopatía 85898001, miocardiopatía hipertrófica 233873004, hipertrofia ventricular izquierda 55827005 |
| Pompe | cardiomegalia 8186001, hipotonía neonatal 205294008, insuficiencia respiratoria 409623005 |
| Pompe, MPS I | agrandamiento de la lengua (macroglosia) 25273001, apnea del sueño 73430006, retraso en el desarrollo de la motricidad gruesa 430099007 |
| MPS I | retraso del desarrollo físico 442168001, retraso del desarrollo cognitivo 425805004, disostosis múltiple 254069004, hernia umbilical 396347007, hernia inguinal 396232000, hidrocefalia 230745008, valvulopatía 368009, síndrome del túnel carpiano 57406009 |

La tabla agrupa por patología principal; la asignación completa (por ejemplo, hepatomegalia también en MPS I y Pompe, y opacidad corneal también en MPS I) está en el código.

- Proteinuria es «(hallazgo)», pero CUR-01 la excluye porque también desciende de «hallazgo relacionado con un procedimiento» (polijerarquía estricta).
- Se eligieron los conceptos genéricos vigentes y se descartaron las variantes epónimas o de otra etiología (angioqueratoma de Fordyce o de Mibelli, valvulopatías reumáticas). Dos SCTID inicialmente elegidos (70786006 trombocitopenia y 52106009 macroglosia) no tienen término preferido activo en el refset: el importador los rechazó y se reemplazaron por 302215000 y 25273001.
- Si un SCTID de la lista no está activo, no desciende de 404684003 o no tiene FSN preferido en el refset, la importación se aborta.
- La lista y la asignación a patologías son conocimiento clínico general aplicado por el agente; deben validarse con el Gerente médico, que define síntomas cardinales y secundarios por patología (LEL O18.I1, O19.I1).

## CUR-05 — Subconjunto de trabajo

**Por qué.** La cátedra permitió (2026-10-28) trabajar con unos 1000–1500 síntomas para que el procesamiento sea liviano. La API no sale a producción todavía; el conjunto completo se puede volver a cargar.

**Regla** (`apps/terminologia/subconjunto.py`). Se elige solo entre los síntomas que ya ofrecen CUR-01 o CUR-02; nunca agrega un concepto que la curaduría excluye (RN14). SNOMED no trae frecuencia de uso, así que se combinan tres fuentes, en orden:

1. **Siempre incluidos:** la lista cerrada CUR-02 y los SCTID de destino del glosario coloquial (SEM-02).
2. **Semillas:** una lista cerrada de síntomas generales de consulta (`SEMILLAS`, 64 conceptos: fiebre, cefalea, tos, disnea, náuseas, diarrea, dolor abdominal, mareo, fatiga, debilidad muscular, palpitaciones, convulsión, parestesia, entre otros). Cuando el concepto habitual no es ofrecible porque SNOMED lo tipifica como trastorno, se usó el ofrecible más cercano: «vómito» → 249497008 «síntoma de vómito». La hipotonía entra por CUR-02 («hipotonía neonatal»). Es una **lista del agente, a validar por el Gerente médico**, con el mismo tratamiento que CUR-02.
3. **Relleno por familias** hasta el máximo: los descendientes ofrecibles de los obligatorios (los tipos de dolor, de tos, de convulsión…), ordenados por cantidad de descendientes ofrecibles propios por «es un» inferido (de mayor a menor). Desempatan la menor profundidad, el término preferido más corto y el SCTID, así que la selección es determinista. Si las familias no alcanzan, se completa con el resto de CUR-01 en el mismo orden. La especificidad que se pierde la recuperan las capas léxica y semántica.

Si una semilla o un destino del glosario no es ofrecible, **la importación se aborta** con la lista de SCTID, como con CUR-02.

**Clasificaciones (RN11).** En una base nueva, los conceptos que quedan afuera no se cargan. En una base que ya los tenía, reciben una clasificación *rechazada* con el criterio «CUR-05: fuera del subconjunto de trabajo», distinto del de CUR-03 («deja de cumplir CUR-01»). Al ampliar el máximo se registra una **nueva** clasificación aprobada; las anteriores no se modifican.

**Conjunto completo fuera del repositorio.** La importación escribe `data/sintomas_completos_<release>.tsv` (todos los de CUR-01 y CUR-02, con su criterio) y `data/subconjunto_<release>.tsv`. `data/` no se versiona. `importar_rf2 --maximo 0` vuelve a cargar los 15 777.

**Control de calidad** (release 20260820, máximo 1500, 2026-10-28). Mismo procedimiento que CUR-04: muestra pseudoaleatoria de 300 (semilla 20261028), clasificada a mano, con tope del 15 % sobre la estimación puntual.
- **Primera versión de la regla**, relleno por generalidad sobre todo CUR-01: ≈ **50 de 300 (16,7 %)** no eran manifestaciones, y **superaba el tope**. Eran agrupadores («signo», «problema», «síntomas visuales»), capacidades conservadas («se comunica», «se moviliza») y contexto («edad avanzada», «visión a distancia 6/6»).
- **Regla vigente**, relleno por familias: ≈ **9 de 300 (3 %)**. Son patrones temporales del dolor («comienzo gradual del dolor»), «temblor fisiológico», «marcha con prótesis» y el agrupador «dolor clasificado según la calidad de la sensación».
- El subconjunto queda sesgado hacia el dolor por localización, que es la familia más grande.
- **Observación sobre CUR-01, no sobre CUR-05:** la muestra incluye «fiebre palúdica» y «dolor óseo maligno», porque la regla textual no reconoce «palúdica» ni «maligno». Queda para la validación clínica.

Resultado: 1500 síntomas y 4322 descripciones (con FSN), frente a 15 777 síntomas.

## SEM-01 — Capa semántica en la Edge Function

**El problema del tamaño.** E5 small multilingüe cuantizado (q8, 118 MB) necesita ≈ 285 MB en la Edge Function (heap 169 MB + memoria externa 116 MB), y el límite es 256 MB: el worker se corta. Unos 96 M de sus ~118 M de parámetros son la tabla de embeddings de 250 002 tokens de ~100 idiomas.

**Solución: recortar el vocabulario.** Se conservan solo los tokens que usa un corpus castellano (descripciones de los 15 777 síntomas, glosario y las 50 000 palabras más frecuentes del castellano), más los especiales y todas las piezas de un carácter, para que casi nada caiga en `<unk>`. Quitar filas de la tabla no cambia el resto de la red. El tokenizer es Unigram: si se conservan las piezas de la segmentación original de un texto, esa segmentación sigue siendo la mejor. Por lo tanto, los textos del corpus se tokenizan igual y su vector es el mismo.

**Medición (2026-10-28, edge-runtime v1.77.6 con los límites de Supabase):**

| Variante | Archivo | Memoria del worker | Codificar una consulta | Coseno contra E5 completo |
|---|---|---|---|---|
| E5 completo q8 | 118 MB | ≈ 285 MB: **no entra** | 4–8 ms | ≈ 0,99 |
| Recortado fp32 | 139 MB | no probado (mayor que el anterior) | — | 1,0000 |
| **Recortado q8 por tensor (elegido)** / por canal | 35 MB | ≈ 70 MB | 5–12 ms | mínimo 0,98 / 0,99; el primer resultado cambia en 5 de 15 consultas con las dos variantes |
| Recortado fp16 | 69 MB | ≈ 105 MB | 16–30 ms | 1,0000; mismo top 3 en 15 de 15 consultas |

0 de 20 311 descripciones cambian de tokens con el recorte. La pérdida de calidad viene de la cuantización a 8 bits, no del recorte.

**En Supabase fp16 no entra; se usa q8 (2026-10-28).** Lo midió una función de diagnóstico temporal que cargaba el modelo por etapas en el proyecto real:

| Variante | Descarga | Sesión ONNX | Codificar |
|---|---|---|---|
| fp16 (69 MB, en partes) | 546 `WORKER_RESOURCE_LIMIT` | 546 | 546 |
| q8 (35 MB) | 3,1 s | 1,0–1,4 s, heap 32 MB + externa 73 MB | 14 ms |

En el edge-runtime local fp16 entraba, así que Supabase aplica límites más estrictos de lo que reproduce la imagen local.

**Costo de q8:** en la comparación de 15 consultas, el primer resultado coincide con E5 completo en 10 de 15, contra 15 de 15 con fp16. En la prueba de punta a punta los casos coloquiales dieron casi igual: «chuchos de frío» → escalofríos 0,968, «panza» → dolor abdominal 0,956, «temperatura» → fiebre 0,967. **Mejora futura:** volver a fp16 si cambia el plan o el entorno.

**Alojamiento del modelo:** bucket público `modelos` de Storage.
- La carpeta `e5-small-es-q8-v1/` tiene el modelo en uso, en un solo archivo de 35 MB.
- La carpeta `e5-small-es-fp16-v1/` está partida en bytes con un manifiesto, porque en el plan Free Storage acepta archivos de hasta 50 MB.
- Los datos externos de ONNX no sirvieron para partir el modelo: el ORT nativo busca el segundo fragmento en disco.
- Los vectores de fp16 siguen en `texto_indexado` como alternativa, con su propio nombre de modelo.

**Reproducibilidad (criterio técnico, 2026-10-28).** El recorte se trajo al repositorio, en `scripts/modelo/`, junto con el comando `exportar_corpus`:
- **Insumos fijos:**
  - el corpus se lee de la release con la curaduría CUR-01 y CUR-02, sin la base y sin el subconjunto: son las mismas 20 311 descripciones que usó el laboratorio;
  - el modelo base va en la revisión `614241f`;
  - la lista de FrequencyWords se verifica por SHA-256;
  - las bibliotecas tienen las versiones de `requirements.txt`.
- **Resultado:** regenerado desde cero, los 12 archivos de Storage salen **idénticos byte a byte**. `scripts/modelo/huellas.json` guarda sus SHA-256, y `verificar_storage.py` compara contra esas huellas lo publicado y lo generado.
- **Verificado en Supabase el 2026-10-28:**
  - Storage coincide con las huellas;
  - los vectores q8 de `texto_indexado` son exactamente los que calcula `indexar_vectores` con ese modelo (diferencia 0);
  - la función desplegada es el código del repositorio.

**Detalles de implementación:**
- transformers.js se usa en su build web (la de Node importa `sharp`, nativo, no soportado).
- Usa el ONNX Runtime nativo del edge-runtime con `device: "auto"`.
- El modelo se aloja en Supabase Storage, no en Git ni en el bundle (límite de 20 MB), y se descarga en el arranque en frío de cada worker (7–14 s medidos en local).

**Regla de oro:** los vectores de los síntomas se calculan con el mismo archivo ONNX recortado que usa la consulta (q8, `e5-small-es-q8-v1`). Los vectores de sentence-transformers en fp32 son parecidos, pero no iguales.

**Dónde se calcula cada vector (criterio técnico, 2026-10-28):**
- Los de los síntomas se calculan offline con `manage.py indexar_vectores` (ONNX Runtime + tokenizers en Python, grupo opcional `semantica`), no con un script Deno como decía el plan. Es el mismo archivo y el mismo tokenizer.
- Medido con «query: me falta el aire» en fp16: Python da `[0,0472; 0,0352; −0,0079; −0,0952]` y la Edge Function `[0,0472; 0,0353; −0,008; −0,0952]`, una diferencia de redondeo. En q8, la Edge Function de Supabase da `[0,0533; 0,0335; 0,0008; −0,0831]`, igual que el edge-runtime local.

**Despliegue de la capa** (migración 0003):
- Vectores en la tabla `texto_indexado` (float32 en `bytea`, para que la función no parsee texto con el límite de 2 s de CPU): 2217 vectores, 2131 descripciones y 86 expresiones coloquiales de los 1500 síntomas.
- La función los lee con `vectores_semanticos()` y en cada request vuelve a filtrar los candidatos contra `sintomas_disponibles()` (RN01).
- La migración 0003 también crea la extensión `pg_trgm` y su índice GIN. La capa léxica los usaba sin que ninguna migración los creara.

## Resultado y verificación (release 20260820, 2026-10-23)

129 073 hallazgos clínicos activos → **15 743** por CUR-01 + **34** por CUR-02 = **15 777 síntomas** (detalle por motivo en [IMPORTACION.md](IMPORTACION.md)).

**Verificación independiente** (script de control que recorre la release completa y la base, sin usar `curaduria.py`):
- 0 síntomas de CUR-01 son trastornos; 0 trastornos fuera de la lista CUR-02 (33 trastornos + proteinuria);
- 0 en sustancia, producto o medicamento, procedimiento, estructura corporal, entidad observable, situación, evento, objeto físico, organismo o espécimen;
- 0 fuera de 404684003;
- 0 con atributos (inferidos o no) hacia medicamentos u organismos; 0 de CUR-01 hacia trastornos;
- etiquetas FSN: 15 744 «(hallazgo)» y 33 «(trastorno)»;
- el residuo de palabras sospechosas (47, misma expresión en el control y en la evidencia, que replica las reglas sin importar `curaduria.py`) contiene solo asimetrías, «no permeable», temores y pensamientos sobre la muerte, los 5 signos conservados, «leucorrea no infecciosa» y 3 conceptos de CUR-02; ese control detectó y permitió corregir el falso negativo «ano permeable»;
- solo relaciones «es un»; auxiliares sin clasificación.

**Muestra pseudoaleatoria de 300 síntomas ofrecidos**, clasificada a mano:
- **0** enfermedades fuera de CUR-02 y **0** medicamentos. La muestra de la iteración anterior incluía, mal clasificadas, «diverticulosis del duodeno» y «episodio de depresión»; ahora las excluyen la regla «diverticulosis» y la exclusión puntual 871840004.
- ≈ 220 signos y síntomas.
- ≈ 40 limitaciones funcionales o conductas, que se conservan como manifestaciones en sentido amplio.
- **40 (13,3 %, IC 95 % 9,5–17,2 %) no son manifestaciones**, con criterio uniforme: 20 hallazgos neutros o capacidades y actividades conservadas («lengua húmeda», «mantiene la conversación», «come en restaurantes»), 11 resultados de pruebas, mediciones, escalas o anatomía patológica («clase II de Mallampati», «peso del niño menor al percentilo tres», «infiltración eosinofílica de vesícula biliar») y 9 de contexto («posición de Trendelenburg»).

Este residuo está **aceptado por el usuario con tope del 15 % sobre la estimación puntual (CUR-04, 2026-10-23)**. Ninguno de estos conceptos referencia enfermedades ni medicamentos, y cada uno puede retirarse registrando una clasificación *rechazada* (RN11).

## Pendientes

- **Validación clínica individual** de los síntomas de CUR-01, de la lista CUR-02 y de los `SIGNOS_PRESENTES_CONSERVADOS` (los reflejos primitivos son normales en el lactante, población de Pompe infantil), y su responsable (PO_PREGUNTAS 10; LEL O17.I2–I3 asigna al Gerente médico la definición de síntomas cardinales y secundarios por patología). Mecanismo de rechazo puntual: paso 3 del plan.
- **Reemplazo de publicación sin versionado** (V5 §7). El upsert cubre altas y cambios, pero no las bajas de componentes que desaparezcan de la release.
- **Permisos en Supabase:** el proyecto es de la organización de otro integrante. Para crear o borrar secretos de la función hace falta rol Owner o Administrator; Developer puede desplegar, pero no cargar secretos.
- **Migrar el proyecto a `sa-east-1`** (API-19): lo va a consultar el usuario con el equipo. Si se migra, cambia la URL: actualizarla en `docs/swagger.html`, `docs/CONTRATO_API.md`, `README.md`, el calentamiento (`scripts/programar_calentamiento.py`), `scripts/modelo/verificar_storage.py` y `SNOMED_MODELOS_URL`.
- **Volver a fp16** (SEM-01) si cambia el plan o el entorno de Supabase.
- **Endpoint Django** (API-15 punto 4): decidir con el grupo si se retira o se mantiene alineado al contrato. Hoy funciona en local, con su capa 3 implementada, pero difiere del contrato en la cascada, el límite, los errores y la normalización de la consulta semántica.
- **Vectores del índice calculados en lotes** (SEM-01, detectado el 2026-10-28). q8 cuantiza las activaciones de forma dinámica, con una escala calculada sobre todo el lote. Por eso el vector de un texto depende de con qué otros textos se codifica. `indexar_vectores` codifica en lotes de 64, y la Edge Function codifica la consulta sola: el mismo texto da coseno ≈ 0,997 (mínimo 0,9957) en vez de 1. A decidir: reindexar de a un texto, como la consulta, para cumplir del todo la regla de oro. Si se reindexa, la calibración del umbral (pendiente siguiente) va después.
- **Calibración de la capa léxica** (API-20): el mínimo de 0,35 y el corte de 0,80 son valores iniciales, sin una batería de consultas que los respalde.
- **Calibración de la capa semántica** (SEM-01): conjunto de prueba distinto del glosario, recall@10 y MRR, umbral. spaCy queda solo para normalización lingüística.
- **Validación clínica** del glosario coloquial (SEM-02) y de las semillas de CUR-05.

## Antecedentes (lista de propuestas sin fecha)

- Propuesto: monolito modular Django + Django Ninja + PostgreSQL. → Se mantiene (API-02).
- Propuesto: búsqueda escalonada exacta → léxica → semántica opcional. → Se mantiene; implementada en el endpoint único (API-15).
- Propuesto: RF2 Snapshot Argentina Edition como fuente inicial; no versionar archivos licenciados. → Se mantiene.

Todas las decisiones están sujetas a revisión del equipo y del Product Owner.
