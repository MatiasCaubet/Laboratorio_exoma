# Plan — Validaciones transversales de habilitación económica (Feature 8)

**Fase:** 08

**Objetivo:** Implementar las validaciones transversales que aplican a todos los canales de pago y a la autorización de obra social: bloqueo de pagos mientras haya solicitud pendiente o reclamo en curso (D-32), exclusividad Pago XOR Autorizada por Estudio (D-35), y cálculo del importe aplicando primero el % de cobertura de la obra social y luego el cupón (D-36). No crea estados nuevos en el Estudio.

**Análisis:** Decisiones del PO (criterio: opción más lógica) registradas en `DECISIONES.md`:
- **D-32:** mientras la solicitud de obra social esté pendiente o haya un reclamo en curso, se bloquean tarjeta y Mercado Pago para ese Estudio. La demora del Administrativo es responsabilidad de la administración.
- **D-35:** un Estudio no puede tener a la vez un Pago y una Autorizada; el backend lo valida. La pantalla del Paciente muestra "Habilitación económica completa" también con una Autorizada. Consistente con D-28.
- **D-36:** cálculo del importe: primero el % de cobertura de la obra social sobre el importe, y sobre el resto se aplica el cupón. Vale para tarjeta y Mercado Pago. Cierra P-06.
- **D-38:** cobertura parcial: con una Autorizada de cobertura menor al 100%, el Paciente paga el saldo y luego se aplica el cupón sobre ese saldo (D-36); recién con ese Pago queda habilitado el estudio.
- **D-39:** la solicitud de cobertura exige presupuesto emitido; no se puede crear una solicitud a la obra social si el estudio no tiene Presupuesto.

Consulta a `analista-requerimientos` resuelta para el alcance de validaciones transversales. P-62 (confirmación del PO de D-38, D-39 y D-40) queda pendiente del PO.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

**Estado:** HECHO (backend y frontend, Feature 8 cerrada); pendiente la confirmación del PO en P-62

---

## Decisiones que implementa

| ID | Qué implementa |
|----|----------------|
| D-32 | Bloqueo de tarjeta y Mercado Pago mientras solicitud pendiente o reclamo en curso. |
| D-35 | Exclusividad Pago XOR Autorizada por Estudio; validación en backend. |
| D-36 | Cálculo del importe: % de obra social primero, luego cupón sobre el resto. |
| D-38 | Cobertura parcial: el Paciente paga el saldo y luego se aplica el cupón. |
| D-39 | La solicitud de cobertura exige presupuesto emitido. |

---

## Dependencias con otras features

| Feature | Tipo de dependencia |
|---------|---------------------|
| Feature 1 (`01-presupuestos-obras-sociales`) | Existe estudio con presupuesto, obra social y decisión de autorización. |
| Feature 3 (`03-pago-simulado-registro-financiero`) | `registrar_pago_particular` debe validar bloqueo (D-32) y exclusividad (D-35), y calcular importe con % OS + cupón (D-36). |
| Feature 5 (`05-extension-mercadopago-arca`) | Mercado Pago queda incluido en el bloqueo de pagos (D-32) y en el cálculo de importe (D-36). |
| Feature 6 (`06-pago-tarjeta-simulada`) | Pago con tarjeta simulada queda incluido en bloqueo (D-32) y cálculo (D-36). |
| Feature 7 (`07-solicitud-obra-social-reclamo-desistimiento`) | Provee la tabla `Solicitud` cuyo estado (`pendiente`/`en_reclamo`) dispara el bloqueo (D-32). |

---

## Alcance backend

### Modelos
- No se agregan modelos nuevos. Se reusa `Pago`, `Autorizacion`, `Solicitud` (Feature 7), `RegistroFinanciero`.

### Servicios (`gestion_economica/services.py`)
- `validar_habilitacion_economica(id_estudio) -> None`: consulta si existe `Pago` o `Autorizada` vigente, y si hay `Solicitud` pendiente/en_reclamo. Lanza `ErrorDeDominio` si:
  - ya existe Pago o Autorizada (D-35) al intentar crear el otro;
  - hay solicitud pendiente o reclamo en curso (D-32) al intentar pagar.
- `calcular_importe_con_obra_social_y_cupon(importe_bruto, id_obra_social, cupon_porcentaje) -> dict`: aplica `importe * (1 - %OS/100)` y luego descuento del cupón sobre el resultado. Devuelve `importe_con_os`, `importe_neto_con_cupon`, `porcentaje_cobertura_aplicado`, `porcentaje_descuento_aplicado`.
- `registrar_pago_particular` (modificado en Feature 3): antes de crear el Pago, llama `validar_habilitacion_economica` y calcula importe con D-36 si hay obra social autorizada.
- `registrar_decision_autorizacion` (modificado en Feature 1): antes de registrar Autorizada, valida que no exista Pago para el estudio (D-35).

### Endpoints
- No se crean endpoints nuevos; se modifican los existentes:
  - `POST /pagos` (Feature 3): agregar validaciones D-32 y D-35, y cálculo D-36.
  - `POST /autorizaciones` (Feature 1): agregar validación D-35 (no Autorizada si ya hay Pago).
  - `POST /pagos/mercadopago/preferencia` (Feature 5): agregar validación D-32 y D-36.
  - `POST /pagos` de tarjeta simulada (Feature 6): agregar validación D-32 y D-36.

### Validaciones
- D-32: antes de permitir pago (tarjeta, MP, tarjeta simulada), consultar `Solicitud` por `referencia_externa = id_estudio`; si estado es `pendiente` o `en_reclamo`, bloquear con mensaje claro.
- D-35: al crear `Pago`, validar que no exista `Autorizacion` con `resultado='Autorizada'` para ese estudio; al registrar `Autorizada`, validar que no exista `Pago` para ese estudio.
- D-36: el % de cobertura se toma de `ObraSocial.porcentaje_cobertura` (la obra social de la solicitud, confirmado por P-60), NO de `Solicitud.porcentaje_cobertura`. Si el porcentaje es NULL, no se aplica cobertura de obra social (no se inventa un 0). Luego se aplica el cupón si corresponde.

---

## Alcance frontend

### Pantalla Paciente (`Paciente_Presupuesto.tsx`)
- Mostrar "Habilitación económica completa" cuando exista Pago validado o Autorizada (D-35).
- Si hay solicitud de obra social pendiente o reclamo en curso: deshabilitar botones de pago (tarjeta, Mercado Pago, tarjeta simulada) y mostrar mensaje de bloqueo (D-32).
- Mostrar el cálculo del importe: % de cobertura de obra social aplicado primero, luego cupón (D-36).

### Pantalla Administrativo (`Presupuestos.tsx`)
- Al registrar Autorizada, validar que no exista Pago previo (D-35); mostrar error si lo hay.

### Tipos y servicios
- `src/types/index.ts`: `HabilitacionEconomicaOut`, `ImporteCalculadoOut`.
- `src/services/gestionEconomica.ts`: `validarHabilitacionEconomica(estudioId)`, `calcularImporteOSyCupon(...)`.
- `src/hooks/useGestionEconomica.ts`: wrappers con `useAuth`.

---

## Cambios en el adaptador `integraciones/obras_sociales/`

Ninguno. Las validaciones de D-32/D-35/D-36 se resuelven con consultas locales a `Solicitud`, `Pago` y `Autorizacion`, y el % de cobertura se lee del catálogo ya implementado (`GET /obras-sociales`).

---

## Tests a escribir

Backend (`gestion_economica/tests.py`):
- `test_bloqueo_pago_solicitud_pendiente`: solicitud pendiente → `POST /pagos` → 409/400 con mensaje de bloqueo (D-32).
- `test_bloqueo_pago_reclamo_en_curso`: solicitud `en_reclamo` → pago bloqueado (D-32).
- `test_exclusividad_pago_autorizada`: estudio con Pago → `POST /autorizaciones` Autorizada → 409; estudio con Autorizada → `POST /pagos` → 409 (D-35).
- `test_calculo_importe_os_primero_luego_cupon`: importe 500, OS 80%, cupón 50% → 500*0.2=100, luego 100*0.5=50 (D-36).
- `test_calculo_importe_sin_os_con_cupon`: importe 500, cupón 50% → 250 (D-36).
- `test_calculo_importe_con_os_sin_cupon`: importe 500, OS 80% → 100 (D-36).

Frontend:
- Build/lint/typecheck OK.
- Verificación manual: pago bloqueado con solicitud pendiente; mensaje "Habilitación económica completa" con Autorizada; cálculo de importe correcto.

---

## Checklist de pasos (commits chicos)

1. **Commit 1 — Servicio `validar_habilitacion_economica`:** consulta local a `Pago`, `Autorizacion` y `Solicitud`; lanza errores D-32/D-35.
2. **Commit 2 — Servicio `calcular_importe_con_obra_social_y_cupon`:** implementa D-36 (% OS primero, luego cupón).
3. **Commit 3 — Modificar `registrar_pago_particular` (Feature 3):** integrar validaciones D-32/D-35 y cálculo D-36.
4. **Commit 4 — Modificar `registrar_decision_autorizacion` (Feature 1):** validar D-35 antes de registrar Autorizada.
5. **Commit 5 — Modificar endpoints MP (Feature 5) y tarjeta (Feature 6):** integrar validación D-32 y cálculo D-36.
6. **Commit 6 — Frontend:** tipos, servicios, hooks; mostrar "Habilitación económica completa"; deshabilitar pagos si bloqueo D-32; mostrar cálculo de importe.
7. **Commit 7 — Tests y verificación:** tests backend (7 tests), build/lint/typecheck frontend, recorrido manual.

---

## Cómo se verifica

- Tests backend: `poetry run python manage.py test gestion_economica --settings=config.test_settings`
- Checklist endpoints: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para los endpoints modificados (`/pagos`, `/autorizaciones`, `/pagos/mercadopago/preferencia`, tarjeta).
- Frontend: `npm run build && npm run lint && npm run typecheck` OK.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- No se crean estados nuevos en el Estudio.
- D-32 y D-35 son reglas de negocio que se validan en el servicio antes de cualquier mutación financiera.
- D-36 es un cálculo puro; no persiste el % de cobertura en el Pago (el `RegistroFinanciero` ya registra la fuente `cobertura` vía `Autorizacion` + `obra_social`).
- `P-54` (fecha de referencia del plazo de vencimiento) no afecta a esta feature; pertenece a Feature 9 (bloqueada).
- `P-55` (a definir, pendiente del PO): pago de Mercado Pago que llega después de una Autorizada. Con D-35 no pueden coexistir Pago y Autorizada, y con D-16 no hay devolución. Opciones posibles: (1) rechazar el webhook (409) y no crear Pago; (2) permitir el Pago y anular la Autorizada; (3) bloquear la creación de preferencia MP si ya existe Autorizada. No se elige una opción todavía; se documenta como "a definir" en esta feature.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia.
- [ ] WBS compartido sincronizado o impedimento registrado, sin cambiar responsables/plazos.
