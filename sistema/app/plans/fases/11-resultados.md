# Plan — Fase 11 resultados (WBS t-3-9)

**Objetivo:** cerrar el circuito datos crudos → bandeja → toma → variantes → resultado → PDF del Informe → Informado → avisos → descarga, en el backend y en las pantallas Bio_Bandeja, Bio_Variantes, Bio_Informados y Paciente_Historial.

Criterios de terminado:
- Los endpoints y servicios de «Alcance» están implementados, y los tests de «Cómo se verifica» pasan.
- Las cuatro pantallas están conectadas a la API, con build y lint OK.
- El recorrido manual se comparó con cada `.dc.html`.
- `revisor-backend` y `revisor-calidad` dieron APROBADO.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-17. Fuentes:
- LEL v3.2: S06, S12, O08, O23, O37–O41, V15–V20, E14–E19.
- Escenarios: ESC-24–29, 47, 62 y 73.
- Análisis v1.1: §§2.8, 2.10 y §5.
- DECISIONES v1.7.

Decisiones del usuario del 2026-11-17:
- La fase incluye backend y frontend.
- La recepción de datos crudos se hace con un servicio y un comando de simulación, sin endpoint.
- Acceso al Informe: queda registrado como D-26.

**Skills aplicadas:**
- `.claude/skills/django-ninja-api/` (backend).
- `react-feature-ui` y `ninja-react-contract` (frontend).

**Estado:** aprobado. `revisor-backend` dio APROBADO en la iteración 3 y `revisor-calidad` en la iteración 3 (2026-11-17). El plan lo aprobaron el usuario y `revisor-calidad` (iteración 2).

Nota para la implementación:
- **Errores de Apigen:** el identificador no informado y la clasificación nula responden 422 (`DatosInvalidos`); el rechazo del proveedor responde 502. Hay que mapearlos de forma explícita para no confundirlos.
- **Historial del médico:** `GET /historial` sigue limitado a los estudios que solicitó (D-26), aunque la fase 07 conecte «Estudios de mis pacientes».

## Alcance
| Operación | Actor | Regla | Referencias |
|---|---|---|---|
| Recibir datos crudos | El sistema (comando, sin endpoint) | Ver detalle abajo | V15, ESC-24, R-05, O37, O41 I2 |
| Bandeja | Bioinformático | Estudios en E15 todavía sin tomar. Pompe urgente va primero; después se ordenan por `fecha_recepcion_datos_crudos` (CT). | V16, ESC-25, E19 A4, D-08, R-01 |
| Tomar estudio | Bioinformático | Reutiliza `estudios.services.tomar_estudio` (`select_for_update`; 409 si ya fue tomado). | S06 I1, E15 I1 |
| Estudios asignados en análisis | Bioinformático | Estudios en E16 asignados al actor. El rótulo es CT: no se usa «Mis estudios», que D-15 sustituyó. | S06 |
| Variantes del gen | Bioinformático asignado | Apigen `variantes_por_gen`, solo para genes del estudio (`Incluye`). | S12 I5, V17 pasos 1–3 |
| Registrar variante | Bioinformático asignado | Ver detalle abajo | V17 pasos 4–5, S06 I11, O08, P-08, P-35 |
| Emitir Informe | Bioinformático asignado consigna el resultado; El sistema genera y publica | Ver detalle abajo | S06 I13, O38, O39 I1/I6–I8, V18, ESC-26/27, O41 I4/I5, P-36 |
| Informados | Bioinformático | Estudios en E17 tomados por el actor (CT, como en la maqueta). | — |
| Historial y descarga del PDF | Paciente dueño, Médico tratante solicitante, Bioinformático asignado | Cualquier otro actor recibe 404. Si el Informe existe pero falta su archivo, 404 «no está disponible por el momento» y queda en el log; no se regenera (corrección del 2026-12-08). | ESC-28, O40, D-26 |
| Descargar datos crudos | Bioinformático asignado | Archivo ACTG del estudio. | S06 I4 (compatible) |

Detalle de las reglas:
- **Recibir datos crudos:**
  - Dentro de `atomic` hace primero `select_for_update` y verifica que el Estudio esté en «Siendo procesado en la Facility de secuenciación». Si no lo está, responde 409 y no escribe ningún archivo.
  - No inventa la transición E13→E14 (P-03).
  - Guarda el ACTG y pasa a E15.
  - Después del commit avisa por correo a todos los Bioinformáticos.
- **Registrar variante:**
  - El Bioinformático elige una variante de las que informa Apigen.
  - Se guarda el identificador `GEN:c.…` con la clasificación que informa la API, sin desplegable.
  - Si Apigen no informa la clasificación, el registro se rechaza con 422 y el mensaje remite al pendiente P-35. No se infiere ni se carga a mano.
- **Emitir Informe:**
  - El resultado es obligatorio, aunque no haya variantes (ESC-27).
  - El sistema genera el PDF, crea el Informe y pasa de E16 a E17.
  - Después del commit avisa al Médico tratante y al Paciente (CT provisorio de P-36).
  - **No infiere diagnóstico.**

**Fuera de alcance** (los pendientes quedan visibles):
- Reanálisis (ESC-47; P-05, P-14).
- Hallazgos secundarios encontrados (O23, P-31).
- Firma, validación o corrección del Informe (zona 20).
- Tutor (P-29).
- `confirmaDiagnostico` y `hallazgosSecundarios` de Apigen (P-31).
- Reevaluación anual de VUS (no está en el nivel 0).
- Canales distintos del correo (P-30).
- Devolver la toma (E16→E15).
- **Quitar una variante registrada:** no está en el nivel 0 (V17, E16 y ESC-26 no lo prevén). Si el equipo lo necesita para corregir un error de carga, se decide primero como pendiente.
- **«Estudios de mis pacientes» del Médico** (`pages/medico/MisEstudios.tsx`): se difiere a la fase 07 (estudios). En esta fase el médico solo accede por `GET /historial` y la descarga.

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-11-17).
- [x] Decisiones del usuario registradas: D-26, y P-35 y P-36 como pendientes (DECISIONES v1.7).
- [x] **Modelos y migración `resultados` y `estudios`.**
  - `Informe`: `UniqueConstraint(id_estudio)` y `fecha_publicacion` con default `timezone.now`.
  - `Variante`: `UniqueConstraint(nombre, id_gen)`, para que `get_or_create` sea seguro en concurrencia.
  - Solo `makemigrations`; `migrate` únicamente en SQLite local o de tests.
- [x] **`config/settings.py`:** `MEDIA_ROOT` y `MEDIA_URL`, sin servir media en público. Agregar `media/` a `.gitignore`.
- [x] **`config/pdf.py`:** generador común de PDF multipágina, a partir de `integraciones/simuladores.py::_pdf_minimo`, que pasa a usarlo.
- [x] **Helper `es_pompe_urgente_estudio(estudio, fecha_referencia)`** a nivel Estudio. `extracciones.models.Muestra.es_pompe_urgente` delega en él. La edad se evalúa a la fecha de la consulta (CT, zona 10).
- [x] **`config/factories.py`:** usuario con correo opcional, y estudio con fecha de nacimiento y patología parametrizables, sin logins fijos que choquen.
- [x] **Servicios en `resultados/services.py`:** `recibir_datos_crudos`, `bandeja`, `estudios_en_analisis`, `tomar`, `detalle_estudio`, `variantes_disponibles`, `registrar_variante_informada`, `emitir_informe`, `informados`, `historial`, `obtener_informe_pdf` y `obtener_datos_crudos`.
  - Las consultas van en `resultados/queries.py`.
  - Reutilizan `estudios.services` (`tomar_estudio`, `registrar_variante`, `_transicionar_estudio`).
- [x] **Plantilla del PDF en `resultados/pdf.py`.**
  - Contenido firme (O39 I7/I8): resultado y variantes consignadas.
  - Contenido CT de plantilla: identificación del estudio y del paciente, patologías, genes, clasificación y la leyenda «El sistema no infiere diagnóstico».
- [x] **Avisos por correo** con `integraciones` `avisos` y clave de idempotencia por evento (`datos-crudos-{id}`, `informe-{id}`).
  - Cuando el aviso se acepta, se crea una fila `notificaciones.Aviso` por destinatario (evento, canal `correo`, `fecha_envio`), tanto en la recepción como en el informe.
  - Si falla, solo se registra en el log. No se crea `Aviso` ni se revierte la operación, porque `Aviso` no tiene estado.
- [x] **Comando `simular_entrega_facility`** (`--estudio <id>` | `--todos`). El `help` aclara que es una simulación y que P-03 sigue abierto.
- [x] **Endpoints en `resultados/controller.py` y schemas por rol** en `resultados/schemas.py`.
- [x] **Frontend:**
  - `services/api.ts` (descarga binaria), `services/resultados.ts` y `types/index.ts`.
  - Páginas `bioinformatico/{Bandeja,Variantes,Informados}.tsx` y `paciente/Historial.tsx`.
- [x] **Tests y build** (ver «Cómo se verifica»).
- [x] **Datos de demo:** solo para SQLite local, nunca para el Postgres compartido. Incluyen un estudio creado directamente en «Siendo procesado» como dato de prueba, porque P-03 no tiene transición.
- [x] Recorrido manual comparado con el prototipo.
- [x] `revisor-backend` APROBADO (iteración 2; la 1 marcó la bandeja el 29/02, la checklist por endpoint y los tests mínimos por endpoint).
- [x] `revisor-calidad` APROBADO (iteración 3; la 1 marcó el resultado como texto libre frente a O38 y la 2 pidió revisión técnica de esa corrección).

## Endpoints (`/api/resultados/`, `auth=django_auth`)
| Método y ruta | Actor | Éxito |
|---|---|---|
| GET `/bandeja` | Bioinformático | 200, paginado |
| GET `/en-analisis` | Bioinformático | 200 |
| POST `/estudios/{id}/tomar` | Bioinformático | 200 |
| GET `/estudios/{id}` | Bioinformático asignado | 200 (patologías, genes incluidos, variantes registradas, datos crudos) |
| GET `/estudios/{id}/datos-crudos` | Bioinformático asignado | 200 `text/plain` |
| GET `/estudios/{id}/genes/{gen}/variantes?limite&desplazamiento` | Bioinformático asignado | 200 con `simulado` |
| POST `/estudios/{id}/variantes` `{gen, identificador}` | Bioinformático asignado | 201 |
| POST `/estudios/{id}/informe` `{resultado}` | Bioinformático asignado | 201 |
| GET `/informados?estudio&patologia&desde&hasta` | Bioinformático | 200, paginado |
| GET `/historial` | Paciente (estudios propios) o Médico tratante (estudios que solicitó) | 200 |
| GET `/estudios/{id}/informe.pdf` | Paciente dueño, médico solicitante o bioinformático asignado (D-26) | 200 `application/pdf` |

**Errores:**

| Código | Causa |
|---|---|
| 401 | Sin sesión |
| 403 | Rol no permitido |
| 404 | Estudio ajeno o inexistente |
| 400 | Regla de dominio, por ejemplo un gen no incluido (`ErrorDeDominio`) |
| 409 | Estado o asignación (`TransicionInvalida`) |
| 422 | Entrada inválida, o clasificación ausente (P-35) |
| 503 / 502 | Integración |

Los schemas de salida van por rol: el Paciente no ve al bioinformático ni los datos crudos. Las fechas usan `datetime` y los estados, la etiqueta N-01 exacta.

### Checklist por endpoint (`.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`)
Común a todos los endpoints:
- **Contrato:** schemas explícitos en `resultados/schemas.py`. Las fechas son `datetime` o `date`, los estados usan la etiqueta N-01 y la entrada no usa `ModelSchema`.
- **Capas:** cada controller llama a un solo servicio. El servicio recibe `actor`. Las consultas y su orden están en `resultados/queries.py`. Apigen y Avisos se llaman solo a través de `integraciones/`.
- **Acceso:** el router usa `auth=django_auth`. El rol se valida en el servicio con `requiere_rol`. La pertenencia la valida `_estudio_asignado` (un Bioinformático ajeno recibe 404) o, para el PDF, D-26.
- **Errores:** los traducen los handlers de `config/api.py`. Los mensajes no incluyen datos clínicos.

| Endpoint | Rol y pertenencia | Estado y concurrencia | Errores | Tests (`resultados/tests.py`) | Trazabilidad |
|---|---|---|---|---|---|
| GET `/bandeja` | Bioinformático | Lectura; Pompe urgente primero; orden sin construir fechas | 401, 403 | `test_esc25_*`, `test_flujo_http_completo`, matriz 401/403, `test_bandeja_funciona_el_29_de_febrero` | V16, ESC-25, D-08 |
| GET `/en-analisis` | Bioinformático, solo lo asignado al actor | Lectura | 401, 403 | matriz 401/403 | S06 |
| POST `/estudios/{id}/tomar` | Bioinformático | `select_for_update` en `tomar_estudio`; doble toma da 409 | 401, 403, 404, 409 | `test_doble_toma_409`, flujo HTTP (409), matriz 401/403/404 | S06 I1, E15 I1 |
| GET `/estudios/{id}` | Bioinformático asignado | Lectura | 401, 403, 404 | `test_otro_bioinformatico_no_ve_el_detalle`, matriz | S06 |
| GET `/estudios/{id}/datos-crudos` | Bioinformático asignado | Lectura | 401, 403, 404 | flujo HTTP, matriz | S06 I4, zona 19 |
| GET `/estudios/{id}/genes/{gen}/variantes` | Bioinformático asignado; gen incluido (400) | Requiere E16 (409) | 401, 403, 404, 400, 409, 422, 503 | `test_gen_no_incluido_400`, `test_apigen_caido_503`, matriz 409/422 | S12 I5, V17 |
| POST `/estudios/{id}/variantes` | Bioinformático asignado | Requiere E16; `select_for_update` en `registrar_variante`; unicidad de `Variante` | 401, 403, 404, 409, 422 (entrada, no informada, P-35) | `test_v17_*`, `test_identificador_no_informado_422`, `test_p35_*`, matriz | V17, S06 I11, P-35 |
| POST `/estudios/{id}/informe` | Bioinformático asignado | `atomic` con `select_for_update`; un Informe por Estudio (409); avisos `on_commit` | 401, 403, 404, 409, 422 | `test_esc26_*`, `test_esc27_*`, `test_resultado_vacio_422_y_segunda_emision_409`, `test_aviso_fallido_*`, matriz | S06 I13, O38, O39, V18, P-36 |
| GET `/informados` | Bioinformático, solo los que tomó | Lectura paginada | 401, 403 | flujo HTTP, matriz | CT (maqueta) |
| GET `/historial` | Paciente (propios) o Médico tratante (solicitados) | Lectura | 401, 403 | `test_historial_por_rol`, flujo HTTP, matriz 403 | ESC-28/29, D-26 |
| GET `/estudios/{id}/informe.pdf` | D-26: Paciente dueño, médico solicitante o bioinformático asignado. Cualquier otro actor, de cualquier rol, recibe 404 (no revela existencia), por eso no hay 403 | Lectura; requiere Informado | 401, 404 | `test_descargan_*`, `test_otros_reciben_404`, `test_archivo_faltante_da_404_claro_y_queda_en_el_log`, flujo HTTP, matriz 401/404 | ESC-28, D-26, P-29 |

### Despliegue de las migraciones
Antes de aplicar `estudios/0005` en la base compartida, con aviso al equipo, verificar que no haya duplicados:

`SELECT nombre, id_gen, count(*) FROM variante GROUP BY 1, 2 HAVING count(*) > 1;`

Y, por las choices de `estudios/0006` (la integridad la valida el servicio, no la base), revisar resultados cargados antes con texto libre:

`SELECT id_estudio, resultado FROM estudio WHERE resultado IS NOT NULL AND resultado NOT IN ('Positivo', 'Negativo');`

## Archivos que toca
- **Backend:**
  - `sistema/app/resultados/` (`models`, `schemas`, `services`, `queries`, `controller`, `pdf`, `tests`, `management/commands/simular_entrega_facility.py`, migración).
  - `estudios/models.py` (unicidad de `Variante`) y su migración.
  - `extracciones/models.py` (delegación de Pompe urgente).
  - `config/settings.py`, `config/pdf.py`, `config/factories.py` e `integraciones/simuladores.py`.
  - `.gitignore`.
- **Frontend:** `sistema/frontend/src/services/{api,resultados}.ts`, `types/index.ts`, `pages/bioinformatico/{Bandeja,Variantes,Informados}.tsx` y `pages/paciente/Historial.tsx`.
- **Documentación:**
  - Este plan.
  - `plans/plan-global-implementacion.md` (fila 11).
  - `docs/guias/modelo_datos.md`: unicidad de `Informe` y de `Variante`, y uso de `Variante.nombre` como identificador `GEN:c.…`.
  - `app/AGENTS.md`: CT de `MEDIA_ROOT` y descarga por endpoint.
  - `sistema/DECISIONES.md` (v1.7: D-26, P-35, P-36; ya registrado).

## Cómo se verifica
- **Tests** en `resultados/tests.py`, con `override_settings(MEDIA_ROOT=tmp)`, stubs forzados con `patch.dict(os.environ)` y `avisos_stub.reiniciar()`:
  - **ESC-24:** la recepción solo es posible desde «Siendo procesado» (si no, 409 sin archivo huérfano). Guarda el archivo, crea los `Aviso` de los bioinformáticos y pasa a E15.
  - **ESC-25:** la bandeja ordena primero los Pompe urgente (paciente menor de 4 meses con Pompe).
  - **Toma:** la doble toma da 409.
  - **Variantes:**
    - Gen no incluido: 400.
    - Identificador que Apigen no informa: 422.
    - Clasificación nula (P-35): 422.
    - La clasificación se copia de la API.
    - Registrar la misma variante dos veces no la duplica.
  - **ESC-26:** con variantes se obtiene un PDF válido, un único Informe, el estado Informado, un `CambioDeEstado` y los avisos al médico y al paciente.
  - **ESC-27:** sin variantes también se puede emitir; sin resultado da 422.
  - **ESC-28 y D-26:**
    - Descargan el paciente dueño, el médico solicitante y el bioinformático asignado.
    - Otro paciente, otro médico y otro bioinformático reciben 404.
  - **Errores:** 401, 403 por rol y Apigen caído (503).
- **Comandos** (`sistema/app`):
  - `poetry run python manage.py test --settings=config.test_settings`
  - `makemigrations --check --dry-run`
  - `check`
- **Frontend:** `npm run build` y `npm run lint`.
- **Recorrido manual** con SQLite local:
  1. `migrate` y datos de demo.
  2. `simular_entrega_facility`.
  3. `runserver` y `npm run dev`.
  4. Recorrer bandeja → tomar → registrar variante → emitir → descargar como paciente y como médico, comparando con cada `.dc.html`.
- **Revisión:** `revisor-backend` (iteraciones hasta APROBADO) y después `revisor-calidad`. Criterio: `sistema/app/docs/guias/revision.md`.

## Evidencia de implementación (2026-11-17)
- Tests: `poetry run python manage.py test --settings=config.test_settings` → 115 tests OK (11 omitidos que requieren PostgreSQL). `makemigrations --check --dry-run` → sin cambios. Migraciones nuevas: `estudios/0005` (unicidad de `Variante`), `estudios/0006` (choices del resultado, O38) y `resultados/0002` (unicidad de `Informe`, fecha por defecto).
- Frontend: `npm run build` y `npm run lint` OK.
- Recorrido manual en Chrome con SQLite local del scratchpad (no el Postgres compartido) y semilla de demo: bandeja con Pompe urgente primero → tomar → registrar variante informada por Apigen (stub) → emitir informe → «Estudios informados»; como paciente, «Historial e informe» con el estudio Informado; el PDF propio responde 200 `%PDF-1.4` y el ajeno 404. Sin errores en consola.
- Implementación: el helper de Pompe urgente quedó en `estudios/reglas.py::es_pompe_urgente` (Muestra delega). Apigen `variantes_por_gen` admite el filtro `identificador` (id completo) para validar la variante sin recorrer páginas. `api.ts` agrega `ApiError` (status y detail) y `descargar`. El menú lateral usa «Estudios asignados en análisis» (`?tab=asignados`).

## Notas
- Observaciones de las revisiones que quedan registradas sin cambio:
  - Si falla el commit del `atomic` externo puede quedar un archivo huérfano en `MEDIA_ROOT` (riesgo bajo; limpieza periódica o `on_commit` a futuro).
  - El aviso de datos crudos se envía a todos los usuarios con rol Bioinformático: `Usuario` no tiene un campo de activo para filtrar.
  - La maqueta Paciente_Historial muestra un «Recorrido del estudio» con fechas que ESC-29 no exige; no se implementó (diferencia visual).
- **Resultado del estudio:** se alinea con el nivel 0 (O38 Firme; Modelo conceptual v1.1, entidad 10): solo «Positivo» o «Negativo» (`estudios.estados.ResultadoEstudio`, choices en `Estudio.resultado`, migración `estudios/0006`), aun sin variantes (ESC-27). Otro valor da 422. El sistema no lo deduce de Apigen. Corregido por la iteración 1 de `revisor-calidad`, que marcó el texto libre como contradicción con el padre.
- **Clasificación:** el contrato de Apigen no la garantiza (P-35, `docs/guias/integraciones.md` §5). Mientras siga abierto, un registro sin clasificación se rechaza.
- **Bandeja del bioinformático:** las columnas siguen la maqueta y no están documentadas. Que el orden «de llegada» dependa de la fecha de recepción es CT.
- **Pendientes visibles:**
  - P-03, P-05, P-08, P-12, P-14, P-17, P-22, P-29, P-30, P-31, P-35 y P-36.
  - D-15 en su alcance amplio.
  - Zona 10 (momento de la edad para Pompe urgente), zona 19 (formato y retención de los datos crudos) y zona 20 (firma y corrección del Informe).

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado (t-3-9-1 a t-3-9-5) el 2026-11-17, sin cambiar responsables ni plazos.
