# Plan — Información familiar y Familiograma (features 7 y 8 de la fase 06)

**Fase:** 06 (WBS t-3-4, con t-3-11-4 «Cliente y simulador del Módulo de familiograma»)

**Objetivo:** integración completa con el Módulo de familiograma (módulo adicional 1). Abarca cuatro partes:
- El Médico tratante registra la Información familiar del Paciente. Puede hacerlo en el alta o después.
- El sistema la envía al módulo, recibe el Familiograma y lo asocia al Paciente.
- Todo cambio en la Información familiar desactualiza el Familiograma, y nunca se presenta como actual uno que no la refleje (D-11, CA-02).
- La pantalla Medico_AltaPaciente queda conectada, y se agrega una pantalla de Información familiar del Paciente.

Pedido del usuario del 2026-12-01: pasar `Modulo de familiograma.pptx` a MD, integrarlo a la documentación y luego hacer la integración completa usando la clave del Grupo 4.

**Contrato:** `docs/integraciones/familiograma/CONTRATO_API.md`. Su §11 recoge lo verificado contra el servicio real el 2026-12-01: formato de error, reglas de deducción de vínculos y el 502 del evaluador.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-01. Trazas:
- LEL v3.2: S01 I26 e I62–I64; S02 I15 e I18; S14 I1–I3; O22 I1–I7; O46 I1–I4.
- Escenarios: ESC-03 ep. 9; ESC-04; ESC-36 (restricción: que falte el Familiograma no impide el alta); ESC-38 ep. 2; ESC-65; ESC-66.
- Decisiones: D-11, D-15, D-23 y D-26 (D-26 solo como límite: no se extiende al Familiograma). PO-20261021 §2 y CA-02. CT-01 y CT-03.
- Pendientes: P-01, P-20, P-33, P-34 y P-43; Análisis v1.1 §2.2 y §5 zona 25.

**Decisiones provisorias del usuario que aplican (fase 06 §3, 2026-11-28):**
- P-20 (a): el Familiograma se regenera **al guardar**.
- P-34 (a): se guarda el **SVG** que devuelve el módulo y la diferencia con el PDF del LEL queda señalada.

Ninguna de las dos resuelve el P-xx correspondiente. Se registran en DECISIONES (filas P-20 y P-34), que hoy no las mencionan.

**Skills aplicadas:** `django-ninja-api`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`, `react-feature-ui`, `exoma-ux-ui`.

**Estado:** implementado. `revisor-backend` APROBADO (iteración 3, 2026-12-01). `revisor-calidad` APROBADO (iteración 2, 2026-12-01; en la 1 marcó V5: el rótulo «Estudios de mis pacientes» de D-15).

## Criterios técnicos derivados (CT, no son decisiones del PO)

**Datos y modelo**
1. **Datos del familiar:**
   - Del LEL (O46): parentesco, nombre, Síntomas y diagnóstico conocido.
   - Del contrato del módulo: apellido (obligatorio en el contrato); sexo, edad y fallecido, opcionales.
   - El familiar se guarda como `Persona`, sin DNI ni correo (modelo_datos ajuste 15). No se piden más datos personales (zona 25).
2. **Parentesco:** `Familiar.codigo_parentesco` (0–15, del catálogo `GET /parentescos`, sin el 0) y `Familiar.parentesco` con la etiqueta del catálogo.
3. **Síntomas del familiar:** `Manifiesta`, con el mismo buscador SNOMED y la misma confirmación P-33 que los del Paciente.
4. **Diagnóstico conocido:** `TieneUnDiagnosticoConocidoDe` con Patologías del catálogo del core (modelo conceptual R9).
5. **Envío al módulo:**
   - Síntomas: `{codigo: SCTID, nombre: término}`.
   - Diagnósticos: `{codigo: "PAT-<id>", nombre}`.
   - No se fabrica un mapa de equivalencia con el catálogo provisorio del módulo (P-33; GenLab P06). Las advertencias del módulo se conservan.
6. **Persona 0 (el Paciente):**
   - nombre y apellido de su Persona;
   - edad en años (con 2 decimales) calculada desde `fecha_nacimiento`;
   - sexo omitido (`no_identificado`), porque el Paciente no tiene sexo en V01;
   - sin síntomas ni diagnósticos: los del Paciente no forman parte de la Información familiar (O46).
7. **`opciones.reglaSospecha`:** no se envía. La validación es V01 del core (D-23), y el evaluador del módulo hoy responde 502.

**Generación y CT-01**
8. **Versión del origen (CT-01, versiones):**
   - `Paciente.version_informacion_familiar` se incrementa con cada cambio de la Información familiar.
   - Cada `Familiograma` guarda `version_origen`.
   - Un Familiograma es **actual** si `desactualizado=False` y su `version_origen` coincide con la versión vigente.
   - Al cambiar la Información familiar se marcan como desactualizados los anteriores.
   - Si una generación termina después de otro cambio (carrera), se guarda ya desactualizada. Así se cumple D-11 aunque haya concurrencia.
   - Se conserva el historial (0..N, la FK física). El modelo conceptual R10 dice 0..1; la diferencia se señala en el modelo conceptual (nota «si se versiona, pasa a 0..N»).
9. **Formato (P-34 a):**
   - Se guarda el SVG en `archivo_pdf`, sin renombrar el campo (CT-03), con `tipo_contenido`, `advertencias` y `simulado`.
   - Va en `MEDIA_ROOT/familiogramas/`, sin ruta pública.
10. **Momento de la generación (P-20 a):**
    - Se genera al guardar: en el alta, si hay Información familiar, y en cada `PUT` de la Información familiar.
    - La llamada HTTP va **fuera** de la transacción.
    - Si el módulo falla, el guardado no falla, porque el Familiograma es opcional (ESC-36):
      - la respuesta informa `familiograma.estado = "no_generado"` y el motivo;
      - lo anterior queda desactualizado;
      - el Médico puede reintentar con `POST …/familiograma`.
11. **Errores del módulo:**
    - 422: muestra el texto de `detalles` al Médico, que lo cargó. Por ejemplo: «"Ana" (abuelo/a materno/a) necesita un progenitor de sexo mujer».
    - 401, 5xx o timeout: mensaje genérico de servicio no disponible.

**Acceso y límites**
12. **Acceso (provisorio, P-43):**
    - Solo el Médico tratante, con el alcance D-32 de `pacientes_visibles`: `id_medico_alta=actor` o Pacientes con al menos un Estudio solicitado, incluidos propios sin Estudio.
    - El alta genera el Familiograma inicial dentro del mismo pedido y devuelve la imagen en la respuesta.
    - Límite conocido original de esta feature: el Médico que dio de alta a un Paciente sin Estudio no podía editar ni reintentar hasta crear un Estudio (P-43). **Actualización D-32 (2026-12-05):** el alcance vigente incluye `id_medico_alta=actor` además de Estudios solicitados, por lo que propios sin Estudio sí pueden usar estos endpoints; Pacientes ajenos siguen excluidos y P-43 continúa abierto para el alcance general.
    - Ni el Paciente, ni el Bioinformático, ni el Administrativo ven el Familiograma: ninguna fuente lo respalda.
13. **Paciente existente en el alta:** se ignora la Información familiar enviada, igual que el resto de los datos (feature 1).
14. **Topes:**
    - 30 familiares por Paciente.
    - 20 síntomas y 5 diagnósticos por familiar.
    - Edad entre 0 y 130.
    - Así el cuerpo se mantiene muy por debajo de 1 MiB (límite del módulo, 413).
15. **Visualización:** el SVG se sirve por `GET /api/pacientes/{id}/familiograma` con `Content-Type: image/svg+xml`, `X-Content-Type-Options: nosniff` y CSP `default-src 'none'`. La SPA lo muestra siempre con `<img>`, nunca insertado como HTML.

## Endpoints (router `pacientes`, auth de sesión, solo el Médico tratante)

| Método y ruta | Qué hace |
|---|---|
| `POST /api/pacientes/` | Agrega `familiares` (opcional) al alta. La respuesta agrega `familiograma` (estado, mensaje, advertencias y el SVG en base64 si se generó) |
| `GET /api/pacientes/parentescos` | Catálogo del módulo, sin el 0 (paciente) |
| `GET /api/pacientes/{id}/informacion-familiar` | Familiares y estado del Familiograma: actual, desactualizado o inexistente |
| `PUT /api/pacientes/{id}/informacion-familiar` | Reemplaza la lista (ESC-65), desactualiza (D-11) y regenera (P-20 a, ESC-66) |
| `POST /api/pacientes/{id}/familiograma` | Regenera a partir de la Información familiar vigente (reintento) |
| `GET /api/pacientes/{id}/familiograma` | Descarga el SVG del último generado. 404 si no hay. Cabecera `X-Familiograma-Actual` |

## Checklist de pasos
- [x] Contrato en MD: `docs/integraciones/familiograma/CONTRATO_API.md`, con la imagen de ejemplo y la verificación contra el servicio real.
- [x] Consulta a `analista-requerimientos` (2026-12-01).
- [x] Documentación: `docs/guias/integraciones.md` (§7 Familiograma y fila de §6), `DECISIONES.md` (filas P-20 y P-34 con las decisiones provisorias) y `app/AGENTS.md` (criterio técnico «Familiograma»).
- [x] Adaptador `integraciones/familiograma/`: 422 → `InformacionFamiliarNoRepresentable` con los `detalles`; validación local de parentesco 0–15.
- [x] Modelos y migración `pacientes/0002`:
  - `Familiar`: `codigo_parentesco`, `sexo`, `edad`, `fallecido`;
  - `Paciente.version_informacion_familiar`;
  - `Familiograma`: `version_origen`, `tipo_contenido`, `advertencias`, `simulado`.
- [x] `pacientes/familia.py` (servicios): validar, reemplazar, generar, consultar y descargar; reutilizar `_asegurar_sintomas_en_catalogo`.
- [x] `pacientes/schemas.py` y `controller.py`; alta con `familiares`.
- [x] Tests (`pacientes/tests_familiograma.py`): alta con y sin familiares; módulo caído (el alta no falla); 422 del módulo; desactualización (ESC-65/66, CA-02); carrera de versiones; permisos (403 y 404); validaciones (422); descarga y cabeceras; paciente existente.
- [x] Frontend:
  - `components/familia/` (editor y vista);
  - `AltaPaciente.tsx`;
  - página `medico/InformacionFamiliar.tsx` y su ruta;
  - enlace desde DetalleEstudio;
  - `services/pacientes.ts` y `types`.
- [x] Checklist por endpoint (`checklist_endpoint.md`).
- [x] `revisor-backend` hasta APROBADO (iteración 3: V11 corregido en la 2, V5 de calidad en la 3), y luego `revisor-calidad`.
- [x] Prueba real con el módulo (modo http, clave del Grupo 4).
- [x] Actualizar `06-pacientes.md`, `plan-global-implementacion.md` y el WBS (t-3-4, t-3-11-4).

## Checklist por endpoint (`checklist_endpoint.md`, 2026-12-01)

Aplica a los 6 endpoints (`POST /`, `GET /parentescos`, `GET` y `PUT /{id}/informacion-familiar`, `POST` y `GET /{id}/familiograma`).

**Contrato**
- Cada endpoint es una operación del Médico tratante respaldada por O46, O22, S02 I15/I18 y ESC-04/65/66.
- Schemas explícitos (`FamiliarIn`, `InformacionFamiliarIn` y los `*Out`); `fecha_generacion` es `datetime`.
- No se valida en el schema nada que dependa de un P-xx.
- La salida solo llega al Médico con acceso. `GET /{id}/familiograma` devuelve `HttpResponse` (binario), igual que las descargas de la fase 11.

**Capas**
- Los controllers delegan en `pacientes/familia.py` y no contienen reglas.
- Los servicios reciben `actor`.
- Las consultas reutilizables están en `pacientes/queries.py`.
- El módulo se usa solo por `obtener_cliente("familiograma")`.

**Acceso**
- El router tiene `auth=django_auth`.
- `requiere_rol(MEDICO_TRATANTE)` y, después, el alcance provisorio de `services.obtener_paciente` (P-43, marcado como CT).
- Ningún P-xx se resuelve por suposición.

**Estados y concurrencia**
- No hay estados del LEL: «desactualizado» es una condición (CT-01).
- El reemplazo y el registro del Familiograma usan `transaction.atomic` con `select_for_update` sobre el Paciente.
- La carrera entre versiones está cubierta.

**Errores**
- 401 sin sesión, 403 por rol, 404 por Paciente ajeno, 422 por entrada inválida y 503/502 por las integraciones.
- Los mensajes del 422 del módulo nombran a familiares que cargó el mismo Médico. Es un CT, documentado en el contrato §11.

**Tests**
- Cubren caso feliz, 403, 404, 401, 422, módulo caído, 422 del módulo, carrera y cabeceras.
- Los nombres llevan ESC-03/04/36/65/66, D-11 y CA-02.

**Trazabilidad**
- Docstrings con ESC, LEL, D y P en `familia.py`, `controller.py` y `schemas.py`.

## Evidencia (2026-12-01)
- `poetry run python manage.py test --settings=config.test_settings`: **438 tests OK (13 omitidos)** después de la iteración 2 de `revisor-backend`. De `pacientes`: 77 OK, 29 de ellos de esta feature (`pacientes.tests_familiograma`).
- `makemigrations --check --dry-run`: «No changes detected» (con la migración `pacientes/0002_informacion_familiar_y_familiograma` incluida). No se ejecutó `migrate` contra el PostgreSQL compartido.
- Frontend: `npm run typecheck`, `npm run lint` (0 advertencias) y `npm run build` OK.
- Prueba real con la clave del Grupo 4: `ClienteHttpFamiliograma`, 16 parentescos, SVG de 4.610 bytes para paciente, dos progenitores y una abuela materna. Un tío materno sin abuelo devolvió 422 con el mensaje del módulo.

- Prueba de punta a punta con la app levantada (runserver contra el `db.sqlite3` local migrado y Vite): login de `medico_test` 200; `GET /api/pacientes/parentescos` 15 ítems, no simulados; `PUT /api/pacientes/9001/informacion-familiar` → `generado`, `actual=true`; `GET /api/pacientes/9001/familiograma` 200, `image/svg+xml`, `nosniff`, `X-Familiograma-Actual: true`. El `DATABASE_URL` del `.env` versionado es una plantilla (`…@localhost:5432/dbname`): no hay PostgreSQL compartida en este equipo.

## Archivos que toca
- sistema/app/integraciones/familiograma/: protocolo.py, cliente_http.py, stub.py
- sistema/app/pacientes/: models.py, migrations/0002_*, familia.py, services.py, schemas.py, controller.py, tests_familiograma.py
- sistema/app/docs/integraciones/familiograma/, docs/guias/integraciones.md, sistema/DECISIONES.md, sistema/app/AGENTS.md
- sistema/frontend/src/: components/familia/*, pages/medico/AltaPaciente.tsx, pages/medico/InformacionFamiliar.tsx, pages/medico/DetalleEstudio.tsx, routes/routes.tsx, services/pacientes.ts, types/index.ts

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings`, más `makemigrations --check --dry-run`. No se ejecuta `migrate` contra la base compartida.
- Frontend: `npm run typecheck`, `npm run lint` y `npm run build`.
- Prueba real: script que llama a `obtener_cliente("familiograma")` en modo http con la clave del `.env`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` completo por endpoint.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.

## Notas
- Divergencias que siguen abiertas:
  - PDF (O22, S14 I2, ESC-04, ESC-66, maqueta) frente al SVG (P-34);
  - `apellido`, `sexo`, `edad` y `fallecido` del contrato, que no están en O46;
  - R10 0..1 frente al historial 0..N.
- `explicaciones-APIs/explicaciones-individual/FAMILIOGRAMA-API.md` (versionado) contiene las claves de los diez grupos. El nuevo contrato no las copia. Se señala al equipo para que evalúe quitarlas.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado el 2026-12-01: notas en t-3-4-1 a t-3-4-5 (siguen en curso por las features 3, 5, 6, 9 y 10), t-3-11-4, t-3-11 y t-3-13-1. Sin cambios de responsables ni plazos.
