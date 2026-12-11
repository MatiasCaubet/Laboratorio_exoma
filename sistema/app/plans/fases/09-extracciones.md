# Plan — Fase 09 extracciones (WBS t-3-7)

**Objetivo:** reserva del Turno de extracción por el Paciente, Orden de extracción y Consentimiento, cancelación, inasistencias (D-16), aviso de muestra lista vía Bot que pasa Estudio y Muestra a «Listo para retirar», y remuestreo por Muestra insuficiente. Incluye backend y las pantallas Paciente_Turno y Admin_Muestras (avisos). Criterios de terminado: servicios y endpoints de §2 con los tests de §5 en verde, pantallas conectadas con build y lint OK, recorrido manual comparado con el prototipo, y `revisor-backend` y `revisor-calidad` en APROBADO.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-18 (resumen en §1 y §6).

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (backend), `react-feature-ui` y `ninja-react-contract` (frontend).

**Estado:** aprobado. Plan aprobado por el usuario y por `revisor-calidad` (iteración 2); implementación aprobada por `revisor-backend` (iteración 2) y `revisor-calidad` (iteración 1), 2026-11-18.

## Contexto
La fase 09 está «pendiente». Hoy el módulo `extracciones` tiene:
- los modelos `Provincia`, `CentroDeExtraccion`, `Turno`, `Muestra` y `CambioEstadoMuestra`;
- dos primitivas internas: `_persistir_turno`, que valida el bloque y bloquea el Centro, y `_transicionar_muestra`.

No hay endpoints ni servicios, y no hay ninguna transición hacia «Turno sacado» (P-13 la bloquea). La pantalla `Paciente_Turno` usa datos simulados y `Admin_Muestras` no muestra los avisos del Bot. La gestión económica (fase 08) no está implementada, pero sus modelos existen (`Pago`, `Autorizacion`, `RegistroFinanciero`).

El objetivo detallado está en la cabecera. Así queda conectado el circuito con la logística de la fase 10. Se sigue el ciclo habitual: análisis → plan → implementación → `revisor-backend` → `revisor-calidad`.

**Decisiones del usuario (2026-11-18):**
1. **P-13.** Desde Por pagar o Pendiente de autorización, con un Pago registrado o una Autorización Autorizada, la reserva pasa el Estudio directamente a «Turno sacado». No se crea un estado nuevo. Se registra como **D-28**.
2. **P-14.** Después de una cancelación o de una inasistencia (5 o menos), el Estudio **queda en «Turno sacado»** sin turno activo y el Paciente puede reservar otro. No se inventa ninguna transición; P-14 sigue visible.
3. **P-10.** Un **comando de simulación** registra la inasistencia de los turnos vencidos y el contador es **por Estudio**, sin reinicio. Es criterio técnico provisorio y P-10 sigue visible.
4. **P-02 y P-16.** Un **comando simula el aviso del Bot**: crea la Muestra del turno y pasa Estudio y Muestra a «Listo para retirar». Los ml son opcionales en el comando, para poder probar el remuestreo. Es criterio técnico.

**Fuentes del análisis:** LEL v3.2 (S04, S10, S19, O30–O33, O41, V07–V09, V19, E02–E07, E18), ESC-15–18, 41–43, 50, 61, 69, DECISIONES v1.9 (D-16, D-22, D-28).

## 1. Alcance
| Operación | Actor | Regla | Referencias |
|---|---|---|---|
| Ver mis estudios para turno | Paciente | Cada estudio propio muestra su estado (N-01), si está habilitado, el turno activo, la cantidad de inasistencias y si corresponde un remuestreo | O30, E02–E07 |
| Ver Centros y disponibilidad | Paciente | Lista de Centros con su provincia. **El mapa de Centros es Firme (V07 paso 1, ESC-15 ep. 1); quedó diferido y se implementó el 2026-12-07 (plan `plans/features/extracciones/plan-feriados-y-mapa-centros.md`). Motivo original del diferimiento:** faltan la dirección o las coordenadas del Centro (P-27) y el proveedor de mapas no está definido. Franjas libres de 15 min, de lunes a viernes de 9:00 a 17:45 (CT: último bloque, igual que `validar_bloque_turno`), sin feriados y sin las ocupadas | V07 paso 1–3, O30, Análisis §2.5 |
| Reservar turno | Paciente dueño | Ver detalle abajo | ESC-15, V07, O30 I1/I5–I8, E06, D-28, ESC-42/43 |
| Orden de extracción y Consentimiento (PDF) | Paciente dueño | Ver detalle abajo | ESC-16, O31, O32, R-06 |
| Cancelar turno | Paciente dueño | Turno activo y futuro. Sin penalidad y conserva el Pago. No cuenta como inasistencia. El Estudio queda en Turno sacado (P-14) | ESC-41, V08, D-16 |
| Registrar inasistencias | El sistema (comando de simulación, CT de P-10) | Ver detalle abajo | D-16, ESC-42, ESC-69, O30 I10/I11 |
| Aviso de muestra lista | Bot simulado (comando, CT) | Ver detalle abajo | ESC-18, V09, S19, O33, E06→E07, E18, V19, ESC-17/43, P-02, P-16 |
| Avisos recibidos (Administrativo) | Administrativo | Lectura de las Muestras avisadas por el Bot, con fecha, Centro y provincia, Estudio, volumen («sin dato, P-02»), Muestra insuficiente y remuestreo habilitado. **CT**: está en la maqueta Admin_Muestras pero ningún impacto del LEL lo respalda (P-23) | Maqueta, D-17 |

**Reservar turno**
- El Estudio tiene que estar en uno de estos casos:
  - **Por pagar o Pendiente de autorización** con **habilitación vigente** (D-28): un `Pago` o una `Autorizacion` Autorizada. **CT provisorio vinculado a P-10:** después de un retorno a Por pagar por más de 5 inasistencias (D-16 bloquea la habilitación anterior), solo rehabilita un `Pago` posterior; el caso de obra social y el importe siguen abiertos en P-10.
  - **Turno sacado sin turno activo** (después de cancelar o de faltar).
  - **Listo para retirar con una Muestra insuficiente** (remuestreo sin cobro, ESC-43).
- Valida la franja con `validar_bloque_turno` y una persona por turno con `_persistir_turno`, que ya bloquea el Centro.
- Pasa el Estudio a Turno sacado, salvo que ya esté en ese estado.
- Solo puede haber **un turno activo por Estudio**.
- No hay acceso del Tutor (P-29).

**Orden de extracción y Consentimiento**
- La Orden lleva fecha, hora, Centro y la leyenda «no requiere preparación especial».
- El Consentimiento es la plantilla para imprimir y firmar en papel, y **no se almacena**.
- Los dos PDF se generan al vuelo con `config/pdf.py`.

**Registrar inasistencias**
- Los turnos vencidos que no tienen Muestra y no están cancelados quedan con `inasistencia=True`.
- El contador es **por Estudio**.
- Con **más de 5** el Estudio pasa de Turno sacado a **Por pagar** (D-16): la quinta no dispara y la sexta sí. No se borra el Pago.
- No hay indicador de feriado: los turnos ya se reservan fuera de feriados con el calendario de la fase. El comando bloquea cada turno para no competir con un aviso tardío del Bot o una cancelación.

**Aviso de muestra lista**
- Requiere un turno activo y el Estudio en Turno sacado.
- Llama a `obtener_cliente("bot_mensajeria").transmitir_aviso_extraccion` con la referencia del turno (`TURNO-<id>`), porque la Muestra se crea después. El volumen del comando no forma parte del aviso (P-02).
- **Crea la Muestra** (CT) en «Listo para retirar», con `CambioEstadoMuestra`, y pasa el Estudio de Turno sacado a Listo para retirar.
- Con `--volumen` < 2 ml la Muestra queda **insuficiente** (E18). En ese caso:
  - se habilita el remuestreo;
  - después del commit se envían por correo los **Avisos de Remuestreo** al Paciente y al Médico tratante (V19 pasos 2–3, P-30).

**Fuera de alcance, con el pendiente visible:**
- Usuarios del Centro y carga manual del aviso (S10, S19).
- Almacenar el Consentimiento firmado.
- Devolver el Pago o cobrar un importe nuevo (P-10).
- Pago y autorización (fase 08). Los tests y la demo crean `Pago` y `Autorizacion` con datos directos.
- Tutor (P-29).
- Muestra inutilizable (P-17; ESC-50 queda sin disparador).
- Plazo de cancelación (zona 7).
- Mapa de Centros: Firme y diferido por P-27 y por el proveedor de mapas sin definir (ver la fila de disponibilidad). **Actualización 2026-12-07:** implementado con las coordenadas opcionales de la fase 10 y Leaflet (plan `plans/features/extracciones/plan-feriados-y-mapa-centros.md`); P-27 sigue abierto.
- Recordatorios (deseable).

## 2. Backend

### Transiciones y reglas
- `estudios/services.py::_TRANSICIONES` agrega:
  - POR_PAGAR → TURNO_SACADO y PENDIENTE_AUTORIZACION → TURNO_SACADO (D-28);
  - TURNO_SACADO → POR_PAGAR (D-16, más de 5 inasistencias);
  - LISTO_PARA_RETIRAR → TURNO_SACADO (remuestreo, ESC-43, que ya trae el respaldo de la reserva hacia E06).
- No se agregan estados nuevos. No se agregan los destinos de P-14 ni transiciones automáticas por Muestra inutilizable.
- Nueva primitiva `extracciones/integridad.py::_crear_muestra_avisada(*, id_turno, volumen_ml)`: con lock, una sola Muestra activa por turno, y registra su historial.
- `_persistir_turno`: el horario ocupado (también por `IntegrityError`) pasa a `TransicionInvalida` (409).

### Calendario de feriados (CT)
`extracciones/calendario.py::es_feriado(fecha)` lee `settings.FERIADOS`, que sale de `DJANGO_FERIADOS`: fechas ISO separadas por coma; por defecto, ninguna.
- No es una fuente oficial: la fuente de feriados sigue pendiente. **Actualización 2026-12-07:** resuelto por D-42 (calendario oficial de argentina.gob.ar); `DJANGO_FERIADOS` solo suma fechas a mano. Ver `plans/features/extracciones/plan-feriados-y-mapa-centros.md`.
- Se documenta en `app/AGENTS.md` y en `.env.example`.
- Lo usan la disponibilidad y la reserva.

### Servicios (`extracciones/services.py`, con actor y `requiere_rol`)
- **Paciente:**
  - `mis_estudios(*, actor)`
  - `centros(*, actor)`
  - `disponibilidad(*, actor, id_centro, fecha)`
  - `reservar_turno(*, actor, id_estudio, id_centro, fecha_hora)`: atomic; bloquea el Estudio con `select_for_update`.
  - `cancelar_turno(*, actor, id_turno)`
  - `orden_extraccion_pdf(*, actor, id_turno)`
  - `consentimiento_pdf(*, actor, id_turno)`
- **Administrativo:** `avisos_recibidos(*, actor)`.
- **Sistema, desde los comandos:**
  - `registrar_inasistencias(*, ahora)`
  - `recibir_aviso_bot(*, id_turno, volumen_ml=None, cliente=None)`
- **Helpers:**
  - `habilitacion_vigente(estudio)`: Pago o `Autorizacion` Autorizada; después de un retorno por D-16, solo un Pago posterior (CT, P-10).
  - `turno_activo(estudio)`: no cancelado, sin inasistencia y sin Muestra.
  - `remuestreo_habilitado(estudio)`: tiene una Muestra insuficiente y ninguna apta posterior.
- Las consultas van a `extracciones/queries.py`, que es nuevo.
- Avisos: se reutiliza el patrón `_avisar` + `on_commit` de `resultados/services.py`. Conviene extraerlo a `notificaciones/services.py` para que lo usen ambos módulos.

### Comandos (`extracciones/management/commands/`; el `help` dice SIMULACIÓN)
- `simular_aviso_bot --turno <id> [--volumen <ml>]` (ESC-18, P-16, P-02).
- `registrar_inasistencias [--hasta <fecha>]` (P-10, D-16).

### Endpoints (`/api/extracciones/`, `auth=django_auth`)
| Método y ruta | Rol | Éxito |
|---|---|---|
| GET `/mis-estudios` | Paciente | 200 |
| GET `/centros` | Paciente | 200 |
| GET `/centros/{id}/disponibilidad?fecha=` | Paciente | 200 (franjas libres) |
| POST `/estudios/{id}/turnos` `{id_centro, fecha_hora}` | Paciente dueño | 201 |
| POST `/turnos/{id}/cancelacion` | Paciente dueño | 200 |
| GET `/turnos/{id}/orden.pdf` | Paciente dueño | 200 `application/pdf` |
| GET `/turnos/{id}/consentimiento.pdf` | Paciente dueño | 200 `application/pdf` |
| GET `/avisos` | Administrativo | 200, paginado |

**Errores**

| Código | Causa |
|---|---|
| 401 | Sin sesión |
| 403 | Rol no permitido |
| 404 | Estudio o turno ajeno o inexistente |
| 400 | Regla de dominio (bloque inválido, feriado) |
| 409 | Sin habilitación, turno activo existente, horario ocupado, turno no cancelable |
| 422 | Schema |

Las fechas usan `datetime`/`date` y los estados la etiqueta N-01. Cada endpoint pasa por la checklist de la skill.

## 3. Frontend (`sistema/frontend/src`)
- `services/extracciones.ts` y los tipos correspondientes en `types/index.ts`.
- `pages/paciente/Turno.tsx`, conectada a la API real:
  - mis estudios con su estado, y avisos de habilitación, de bloqueo por más de 5 inasistencias (P-10) y de remuestreo;
  - lista de Centros (la falta de mapa queda rotulada con P-27);
  - selector de día y franjas libres;
  - «Confirmar turno»;
  - turno activo con «Cancelar turno (sin penalidad)» y descarga de la Orden y del Consentimiento, con la nota de que se firma en papel y no se almacena.
- `pages/admin/Muestras.tsx`: nueva sección «Avisos de centros de extracción», con su rótulo CT y P-02/P-16/P-17.

## 4. Documentación
- `sistema/DECISIONES.md` v1.9, con su copia en `historial/`:
  - **D-28** (P-13: reserva directa a Turno sacado con habilitación vigente).
  - Notas en **P-14** (queda en Turno sacado, y en Listo para retirar con Muestra insuficiente hasta el nuevo turno, ESC-43), **P-10** (comando y contador por Estudio, CT) y **P-02/P-16** (comando simula al Bot).
- `plans/fases/09-extracciones.md`, nuevo, con la plantilla de fase y la checklist por endpoint.
- `plans/plan-global-implementacion.md`, fila 09.
- `docs/guias/modelo_datos.md`: transiciones nuevas, y las líneas 61 («Bloqueante: P-13») y 138 («fase09 resuelve la transición P-13») actualizadas por D-28.
- `app/AGENTS.md`: CT del calendario, de los comandos y del contador.
- `.env.example`: `DJANGO_FERIADOS`.

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-11-18).
- [x] Decisiones registradas: D-28 y notas en P-02, P-10, P-14 y P-16 (DECISIONES v1.9).
- [x] Transiciones, primitivas y calendario (§2).
- [x] Servicios, consultas y comandos (§2).
- [x] Endpoints y schemas, con la checklist por endpoint (`recursos/checklist_endpoint.md`).
- [x] Frontend (§3).
- [x] Tests, build y recorrido manual (§5).
- [x] `revisor-backend` APROBADO (iteración 2; la 1 marcó solo omisiones de documentación).
- [x] `revisor-calidad` APROBADO (iteración 1 de la implementación).

## Archivos que toca
- Backend: `sistema/app/extracciones/{services,queries,schemas,controller,integridad,calendario,tests}.py`, `extracciones/management/commands/{simular_aviso_bot,registrar_inasistencias}.py`, `sistema/app/estudios/services.py` (transiciones), `sistema/app/notificaciones/services.py` (avisos compartidos), `sistema/app/resultados/services.py` (usa los avisos compartidos), `sistema/app/config/settings.py` (`FERIADOS`), `sistema/app/.env.example`.
- Frontend: `sistema/frontend/src/services/{extracciones,index}.ts`, `types/index.ts`, `pages/paciente/Turno.tsx`, `pages/admin/Muestras.tsx`.
- Documentación: `sistema/DECISIONES.md` (v1.9) y `historial/DECISIONES_v1.8_2026-11-17.md`, este plan, `plans/plan-global-implementacion.md`, `docs/guias/modelo_datos.md`, `app/AGENTS.md`.

## 5. Verificación (Cómo se verifica)
- **Tests** en `extracciones/tests.py`, conservando los existentes:
  - **ESC-15:** reserva con Pago y reserva con Autorización Autorizada que pasan a Turno sacado. Sin habilitación da 409; un horario ocupado da 409; un bloque o un feriado inválido da 400.
  - **ESC-16:** los dos PDF propios responden 200 y uno ajeno 404.
  - **ESC-41:** la cancelación conserva el Pago, libera la franja y no cuenta como inasistencia. El Estudio queda en Turno sacado y puede reservar otra vez.
  - **ESC-42:** con 5 inasistencias sigue en Turno sacado y puede reservar.
  - **ESC-69:** la sexta inasistencia pasa el Estudio a Por pagar y la habilitación anterior deja de valer (409). Un Pago nuevo vuelve a habilitar.
  - **ESC-18:** el aviso crea la Muestra «Listo para retirar» y el Estudio también pasa a Listo para retirar.
  - **ESC-17/43:** con un volumen menor a 2 ml la Muestra queda insuficiente, se envían los Avisos de Remuestreo y se puede reservar un nuevo turno (Listo para retirar → Turno sacado) sin un Pago nuevo.
  - **Matriz** 401/403/404/409/422.
  - **Integración con la fase 10:** el aviso deja la Muestra recogible por el Transportista, también la insuficiente, que después no entra en un lote (P-37).
  - **P-14 (CT):** con Muestra insuficiente el Estudio queda en Listo para retirar hasta el nuevo turno (ESC-43).
- **Comandos** (`sistema/app`):
  - `poetry run python manage.py test --settings=config.test_settings`
  - `makemigrations --check --dry-run`
- **Frontend:** `npm run build` y `npm run lint`.
- **Recorrido manual en Chrome** contra una SQLite del scratchpad, nunca contra el Postgres compartido. Semilla: Paciente con su Estudio en Por pagar y un Pago, Centros y Administrativo.
  1. Como Paciente: reservar, descargar la Orden y cancelar o volver a reservar.
  2. `simular_aviso_bot`.
  3. Como Administrativo: ver los avisos.
  4. Comparar con `Paciente_Turno` y `Admin_Muestras`.
- **Revisión:** `revisor-backend` hasta APROBADO y luego `revisor-calidad`. Después, sincronizar el WBS t-3-7-1 a t-3-7-5 sin cambiar responsables ni plazos.

## 6. Pendientes visibles
- P-02, P-10 (CT), P-13 (resuelto por D-28), P-14 (queda en Turno sacado, y en Listo para retirar con Muestra insuficiente hasta el nuevo turno, ESC-43), P-16 (CT), P-17, P-23, P-27, P-29, P-30, P-37.
- Fuente de feriados (CT por configuración; resuelta por D-42 el 2026-12-07), último bloque (CT 17:45), plazo de cancelación (zona 7) y proveedor de mapas.
- Sin la fase 08, el Pago y la Autorización se crean con datos directos en tests y demo.

## Evidencia de implementación (2026-11-18)
- Tests: `poetry run python manage.py test --settings=config.test_settings` → 148 tests OK (3 omitidos que requieren PostgreSQL); `extracciones/test_fase09.py` cubre ESC-15/16/18/41/42/43/69, D-28, P-14 y P-10 (CT), integración con la fase 10 y la matriz 401/403/404/409/422. `makemigrations --check --dry-run` → sin cambios (la fase no agrega migraciones).
- Se ajustó `estudios/tests.py::test_estado_e_historial_atomicos`: verificaba que Por pagar → Turno sacado no existía (P-13); con D-28 verifica otra transición sin respaldo.
- Frontend: `npm run build` y `npm run lint` OK.
- Recorrido manual en Chrome contra SQLite del scratchpad: reserva en una franja libre (36 franjas de 9:00 a 17:45) → Turno sacado; Orden y Consentimiento 200 `%PDF-1.4` (verificados con fetch, sin descargar); `simular_aviso_bot --volumen 1.5` → Listo para retirar con aviso de remuestreo y nuevas franjas; vista de avisos del Administrativo con Muestra insuficiente y remuestreo habilitado. Sin errores en consola.

## Notas
- **Consecuencia del contador sin reinicio (P-10, CT):** después del retorno por D-16 y de un Pago nuevo, la siguiente inasistencia (la séptima) vuelve a dejar el Estudio en Por pagar. Hay que tratarla cuando se defina P-10.
- **Avisos del Administrativo (instrucción del usuario, 2026-11-18):** muestran los últimos 90 días, paginados de a 20, con paginador en Admin_Muestras.
- **Observaciones abiertas de las revisiones (no bloqueantes):** consultas por Estudio en `mis_estudios`; la Orden y el Consentimiento se siguen entregando para turnos con inasistencia o con Muestra; el texto del Consentimiento es de ejemplo (las fuentes no definen su contenido); el aviso simulado del Bot no valida que haya llegado la hora del turno (P-16). La exclusión de la Muestra insuficiente del lote la cubre `logistica/tests.py::test_p37_*`.
- Criterio de revisión: `sistema/app/docs/guias/revision.md`.
- Divergencias con el prototipo (prevalecen los documentos): Paciente_Turno muestra búsqueda por localidad y tabla de feriados que no tienen respaldo (el mapa sí es Firme: diferido por P-27 e implementado el 2026-12-07); Admin_Muestras muestra el volumen llegando con el aviso del Bot (P-02, P-16) y P-18 como abierto (D-27 ya fijó el actor del sellado).
- `docs/guias/modelo_datos.md` línea 61 decía «Bloqueante: P-13 … no se implementa esa transición» y la línea 138 que la fase 09 «resuelve la transición P-13»: ambas se actualizan, porque la resuelve D-28 (decisión del usuario).

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado (t-3-7-1 a t-3-7-5) el 2026-11-18, sin cambiar responsables ni plazos.
