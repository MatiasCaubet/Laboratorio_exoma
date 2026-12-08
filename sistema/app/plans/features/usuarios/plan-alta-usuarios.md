# Plan — Alta de usuarios internos por el Administrativo (D-47)

**Fase:** usuarios (transversal).

**Objetivo:** que el Administrativo pueda dar de alta, desde una sola pantalla, cuentas de Gerente médico, Transportista, Bioinformático y Director/a del laboratorio. Hasta ahora solo podía crear Transportistas (D-33).

Instrucción del usuario del 2026-12-08. El usuario aceptó la recomendación de que el Administrativo **no** dé de alta a otros Administrativos.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08.
- P-09 sigue abierto en las fuentes. Ninguna fuente prohíbe que el Administrativo dé de alta estos roles, así que es una aclaración del proyecto.
- La decisión desplaza:
  - el autorregistro heredado del Gerente (ESC-07);
  - el del Administrativo (ESC-02);
  - el rol opcional S09 (P-11).
- O43 no le da atributos propios al Bioinformático ni al Gerente. No se piden matrícula ni especialidades al Gerente (`modelo_datos` #18).
- El contrato del Módulo de cupones admite un solo gerente por grupo (403).
- Pendientes nuevos:
  - P-69: baja, edición y reseteo de contraseña;
  - P-70: cantidad de Gerentes frente al Módulo de cupones;
  - P-71: datos propios del Gerente.

**Skills aplicadas:** `django-ninja-api`, `ninja-react-contract`, `api-error-handling`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** aprobado (revisor-backend iteración 1, revisor-calidad iteración 2, 2026-12-08). WBS compartido sincronizado el 2026-12-08 (t-3-3-2 a t-3-3-5).

## Diseño
### Backend (`usuarios`)
- `registrar_usuario_interno(actor, data)`:
  - rol Administrativo;
  - roles permitidos: Gerente médico, Transportista, Bioinformático y Director/a (otro rol: `DatosInvalidos`);
  - datos obligatorios: nombre, apellido, teléfono, login, email y contraseña inicial, validados con `AUTH_PASSWORD_VALIDATORS`;
  - login o email repetido: 409 con mensaje único;
  - crea la cuenta con `debe_cambiar_contrasena=True` y no envía nada por correo.
- **Provincia:**
  - obligatoria solo para el Transportista y bloqueada al asignarla (D-33, S07);
  - para los demás roles se rechaza (422);
  - inexistente: 404; ocupada: 409.
- `registrar_transportista` y su endpoint (D-33) se conservan y delegan en el servicio nuevo.
- Endpoint `POST /api/usuarios/registro/usuario` (`AltaUsuarioIn` → 201 `UsuarioOut`), con 401, 403, 404, 409 y 422.

### Frontend
- `pages/admin/AltaUsuario.tsx` (antes `AltaTransportista.tsx`):
  - primero se elige el rol, con una descripción de qué hace cada uno;
  - la provincia aparece solo para el Transportista;
  - para el Gerente médico se advierte la restricción del Módulo de cupones;
  - antes de crear la cuenta se confirma el rol con `useConfirmar`, porque no se puede editar ni dar de baja (P-69);
  - el resultado se avisa con un toast, y un mensaje persistente recuerda entregar el usuario y la contraseña por un medio fuera del sistema;
  - cambia el comportamiento de `/registro/transportista`: un login o email duplicado ahora devuelve 409 (antes 422), igual que el endpoint nuevo. El frontend ya no usa ese endpoint.
- Menú: «Alta de usuario» (`/admin/usuarios/alta`). `/admin/transportistas/alta` redirige a la página nueva.
- `services/auth.ts` (`altaUsuario`) y `types` (`AltaUsuarioPayload`, `RolAltaUsuario`).

## Checklist
- [x] Consulta a `analista-requerimientos`.
- [x] Servicio, endpoint, schema y contrato TypeScript (`test_ct_alta_usuario_coincide_con_typescript`).
- [x] Checklist de endpoint: `requiere_rol(ADMINISTRATIVO)`, 401/403/404/409/422 con tests, Provincia bloqueada y sin contraseña en la respuesta.
- [x] Frontend: `tsc`, lint y build.
- [x] `revisor-backend` APROBADO (iteración 1; observaciones aplicadas: roles del schema tomados de `roles.py` y textos de los pendientes).
- [x] `revisor-calidad` APROBADO (iteración 2; la 1 pidió reflejar D-47 en CONTEXTO_DOMINIO).

## Cómo se verifica
`usuarios/tests_alta_usuario.py` cubre:
- cada rol con cambio de contraseña obligatorio, sin correo y sin contraseña en la respuesta;
- Transportista con Provincia libre y Provincia ocupada (409);
- Provincia solo para el Transportista (422 y 404);
- roles no permitidos (Administrativo, Paciente, Médico tratante);
- 401, 403 y duplicados (409);
- validaciones (422).

`usuarios/tests_transportista.py` (D-33) sigue pasando sin cambios.

## Notas
- Las cuentas de Administrativo se crean con el superusuario de Django o con `cargar_usuarios_prueba` en desarrollo.
- Sin migraciones: los roles ya existen en el catálogo (`cargar_datos_iniciales`).
