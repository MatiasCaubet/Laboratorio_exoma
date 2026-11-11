> Documento rescatado de la API SNOMED original. Código completo en tag git archivo-api-snomed. API desplegada en Supabase.

# Microservicio SNOMED CT — Especificación de la capa de aplicación

**Proyecto:** API de terminología de síntomas SNOMED CT (Edición Argentina)  
**Estado:** especificación de diseño para implementación (no código ejecutable)  
**Tecnologías previstas:** Python · Django · Django Ninja · PostgreSQL (Supabase en el entorno remoto) · `pg_trgm` · `pgvector` (fase posterior)  
**Modelo de persistencia:** V5, publicación única, sin selección ni historial de versiones.

## 1. Objetivo y alcance

El microservicio recibe el texto que escribe un médico al buscar un **síntoma** y propone conceptos estandarizados de SNOMED CT, con el SCTID y el término preferido del refset de idioma configurado. **La API no diagnostica, no asigna síntomas automáticamente ni modifica registros clínicos**: el médico elige explícitamente un candidato.

Esta especificación describe **la capa de aplicación**: un **orquestador** que ejecuta tres estrategias de búsqueda de forma escalonada y detiene el procesamiento cuando ya dispone de resultados suficientemente útiles.

| Componente | Responsabilidad | Tecnología orientativa |
|---|---|---|
| Orquestador | Validar la solicitud; ejecutar capas; decidir cortes y fallback; unificar resultados | Servicio Python |
| Capa 1 — Directa | Coincidencias normalizadas exactas y, para autocompletado, por prefijo | Django ORM / PostgreSQL |
| Capa 2 — Léxica | Errores de tipeo y variantes de escritura mediante trigramas | PostgreSQL `pg_trgm` |
| Capa 3 — Semántica | Frases distintas pero potencialmente relacionadas por significado | Embeddings + `pgvector` |
| Elegibilidad | Garantizar que **todos** los resultados son síntomas activos, aprobados y publicables | Consultas sobre modelo V5 |
| Presentación de candidatos | Nombre preferido, SCTID, coincidencia que disparó el resultado y métricas | Serialización en Django Ninja |

**Separación de responsabilidades:** identificar qué conceptos *son* síntomas es una tarea de **curaduría clínica e importación**, no de las tres capas de búsqueda. Las capas solo pueden proponer conceptos ya habilitados.

## 2. Decisiones de arquitectura acordadas

1. **Ejecución escalonada con corte temprano:** no ejecutar una capa más costosa si una anterior resuelve la consulta según sus criterios.
2. **Capa 1:** ante coincidencias exactas, mostrar **todos los conceptos elegibles encontrados** (sin elegir uno automáticamente). En autocompletado se admiten coincidencias por prefijo, con paginación o límite de resultados.
3. **Capa 2:** mostrar candidatos de similitud de trigramas **≥ 0,35**, ordenados de mayor a menor. Si la mejor similitud alcanza **0,80**, detener la búsqueda aquí. Ambos valores son **parámetros iniciales de configuración, sujetos a pruebas y calibración**. El mínimo era 0,50 y bajó a **0,35** el 2026-10-29 (API-20 de `DECISIONES_API_SNOMED.md`).
4. **Capa 3:** ejecutar solamente si la Capa 2 no alcanza el umbral de corte. Devolver candidatos semánticos ordenados, sin presentarlos como equivalencias clínicas verificadas.
5. **Sin asignación automática:** un resultado de similitud alta puede ser un candidato prioritario, pero la selección final pertenece siempre al médico.
6. **Un resultado por concepto (SCTID):** agrupar las descripciones que remiten al mismo concepto; conservar la descripción que produjo la mejor coincidencia y mostrar como título el término preferido del refset elegido.
7. **V5 sin versionado:** no recibir `version` en la API; las búsquedas se hacen sobre la **única publicación** cargada actualmente. La política de actualización de esa publicación se resuelve en el importador.
8. **No equiparar puntajes:** `similarity()` de trigramas y similitud de embeddings **no son probabilidades**, y sus números no son directamente comparables.

> **Aclaración:** el valor `0,35` es el **mínimo para conservar o mostrar candidatos léxicos**. El valor `0,80` es el **criterio para no ejecutar embeddings**. Son reglas distintas.

## 3. Flujo principal

```mermaid
flowchart TD
    A([El médico escribe un síntoma]) --> B[Frontend espera debounce y consulta API]
    B --> C[Orquestador: valida, normaliza y carga configuración]
    C --> E[Restringir búsqueda a conceptos elegibles]
    E --> D1[Capa 1: coincidencia exacta]
    D1 --> X{¿Hay candidatos exactos?}
    X -->|Sí| R1[Agrupar por SCTID, completar con prefijo y ordenar; no ejecutar capas 2 y 3]
    X -->|No| P[Capa 1: prefijo para autocompletado]
    P --> PX{¿Hay sugerencias directas utilizables?}
    PX -->|Sí| R1
    PX -->|No| D2[Capa 2: trigramas pg_trgm]
    D2 --> Q{¿Mejor similitud ≥ 0,80?}
    Q -->|Sí| R2[Mostrar todos los candidatos léxicos ≥ 0,35]
    Q -->|No| D3[Capa 3: embeddings pgvector]
    D3 --> R3[Combinar candidatos válidos de capas 2 y 3; ordenar sin mezclar escalas]
    R1 --> F[Normalizar respuesta: término preferido, SCTID y evidencia]
    R2 --> F
    R3 --> F
    F --> G([El médico selecciona explícitamente un concepto])
```

**Regla transversal:** si no hay candidatos elegibles, devolver una lista vacía. Nunca completar con conceptos inactivos, rechazados o no clasificados. Una falla de infraestructura debe distinguirse de una consulta sin coincidencias.

## 4. Elegibilidad: filtro común obligatorio

Antes de entregar cualquier resultado, todas las capas deben trabajar con el mismo universo:

- `concepto.activo = true`.
- La **clasificación vigente**, entendida en V5 como la **última clasificación validada** de ese concepto, debe ser `aprobado`. Una clasificación nueva `pendiente` no reemplaza a la validada previa.
- `descripcion.activa = true`.
- La descripción debe pertenecer al refset de idioma configurado mediante un **miembro activo** cuyo `aceptabilidad` sea `preferida` o `aceptable`.
- El concepto debe disponer, en ese refset, de **una descripción activa preferida** para mostrar como nombre. Si no la tiene, **no se ofrece** (regla V5).
- Las coincidencias de varias descripciones del mismo concepto se consolidan en una sola respuesta por SCTID.

El filtro debe incorporarse **dentro de las consultas de recuperación** (o en un conjunto de candidatos elegibles previamente construido), no recién después de pedir un `top_k` global: de lo contrario, los conceptos excluidos podrían desplazar candidatos válidos.

**Relaciones del esquema utilizadas:** `descripcion.id_concepto → concepto.id`, `miembro_de_refset_de_idioma.id_descripcion → descripcion.id`, y `clasificacion_de_sintoma.id_concepto → concepto.id`. La tabla `relacion_entre_conceptos` puede ser útil para la curaduría, pero **no es obligatoria** para una búsqueda textual cotidiana.

## 5. Orquestador — responsabilidades y reglas

### Entrada

Recibe `texto`, `limite` y, si se expone paginación, su cursor o desplazamiento. Obtiene de la configuración interna el refset de idioma y los umbrales. La versión de SNOMED **no** es un parámetro de V5.

### Secuencia

1. **Validación:** texto no vacío, longitud razonable, límite permitido. Una consulta demasiado corta puede devolverse sin buscar; no debe disparar un modelo semántico con cada pulsación.
2. **Normalización:** recortar espacios, unificar separadores, pasar a minúsculas, quitar tildes pero **conservar `ñ`**. Reutilizar una implementación compatible con `termino_normalizado` de PostgreSQL.
3. **Capa 1 exacta:** si devuelve al menos un concepto elegible, completar con los de prefijo, **cortar** y devolver el listado completo mediante paginación. Hasta el 2026-10-29 se cortaba sin prefijo (API-21 de `DECISIONES_API_SNOMED.md`).
4. **Capa 1 prefijo (autocompletado):** si hay suficientes caracteres y existe un listado de sugerencias directas, **cortar** y devolverlo; si no, continuar.
5. **Capa 2 trigramas:** recuperar todas las coincidencias relevantes **≥ 0,35**, con una ventana de resultados acotada; ordenar por similitud descendente.
6. **Decisión:** si el mejor candidato léxico tiene similitud **≥ 0,80**, **cortar** y devolver los candidatos léxicos elegibles **≥ 0,35**. Si no, conservarlos como candidatos parciales y llamar a Capa 3.
7. **Capa 3 semántica:** recuperar candidatos vectoriales elegibles, aplicar el umbral semántico que se defina experimentalmente y combinar con los candidatos léxicos parciales.
8. **Respuesta:** deduplicar por SCTID, obtener término preferido, ordenar, limitar/paginar y adjuntar información de origen de la coincidencia.

### Pseudocódigo orientativo

```python
def buscar_sintomas(texto: str, limite: int = 10, modo: str = "autocompletar"):
    consulta = normalizar(texto)
    validar_entrada(consulta, limite)

    config = obtener_configuracion()  # refset, umbrales y limites
    # Todas las capas consultan solamente descripciones/conceptos elegibles.

    exactos = capa1.buscar_exactos(consulta, config.refset)
    if exactos:
        return responder(exactos, etapa="directa_exacta", limite=limite)

    if modo == "autocompletar" and longitud_suficiente_para_prefijo(consulta):
        prefijos = capa1.buscar_prefijos(consulta, config.refset)
        if prefijos:
            return responder(prefijos, etapa="directa_prefijo", limite=limite)

    lexicos = capa2.buscar_trigramas(
        consulta,
        refset=config.refset,
        minimo=config.minimo_lexico,  # inicial: 0.50; desde el 2026-10-29, 0.35 (API-20)
    )

    mejor = max((x.similitud for x in lexicos), default=None)
    if mejor is not None and mejor >= config.corte_lexico:  # inicial: 0.80
        return responder(lexicos, etapa="lexica", limite=limite)

    semanticos = capa3.buscar_embeddings(consulta, config.refset)
    combinados = fusionar_por_concepto_y_rango(lexicos, semanticos)
    return responder(combinados, etapa="semantica_con_respaldo_lexico", limite=limite)
```

**El pseudocódigo describe comportamiento**, no nombres obligatorios de clases o métodos. Los repositorios, límites de extracción e índices pueden variar al implementarlo.

## 6. Capa 1 — Coincidencia directa

**Propósito:** autocompletado rápido y recuperación de términos escritos de forma correcta o parcialmente escritos.

**Fase 1A — exacta**

- Comparación: `descripcion.termino_normalizado == consulta_normalizada`.
- Una descripción exacta puede corresponder a más de un SCTID; devolver **todos los conceptos elegibles**, agrupados, ordenados con un criterio estable.
- Si existe algún resultado exacto, completarlo con los de prefijo (Fase 1B) y **no ejecutar Capa 2 ni Capa 3** (API-21, 2026-10-29).
- Coincidencia exacta **no equivale a identidad clínica** ni permite autoselección.

**Fase 1B — prefijo**

- Para autocompletado, buscar descripciones cuyo término normalizado empieza por el texto: equivalente a `LIKE 'fieb%'`, de forma indexable.
- Establecer un mínimo de caracteres (propuesta inicial: **3**) para evitar listas inmensas con una sola letra. Este mínimo es configurable.
- Devolver sugerencias relevantes con límite y paginación, sin disparar capas costosas si hay resultados de prefijo.
- Si hay una coincidencia exacta, **priorizar 1A y no mezclarla** indiscriminadamente con todas las coincidencias de prefijo.

**Orden de presentación sugerido:** coincidencia en término preferido primero, luego en sinónimo aceptable; después término preferido alfabético y SCTID para desempatar. Esto no es un puntaje de similitud clínica.

## 7. Capa 2 — Similitud léxica con `pg_trgm`

**Propósito:** encontrar variantes cercanas en caracteres (errores de escritura, sustituciones, omisiones o pequeñas diferencias).

**Mecanismo:** extensión PostgreSQL `pg_trgm`, con índice GIN sobre `descripcion.termino_normalizado` y consultas que calculen la similitud. No requiere spaCy ni un modelo de lenguaje.

**Reglas iniciales:**

| Parámetro | Valor inicial | Significado |
|---|---:|---|
| `MIN_SIMILITUD_LEXICA` | `0.35` (era `0.50` hasta el 2026-10-29, API-20) | Umbral inferior para **conservar/mostrar** candidatos léxicos |
| `CORTE_CAPA_LEXICA` | `0.80` | Si **el mejor candidato** alcanza este valor, no se ejecuta Capa 3 |
| `LIMITE_CANDIDATOS_LEXICOS` | Configurable | Evita recuperar demasiadas filas en cada pulsación; independiente del límite mostrado |

**Ejemplo ilustrativo** (puntajes hipotéticos, no datos de SNOMED):

| Candidato | Similitud trigramas | Se conserva |
|---|---:|---|
| A | 0,90 | Sí |
| B | 0,80 | Sí |
| C | 0,70 | Sí |
| D | 0,60 | Sí |
| E | 0,50 | Sí |
| F | 0,42 | Sí |
| G | 0,30 | No |

Como el mejor es `0,90`, **la búsqueda termina en la Capa 2** y se devuelven A–F en orden descendente (si todos son elegibles). Si el mejor hubiera sido `0,76`, se llamarían los embeddings, preservando esos candidatos como respaldo.

> Los valores de `pg_trgm` describen *similitud entre cadenas*, **no** una probabilidad de que el candidato sea clínicamente correcto. Los umbrales deben calibrarse con consultas reales y errores de escritura del dominio.

## 8. Capa 3 — Búsqueda semántica con embeddings

**Propósito:** proponer síntomas cuyos textos se expresan con vocabulario distinto, por ejemplo paráfrasis o expresiones clínicas alternativas que una comparación de caracteres no detecta bien.

**Implementación prevista (fase posterior):**

1. Seleccionar y evaluar un modelo de embeddings adecuado al español y a terminología clínica. **No suponer que spaCy, por sí solo, proporciona embeddings clínicos suficientes**; puede utilizarse como apoyo de normalización si aporta valor.
2. En un proceso **offline**, generar embeddings de las descripciones elegibles de la publicación cargada; almacenarlos e indexarlos en PostgreSQL mediante `pgvector`.
3. Durante la búsqueda, generar **un embedding de la consulta** y recuperar los vecinos más cercanos **dentro del universo de síntomas elegibles**.
4. Aplicar un umbral semántico propio **pendiente de calibración**. No reutilizar el `0,35` / `0,80` de trigramas como si midiera lo mismo.
5. Conservar la descripción que motivó la coincidencia y vincularla a su SCTID; recuperar el término preferido mediante el Language Refset.
6. Unificar candidatos con la lista léxica de respaldo, eliminando duplicados por SCTID y sin comparar directamente sus puntajes brutos.

**Fusión recomendada:** combinar el **orden (ranking)** de ambas listas mediante una regla explícita (por ejemplo, *Reciprocal Rank Fusion*, RRF) y conservar por separado los puntajes originales y sus métricas. La política concreta debe evaluarse con pruebas de relevancia clínica.

**Sin garantías de equivalencia:** buscar cercanía semántica no convierte dos expresiones en sinónimos clínicos. No generar nuevos SCTID ni conceptos inexistentes. Si no se encuentra un candidato adecuado, devolver cero resultados.

**Degradación:** si embeddings falla o supera el tiempo máximo, el orquestador puede devolver candidatos léxicos válidos como **resultado parcial**, identificando esa situación. Si tampoco hay resultados léxicos, responder una falla temporal o ausencia de resultados según la causa; nunca presentar una falla técnica como “no existen síntomas”.

## 9. Contrato inicial de la API

Ruta sugerida (a acordar con el repositorio):

`GET /api/v1/sintomas/sugerencias?texto=estado%20febril&limite=10`

**Parámetros:**

| Parámetro | Obligatorio | Notas |
|---|---|---|
| `texto` | Sí | Palabra, fragmento o frase clínica; se normaliza en backend |
| `limite` | No | 10 por defecto; máximo sugerido 25 |
| `modo` | No | `autocompletar` por defecto; opcional `buscar` sin fase de prefijo |
| `cursor`/`pagina` | Opcional | Definir una estrategia única al implementar la paginación |

**No incluir `version`:** el modelo V5 contiene una sola publicación.

Respuesta de ejemplo **ilustrativa** (SCTID y puntajes aquí son de demostración; no equivalen a una validación terminológica):

```json
{
  "consulta": "estado febril",
  "capa_resolucion": "directa_exacta",
  "resultado_parcial": false,
  "resultados": [
    {
      "sctid": "386661006",
      "termino_preferido": "Fiebre",
      "termino_coincidente": "Estado febril",
      "metodo": "exacta",
      "similitud": null
    }
  ],
  "paginacion": {
    "limite": 10,
    "hay_mas": false
  }
}
```

`similitud: null` en coincidencias directas indica que **no se calculó una similitud difusa**, no que el resultado tenga confianza cero. En resultados léxicos o semánticos puede devolverse un objeto como `{"valor": 0.86, "metrica": "pg_trgm"}` o `{"valor": 0.72, "metrica": "coseno_embedding"}`. Esos valores nunca deben etiquetarse como “probabilidad clínica”.

**Validación de selección:** el cliente selecciona el `sctid` de una sugerencia. Antes de asociarlo al estudio clínico, el sistema que registra el dato debería **verificar de nuevo que el concepto está actualmente habilitado**, evitando aceptar IDs arbitrarios o clasificaciones revocadas. No se guardará texto libre en lugar del concepto estandarizado cuando el flujo exija una selección SNOMED.

## 10. Ubicación sugerida de responsabilidades en Django

Estructura **orientativa** dentro de la aplicación del microservicio (puede adaptarse al repositorio existente):

```text
snomed/
├── controller.py                  # Django Ninja Router: endpoints HTTP
├── schemas.py                     # Schemas de entrada/salida
├── models.py                      # Entidades V5 de persistencia
├── services/
│   ├── orquestador.py             # Estrategia escalonada y política de corte
│   ├── capa1_exacta.py            # Capa 1: exacta y prefijo
│   ├── capa2_lexica.py            # Capa 2: pg_trgm
│   ├── capa3_semantica.py         # Capa 3: pgvector / embeddings
│   ├── elegibilidad.py            # Reglas comunes: activo, aprobado, refset
│   ├── candidato.py               # Modelo de candidato
│   └── __init__.py                # Compatibilidad buscar_capa1
├── normalizacion.py
├── tests/
│   ├── test_orquestador.py
│   ├── test_busqueda_directa.py   # Tests capa 1 vía alias buscar_capa1
│   ├── test_controller.py
│   ├── test_routes.py
│   └── test_api.py
└── migrations/                    # Esquema administrado por Django
```

**Flujo entre capas de software:** `config/api.py → apps/terminologia/controller → orquestador → servicios capa1/capa2/capa3 → PostgreSQL/Supabase`. El frontend nunca elige la capa ni decide si debe invocarse embeddings.

## 11. Consideraciones de rendimiento y seguridad

- **Debounce** sugerido en frontend: 250–400 ms desde la última pulsación (configurable); cancelar o ignorar respuestas obsoletas cuando el médico continúa escribiendo.
- **Longitud mínima** sugerida para prefijo: 3 caracteres. Evitar ejecutar embeddings para fragmentos excesivamente cortos.
- **Presupuesto de latencia:** medir cada capa por separado; imponer timeout a la Capa 3 y comunicar degradación si corresponde.
- **Límites distintos:** `limite` mostrado al usuario vs. cantidad máxima de candidatos evaluados para fusionar rankings.
- **Índices:** B-tree `text_pattern_ops` para exacta/prefijo; GIN `gin_trgm_ops` para trigramas; índice vectorial apropiado si el volumen de embeddings lo amerita.
- **Cache opcional:** clave por consulta normalizada, modo, refset y **revisión de carga**; invalidar al sustituir el Snapshot o modificar aprobaciones clínicas.
- **Datos sensibles:** no registrar nombres de pacientes, textos de historia clínica ni otra información identificable en los logs de búsqueda; si se utilizan servicios externos de embeddings, revisar previamente el tratamiento de datos médicos.
- **Supabase:** usar PostgreSQL mediante Django ORM desde el backend; no exponer credenciales de base de datos ni tablas clínicas en el cliente.
- **Observabilidad:** registrar etapa utilizada, duración por capa, conteos y fallos técnicos, **sin** datos clínicos identificables.

## 12. Pruebas de aceptación de la capa de aplicación

| Caso | Entrada / condición | Resultado esperado |
|---|---|---|
| A1 | Un término exacto corresponde a varios conceptos elegibles | Se muestran todos (con paginación), seguidos de los de prefijo; no se autoelige ni se llama a capas 2/3 |
| A2 | Texto parcial con coincidencias de prefijo | Se muestran sugerencias directas; no se ejecutan capas 2/3 |
| A3 | Sin coincidencia directa; mejor `pg_trgm = 0,92` | Se muestran candidatos léxicos `≥ 0,35`, ordenados; no se ejecuta embeddings |
| A4 | Sin coincidencia directa; mejor `pg_trgm = 0,76` | Se llama a Capa 3 y se fusionan resultados válidos |
| A5 | Sin coincidencia directa; ningún trigram `≥ 0,35` | Se llama a Capa 3 sin respaldo léxico |
| A6 | Varias descripciones apuntan al mismo SCTID | Una sola sugerencia por SCTID y denominación preferida |
| A7 | Concepto inactivo o última clasificación validada rechazada | No aparece en ninguna capa |
| A8 | Descripción inactiva o miembro de refset inactivo | No produce sugerencias |
| A9 | Concepto sin descripción preferida activa en el refset configurado | No aparece; se informa como advertencia en la carga |
| A10 | Capa 3 falla, pero existen candidatos léxicos `≥ 0,35` | Respuesta parcial identificada, sin inventar resultados |
| A11 | No hay candidatos y no falló ninguna capa | Lista vacía; no se asigna un síntoma |
| A12 | Consulta realizada mientras cambia el Snapshot o la clasificación vigente | No se mezclan datos de cargas parciales y se invalida la cache correspondiente |
| A13 | Se intenta registrar un SCTID no elegible | Validación de selección lo rechaza |
| A14 | Dos candidatos con puntuaciones próximas | Se muestran ambos en orden, sin afirmar equivalencia clínica |

## 13. Decisiones de implementación todavía abiertas

Las siguientes **no cambian el modelo conceptual V5** y se resolverán al desarrollar los servicios:

- Modelo de embeddings para español clínico y evaluación de calidad en síntomas reales.
- Umbral mínimo semántico, tamaño del `top_k` y estrategia definitiva de fusión/reranking.
- Calibración de `0,35` (antes `0,50`, API-20) y `0,80` en trigramas mediante una batería de consultas representativas.
- Si el endpoint tendrá un modo separado `buscar` (consulta completa) además de `autocompletar` (prefijo).
- Política de paginación para listas grandes y límites de respuesta.
- Refset de idioma argentino prioritario, tomado del paquete RF2 cargado.
- Estrategia de carga atómica y de refresco del índice vectorial cuando cambie el Snapshot.

---

## 14. Criterios de cierre

La capa de aplicación se considera correctamente implementada cuando: **(a)** el orquestador respeta la precedencia y los cortes, **(b)** devuelve **todos los candidatos elegibles** dentro de los límites de paginación, **(c)** ninguna capa introduce conceptos no aprobados o inactivos, **(d)** los puntajes no se confunden con probabilidades clínicas, **(e)** los términos preferidos se obtienen mediante el refset, y **(f)** las pruebas automatizadas cubren fallback, deduplicación, latencia y errores.

**Fuentes internas de diseño:** decisiones acordadas para la API de tres capas y `MODELO_CONCEPTUAL_V5_VERSION_UNICA.md`, más el esquema `snomed_v5_postgresql.sql`. Este documento complementa el modelo de datos; no lo sustituye.
