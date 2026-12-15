# Plan — Catálogo clínico inicial para V01 (Feature 4 de la fase 06)

**Fase:** 06 (WBS t-3-4)

**Objetivo:** un comando idempotente que carga, desde un archivo JSON del equipo médico, los Síntomas (SCTID de SNOMED, P-33) y su tipo, Cardinal o Secundario, para cada Patología sembrada (`se_caracteriza`). Es el insumo de la feature 5 (V01: un Síntoma Cardinal o al menos dos Secundarios; D-23, O17–O19, ESC-37). Sembrar solo los nombres de las Patologías (`cargar_datos_iniciales`, D-01) no habilita un catálogo clínico.

**Numeración:** la feature 4 se adopta de `06-pacientes.md` (checklist de pasos): «catálogo clínico inicial para V01», aprobada por el usuario el 2026-11-30. Se apoya en la decisión provisoria de §3.8b de la fase («semillas»), que el PO no resolvió.

**Análisis:** D-01, D-23, D-30; P-22, P-28 y P-33 (abiertos); LEL v3.2 O11, O17–O19, S08 I3; ESC-08/09 (catálogo del Gerente) y ESC-37; ajuste 19 de `modelo_datos.md`. Consulta a `analista-requerimientos`: **pendiente** (el usuario no usa Claude Code; ver «Estado»).

**Decisiones del usuario (proyecto, no del PO):**
- **2026-11-30:** aprobada la feature 4 con el alcance de `06-pacientes.md`. Los datos clínicos los aporta el equipo médico en un archivo; no se inventan Síntomas, SCTID ni clasificaciones.
- **2026-12-02:** **a lo sumo un Síntoma Cardinal por Patología.** El ajuste 19 (O11, O18, S08 I3) es más reciente que P-28 y prevalece sobre la estrategia de «más cardinales coincidentes» del CDSS. P-28 sigue abierto; esto es un criterio del proyecto y no lo resuelve.

**Decisiones técnicas (CT, no documentadas por el PO):**
1. **Archivo y comando propios.** `estudios/catalogo_clinico.py` (lógica) y `cargar_catalogo_clinico` (comando fino). No se amplía `cargar_datos_iniciales`: su contrato es «semillas confirmadas, sin catálogo clínico» y esta carga depende de datos que todavía no existen. El comando usa el mismo patrón de archivo opcional y de validación estricta de claves.
2. **No pisa lo configurado.** Una Patología sin catálogo se carga; una con el mismo catálogo no cambia; una con uno distinto (p. ej. el que configuró el Gerente médico) es un conflicto (409) y no se modifica ninguna Patología de la corrida. `--reemplazar` lo sustituye de forma explícita.
3. **Cardinales.** Dos o más en una Patología: se rechaza el archivo entero (422), igual que la restricción de base `se_caracteriza_un_solo_cardinal_por_patologia`. **Cero Cardinales: se carga con una advertencia**, porque `validar_catalogo_clinico` y `configurar_sintomas_patologia` exigen exactamente uno. Se eligió no bloquear para no impedir que el equipo médico cargue una Patología que V01 resolvería con dos Secundarios. **A confirmar por el usuario** (ver «Pendientes»).
4. **Confirmación con SNOMED (P-33), por defecto.** Los SCTID que faltan localmente se vuelven a buscar por su término y solo se registran si SNOMED devuelve ese mismo SCTID; se guardan el término y la publicación de SNOMED, no los del archivo. Reutiliza `estudios.services._registrar_sintomas_snomed`, la misma regla que el catálogo del Gerente. `--sin-confirmar-snomed` (solo desarrollo sin red) los registra tal como vienen y se aparta de P-33.
5. **Un Síntoma ya existente nunca se modifica**; si su término difiere del archivo se advierte.
6. **Todo o nada.** Se valida el archivo entero y se planifica contra la base antes de llamar a SNOMED o escribir. La llamada HTTP va fuera de la transacción; las relaciones se escriben en una transacción con bloqueo de la Patología; `IntegrityError` → 409 con rollback.
7. **`--dry-run`.** Valida y compara con la base sin consultar a SNOMED ni escribir. Detecta igual los conflictos.
8. **SCTID como texto.** El archivo exige texto con solo dígitos (integraciones.md §4): un número JSON puede perder ceros o precisión.
9. **No registra Genes.** Los Genes obligatorios vienen de Apigen y se obtienen en el Alta de Estudio, no en el Alta de Paciente (D-30, corrección del 2026-12-12). Con solo esta carga una Patología aún no pasa `validar_catalogo_clinico` (exige Cardinal y Genes).
10. **Contrato con los mapeos por nombre.** Las Patologías sembradas deben coincidir con `pacientes.services._patologia_local` (código del CDSS, feature 3) y con `estudios.services._CODIGOS_APIGEN` (D-30). Un test de contrato lo comprueba con la semilla real. Se asume que el CDSS real usa los mismos códigos que Apigen (FABRY, POMPE, MPS1, GAUCHER, ASMD); el stub y el alias `mps1` lo respaldan, pero GenLab P04/P17 sigue abierto.
11. **Sin endpoints, sin migración y sin frontend.** El catálogo se mantiene luego por la pantalla del Gerente (ESC-08/09). No cambia `models.py`.

**Skills aplicadas:** `django-ninja-api` (capas: lógica en el servicio, comando fino; errores de dominio §12), `pytest-ninja` (estructura de tests), `api-error-handling`.

**Estado:** implementado; los 33 tests nuevos pasan en un arnés mínimo con los `models.py`, `services.py` y `errores.py` reales y stubs del resto (ver «Evidencia»). **Pendiente de verificación en el repositorio** (tests de `estudios` y suite completa, `makemigrations --check`). **Pendiente el archivo del equipo médico**: sin él la feature no está terminada. Las revisiones de `revisor-backend` y `revisor-calidad` no se realizan: el usuario no usa Claude Code; la verificación se hace con la salida de tests que pega el usuario.

## Checklist de pasos
- [x] Decisión del usuario sobre cardinales (2026-12-02).
- [x] `estudios/catalogo_clinico.py`: `leer_archivo`, `validar_archivo`, `_planificar`, `cargar_catalogo_clinico`.
- [x] `estudios/management/commands/cargar_catalogo_clinico.py` (`--dry-run`, `--reemplazar`, `--sin-confirmar-snomed`).
- [x] `estudios/tests_catalogo_clinico.py` (33 tests).
- [x] Plantilla de formato `docs/catalogo_clinico/catalogo_clinico.ejemplo.json` (solo marcadores).
- [x] Guía `docs/guias/catalogo_clinico.md`.
- [x] Documentación: `app/AGENTS.md` (v1.12), `DECISIONES.md` (v1.16, fila P-28), `docs/guias/modelo_datos.md` y `docs/guias/integraciones.md`.
- [ ] Copiar los archivos al repositorio (ver «Archivos que toca»). Si `estudios/management/` ya existe, no pisar sus `__init__.py`.
- [ ] Tests de `estudios` y suite completa en verde (pegar la salida).
- [ ] `makemigrations --check --dry-run`: sin cambios.
- [ ] Verificar que `TipoSintoma.SECUNDARIO` tiene el valor `Secundario` (ver «Pendientes»).
- [ ] El equipo médico entrega el archivo con las cinco Patologías (D-01).
- [ ] Corrida local: `--dry-run`, carga real con SNOMED en modo `http` y segunda corrida («sin cambios»).
- [ ] Consulta a `analista-requerimientos` (no se hace en esta sesión).
- [ ] Cierre de seguimiento (WBS t-3-4).

## Archivos que toca
Nuevos:
- `sistema/app/estudios/catalogo_clinico.py`
- `sistema/app/estudios/management/commands/cargar_catalogo_clinico.py` (más `management/__init__.py` y `commands/__init__.py` si no existen)
- `sistema/app/estudios/tests_catalogo_clinico.py`
- `sistema/app/docs/guias/catalogo_clinico.md`
- `sistema/app/docs/catalogo_clinico/catalogo_clinico.ejemplo.json`

Modificados (solo documentación): `sistema/app/AGENTS.md`, `sistema/DECISIONES.md`, `sistema/app/docs/guias/modelo_datos.md`, `sistema/app/docs/guias/integraciones.md`, `plans/features/pacientes/plan-patologia-sospechada.md` (verificación de la feature 3) y `06-pacientes.md`.

No cambian `estudios/models.py`, `estudios/services.py`, `pacientes/`, `integraciones/` ni el frontend.

## Cómo se verifica
```
poetry run python manage.py test estudios.tests_catalogo_clinico --settings=config.test_settings
poetry run python manage.py test --settings=config.test_settings
poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```
Prueba manual, contra una base **local** y con el archivo real del equipo médico:
```
poetry run python manage.py cargar_datos_iniciales
poetry run python manage.py cargar_catalogo_clinico ruta/catalogo.json --dry-run
poetry run python manage.py cargar_catalogo_clinico ruta/catalogo.json
poetry run python manage.py cargar_catalogo_clinico ruta/catalogo.json     # debe decir «sin cambios»
```

## Checklist del endpoint
No aplica: la feature no agrega ni modifica endpoints. Los errores siguen CT-O1: 422 para el archivo mal formado (`DatosInvalidos`), 400 para la regla de dominio (`ErrorDeDominio`), 409 para el conflicto (`ConflictoDeDominio`) y 503/502 para SNOMED. El comando los muestra como `CommandError`.

## Tests (nombres con la regla que prueban)
`CargaDelCatalogoTests`: carga con confirmación de SNOMED y publicación guardada; segunda corrida sin cambios y sin consultar a SNOMED; solo se confirman los Síntomas que faltan; un Síntoma existente no se modifica y se advierte; varias Patologías comparten un Síntoma; nombre de Patología y `tipo` sin distinguir mayúsculas.

`ErroresDeCargaTests`: SNOMED no confirma (400, sin escribir); SNOMED caído (503, sin relaciones); Patología no sembrada; Patología duplicada en la base; catálogo distinto es conflicto y no se toca nada (todo o nada); `reemplazar`; `dry_run` sin escribir ni consultar; `dry_run` detecta conflictos; carrera con la base → 409 y sin relaciones.

`SinConfirmarSnomedTests`: carga desde el archivo sin consultar a SNOMED y sin publicación.

`CardinalesTests` (ajuste 19): dos Cardinales se rechazan y no se carga nada; sin Cardinal se carga con advertencia; la base rechaza un segundo Cardinal; el catálogo cargado no habilita solo `validar_catalogo_clinico` (faltan los Genes de Apigen, D-30).

`ValidacionDelArchivoTests`: 17 estructuras o valores inválidos (`subTest`), todos 422 sin escribir; archivo inexistente o con JSON roto.

`ComandoTests`: carga e informe por Patología; idempotencia; `--dry-run`; archivo ilegible; catálogo distinto; `--reemplazar`.

`ContratoConLosMapeosDeLaSemillaTests`: las cinco Patologías de D-01 están sembradas; cada una se relaciona con su código del CDSS; el nombre del stub del CDSS también; cada una tiene su código de Apigen.

## Evidencia (2026-12-02)
- Arnés mínimo (`/tmp`, Django 6.1.4, SQLite en memoria) con los `models.py`, `services.py` y `errores.py` **reales** subidos y stubs de `config`, `usuarios`, `integraciones` y `estados`: `Ran 33 tests … OK`. Los tests de contrato corrieron contra `pacientes/services.py` y `estudios/services.py` reales.
- **Límites de esa evidencia:** no es el repositorio ni su `config/test_settings.py`. `TipoSintoma` y `cargar_datos_iniciales` son reconstrucciones mínimas, y no se corrió la suite completa ni `makemigrations --check`. No sustituye la verificación del usuario en el repositorio.
- La plantilla `catalogo_clinico.ejemplo.json` se rechaza sin completar («el SCTID … debe ser un texto con solo dígitos»), como se pretende.

## Pendientes
- **A confirmar por el usuario:** Patología con **cero** Cardinales (hoy: se carga con advertencia). Alternativa: rechazarla, para alinearla con `configurar_sintomas_patologia` y `validar_catalogo_clinico`, que exigen exactamente uno. La decisión del 2026-12-02 fue «máximo uno».
- **Tensión señalada, no resuelta:** el Gerente médico y `validar_catalogo_clinico` exigen exactamente un Cardinal; V01 (D-23) admite «un Cardinal o dos Secundarios». Si la feature 5 evalúa V01 con el catálogo, una Patología sin Cardinal solo se podrá satisfacer con dos Secundarios.
- **Verificar:** que el valor de `TipoSintoma.SECUNDARIO` sea `Secundario`. Solo se vio el literal `'Cardinal'` en `models.py`; el código toma los valores de `TipoSintoma.values` y los tests usan `TipoSintoma.SECUNDARIO`, así que debería ser indiferente, pero la guía y la plantilla escriben `Secundario`.
- **Verificar:** dónde está `cargar_datos_iniciales` y si `estudios/management/` ya existe (el comando nuevo vive en `estudios`).
- P-28, P-22 y la equivalencia SNOMED–CDSS (GenLab P04) siguen abiertos.
- Fuera de alcance: la pantalla Gerente_Catalogo (fase 07), la validación V01 (feature 5) y el registro de Genes (D-30).

## Notas
- Con esta feature la única fuente de verdad del tipo de cada Síntoma sigue siendo `se_caracteriza`; el Gerente puede cambiarlo después por pantalla. La carga inicial no tiene mecanismo para reaplicarse sin `--reemplazar`, a propósito.
- El mensaje final del comando recuerda que los Genes vienen de Apigen. `cargar_datos_iniciales` ya avisa que las Patologías sin Cardinal ni Genes no están habilitadas; no se lo modifica.

## Cierre de seguimiento
- [ ] Documentación e índice global actualizados con evidencia del repositorio.
- [ ] WBS compartido sincronizado (t-3-4), sin cambiar responsables ni plazos.