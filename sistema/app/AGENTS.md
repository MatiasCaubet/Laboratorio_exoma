# AGENTS.md — Backend Django sistema/app/

**Versión:** 1.52 · **Fecha:** 2026-12-15 · v1.52 agrega el criterio técnico de D-54 (franja de Turnos hasta las 20:00, solo para la demo del 2026-12-15). No cambia otras reglas de dominio. Se conserva [v1.51](../historial/app_AGENTS_v1.51_2026-12-15.md).

**Versión:** 1.51 · **Fecha:** 2026-12-15 · v1.51 reemplaza el seed de la demo por el seed del laboratorio (`cargar_seed`, app `seed`), basado en `docs/seed-laboratorio-genetica.md`, y elimina `cargar_demo_metricas`, `metricas/demo_historia.py` y `cargar_usuarios_prueba`. No cambia reglas de dominio. Se conserva [v1.50](../historial/app_AGENTS_v1.50_2026-12-15.md).

**Versión:** 1.50 · **Fecha:** 2026-12-15 · v1.50 une las dos v1.49: los criterios técnicos de D-52 (`development`) y de D-53 (rama de logística). Se conservan [v1.49 de development](../historial/app_AGENTS_v1.49_2026-12-14_development.md) y [v1.49 de la rama](../historial/app_AGENTS_v1.49_2026-12-15.md).

**Versión:** 1.49 · **Fecha:** 2026-12-15 · v1.49 agrega el criterio técnico de D-53 (recorrido abierto por transportista). No cambia reglas de dominio. Se conserva [v1.48](../historial/app_AGENTS_v1.48_2026-12-14.md).

**Versión:** 1.49 · **Fecha:** 2026-12-14 · v1.49 agrega el criterio técnico de D-52 (estado del Estudio al pagar o pedir cobertura y habilitación derivada en el historial). Se conserva [v1.48](../historial/app_AGENTS_v1.48_2026-12-14.md).

**Versión:** 1.48 · **Fecha:** 2026-12-14 · v1.48 registra el seed de la demo conectado a los módulos reales (sin stubs; `demo/externos.py`) y los correos de la demo en la casilla de prueba del grupo. No cambia reglas de dominio. Se conserva v1.47.

**Versión:** 1.47 · **Fecha:** 2026-12-14 · v1.47 agrega el criterio técnico de D-51: el armado de la Orden del día usa la API de Recorridos, sin orden de respaldo, y las coordenadas de los Centros pasan a ser obligatorias. No cambia otras reglas de dominio. Se conserva v1.46.

**Versión:** 1.46 · **Fecha:** 2026-12-12 · v1.46 agrega el criterio técnico de las jerarquías, el roll-up y el drill-down del almacén y del tablero (D-41). No cambia reglas de dominio. Se conserva v1.45.

**Versión:** 1.45 · **Fecha:** 2026-12-12 · v1.45 registra los errores de validación por campo en el Alta de Paciente (422 con `errores` además del `detail` en texto) y el tope de tecleo de 8 dígitos del DNI en el frontend (instrucción del usuario). Se conserva v1.44.

**Versión:** 1.44 · **Fecha:** 2026-12-12 · v1.44 registra la corrección del profesor sobre Patologías: Alta Paciente une sugeridas CDSS y manuales D-01 sin Apigen; Alta Estudio consulta Apigen para todas las Patologías finales. La instantánea `DiagnosticoPresuntivoGen` queda solo histórica. Se conserva v1.43.

**Versión:** 1.43 · **Fecha:** 2026-12-09 · v1.43 agrega el criterio técnico de los avisos completos (catálogo, estado de envío, reintento, aviso de autorización favorable y copia al Tutor, D-50). No cambia reglas de dominio. Se conserva v1.42.

**Versión:** 1.42 · **Fecha:** 2026-12-09 · v1.42 agrega el criterio técnico de D-49 (Órdenes del próximo día hábil revisables por el Administrativo). No cambia reglas de dominio. Se conserva v1.41.

**Versión:** 1.41 · **Fecha:** 2026-12-09 · v1.41 integra el precálculo R efectivo y los contratos R/M/H con Tutor, D-47, Informe PDF, seed de demo, D-48 y Orden del día por cercanía. Conserva completas las ramas históricas sin renumerar decisiones.

**Versión:** 1.40 · **Fecha:** 2026-12-09 · v1.40 agrega el criterio técnico de la Orden del día por cercanía (P-26 provisorio). No cambia reglas de dominio. Se conserva v1.39.

**Versión:** 1.39 · **Fecha:** 2026-12-09 · v1.39 integra Tutor, D-47, Informe PDF y el precálculo R efectivo con el filtro de Presupuestos, emitidos y contratos TypeScript completos. Conserva las ramas históricas de v1.36 a v1.38 sin renumerar decisiones.

**Versión:** 1.39 · **Fecha:** 2026-12-09 · v1.39 agrega el criterio técnico de D-48 (desactivación de Centros y Transportista de la Provincia en la pantalla del Administrativo). No cambia reglas de dominio. Se conserva v1.38.

**Versión:** 1.38 · **Fecha:** 2026-12-08 · v1.38 agrega el seed funcional de la demo (`cargar_demo`, app `demo`), el generador de historia compartido `metricas/demo_historia.py` y el catálogo clínico de DEMOSTRACIÓN. No cambia reglas de dominio. Se conserva v1.37.

**Versión:** 1.38 · **Fecha:** 2026-12-08 · v1.37 agrega el criterio técnico del Tutor del Paciente menor (fase 06, feature 10; P-29 provisorio). No cambia reglas de dominio. Se conserva v1.36.

**Versión:** 1.37 · **Fecha:** 2026-12-08 · v1.37 registra la corrección de la descarga del informe sin archivo (404 con log, fase 11) y la generación de los PDF en `cargar_demo_metricas` (`--solo-pdfs`). No cambia reglas de dominio. Se conserva v1.36.

**Versión:** 1.36 · **Fecha:** 2026-12-08 · v1.36 agrega el criterio técnico de D-47 (alta de usuarios internos por el Administrativo). No cambia reglas de dominio. Se conserva v1.35.

**Versión:** 1.37 · **Fecha:** 2026-12-08 · v1.37 limita el R del precálculo a los requeridos efectivamente incluidos en el Estudio, para que asociaciones globales ajenas a `Incluye` no inflen el precio. No repara el catálogo ni certifica integridad. Se conserva v1.36.

**Versión:** 1.36 · **Fecha:** 2026-12-08 · v1.36 registra el precálculo administrativo con R∪M, la presentación sin duplicados de R, M exclusivo y H exclusivo, y la unión de las dos ramas de migraciones de Gestión económica. No cambia la tarifa ni resuelve P-04/P-22. Se conserva v1.35.

**Versión:** 1.35 · **Fecha:** 2026-12-08 · v1.35 integra D-13/O23 y ESC-54/55/67 con D-42 y D-43 sin perder funcionalidad ni documentación. Se conservan v1.34 y las dos ramas de v1.32.

**Versión:** 1.34 · **Fecha:** 2026-12-08 · v1.34 agrega el criterio técnico de D-44 (etapas de la Facility por el Administrativo), D-45 (Centros de extracción), D-46 (Muestra inutilizable), ESC-58 y los botones de simulación de la demo. Corrige las notas viejas de «Seguimiento Facility» y de la fase 11. No cambia reglas de dominio. Se conserva v1.33.


**Versión:** 1.33 · **Fecha:** 2026-12-08 · v1.33 agrega el criterio técnico de D-43 (plazo de pago vencido: aviso, plazo nuevo una vez o desistir). No cambia reglas de dominio. Se conserva v1.32.

**Versión:** 1.32 · **Fecha:** 2026-12-07 · v1.32 registra el criterio técnico de D-13/O23 y ESC-54/55/67: consulta global de Hallazgos secundarios, incorporación idempotente, retiro selectivo y preservación de la elección y del precálculo en Presupuesto. Se conserva v1.31.

**Versión:** 1.32 · **Fecha:** 2026-12-07 · v1.32 agrega el criterio técnico de D-42 (calendario oficial de feriados con copia local) y del mapa de Centros en el Turno del Paciente. No cambia reglas de dominio. Se conserva v1.31.

**Versión:** 1.31 · **Fecha:** 2026-12-06 · v1.27 registra D-33: alta de Transportista por Administrativo con Provincia única y envío de credenciales iniciales del Paciente por correo. Se conserva v1.30.

**Versión:** 1.30 · **Fecha:** 2026-12-06 · v1.30 integra `development` (obras sociales y sospecha familiar asintomática). La decisión del tablero de la Dirección se renumera de D-33 a **D-41**, porque D-33 a D-40 ya estaban asignadas en `development` (D-33 = desistir de la solicitud). No cambia reglas de dominio. Se conservan v1.29 y la v1.27 de `development`.

**Versión:** 1.29 · **Fecha:** 2026-12-06 · v1.29 agrega las reglas de tipo de gráfico, la visibilidad por pestaña, las preferencias persistentes y las tarjetas personalizadas del tablero. Se conserva v1.28.

**Versión:** 1.28 · **Fecha:** 2026-12-06 · v1.28 agrega el almacén de datos con esquema estrella (app `almacen`, ETL y niveles de agregación) que alimenta el tablero de la Dirección. Se conserva v1.27.

**Versión:** 1.27 · **Fecha:** 2026-12-05 · v1.27 agrega el criterio técnico del tablero de la Dirección (D-41): app `metricas`, rol Director/a del laboratorio, supresión de valores chicos, proyecciones y charts de shadcn. No cambia reglas de dominio. Se conserva [v1.26](../historial/app_AGENTS_v1.26_2026-12-05.md).

**Versión:** 1.27 (rama `development`) · **Fecha:** 2026-12-06 · v1.27 agrega a «Criterios técnicos derivados» los de la sospecha familiar asintomática (fase 06, feature 6: `_es_sospecha_familiar_asintomatica`, P-01 provisorio); no cambia reglas de dominio ni contratos. Se conserva v1.26.

**Versión:** 1.26 · **Fecha:** 2026-12-05 · v1.26 corrige las referencias históricas de V01: la primera implementación paralela fue retirada y la regla vigente es D-31. No cambia código ni reglas de dominio. Se conserva v1.25 como antecedente.

**Versión:** 1.25 · **Fecha:** 2026-12-03 · v1.25 registra la primera implementación paralela de V01, parcialmente superada por D-31; no usar esa sección como guía de desarrollos nuevos. Se conserva como antecedente.

**Versión:** 1.24 · **Fecha:** 2026-12-05 · v1.24 corrige el merge de Alta Paciente/Estudio/Cupones conservando D-30/D-31/D-32 y la UI shadcn, con doble búsqueda y precarga verificadas en Chromium. Se conserva v1.23.

**Versión:** 1.23 · **Fecha:** 2026-12-05 · v1.23 amplía D-32 con búsquedas independientes por nombre completo y DNI, limpieza mutua y etiqueta redundante eliminada. Se conserva v1.22.

**Versión:** 1.22 · **Fecha:** 2026-12-05 · v1.22 agrega D-32: búsqueda del Paciente por nombre/apellido en Alta Estudio, con ID oculto y alcance propio. Se conserva v1.21.

**Versión:** 1.21 · **Fecha:** 2026-12-04 · v1.21 agrega D-31 (V01 local ∩ CDSS ∩ D-01 y autoinclusión), la whitelist de Patologías en Estudio y la verificación HTTP real de SNOMED/CDSS/Apigen. Se conserva v1.20.

**Versión:** 1.20 · **Fecha:** 2026-12-04 · v1.20 agrega el criterio técnico del frontend con shadcn/ui + Tailwind v4, la navegación al inicio por rol y las reglas de usabilidad (Nielsen y Mandel). No cambia reglas de dominio. Se conserva [v1.19](../historial/app_AGENTS_v1.19_2026-12-04.md).

**Versión:** 1.19 · **Fecha:** 2026-12-04 · v1.19 agrega el historial de recorridos del Transportista (P-54) y la regla de no mostrar identificadores internos ni datos de maqueta en la interfaz. Se conserva [v1.18](../historial/app_AGENTS_v1.18_2026-12-03.md).

**Versión:** 1.18 · **Fecha:** 2026-12-03 · v1.18 agrega coordenadas opcionales de Centros, optimización previa a la Orden y mapa Leaflet de solo lectura, sin reoptimizar una Orden persistida ni cerrar P-11/P-26/P-27. Se conserva v1.17.

**Versión:** 1.17 · **Fecha:** 2026-12-03 · v1.17 agrega regresiones OpenAPI↔TypeScript y evidencia fresca de las cuatro pruebas de concurrencia en PostgreSQL desechable; además corrige la convención documental de contratos a snake_case, `{items,count}` y Decimal como string. Se conserva v1.16.

**Versión:** 1.16 · **Fecha:** 2026-12-03 · v1.16 registra la continuidad por lote y el cierre con error de `consultar_retiros_fedex`, y aclara la salida de candidatos del reintento de Ministerio. Se conserva v1.15.

**Versión:** 1.15 · **Fecha:** 2026-12-03 · v1.15 agrega la marca persistente de solicitud de retiro FedEx para impedir reemisiones tras un resultado incierto o una falla de guardado local, y el seguimiento administrativo de Estudios por los cuatro estados N-01. Se conserva v1.14.

**Versión:** 1.14 · **Fecha:** 2026-12-03 · v1.14 precisa la conciliación de Autorizaciones del Ministerio tras un éxito externo con falla de persistencia local y agrega evidencia de concurrencia de llegadas. Se conserva v1.13.

**Versión:** 1.13 · **Fecha:** 2026-12-02 · v1.13 agrega a «Criterios técnicos derivados» la conciliación de efectos externos fuera de transacciones en Logística y la corrección de contratos TypeScript de Ninja. Se conserva v1.12.

**Versión:** 1.12 · **Fecha:** 2026-12-02 · v1.12 agrega a «Criterios técnicos derivados» los del catálogo clínico inicial (fase 06, feature 4: comando `cargar_catalogo_clinico`) y la guía `docs/guias/catalogo_clinico.md`; no cambia reglas de dominio. Se conserva v1.11.


**Versión:** 1.11 · **Fecha:** 2026-12-02 · v1.11 registra el criterio técnico para conservar la instantánea de Genes por Diagnóstico presuntivo requerida por D-30; no cambia reglas de dominio. Se conserva v1.10.

**Versión:** 1.10 · **Fecha:** 2026-11-30 · v1.9 agrega a «Criterios técnicos derivados» los de la Patología sospechada del alta de Paciente (fase 06, feature 3); se conserva [v1.8](../historial/app_AGENTS_v1.8_2026-11-28.md). v1.8 agrega a «Criterios técnicos derivados» los del alta de Paciente (fase 06) y el código 409 a CT-O1; no cambia reglas de dominio. [Historial v1.7](../historial/app_AGENTS_v1.7_2026-11-25.md). v1.7 agrega a «Criterios técnicos derivados» la integración real con el Módulo de cupones y el uso de SNOMED en el catálogo del Gerente; no cambia reglas de dominio. [Historial v1.6](../historial/app_AGENTS_v1.6_2026-11-24.md). v1.6 agrega a «Criterios técnicos derivados» los de la bandeja del Administrativo, los Avisos internos y el dictado por voz (fase 12, t-3-12-1/3/4); no cambia reglas de dominio. [Historial v1.5](../historial/app_AGENTS_v1.5_2026-11-21.md). v1.5 agrega a «Criterios técnicos derivados» los criterios de usuarios de la corrección post-review (sesión al autorregistrarse, validación de contraseña y email, normalización de email, email obligatorio en el perfil del Paciente, login que distingue mayúsculas, `detail` de error como texto, teléfono obligatorio en el registro, mensaje único de duplicado, prevalidación de contraseña única en el cliente) y los criterios técnicos de logística de la fase 10; no cambia reglas de dominio. [Historial v1.4](../historial/app_AGENTS_v1.4_2026-11-19.md). v1.4 cambia la regla del `.env` local por instrucción del usuario del 2026-11-19: el agente puede escribir en él credenciales de integración con un script que no muestra los valores. [Historial v1.3](../historial/app_AGENTS_v1.3_2026-11-11.md). v1.3 incorpora la skill `.claude/skills/django-ninja-api/` al flujo de trabajo y calidad (pasos 2–4), agrega la sección «Skills del backend» y registra como criterio técnico el framework de API y la autenticación de la fase 01 (instrucción del usuario del 2026-11-11; el usuario eligió mantener Django Ninja en lugar de Django REST Framework). Integra además los cambios de `development` (API SNOMED archivada, planes en fases y features, skills en `.claude/skills/`). [Historial v1.2](../historial/app_AGENTS_v1.2_2026-11-07.md). v1.2 agrega las guías `modelo_datos.md` e `integraciones.md` y la sección «Criterios técnicos derivados» (Fase 0, plan `plans/00-fase0-conciliacion.md`). [Historial v1.1](../historial/app_AGENTS_v1.1_2026-11-07.md). v1.1 declara la subordinación a `sistema/AGENTS.md`, agrega el flujo de lectura, define el flujo de trabajo y calidad del código (instrucción del usuario del 2026-11-07), remite las convenciones a `sistema/Estructura_Repositorio_Exoma.md` sin duplicarlas y corrige la descripción de API SNOMED. [Historial v1.0](../historial/app_AGENTS_v1.0_2026-11-04.md).

**Versión:** 1.9 · **Fecha:** 2026-12-01 · v1.9 agrega a «Criterios técnicos derivados» los de la Información familiar y el Familiograma (fase 06, features 7 y 8; integración con el Módulo de familiograma) y el contrato en `docs/integraciones/familiograma/`; no cambia reglas de dominio. [Historial v1.8](../historial/app_AGENTS_v1.8_2026-11-28.md). v1.8 agrega a «Criterios técnicos derivados» los del alta de Paciente (fase 06) y el código 409 a CT-O1; no cambia reglas de dominio. [Historial v1.7](../historial/app_AGENTS_v1.7_2026-11-25.md). v1.7 agrega a «Criterios técnicos derivados» la integración real con el Módulo de cupones y el uso de SNOMED en el catálogo del Gerente; no cambia reglas de dominio. [Historial v1.6](../historial/app_AGENTS_v1.6_2026-11-24.md). v1.6 agrega a «Criterios técnicos derivados» los de la bandeja del Administrativo, los Avisos internos y el dictado por voz (fase 12, t-3-12-1/3/4); no cambia reglas de dominio. [Historial v1.5](../historial/app_AGENTS_v1.5_2026-11-21.md). v1.5 agrega a «Criterios técnicos derivados» los criterios de usuarios de la corrección post-review (sesión al autorregistrarse, validación de contraseña y email, normalización de email, email obligatorio en el perfil del Paciente, login que distingue mayúsculas, `detail` de error como texto, teléfono obligatorio en el registro, mensaje único de duplicado, prevalidación de contraseña única en el cliente) y los criterios técnicos de logística de la fase 10; no cambia reglas de dominio. [Historial v1.4](../historial/app_AGENTS_v1.4_2026-11-19.md). v1.4 cambia la regla del `.env` local por instrucción del usuario del 2026-11-19: el agente puede escribir en él credenciales de integración con un script que no muestra los valores. [Historial v1.3](../historial/app_AGENTS_v1.3_2026-11-11.md). v1.3 incorpora la skill `.claude/skills/django-ninja-api/` al flujo de trabajo y calidad (pasos 2–4), agrega la sección «Skills del backend» y registra como criterio técnico el framework de API y la autenticación de la fase 01 (instrucción del usuario del 2026-11-11; el usuario eligió mantener Django Ninja en lugar de Django REST Framework). Integra además los cambios de `development` (API SNOMED archivada, planes en fases y features, skills en `.claude/skills/`). [Historial v1.2](../historial/app_AGENTS_v1.2_2026-11-07.md). v1.2 agrega las guías `modelo_datos.md` e `integraciones.md` y la sección «Criterios técnicos derivados» (Fase 0, plan `plans/00-fase0-conciliacion.md`). [Historial v1.1](../historial/app_AGENTS_v1.1_2026-11-07.md). v1.1 declara la subordinación a `sistema/AGENTS.md`, agrega el flujo de lectura, define el flujo de trabajo y calidad del código (instrucción del usuario del 2026-11-07), remite las convenciones a `sistema/Estructura_Repositorio_Exoma.md` sin duplicarlas y corrige la descripción de API SNOMED. [Historial v1.0](../historial/app_AGENTS_v1.0_2026-11-04.md).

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

**Nota sobre `.env`**: el archivo `.env` local **puede contener secretos reales** (claves, DSN de base de datos, etc.) y **es normal y esperado** que así sea. Lo que **no debe versionarse** es el `.env` con secretos; para eso existe `.gitignore` que lo excluye. El archivo `.env.example` es el que se versiona y debe contener solo placeholders sin valores reales. No mostrar ni transcribir el contenido de archivos `.env` locales. **Instrucción del usuario del 2026-11-19:** el agente puede **escribir** en el `.env` local las credenciales de integración (`INTEGRACION_<API>_*`) mediante un script que las copie de la fuente sin imprimirlas, mostrando solo el nombre de cada variable y si quedó cargada; los valores no se copian a código, tests, planes, commits ni resúmenes. **Instrucción del usuario del 2026-11-25 (solo mientras se desarrolla):** el `.env` se versiona, con las credenciales de los módulos de los grupos. Las credenciales que no deben subirse (Mercado Pago: access token, public key y secreto del webhook) van en `.env.local`, que no se versiona y que `config/settings.py` carga antes que `.env`, con prioridad.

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
- `sistema/frontend/` — React + Vite + TypeScript con shadcn/ui y Tailwind v4; modificar solo dentro de la feature correspondiente y siguiendo las skills de UI (`exoma-ux-ui`) y contrato.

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
- `docs/guias/catalogo_clinico.md` — carga inicial de Síntomas Cardinales y Secundarios por Patología (feature 4 de la fase 06): formato del archivo, comando y errores

## Skills del backend
Instrucciones reutilizables en `.claude/skills/`, en la raíz del repositorio (convención y listado: `docs/guias/skills.md`). Se aplican en la implementación y sirven de criterio técnico en la revisión y la corrección:
- `.claude/skills/django-ninja-api/` — API con Django Ninja: capas, schemas, controllers, roles y pertenencia, errores, transiciones y concurrencia, endpoints que no se exponen, listados, integraciones y tests. Recursos: `recursos/checklist_endpoint.md` y `recursos/plantilla_modulo.md`.

Una skill no define reglas de dominio ni resuelve P-xx. Ante una diferencia con el padre, con `Estructura_Repositorio_Exoma.md` o con este archivo, prevalecen esos documentos.

## Criterios técnicos derivados
Decisiones técnicas propias del backend. No son decisiones del PO; las reglas de dominio que las condicionan están en `sistema/DECISIONES.md`.
- **D-54 — Franja de Turnos hasta las 20:00, TEMPORAL (2026-12-15, instrucción del usuario, solo para la demo de hoy):**
  - `extracciones.calendario.validar_bloque_turno` acepta de 9:00 a 20:00 (sin el bloque «18:00 pendiente»); `extracciones.services.ULTIMO_BLOQUE = 19:45` (44 franjas por día). `metricas.pestanas`: `BLOQUES_POR_DIA = 44` y `HORAS_AGENDA = range(9, 20)`. El texto de `frontend/src/pages/paciente/Turno.tsx` dice 9 a 20.
  - Seed: los Turnos de los casos con circuito completo pueden caer hasta las 19:45 y el de E25 es a las 19:30.
  - **Restablecer al terminar la demo** a 9–18 (último bloque 17:45, 36 franjas), junto con las pruebas de `extracciones` y los turnos de tarde del seed; el procedimiento está en `DECISIONES.md` (D-54). No toca la franja del retiro de FedEx (`logistica/reglas.py`, V14), que sigue siendo 9–18.
- **D-52 — Estado del Estudio al elegir modalidad (2026-12-14, decisión del usuario):**
  - `gestion_economica.services._elegir_modalidad` saca el Estudio de Creado con `_transicionar_estudio` (registra `CambioDeEstado`): a Por pagar en `registrar_pago_particular` y `_aprobar_pago_mp`; a Pendiente de autorización en `crear_solicitud` y `_registrar_decision_autorizacion_interno`. Desde otro estado no hace nada.
  - Retorno de D-16: `almacen.extraccion.retornos_a_pago` (Por pagar posterior a un Turno sacado). No usar el último cambio a Por pagar a secas: descartaría los pagos anteriores al turno.
  - `HistorialOut.habilitado` sale de `habilitacion_vigente`. La línea de tiempo y la etiqueta del Paciente muestran «Habilitación económica completa»; no es un estado.
  - La bandeja de decisiones de obra social excluye Estudios con Pago o cuya última Solicitud está desistida; en el tablero, ese desistido sin pago queda en «Pago o autorización pendiente».
  - `frontend/src/lib/estados.ts::etiquetaEstado` es la etiqueta derivada del Paciente (Historial y Turno).
  Detalle: `plans/features/gestion_economica/13-modalidad-estado-estudio.md`.
- **D-53 — Recorrido abierto por transportista (2026-12-15, decisión del usuario; P-79 y P-78 abiertos):**
  - `OrdenDelDia.cerrado_en` (migración `logistica/0008`) es una marca, no un estado. Índice único parcial: una Orden sin cerrar por Transportista (`logistica/0009`). La `0008` cierra las Órdenes anteriores al final de su día y deja abierta, por Transportista, la que tiene Muestras en transporte o, si no, la de hoy o la primera futura (la primera futura si la de hoy ya entregó hoy).
  - «Orden en curso» = sin cerrar y con fecha <= hoy. La usan `GET /api/logistica/orden-del-dia` sin `fecha`, `registrar_recogida` y `registrar_llegada` (que la cierra; sin ella, 404). Las tres escrituras (recogida, llegada y cierre) bloquean la fila de la Orden.
  - `verificar_puede_tener_orden` (una por día y una sin cerrar) la usan el armado, antes de llamar a la API de Recorridos, `_persistir_orden_del_dia` y el comando `cargar_orden_del_dia`. El armado informa la Provincia salteada; no hay cola ni reintento: el Administrativo vuelve a usar «Armar órdenes».
  - `POST /api/logistica/admin/ordenes-del-dia/{id}/cerrar` (`CierreOrdenIn`): motivo de al menos 10 caracteres, 409 si ya está cerrada o hay Muestras en transporte. Se registra en `CambioOrdenDelDia` con `despues=[]`; por eso «ajustada» solo cuenta cambios con paradas posteriores.
  - Una Orden **cancelada** (cerrada antes de su fecha, `OrdenDelDia.cancelada`) no figura en el historial, no se puede consultar y no se carga en el almacén. `HechoOrden.fecha_cierre` (migración `almacen/0003`) atribuye las recogidas a la ventana fecha–cierre y el avance muestra los recorridos en curso o cerrados el día de la carga. Después de migrar hay que correr `actualizar_almacen`.
  - `ProvinciaOrdenOut.orden_abierta` expone la Orden sin cerrar de cualquier fecha para que el Administrativo la vea y la cierre. El historial del Transportista lista solo las cerradas.
  - El seed nuevo (`cargar_seed`, 2026-12-15) arma las Órdenes con la API de Recorridos y deja a transp-bsas con el recorrido en curso.
  Detalle: `plans/features/logistica/plan-recorrido-abierto.md`.
- **D-51 — Orden del día con la API de Recorridos (2026-12-14, instrucción del usuario; P-75 provisorio):**
  - `generar_orden_del_dia_de_provincia` separa los Centros con Muestras Listo para retirar en con y sin coordenadas y llama a `optimizar_paradas_para_orden` con `Coordenada(*settings.LABORATORIO_CENTRAL)` como origen y destino, fuera de toda transacción. Guarda con `orden_por_cercania=False` y `optimizacion_simulada` según el adaptador (False con HTTP, True con stub). Sin ningún Centro con coordenadas lanza `CentrosSinCoordenadas` (subclase de `TransicionInvalida`) con sus etiquetas.
  - `armar_ordenes_del_proximo_dia_habil` informa por Provincia `centros_sin_coordenadas` y captura `ErrorDeIntegracion` (log con traza, detalle sin datos técnicos), sin cortar las demás Provincias ni crear la Orden. No hay respaldo por cercanía: `logistica/recorrido.py::ordenar_por_cercania` ya no lo usa ningún flujo (el seed de demo también usa la API desde el 2026-12-14); queda con sus tests como antecedente.
  - `editar_orden_del_dia` rechaza un Centro sin coordenadas con 400 (regla de dominio, CT-O1) y no vuelve a llamar a la API. `orden_del_dia` omite paradas sin coordenadas (defensa para Órdenes anteriores a D-51).
  - Schemas: `ResultadoArmadoProvinciaOut.centros_sin_coordenadas` y `OrdenRevisionOut.optimizacion_simulada`. Alta, edición y `cargar_centros` exigen latitud y longitud (422; antes opcionales, D-45).
  - Frontend: `OrdenesDelDia.tsx` avisa los Centros con Muestras sin coordenadas (enlace a Centros) y no los ofrece para agregar; `MapaElegirPunto` suma campos de latitud y longitud (sin mouse o sin mapa base) y `Centros.tsx` exige el punto; `MapaRecorrido` dibuja el laboratorio como inicio y fin también con la Orden optimizada por el servicio y no muestra «optimizado» en una Orden ajustada.
  - Tests con un doble de la API (`logistica/tests_ordenes.py::RecorridosDePrueba`); prueba manual contra la API HTTP real el 2026-12-14.
  Detalle: `plans/features/logistica/plan-orden-con-api-recorridos.md`.
- **Jerarquías, roll-up y drill-down del tablero y del almacén (2026-12-12, instrucción del usuario; D-41):**
  - Almacén: esquema estrella con jerarquías desnormalizadas en cada dimensión. Fecha (hasta semestre y año, con claves `clave_mes/trimestre/semestre` que no mezclan años), centro (centro → provincia → región INDEC), patología (patología → grupo → familia), estado (estado → etapa → fase), `DimEdad` (rango → grupo) y `DimRol` (rol → tipo) como tablas nuevas. Una dimensión que comparten dos o más hechos es tabla `dw_dim_*`; un atributo de un solo hecho queda como columna degenerada con sus niveles (`medio` → `via`, `cuotas_etiqueta` → `plazo` → `modalidad`). Las clasificaciones de referencia (INDEC, grupos bioquímicos, fases, rangos etarios, ACMG) están en `almacen/jerarquias.py` y son criterio técnico, no del PO.
  - La edad se guarda como rango (no la fecha de nacimiento). «Provincia del Paciente» es la del centro de su primer turno: el core no guarda el domicilio.
  - Migración `almacen/0002_jerarquias_rollup`: vacía el almacén y lo recrea; después hay que correr `actualizar_almacen`.
  - API: `metricas/jerarquias.py` (niveles y selección), `DefGrafico.ejes` en `pestanas.py` y `DESGLOSES` en `desglose.py`. `GET /api/metricas/graficos/{clave}` y `/indicadores/{clave}/desglose` (y los de tarjetas propias) navegan sin guardar; `PUT /graficos/{clave}/nivel` guarda `jerarquia` y `nivel_cat` (reemplaza `dimension`). Un nivel superior se recalcula desde el hecho (medianas y porcentajes no se promedian) y la supresión de menos de 5 casos se aplica después de agregar; las jerarquías clínicas, demográficas o por médico se protegen en todo nivel. La supresión se calcula sobre la jerarquía completa y sus períodos (`privacidad.proteger_jerarquia` / `pestanas.mascara`), no vista por vista (la serie en el tiempo y la vista sin tiempo comparten los totales del período, y la tabla por períodos se verifica por eliminación exacta); en importes y porcentajes decide la cantidad de casos. Una tarjeta filtrada por patología no se desglosa y una filtrada por centro o provincia no se abre por patología (revisor-backend, 2026-12-12). La «provincia del Paciente» es la del centro de su primer turno no cancelado.
  - Frontend: `ControlJerarquia.tsx` (miga de pan, ▲/▼, «Ver por»), clic en categoría, serie o período, y «Ver el detalle» en las tarjetas.
  Detalle: `plans/features/metricas/plan-jerarquias-rollup-drilldown.md` e informe `docs/tableros y visualizaciones/INFORME_TABLERO_ALMACEN.md`.
- **Avisos completos (2026-12-09, instrucción del usuario; D-50):**
  - Textos en `notificaciones/catalogo.py` (eventos y una función por aviso, sin identificadores internos); los emisores lo usan sin cambiar a quién ni cuándo avisan.
  - `Aviso` (migración `notificaciones/0002`) registra `estado` (`enviado`/`fallido`), `clave`, `asunto`, `mensaje`, `correos_copia`, `error` (clase), `intentos` y `fecha_ultimo_intento`. `avisar` siempre registra el resultado y un nuevo intento con una clave fallida actualiza el mismo registro; con `guardar_contenido=False` (credenciales: llevan la contraseña) no guarda el contenido ni se reintenta (se usa el reenvío de credenciales).
  - `reintentar_avisos_fallidos` (tope 5 intentos), comando `reintentar_avisos` y botón `POST /api/simulaciones/avisos` (sin cron, P-68).
  - Aviso de autorización de obra social favorable: `gestion_economica.services._avisar_autorizacion` desde `_registrar_decision_autorizacion_interno` (Solicitud, demanda y flujo viejo), después del commit; próximo paso según D-36/D-38; el rechazo no se avisa.
  - Copia al Tutor del menor (D-50, minoridad al enviar, P-74) en autorización, remuestreos, informe y plazo vencido; excluye el 2FA.
  - Avisos a Paciente y Médico en pedidos separados (`avisar_paciente_y_medico`): el Médico no recibe la copia ni la nota del Tutor. Un reenvío de credenciales exitoso marca `reemplazado` los fallidos anteriores. Envíos después del commit con `robust=True`; sin filas duplicadas si el módulo acepta otra vez una clave ya enviada.
  - «Mis avisos» muestra los avisos del usuario salvo los reemplazados; `AvisoOut.correo_enviado` y `reenviable` marcan «Correo no enviado» sin prometer reintento automático. El almacén del tablero cuenta solo los enviados. La deduplicación del plazo vencido mira solo los enviados.
  Detalle: `plans/features/notificaciones/plan-avisos-completos.md`.
- **D-49 — Órdenes del próximo día hábil (2026-12-09, decisión del usuario):**
  - `logistica.services.proximo_dia_habil` (lunes a viernes, sin feriados de D-42) y `armar_ordenes_del_proximo_dia_habil`, que reutiliza `generar_orden_del_dia_de_provincia` por Provincia con Transportista. Es idempotente: no pisa una Orden existente y una Provincia sin Muestras se informa. Comando `armar_ordenes_del_dia [--desde]` (sin cron, P-68).
  - Administrativo: `GET /api/logistica/admin/ordenes-del-dia`, `POST .../armar` y `PUT .../{id_orden}` (`EdicionOrdenIn`: centros en orden y motivo de al menos 10 caracteres). Editable solo si `fecha > hoy` (si no, 409); 422 si el motivo es corto, no hay cambios, hay repetidos o queda vacía; 400 si hay Centros ajenos a la Provincia o desactivados sin Muestras (`centros_para_orden_del_dia`, regla de dominio, CT-O1). Una Orden ya armada se informa como «ya estaba armada». El registro usa `PROTECT`: una Orden con cambios no se borra. Reemplaza las filas `Recorre` y crea `CambioOrdenDelDia` (`RegistroInmutable`, migración `logistica/0007`) con motivo, usuario y paradas antes y después.
  - Transportista: `orden_del_dia` devuelve 404 para una fecha futura (la ve desde su día, ya fija) y `OrdenDelDiaOut.ajustada_por_laboratorio` indica si tuvo cambios.
  - Frontend: `pages/admin/OrdenesDelDia.tsx` («Órdenes del día» en el menú), con una tarjeta por Provincia (mapa, subir/bajar/quitar, agregar Centro, diálogo con motivo obligatorio y aviso de registro, historial de cambios). `MapaRecorrido` suma `ajustada` («Orden ajustado por el laboratorio»). Se quitó el botón de simulación de la Orden del día por Provincia y fecha (`/api/simulaciones/orden-del-dia`); su test pasó a `logistica/tests_ordenes.py`.
  - Criterios provisorios de P-73 en DECISIONES.
  Detalle: `plans/features/logistica/plan-revision-ordenes-del-dia.md`.

- **D-13 — Conjunto de Hallazgos secundarios (2026-12-07):** al activar, `_simbolos_hallazgos_secundarios_apigen` consulta el catálogo global antes de la transacción y `_incorporar_hallazgos_secundarios` agrega o marca todo el conjunto sin duplicar ni cambiar `agregado_por_medico`. Al desactivar, `_retirar_hallazgos_secundarios` elimina solo H exclusivo y limpia H en R/M, conservando obligatorios y adicionales. La activación es idempotente y repara Estudios históricos; una falla de Apigen impide cambios parciales. La pertenencia se valida antes de consultar Apigen y se vuelve a bloquear el Estudio al escribir. `agregar_genes_adicionales` suma M a H sin duplicar y `asociar_patologias` no sobrescribe M/H existentes; R se deriva de `SeAsocia`. Las proyecciones de obligatorio usan R, mientras que los adicionales visibles son solo M exclusivo. Desactivar no consulta Apigen y eliminar H exclusivo es CT de ESC-67, no P-21. `emitir_presupuesto` conserva la elección del Médico y `EmitirPresupuestoIn` ya no la admite como dato editable. El primer conteo administrativo incluía solo R con R+H una vez; el criterio vigente de precálculo con R∪M se detalla en la entrada siguiente. P-04/P-22 siguen abiertos. Detalle: `plans/features/estudios/plan-hallazgos-secundarios-conjunto.md`.

- **ESC-57 — Precálculo administrativo con adicionales (2026-12-08, instrucción del usuario):** `GET /api/estudios/administrativo` usa `_detalle_genes_precalculo_administrativo` para derivar el R global de `Investiga` + `SeAsocia` y conservar solo su intersección con los Genes presentes en `Incluye`; M sale de `Incluye.agregado_por_medico` y H de `Incluye.es_hallazgo_secundario`, sin consultar Apigen. Esa intersección evita que una asociación global ajena al Estudio infle el precio, pero no repara el catálogo, no certifica integridad y no resuelve cambios históricos o contaminantes que también estén incluidos. Expone una partición sin duplicados: R efectivo, M\R y H\(R∪M), con nombres y cantidades. `cantidad_genes_considerados=|R∪M|` y `cantidad_genes_adicionales_sugerida=max(0, |R∪M|-5)`; `genes` conserva la cantidad R efectivo por compatibilidad. El Administrativo revisa la sugerencia antes de emitir; no cambia la tarifa, la composición clínica ni Presupuestos históricos. H exclusivo no agrega recargo mientras P-04 siga abierto, sin declararlo gratuito; P-22 permanece abierto. Detalle: `plans/features/gestion_economica/12-precalculo-genes-adicionales.md`.
- **Migraciones de Gestión económica (2026-12-08):** `0014_merge_0012_plazo_0013_autorizacion` une las hojas `0012_plazo_renovacion_desistimiento` y `0013_autorizacion_motivo_rechazo_and_more`, originadas en dos ramas `0012` paralelas. No agrega operaciones ni cambia modelos; permite crear la base de tests y deja `makemigrations --check` sin cambios.
- **Listado administrativo con Presupuesto (2026-12-08):** `GET /api/estudios/administrativo?con_presupuesto=true|false` filtra por existencia del Presupuesto con `Exists`/`OuterRef`, sin duplicar Estudios reemitidos. La SPA consulta pendientes con `estado=Creado&con_presupuesto=false` y emitidos a la espera del Paciente con `con_presupuesto=true`, ambos paginados y en tarjetas plegables. Esta selección se combina con la salida R/M/H y no cambia el precálculo.
- **Contratos TypeScript integrados (2026-12-09):** se conservan los contratos previos de Estudios, Logística, Centros, Turnos y decisiones, se suman `EstudioAdministrativoOut`, `RolAltaUsuario`, `AltaUsuarioPayload` y `correo_tutor`. `EmitirPresupuestoPayload` no admite editar Hallazgos secundarios.

- **Tutor del Paciente menor (fase 06, feature 10, 2026-12-08; P-29 provisorio, decisión del usuario del 2026-11-28):**
  - `Paciente.correo_tutor` (migración `pacientes/0004`), sin cuenta, `Persona` ni Rol (D-22). Reglas en `pacientes/tutor.py`:
    - `EDAD_MAYORIA = 18`, espejo en `frontend/src/lib/validaciones.ts`;
    - `es_menor` usa la fecha local del servidor; el día del cumpleaños ya es mayor;
    - `correo_tutor_validado`: obligatorio para el menor, 422 para el mayor;
    - `correos_en_copia` devuelve el correo del Tutor solo mientras el Paciente sea menor.
  - Se valida solo en el alta nueva, después de los 409; con el Paciente existente se ignora. No es único ni choca con `Persona.correo` (no da 409).
  - Las credenciales iniciales y su reenvío van en copia al Tutor del menor. Esto está pendiente de confirmación del usuario.
  - `notificaciones.services.avisar(..., correos_adicionales=())` suma correos sin cuenta sin repetir. Exige al menos un Usuario con correo y registra `Aviso` solo para los Usuarios.
  - El correo del Tutor no sale en `AltaPacienteOut` ni en el log.
  - Frontend: el campo aparece en `AltaPaciente.tsx` cuando la fecha de nacimiento es de un menor.
  Detalle: `plans/features/pacientes/plan-tutor.md`.
- **Orden del día por cercanía (P-26 provisorio, 2026-12-09, decisión del usuario):** **Sustituido en parte por D-51 (2026-12-14):** `generar_orden_del_dia_de_provincia` ya no ordena por cercanía sino con la API de Recorridos; `ordenar_por_cercania` ya no lo usa ningún flujo (tampoco el seed, desde el 2026-12-14) y las Órdenes armadas antes conservan `orden_por_cercania=True`.
  - `extracciones.queries.centros_con_muestras_por_retirar`: solo Centros con Muestras Listo para retirar (activos o desactivados, D-48).
  - `logistica/recorrido.py::ordenar_por_cercania`: vecino más cercano en línea recta (haversine) desde `settings.LABORATORIO_CENTRAL` (`DJANGO_LABORATORIO_LAT/LON`, por defecto La Plata); los Centros sin punto van al final por nombre. Es una estimación local, no el servicio de recorridos.
  - Lo usan `generar_orden_del_dia_de_provincia` (409 si no hay Muestras; desde D-49 lo llama el armado del próximo día hábil) y el seed. Marcan `OrdenDelDia.orden_por_cercania=True` (migración `logistica/0006`); `optimizacion_simulada` queda en null porque no se llama al servicio de recorridos y conserva su significado (true con stub, false con HTTP). El comando `cargar_orden_del_dia` conserva el orden explícito y `--optimizar`.
  - `OrdenDelDiaOut` suma `orden_por_cercania` y `laboratorio_lat/lon`. `MapaRecorrido`, solo con el orden por cercanía, dibuja el laboratorio como inicio y fin y rotula «Orden estimado por cercanía al laboratorio».
  Detalle: `plans/features/logistica/plan-orden-por-cercania.md`.
- **D-48 — Desactivación de Centros (2026-12-09, instrucción del usuario):**
  - `CentroDeExtraccion.fecha_desactivacion` (migración `extracciones/0007`): marca con fecha, no estado. No hay borrado.
  - `POST /api/extracciones/admin/centros/{id}/desactivar` y `/reactivar`, solo Administrativo; repetir la misma acción da 409. Devuelven `CentroAdminOut`.
  - `CentroAdminOut` (listado, alta, edición) suma `activo`, `fecha_desactivacion`, `transportista` (nombre del Transportista de la Provincia, S07/D-33, o null) y `turnos_futuros`. El Paciente sigue recibiendo `CentroOut`, sin el Transportista.
  - Paciente: `queries.centros_activos()` en el listado; disponibilidad y reserva rechazan un Centro desactivado con 400 (`_validar_centro_para_turno`).
  - Orden del día: el comando `cargar_orden_del_dia` usa `queries.centros_para_orden_del_dia`, que excluye los desactivados salvo los que tienen Muestras Listo para retirar; desde D-49 también define qué Centros puede agregar el Administrativo. El armado del próximo día hábil y el seed usan `centros_con_muestras_por_retirar` (ver «Orden del día por cercanía»; el botón de simulación se quitó el 2026-12-09, D-49). Una Orden fijada no cambia.
  - No se cancelan Turnos ni se avisa a nadie; el aviso del Centro se sigue aceptando (P-72 provisorio).
  - Frontend: `pages/admin/Centros.tsx` con columna Transportista («Sin transportista» si falta), marca «Desactivado» y acción Desactivar/Reactivar con `useConfirmar` (indica los turnos reservados que se conservan).
  Detalle: `plans/features/extracciones/plan-baja-centros.md`.
- **Seed del laboratorio (2026-12-15, instrucción del usuario; reemplaza al seed de la demo, a `cargar_demo_metricas` y a `cargar_usuarios_prueba`):**
  - Comando `cargar_seed --base-local` (app `seed`, sin modelos), solo sobre una base local vacía (DEBUG, bandera, base local y sin Pacientes). Se niega si no, y termina con error si algún paso de la segunda fase falló.
  - **Qué carga:** catálogos, los seis Centros con las coordenadas de `docs/cordenadasCentros.txt`, una cuenta por rol (`medico-01/02`, `admin-01`, `gerente-01`, `director-01`, `bioinf-01`, `transp-cba`, `transp-bsas`) y los casos E01–E46 de `docs/seed-laboratorio-genetica.md` (`seed/casos.py`), un Estudio por caso, con `paciente-NN` igual al número del caso. No hay historia para el tablero: lo que muestra la Dirección sale de estos casos.
  - **Dos fases:** (1) dentro de la transacción, `seed/constructor.py` escribe directo con fechas pasadas coherentes y reutiliza las piezas del core (RegistroFinanciero, CSV y Autorización del Ministerio, datos crudos, PDF del informe); (2) después del commit, `seed/flujos.py` usa **los servicios del core con el usuario que corresponde** para todo lo que toca un módulo externo: Solicitudes de obra social y su decisión, reclamos con PDF, lote de cupones, Órdenes del día (API de Recorridos) y recogida de transp-bsas; `seed/externos.py` programa el retiro de FedEx y manda los avisos. Antes de la transacción lee de Apigen (Genes, Hallazgos, variantes), de Obras sociales (IOMA, cobertura total, y una del 75 %) y confirma los Síntomas en SNOMED. Sin API: Ministerio, Facility y bot de mensajería usan el simulador interno.
  - **Alcanzable por el core:** un único lote abierto (9 Muestras, se completa con la llegada de E30), los de Pompe cumplen D-08 con la edad medida a la fecha de llegada de cada Muestra, y los lotes cerrados salen de 10 Muestras o de Pompe urgente. Los Presupuestos usan la tarifa del core (USD 500 hasta 5 Genes, USD 30 por Gen adicional) y el plazo de D-40/D-43 (2 días); donde el documento del seed difiere (30 + 15 días, 3 Genes, 3 ml), rige el core. La tabla de equivalencias está en `docs/seed/GUIA_SEED.md`.
  - **Avisos:** a alias de la casilla de prueba del grupo; claves `seed-<marca>-…`. El aviso de autorización del core se parchea en la carga para que su clave lleve la marca (si no, el módulo de Avisos rechaza la clave `autorizacion-<id>` de cargas anteriores, P-56).
  - **Marcas locales que quedan:** los lotes con retiro de FedEx ya cumplido (E42, E43) tienen id local y `retiro_fedex_simulado=True`, porque FedEx no programa fechas pasadas.
  - **Catálogo clínico:** `seed/catalogo_clinico.json`, con SCTID confirmados en SNOMED; la asociación de cada Síntoma con su Patología es propuesta de trabajo, pendiente de validar por el equipo médico (P-28, P-33).
  - **Contraseña:** valor de prueba en `seed/datos.py`; las cuentas están en `docs/seed/CREDENCIALES.md`.
  Guía: `docs/seed/GUIA_SEED.md`. Cada carga crea datos nuevos en los módulos externos (Obras sociales, Cupones, FedEx, Avisos).
- **D-47 — Alta de usuarios internos (2026-12-08, instrucción del usuario):**
  - `POST /api/usuarios/registro/usuario` (`AltaUsuarioIn`), solo para el Administrativo. Roles: Gerente médico, Transportista, Bioinformático y Director/a; cualquier otro rol da 422 en el schema y `DatosInvalidos` en el servicio (`usuarios.services.registrar_usuario_interno`).
  - Para todos: `debe_cambiar_contrasena=True`, la contraseña se valida con `AUTH_PASSWORD_VALIDATORS` y no se envía por correo. Login o email repetido da 409 con mensaje único.
  - La Provincia (bloqueada con `select_for_update`) es obligatoria solo para el Transportista y se rechaza para los demás roles (422). Provincia inexistente: 404; ocupada: 409.
  - `registrar_transportista` y `POST /registro/transportista` (D-33) se conservan y delegan en el servicio nuevo.
  - El Administrativo no crea Administrativos: se crean con el superusuario de Django o con `cargar_seed` en desarrollo.
  - Frontend: `pages/admin/AltaUsuario.tsx` («Alta de usuario» en el menú). `/admin/transportistas/alta` redirige ahí. La pantalla advierte que el Módulo de cupones admite un solo gerente (P-70).
  Detalle: `plans/features/usuarios/plan-alta-usuarios.md`.
- **Recorrido completo para la demo (2026-12-08, instrucción del usuario):**
  - **D-44, Facility:**
    - Servicios del Administrativo en `logistica/services.py`: `marcar_lote_en_viaje` (exige un retiro programado y no consulta a FedEx; comparte `_pasar_lote_a_en_viaje` con el comando), `marcar_lote_en_secuenciacion` y `registrar_datos_recibidos`, que delega en `resultados.services.recibir_datos_crudos`.
    - Transiciones nuevas: En viaje → Siendo procesado, y en la Muestra EN_VIAJE_FACILITY → PROCESANDO_FACILITY.
    - Etapa de lote `en_secuenciacion` (filtro, schema y resumen).
    - Endpoints bajo `/api/logistica/sample-sets/{id}/(en-viaje|en-secuenciacion|estudios)` y `/api/logistica/estudios/{id}/(datos-recibidos|muestra-inutilizable)`.
    - No dependen del interruptor de simulaciones.
  - **D-46, Muestra inutilizable:**
    - Marca `Muestra.fecha_inutilizable` (migración `extracciones/0006`). La Muestra marcada no avanza con el lote.
    - `remuestreo_habilitado` también vale para un Estudio en «Siendo procesado» cuya última Muestra está marcada. La reserva lo pasa a Turno sacado (borde nuevo Siendo procesado → Turno sacado).
    - Aviso «Remuestreo» al Paciente y al Médico después del commit.
  - **D-45, Centros:**
    - `CentroDeExtraccion.nombre` (los existentes toman su ubicación) y `etiqueta` para las pantallas y documentos.
    - Alta y edición del Administrativo en `/api/extracciones/admin/centros` y lista de Provincias en `/admin/provincias`. No hay borrado; desde D-48 hay desactivación (ver abajo).
    - Comando `cargar_centros <archivo.json>`: todo o nada, idempotente, rechaza la plantilla `extracciones/datos/centros.plantilla.json`.
    - `CentroOut` suma `nombre` e `id_provincia`.
  - **Simulaciones de la demo:**
    - `settings.SIMULACIONES_DEMO` (`DJANGO_SIMULACIONES_DEMO`, por defecto igual a `DEBUG`). Con el interruptor apagado, los endpoints responden 404 (`config/simulaciones.py`).
    - Módulo `simulaciones` con `POST /api/simulaciones/(inasistencias|retiros-fedex|autorizaciones-ministerio|plazos-vencidos|feriados)`, que comparten servicio con los comandos (`avisar_plazos_vencidos` y `reintentar_autorizaciones_ministerio`). El botón `orden-del-dia` se quitó el 2026-12-09 (D-49): las Órdenes se arman y revisan en «Órdenes del día». El botón de FedEx usa `consultar_retiros_fedex`, que recorre los mismos lotes que el comando y llama a la misma `actualizar_retiro_fedex`.
    - Aviso del Centro: `/api/extracciones/simulacion/turnos-sin-aviso` y `/turnos/{id}/aviso-centro`.
    - Rol Administrativo. No resuelve P-02, P-10, P-16, P-26 ni P-68.
  - **ESC-58:** `validar_cupon_para_canje` consulta `validar_para_canje` del Módulo de cupones. Si no es válido, 400 con el motivo del Módulo; si el Módulo no responde, 503 sin validar con los datos locales.

  Detalle en `plans/features/logistica/plan-etapas-facility.md`, `plans/features/extracciones/plan-alta-centros.md`, `plans/features/simulaciones/plan-botones-demo.md` y `plans/features/gestion_economica/11-cupon-segun-modulo.md`.

- **D-43 — Plazo de pago vencido (2026-12-08, instrucción del usuario):**
  - `Presupuesto.fecha_renovacion_plazo` y `fecha_desistimiento` (migración `gestion_economica/0012`). Desistir es una marca, no un estado: no cambia `Estudio.estado` ni borra nada.
  - `calcular_plazo_pago` suma la renovación a las fechas de referencia y devuelve `puede_renovar`, `renovado` y `desistido`. `validar_plazo_pago` también rechaza un Estudio desistido (tarjeta y preferencia de Mercado Pago). `crear_solicitud`, `cargar_reclamo`, `autorizar_solicitud` y `registrar_decision_autorizacion` (flujo viejo, P-57) rechazan un Estudio desistido; renovar, desistir y el aviso solo aplican en `ESTADOS_PAGABLES`; desistir bloquea el Estudio y después el Presupuesto, en el mismo orden que los pagos. `_aprobar_pago_mp` no crea Pago si el Paciente desistió y lo deja en el log para gestión manual.
  - `POST /api/gestion-economica/presupuestos/{id_estudio}/plazo/renovacion` y `.../desistimiento`, solo el Paciente dueño (ajeno: 404), con el plazo vencido (si no: 409). Devuelven `PresupuestoOut`, que suma `puede_renovar_plazo`, `plazo_renovado`, `desistido` y `fecha_desistimiento`.
  - Aviso `Plazo de pago vencido` al Paciente con `notificaciones.services.avisar` después del commit: uno por Estudio y por vencimiento (no se repite si ya hay uno enviado después de ese vencimiento). Lo emiten `obtener_presupuesto` y el comando `avisar_plazos_vencidos` (simulación, no cron; P-68). Si el correo falla, la lectura no falla y se reintenta.
  Detalle: `plans/features/gestion_economica/10-plazo-pago-vencido.md`.
- **D-42 — Feriados y mapa de Centros (2026-12-07, instrucción del usuario):**
  - Integración `feriados` (http por defecto, archivo público sin clave): `holidays-<año>-es.json` de argentina.gob.ar; un 404 es «año no publicado». El stub no inventa feriados y los tests lo fuerzan.
  - Copia local por año en `extracciones.CalendarioFeriados` (migración `extracciones/0005`), renovada cada 24 h; tras una falla espera 1 h. `extracciones/calendario.py` decide: bloquean inamovible, trasladable y turístico; `DJANGO_FERIADOS` suma fechas; sin datos del año se permite y se registra en el log.
  - Las consultas al sitio van fuera de las transacciones: `reservar_turno` (después de verificar el rol y que el turno sea futuro) y el ETL del almacén preparan la copia antes y adentro usan la copia local. Un pedido de usuario solo descarga el año actual y el siguiente (`anios_consultables`); el ETL prepara todos los años del período del tablero. Una respuesta sin fechas reconocibles es un error de formato y no pisa la copia; un resultado simulado tampoco pisa una copia real. `cargar_orden_del_dia` consulta el calendario si no se pasa `--feriado`. Comando `actualizar_feriados`.
  - `GET /api/extracciones/feriados?desde&hasta` (Paciente, máximo 400 días) alimenta el calendario de la pantalla. `CentroOut` expone `lat/lon` opcionales para el mapa de Centros (anulables en la salida; obligatorios al cargar desde D-51) (`components/extracciones/MapaCentros.tsx`, Leaflet/OSM); P-27 sigue abierto y no se geocodifica. Feriados provinciales y turnos ya reservados: P-63.
  Detalle: `plans/features/extracciones/plan-feriados-y-mapa-centros.md`.
- **D-33 — Transportista y credenciales (2026-12-06):** `POST /api/usuarios/registro/transportista` solo para Administrativo crea Persona + Usuario con rol Transportista y `debe_cambiar_contrasena=True`, asignándole una Provincia libre. No se envían credenciales a Transportistas. `GET /api/usuarios/provincias/disponibles` lista solo Provincias libres. El Paciente recibe por correo DNI y contraseña inicial tras el commit; el aviso usa `credenciales-paciente-{id_usuario}` y `id_estudio=None`. Avisos `200/202` significa aceptado, no entrega garantizada. Detalle: `plans/features/usuarios/plan-credenciales-paciente-y-alta-transportista.md`.
- **D-32 — Búsqueda del Paciente en Alta Estudio (2026-12-05):** `pacientes_visibles` incluye al Médico del alta (`id_medico_alta`) además de los Pacientes con Estudios solicitados por el actor, con `.distinct()`. `GET /api/pacientes?buscar=` admite DNI, nombre, apellido y nombre completo anotado con `Concat`, normalizando espacios y sin perder el AND de pertenencia. La UI ofrece búsquedas independientes por texto y DNI que se limpian mutuamente al editar; seleccionar completa ambas. No muestra IDs ni la etiqueta redundante «Obligatorio» en Patologías incluidas. Detalle: `plans/features/estudios/plan-busqueda-paciente-por-nombre.md`.
- **D-31 — Validación clínica y autoinclusión (2026-12-04):** `_sugerencia_cdss` devuelve solo Patologías que cumplen V01 por sus propias relaciones `se_caracteriza` y que también sugiere el CDSS, limitadas a las cinco de D-01. Con varias, el servidor las incorpora todas aunque el cliente envíe un subconjunto; una explícita ajena se rechaza. La sospecha Clínica sin Síntomas se rechaza en altas nuevas; la selección de un Paciente existente y la exención familiar P-01 se conservan. La intersección vacía mantiene el bloqueo provisorio P-19. Alta Estudio lista/agrega solo D-01. Detalle: `plans/features/pacientes/plan-validacion-clinica-autoinclusion.md`.
- **HTTP real (2026-12-04):** SNOMED (`fiebre`), CDSS (`247398009` → FABRY) y Apigen (cinco Patologías y búsqueda por prefijo) respondieron con `simulado=False`. Las claves locales no se copian a código, planes ni salidas; `.env.example` solo documenta nombres y URLs públicas.
- **D-30 — Patologías y acceso clínico del Paciente (corrección del profesor, 2026-12-12):** Alta Paciente autoincluye V01 local ∩ CDSS ∩ D-01 y suma Patologías manuales válidas sin duplicados, sin consultar Apigen. La vista previa no expone `genes_obligatorios`. `DiagnosticoPresuntivoGen` queda solo como dato histórico, sin backfill ni nuevas escrituras. `preconfiguracion_estudio` devuelve todas las Patologías y obtiene sus Genes con Apigen; `dar_alta_estudio` revalida presuntivas y nuevas antes de la transacción, sin exigir instantánea y sin reconsultar CDSS. R/M/H y la reconciliación `get_or_create` se conservan. El selector de Estudio filtra IDs incluidos; Alta Paciente conserva manuales al cambiar Síntomas. `Paciente.id_medico_alta` permite la primera precarga; después, el acceso exige ser médico del alta o haber solicitado un Estudio del Paciente, sin resolver P-43. La asociación posterior es aditiva, sin retiro (P-21). La demo no crea instantáneas nuevas. Detalle: `plans/features/pacientes/plan-selector-patologias-y-apigen-estudio.md`.
- **Tablero de la Dirección (D-41, 2026-12-05, instrucción del usuario):**
  - App `metricas`, de solo lectura salvo la configuración propia del Director/a (`PreferenciaTablero`, migración `metricas/0001`: métricas fijadas en Inicio, período por defecto y umbrales de las alertas). Endpoints `GET /api/metricas/pestanas/{pestana}`, `GET /api/metricas/resumen` y `GET/PUT /api/metricas/inicio`, todos con `requiere_rol(DIRECTOR)`. El rol `Director/a del laboratorio` se suma a `usuarios.roles.ROLES` (migración `usuarios/0004_rol_director`, que actualiza la restricción del catálogo) y se siembra con `cargar_datos_iniciales`; el usuario local de prueba es `director_test`.
  - Las respuestas son genéricas (indicadores y gráficos con tipo, series y datos) y ya vienen agregadas. Cada métrica tiene una clave estable en `metricas/catalogo.py`; un test verifica que cada pestaña devuelva exactamente sus claves y que ningún texto muestre identificadores internos.
  - Privacidad (CT): los conteos de Estudios o Pacientes cruzados con un atributo clínico, demográfico o con el médico se ocultan con menos de 5 casos, con supresión complementaria (`metricas/privacidad.py`), antes de responder o exportar. Las tasas clínicas también se ocultan si el numerador o su complemento tiene de 1 a 4 casos, y los tiempos (mediana y p90) calculados sobre menos de 5 casos. No se exponen IDs, nombres de Pacientes ni filas individuales; el rol no accede a Informes, variantes por Estudio, datos crudos ni Familiogramas (D-26).
  - La «próxima acción» (`almacen/proxima_accion.py`) es una condición derivada, no un estado: usa el corte de D-28/D-16 para la habilitación vigente y deja en «Sin determinar» lo que los datos no permiten decidir.
  - Lo no medible se devuelve rotulado: tramos administrativos y flujo entre estados (desde D-52 se registran Creado → Por pagar y Pendiente de autorización, pero los datos anteriores no los tienen y el tablero todavía no los mide), En viaje → Siendo procesado (P-03), tasa por obra social (las decisiones Rechazadas no guardan la obra social) y fallos de integración (no hay registro persistente).
  - Dinero recaudado: una sola fuente (`Pago`), en USD, neto de cupones (el Pago particular con cupón guarda el bruto; el de Mercado Pago, el neto). No se estima la cobertura de la obra social (P-06).
  - Proyecciones (`metricas/proyecciones.py`): tendencia lineal por mínimos cuadrados con banda de ±1 desvío, solo con 4 o más períodos con datos; el mes en curso no entra en el ajuste. Se rotulan como estimaciones, no metas ni compromisos.
  - Datos de ejemplo: el generador de historia (`cargar_demo_metricas`) se eliminó el 2026-12-15; el tablero lee lo que cargue `cargar_seed` (`actualizar_almacen` corre al final de la carga).
  - Frontend: `components/ui/shadcn/chart.tsx` generado con la CLI (ajustes: import de `cn` y selector oscuro `[data-theme=dark]`), paleta `--chart-1..6` en `styles/shadcn-theme.css` para los tres temas, componentes en `components/metricas/` y página `pages/director/Tablero.tsx` con carga diferida.

  - **Almacén de datos (2026-12-06, instrucción del usuario):**
    - El tablero no lee la base operativa. Lee la app `almacen`, que tiene un esquema estrella con dimensiones de fecha, patología, centro, personal y estado; hechos por Estudio, Paciente, Pago, Turno, Muestra, lote, etc.; agregados diarios; y el registro de cargas en `dw_carga`.
    - El ETL `almacen/etl.py` reemplaza todas las tablas `dw_*` en una transacción. Corre con el comando `actualizar_almacen`, con el botón «Actualizar datos» o en el primer uso.
    - La «próxima acción» (`almacen/proxima_accion.py`) y las antigüedades se calculan a la fecha de la carga, que la UI muestra como «Datos al …».
    - Base aparte opcional con `ALMACEN_DATABASE_URL` (`almacen/router.py`).
    - Niveles de agregación: tiempo (día, semana, mes, trimestre, año, sobre `DimFecha`, entre 1 y 400 períodos) y categoría (centro → provincia, estado → etapa, médico → especialidad, total → medio de pago).
      - Se eligen por pestaña (`?nivel=`) y por gráfico (`PUT /api/metricas/graficos/{clave}/nivel`, guardado en `PreferenciaTablero.niveles`).
      - La supresión se aplica después de agregar.
    - Los hechos no guardan datos identificatorios de Pacientes. Síntomas, diagnósticos presuntivos y variantes no llevan clave de Paciente ni de Estudio.
    - Diseño vigente: `docs/tableros y visualizaciones/INFORME_TABLERO_ALMACEN.md` y `almacen_explicado.html` (`almacen_de_datos.md` es antecedente).

  - **Visualización y preferencias (2026-12-06, instrucción del usuario):**
    - El servidor fija el tipo (`pestanas._forma_visual`): las series temporales (eje período, y también día de la semana y hora del día con `DefGrafico.temporal`) van en línea de tiempo; las distribuciones de partes excluyentes de un total (`DefGrafico.distribucion`) con hasta 5 categorías van en dona o torta, a elección del Director/a por gráfico (`niveles.circular`), y con más de 5, en treemap. Tablas y proyecciones conservan su forma.
    - `PreferenciaTablero.ocultos` (métricas desactivadas por pestaña, `PUT /api/metricas/preferencias/visibilidad`) y `niveles_pestana` (nivel de tiempo por pestaña, `PUT /api/metricas/preferencias/nivel-pestana`; si no vale para el período se usa el automático). El período elegido en el selector queda como período por defecto. Todo persiste entre sesiones. En la UI: menú «Personalizar pestaña» con casillas y acción «Ocultar» en cada tarjeta. Ocultar no quita la métrica de Inicio: si está fijada, el backend la sigue calculando y la pestaña la filtra.
    - Tarjetas personalizadas (`TarjetaPersonalizada`, `metricas/tarjetas.py`, `/api/metricas/tarjetas`): hasta 8 por Director/a, solo las propias (ajena: 404). Medidas del almacén con un filtro opcional; se guarda solo la configuración y cada lectura recalcula. Privacidad: un solo filtro; la patología no admite período fijo propio; su línea usa mes, trimestre o año y toma la columna de la tabla períodos × patologías protegida con `pestanas.mascara` (como `clinica.evolucion`), y su número sale del desglose de todas las patologías con `pestanas.mascara` (como «Estudios por patología»); número y variación ocultos con 1 a 4 casos; umbral fijo. Ver la anotación de D-41 en `DECISIONES.md`.
  Detalle en `plans/features/metricas/plan-tablero-director.md`.
- **Frontend:** la tecnología (React + Vite) la fija el padre (§2 y `Estructura_Repositorio_Exoma.md`). Para el backend implica una API JSON bajo `/api/` consumida por una SPA separada, escrita en TypeScript; la librería de interfaz se describe en «Frontend UI».
- **Frontend UI: shadcn/ui + Tailwind v4 (2026-12-04, instrucción del usuario):**
  - Los componentes de shadcn (Radix) se generan con su CLI en `frontend/src/components/ui/shadcn/` (`components.json`) y no se editan a mano, salvo tres ajustes de integración registrados: import de `cn` desde `@/lib/utils` en todos (la CLI generó una ruta inválida), `sonner.tsx` toma el tema de `hooks/usePreferencias` en lugar de `next-themes` y `calendar.tsx` muestra los meses en es-AR. Si se regeneran con la CLI hay que repetirlos. Las páginas usan los primitivos de `frontend/src/components/ui/`, que los envuelven con la misma API de antes.
  - Tailwind v4 se carga sin preflight (`@tailwindcss/vite`, `styles/shadcn-theme.css`); `tokens.css` queda en la capa `legacy`. Las variables de shadcn se derivan de los tokens de GenomIT (D-29), así que valen los temas claro, oscuro y de contraste alto.
  - En las páginas no se usan controles nativos (`<select>`, fecha, hora, casillas, `window.confirm`) ni modales armados a mano. Las acciones irreversibles se confirman con `useConfirmar` y el resultado se avisa con un toast.
  - Inicio por rol en `frontend/src/routes/inicio.ts`: el logo del Header lleva al inicio del rol (decisión del usuario: la pantalla principal actual de cada rol), `/` redirige ahí y las rutas inexistentes muestran una 404.
  - Las reglas de usabilidad (Nielsen y Mandel) y el checklist están en `.claude/skills/exoma-ux-ui/SKILL.md` §2.7. No hay cambios de backend.

  Detalle en `plans/features/frontend/plan-ui-shadcn-ux.md`.
- **Integraciones:** cada API externa tiene un cliente HTTP y un stub intercambiables, que se eligen con `INTEGRACION_<API>_MODO`. Las claves solo las usa el backend. Instrucción del usuario del 2026-11-07; el detalle está en `docs/guias/integraciones.md`.
- **Base de datos:** no se ejecuta `migrate` contra la base PostgreSQL compartida sin aviso del equipo.
- **Efectos externos en Logística (2026-12-02; precisiones Ministerio y FedEx 2026-12-03):** FedEx y Ministerio se invocan fuera de la transacción local, tras validar los datos. Al persistir se rechequean idempotencia y retiro único. Si el guardado local falla, se registra el identificador externo para revisión; no se presenta el rollback como si el recurso externo no existiera. En FedEx, `fecha_hora_retiro_fedex` se persiste antes de llamar al proveedor como marca técnica de solicitud iniciada: si no hay `id_retiro_fedex` pero sí esa marca, la solicitud queda pendiente de conciliación y no se vuelve a emitir; la UI no vuelve a mostrar el formulario. En Ministerio, el CSV persistido marca una solicitud iniciada: ante falla de registro local con respuesta ya obtenida, se conservan la marca y la respuesta en storage para conciliar sin reenviar; ante timeout, red, 5xx u otra excepción cuyo resultado sea incierto, se conserva la marca y no se reenvía automáticamente. Solo se libera la marca de Ministerio ante una falla que garantice que no hubo emisión (rechazo explícito del proveedor o error de validación local antes de enviar). Los contratos TypeScript de Logística se sincronizan con `logistica/schemas.py`.
- **Seguimiento Facility del Administrativo (2026-12-03):** `Admin_Envios` muestra cuatro cantidades globales de Estudios, calculadas con el listado administrativo existente filtrado por los valores N-01 de `EstadoEstudio`, con `por_pagina=1` y `count` independiente de la página. Es presentación de solo lectura: no agrega actividades de bandeja, datos clínicos, acciones administrativas ni E13→E14 (P-03). **Sustituido en parte por D-44 (2026-12-08):** la misma pantalla ahora registra «Muestra en viaje», «Secuenciación», «Datos recibidos» y «Muestra inutilizable».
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
  - Comandos de simulación: `cargar_orden_del_dia` (P-26), `consultar_retiros_fedex` (D-24: «retirado» cuando llega la fecha) y `reintentar_autorizaciones_ministerio` (zona 17). No son cron/Celery; la optimización solo se ejecuta con `--optimizar` antes de crear la Orden (v1.17), sin resolver P-26.
  - Continuidad de FedEx (2026-12-03, CT): `consultar_retiros_fedex` informa errores de integración e inesperados por lote en `stderr` y procesa los restantes; al final eleva `CommandError` si hubo alguno. El detalle de una excepción inesperada queda en el log, no en la salida. `reintentar_autorizaciones_ministerio` informa «Lotes seleccionados para reintento», no autorizaciones exitosas.
  - Contratos y concurrencia (2026-12-03, CT): `ContratosNinjaTypeScriptTests` compara el OpenAPI real con las interfaces TypeScript (snake_case, Decimal como string y paginación `{items,count}`). Las cuatro pruebas de concurrencia se ejecutaron en PostgreSQL desechable con toda Logística en 53 OK/0 skips; SQLite conserva cuatro skips explícitos. Un reintento con nueva emisión de Ministerio solo se prueba con falla garantizada sin emisión, nunca con timeout.
  - Mapa y recorridos (2026-12-03, CT; P-11/P-26/P-27 abiertos): `CentroDeExtraccion.lat/lon` son un par opcional validado (**desde D-51, 2026-12-14, obligatorio en el alta, la edición y `cargar_centros`**; el modelo y las salidas siguen anulables por los Centros anteriores), nunca derivado de `ubicacion` ni geocodificado. `cargar_orden_del_dia --optimizar` exige coordenadas explícitas de origen/destino y de todas las paradas, invoca el proveedor fuera de la transacción y solo después persiste posiciones; una falla no crea ni modifica la Orden. `optimizacion_simulada` es null si no se aplicó, true con stub y false con HTTP. Los GET no vuelven a optimizar. La identidad se conserva por `Recorre.id` y ocurrencias por coordenada, incluidos duplicados. Leaflet muestra solo puntos conocidos y secuencia esquemática, sin geometría vial, distancia, duración, ETA, GPS ni asociación con FedEx.
  - Historial del Transportista (2026-12-04, CT; P-54 abierto; modificado por D-53 el 2026-12-15): `GET /api/logistica/historial`, solo Transportista y paginado, devuelve sus Órdenes del día cerradas y no canceladas (más reciente primero) con los Centros en orden, las Muestras que recogió desde la fecha de la Orden hasta su cierre y cuántas tienen `fecha_llegada_central`. No hay estado de «recorrido completado» ni vista de detalle.
  - Textos de la interfaz (2026-12-04, instrucción del usuario): ninguna pantalla muestra identificadores internos (P-xx, D-xx, ESC-xx, CT, zonas del Análisis), notas de diseño de las maquetas ni datos de ejemplo. Los pendientes se citan solo en comentarios del código; la pantalla explica el comportamiento real con lenguaje de uso.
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
- **Cupones y SNOMED en el catálogo (2026-11-25):**
  - El Módulo de cupones (Grupo 4) es la fuente del estado del cupón; la tabla `Cupon` es su reflejo local. Los IDs que se envían son los internos del core: gerente y médico = `id_usuario`, paciente = `id_paciente`. El contrato permite un solo gerente por grupo.
  - Los errores de negocio de la API (400, 403 por otro gerente, 404, 409) llegan como errores de dominio con el mensaje de la API; 401, 5xx y timeouts siguen siendo errores de integración. Las escrituras no se reintentan.
  - El listado ya viene paginado por la API (`limit`/`offset`): no se vuelve a paginar. La sincronización no cambia al gerente dueño y trae médico y paciente.
  - El cupón asignado al Paciente se sincroniza desde la API al consultarlo; si la API no responde, se muestra lo último sincronizado.
  - En el pago con cupón, el canje en la API es lo último dentro de la transacción: si falla, el pago local se revierte. El monto por cuota se calcula sobre el importe con descuento.
  - Padrón de Pacientes (`GET /api/pacientes` y `/{id}`): el Administrativo ve todos; el Médico tratante ve los Pacientes que él dio de alta (`id_medico_alta`) o con al menos un Estudio que él solicitó (D-32), incluidos propios sin Estudio; el resto de los roles recibe 403, y un Paciente ajeno, 404. La asignación de un cupón, el detalle y la Información familiar/Familiograma usan el mismo alcance. No se abre el padrón general ni se resuelve P-43.
  - El buscador SNOMED (`GET /api/sintomas/`) admite al Gerente médico. Al configurar el catálogo, cada SCTID que falta localmente se vuelve a buscar en SNOMED y solo se registra si SNOMED lo confirma; se guardan el término preferido y la publicación de SNOMED (P-33).

  Detalle en `plans/features/integraciones/plan-cupones-y-snomed-reales.md`.
- **Chatbot de pacientes (2026-11-25):**
  - `POST /api/chatbot/` (router en `notificaciones`) solo para el Paciente con sesión: ESC-34 no exige sesión y ningún documento da acceso a otros roles ni al Tutor.
  - Se envía solo el texto del Paciente y el `conversacion_id` (contrato §7.2). La conversación no se guarda en el core (zona 23) y no hay derivación a una persona (zona 29).
  - 429: un único reintento después de `Retry-After`, con un máximo de 10 s; si se repite, 429 con mensaje propio. 503: el `detail` del servicio tal cual. 401, 5xx y timeout: error de integración genérico.
  - En el frontend es una burbuja flotante abajo a la derecha, solo para el Paciente (`components/chatbot/ChatbotFlotante.tsx`, montada en el Shell). La ventana no es modal y la conversación se conserva al navegar entre páginas. Un aviso siempre visible indica que es un asistente automático, que no reemplaza al médico y que no hay que escribir datos personales (contrato §7.2 y §7.5).

  Detalle en `plans/features/notificaciones/plan-chatbot-pacientes.md`.
- **Mercado Pago (2026-11-25):**
  - Con `MERCADOPAGO_ACCESS_TOKEN` se usa la API real; sin token, un checkout simulado que vuelve a la app como pago aprobado.
  - La preferencia solo se crea para un Estudio del Paciente en Por pagar o Creado, con Presupuesto y sin Pago previo (V04, ESC-12). Cada preferencia tiene un `external_reference` único («<id_estudio>:<token>», migración `0007`) y se registra la que se pagó, no la más reciente. Se verifica que el monto cobrado coincida.
  - El retorno (Paciente con sesión) y el webhook aplican las mismas reglas: pertenencia, estado y pago único. Un cobro sobre un Estudio ya pagado o con otro monto no crea Pago y queda en el log para gestión manual, sin devolución automática. El puente público `/retorno` solo redirige.
  - Webhook: con `MERCADOPAGO_WEBHOOK_SECRET`, la firma (manifiesto `id;request-id;ts`) es obligatoria. El `external_reference` se toma solo de la API de MP.
  - **Excepción al criterio de cupones:** en el pago con MP el dinero ya se cobró. Por eso, si falla el canje del cupón, el Pago no se revierte; el error queda en el log.

  Detalle en `plans/features/gestion_economica/plan-mercadopago-real.md`.
- **Pacientes (fase 06, 2026-11-28):**
  - El alta (`POST /api/pacientes/`, solo Médico tratante) crea Persona, Usuario con rol Paciente y Paciente en una transacción (201). El `login` es el DNI y la contraseña inicial es aleatoria (`debe_cambiar_contrasena=True`); no se devuelve ni se registra en el log.
  - Si el DNI ya corresponde a un Paciente, el alta lo selecciona sin duplicarlo (200): devuelve solo sus datos de identificación (id, DNI, nombre, apellido) y no modifica ni sus datos ni su cuenta. P-43 y la privacidad (zona 25) siguen abiertas.
  - Un DNI, correo o login que choca con una persona o cuenta que no es Paciente devuelve 409 con un mensaje único, sin datos del existente.
  - Los datos obligatorios faltantes devuelven 422 con `detail` en texto (ESC-36), emitido por el servicio. Corrección 2026-12-12 (instrucción del usuario): el servicio junta todos los errores de campo de una vez y el 422 suma `errores` (`{campo del payload: mensaje}` vía `DatosInvalidos(campos=...)`); la SPA muestra cada mensaje junto a su input y reserva el aviso general para lo que no tiene campo (p. ej. el 409, con mensaje único por privacidad). El DNI admite teclear hasta 8 dígitos en el frontend (`LARGO.dni`); el backend conserva solo dígitos y hasta 20 caracteres, porque el formato del DNI sigue sin documentar.
  - `tipo_sospecha` sigue como `CharField`; sus valores válidos son «Clínica» y «Familiar».
  - El rol Paciente debe estar sembrado (`cargar_datos_iniciales`); si falta, el alta devuelve 400 «El rol Paciente no está configurado.».

  Detalle en `plans/features/pacientes/plan-alta-paciente.md`.
- **Pacientes, Patología sospechada (fase 06, feature 3, 2026-11-30):**
  - `POST /api/pacientes/patologias-sugeridas/` (Médico tratante) es una vista previa: consulta al CDSS con los Síntomas y no escribe nada. Estados: `una`, `varias`, `sin_coincidencias` y `no_compatible`; `puede_continuar` es verdadero con `una` o `varias` (P-19 provisorio, decisión del usuario del 2026-11-28; P-19 sigue abierto).
  - El alta (`POST /api/pacientes/`) recalcula la intersección D-31 y autoincluye todas las coincidencias, aunque el cliente omita alguna; una Patología explícita ajena, «no compatible» o sin coincidencias: 400. CDSS caído: 503, sin alta. Se guarda en `DiagnosticoPresuntivo` en la misma transacción. La antigua regla «varias sin elegir: 422» quedó sustituida por D-31.
  - Sin Síntomas no se consulta al CDSS (P-01 provisorio) y enviar `patologias` da 422. Con el Paciente existente no se consulta nada.
  - `Patologia` no tiene código del CDSS: se relaciona por nombre normalizado, con el código como palabra del nombre y el alias `mps1`; ante ambigüedad no se elige ninguna. Las sugeridas fuera del catálogo se descartan (CA-01). No se reenvía el `mensaje` del CDSS ni se expone la estrategia (P-28).
  - ESC-51 y ESC-52 siguen no ejecutables por el bloqueo de P-19.

  Detalle en `plans/features/pacientes/plan-patologia-sospechada.md`.

  - **Información familiar y Familiograma (fase 06, features 7 y 8, 2026-12-01):**
  - Contrato del Módulo de familiograma en `docs/integraciones/familiograma/CONTRATO_API.md`, transcripto de la presentación de la cátedra y verificado contra el servicio real. No copia las claves de los grupos.
  - Del familiar se guardan parentesco (código 1–15 del catálogo del módulo y su etiqueta), nombre, apellido, Síntomas (`Manifiesta`, SCTID de SNOMED) y diagnóstico conocido (`TieneUnDiagnosticoConocidoDe`, Patologías del catálogo). Sexo, edad y fallecido los pide el contrato y no O46: son opcionales. El familiar es una `Persona` sin DNI ni correo.
  - CT-01 con versiones: `Paciente.version_informacion_familiar` y `Familiograma.version_origen`. Un Familiograma es actual solo si no está desactualizado y salió de la versión vigente; una generación que termina después de otro cambio se guarda desactualizada (D-11). Se conserva el historial.
  - P-20 y P-34 con los criterios provisorios del usuario: se regenera al guardar (en el alta y en `PUT /api/pacientes/{id}/informacion-familiar`) y se guarda el SVG en `archivo_pdf`, sin renombrar el campo (CT-03).
  - La llamada al módulo va fuera de la transacción. Si falla, el alta o el guardado no fallan (en el alta lo respalda la restricción de ESC-36; en la edición es CT, porque ningún escenario cubre el módulo caído): la respuesta informa `no_generado` y el motivo. El 422 del módulo (vínculos no deducibles) se muestra al Médico con el texto de `detalles`.
  - No se envía `opciones.reglaSospecha` (V01 es del core, D-23). Diagnósticos con código `PAT-<id>`, sin mapa de equivalencia con el catálogo provisorio del módulo (P-33).
  - Acceso: solo el Médico tratante, para Pacientes que él dio de alta o con al menos un Estudio solicitado (D-32), incluidos propios sin Estudio. El alta devuelve el SVG del Familiograma inicial en base64; el SVG se descarga por `GET /api/pacientes/{id}/familiograma` con `nosniff` y CSP restrictiva, y la SPA lo muestra solo con `<img>`. P-43 sigue abierto para el alcance general.

  Detalle en `plans/features/pacientes/plan-familiograma.md`.
  
- **Pacientes, catálogo clínico inicial (fase 06, feature 4, 2026-12-02):**
  - El comando `cargar_catalogo_clinico <archivo.json>` (`estudios/management/commands/`, lógica en `estudios/catalogo_clinico.py`) carga los Síntomas (SCTID de SNOMED, P-33) y su tipo, Cardinal o Secundario, de cada Patología ya sembrada (`se_caracteriza`). Es el insumo de V01 (D-23). Los datos los aporta el equipo médico en un archivo: el código, los tests y la documentación no traen ningún Síntoma, SCTID ni clasificación reales. La plantilla de formato solo tiene marcadores y el comando la rechaza sin completar.
  - **A lo sumo un Síntoma Cardinal por Patología** (decisión del usuario del 2026-12-02: el ajuste 19 prevalece sobre la estrategia de varios cardinales del CDSS, P-28, que sigue abierto). Dos o más en una Patología: se rechaza el archivo entero (422). Cero: se carga con una advertencia, porque `validar_catalogo_clinico` exige exactamente uno.
  - Es idempotente y no pisa lo configurado: una Patología con un catálogo distinto (p. ej. el del Gerente médico) es un conflicto (409) y no se modifica ninguna de la corrida; `--reemplazar` lo sustituye de forma explícita. Un Síntoma ya existente nunca se modifica.
  - Por defecto confirma en SNOMED los SCTID que faltan localmente y guarda lo que SNOMED devuelve (reutiliza `_registrar_sintomas_snomed`, igual que el catálogo del Gerente). `--sin-confirmar-snomed` es solo para desarrollo sin red y se aparta de P-33. `--dry-run` valida y compara sin consultar ni escribir.
  - Todo o nada: la llamada a SNOMED va fuera de la transacción; las relaciones se escriben en una sola transacción. No registra Genes (vienen de Apigen en el alta del Paciente, D-30) ni evalúa V01 (lo hace la feature 5, en el alta del Paciente). Un test de contrato comprueba que las Patologías sembradas (D-01) coincidan con los mapeos por nombre del CDSS y de Apigen.

  Detalle en `plans/features/pacientes/plan-catalogo-clinico.md` y `docs/guias/catalogo_clinico.md`.

- **Pacientes, validación V01 vigente (D-31, 2026-12-04):**
  - `_patologias_que_cumplen_v01` evalúa cada Patología con `se_caracteriza`: su Cardinal o al menos dos Secundarios distintos de esa misma Patología. No mezcla Secundarios entre Patologías y una Patología sin catálogo no cumple.
  - `_sugerencia_cdss` devuelve la intersección V01 local ∩ CDSS ∩ D-01. La vista previa y el alta autoincluyen todas las coincidencias; no se elige ni se descarta un subconjunto. Una Patología explícita ajena se rechaza.
  - En altas nuevas con sospecha Clínica se exige ingresar Síntomas. La sospecha familiar asintomática conserva la exención provisoria de P-01 y un Paciente existente no se revalida.
  - La vista previa devuelve solo `id_patologia`, `nombre` y `genes_obligatorios`: **no** incluye `cumple_validacion` ni `mensaje_validacion`. El tipo frontend `PatologiaSugeridaPrevia` que quedó como resto histórico no representa el contrato actual y no debe usarse en desarrollos nuevos.
  - La primera implementación paralela (`_evaluar_v01`, `evaluar_validacion_clinica`, `validar_diagnostico_presuntivo`, `validacion_clinica_de_sugerencia` y `catalogo_clinico_de`) fue retirada. `tests_validacion_clinica.py` conserva la cobertura vigente. `tests_helpers.catalogo_v01` quedó sin uso, pero su existencia no cambia comportamiento.

  Guía vigente: `plans/features/pacientes/plan-validacion-clinica-autoinclusion.md`. `plan-validacion-v01.md` quedó solo como antecedente histórico.

- **Pacientes, sospecha familiar asintomática (fase 06, feature 6, 2026-12-06):**
  - `pacientes.services._es_sospecha_familiar_asintomatica(tipo_sospecha, sintomas)` es verdadera solo con tipo `Familiar` y sin Síntomas. Es la única alta nueva sin Síntomas (P-01 provisorio, decisión del usuario del 2026-11-28; P-01 y P-19 siguen abiertos). Constantes `TIPO_SOSPECHA_CLINICA` y `TIPO_SOSPECHA_FAMILIAR`; `TIPOS_SOSPECHA` conserva sus dos valores porque el tipo TypeScript `TipoSospecha` los espeja.
  - En ese caso se guardan los datos personales, el resumen, el tipo de sospecha y la Información familiar (opcional): **no** se consulta al CDSS, a Apigen ni a SNOMED, y **no** se crea Diagnóstico presuntivo ni Genes (D-10: la Patología nunca se escribe a mano; `patologias` sin Síntomas es 422). La ausencia de Síntomas es la ausencia de filas `Presentar`: no hay campo nuevo ni migración.
  - La exención **no** cubre la sospecha Clínica sin Síntomas (422, ESC-37), la sospecha Familiar **con** Síntomas (regla general V01 ∩ CDSS ∩ D-01, con bloqueo 400 de P-19 provisorio) ni al Paciente existente (200, sin revalidar). Los datos obligatorios (ESC-36) se exigen igual.
  - Sin Diagnóstico presuntivo, `GET /api/pacientes/{id}/preconfiguracion-estudio` devuelve `patologias: []` (200) y las Patologías se eligen en Alta Estudio (D-30).
  - Frontend: `AltaPaciente.tsx` prevalida la sospecha Clínica sin Síntomas (error junto al buscador y foco), explica el caso familiar sin Síntomas y no muestra códigos P-xx ni ESC. El backend repite la validación.
  - Cobertura: `pacientes/tests_p01.py`. Detalle en `plans/features/pacientes/plan-sospecha-familiar-asintomatica.md`.

- **Pendientes técnicos:**
  - Protección contra intentos repetidos de **login** (rate limiting / bloqueo temporal tras N fallos) — no implementar ahora, registrar como pendiente técnico.
  - Protección contra intentos repetidos de **cambiar-contraseña** (rate limiting / bloqueo temporal tras N fallos) — no implementar ahora, registrar como pendiente técnico.

- **Manejo de errores HTTP (CT-O1):** `ErrorDeDominio` en `config/errores.py` usa `status_code = 400` para reglas de negocio (regla de dominio violada: cupón vencido, paciente duplicado en grupo, etc.). Django Ninja devuelve `422 Unprocessable Entity` automáticamente para errores de validación de entrada/Pydantic (schemas con tipos inválidos, campos requeridos faltantes). Esta distinción es intencional y consistente en todo el backend: 
  - `400 Bad Request` → regla de dominio violada (`ErrorDeDominio`, mensaje semántico legible).
  - `422 Unprocessable Entity` → entrada estructuralmente inválida (Ninja/Pydantic, `DatosInvalidos`).
  - `403 Forbidden` → permiso denegado (`PermisoDenegado`).
  - `404 Not Found` → recurso no encontrado (`RecursoNoEncontrado`).
  - `409 Conflict` → el recurso choca con otro (`ConflictoDeDominio`), o transición de estado inválida (`TransicionInvalida`). El mensaje no incluye datos del recurso existente.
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

Fase 03 (2026-11-17, CT): adaptadores en `integraciones/` con `obtener_cliente("<api>")`; errores de integración 503/502 con mensaje genérico (`config/errores.py`); stubs y simuladores marcan `simulado=True`; `INTEGRACION_<API>_TIMEOUT` opcional; SNOMED admite `SNOMED_API_KEY`. Proxy `GET /api/sintomas/` solo para el Médico tratante (ampliado al Gerente médico en v1.7, P-33). Detalle en `docs/guias/integraciones.md` §5 y `plans/fases/03-integraciones.md`.

Fase 11 (2026-11-17, CT): archivos de salud (datos crudos, informes PDF) en `MEDIA_ROOT` (`DJANGO_MEDIA_ROOT` opcional), sin rutas públicas de media: se descargan por endpoints con control de acceso (D-26). PDF con `config/pdf.py` (sin dependencias). Si el registro del Informe existe pero falta su archivo, la descarga responde 404 («El archivo del informe no está disponible por el momento») y lo deja en el log; no se regenera solo (2026-12-08). Recepción de datos crudos solo por el comando de simulación `simular_entrega_facility` (P-03); desde D-44 (2026-12-08) también la registra el Administrativo. Detalle en `plans/fases/11-resultados.md`.

Fase 09 (2026-11-18, CT): feriados para turnos en `settings.FERIADOS` (variable `DJANGO_FERIADOS`; no es fuente oficial) y `validar_bloque_turno` movido a `extracciones/calendario.py`; último bloque 17:45. Comandos de simulación `simular_aviso_bot` (P-02/P-16; crea la Muestra al recibir el aviso) y `registrar_inasistencias` (P-10; contador por Estudio, sin reinicio). Vista de avisos del Administrativo como CT (P-23). Aviso por correo compartido en `notificaciones.services.avisar`. D-28 habilita la reserva directa a Turno sacado. Detalle en `plans/fases/09-extracciones.md`.
