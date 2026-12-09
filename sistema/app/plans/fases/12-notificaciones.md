# Plan — Fase 12 notificaciones (WBS t-3-10) y bandeja del Administrativo (t-3-12-1)

**Objetivo:** completar la infraestructura de Avisos por correo (O41) y la bandeja inicial del Administrativo (D-17, O47, ESC-70), con backend y la pantalla Admin_Bandeja.

Criterios de terminado:
- servicios y endpoints de §1 con sus tests en verde;
- la pantalla conectada, con build y lint OK;
- recorrido manual comparado con el prototipo;
- `revisor-backend` y `revisor-calidad` en APROBADO.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-21. Abarca:
- LEL v3.2: O41 y O47;
- Escenarios v1.1: ESC-14, 48 y 70;
- Análisis v1.1: §1, §2.8, §2.9 y §5 (zonas 27 y 29);
- DECISIONES: D-17; P-12, P-17, P-23, P-30 y P-36;
- `docs/guias/integraciones.md` y `conciliacion_genlab.md` («Avisos §13»).

No se puede certificar la conformidad metodológica, porque faltan `download.pdf`, EBNF, F3, la destilación, el índice de etiquetas y el kernel v2. El PDF de la cátedra (`FUENTES/TTPS 2026 - Módulos adicionales.pdf`) sí está disponible.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (backend), `react-feature-ui` y `ninja-react-contract` (frontend).

**Estado:** pendiente; la bandeja (t-3-12-1) se implementó el 2026-11-24 en `plans/features/bandeja-avisos-dictado/plan-bandeja-avisos-dictado.md` con el criterio provisorio de P-23 elegido por el usuario (§3.1 opción a, compartida, lotes del Ministerio en solo lectura), junto con los Avisos internos y el dictado (Deseables de §5). Código aprobado; falta el recorrido manual. Siguen abiertos §3.3 a §3.7. El plan está redactado y fue aprobado por `revisor-calidad` (iteración 3, 2026-11-21). La bandeja queda **bloqueada por P-23 (§3)**. No se inventan avisos nuevos. Lo dice la copia estática `PROD/WBS.html` t-3-10, que puede estar desactualizada; falta verificarlo en el WBS compartido.

## Contexto
`notificaciones` tiene:
- el modelo `Aviso` (evento, canal, fecha, usuario y Estudio);
- `services.avisar(...)`, que envía por el cliente `avisos` (stub o HTTP; falta la credencial del módulo 7).

Avisos que ya existen:

| Aviso | Lugar |
|---|---|
| `EVENTO_DATOS_CRUDOS` (a todos los Bioinformáticos) | `resultados/services.py`, en la recepción de datos crudos (fase 11) |
| `EVENTO_INFORME` (al Médico tratante y al Paciente) | `resultados/services.py`, en la publicación del Informe (fase 11) |
| `EVENTO_REMUESTREO` | `extracciones/services.py`, en el aviso del Bot (fase 09) |
| `EVENTO_CREDENCIALES` (al Paciente, sin Estudio) | `pacientes/services.py`, después del commit del alta (fase 06, feature 9; `plans/features/pacientes/plan-credenciales-iniciales.md`) |
| Remuestreo por Muestra inutilizable (D-46) | `logistica/services.py`, al registrar la muestra inutilizable (2026-12-08) |
| Plazo de pago vencido (D-43) | `gestion_economica/services.py` (`avisar_plazo_vencido`) |
| Autorización de obra social favorable (ESC-14 ep. 8) | `gestion_economica/services.py` (`_avisar_autorizacion`), **agregado el 2026-12-09** |

**Actualización 2026-12-09** (`plans/features/notificaciones/plan-avisos-completos.md`): los textos están en `notificaciones/catalogo.py`; cada `Aviso` registra si el envío fue aceptado o falló, y los fallidos se reintentan (comando `reintentar_avisos` y botón de la demo); el Tutor del menor recibe copia de todos los avisos al Paciente (D-50). Las preguntas de §3 sobre P-17 (resuelta por D-46), P-23 (criterio provisorio), P-30 (solo correo) y el estado de envío (criterio técnico aprobado por el usuario el 2026-12-09) quedaron respondidas. El aviso de autorización favorable no es un aviso nuevo: es uno documentado y Firme (ESC-14 ep. 8) que faltaba.

`avisar` acepta `estudio=None` desde la feature 9 de la fase 06: el `Aviso` queda con `id_estudio` nulo (ajuste 13) y la referencia al módulo es `PACIENTE-<id_usuario>`. Los mensajes del log nombran la referencia, nunca el contenido.

## 1. Alcance
| Operación | Actor | Regla | Referencias |
|---|---|---|---|
| Aviso de Autorización favorable | El sistema → Paciente | **Lo define y lo invoca la fase 08**, donde se origina. Esta fase solo lo referencia | O27 I7, O41 I6, ESC-14 ep. 8 |
| Credenciales iniciales | El sistema → Paciente | **Lo define y lo invoca la fase 06**, junto con el ajuste de `avisar` para avisos sin Estudio. No es un impacto de O41 | V01 p.11, ESC-03 ep. 13 |
| Canal | — | Solo correo (P-30). No se agregan WhatsApp ni Telegram, aunque los ofrezca el módulo 7 | O41, Análisis §1, zona 27 |
| Robustez del envío | El sistema | Ver detalle abajo | conciliacion_genlab «Avisos §13» |
| Bandeja inicial | Administrativo | Grupos de actividades pendientes con su cantidad. Catálogo de grupos: P-23 (§3) | D-17, O47 I1/I3, ESC-70 ep. 1–2 |
| Detalle desde la bandeja | Administrativo | Acceso a los elementos de cada grupo y al detalle del Estudio y su circuito | O47 I2/I4, ESC-70 ep. 3–6 |
| Restricciones de la bandeja | — | Ver detalle abajo | ESC-70 (restricciones), D-17 |

**Robustez del envío** (CT)
- Hoy un fallo de envío solo se registra en el log y `Aviso` no tiene estado.
- Se propone agregar estado de envío e idempotencia por clave como CT, con migración.

**Restricciones de la bandeja**
- No hay reparto, prioridades ni vencimientos.
- No es del Administrador general.
- No convierte en trámite manual el CSV ni el PDF del Ministerio, que sigue siendo una integración automática.

## 2. Estados
No agrega estados del Estudio. La bandeja cuenta Estudios y lotes según sus estados actuales (N-01, E19), sin transicionarlos.

## 3. Decisiones que necesito del usuario (bloquean la bandeja)
1. **P-23, catálogo de grupos de la bandeja:**
   - (a) solo grupos derivados de tareas confirmadas del Administrativo: generación de presupuestos (confirmado en ESC-70), registro de autorización de obra social (ESC-14) y sellado de lotes (D-27). Se registra como criterio provisorio en P-23 de DECISIONES, como se hizo con P-24 y P-14;
   - (b) solo generación de presupuestos;
   - (c) esperar al PO.
2. **P-23, alcance:**
   - si la bandeja es compartida o asignada (si se elige compartida, se registra como criterio provisorio en P-23 de DECISIONES, no como CT);
   - si los lotes del Ministerio aparecen en solo lectura.
3. **P-30:** confirmar que el canal es solo el correo.
4. **P-36:** el orden entre el paso a Informado y el aviso. Hoy rige un CT provisorio de la fase 11; se confirma o se cambia.
5. **P-17, aviso por Muestra inutilizable** (ESC-50): hoy no se dispara.
   - (a) mantenerlo sin aviso;
   - (b) que lo dispare el Administrativo. Asigna un actor del dominio, así que se registra como criterio provisorio en P-17 de DECISIONES.
6. **Chatbot (S20, ESC-34, zona 29):** es Firme (Análisis §2.9) pero no tiene fase asignada en el plan global. ¿En qué fase se ubica?
7. **CT del estado de envío de `Aviso`:** aprobar la migración propuesta en §1.

## 4. Divergencias registradas (prevalece el nivel 0)
- **Módulo 7 de la cátedra:** ofrece WhatsApp, Telegram y mail. WhatsApp está fuera de alcance (Análisis §1, P-30).
- **Admin_Bandeja:** muestra cantidades de ejemplo («treinta Estudios», «quince Sample sets») que no fijan reglas (ESC-70).
- **Vista «Avisos recibidos» de Admin_Muestras:** es un CT de la fase 09 sin respaldo en el LEL (P-23).
- **Modelo `Aviso`:** no admite leído/no leído. La lista interna (ESC-48) necesitaría ampliarlo, y es Deseable.

## 5. Fuera de alcance salvo pedido (Deseable, t-3-12)
- La lista interna de avisos (ESC-48, O41 I3, P-12).
- Los recordatorios.
- El 2FA por correo.
- El dictado por voz.
- El QR.
- El seguimiento en mapa.
- La optimización de recorridos (P-11).

**Firme sin fase asignada:** el Chatbot (S20, ESC-34, zona 29; Análisis §2.9). No es Deseable. Se consulta al usuario en §3.6 y queda registrado en las divergencias del plan global.

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-11-21).
- [x] Plan redactado.
- [ ] Decisiones del usuario sobre §3.
- [x] Plan aprobado por `revisor-calidad` (iteración 3, 2026-11-21).
- [ ] Verificar que estén los eventos que definen las fases 06 (credenciales) y 08 (Autorización favorable). Esta fase no los implementa.
  - Fase 06: verificado el 2026-12-07 en el código (`EVENTO_CREDENCIALES`, feature 9). Sin estado de envío, una falla solo queda en el log; el reenvío espera la decisión del usuario (plan de la feature 9). Pendiente la salida de tests del repositorio.
  - Fase 08: el aviso de Autorización favorable faltaba; se agregó el 2026-12-09 (plan-avisos-completos.md).
- [x] CT del estado de envío de `Aviso`: migración `notificaciones/0002`, clave y comando de reintento (2026-12-09).
- [x] `queries.py` de la bandeja: conteos por grupo según P-23 y listado de los elementos (2026-11-24).
- [x] Endpoints `GET /api/notificaciones/bandeja` y `/bandeja/{grupo}`, solo para el Administrativo (2026-11-24).
- [x] Pantalla Admin_Bandeja conectada (2026-11-24).
- [x] Tests (2026-12-09, `notificaciones/tests_avisos.py` y `tests.py`):
  - conteos;
  - 403 por rol;
  - el aviso no se duplica;
  - los fallos de envío quedan registrados;
  - el canal es solo correo.
- [ ] `revisor-backend` y luego `revisor-calidad` en APROBADO.

## Archivos que toca
- sistema/app/notificaciones/: services.py, models.py (si se aprueba el CT), migrations/, controller.py, schemas.py, queries.py y tests.py
- sistema/app/config/api.py (router de la bandeja)
- sistema/frontend/src/pages/admin/Bandeja.tsx, services/ y types/

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings`, más `makemigrations --check --dry-run`.
- Frontend: `npm run typecheck`, `npm run lint` y `npm run build`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`, completo por endpoint.
- Revisión: `revisor-backend`, con iteraciones hasta APROBADO, y después `revisor-calidad`.
- Criterios: sistema/app/docs/guias/revision.md.

## Notas
- Los grupos de la bandeja dependen de que existan las operaciones de las fases 08 (presupuestos y autorizaciones) y 10 (sellado). Conviene implementarla después de la fase 08. No hay dependencia circular: los avisos de las fases 06 y 08 no dependen de esta fase.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado (t-3-10 y t-3-12-1), sin cambiar responsables ni plazos.
