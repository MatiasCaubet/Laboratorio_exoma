╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌
Plan — Implementación del Sistema core (backend Django+Ninja + frontend React)

Context

El backend sistema/app/ tiene Django+Ninja, routers por módulo, autenticación por sesión y modelos conciliados en evolución. La fase 01 cuenta con cierre técnico revisado y la fase 02 está completa como modelo estructural; los módulos funcionales conservan sus pendientes. El frontend (fase 04) está aprobado y, desde el 2026-11-19, la capa de integración usa las APIs reales con las credenciales del Grupo 4 donde hay credencial (fix incorporado a la etapa 04); Chatbot, Email, Recorridos y Vouchers siguen simulados. El usuario pide implementar el Sistema core (rama t-3 del WBS) con estas condiciones:
- Seguir la disposición, presentación y navegación del prototipo (Documentación de requerimientos/Prototipo/*.dc.html).
- Consumir las 10 APIs de TTPS 2026 – Módulos adicionales.pdf. La SNOMED (grupo 4) ya es real; las demás quedan con stubs hasta tener las claves.
- Seguir el modelo de datos v1.3 (las imágenes conceptual/lógico/físico en app/). Ante inconsistencias prevalece el nivel 0.
- Llevar el seguimiento en el WBS compartido (el WBS se ajusta al nivel 0) y actualizar la documentación de nivel 1 a medida que se implementa.

Decisiones del usuario en esta sesión (2026-11-07):
- Frontend en React + Vite.
- Alcance: todo el core, por fases, sin cambiar a los responsables del WBS.
- Stubs: cliente intercambiable stub/HTTP elegido por variable de entorno.
- Base de datos: no crear tablas en esta sesión. El equipo está armando la base Postgres, así que no se ejecuta migrate contra Postgres.

Restricciones de proceso (nivel 0 §10 y app/AGENTS.md)

Cada fase sigue este ciclo:
1. Consulta a analista-requerimientos.
2. Plan en app/plans/fases/NN-<fase>.md, hecho con plantilla-fase.md y trazado a D-, P- y LEL/ESC. La implementación de cada módulo se detalla en plans/features/ y cada feature indica su fase.
3. Implementación.
4. revisor-backend, con correcciones hasta APROBADO.
5. revisor-calidad, hasta APROBADO.
6. Plan marcado como aprobado.
7. Actualización del WBS y de la documentación de nivel 1.

Además:
- Commits solo si el usuario los pide, y sin coautor (memoria del usuario).
- Las decisiones técnicas van como Criterio técnico derivado en app/AGENTS.md. Los vacíos de dominio van como P-xx en DECISIONES.md.

Divergencias ya detectadas (se registran y no se resuelven en silencio)

Módulos externos (PDF) frente al nivel 0:
- CDSS (API 4): valida solo «al menos un síntoma cardinal». El nivel 0 pide «cardinal o dos secundarios», con P-01 abierto. El core conserva su propia validación (V01) y toma la API solo como fuente de la Patología sospechada (D-10, P-19). La estrategia de la CDSS se configura desde el core.
- Vouchers (API 3): tiene obtener, validar (fecha y no uso) y marcar como usado. Según D-19, el Gerente crea los Cupones y estos se asignan médico → paciente dentro del core. La vigencia es P-07. Propuesta: el core gestiona creación y asignación, y usa la API para validar y marcar el uso al aplicar al Pago. Se registra como pendiente.
- Obras sociales (API 6): expone el % de cobertura y una web para autorizar o rechazar. El nivel 0 dice que no se inventa cobertura parcial (P-06) y que el Administrativo registra autorizado o rechazado (ESC-14). Se guarda el catálogo, pero el % no se aplica. El alta del estudio en la API conserva el registro de la decisión por parte del Administrativo.
- FedEx (API 10): el core envía día, hora y lugar, y FedEx devuelve una URL de estado. ESC-21 dice que el Administrativo entrega a FedEx la URL del Sample set. Se adopta el contrato de la API y la diferencia se señala para revisar ESC-21.
- Recorridos (API 9): es deseable (P-11). La Orden del día sigue siendo fija para el Transportista.
- Sin API entre las 10: Ministerio, Facility de secuenciación y Bot de mensajería. Se implementan como simuladores internos (WBS t-3-11-7/9/10).
- Chatbot (S20, ESC-34, Análisis §2.9, zona 29): es Firme y no tiene fase asignada. Se consulta al usuario en 12 §3.6 (2026-11-21).

Modelo físico v1.3 frente al nivel 0:
- obra_social.porcentaje_cobertura y pago.porcentaje_cobertura chocan con P-06.
- autorización.pdf_decisión_judicial choca con D-20 y P-25: el reclamo es directo del Paciente.
- cupón no tiene cantidad ni grupo (D-19).
- Faltan el estado del Sample set (E19, Pompe urgente) y el origen por Transportista (D-18).
- El contador de inasistencias (D-16) se deriva de turno.inasistencia, pero su alcance es P-10.

Antes de escribir los modelos, analista-requerimientos completa este listado.

Fases

Las funciones que dependen de un stub muestran claramente que el dato es simulado. Las deseables de t-3-12 quedan fuera, salvo que el usuario las pida.

Índice de fases

| Fase | Objetivo | Estado | Archivo | Pantallas del prototipo | Escenarios clave |
|------|----------|--------|---------|-------------------------|------------------|
| 00 | Conciliación sin código: modelo v1.3 vs LEL/Escenarios, guías modelo_datos e integraciones | aprobado | plans/fases/00-conciliacion.md |  |  |
| 01 | Base técnica: apps, NinjaAPI, settings, auth sesión+CSRF, httpx | aprobado | plans/fases/01-base-tecnica.md |  |  |
| 02 | Modelo de dominio: Auditable, Rol, models por tabla v1.3, estados TextChoices, restricciones | aprobado | plans/fases/02-modelo-dominio.md |  |  |
| 03 | Integraciones: protocolo stub/HTTP, fábrica, SNOMED real, simuladores | aprobado | plans/fases/03-integraciones.md |  |  |
| 04 | Frontend React+Vite, tokens, shell prototipo, menús por rol; fix de la capa de integración (APIs reales, Grupo 4, 2026-11-19: `plans/features/integraciones/plan-fix-capa-integracion-apis-reales.md`) | aprobado | plans/fases/04-frontend.md | 22 pantallas (Login, 4 Médico, 4 Paciente, 4 Admin, 3 Transportista, 3 Bioinformático, 2 Gerente, 2 detalle) | Login, menús por rol, logout, rol/rol_nombre, guards, proxy /api |
| 05 | usuarios t-3-3 | aprobado | plans/fases/05-usuarios.md | login, Paciente_Perfil, autorregistro Médico/Admin/Gerente | ESC-01/02/05/07; P-09 |
| 06 | pacientes t-3-4 | pendiente | plans/fases/06-pacientes.md | Medico_AltaPaciente (SNOMED + CDSS + familiograma) | ESC-03/04/35–38/51/52/65/66 |
| 07 | estudios t-3-5 | pendiente | plans/fases/07-estudios.md | Medico_AltaEstudio, Medico_MisEstudios, Gerente_Catalogo | ESC-06/08/09/53–56/67/68/73 |
| 08 | gestion_economica t-3-6 | aprobado | plans/fases/08-gestion-economica.md | Admin_Presupuestos, Paciente_Presupuesto, Gerente_Cupones, Medico_Cupones | ESC-10–14/30–33/39/40/46/49/57–60/63/74 |
| 09 | extracciones t-3-7 | aprobado | plans/fases/09-extracciones.md | Paciente_Turno, Admin_Muestras (avisos) | ESC-15–18/41–43/50/61/69 |
| 10 | logistica t-3-8 | en curso | plans/fases/10-logistica.md | Transportista_Ruta/Parada, Admin_Muestras (lotes), Admin_Envios | ESC-19–23/44/45/71/72; D-08, D-18 |
| 11 | resultados t-3-9 | aprobado | plans/fases/11-resultados.md | Bio_Bandeja, Bio_Variantes, Bio_Informados, Paciente_Historial | ESC-24–29/47/62 |
| 12 | notificaciones t-3-10 y bandeja t-3-12-1 | pendiente | plans/fases/12-notificaciones.md | Admin_Bandeja, avisos | ESC-70/48; D-17 |
| 13 | metricas y almacen t-3-12-9 (tablero de la Dirección y almacén estrella) | aprobado | plans/features/metricas/plan-tablero-director.md | Director_Tablero (nueva, D-41) | D-41; P-15 (criterio del equipo) |

Notas fases en curso
- 06 Pacientes (2026-12-01): features 7 y 8 implementadas, integración completa con el Módulo de familiograma (contrato en `docs/integraciones/familiograma/CONTRATO_API.md`; plan `plans/features/pacientes/plan-familiograma.md`). Siguen pendientes CDSS/P-19 (3), V01 (5), P-01 (6) y Tutor (10). Las credenciales (9) se implementaron con D-33; su aceptación real depende de una credencial vigente de Avisos.
- 06 Pacientes (2026-12-07): estado por feature según `plans/fases/06-pacientes.md` (prevalece sobre la nota anterior). Implementadas: 1, 2, 3, 5 (D-31, aprobada), 7 y 8. Implementadas y pendientes de verificación en el repositorio: 4 (catálogo clínico), 6 (P-01 provisorio) y 9 (credenciales por correo). Sin empezar: 10 (Tutor, P-29). Feature 9: el envío programado con D-33 se incorporó a la fase 06 con su plan (`plans/features/pacientes/plan-credenciales-iniciales.md`): `avisar(estudio=None)`, envío después del commit, la contraseña fuera de `Aviso`, del log y de la respuesta, y una falla del envío que no revierte el alta. Abiertos: el reenvío de credenciales (decisión del usuario) y una credencial vigente de Avisos para la prueba real.
- 02 Modelo de dominio: completo y aprobado; incluye O26, historia por entidad, E18/E19 y concurrencia de turnos. Evidencia en features/completar-modelo-dominio.md; los P-xx permanecen en sus fases funcionales.
- 10 Logística: código aprobado el 2026-11-21 (`revisor-backend` iteración 3 y `revisor-calidad` iteración 3). Falta el recorrido manual en un día hábil y la sincronización del WBS t-3-8 para pasar a aprobado. Antes de aplicar las migraciones `logistica/0003` y `0004` en el Postgres compartido hay que avisar al equipo.
- 13 Tablero de la Dirección (2026-12-05): feature nueva por D-41 (decisión del proyecto), sin plan de fase propio; el alcance y los criterios de terminado están en el plan de la feature. Rama `feature/tablero-director`.
- 06, 07, 08 y 12: planes redactados y aprobados por `revisor-calidad` el 2026-11-21. Quedan bloqueados por las decisiones del usuario de §3 de cada plan.
- 07/08 — D-13/O23 (2026-12-07): activación global de Hallazgos secundarios con catálogo completo de Apigen, retiro selectivo al desactivar, idempotencia, Presupuesto sin cambiar la elección y conteo administrativo solo de Genes requeridos por Patologías. **APROBADO** por `revisor-backend` iteración 3 y `revisor-calidad`; 1077 tests backend OK/16 skips, typecheck, lint, 3 tests frontend y build OK. Detalle: `plans/features/estudios/plan-hallazgos-secundarios-conjunto.md`.
- 07/08 — ESC-57 (2026-12-08): **APROBADO** por `revisor-backend` y `revisor-calidad` en iteraciones 1 y 2. La salida administrativa distingue R efectivo (R global ∩ `Incluye`), M exclusivo y H exclusivo; sugiere el exceso de `|R∪M|` sobre cinco, conserva la revisión del Administrativo y no modifica la tarifa ni Presupuestos históricos. La intersección evita cargos por asociaciones globales no incluidas, sin limpiar el catálogo ni certificar integridad. H exclusivo no inventa recargo mientras P-04/P-22 siguen abiertos. Evidencia: 20 tests focalizados y 1209 tests backend OK/16 skips, Estudio real R=2/M=1/considerados=3/sugerencia=0, check y makemigrations --check OK, OpenAPI sincronizado, typecheck/lint/3 tests frontend/build OK. Detalle: `plans/features/gestion_economica/12-precalculo-genes-adicionales.md`.
- 06/07 — Corrección D-30 (2026-12-12): Alta Paciente autoincluye CDSS y admite Patologías manuales D-01 sin Apigen; Alta Estudio precarga todas y consulta Apigen para sus Genes. La instantánea `DiagnosticoPresuntivoGen` queda solo histórica; el selector filtra duplicados. Detalle: `plans/features/pacientes/plan-selector-patologias-y-apigen-estudio.md`.
- 05/06/12 — D-33 (2026-12-06): se implementaron el alta de Transportista por Administrativo y el envío programado de credenciales iniciales del Paciente. El autoregistro administrativo y las altas de Bioinformático/Gerente siguen en P-09; la aceptación real de Avisos requiere una credencial vigente. Detalle: `plans/features/usuarios/plan-credenciales-paciente-y-alta-transportista.md`.
- 12 Notificaciones y bandeja: el 2026-11-24 se implementaron la bandeja del Administrativo (t-3-12-1, criterio provisorio de P-23), los Avisos internos (t-3-12-3) y el dictado por voz (t-3-12-4, P-42) en `plans/features/bandeja-avisos-dictado/plan-bandeja-avisos-dictado.md`. Código aprobado por `revisor-backend` y `revisor-calidad`; falta el recorrido manual. El resto de la fase 12 sigue pendiente.
- 08 Gestión Económica: se agregó **Feature 6 — Pago con tarjeta simulada en cuotas y Factura C ARCA** (`plans/features/gestion_economica/06-pago-tarjeta-simulada.md`) en estado **aprobada**. Alcance: `cuotas_totales` (`1`/`3`/`6`/`12`) en `POST /gestion-economica/pagos`, persistencia en `Pago` con cálculo de importe por cuota, emisión automática de `ComprobanteARCA` (Factura C), y frontend `Presupuesto.tsx` con botón "Pagar con tarjeta", modal "Autocompletar tarjeta de prueba", validación de tarjeta solo en cliente, selector de cuotas con preview USD/ARS, auto-refresco del historial y acceso directo a "Ver Factura C (ARCA)".

**Actualización WBS Fase 01 (2026-11-14):** fase marcada s: "hecho" con h: "2026-11-14" al quedar APROBADO por revisor-calidad (iteración 2). t-3-1-5: «React + Vite» anotado (2026-11-07). t-3-11: hojas reescritas para 10 APIs del PDF con clientes Avisos/Chatbot/Recorridos + Ministerio/Facility/Bot como simuladores internos. Divergencias documentadas con prevalencia nivel 0.

**Actualización WBS Fase 04 (2026-11-17):** fase marcada s: "hecho" con h: "2026-11-17" al quedar APROBADO por revisor-calidad. 22 pantallas base navegables (Login + 19 menú + 2 detalle), login/logout con sesión Django+CSRF, menús por 6 roles, guards de ruta, proxy /api, botón logout en Header, tokens CSS, TypeScript confirmado. Evidencia: build OK, lint OK, typecheck OK, login/3 roles probados contra backend real (Fases 1-2).

**Actualización WBS Fase 05 (2026-11-18):** fase marcada s: "hecho" con h: "2026-11-18" al quedar APROBADO por revisor-calidad. 3 features: Autoregistro Médico (ESC-01) con `GET /especialidades`, `POST /registro/medico` y `RegistroMedico.tsx`; Perfil Paciente con `GET/PATCH /perfil` (solo tel/email) y `Perfil.tsx` actualizado; Primer acceso ESC-05 con redirección obligatoria en guards (`debe_cambiar_contrasena`), `CambiarContrasena.tsx`, refresh `me()` tras cambio. Tests backend 30/30, frontend build/lint/typecheck OK. Bloqueos P-09 respetados en ese momento (sin /registro/admin/gerente/transportista/bio); D-33 habilitó posteriormente solo Transportista.

**Actualización WBS Fase 05 - UX/UI (2026-11-19):** mejoras de usabilidad aplicadas sobre la Fase 05 aprobada: (1) Botón hamburguesa visible en escritorio y móvil (`Header.tsx` + `Shell.tsx`), colapsa/despliega `Sidebar` en desktop y móvil; (2) `Header` visible en rutas públicas `/login` y `/registro/medico` con "Sin sesión", sin hamburguesa ni logout; (3) Separación formulario-botón unificada a 16px usando `var(--space-lg)` en 6 botones de submit; (4) `PasswordInput` con asterisco único automático cuando `required`; (4) `Login (usuario)` ancho completo en `RegistroMedico.tsx`; (5) `CambiarContrasena.tsx` sin botón "Cerrar sesión" duplicado; (6) `telefono` obligatorio en `RegistroMedicoIn` (ESC-01) y validación cliente. Tests 30/30, build/lint/typecheck OK.

**Actualización WBS Fase 08 - Features 1-4 (2026-11-20):** Features 1-4 de la Fase 08 completadas:
- Feature 1: Presupuestos y Obras Sociales — emisión de presupuesto por Admin, catálogo OS (solo lectura, D-25), decisión Autorizada/Rechazada por Admin + `_registrar_cobertura`, reclamo informativo Paciente (D-20, P-25).
- Feature 2: Integración y Flujo de Cupones — cliente HTTP real Grupo 4 (`CUPONES-API.md`), estados `disponible→medico→paciente→usado`, vencimiento 30d, `select_for_update` (CT-06/07), migración `Cupon.fecha_vencimiento` + `estado`.
- Feature 3: Pago Particular Simulado, Instancias y Canje — pago atómico con cupón en `POST /api/pagos`, endpoint auxiliar `/aplicar-cupon`, `_registrar_pago` idempotente (O26), nueva instancia >5 inasistencias (D-16) conserva pago anterior.
- Feature 4: Conexión Frontend de las 4 Pantallas — `Admin_Presupuestos`, `Paciente_Presupuesto`, `Gerente_Cupones`, `Medico_Cupones` conectados a endpoints reales, nuevo endpoint `GET /cupones/paciente`, cumplimiento D-19/D-25/D-20/D-16.
Tests backend 94/94 (10 skipped), frontend build/lint/typecheck OK.

**Actualización WBS Fase 08 - Features 1-3 (2026-11-20):** Features 1-3 de la Fase 08 completadas:
- Feature 1: Presupuestos y Obras Sociales — emisión de presupuesto por Admin, catálogo OS (solo lectura, D-25), decisión Autorizada/Rechazada por Admin + `_registrar_cobertura`, reclamo informativo Paciente (D-20, P-25).
- Feature 2: Integración y Flujo de Cupones — cliente HTTP real Grupo 4 (`CUPONES-API.md`), estados `disponible→medico→paciente→usado`, vencimiento 30d, `select_for_update` (CT-06/07), migración `Cupon.fecha_vencimiento` + `estado`.
- Feature 3: Pago Particular Simulado, Instancias y Canje — pago atómico con cupón en `POST /api/pagos`, endpoint auxiliar `/aplicar-cupon`, `_registrar_pago` idempotente (O26), nueva instancia >5 inasistencias (D-16) conserva pago anterior.
Tests backend 91/91 (10 skipped), frontend build/lint/typecheck OK.

Seguimiento del WBS (ArtifactData, colección nodes, con if_version)

- Al aprobar el plan:
  - t-3-1-5: anotar «React + Vite», decidido el 2026-11-07.
  - t-3-11: reescribir sus hojas para que coincidan con las 10 APIs del PDF (agregar los clientes de Avisos, Chatbot y Recorridos) y marcar Ministerio, Facility y Bot como simuladores internos.
  - Agregar en d las divergencias de arriba, con la nota de que prevalece el nivel 0.
- Por fase: poner s: "curso" al empezar y s: "hecho" con h: <fecha> al quedar APROBADO por revisor-calidad.
- Los responsables (r) y los plazos no se tocan.

Documentación de nivel 1 a actualizar

- app/AGENTS.md:
  - Cómo correr el frontend.
  - Cómo testear: poetry run python manage.py test con SQLite, sin DATABASE_URL.
  - Variables de integraciones.
  - Criterios técnicos derivados: React+Vite, sesión+CSRF y la fábrica stub/HTTP.
- app/README.md, app/docs/README.md y las guías nuevas de la Fase 0.
- app/plans/fases/NN-*.md, uno por fase.
- Estructura_Repositorio_Exoma.md (nivel 0) dice «frontend pendiente». Se propone al usuario actualizarlo; no se cambia sin su consentimiento.

Verificación

- poetry run python manage.py check y makemigrations --check --dry-run, que no tocan la base.
- poetry run python manage.py test con DATABASE_URL vacío, así usa SQLite temporal y no Postgres. Cubre las reglas de cada fase: genes obligatorios (D-12), más de 5 inasistencias (D-16), lote de 10 con Pompe urgente (D-08) y transiciones de estado.
- Smoke test real de SNOMED con la clave del .env.
- Frontend: npm run build y npm run lint. Recorrido manual con runserver (SQLite) + npm run dev, comparando cada pantalla con su .dc.html en Chrome (claude-in-chrome).
- Por fase: revisor-backend y revisor-calidad en APROBADO.

Actualización 2026-11-15: GenLab incorporado al flujo técnico mediante docs/guias/conciliacion_genlab.md. WBS compartido: posteriormente actualizado mediante UI a 5/5 entregables del modelo hechos (2026-11-15). Recarga no verificada por detención de Computer Use. Copia estática, responsables y plazos conservados.