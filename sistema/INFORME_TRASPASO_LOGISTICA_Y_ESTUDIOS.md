# Informe de traspaso — Estudios y Logística

**Fecha:** 2026-12-02  
**Propósito:** continuar en una nueva sesión sin perder decisiones, estado real, pruebas ni próximos pasos.  
**Regla principal:** este informe es contexto histórico; antes de modificar código hay que contrastar con el HEAD y los documentos vigentes.

---

## 1. Repositorio y entorno actual

- Raíz: `C:\Users\joaqu\Desktop\TTPS\ttps-taller-de-desarrollo-de-software-guiado-por-los-requerimientos`
- Rama actual: **`feature/recorrido`**
- HEAD al generar este informe: **`6d5d717` — `Defino planes para revisar y completar por completo el modulo de logistica`**
- Backend: Django + Django Ninja en `sistema/app/`.
- Frontend: React + Vite + TypeScript en `sistema/frontend/`.
- Base usada en el recorrido: **SQLite local**. No se ejecutó ninguna migración contra PostgreSQL compartido.
- En PowerShell usar `npm.cmd`, porque `npm` puede fallar por la política de ejecución de scripts.

### Cambios sin commitear al generar este informe

No sobrescribir ni revertir sin revisión:

```text
 M sistema/AGENTS.md
 M sistema/Estructura_Repositorio_Exoma.md
 M sistema/app/AGENTS.md
 M sistema/app/logistica/services.py
 M sistema/app/logistica/tests.py
 M sistema/app/plans/fases/03-integraciones.md
 M sistema/app/plans/fases/10-logistica.md
 M sistema/app/plans/features/logistica/00-auditoria-y-cierre.md
 M sistema/frontend/src/types/index.ts
```

No hay que tocar credenciales ni imprimir el contenido de `.env`.

### Salida literal de `git status --short`

```text
 M sistema/AGENTS.md
 M sistema/Estructura_Repositorio_Exoma.md
 M sistema/app/AGENTS.md
 M sistema/app/logistica/services.py
 M sistema/app/logistica/tests.py
 M sistema/app/plans/fases/03-integraciones.md
 M sistema/app/plans/fases/10-logistica.md
 M sistema/app/plans/features/logistica/00-auditoria-y-cierre.md
 M sistema/frontend/src/types/index.ts
```

No hay archivos sin seguimiento (`untracked`) en este estado.

### Salida de `git diff --stat`

```text
 sistema/AGENTS.md                                  |  2 +-
 sistema/Estructura_Repositorio_Exoma.md            |  6 +-
 sistema/app/AGENTS.md                              |  5 +-
 sistema/app/logistica/services.py                  | 93 +++++++++++---------
 sistema/app/logistica/tests.py                     | 71 ++++++++++++++-
 sistema/app/plans/fases/03-integraciones.md        |  2 +-
 sistema/app/plans/fases/10-logistica.md            |  5 ++
 .../features/logistica/00-auditoria-y-cierre.md    | 21 +++--
 sistema/frontend/src/types/index.ts                | 32 +++++---
 9 files changed, 173 insertions(+), 64 deletions(-)
```

### Resumen por archivo del diff pendiente

- `sistema/AGENTS.md`: frontend declarado como React + Vite + TypeScript ya inicializado.
- `sistema/Estructura_Repositorio_Exoma.md`: estructura y estado actual del frontend inicializado.
- `sistema/app/AGENTS.md`: versión 1.12 y CT de efectos externos fuera de transacciones.
- `sistema/app/logistica/services.py`: FedEx y Ministerio fuera de atomic, rechequeos idempotentes y registro de recursos externos pendientes.
- `sistema/app/logistica/tests.py`: pruebas de esas llamadas fuera de atomic, incluida `actualizar_retiro_fedex`.
- `sistema/app/plans/fases/03-integraciones.md`: FedEx stub documentado como stateless.
- `sistema/app/plans/fases/10-logistica.md`: evidencia de auditoría y recorrido manual actualizadas a 499 tests y FedEx PROGRAMADO.
- `sistema/app/plans/features/logistica/00-auditoria-y-cierre.md`: estado en revisión final, evidencia del recorrido y bloqueo de calidad por sobrecarga.
- `sistema/frontend/src/types/index.ts`: contratos TypeScript de Logística corregidos contra Ninja.

Para inspeccionar el diff completo antes de continuar:

```bash
git diff -- sistema/AGENTS.md sistema/Estructura_Repositorio_Exoma.md sistema/app/AGENTS.md sistema/app/logistica/services.py sistema/app/logistica/tests.py sistema/app/plans/fases/03-integraciones.md sistema/app/plans/fases/10-logistica.md sistema/app/plans/features/logistica/00-auditoria-y-cierre.md sistema/frontend/src/types/index.ts
```

---

## 2. Lectura recomendada para comenzar la nueva sesión

1. Este informe.
2. `sistema/AGENTS.md` — actualmente v1.4.
3. `sistema/app/AGENTS.md` — actualmente v1.12.
4. `sistema/DECISIONES.md` — actualmente v1.15, especialmente D-30, P-01, P-19, P-21, P-24, P-26, P-27 y P-37.
5. `sistema/CONTEXTO_DOMINIO.md` — actualmente v1.7.
6. `sistema/app/plans/features/logistica/00-auditoria-y-cierre.md`.
7. `sistema/app/plans/fases/10-logistica.md`.
8. `sistema/app/plans/features/estudios/plan-patologias-genes-paciente-estudio.md` y `checklist-d30-endpoints.md`.
9. `sistema/app/docs/guias/integraciones.md`, `revision.md`, `correccion.md` y `modelo_datos.md`.
10. Los planes de `sistema/app/plans/features/logistica/`.
11. Para frontend/contratos: `ninja-react-contract`, `react-feature-ui`, `exoma-ux-ui`; para backend: `django-ninja-api`, `pytest-ninja`, `api-error-handling`.

### Flujo de calidad obligatorio

- Antes de una funcionalidad backend: consultar `analista-requerimientos`.
- Crear/actualizar el plan de feature antes de implementar.
- Implementar con las skills y checklist de endpoint/contrato.
- Ejecutar tests/build reales.
- `revisor-backend` hasta APROBADO; corregir y repetir si hace falta.
- Luego `revisor-calidad`. No dar por aprobado sin su veredicto.
- No hacer `git commit`, `git push`, `git reset`, `git rebase` ni otras mutaciones Git sin confirmación explícita del usuario.
- No modificar `sistema/Documentación de requerimientos/` ni `sistema/historial/` salvo autorización específica del usuario.

---

## 3. Planes de Logística aprobados

Se eliminó `sistema/app/plans/features/plan-logistica-luciano-varalli.md` porque era un plan anterior de otro responsable. No quedan referencias a esa ruta.

La carpeta vigente es:

```text
sistema/app/plans/features/logistica/
├── 00-auditoria-y-cierre.md
├── 01-orden-recogida.md
├── 02-llegada-armado.md
├── 03-admin-muestras.md
├── 04-admin-envios.md
├── 05-comandos.md
├── 06-tests-e-integridad.md
└── 07-mapa-y-recorridos.md
```

`revisor-calidad` aprobó esos planes en iteración 2.

`plans/features/README.md` y `plans/fases/10-logistica.md` fueron actualizados para apuntar a esa carpeta.

---

## 4. Estado de la auditoría `00-auditoria-y-cierre`

### Implementación ya realizada

1. **Contratos TypeScript sincronizados con Ninja:**
   - `SampleSetLote`: eliminado `sample_sets`, agregado `fecha_creacion` y `localizacion: string`.
   - `MuestraRecibida.estudio`: `string` (`EST-0001`).
   - `fecha_llegada_central` e `insuficiente`: admiten `null`.
   - `volumen_ml`: **`string | null`**, porque Ninja serializa `Decimal` como string.
   - `MuestraTransporte`: `id_muestra`, `estado_logistico`, `fecha_recogida`, `fecha_llegada_central`.
   - `OrdenDelDia`: agregado `id_orden`.
   - `Llegada.recibidas`: objetos `MuestraTransporte`; agregado `lotes: LoteResumen[]`.

2. **Efectos externos fuera de transacciones:**
   - `programar_retiro`: valida antes, llama a FedEx fuera de `transaction.atomic`, valida URL https y persiste con nuevo bloqueo y segundo control de retiro único.
   - `actualizar_retiro_fedex`: consulta FedEx fuera y luego abre transacción, bloquea y rechequea que el retiro siga pendiente antes de transicionar.
   - `solicitar_autorizacion_ministerio`: llamada externa fuera de atomic y rechequeo idempotente al persistir.
   - Si el guardado local falla, se registra el identificador externo para revisión; no se presenta el rollback como si el recurso externo no existiera.

3. **Tests agregados:** verifican que programación, consulta de estado y Ministerio se ejecutan fuera de atomic.

4. **Documentación actualizada:**
   - Fase 03: stub de FedEx es stateless y su ID codifica la fecha.
   - `AGENTS.md` y `Estructura_Repositorio_Exoma.md`: frontend ya inicializado.
   - `app/AGENTS.md`: CT de efectos externos.
   - Planes de cierre con evidencia y estado real.

### Evidencia final actual

- **499 tests OK, 13 skipped** en toda la suite.
- **39 tests de Logística OK, 3 skipped**.
- `npm.cmd run typecheck`: OK.
- `npm.cmd run lint`: OK.
- `npm.cmd run build`: OK, 132 módulos, aproximadamente 1.64 s.
- `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings`: No changes detected.
- `git diff --check`: sin errores.

### Recorrido manual real en Chrome

Con datos demo en SQLite local se verificó:

1. Recogida de 10 Muestras.
2. Llegada al laboratorio y lote completo con origen y Autorización del Ministerio.
3. Muestras recibidas y Sample sets visibles.
4. CSV con HTTP 200.
5. Autorización PDF con HTTP 200.
6. Sellado.
7. Programación del retiro con HTTP 201.
8. Consulta real de FedEx: **PROGRAMADO**, fecha `2026-12-03 10:00 -03:00`, `simulado=False`.

**No se forzó el retiro ni la transición.** Queda ejecutar `consultar_retiros_fedex` cuando se alcance la fecha real programada.

### Estado de revisión

- `revisor-backend`: **APROBADO en iteración 2**.
- `revisor-calidad`: **sin veredicto**. Tres intentos fallidos por HTTP 429/sobrecarga del proveedor, no por defectos del código.
- `00-auditoria-y-cierre.md` quedó como **en revisión final**, con ese impedimento registrado. No presentarlo como aprobado final.

---

## 5. Estado anterior de Estudios/Pacientes (D-30)

Estos cambios ya fueron integrados en commits anteriores; no están en el diff actual de Logística.

### Nueva regla registrada

D-30 (instrucción del profesor del 2026-12-02):

- Alta Paciente concentra SNOMED → CDSS → Apigen con Patologías y Genes obligatorios.
- Alta Estudio precarga los datos registrados en Paciente sin reconsultar ese conjunto.
- Permite agregar otras Patologías con sus Genes y buscar Genes adicionales por símbolo.
- No agregar textos ni botones innecesarios.

### Cambios técnicos realizados

- Nueva instantánea `DiagnosticoPresuntivoGen` para conservar Genes obligatorios por Diagnóstico presuntivo.
- `Paciente.id_medico_alta` para autorizar la primera precarga clínica. Después, acceso también por Estudio solicitado; ajenos reciben 404 sin datos.
- Alta Estudio incluye presuntivos aunque no se envíen en el payload.
- Asociación posterior de Patologías es aditiva, sin retiro (P-21 sigue abierto).
- Genes de nuevas Patologías y adicionales se validan mediante Apigen.
- Símbolos inválidos se rechazan localmente antes de llamar a Apigen.
- `simulado` se propaga de Apigen/CDSS.
- Un gen adicional que pasa a ser obligatorio se reconcilia con `agregado_por_medico=False` en una sola fila.
- `CambioDeEstado(Creado)` inicial y rollback comprobados.
- Corrección de un docstring roto preexistente en `dar_alta_paciente`.
- Se agregó `simulado` al schema de Familiograma.

### UI actual esperada

- AltaPaciente: buscador de Síntomas, mensaje simple **“Consultando CDSS…”**, resultados con Patologías y Genes. Sin cuadro azul ni textos estáticos extra.
- AltaEstudio: sin tarjeta de Síntomas/CDSS; identificación del Paciente precarga Patologías/Genes. Otras Patologías y adicionales por símbolo. Se eliminaron textos vacíos/explicativos que el usuario no quería.
- Al cambiar el ID del Paciente se invalida inmediatamente la precarga anterior para evitar carreras.
- MisEstudios: el 500 por columna ausente se corrigió aplicando migraciones a SQLite local; endpoint posterior 200 con lista vacía.

### Evidencia anterior

- **496 tests OK** en esa etapa.
- `revisor-backend`: APROBADO en iteración 4.
- `revisor-calidad`: había devuelto NO APROBADO por carrera al cambiar Paciente y documentación vieja. Se corrigieron carrera, `CONTEXTO_DOMINIO.md` y plan de fase 07, pero falta volver a ejecutar la compuerta final.

### Pendientes heredados que no deben olvidarse

1. **Pacientes anteriores a D-30 sin instantánea de Genes:** requieren una decisión del equipo/PO sobre su actualización. No completarlos por suposición ni crear una migración automática sin definición. Referencia: `plans/features/estudios/checklist-d30-endpoints.md`.
2. **`ESPECIFICACION_VIGENTE.md`:** sigue desactualizado respecto de Decisiones v1.15, Contexto v1.7 e Instrucciones v1.4. Esa ruta está protegida como solo lectura: **pedir autorización explícita antes de modificarla**. Luego repetir `revisor-calidad` de D-30.

---

## 6. Integraciones externas: estado real

### SNOMED

Funciona en HTTP real. Ejemplo verificado `q=fiebre` → HTTP 200 con resultados y SCTID. No usar stub en ejecución normal salvo tests.

### CDSS

Funciona en HTTP real con estrategia `MAYOR_CANTIDAD_CARDINALES`.

Casos verificados:

| Síntoma | SCTID | Resultado real |
|---|---:|---|
| Dolor neuropático | `247398009` | FABRY |
| Esplenomegalia | `16294009` | GAUCHER |
| Opacidad corneal | `64634000` | MPS1 |
| Miocardiopatía hipertrófica | `233873004` | POMPE |
| Hipotonía (directo CDSS) | `398152000` | POMPE |
| Hepatoesplenomegalia | `36760000` | ASMD |

Otros casos:

- Dolor neuropático + Esplenomegalia → **FABRY + GAUCHER**.
- Dolor neuropático + Proteinuria → **FABRY** con dos coincidencias.
- Anemia + Fatiga, ambos solo secundarios → `compatible=false`, sin patologías.
- Un síntoma compartido se resuelve por cardinalidad y estrategia; no siempre implica varias patologías.
- La búsqueda SNOMED de “hipotonía” no devolvió el término general `398152000` en los primeros resultados; para probar Pompe usar Miocardiopatía hipertrófica.

### Apigen

Sigue con **NXDOMAIN** en `edmrjmfjklwgazzztjcl.supabase.co`. Las peticiones ni siquiera llegan al proveedor. No cambiar a stub en ejecución normal para ocultarlo. Tests usan stubs/mocks de forma aislada.

### Recorridos

- Adaptador existente en `integraciones/recorridos/`, pero no conectado al negocio ni al frontend.
- Modo por defecto `stub`, que conserva el orden sin optimizar.
- URL documentada: `https://optimizacionapi.vercel.app/api/optimizacion`.
- Autenticación no documentada; el cliente solo agrega `X-API-Key` si se configura una clave.
- `CentroDeExtraccion.ubicacion` es texto, sin lat/lon. P-27 sigue abierto.
- La API conserva origen/destino y solo ordena intermedias. No devuelve IDs, geometría vial, distancia, duración ni GPS.

### FedEx

El entorno actual usa HTTP real. El retiro del recorrido manual fue creado realmente y quedó **PROGRAMADO**. No crear duplicados ni forzar su transición. El stub de tests es stateless y codifica la fecha en el ID.

---

## 7. Mapa: decisión y límites

Se eligió **Leaflet** como criterio técnico por coherencia con OSRM/OpenStreetMap, sin API key de Google, mientras que Street View es más útil para panorámicas que para ordenar paradas.

Reglas para una futura implementación:

- Origen y destino se fijan antes de optimizar.
- Solo se ordenan paradas intermedias.
- Una vez fijada la Orden del día, el Transportista no la altera.
- Mostrar marcadores y secuencia, no geometría vial, distancia, duración, ETA ni posición actual.
- Mantener asociación `parada ↔ coordenada`, incluso con duplicados.
- Mapa de Transportista es **Deseable P-11**, no firme.
- No hay componente ni dependencia de mapa actualmente. No se implementó en `00`.

---

## 8. Próximos pasos recomendados

### Inmediato

1. Reintentar `revisor-calidad` para `00-auditoria-y-cierre` cuando el proveedor esté disponible, adjuntando este mismo informe y evidencias.
2. Cuando se alcance `2026-12-03 10:00 -03:00`, ejecutar desde `sistema/app`:
   ```bash
   poetry run python manage.py consultar_retiros_fedex
   ```
   Verificar que lote, Muestras y Estudios pasen a **En viaje a la Facility de secuenciación**. No alterar el proveedor manualmente.
3. Sincronizar WBS con evidencia, sin cambiar responsables ni plazos.

### Continuar con los planes

1. **01-orden-recogida:** revisión/aceptación manual y contratos ya corregidos. Orden propia, centro/Muestra ajena, recogida parcial y errores 400/404/409.
2. **02-llegada-armado:** agregar prueba de dos `registrar_llegada` concurrentes con armado completo y revisar conciliación externa. Mantener P-03.
3. **03-admin-muestras:** revisar tabla versus cuadrícula/maqueta y rótulos P-24/P-37/P-17 sin agregar funcionalidad no respaldada.
4. **04-admin-envios:** completar en solo lectura las cuatro situaciones N-01 de Facility, con etiquetas/cantidades y sin acciones administrativas ni E13→E14. Revisar efectos externos ya corregidos.
5. **05-comandos:** probar errores por lote y continuidad; no presentar los comandos como scheduler ni optimización.
6. **06-tests-e-integridad:** concurrencia real en PostgreSQL y skips documentados. ESC-23 queda solo validación documental por P-03.
7. **07-mapa-y-recorridos:** después de definir coordenadas, contrato de salida y asociación de paradas, implementar Leaflet con estados de UI y atribución OSM.

---

## 9. Advertencias para no repetir errores

- No reescribir Logística desde cero: gran parte ya está implementada.
- No tomar checks del WBS como evidencia de cierre: falta sincronización y `revisor-calidad`.
- No ejecutar migraciones contra PostgreSQL compartido sin aviso.
- No ocultar skips de PostgreSQL como si fueran pruebas exitosas.
- No usar stubs en ejecución normal para ocultar Apigen caído.
- No forzar retiros reales ni estados de FedEx.
- No agregar textos, botones, GPS, métricas, estados ni relaciones no respaldados.
- No modificar `.env` ni exponer claves.
- No borrar ni revertir los cambios actuales sin revisar antes con el usuario.
- Si una revisión falla por proveedor/sobrecarga, registrarla como pendiente, no como aprobada.
