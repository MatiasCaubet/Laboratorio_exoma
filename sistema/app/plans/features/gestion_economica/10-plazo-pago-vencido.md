# Plan — Plazo de pago vencido: aviso, plazo nuevo o desistir (Feature 10)

**Fase:** 08 (gestión económica), con impacto en notificaciones (aviso al Paciente).

**Objetivo:** cuando vence el plazo para pagar de D-40, el Paciente recibe un aviso y, en la pantalla del Presupuesto, puede pedir un plazo nuevo de PLAZO_PAGO_DIAS días (setting, default 15) una sola vez o desistir del Estudio.

Instrucción del usuario del 2026-12-08. El usuario la planteó como «reprogramar o cancelar el turno». Con D-28 no hay Turno antes del pago, así que eligió plazo nuevo o desistir.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08.
- Ninguna fuente trata el vencimiento del pago, la renovación ni el desistimiento de un Estudio. Es aclaración del proyecto y se registra como **D-43**.
- E01–E19 no tienen un estado «desistido». Crear uno sería un estado sin respaldo; por eso el desistimiento es una marca con fecha, igual que «vencido» es un cálculo.
- El aviso se apoya en O41 (Firme por correo) y en «Mis avisos» (O41 I3, ESC-48; P-12 sin leído/no leído). No hay impacto del LEL para este aviso.
- Pendientes nuevos: P-64 (límite de renovaciones), P-65 (retorno a Por pagar por D-16 frente al plazo), P-66 (cupón asignado de un Estudio desistido), P-67 (aviso al Médico o al Administrativo, visibilidad y reversión) y P-68 (disparo del aviso sin cron). P-62 suma la confirmación del PO de D-43.

**Decisiones del usuario (2026-12-08):**
- Desistir es una marca, sin estado nuevo.
- Una sola renovación, automática y solo con el plazo vencido. Si vence otra vez, solo queda desistir.
- El aviso lo emiten un comando de simulación y la lectura del Presupuesto, sin duplicarlo.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** aprobado (revisor-backend iteración 2, revisor-calidad iteración 2, 2026-12-08).

## Diseño

### Modelo
- `Presupuesto.fecha_renovacion_plazo` y `Presupuesto.fecha_desistimiento`, opcionales (migración `gestion_economica/0012`).
- Se guardan en el Presupuesto porque las dos acciones solo existen en la etapa económica. No se toca `Estudio` ni sus estados.

### Reglas (`gestion_economica/services.py`)
- `calcular_plazo_pago`:
  - la fecha de referencia es la más reciente entre la emisión, el cierre de una Solicitud y la renovación;
  - devuelve también `puede_renovar` (vencido y sin renovación), `renovado` y `desistido`;
  - un Estudio desistido no tiene plazo (`vence_en` nulo).
- `validar_plazo_pago` rechaza un Estudio desistido (409) además del vencido. La usan el pago con tarjeta y la preferencia de Mercado Pago.
- `renovar_plazo_pago` y `desistir_estudio`:
  - solo el Paciente dueño (un Estudio ajeno da 404);
  - con el Presupuesto bloqueado;
  - solo con el plazo vencido (si no, 409).
- `crear_solicitud`, `cargar_reclamo` y `registrar_decision_autorizacion` (flujo viejo de autorización, P-57) rechazan un Estudio desistido; `autorizar_solicitud` también, como defensa. Así ningún camino crea una Autorizada que lo reactive.
- Renovar, desistir y el aviso solo aplican con el Estudio en Creado, Por pagar o Pendiente de autorización (`ESTADOS_PAGABLES`), el mismo criterio que el comando.
- Desistir y renovar bloquean primero el Estudio y después el Presupuesto, el mismo orden que los pagos y las Solicitudes, para que un pago y un desistimiento simultáneos no se confirmen los dos.
- `_aprobar_pago_mp`: si el Paciente desistió y el Estudio no tenía Pago, no se crea Pago. Se rechaza la preferencia y el caso queda en el log para gestión manual.

### Aviso
- `avisar_plazo_vencido` usa `notificaciones.services.avisar` después del commit. El evento es «Plazo de pago vencido», el destinatario es el Paciente y el mensaje indica qué puede hacer.
- Se envía un aviso por Estudio y por vencimiento: no se repite si ya hay uno enviado después del vencimiento actual. Una renovación que vuelve a vencer genera otro.
- Lo emiten `obtener_presupuesto` (lo lean el Paciente o el Administrativo) y el comando `avisar_plazos_vencidos`.
- Si el correo falla, la lectura no falla y el aviso se reintenta. Un error inesperado del aviso queda en el log y tampoco hace fallar la lectura (`on_commit(..., robust=True)` y captura en `obtener_presupuesto`).
- El comando informa por Estudio los que fallan, sigue con los demás y termina con `CommandError` si hubo alguno.
- Limitación conocida: la deduplicación no bloquea. Dos lecturas simultáneas pueden registrar dos Avisos iguales (el proveedor recibe la misma clave de idempotencia). Un Paciente sin correo no genera Aviso y cada lectura deja un warning en el log.

### Endpoints
| Método y ruta | Rol | Respuesta |
|---|---|---|
| POST `/api/gestion-economica/presupuestos/{id_estudio}/plazo/renovacion` | Paciente dueño | 200 `PresupuestoOut`; 401, 403, 404, 409 |
| POST `/api/gestion-economica/presupuestos/{id_estudio}/desistimiento` | Paciente dueño | 200 `PresupuestoOut`; 401, 403, 404, 409 |

`PresupuestoOut` suma `puede_renovar_plazo`, `plazo_renovado`, `desistido` y `fecha_desistimiento`.

### Frontend (`pages/paciente/Presupuesto.tsx`)
- Con el plazo vencido, el aviso de la pantalla ofrece «Pedir {N días} más» (texto dinámico del backend, PLAZO_PAGO_DIAS; si todavía puede renovar) y «Desistir del estudio». Las dos acciones se confirman con `useConfirmar`; desistir va con estilo de peligro y advierte que no se puede deshacer. El resultado se informa con un toast.
- Con el Estudio desistido se muestra un aviso con la fecha y el camino para retomar (un Estudio nuevo pedido por el médico). Quedan deshabilitados el pago y «Solicitar cobertura».
- Mensaje nuevo del retorno de Mercado Pago: `estudio_desistido`.
- Con el Estudio desistido no se ofrece «Reclamar».

## Checklist
- [x] Consulta a `analista-requerimientos` (2026-12-08).
- [x] D-43, P-64 a P-68 y la ampliación de P-62 en `DECISIONES.md` v1.31 (renumerada al integrar `development`). CONTEXTO v1.15 y `app/AGENTS.md` v1.33.
- [x] Modelo, migración, servicios, endpoints, comando y aviso.
- [x] Checklist de endpoint para los dos POST: rol Paciente con `requiere_rol`; pertenencia con 404; 401, 403 y 409 con tests; schema tipado; contrato TypeScript sincronizado.
- [x] Frontend: acciones, avisos y mensajes.
- [x] Tests y lint (el build falla por Cupones.tsx, ajeno a esta rama).
- [x] `revisor-backend` APROBADO (iteración 2; la 1 fue NO APROBADO: reclamo de un Estudio desistido, orden de bloqueo, aviso en la lectura, comando y tests, corregido).
- [x] `revisor-calidad` APROBADO (iteración 2; la 1 fue NO APROBADO: autorización del flujo viejo sobre un Estudio desistido y un texto que prometía devolución; corregido).

## Archivos que toca
- **Backend:**
  - `gestion_economica/{models,services,services_mercadopago,schemas,controller}.py`;
  - `gestion_economica/migrations/0012_plazo_renovacion_desistimiento.py`;
  - `gestion_economica/management/commands/avisar_plazos_vencidos.py`.
- **Tests:** `gestion_economica/tests_plazo_vencido.py`.
- **Frontend:** `src/types/index.ts`, `src/services/gestionEconomica.ts` y `src/pages/paciente/Presupuesto.tsx`.
- **Documentación:** `sistema/DECISIONES.md`, `sistema/CONTEXTO_DOMINIO.md`, `app/AGENTS.md`, `plans/fases/08-gestion-economica.md` y este plan.

## Cómo se verifica
- `gestion_economica/tests_plazo_vencido.py` (31 tests) cubre:
  - cálculo vigente y vencido;
  - renovación: PLAZO_PAGO_DIAS días nuevos (setting, default 15), pago posterior, 409 sin vencer, una sola vez y Estudio ajeno con 404;
  - desistir: solo con el plazo vencido, sin cambiar el estado ni borrar nada, y después bloquea tarjeta, Mercado Pago, renovación y Solicitud;
  - webhook de Mercado Pago sobre un Estudio desistido;
  - aviso: una sola vez entre lecturas de distintos roles, otro aviso tras una renovación vencida, ninguno si desistió, reintento si el correo falla;
  - desistido bloquea el reclamo y la autorización del flujo viejo;
  - fuera de la etapa de pago no se renueva ni se desiste;
  - error inesperado del aviso sin romper la lectura;
  - comando sin duplicar y que sigue si un Estudio falla;
  - endpoints con 200, 401, 403, 404 y 409.
- Suite completa con `config.test_settings`: 1355 tests OK (16 omitidos) y sin migraciones pendientes.
- Frontend: `tsc` y `npm run lint` OK. `npm run build` falla por `Cupones.tsx` (`Property 'size' does not exist on type 'IntrinsicAttributes & TagProps`), error preexistente de `development` ajeno a esta rama (esta rama no modifica ese archivo respecto de `origin/development`).

## Notas
- Pendiente menor: `vencido` y `puede_renovar_plazo` no miran el estado. Si un Estudio fuera de la etapa de pago no tuviera habilitación (caso raro), la pantalla ofrecería las acciones y el backend respondería 409.
- WBS compartido sincronizado el 2026-12-08 (t-3-6-2 a t-3-6-5, sin cambiar responsables ni estados).
- La migración `gestion_economica/0012` no se aplicó a la base compartida. Hay que avisar al equipo antes de correr `migrate`.
- La fase 08 la implementan otros colegas; este cambio lo pidió el usuario de forma explícita.
- Un Estudio desistido sigue mostrándose con su estado (por ejemplo, Por pagar) fuera del Presupuesto (P-67).
