# Plan — Fase 07 estudios (WBS t-3-5)

**Objetivo:** alta del Estudio por el Médico tratante, con backend y las pantallas Medico_AltaEstudio, Medico_MisEstudios y Gerente_Catalogo. Incluye:
- Patologías y Genes obligatorios y adicionales (D-12, CT-02);
- Hallazgos secundarios (D-13);
- «Estudios de mis pacientes» (D-15);
- el catálogo de Patologías del Gerente médico.

**Criterios de terminado:**
- servicios y endpoints de §1 con sus tests en verde;
- pantallas conectadas, con build y lint OK;
- recorrido manual comparado con el prototipo;
- `revisor-backend` y `revisor-calidad` en APROBADO.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-21. Abarca:
- LEL v3.2: O01, O05, O11, O20, O23, O24, O40, S08, V02, V20 y E01–E03;
- Escenarios v1.1: ESC-06, 08, 09, 29, 53–56, 67, 68 y 73;
- DECISIONES v1.9: D-01, D-10, D-12, D-13, D-15, D-23 y D-26; P-04, P-05, P-14, P-19, P-21, P-22 y P-33;
- ACLARACIONES §§3, 4 y 6, y Análisis v1.1 §2.3.

No se puede certificar el formato, porque faltan `download.pdf` y EBNF.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (backend), `react-feature-ui` y `ninja-react-contract` (frontend).

**Estado:** completado (backend y servicios aprobados por `revisor-backend` iteración 5 y `revisor-calidad` compuerta final). Queda **bloqueado por las decisiones de §3** del usuario (P-19, P-21, P-22/P-04, P-33, origen Genes adicionales, alcance D-15, modalidad_economica).

**Actualización D-13/O23 (2026-12-07):** la activación consulta el catálogo global de Apigen e incorpora todo el conjunto sin duplicar; la desactivación elimina solo los Genes exclusivos de Hallazgos secundarios y conserva obligatorios/adicionales. Es idempotente y repara Estudios históricos. Presupuesto ya no sobrescribe la elección del Médico y el conteo administrativo incluye solo Genes requeridos por Patologías, con R+H una vez, para no inflar el precálculo. Detalle y evidencia: `plans/features/estudios/plan-hallazgos-secundarios-conjunto.md`.

## Contexto
Hoy `estudios` tiene:
- los modelos `Estudio`, `Patologia`, `Gen`, `Sintoma`, `Incluye`, `CambioDeEstado`, `Reanalisis` y sus relaciones;
- `estados.py` y `reglas.py`.

Tiene también estos servicios:
- `_transicionar_estudio`;
- `tomar_estudio` (fase 11);
- `configurar_sintomas_patologia`;
- `_sincronizar_genes_obligatorios` y `_quitar_gen_adicional`;
- `registrar_variante`;
- `buscar_sintomas`.
- `dar_alta_estudio`, `asociar_patologias`, `agregar_genes_adicionales`, `set_hallazgos_secundarios`, `configurar_sintomas_patologia_leer`, `obtener_patologias_desde_cdss`.

No hay servicio de alta del Estudio ni endpoints del Gerente. El historial del Paciente (ESC-29, Paciente_Historial) corresponde a la fase 11 (resultados) y no se duplica aquí.

## 1. Alcance
| Operación | Actor | Regla | Referencias |
|---|---|---|---|
| Alta del Estudio | Médico tratante, y nadie más | Selecciona al Paciente (V02 p.1, ESC-06 ep. 1). Qué Pacientes puede seleccionar depende de §3.5 y, hasta decidirlo, no se fija. El Estudio queda en **Creado** (E01) con `CambioDeEstado`. Un Paciente puede tener varios | V02, O01 I1/I16, R-01, ESC-06/53–55 |
| Patologías del Estudio | El sistema | Ver detalle abajo | D-10, D-23, D-01, O01 I13, O11 |
| Genes obligatorios | El sistema, con Bioinformática API (módulo 5 «Apigen») | Ver detalle abajo | D-12, O05 I8/I16, V02 p.3–7 |
| Integridad en el backend | El sistema | Rechaza el guardado sin los Genes obligatorios, también si la solicitud llega directo a la API | CT-02, ESC-68, CA-03 |
| Genes adicionales | Médico tratante | Opcionales. Su origen no está documentado (§3) | O01 I11, ESC-53/55 |
| Hallazgos secundarios | Médico tratante activa o desactiva; El sistema incorpora el conjunto | Ver detalle abajo | D-13, O23, ESC-54/55/67, CA-04 |
| Estudios de mis pacientes | Médico tratante | Cambia la etiqueta, no los permisos. Muestra los estados con las etiquetas de N-01. La descarga del Informe: D-26 permite a Paciente dueño, Médico tratante solicitante y Bioinformático asignado. El acceso del médico se limita a sus estudios (D-15). El alcance exacto está en §3 | D-15, ESC-73, O40 I3, N-01 |
| Catálogo de Patologías | Gerente médico | Define o modifica el Síntoma cardinal (uno solo, ajuste 19) y los secundarios. Ya existe el servicio `configurar_sintomas_patologia`; falta el endpoint | S08 I1–I4, O11, ESC-08/09/56 |
| Retiro de una Patología | — | No se implementa sin decisión (P-21, §3). No se borran Genes automáticamente | P-21 |
| Reanálisis | — | Es Firme como funcionalidad (V20), pero quién lo inicia, cómo se eligen los Genes, el costo y el estado están pendientes (P-05, P-14). **No se expone endpoint** | V20 |

**Patologías del Estudio**
- Desde D-30 (2026-12-02): se precargan las Patologías y los Genes obligatorios registrados en Alta Paciente. Ya no se consulta CDSS en esta pantalla.
- El Médico puede agregar otras Patologías; sus Genes obligatorios se obtienen con Apigen.
- Solo las cinco de D-01. La reutilización anterior de P-19 queda sustituida por D-30; el retiro sigue en P-21.

**Genes obligatorios**
- Se incluyen todos los Genes de cada Patología incluida y no se pueden desmarcar.
- Un Gen compartido sigue obligatorio mientras otra Patología lo requiera.

**Hallazgos secundarios**
- Solicitud global del conjunto completo, sin elegir genes uno por uno.
- Solicitarlos no equivale a hallazgos encontrados.
- Al desactivarla se conservan los Genes requeridos por las Patologías.
- El catálogo es P-22 y el costo es P-04: no se calcula precio en el alta.

Las transiciones de Creado a Por pagar o a Pendiente de autorización son de la fase 08 (Presupuesto y modalidad).

Responsables de cada dato:
- el catálogo de Patologías y sus Síntomas es del Gerente médico (S08);
- la Patología sospechada viene del CDSS (D-23);
- la relación entre Genes y Patologías viene de Bioinformática API, el módulo 5 «Apigen» (O05);
- la terminología viene de SNOMED (D-09).

## 2. Estados
- La fase solo crea el Estudio en **Creado** (E01) y registra el `CambioDeEstado`.
- El resto de los estados solo se muestra, con las etiquetas de N-01. Eso incluye los cuatro de la Facility de secuenciación, que no se simplifican.

## 3. Decisiones tomadas por el usuario (Fase 07, §3)
Decisiones tomadas el 2026-11-22. La decisión 1 quedó **sustituida por D-30 (2026-12-02)**; se conserva como antecedente histórico, no como flujo vigente.
1. **P-19, origen de las Patologías — decisión histórica sustituida por D-30.**
   Antes se consultaba el CDSS en Alta Estudio. Desde D-30 se precargan Patologías y Genes de Alta Paciente y se admiten otras Patologías con Genes de Apigen. `obtener_patologias_desde_cdss` y `POST /cdss/sintomas` quedan solo como consulta complementaria, no como origen del alta.
2. **P-21, retiro de una Patología: (a) no permitirlo en esta fase.**
   No se elimina genes automáticamente. Queda como pendiente visible.
3. **P-22 y P-04, Hallazgos secundarios: (a) tomar el conjunto de Apigen sin precio.**
   El costo sigue pendiente (P-04). Implementado como booleano
   `solicita_hallazgos_secundarios`.
4. **P-33: Sí.** El catálogo del Gerente usa SCTID de SNOMED.
   El modelo usa `sctid` como PK de `Sintoma`.
5. **Sin ID - Origen del catálogo de Genes adicionales: (a) búsqueda en Apigen.**
   Implementado en `agregar_genes_adicionales`.
6. **Sin ID - Alcance de «Estudios de mis pacientes»: (a) los Estudios que
   solicitó el Médico.** Implementado en `queries.estudios_visibles_para_medico`.
   Desde D-30, la selección clínica se limita al médico que dio el alta al Paciente
   o que ya solicitó un Estudio suyo (`id_medico_alta`); el padrón general sigue en P-43.
7. **Sin ID - Gerente médico NO crea Patologías fuera de las cinco de D-01.**
   D-01 sigue vigente.
8. **Sin ID - `modalidad_economica`: (a) permitir que quede nula con migración (CT).**
   Implementado: `modalidad_economica` es `null=True, blank=True` en el modelo,
   migración `0007_modalidad_economica_nullable`, y `dar_alta_estudio` la deja
   en `None` hasta la fase de Presupuesto (fase 08).

## 3b. Preguntas pendientes para resolver con el equipo (bloquean decisiones de UX/reglas)
Estas preguntas surgieron de la auditoría completa y deben resolverse antes de considerar el módulo 100% completo:
1. **P-01 (Sospecha familiar asintomática)**: ¿Cómo se maneja alta de paciente/estudio sin síntomas? ¿Exime V01? ¿Queda como borrador? ¿Se rechaza?
2. **P-04 (Costo hallazgos secundarios)**: ¿Tienen costo? ¿Se cobran al activar la opción? ¿Dónde se define el precio?
3. **P-05 (Reanálisis)**: ¿Quién lo inicia (médico, paciente, bioinformático)? ¿Qué genes se analizan? ¿Tiene costo? ¿Crea nuevo Estudio o reusa el anterior?
4. **P-10 (Inasistencias >5)**: ¿Contador por Paciente o por Estudio? ¿Actor que registra? ¿Reinicio tras nuevo pago? ¿Mismo importe o nuevo? ¿Obra social igual?
5. **P-13 (Estado intermedio)**: D-28 dice "pasa directo a Turno sacado sin estado intermedio". ¿Está cerrado definitivamente o queda abierto para obra social?
6. **P-14 (Transiciones faltantes)**: ¿Cuáles son los destinos tras cancelación, inasistencia ≤5, remuestreo, reanálisis? ¿Nuevos estados o reuso existentes?
7. **P-19 (CDSS respuestas)**: Para cada caso (cero coincidencias, varias coincidencias, "no compatible"), ¿qué muestra la UI? ¿Bloquea alta? ¿Permite elegir? ¿Médico descarta manualmente?
8. **P-21 (Retiro patología)**: ¿Se permite quitar una patología ya asociada? ¿Qué pasa con sus genes obligatorios (se quitan si no los requiere otra)? ¿Hay endpoint?
9. **P-22 (Versión catálogo hallazgos)**: ¿Cómo se versiona el conjunto ACMG SF? ¿El core guarda versión usada por estudio?
10. **P-28 (Estrategia CDSS)**: ¿Quién configura la estrategia (más síntomas, más cardinales, menor diferencia)? ¿Cuál es la por defecto? ¿Se expone en UI?
11. **P-29 (Tutor)**: ¿Umbral edad (prototipo dice <18)? ¿Tutor tiene cuenta propia o solo email? ¿Accede a historial/informe del menor?
12. **V02 Paso 2 — cuestión histórica resuelta por D-30:** ya no se consulta CDSS en Alta Estudio. Se reutiliza la instantánea de Alta Paciente y solo se consulta Apigen para nuevas Patologías/adicionales.
13. **Historial paciente (ESC-29)**: ¿Vista = listado tabular (actual frontend) O detalle con timeline (prototipo)? ¿O ambas (listado + click → detalle)?
14. **Incluye.es_hallazgo_secundario**: ¿Se popula retroactivamente para estudios existentes? ¿Migración de datos necesaria? (Migración 0009 creada y aplicada).
15. **GenOut en types/index.ts**: ¿Backend necesita schema `GenOut` para `GET /patologias/{id}/sintomas` o `GET /patologias/` devuelve genes? ¿O es solo para UI?

## 4. Divergencias registradas (prevalece el nivel 0)
1. `Estudio.modalidad_economica` es obligatorio en el modelo, en contra de O24 I4 (§3.6).
2. `Incluye` no marca qué Genes vienen de los Hallazgos secundarios, así que ESC-67 no puede retirarlos con seguridad. Hace falta un campo nuevo (CT, con migración).
3. `Reanalisis` no tiene campos ni reglas (P-05, P-14). No se le agregan campos por inferencia.
4. Gerente_Catalogo muestra las cinco Patologías fijas y ofrece «Quitar» Síntoma. ESC-08 sí da de alta una Patología.
5. Medico_AltaEstudio manda el Estudio a la bandeja del Administrativo. El catálogo de esa bandeja es P-23 (fase 12).
6. Medico_MisEstudios descarga el Informe. D-26 permite la descarga a tres actores: Paciente dueño, Médico tratante solicitante y Bioinformático que tomó el estudio. El acceso del médico se limita a los estudios que solicitó (D-15). El Tutor sigue en P-29.

## 5. Excepciones (escenarios independientes, D-04)
- ESC-68: rechazo sin Genes obligatorios. Es la alternativa de ESC-06 y 53–55.
- ESC-67: exclusión de los Hallazgos secundarios. Es la alternativa de ESC-54 y 55.

La falla de Apigen o del CDSS es CT (503/502). Las respuestas con cero o varias coincidencias quedan en P-19.

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-11-21).
- [x] Plan redactado.
- [x] Decisiones del usuario sobre §3 tomadas el 2026-11-22.
- [x] Plan aprobado por `revisor-calidad` (iteración 2, 2026-11-21).
- [x] Migración `0007_modalidad_economica_nullable` creada.
- [x] Servicios:
  - [x] `dar_alta_estudio`, con `requiere_rol(MEDICO_TRATANTE)`, instantánea de Alta Paciente y Genes de nuevas Patologías/adicionales mediante Apigen, Hallazgos secundarios y `CambioDeEstado` inicial;
  - [x] `asociar_patologias`, `agregar_genes_adicionales`, `set_hallazgos_secundarios`;
  - [x] `obtener_patologias_desde_cdss` solo como consulta complementaria; ya no es el origen del alta desde D-30;
  - [x] listado «Estudios de mis pacientes» en `queries.py`;
  - [x] endpoints del catálogo del Gerente (`POST /patologias/{id}/sintomas`, `GET /patologias/{id}/sintomas`).
- [x] Endpoints con schemas explícitos y checklist por endpoint (`checklist_endpoint_gerente_catalogo.md` creado).
- [x] Pantallas Medico_AltaEstudio y Medico_MisEstudios conectadas.
- [x] Pantalla Gerente_Catalogo conectada (endpoint GET /patologias/ conectado; sincroniza con el catálogo del Gerente médico).
- [x] Tests:
  - [x] caso feliz;
  - [x] 403 por rol;
  - [x] 404 por un Estudio ajeno;
  - [x] 422;
  - [x] ESC-68: patología sin síntoma cardinal rechazada (CT-02);
  - [x] ESC-67: desactivar Hallazgos secundarios;
  - [x] Gen compartido: no se puede quitar si otra Patología lo requiere;
  - [x] Apigen y CDSS en stub para tests aislados; en ejecución normal se usa HTTP y CDSS solo como consulta complementaria;
  - [x] 503 para nuevos endpoints (test de 503 en endpoint CDSS).
- [x] `revisor-backend` y luego `revisor-calidad` en APROBADO (iteración 6).
- [x] D-13/O23 y ESC-54/55/67: catálogo global incorporado, retiro selectivo, idempotencia, Presupuesto preservado y pruebas de conjunto aprobadas por `revisor-backend` y `revisor-calidad`.

## Archivos que toca
- sistema/app/estudios/: services.py, controller.py, schemas.py, queries.py, reglas.py, tests.py y migrations/ (si se decide)
- sistema/app/integraciones/apigen/ y sistema/app/integraciones/cdss/
- sistema/frontend/src/pages/medico/AltaEstudio.tsx, medico/MisEstudios.tsx y gerente/Catalogo.tsx; services/ y types/
- sistema/DECISIONES.md (solo para registrar los P-xx nuevos de §3.5)

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings`, más `makemigrations --check --dry-run`.
- Frontend: `npm run typecheck`, `npm run lint` y `npm run build`.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`, completo por endpoint.
- Revisión: `revisor-backend`, con iteraciones hasta APROBADO, y después `revisor-calidad`.
- Criterios: sistema/app/docs/guias/revision.md.

## Notas
- La fase 06 (Paciente con su Diagnóstico presuntivo) y la fase 07 se condicionan mutuamente:
  - V01 necesita el catálogo de esta fase;
  - el alta del Estudio necesita al Paciente.

  Ver la fase 06, §3.8.
- Ninguna migración se aplica a la base PostgreSQL compartida sin avisar al equipo.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (`informe_revisor-backend_iteracion5.md`, `checklist_endpoint_gerente_catalogo.md`).
- [x] WBS compartido sincronizado (t-3-5), sin cambiar responsables ni plazos. (Confirmado por el usuario).