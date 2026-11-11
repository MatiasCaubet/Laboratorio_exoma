# AGENTS.md — Backend Django sistema/app/

**Versión:** 1.2 · **Fecha:** 2026-11-07 · v1.2 agrega las guías `modelo_datos.md` e `integraciones.md` y la sección «Criterios técnicos derivados» (Fase 0, plan `plans/00-fase0-conciliacion.md`). [Historial v1.1](../historial/app_AGENTS_v1.1_2026-11-07.md). v1.1 declara la subordinación a `sistema/AGENTS.md`, agrega el flujo de lectura, define el flujo de trabajo y calidad del código (instrucción del usuario del 2026-11-07), remite las convenciones a `sistema/Estructura_Repositorio_Exoma.md` sin duplicarlas y corrige la descripción de API SNOMED. [Historial v1.0](../historial/app_AGENTS_v1.0_2026-11-04.md).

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

## Cómo testear
`pyproject.toml` no define suite de tests ni dependencias de test. El proyecto es Django+Ninja.
Cuando exista suite, el runner estándar es Django:
```
poetry run python manage.py test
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

El resto de la documentación de requerimientos (índice `sistema/Documentación de requerimientos/Productos de especificación de requerimientos/ESPECIFICACION_VIGENTE.md`, aclaraciones del PO, LEL, escenarios, análisis) se consulta a través del subagente `analista-requerimientos`.

## Flujo de trabajo y calidad
Instrucción del usuario del 2026-11-07. Aplica a todo cambio de código en `sistema/app/`:
1. **Análisis.** El agente principal consulta a `analista-requerimientos` por la funcionalidad antes de implementar.
2. **Plan.** Crear el plan en `plans/fases/` o `plans/features/` con `plans/plantilla-fase.md` o `plans/plantilla-feature.md`, trazado a D-/P-/símbolo LEL/ESC-xx según el análisis.
3. **Implementación** en `sistema/app/`.
4. **Revisión técnica.** Invocar a `revisor-backend` (criterio: `docs/guias/revision.md`) con los archivos cambiados y la salida real de tests y build.
5. **Corrección.** Si el veredicto es NO APROBADO, corrige el agente principal o delega en `corrector-backend` (criterio: `docs/guias/correccion.md`) y vuelve al paso 4 con el número de iteración y el informe anterior, hasta APROBADO.
6. **Compuerta final.** Con `revisor-backend` en APROBADO, invocar a `revisor-calidad` con los mismos insumos y el último informe de `revisor-backend`. Si no aprueba, se corrige y se repite desde el paso 4.
7. Marcar el plan como aprobado.

Una validación NO VERIFICABLE por falta de análisis de requerimientos se resuelve consultando a `analista-requerimientos` y reenviando la respuesta al revisor.

## Guías técnicas del backend
Documentación técnica en `sistema/app/docs/guias/`:
- `docs/guias/revision.md` — criterio de revisión
- `docs/guias/correccion.md` — criterio de corrección
- `docs/guias/modelo_datos.md` — modelo de datos v1.3 conciliado con el nivel 0 (insumo para los models)
- `docs/guias/integraciones.md` — APIs externas, simuladores internos y patrón stub/HTTP

## Criterios técnicos derivados
Decisiones técnicas propias del backend. No son decisiones del PO; las reglas de dominio que las condicionan están en `sistema/DECISIONES.md`.
- **Frontend:** la tecnología (React + Vite) la fija el padre (§2 y `Estructura_Repositorio_Exoma.md`). Para el backend implica una API JSON bajo `/api/` consumida por una SPA separada. El uso de TypeScript está pendiente de confirmar por el equipo.
- **Integraciones:** cada API externa tiene un cliente HTTP y un stub intercambiables, que se eligen con `INTEGRACION_<API>_MODO`. Las claves solo las usa el backend. Instrucción del usuario del 2026-11-07; el detalle está en `docs/guias/integraciones.md`.
- **Base de datos:** no se ejecuta `migrate` contra la base PostgreSQL compartida sin aviso del equipo.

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

