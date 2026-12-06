# AGENTS.md — Backend Django sistema/app/

**Versión:** 1.6 · **Fecha:** 2026-11-24 · v1.6 agrega a «Criterios técnicos derivados» los de la bandeja del Administrativo, los Avisos internos y el dictado por voz (fase 12, t-3-12-1/3/4); no cambia reglas de dominio. [Historial v1.5](../historial/app_AGENTS_v1.5_2026-11-21.md). v1.5 agrega a «Criterios técnicos derivados» los criterios de usuarios de la corrección post-review (sesión al autorregistrarse, validación de contraseña y email, normalización de email, email obligatorio en el perfil del Paciente, login que distingue mayúsculas, `detail` de error como texto, teléfono obligatorio en el registro, mensaje único de duplicado, prevalidación de contraseña única en el cliente) y los criterios técnicos de logística de la fase 10; no cambia reglas de dominio. [Historial v1.4](../historial/app_AGENTS_v1.4_2026-11-19.md). v1.4 cambia la regla del `.env` local por instrucción del usuario del 2026-11-19: el agente puede escribir en él credenciales de integración con un script que no muestra los valores. [Historial v1.3](../historial/app_AGENTS_v1.3_2026-11-11.md). v1.3 incorpora la skill `.claude/skills/django-ninja-api/` al flujo de trabajo y calidad (pasos 2–4), agrega la sección «Skills del backend» y registra como criterio técnico el framework de API y la autenticación de la fase 01 (instrucción del usuario del 2026-11-11; el usuario eligió mantener Django Ninja en lugar de Django REST Framework). Integra además los cambios de `development` (API SNOMED archivada, planes en fases y features, skills en `.claude/skills/`). [Historial v1.2](../historial/app_AGENTS_v1.2_2026-11-07.md). v1.2 agrega las guías `modelo_datos.md` e `integraciones.md` y la sección «Criterios técnicos derivados» (Fase 0, plan `plans/00-fase0-conciliacion.md`). [Historial v1.1](../historial/app_AGENTS_v1.1_2026-11-07.md). v1.1 declara la subordinación a `sistema/AGENTS.md`, agrega el flujo de lectura, define el flujo de trabajo y calidad del código (instrucción del usuario del 2026-11-07), remite las convenciones a `sistema/Estructura_Repositorio_Exoma.md` sin duplicarlas y corrige la descripción de API SNOMED. [Historial v1.0](../historial/app_AGENTS_v1.0_2026-11-04.md).

Fuente única de instrucciones **técnicas** del backend del laboratorio de exoma clínico.

## Jerarquía
**Documento hijo de `sistema/AGENTS.md`** (padre, dominio; ver su §10).
1. El padre define el *qué* (dominio, requisitos, precedencia de fuentes); este archivo define el *cómo* (stack, convenciones, comandos, revisión). Acá no se reescriben reglas de dominio: se citan por identificador (D-xx, P-xx, CT-xx, N-xx, símbolo LEL, ESC-xx).
2. Si algo de este archivo contradice al padre, prevalece el padre. No resolverlo en silencio: señalarlo y, si bloquea, pedir definición.
3. Las decisiones técnicas propias se registran acá como *Criterio técnico derivado*, sin atribuirlas al PO. Un vacío de dominio que aparezca al implementar va como pendiente a `sistema/DECISIONES.md`.

## Cómo correr
```bash
cd sistema/app
poetry install
cp .env.example .env   # solo la primera vez; completar valores locales
poetry run python manage.py migrate   # solo contra una base local; ver «Criterios técnicos derivados»
poetry run python manage.py runserver
```
`config/settings.py` carga `.env` con python-dotenv.

**Nota sobre `.env`**: el archivo `.env` local **puede contener secretos reales** (claves, DSN de base de datos, etc.) y **es normal y esperado** que así sea. Lo que **no debe versionarse** es el `.env` con secretos; para eso existe `.gitignore` que lo excluye. El archivo `.env.example` es el que se versiona y debe contener solo placeholders sin valores reales. No mostrar ni transcribir el contenido de archivos `.env` locales. **Instrucción del usuario del 2026-11-19:** el agente puede **escribir** en el `.env` local las credenciales de integración (`INTEGRACION_<API>_*`) mediante un script que las copie de la fuente sin imprimirlas, mostrando solo el nombre de cada variable y si quedó cargada; los valores no se copian a código, tests, planes, commits ni resúmenes.

## Cómo testear
Suite Django con configuración aislada de la base compartida:
```
poetry run python manage.py test --settings=config.test_settings
```
No inventar comandos de test que no estén verificados en el repositorio.

## Convenciones de código
La arquitectura, la estructura interna de un módulo, la distribución funcional, la conexión de Django Ninja y los criterios de mantenibilidad están en `sistema/Estructura_Repositorio_Exoma.md` (documento del padre). No se duplican acá; ante una diferencia, rige ese documento.

## Qué no tocar
- La API SNOMED es externa, desarrollada por nuestro equipo (decisión D-09). Código completo en tag `archivo-api-snomed`. Contrato e instructivo en `sistema/app/docs/integraciones/snomed/`. No modificar ni tomar como referencia de convenciones.
- `sistema/Documentación de requerimientos/` — documentación de requerimientos, solo leer.
- `sistema/historial/` — versiones anteriores, solo referencia.
- `sistema/frontend/` — React + Vite (padre §2 y `Estructura_Repositorio_Exoma.md`); se inicializa en la fase del frontend, no desde este backend.

## Flujo de lectura
Antes de implementar o revisar código del backend:
1. `sistema/AGENTS.md` — §3 precedencia, §4 evidencia, §5 vocabulario, §7 reglas de dominio.
2. `sistema/DECISIONES.md` — D/P/CT aplicables a la funcionalidad.
3. Este archivo.
4. Guía (`docs/guias/`) o plan (`plans/fases/` o `plans/features/`) que corresponda.
5. Skill que aplique (`.claude/skills/`, en la raíz del repositorio; para endpoints, schemas y servicios: `.claude/skills/django-ninja-api/SKILL.md`).

El resto de la documentación de requerimientos (índice `sistema/Documentación de requerimientos/Productos de especificación de requerimientos/ESPECIFICACION_VIGENTE.md`, aclaraciones del PO, LEL, escenarios, análisis) se consulta a través del subagente `analista-requerimientos`.

## Flujo de trabajo y calidad
Instrucción del usuario del 2026-11-07. Aplica a todo cambio de código en `sistema/app/`:
1. **Análisis.** El agente principal consulta a `analista-requerimientos` por la funcionalidad antes de implementar.
2. **Plan.** Crear el plan en `plans/fases/` o `plans/features/` con `plans/plantilla-fase.md` o `plans/plantilla-feature.md`, trazado a D-/P-/símbolo LEL/ESC-xx según el análisis, indicando las skills aplicadas.
3. **Implementación** en `sistema/app/`, siguiendo las skills aplicadas (API: `.claude/skills/django-ninja-api/`). Antes de pedir revisión, completar `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para cada endpoint nuevo o modificado.
4. **Revisión técnica.** Invocar a `revisor-backend` (criterio: `docs/guias/revision.md`, que usa la skill como criterio técnico) con los archivos cambiados y la salida real de tests y build.
5. **Corrección.** Si el veredicto es NO APROBADO, corrige el agente principal o delega en `corrector-backend` (criterio: `docs/guias/correccion.md`) y vuelve al paso 4 con el número de iteración y el informe anterior, hasta APROBADO.
6. **Compuerta final.** Con `revisor-backend` en APROBADO, invocar a `revisor-calidad` con los mismos insumos y el último informe de `revisor-backend`. Si no aprueba, se corrige y se repite desde el paso 4.
7. Marcar el alcance revisado como aprobado; mantener criterios pendientes visibles. Actualizar planes y documentación; sincronizar WBS compartido con evidencia o registrar sincronización pendiente.

Una validación NO VERIFICABLE por falta de análisis de requerimientos se resuelve consultando a `analista-requerimientos` y reenviando la respuesta al revisor.

## Guías técnicas del backend
Documentación técnica en `sistema/app/docs/guias/`:
- `docs/guias/revision.md` — criterio de revisión
- `docs/guias/correccion.md` — criterio de corrección
- `docs/guias/modelo_datos.md` — modelo de datos v1.3 conciliado con el nivel 0 (insumo para los models)
- `docs/guias/integraciones.md` — APIs externas, simuladores internos y patrón stub/HTTP

## Skills del backend
Instrucciones reutilizables en `.claude/skills/`, en la raíz del repositorio (convención y listado: `docs/guias/skills.md`). Se aplican en la implementación y sirven de criterio técnico en la revisión y la corrección:
- `.claude/skills/django-ninja-api/` — API con Django Ninja: capas, schemas, controllers, roles y pertenencia, errores, transiciones y concurrencia, endpoints que no se exponen, listados, integraciones y tests. Recursos: `recursos/checklist_endpoint.md` y `recursos/plantilla_modulo.md`.

Una skill no define reglas de dominio ni resuelve P-xx. Ante una diferencia con el padre, con `Estructura_Repositorio_Exoma.md` o con este archivo, prevalecen esos documentos.

## Criterios técnicos derivados
Decisiones técnicas propias del backend. No son decisiones del PO; las reglas de dominio que las condicionan están en `sistema/DECISIONES.md`.
- **Frontend:** la tecnología (React + Vite) la fija el padre (§2 y `Estructura_Repositorio_Exoma.md`). Para el backend implica una API JSON bajo `/api/` consumida por una SPA separada. El uso de TypeScript está pendiente de confirmar por el equipo.
- **Integraciones:** cada API externa tiene un cliente HTTP y un stub intercambiables, que se eligen con `INTEGRACION_<API>_MODO`. Las claves solo las usa el backend. Instrucción del usuario del 2026-11-07; el detalle está en `docs/guias/integraciones.md`.
- **Base de datos:** no se ejecuta `migrate` contra la base PostgreSQL compartida sin aviso del equipo.
- **Framework de API:** Django Ninja (el usuario lo ratificó el 2026-11-11 al descartar Django REST Framework). Las convenciones de uso están en `.claude/skills/django-ninja-api/`.
- **Autenticación de la API:** sesión de Django + CSRF con `django_auth` de Ninja, y helper `requiere_rol(...)` en `usuarios/services.py`, según `plans/fases/01-base-tecnica.md`. No es requisito del PO. Uso en `.claude/skills/django-ninja-api/SKILL.md` §6.
- **Usuarios (2026-11-21, corrección post-review):**
  - El autorregistro del Médico tratante (ESC-01) inicia la sesión al crear la cuenta.
  - La contraseña se valida con `AUTH_PASSWORD_VALIDATORS` y el formato del email con el validador de Django.
  - Los emails se guardan en minúsculas, sin espacios al inicio ni al final, y los duplicados se comparan sin distinguir mayúsculas.
  - El Paciente no puede vaciar su email desde el perfil, porque es el canal de credenciales y Avisos (ESC-03, ESC-05, P-30). Sí puede vaciar el teléfono.
  - El login se compara distinguiendo mayúsculas (comportamiento por defecto de Django).
  - Los errores de dominio de `usuarios` devuelven `detail` como texto, para que la SPA muestre el motivo.
  - En el autorregistro, matrícula, nombre, apellido, teléfono y login no pueden quedar en blanco, tampoco en el backend. ESC-01 registra el teléfono pero no lo califica de obligatorio.
  - El login o email duplicado devuelve un único mensaje, para no revelar cuál de los dos existe. El rate limiting sigue pendiente.
  - Todas las pantallas prevalidan la contraseña con `frontend/src/services/password.ts`: 8 caracteres como mínimo y no solo números. El backend aplica la política completa.
  - Un Paciente sin correo puede guardar solo su teléfono: el email omitido no cambia. No se resuelve el caso abierto «pacientes sin correo» (Análisis §5 zona 24).

  Detalle en `plans/features/usuarios/correccion-postreview-usuarios.md`.
- **Logística (fase 10, 2026-11-21):**
  - Varios lotes incompletos: se llena primero el más antiguo. Es criterio provisorio y P-24 sigue abierto.
  - Comandos de simulación: `cargar_orden_del_dia` (P-26), `consultar_retiros_fedex` (D-24: «retirado» cuando llega la fecha) y `reintentar_autorizaciones_ministerio` (zona 17).
  - El stub de FedEx no guarda estado, así que funciona entre procesos.
  - La URL de estado de FedEx se acepta solo con https (502 si no) y la UI solo la enlaza en ese caso.
  - Las etapas del filtro `GET /api/logistica/sample-sets?etapa=` y el resumen por etapa no son estados de dominio.
  - El frontend envía el retiro con el desplazamiento horario fijo `-03:00` (Argentina, sin horario de verano).

  Detalle en `plans/fases/10-logistica.md`.
- **Bandeja, Avisos internos y dictado (fase 12, 2026-11-24):**
  - La bandeja vive en `notificaciones` (`GET /api/notificaciones/bandeja` y `/bandeja/{grupo}`), solo para el Administrativo. Es de solo lectura y no transiciona estados.
  - Las condiciones de pertenencia a cada grupo (`notificaciones/queries.py::GRUPOS`, p. ej. «Creado sin Presupuesto emitido») no son estados de dominio; los lotes reutilizan `logistica.queries.FILTROS_ETAPA`. El catálogo es el criterio provisorio de P-23 (DECISIONES).
  - `GET /api/notificaciones/mis-avisos` devuelve solo los Avisos del usuario autenticado, sin estado leído/no leído (P-12).
  - El dictado por voz es solo del frontend (`hooks/useDictado.ts`, Web Speech API) y no agrega endpoint. El procesamiento del audio por el navegador es P-42.

  Detalle en `plans/features/bandeja-avisos-dictado/plan-bandeja-avisos-dictado.md`.
- **Pendientes técnicos:**
  - Protección contra intentos repetidos de **login** (rate limiting / bloqueo temporal tras N fallos) — no implementar ahora, registrar como pendiente técnico.
  - Protección contra intentos repetidos de **cambiar-contraseña** (rate limiting / bloqueo temporal tras N fallos) — no implementar ahora, registrar como pendiente técnico.

- **Manejo de errores HTTP (CT-O1):** `ErrorDeDominio` en `config/errores.py` usa `status_code = 400` para reglas de negocio (regla de dominio violada: cupón vencido, paciente duplicado en grupo, etc.). Django Ninja devuelve `422 Unprocessable Entity` automáticamente para errores de validación de entrada/Pydantic (schemas con tipos inválidos, campos requeridos faltantes). Esta distinción es intencional y consistente en todo el backend: 
  - `400 Bad Request` → regla de dominio violada (`ErrorDeDominio`, mensaje semántico legible).
  - `422 Unprocessable Entity` → entrada estructuralmente inválida (Ninja/Pydantic, `DatosInvalidos`).
  - `403 Forbidden` → permiso denegado (`PermisoDenegado`).
  - `404 Not Found` → recurso no encontrado (`RecursoNoEncontrado`).
  - `503 Service Unavailable` / `502 Bad Gateway` → integración externa no disponible/rechazada.
  La decisión se tomó para mantener mensajes semánticos en 400 y dejar 422 para validación estructural automática. No usar 422 para reglas de dominio.

## Sincronización de agentes
Si se modifica un subagente, se actualizan ambas copias en el mismo cambio, con el mismo cuerpo (solo el encabezado YAML difiere según la herramienta):
- `.claude/agents/` en raíz del repositorio
- `.opencode/agents/` en raíz del repositorio

Las rutas en los agentes usan rutas relativas a la raíz del repositorio, como los agentes existentes.

## Dónde está cada cosa
- Plan global: plans/plan-global-implementacion.md → índice de fases, objetivo, estado y link.
- Fases: plans/fases/NN-<nombre>.md → explicación completa de la fase, alcance y criterios de terminado.
- Features: plans/features/<modulo>.md → plan de implementación de una feature, indica Fase: NN a la que pertenece.
- Plantillas: plans/plantilla-fase.md y plans/plantilla-feature.md.
La fase define alcance y criterios de terminado; la feature define la implementación y enlaza a su fase. No repetir contenido.
Lectura: plan global → fase correspondiente → feature que corresponda.


## Actualización técnica 2026-11-15

Antes de implementar una integración leer `docs/guias/integraciones.md`, `docs/guias/conciliacion_genlab.md` y las secciones aplicables de `explicaciones-APIs/Documentacion_integrada_APIs_GenLab.md`. El dominio prevalece; contratos disponibles no autorizan nuevos flujos.

Fase 02: Auditable en config/models.py; roles centralizados; estados por entidad; historial de Estudio, Muestra y dimensiones de SampleSet (ampliación CT del 2026-11-15 por pedido de completar fase02). Primitivas con prefijo _ son internas, sin endpoint y llamadas por servicios de operación que validan actor/evento. Matriz: docs/guias/matriz_modelos_fase02.md. No aplicar migraciones ni semillas a PostgreSQL compartido.

Fase02 completada estructuralmente: O26 en RegistroFinanciero; fuente única protegida, sin importes de cobertura inferidos. Historial por entidad y condiciones derivadas documentados en modelo_datos.md actualización2026-11-15. Mutaciones mediante primitivas de dominio; no usar update/bulk_update/delete de QuerySet para eludir invariantes de historia/finanzas.

Fase 03 (2026-11-17, CT): adaptadores en `integraciones/` con `obtener_cliente("<api>")`; errores de integración 503/502 con mensaje genérico (`config/errores.py`); stubs y simuladores marcan `simulado=True`; `INTEGRACION_<API>_TIMEOUT` opcional; SNOMED admite `SNOMED_API_KEY`. Proxy `GET /api/sintomas/` solo para el Médico tratante. Detalle en `docs/guias/integraciones.md` §5 y `plans/fases/03-integraciones.md`.

Fase 11 (2026-11-17, CT): archivos de salud (datos crudos, informes PDF) en `MEDIA_ROOT` (`DJANGO_MEDIA_ROOT` opcional), sin rutas públicas de media: se descargan por endpoints con control de acceso (D-26). PDF con `config/pdf.py` (sin dependencias). Recepción de datos crudos solo por el comando de simulación `simular_entrega_facility` (P-03). Detalle en `plans/fases/11-resultados.md`.

Fase 09 (2026-11-18, CT): feriados para turnos en `settings.FERIADOS` (variable `DJANGO_FERIADOS`; no es fuente oficial) y `validar_bloque_turno` movido a `extracciones/calendario.py`; último bloque 17:45. Comandos de simulación `simular_aviso_bot` (P-02/P-16; crea la Muestra al recibir el aviso) y `registrar_inasistencias` (P-10; contador por Estudio, sin reinicio). Vista de avisos del Administrativo como CT (P-23). Aviso por correo compartido en `notificaciones.services.avisar`. D-28 habilita la reserva directa a Turno sacado. Detalle en `plans/fases/09-extracciones.md`.
