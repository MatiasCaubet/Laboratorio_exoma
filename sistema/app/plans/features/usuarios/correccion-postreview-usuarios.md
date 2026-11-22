# Plan — Corrección post-review del módulo usuarios

**Fase:** 05

**Objetivo:** Corregir los defectos que `/code-review` (2026-11-21) encontró en el autorregistro del Médico tratante (ESC-01) y en el perfil del Paciente, sin cambiar el alcance funcional de la fase 05.

**Análisis:** Consulta a `analista-requerimientos` del 2026-11-21:
- ESC-01 no exige aprobación previa y acepta la matrícula declarada sin verificación externa (restricción de ESC-01). Que el Médico quede con sesión iniciada al registrarse no está documentado: es **Criterio técnico derivado**.
- El correo del Paciente es el canal de las credenciales iniciales y de los Avisos (ESC-03 ep. 13, ESC-05 ep. 1, LEL O41, P-30). Que no se pueda vaciar desde el perfil es **Criterio técnico derivado**. El caso «pacientes sin correo» sigue abierto (Análisis §5, zona 24).
- Ningún uso documentado depende del teléfono, así que se puede vaciar.
- No hay reglas documentadas de complejidad de contraseña ni de formato de correo. Se aplican `AUTH_PASSWORD_VALIDATORS` y `validate_email` de Django como **Criterio técnico derivado**.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (§4, §5, §7, §12)

**Estado:** aprobado (2026-11-21). revisor-backend iteración 3 y revisor-calidad iteración 2.

## Checklist de pasos
- [x] Restaurar `plans/plan-global-implementacion.md` a HEAD. La copia de trabajo había vuelto a una versión vieja del índice de fases.
- [x] `POST /api/usuarios/registro/medico`:
  - inicia la sesión con `auth_login` después de crear el usuario;
  - aplica `validate_password` y una validación de formato de email;
  - normaliza el email (recorta espacios y pasa a minúsculas) y compara duplicados con `iexact`;
  - quita IDs de especialidades repetidos;
  - envuelve en un `atomic` anidado la creación de Persona y Usuario, de modo que un `IntegrityError` se traduce en 422 sin `persona.delete()` manual;
  - saca del controller el `except Exception` y los códigos 400 y 409.
- [x] `GET /api/usuarios/perfil` declara 422 en `response`.
- [x] `PATCH /api/usuarios/perfil`:
  - el email no se puede vaciar, se normaliza y se valida con el validador de Django;
  - `""` vacía el teléfono;
  - un `IntegrityError` en el save se traduce en 422.
- [x] Frontend `useAuth.tsx`: las funciones del contexto usan `useCallback` y el valor usa `useMemo`.
- [x] Frontend `Perfil.tsx`: el email es obligatorio en el formulario, `""` vacía el teléfono y el perfil se carga una sola vez.
- [x] Tests de regresión (11 nuevos) en `usuarios/tests.py`.
- [x] revisor-backend, iteración 1: NO APROBADO (V11). Los 422 devolvían `detail` como lista y la SPA mostraba «Datos inválidos.».
- [x] Corrección de la iteración 1:
  - los controllers de `usuarios` devuelven `detail` como texto (`" ".join(exc.messages)`);
  - `RegistroMedico.tsx` muestra `err.message` (se quitó la rama muerta);
  - se agregó `max_length` en `RegistroMedicoIn` y `PerfilPacienteIn`, alineado con las columnas;
  - `refreshUser` quedó estable (sin `authChecked`);
  - `app/AGENTS.md` pasó a v1.5, con copia de la v1.4 en `historial/`;
  - 2 tests nuevos: `detail` como texto y teléfono demasiado largo.
- [x] revisor-backend APROBADO (iteración 2).
- [x] revisor-calidad APROBADO (iteración 1).

## Archivos que toca
- sistema/app/usuarios/services.py
- sistema/app/usuarios/controller.py
- sistema/app/usuarios/schemas.py
- sistema/app/usuarios/tests.py
- sistema/frontend/src/hooks/useAuth.tsx
- sistema/frontend/src/pages/paciente/Perfil.tsx
- sistema/frontend/src/pages/RegistroMedico.tsx
- sistema/frontend/src/pages/CambiarContrasena.tsx
- sistema/frontend/src/pages/transportista/Perfil.tsx
- sistema/frontend/src/services/password.ts (nuevo)
- sistema/historial/app_AGENTS_v1.4_2026-11-19.md (copia de la versión anterior)
- sistema/app/AGENTS.md (criterios técnicos derivados)
- sistema/app/plans/plan-global-implementacion.md (restaurado a HEAD, sin cambios)

## Cómo se verifica
- Tests:
  - `poetry run python manage.py test --settings=config.test_settings`: 184 tests, OK (3 skipped). Antes había 180 (iteración 1) y 182 (iteración 2).
  - Solo `usuarios`: 45 tests, OK.
- Frontend: `npm run typecheck`, `npm run lint` y `npm run build` pasan sin errores.
- Checklist por endpoint (`.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`):
  - **POST /registro/medico**
    - Contrato: `Schema` explícito; `response={201, 422}`. Sin 409: los duplicados se mantienen en 422, como en los tests vigentes de la fase 05.
    - Capas: el controller solo traduce errores e inicia la sesión; las reglas están en el servicio.
    - Acceso: público con CSRF (ESC-01).
    - Errores: los mensajes no exponen excepciones internas.
    - Tests: caso feliz, sesión iniciada, contraseña débil, email inválido, duplicado sin distinguir mayúsculas, especialidades repetidas, carrera con `IntegrityError`.
  - **GET /perfil**
    - `response={200, 403, 422}`.
    - Test nuevo: usuario con rol Paciente sin fila `Paciente` recibe 422.
  - **PATCH /perfil**
    - `response={200, 403, 422}`.
    - Tests nuevos: vaciar el teléfono, rechazar email vacío y detectar duplicado sin distinguir mayúsculas.
  - No aplican transiciones de estado ni recursos ajenos (404).
- Revisión: revisor-backend (iterar hasta APROBADO) y luego revisor-calidad.

## Notas
- Fuera de alcance de esta corrección:
  - la revisión técnica de la fase 10 (logística), que se mergeó sin revisor-backend ni revisor-calidad;
  - la creación de los planes de las fases 06, 07, 08 y 12.

  Ambas quedan pendientes en el plan global.
- Siguen pendientes técnicos el rate limiting del login y del cambio de contraseña (app/AGENTS.md). El registro público también queda sin rate limiting.

- Observaciones de revisor-calidad que no bloquean. Se corrigieron el 2026-11-21 a pedido del usuario; ver «Iteración 2»:
  - La prevalidación de contraseña del cliente no coincide con la política del backend:
    - RegistroMedico.tsx exige mayúscula, minúscula, número y carácter especial;
    - Perfil.tsx exige solo 8 caracteres;
    - el backend aplica `AUTH_PASSWORD_VALIDATORS`.

    Hay que unificarlas o registrar el criterio.
  - En el registro, el teléfono es obligatorio en el cliente pero el backend acepta `""`. ESC-01 ep. 3 no dice si es obligatorio. Hay que alinear ambos lados y registrar el criterio.
  - Un Paciente existente sin correo no puede guardar solo el teléfono desde la UI, porque Perfil.tsx exige el email. Depende del caso abierto «pacientes sin correo», asociado al 2FA en el Análisis §5 zona 24. No se resuelve en silencio.
  - Los 422 del registro público distinguen login de email ya existentes, lo que permite enumerar cuentas. Es un comportamiento heredado, que se suma al rate limiting pendiente.
  - Vocabulario: el título de la pantalla debería ser «Registro de Médico tratante».
  - Detalles de código: el import local de `Declara` y espacios al final de línea en `services.py`.

## Iteración 2 — observaciones de revisor-calidad (2026-11-21)
- [x] **Política de contraseñas:**
  - nuevo `frontend/src/services/password.ts`, que replica en el cliente las reglas locales del backend (8 caracteres como mínimo y no solo números);
  - lo usan RegistroMedico, CambiarContrasena, paciente/Perfil y transportista/Perfil;
  - el backend conserva la política completa.
- [x] **Teléfono en el registro:** el backend rechaza matrícula, nombre, apellido, teléfono y login en blanco y guarda los valores sin espacios al inicio ni al final. El cliente ya no manda `undefined`.
- [x] **Paciente sin correo:** puede guardar solo el teléfono. El email vacío no se envía si el Paciente nunca lo tuvo. Si lo tenía, vaciarlo sigue dando error.
- [x] **Enumeración de cuentas:** el login o email duplicado devuelve un único mensaje (`MENSAJE_CUENTA_EXISTENTE`).
- [x] **Vocabulario:** el título dice «Registro de Médico tratante».
- [x] **Detalles de código:** el import de `Declara` pasa al nivel de módulo y se quitaron los espacios al final de línea en `services.py`.
- [x] **Tests nuevos:** `test_esc01_registro_telefono_en_blanco_422` y `test_esc01_registro_duplicado_no_revela_cual_existe`.
- [x] **Plan:** se completó «Archivos que toca» con `frontend/src/services/password.ts`, `CambiarContrasena.tsx` y `transportista/Perfil.tsx`.
- Salida real:
  - suite completa: «Ran 184 tests — OK (skipped=3)»;
  - `npm run typecheck`, `npm run lint` y `npm run build`: OK.
- [x] revisor-backend APROBADO (iteración 3). Después del veredicto se ajustaron el texto de `AYUDA_CONTRASENA` y el test de duplicados (422 en ambos casos).
- [x] revisor-calidad APROBADO (iteración 2).

## Cierre de seguimiento
- [x] Documentación actualizada (app/AGENTS.md v1.5 y este plan). El índice global no cambia: la fase 05 ya está aprobada.
- [ ] Sincronización del WBS compartido pendiente: es una corrección dentro de la fase 05, ya marcada como hecha, así que no cambian estados ni responsables.
