# Plan — Feature Avisos completos y confiables

**Fase:** 12 (notificaciones), módulo del WBS t-3-10.

**Objetivo:** revisar el módulo de avisos, marcado «hecho» en el WBS, y completarlo. Instrucción del usuario del 2026-12-09: «revisá el módulo 2.10 (avisos)». El usuario eligió el alcance completo y la copia al Tutor de todos los avisos al Paciente.

**Análisis:**
- **Auditoría del código:** faltaba el aviso de autorización de obra social favorable, que es Firme (O27 I7, O41 I6, S01 I57, ESC-14 ep. 8). Un envío fallido no dejaba rastro y no había catálogo de textos.
- **`analista-requerimientos`** (2026-12-09):
  - el rechazo no se avisa (O27, O28, O41, D-25, D-34);
  - el aviso de autorización indica el próximo paso según D-36/D-38, con el saldo rotulado como previo a un cupón;
  - el flujo viejo cuenta como cobertura total;
  - D-50 excluye el 2FA (ESC-75) y el corte de edad se evalúa al enviar (P-74);
  - estado y reintento son criterio técnico;
  - «Mis avisos» muestra también los fallidos, porque O41 y ESC-48 tratan el correo y la lista como dos canales.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `.claude/skills/exoma-ux-ui/`.

**Estado:** en revisión.

## Diseño
- **`notificaciones/catalogo.py`:**
  - eventos: «Credenciales iniciales» (antes en minúscula), «Autorización de obra social», «Remuestreo», «Datos crudos recibidos», «Informe disponible» y «Plazo de pago vencido»;
  - una función por aviso que devuelve asunto y mensaje, sin identificadores internos;
  - `copias_tutor` y `con_nota_tutor` (D-50).
- **`Aviso`** (migración `notificaciones/0002`): suma `estado` (`enviado`/`fallido`), `clave`, `asunto`, `mensaje`, `correos_copia`, `error` (clase del error), `intentos` y `fecha_ultimo_intento`. Los registros existentes quedan `enviado`.
- **`avisar`:**
  - siempre registra el resultado, un `Aviso` por Usuario;
  - un nuevo intento con una clave fallida actualiza ese mismo registro;
  - la idempotencia frente al proveedor la resuelve la clave (otro contenido con la misma clave: 409);
  - con `guardar_contenido=False` (credenciales: llevan la contraseña) no guarda asunto, mensaje ni copias y no se reintenta.
- **`reintentar_avisos_fallidos`:**
  - reenvía los fallidos agrupados por clave, con tope de 5 intentos;
  - lo exponen el comando `reintentar_avisos` y el botón «Reintentar avisos fallidos» en Tareas del sistema (`POST /api/simulaciones/avisos`);
  - no tiene cron (P-68).
- **Aviso de autorización favorable:** `gestion_economica/services.py::_avisar_autorizacion` desde `_registrar_decision_autorizacion_interno`, que usan la Solicitud, la demanda y el flujo viejo. Se envía después del commit, a nombre del Paciente y con copia al Tutor.
- **Copia al Tutor (D-50):** en autorización, los dos remuestreos, informe y plazo vencido. La minoridad se evalúa al enviar.
- **Plazo vencido:** la deduplicación mira solo los avisos `enviado`.
- **Paciente y Médico en pedidos separados** (`avisar_paciente_y_medico`, claves `-paciente` y `-medico`): el Médico no recibe la copia ni la nota del Tutor, y no se comparten direcciones entre ellos (D-50; revisión de la iteración 1).
- **Credenciales:** un reenvío exitoso marca `reemplazado` los fallidos anteriores de esa cuenta, que dejan de mostrarse y de contarse como pendientes.
- **«Correo no enviado»:** `AvisoOut.reenviable` distingue lo que el laboratorio puede reenviar de lo que no (sin contenido o con el tope de intentos). No se promete un reintento automático (P-68).
- **Sin filas duplicadas:** si el módulo acepta otra vez una clave ya enviada, no se crea otro `Aviso`.
- **Envíos después del commit con `robust=True`:** el envío no rompe la operación ya confirmada.
- **Reintento y Tutor (CT, registrado en P-74 y D-50):** el reintento reusa las copias del intento original y no reevalúa la minoridad, porque cambiar destinatarios con la misma clave daría 409.
- **Reenvío de credenciales desde el detalle** (decisión del usuario del 2026-12-09, revisión de calidad iteración 1): el detalle del Estudio del Médico muestra «Reenviar credenciales» si el Médico dio de alta al Paciente y este todavía no ingresó (`PacienteOut.alta_propia` y `credenciales_reenviables`); usa el endpoint existente `POST /api/pacientes/{id}/credenciales`.
- **Sin correo:** si un fallido se reintenta y el Usuario ya no tiene correo, suma un intento, así llega al tope.
- **«Mis avisos»:**
  - muestra los avisos del usuario, también los fallidos, salvo los reemplazados;
  - `AvisoOut.correo_enviado` y `reenviable` permiten que la pantalla marque «Correo no enviado»; los reemplazados no se muestran.
- **Almacén del tablero:** cuenta solo los avisos `enviado`.
- **Datos crudos:** el filtro de Bioinformáticos queda igual; `Usuario` no tiene `is_active` (la baja de cuentas es P-69).

## Checklist
- [x] Auditoría del código y consulta a `analista-requerimientos`.
- [x] Catálogo, modelo, `avisar`, reintento, aviso de autorización, copias al Tutor, «Mis avisos» y almacén.
- [x] Tests:
  - `notificaciones/tests_avisos.py`: un caso por aviso con su destinatario, el Tutor, el estado, el reintento, el comando, el botón y el catálogo;
  - ajustes en `pacientes`, `resultados` y `simulaciones`.
- [x] DECISIONES v1.38 (D-50, P-74, P-29, P-12, P-68), `app/AGENTS.md`, plan de la fase 12, `CONTEXTO_DOMINIO.md` y guía de la demo.
- [x] `revisor-backend` (APROBADO en la iteración 2).
- [ ] `revisor-calidad`.
- [ ] WBS t-3-10-1 a t-3-10-5.

## Cómo se verifica
- `poetry run python manage.py test --settings=config.test_settings`.
- `makemigrations --check`, build y lint del frontend.
- **En la base de la demo:** autorizar la Solicitud de Micaela Torres y ver el aviso en «Mis avisos» de `paciente5`.
