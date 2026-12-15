# Guía — Catálogo clínico inicial (Síntomas Cardinales y Secundarios por Patología)

**Versión 1.3 · 2026-12-15.** §3 agrega la coherencia con el catálogo del CDSS, §7 corrige cuándo se obtienen los Genes y §9 menciona la suma manual. Se conserva lo de la v1.2.

**Versión 1.2 · 2026-12-05.** §9 se actualiza a D-31: intersección V01 local ∩ CDSS ∩ D-01 y autoinclusión. Se eliminan referencias a la primera implementación paralela y a campos que ya no existen. Se conserva v1.1 como antecedente. **Versión 1.0 · 2026-12-02.** Documento técnico del nivel 1, subordinado a `sistema/AGENTS.md` y `sistema/DECISIONES.md`. Surge de la feature 4 de la fase 06 (`plans/features/pacientes/plan-catalogo-clinico.md`). No define reglas de dominio: las cita por identificador.

## 1. Para qué sirve

La validación V01 (D-23; O17–O19; ESC-37) exige que el Paciente tenga **un Síntoma Cardinal o al menos dos Secundarios** de la Patología, según el catálogo propio del core y no según el criterio del CDSS. Ese catálogo es la tabla `se_caracteriza` (Patología + Síntoma + tipo).

`cargar_datos_iniciales` siembra solo los **nombres** de las cinco Patologías de D-01 (Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD). Sin Síntomas clasificados, V01 no se puede evaluar. El comando `cargar_catalogo_clinico` carga esa clasificación desde un archivo del equipo médico.

El Gerente médico puede mantener este mismo catálogo por pantalla (ESC-08/09, `configurar_sintomas_patologia`). La carga inicial es solo el punto de partida y **no pisa** lo que el Gerente haya configurado, salvo orden explícita (`--reemplazar`).

## 2. Quién aporta los datos

**El equipo médico.** Los Síntomas, sus SCTID de SNOMED y su clasificación como Cardinal o Secundario son un dato clínico: no se inventan ni se deducen en el código, la documentación ni los tests. Los SCTID que usan los tests son ficticios.

El archivo `docs/catalogo_clinico/catalogo_clinico.ejemplo.json` es solo una **plantilla de formato**. Sus valores son marcadores (`COMPLETAR-…`) y el comando la rechaza si se la carga sin completar.

## 3. Formato del archivo (JSON, UTF-8)

```json
{
  "patologias": [
    {
      "nombre": "Fabry",
      "sintomas": [
        {"sctid": "…", "termino_preferido": "…", "tipo": "Cardinal"},
        {"sctid": "…", "termino_preferido": "…", "tipo": "Secundario"}
      ]
    }
  ]
}
```

| Campo | Regla |
|---|---|
| Raíz | Solo la clave `patologias`: una lista con al menos una Patología. |
| `nombre` | El de una Patología **ya sembrada** (sin distinguir mayúsculas). No se crean Patologías nuevas: primero `cargar_datos_iniciales`. No puede repetirse en el archivo. |
| `sintomas` | Lista con al menos un Síntoma. |
| `sctid` | **Texto** con solo dígitos, hasta 50 caracteres (integraciones.md §4). Entre comillas, para no perder ceros ni precisión. No puede repetirse dentro de una Patología. |
| `termino_preferido` | Texto de 3 a 255 caracteres. Con confirmación de SNOMED es la clave de búsqueda; lo que se guarda es el término que SNOMED devuelve. El mismo SCTID debe llevar el mismo término en todo el archivo. |
| `tipo` | `Cardinal` o `Secundario` (los valores de `TipoSintoma`; no distingue mayúsculas). |
| Claves extra | Se rechazan: cada objeto lleva únicamente las claves de esta tabla. |

**Cardinal: a lo sumo uno por Patología.** Decisión del usuario del 2026-12-02: el ajuste 19 (O11, O18, S08 I3) prevalece sobre la estrategia de varios cardinales del CDSS (P-28, que sigue abierto). Es la misma regla que la restricción de base `se_caracteriza_un_solo_cardinal_por_patologia`.
- Dos o más Cardinales en una Patología: el archivo se rechaza entero (422).
- **Ningún** Cardinal: se carga, con una advertencia, porque `validar_catalogo_clinico` exige exactamente uno. V01 también admite dos Secundarios, pero esa Patología no queda «habilitada» para ese chequeo.
- **Coherencia con el CDSS (2026-12-15):** la Patología se asigna **automáticamente** en el alta solo si cumple este catálogo **y** la sugiere el CDSS (D-31; el Médico puede además sumar a mano otras de D-01), que responde «no compatible» si ningún Síntoma es cardinal **en su catálogo propio y fijo** (`GET /api/v1/patologias` del módulo). El Cardinal local conviene que sea uno de los cardinales del CDSS; si no, el alta con ese Síntoma queda bloqueada.

Un mismo Síntoma puede figurar en varias Patologías.

## 4. Cómo ejecutarlo

Desde `sistema/app`, contra una base **local** (no contra la PostgreSQL compartida sin aviso del equipo):

```bash
poetry run python manage.py cargar_datos_iniciales          # una vez: roles y Patologías
poetry run python manage.py cargar_catalogo_clinico ruta/al/catalogo.json --dry-run   # revisar sin escribir
poetry run python manage.py cargar_catalogo_clinico ruta/al/catalogo.json
```

| Opción | Efecto |
|---|---|
| `--dry-run` | Valida el archivo y compara con la base. Muestra qué haría. **No consulta a SNOMED ni escribe.** Detecta igual los conflictos. |
| `--sin-confirmar-snomed` | Registra los Síntomas nuevos tal como vienen en el archivo, sin consultar a SNOMED y sin `publicacion`. Solo para desarrollo sin red; **se aparta de P-33**. |
| `--reemplazar` | Sustituye el catálogo de una Patología que ya tiene uno distinto (p. ej. el que configuró el Gerente). Avisa cuántos Síntomas reemplaza. |

La variable `INTEGRACION_SNOMED_MODO` elige el cliente real o el stub (integraciones.md §1); SNOMED usa `http` por defecto (D-09, integraciones.md §5). Un stub devuelve datos simulados que no tienen por qué incluir los SCTID reales del equipo: con él, la confirmación puede fallar. Para cargar con los datos reales conviene el modo `http`; sin red, `--sin-confirmar-snomed` (solo desarrollo).

## 5. Qué hace, en orden

1. **Valida el archivo** entero, sin tocar la base (§3).
2. **Planifica contra la base**, solo lectura. Para cada Patología:
   - sin catálogo → se carga;
   - catálogo idéntico → no cambia;
   - catálogo distinto → **conflicto 409**, y no se modifica ninguna Patología (todo o nada). Con `--reemplazar` se sustituye.
   Un Síntoma que ya está en el catálogo local **nunca se modifica**; si su término difiere, se advierte.
3. **Confirma en SNOMED** (P-33) solo los SCTID que faltan localmente: se vuelven a buscar por su término y solo se registran si SNOMED devuelve ese mismo SCTID. Esta llamada va **fuera** de la transacción. Si SNOMED no confirma un Síntoma (400) o no responde (503), no se escribe ninguna relación.
4. **Escribe en una transacción** las relaciones `se_caracteriza`, con bloqueo de la Patología. Si la base rechaza algo por una carrera (p. ej. el Gerente configuró a la vez), 409 y rollback.

Es **idempotente**: correrlo dos veces con el mismo archivo no cambia nada ni consulta a SNOMED la segunda vez.

## 6. Errores

| Situación | Resultado |
|---|---|
| Archivo inexistente, ilegible o con JSON roto | Error: «No se pudo leer el archivo JSON del catálogo clínico.» |
| Estructura o valores inválidos (§3), dos Cardinales | Error (422 en el servicio) con el dato que falla. No se escribe nada. |
| Patología no sembrada | Error (400): sembrarla antes. |
| Más de una Patología con el mismo nombre en la base | Error (400): «Catálogo existente ambiguo». |
| Catálogo distinto ya cargado | Error (409): lista las Patologías. Usar `--reemplazar` solo si se quiere sustituirlo. |
| SNOMED no confirma un Síntoma | Error (400) con el SCTID y el término. |
| SNOMED caído o no configurado | «Servicio externo no disponible. No se cargó el catálogo clínico.» (503) |

## 7. Lo que esta carga **no** hace

- **No registra los Genes obligatorios.** Vienen de Apigen y se obtienen en el Alta de Estudio, no en el Alta de Paciente (D-30, corrección del 2026-12-12). `validar_catalogo_clinico` exige Cardinal **y** Genes: con solo esta carga una Patología aún no queda habilitada por ese chequeo.
- **No evalúa V01.** La evalúa el alta de Paciente (`pacientes/services.py`, feature 5; §9). Esta carga solo deja el catálogo listo.
- **No toca los mapeos con el CDSS ni con Apigen.** Los nombres sembrados se relacionan por nombre con el código del CDSS (`pacientes.services._patologia_local`, alias `mps1`) y con el de Apigen (`estudios.services._CODIGOS_APIGEN`). Un test de contrato falla si alguien renombra una Patología sembrada.
- **No resuelve P-28, P-33 ni P-22.** Respeta la decisión provisoria sobre cardinales y el criterio de P-33 de que el catálogo usa SCTID de SNOMED; la equivalencia SNOMED–CDSS sigue abierta.

## 8. Archivos

- `estudios/catalogo_clinico.py` — validación, planificación y carga.
- `estudios/management/commands/cargar_catalogo_clinico.py` — comando.
- `estudios/tests_catalogo_clinico.py` — tests.
- `docs/catalogo_clinico/catalogo_clinico.ejemplo.json` — plantilla de formato.

## 9. Cómo usa V01 este catálogo (D-31 vigente)

Guía vigente: `plans/features/pacientes/plan-validacion-clinica-autoinclusion.md`. En el alta de Paciente, `_patologias_que_cumplen_v01` evalúa cada Patología con `se_caracteriza`: se cumple si el Paciente seleccionó su **Cardinal** o **al menos dos Secundarios distintos** de esa misma Patología (O17 I4–I7, O18, O19, V01 p.9, ESC-37).

- Solo cuentan los Síntomas clasificados para esa Patología. El Cardinal de otra no sirve; un mismo Síntoma no cuenta dos veces ni se suman Secundarios de Patologías distintas.
- **Una Patología sin catálogo no cumple V01.** Para el recorrido real hay que configurar el catálogo con el Gerente médico mediante SNOMED.
- Una Patología con cero Cardinales (§3, advertencia) puede cumplir V01 con dos Secundarios.
- El resultado final es **V01 local ∩ CDSS ∩ D-01**: se autoincluyen todas las coincidencias y no se elige ni se descarta un subconjunto; el Médico puede sumar a mano otras de D-01, sin exigirles V01 ni CDSS. La primera implementación paralela fue retirada.
- En altas nuevas con sospecha Clínica se exige ingresar Síntomas. La exención provisoria de P-01 es solo para la sospecha familiar asintomática.
- La vista previa no expone `cumple_validacion` ni `mensaje_validacion`; esos campos pertenecen a la primera implementación retirada.
- Los tests usan SCTID ficticios. `tests_validacion_clinica.py` es la cobertura vigente; `tests_helpers.catalogo_v01` quedó sin uso.
