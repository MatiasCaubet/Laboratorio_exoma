# Plan — Credenciales del Paciente y alta de Transportista por Administrativo

**Fases:** 05, 06 y 12 (WBS t-3-3/t-3-4 y avisos)

**Objetivo:** implementar el envío de credenciales iniciales del Paciente por correo (ESC-03/05) y el alta de Transportista por el Administrativo del laboratorio central, decidida expresamente por el usuario el 2026-12-06. Auditar además el autoregistro del Administrativo (ESC-02), sin agregarlo en este alcance. No crear altas para Bioinformático ni Gerente médico.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-06. El autoregistro del Administrativo existe en ESC-02 pero no está implementado; su protección sigue en P-09 y no se resuelve aquí. Transportista usa `Usuario` + `Rol=Transportista` y una única Provincia existente (S07, R3), sin alta de Provincias (P-27). El Administrativo elige una contraseña inicial que deberá cambiar en el primer acceso, sin enviarle correo ni inventar un canal de entrega. Paciente conserva login=DNI y contraseña aleatoria, con correo que explica el cambio obligatorio. Módulo Avisos: aceptación asíncrona, no entrega garantizada; idempotencia por Paciente y `Aviso.id_estudio=null`. P-30: solo correo.

**Skills aplicadas:** `django-ninja-api`, `pytest-ninja`, `api-error-handling`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** aprobado por `revisor-backend` y `revisor-calidad` (iteración 2); integración real pendiente de una credencial válida de Avisos.

## Checklist de pasos
- [x] Registrar la decisión D-33 de alta de Transportista por Administrativo y conservar en P-09 las altas de Bioinformático/Gerente y la protección del autoregistro administrativo.
- [x] Adaptar `avisar` para `estudio=None` y devolver si el proveedor aceptó el aviso.
- [x] Enviar tras el commit, solo para Pacientes nuevos, DNI + contraseña inicial + instrucción de cambio en primer acceso; sin contraseña en API, logs ni `Aviso`.
- [x] Informar en Alta Paciente que el envío quedó programado tras el alta, sin afirmar aceptación ni entrega.
- [x] Agregar schemas, servicio y endpoint `POST /api/usuarios/registro/transportista`, solo Administrativo.
- [x] Agregar `GET /api/usuarios/provincias/disponibles` para elegir una Provincia libre.
- [x] Validar rol, datos obligatorios, duplicados, contraseña y Provincia ocupada; `debe_cambiar_contrasena=True`.
- [x] Agregar pantalla administrativa con nombre, apellido, teléfono, correo, login, contraseña y Provincia; ruta y menú.
- [x] Tests de aceptación, permisos, duplicados, idempotencia y fallos de Avisos; typecheck/lint/build y suite completa.
- [x] Revisar con `revisor-backend` hasta APROBADO y luego `revisor-calidad` (ambos APROBADO en iteración 2).

## Archivos que toca
- `sistema/DECISIONES.md`, `CONTEXTO_DOMINIO.md`, `AGENTS.md` y `sistema/app/AGENTS.md`.
- `sistema/app/notificaciones/services.py`.
- `sistema/app/pacientes/{services.py,controller.py,schemas.py,tests*.py}` y frontend de Alta Paciente.
- `sistema/app/usuarios/{controller.py,services.py,schemas.py,tests.py}` y frontend de usuarios/rutas/menú/tipos.
- `sistema/app/extracciones/models.py` solo lectura de Provincia.

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` desde `sistema/app`.
- Frontend: `npm.cmd run test`, `npm.cmd run typecheck`, `npm.cmd run lint` y `npm.cmd run build`.
- Migraciones: `makemigrations --check --dry-run`, sin migrar PostgreSQL compartido.
- Avisos: stub idempotente y prueba HTTP real de solo aceptación al correo de prueba indicado por el usuario, sin imprimir clave ni contraseña.
- Checklists: endpoint, contrato Ninja↔React y UI.
- Revisión: `revisor-backend` iterando hasta APROBADO y compuerta final `revisor-calidad`.

## Notas
- Avisos `200/202` significa aceptado, no entregado. Como el envío ocurre en `on_commit`, la respuesta del alta no incluye su resultado: la UI informa que quedó programado, nunca aceptado ni entregado.
- La contraseña del Paciente no se devuelve por API ni se escribe en logs ni en el modelo `Aviso`.
- El alta del Transportista no incluye envío de credenciales ni un canal nuevo: el Administrativo elige la contraseña inicial.
- Seleccionar un Paciente existente no regenera ni reenvía credenciales.
- No se implementa autoregistro del Administrativo, alta de Bioinformático ni alta de Gerente médico en esta feature.

## Evidencia de ejecución (2026-12-06)
- Pacientes y Usuarios tras corrección CT-O1: **296 tests OK**.
- Suite completa tras corrección CT-O1: **701 tests OK, 14 omitidos preexistentes**; focalizada de credenciales y Transportista: **14 tests OK**. Los duplicados de login/email y el `IntegrityError` de cuenta devuelven 409.
- Frontend: **3 tests OK**, lint, `tsc -b` y build **OK**.
- `makemigrations --check --dry-run`: **No changes detected**.
- Avisos real: la llamada fue rechazada por credenciales inválidas del proveedor. La aceptación real del correo queda pendiente de una clave vigente; no se afirma envío ni entrega.
- Recorrido Chromium del alta de Transportista: provincias cargadas, formulario completo, alta 201, confirmación visible, formulario reiniciado y Provincia ocupada retirada del listado. Se verificaron rol, hash, cambio obligatorio, asignación y ausencia de Aviso; los datos QA se eliminaron después.

## Cierre de seguimiento
- [x] Documentación actualizada con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
