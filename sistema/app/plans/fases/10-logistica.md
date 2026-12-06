# Plan — Fase 10 logística (WBS t-3-8)

**Objetivo:** implementar el circuito de logística de punta a punta:

> Orden del día (lectura) → recogida → llegada → armado automático de Sample sets → CSV y Autorización del Ministerio (simulado) → sellado por el Administrativo → retiro de FedEx → «En viaje a la Facility de secuenciación».

La fase incluye backend y las pantallas Transportista_Ruta, Transportista_Parada, Admin_Muestras y Admin_Envios.

Criterios de terminado:
- Servicios y endpoints de §2 implementados, con los tests de «Cómo se verifica» en verde.
- Pantallas conectadas a la API, con build y lint OK.
- Recorrido manual comparado con el prototipo.
- `revisor-backend` y `revisor-calidad` en APROBADO.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-17. Abarca:
- LEL v3.2: S07, S16, S17, O33–O35, O45, V10–V14, E07–E14, E18 y E19.
- Escenarios: ESC-19–23, 44, 45, 71 y 72.
- DECISIONES v1.8: D-08, D-17, D-18, D-24 y D-27; P-24, P-26 y P-37.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` para el backend; `react-feature-ui` y `ninja-react-contract` para el frontend.

**Estado:** código aprobado (`revisor-backend` iteración 3 y `revisor-calidad` iteración 3, 2026-11-21). La fase sigue **en curso** hasta hacer y registrar el recorrido manual en un día hábil (la Orden del día y la recogida exigen un día de lunes a viernes) y sincronizar el WBS t-3-8. El plan está aprobado (usuario y `revisor-calidad`, iteración 2, 2026-11-17). Se mergeó a `development` el 2026-11-18 para que lo continúe otro integrante. Ver «Pendiente para continuar».

## Pendiente para continuar (2026-11-18)
Estado del código: backend, frontend, migración `logistica/0003` y tests (130 OK, 3 omitidos que requieren PostgreSQL). Lint y build del frontend OK.
1. **Recorrido manual en Chrome.**
   - Usar SQLite local (nunca el Postgres compartido) y cargar una semilla con: Provincia con Transportista, 2 Centros, Muestras «Listo para retirar» (10 normales + 1 Pompe urgente), Administrativo y Médico.
   - Pasos:
     1. `cargar_orden_del_dia --transportista <login> --fecha <hoy> --centros <ids> --feriado no`.
     2. Como Transportista: recogida en cada parada y llegada.
     3. Como Administrativo: Muestras y sample sets, descarga de CSV y PDF, sellado y programación del retiro.
     4. Correr `consultar_retiros_fedex` una vez alcanzada la fecha del retiro.
     5. Verificar que lote, Muestras y Estudios queden en «En viaje a la Facility de secuenciación».
   - Comparar cada pantalla con `Transportista_Ruta`, `Transportista_Parada`, `Admin_Muestras` y `Admin_Envios`.
2. **[Hecho 2026-11-21] Revisión técnica con `revisor-backend`**: iteración 1 NO APROBADO (7 hallazgos) e iteración 2 APROBADO. Pasarle la salida real de `poetry run python manage.py test --settings=config.test_settings`, `makemigrations --check --dry-run`, `npm run lint` y `npm run build`.
3. **Compuerta final con `revisor-calidad`**, con el último informe de `revisor-backend`. En curso: la iteración 1 dio NO APROBADO porque un lote listo sin Autorización se mostraba como «Esperando completar». Se corrigió con `listo_envio`, `fecha_listo_envio`, el motivo de Pompe persistido y el test `test_v13_lote_listo_sin_autorizacion_y_motivo_pompe_persistido`.
4. **Cierre** (2026-11-21: ya están hechos `modelo_datos.md` «Nota fase 10», los CT de `app/AGENTS.md` y la nota en el plan de Luciano Varalli; faltan el recorrido manual, el plan global y el WBS):
   - Marcar la checklist y el estado de este plan.
   - Pasar la fila 10 de `plans/plan-global-implementacion.md` a aprobado.
   - Documentar en `docs/guias/modelo_datos.md` los campos nuevos de `SampleSet` y las transiciones de D-24.
   - Agregar a `app/AGENTS.md` los CT de esta fase (lote más antiguo primero, comandos de simulación, stub de FedEx sin estado).
   - Agregar en `plans/features/logistica/00-auditoria-y-cierre.md` una nota que remita a este plan.
   - Sincronizar el WBS t-3-8-1 a t-3-8-5 sin cambiar responsables ni plazos.
5. **Antes de aplicar `logistica/0003` y `logistica/0004` en el Postgres compartido**, avisar al equipo. La 0003 solo agrega campos nulos; la 0004 agrega el booleano NOT NULL `retiro_fedex_simulado` con default `False`.

## Evidencia de auditoría 2026-12-02
- Contratos TypeScript sincronizados con `logistica/schemas.py`; FedEx y Ministerio se invocan fuera de transacciones, con rechequeo de idempotencia y registro de recursos externos pendientes si falla el guardado local.
- **499 tests OK, 13 skips**; typecheck, lint y build exitosos. Logística: **39 tests OK, 3 skips**.
- Recorrido manual en Chrome con SQLite local: recogida de 10 muestras, llegada, lote completo, CSV/PDF 200, sellado y retiro HTTP 201. FedEx real quedó **PROGRAMADO** para `2026-12-03 10:00 -03:00`; no se forzó retiro. La transición final queda pendiente de ejecutar `consultar_retiros_fedex` al alcanzar la fecha.

## Contexto
La fase figuraba «en curso», pero solo estaban hechos los modelos y la primitiva de integridad de lotes (`logistica/integridad.py`, trabajo de Luciano Varalli, plan `plans/features/logistica/00-auditoria-y-cierre.md`). Los 7 servicios lanzaban `NotImplementedError`. Los 4 endpoints no controlaban el rol y usaban fechas como `str`. Había 8 tests en skip. Las pantallas eran maquetas.

**Decisiones del usuario (2026-11-17):**
1. **Sellado.** Lo registra el Administrativo después de la Autorización (D-27; resuelve el actor de P-18).
2. **Orden del día.** Es de solo lectura y se carga con un comando de simulación. P-26 sigue abierto.
3. **Varios lotes incompletos.** Criterio técnico provisorio: se llena primero el más antiguo. P-24 sigue abierto.
4. **Responsable.** Implemento el módulo sin cambiar al responsable del WBS.

## 1. Alcance
| Operación | Actor | Regla | Referencias |
|---|---|---|---|
| Consultar la Orden del día | Transportista | Solo la propia, por fecha (hoy por defecto). Paradas en orden fijo, con las Muestras «Listo para retirar» de cada Centro. No muestra ml ni Pompe: no está documentado para este actor. La maqueta Transportista_Parada los muestra, pero prevalecen los documentos | O34 I3, S07, ESC-19, P-26 |
| Registrar recogida | Transportista | Solo en un Centro de su Orden del día de hoy. E07→E08. Guarda el origen (D-18) y la fecha. **CT:** la recogida puede ser parcial, con casillas como en la maqueta; las Muestras no marcadas siguen «Listo para retirar» | V10, ESC-19, E07→E08 |
| Registrar llegada | Transportista | Todas sus Muestras en transporte pasan E08→E09 con fecha de llegada (ESC-20 ep. 1). Dispara el armado | V11, ESC-20 ep. 1–2, E08→E09, E09 I1 |
| Armado automático | El sistema | Ver «Armado automático» | D-18, V12, O35, E10, E11, CT-04/05, P-24 |
| Lote en condiciones de envío | El sistema | Ver «Lote en condiciones de envío» | V13, S16, O45, D-17, D-08, E19, ESC-20 ep. 5–11, ESC-45, P-23, zona 17 |
| Registrar sellado | Administrativo | Requiere Autorización. Un lote sellado no se reabre | D-27, R-04, E12 |
| Programar retiro de FedEx | Administrativo | Ver «Programar retiro de FedEx» | ESC-21, V14, S17, D-24 |
| Retiro → «En viaje…» | El sistema (comando) | Ver «Retiro → En viaje» | D-24, ESC-22, E12 I1→E13, E09 I2, V14 |
| Vistas del Administrativo | Administrativo | Muestras recibidas: volumen (o «sin dato», P-02), Muestra insuficiente, Pompe urgente, transportista de origen. Lotes generados: cantidad sobre 10, origen, autorización, sellado y retiro. Descarga del CSV y del PDF. **Sin botón de armado** | V12 paso 5, O35 I22, D-18 |

**Armado automático**
- Cada Muestra recibida sin lote completa el lote abierto más antiguo, o abre uno nuevo (CT, P-24).
- Un lote abierto es uno no sellado y que todavía no está en condiciones de envío.
- La capacidad se verifica al asignar, con el lote bloqueado. Si el lote se llenó en paralelo, se prueba el siguiente (CT-05).
- Se pueden mezclar Transportistas; el origen se conserva.
- Muestras por volumen:
  - **Insuficiente (menos de 2 ml):** queda fuera del lote (P-37).
  - **Sin volumen cargado (P-02):** cuenta como apta (CT).

**Lote en condiciones de envío**
- Condición: el lote está completo (10) o incluye una Muestra Pompe urgente.
- **CT (zona 10):** la edad se evalúa en la fecha del armado y se persiste en `fecha_listo_envio`.
- Desde ese momento el lote queda **congelado**: no admite más Muestras, así que el CSV coincide con su contenido.
- Después del commit, El sistema:
  1. genera el CSV con los Pacientes;
  2. lo envía al Ministerio simulado;
  3. asocia el PDF y la `fecha_autorizacion_ministerio`.
- La solicitud es idempotente: si el lote ya está autorizado, no hace nada.
- **CT:** una falla del Ministerio solo se registra en el log (zona 17). Se reintenta con un comando que usa la marca del armado y no vuelve a evaluar la edad.
- **CT (asociación a Estudios):** el CSV y la Autorización se asocian a los Estudios por derivación Estudio → Turno → Muestra → Sample set (`queries.lote_de_estudio`, ajuste 25), sin una FK duplicada.

**Programar retiro de FedEx**
- Requiere el lote sellado y que no tenga otro retiro.
- El Administrativo indica día y hora entre las 9 y las 18, más el lugar. La franja se valida en el schema (422).
- FedEx devuelve el id y la URL de estado, que se guardan.
- El Administrativo no carga ninguna URL. La maqueta Admin_Envios tiene ese campo, pero D-24 lo sustituye.

**Retiro → «En viaje…»**
- El comando `consultar_retiros_fedex` consulta el estado. Con `RETIRADO`, pasan a «En viaje a la Facility de secuenciación»:
  - el lote (`localizacion`);
  - sus Muestras (E09→E13);
  - sus Estudios (E07→E13, `_TRANSICIONES`).
- **CT:** `RETIRADO` solo indica que se alcanzó la fecha.
- **CT:** el stub de FedEx no guarda estado (el id codifica la fecha). Así el comando funciona en otro proceso.

**Fuera de alcance** (con el pendiente visible):
- Armar la Orden del día (P-26).
- Optimización del recorrido y mapa (P-11).
- Alta de Centros y Provincias (P-27).
- E13→E14 (P-03): corta el circuito antes de la fase 11.
- Intervención administrativa en la Autorización (P-23).
- Rechazo del Ministerio y de FedEx (zona 17).
- Pérdida de Muestras.
- Callback de FedEx.
- Carga de ml (P-02).
- Muestra inutilizable (P-17).
- Historial del Transportista: incorporado el 2026-12-04 como criterio provisorio de P-54 (sigue abierto), de solo lectura; ver `features/logistica/08-historial-y-textos.md`.

## 2. Backend

### Modelos, migración y transiciones
**`logistica.SampleSet`** (migración `logistica/0003`) agrega tres campos:
- `id_retiro_fedex`
- `fecha_autorizacion_ministerio`
- `fecha_listo_envio`

La migración `logistica/0004` (corrección post-review, iteración 1) agrega `retiro_fedex_simulado` (booleano, default `False`): conserva la marca `simulado` del retiro que devuelve el stub de FedEx y la expone en `SampleSetOut` (skill §11, CT).

**Transiciones**
- `extracciones/integridad.py::_transicionar_muestra`:
  - agrega RECIBIDA→EN_VIAJE_FACILITY (D-24);
  - fija `fecha_recogida` y `fecha_llegada_central`.
- `estudios/services.py::_TRANSICIONES` agrega LISTO_PARA_RETIRAR→EN_VIAJE (D-24).
- **No** se agregan:
  - EN_VIAJE→PROCESANDO (P-03);
  - estados intermedios del Estudio (P-14).

**`logistica/integridad.py::_asignar_muestra_a_lote`** rechaza dos casos:
- lotes en condiciones de envío o autorizados;
- Muestras insuficientes (P-37).

Distingue los rechazos con dos subclases de `ErrorDeDominio`: `MuestraYaAsignada` (CT-04) y `LoteSinCapacidad` (sellado, lleno o congelado; CT-05). El armado prueba el lote siguiente solo ante `LoteSinCapacidad`, saltea la Muestra ante `MuestraYaAsignada` y abre un lote nuevo con `_abrir_lote_para`, que relee la Muestra bajo bloqueo y no crea un Sample set vacío si ya tiene lote.

### Servicios, consultas y comandos
- **`logistica/services.py`** (reescrito; reciben `actor` y usan `requiere_rol`):
  - Transportista: `orden_del_dia`, `registrar_recogida`, `registrar_llegada`.
  - Internos, sin endpoint: `_armar_sample_sets`, `_marcar_si_listo`, `solicitar_autorizacion_ministerio`, `actualizar_retiro_fedex`.
  - Administrativo: `muestras_recibidas`, `sample_sets(etapa)`, `resumen_sample_sets`, `registrar_sellado`, `programar_retiro`, `obtener_csv`, `obtener_autorizacion_pdf`. Los listados devuelven QuerySets ordenados; `registrar_sellado` y `programar_retiro` devuelven el lote releído con `queries.sample_set(id)`.
  - Errores inesperados del Ministerio en el `on_commit` de la llegada se registran con `logger.exception` y no se propagan; el lote queda para `reintentar_autorizaciones_ministerio`.
  - `programar_retiro` rechaza una URL de estado de FedEx que no sea `https` con `IntegracionRechazada` (502), antes de guardar.
- **`logistica/queries.py`** (reescrito; incluye `lote_de_estudio`, `sample_set`, `resumen_sample_sets` y `FILTROS_ETAPA`). Las Muestras de los listados precargan `id_turno__id_estudio__investiga_set__id_patologia`.
- **`logistica/reglas.py`** (CT): reglas puras sobre objetos precargados, sin consultas propias. Franja de retiro (`en_franja_de_retiro`, única definición que usan el schema y el servicio), Pompe urgente por Muestra y por lote, y origen del lote. Los schemas las aplican en `resolve_*`, así los derivados se calculan solo sobre la página.
- **CT (etapas del filtro):** `pendiente_autorizacion` (sin Autorización), `autorizados` (con Autorización, todas las etapas siguientes), `autorizado` (con Autorización y sin sellar), `sellado` (sin retiro), `retiro_programado` (con retiro, no en viaje), `en_viaje`. Reflejan las dimensiones independientes del lote (ajuste 24) y no agregan estados de dominio.
- **Comandos** (`logistica/management/commands/`):
  - `cargar_orden_del_dia`: simulación de P-26.
    - Valida que la fecha caiga de lunes a viernes.
    - Exige `--feriado si|no`, porque no hay una fuente de feriados configurada.
    - Valida que los Centros sean de la provincia del Transportista.
  - `reintentar_autorizaciones_ministerio` (CT, zona 17).
  - `consultar_retiros_fedex` (D-24).

### Endpoints (`/api/logistica/`, `auth=django_auth`)
Reemplazan a los 4 anteriores, que no tenían clientes.

| Método y ruta | Rol | Éxito |
|---|---|---|
| GET `/orden-del-dia?fecha=` | Transportista | 200 |
| POST `/recogidas` `{id_centro, muestras}` | Transportista | 201 |
| POST `/llegadas` | Transportista | 201 |
| GET `/muestras-recibidas` | Administrativo | 200, paginado |
| GET `/sample-sets?etapa=` | Administrativo | 200, paginado; `etapa` opcional (422 si no es válida) |
| GET `/sample-sets/resumen` | Administrativo | 200, cantidades por etapa |
| GET `/sample-sets/{id}/csv` | Administrativo | 200 `text/csv` |
| GET `/sample-sets/{id}/autorizacion.pdf` | Administrativo | 200 `application/pdf` |
| POST `/sample-sets/{id}/sellado` | Administrativo | 200 |
| POST `/sample-sets/{id}/retiro` `{fecha_hora, lugar}` | Administrativo | 201 |

**Errores** (un solo código por caso):

| Código | Caso |
|---|---|
| 401 | Sin sesión |
| 403 | Rol no permitido |
| 404 | Lote inexistente, Centro fuera de la Orden del día de hoy, sin Orden del día para la fecha |
| 400 | Muestra de otro Centro (`ErrorDeDominio`) |
| 409 | Muestra en otro estado, llegada sin Muestras en transporte, sellado sin Autorización o ya sellado, retiro de un lote no sellado o ya programado (`TransicionInvalida`) |
| 422 | Schema (lista de Muestras vacía, franja fuera de 9–18 en `ProgramarRetiroIn`) y fecha pasada (`DatosInvalidos`) |
| 503 / 502 | Integración |

### Checklist por endpoint (`.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`)
Criterios comunes a todos los endpoints:
- Schemas explícitos con `date` y `datetime`.
- El controller llama a un solo servicio, que recibe `actor`.
- Rol verificado en el servicio.
- Consultas en `queries.py`.
- Integraciones solo a través de `integraciones/`.
- Mensajes sin datos clínicos.

| Endpoint | Acceso | Estado y concurrencia | Errores | Tests | Trazabilidad |
|---|---|---|---|---|---|
| GET `/orden-del-dia` | Transportista; solo la propia | Lectura | 401, 403, 404 | `test_esc19_*`, flujo HTTP, matriz | O34 I3, ESC-19, P-26 |
| GET `/historial` | Transportista; solo las propias, anteriores a hoy | Lectura paginada | 401, 403 | `HistorialRecorridosTests` | CT, P-54 (plan `features/logistica/08-historial-y-textos.md`) |
| POST `/recogidas` | Transportista; Centro de su Orden de hoy | `atomic` + `select_for_update` en `_transicionar_muestra` | 401, 403, 404, 400, 409, 422 | `test_esc19_*`, `test_recogida_parcial_ct`, `test_muestra_de_otro_centro_400`, matriz | V10, E07→E08 |
| POST `/llegadas` | Transportista; sus Muestras | `atomic`; armado bajo bloqueo del lote; autorización `on_commit` | 401, 403, 409 | `test_esc20_*`, `test_esc44_*`, `test_esc45_*`, `test_esc71_*`, `test_esc72_*`, `test_p24_*`, `test_p37_*`, matriz | V11–V13, D-18, D-08 |
| GET `/muestras-recibidas` | Administrativo | Lectura | 401, 403 | flujo HTTP, matriz | V12 paso 5 |
| GET `/sample-sets` | Administrativo | Lectura; filtro por etapa en el servidor, orden estable | 401, 403, 422 | flujo HTTP, matriz, `test_filtro_por_etapa_*`, `test_listado_marca_pompe_*` | O35 I22 |
| GET `/sample-sets/resumen` | Administrativo | Lectura; una consulta agregada | 401, 403 | `test_filtro_por_etapa_*` | O35 I22 (CT) |
| GET `/sample-sets/{id}/csv` | Administrativo | Lectura | 401, 403, 404 | flujo HTTP, matriz | V13, O45 |
| GET `/sample-sets/{id}/autorizacion.pdf` | Administrativo | Lectura | 401, 403, 404 | flujo HTTP, matriz | V13 |
| POST `/sample-sets/{id}/sellado` | Administrativo | `select_for_update`; requiere Autorización | 401, 403, 404, 409 | `test_d27_*`, flujo HTTP, matriz | D-27, R-04 |
| POST `/sample-sets/{id}/retiro` | Administrativo | `select_for_update`; requiere sellado; un único retiro; URL de estado solo `https` | 401, 403, 404, 409, 422, 502 | `test_esc21_*`, `test_d24_*`, flujo HTTP, matriz 422 | ESC-21, V14, D-24 |

## 3. Frontend (`sistema/frontend/src`)
- **Servicios y tipos:** `services/logistica.ts`, más los tipos en `types/index.ts`.
- **`pages/transportista/Recorrido.tsx`:**
  - Orden del día real, con las paradas en orden.
  - Botón «Registrar llegada al laboratorio central», que registra todas las Muestras transportadas.
  - Rótulos P-26 y P-11.
- **`pages/transportista/Parada.tsx`:** Muestras «Listo para retirar» del Centro, con casillas y «Registrar recogida».
- **`pages/admin/Muestras.tsx`:**
  - Muestras recibidas con volumen («sin dato, P-02»), Muestra insuficiente y Pompe urgente.
  - Lotes generados.
  - Rótulos P-24, P-37 y P-17.
- **`pages/admin/Envios.tsx`:**
  - Descarga del CSV y del PDF.
  - Botón «Registrar sellado» (D-27).
  - Formulario de retiro con día, hora y **lugar**; luego muestra la URL de estado. **Se elimina el input «URL de retiro»** (D-24).
  - Contadores por etapa.
  - Rótulos P-23, zona 17 y P-03.

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-11-17).
- [x] Decisiones registradas: D-27 y P-37 (DECISIONES v1.8).
- [x] Modelos, migración y transiciones.
- [x] Servicios, consultas y comandos.
- [x] Endpoints y schemas, con la checklist por endpoint.
- [x] Frontend.
- [ ] Tests, build y recorrido manual.
- [ ] `revisor-backend` APROBADO.
- [ ] `revisor-calidad` APROBADO.

## Archivos que toca
**Backend**
- `sistema/app/logistica/`:
  - `models.py`, `integridad.py`, `queries.py`, `services.py`, `schemas.py`, `controller.py`, `tests.py`
  - `management/commands/{cargar_orden_del_dia,reintentar_autorizaciones_ministerio,consultar_retiros_fedex}.py`
  - `migrations/0003_*.py`
- `sistema/app/extracciones/integridad.py`
- `sistema/app/estudios/services.py`
- `sistema/app/integraciones/fedex/stub.py`

**Frontend**
- `sistema/frontend/src/services/{logistica,index}.ts`
- `sistema/frontend/src/types/index.ts`
- `sistema/frontend/src/pages/transportista/{Recorrido,Parada}.tsx`
- `sistema/frontend/src/pages/admin/{Muestras,Envios}.tsx`

**Documentación**
- `sistema/DECISIONES.md` (v1.8) y `sistema/historial/DECISIONES_v1.7_2026-11-17.md`
- `sistema/app/plans/fases/10-logistica.md`
- `sistema/app/plans/plan-global-implementacion.md`
- `sistema/app/docs/guias/modelo_datos.md`
- `sistema/app/AGENTS.md`
- `sistema/app/plans/features/logistica/00-auditoria-y-cierre.md`

## Cómo se verifica
**Tests en `logistica/tests.py`**
- Los 8 que estaban en skip pasan a ser tests reales.
- Se conservan los de integridad y concurrencia, que requieren PostgreSQL.
- Casos cubiertos:
  - **ESC-19:** recogida en el Centro propio. Otro Centro da 404, una Muestra de otro Centro da 400 y una Muestra en otro estado da 409.
  - **Recogida parcial** (CT).
  - **P-26:** comando con días hábiles, feriado declarado y provincia.
  - **ESC-20:** lote de 10 con CSV y PDF, más la asociación al Estudio por derivación.
  - **ESC-44:** lote incompleto que espera.
  - **ESC-45:** con Pompe urgente el lote sale tal como está y queda congelado.
  - **ESC-71:** 10 + 10 + 10 + 2.
  - **ESC-72:** origen mixto.
  - **P-24** (CT): se llena el lote más antiguo.
  - **P-37:** la Muestra insuficiente queda fuera; sin volumen cargado cuenta como apta.
  - **Ministerio:** falla, reintento e idempotencia; el reintento no vuelve a evaluar Pompe.
  - **D-27:** sellado.
  - **ESC-21:** retiro.
  - **ESC-22:** «En viaje…» en lote, Muestras y Estudios.
  - **Matriz** 401/403/404/409/422.
  - Integridad: un lote listo no admite Muestras.

**Comandos** (`sistema/app`):
- `poetry run python manage.py test --settings=config.test_settings`
- `makemigrations --check --dry-run`

**Frontend:** `npm run build` y `npm run lint`.

**Recorrido manual en Chrome** con SQLite en el scratchpad (nunca el Postgres compartido) y una semilla de demo:
1. `cargar_orden_del_dia`.
2. Como Transportista: recogida y llegada.
3. Como Administrativo: lotes, sellado y retiro.
4. `consultar_retiros_fedex` con la fecha alcanzada.
5. Verificar «En viaje…».

**Revisión:** `revisor-backend` hasta APROBADO y después `revisor-calidad`. Criterio: `sistema/app/docs/guias/revision.md`.

### CT del motivo Pompe urgente de un lote (2026-11-21)
`reglas.lote_pompe_urgente` deduce que un lote salió por Pompe urgente cuando tiene `fecha_listo_envio` y menos de 10 Muestras. La deducción vale mientras ninguna Muestra salga de un lote listo. Si se implementa algo que quite Muestras de un lote (por ejemplo la Muestra inutilizable, P-17), hay que persistir el motivo de salida en lugar de deducirlo.

### Despliegue de la migración
`logistica/0003` solo agrega campos nulos, así que no necesita una consulta previa. No se aplica contra el Postgres compartido sin avisar al equipo.

`logistica/0004` (revisión técnica del 2026-11-21) agrega `SampleSet.retiro_fedex_simulado`, un booleano NOT NULL con default `False`. En PostgreSQL las filas existentes toman el default. Tampoco se aplica contra el Postgres compartido sin avisar al equipo.

## Notas
- **Pendientes visibles:**
  - P-02, P-03, P-09, P-11, P-14, P-17, P-23, P-24 (CT), P-26 (comando), P-27, P-37.
  - Zona 10 (CT: edad evaluada en el armado), zona 15 (Centro sin Muestras) y zona 17.
  - Fuente de feriados no configurada.
  - Redacción de V14, S17, O35, ESC-21 y ESC-22, a revisar por D-24.
- **Divergencias con el prototipo** (prevalecen los documentos; no se edita `Documentación de requerimientos/`):
  - El README del prototipo dice «sin botón para armar ni sellar lotes (P-18)»; D-27 lo supera para el sellado.
  - Transportista_Parada muestra ml y Pompe urgente, que esta fase oculta al Transportista.
  - Admin_Envios tiene el campo «URL de retiro», que D-24 sustituye.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado (t-3-8-1 a t-3-8-5), sin cambiar responsables ni plazos.
