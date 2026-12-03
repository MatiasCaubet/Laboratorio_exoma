# Plan — Vencimiento de la habilitación económica (Feature 9) — BLOQUEADO por P-54

**Fase:** 08

**Estado:** BLOQUEADO

**Motivo del bloqueo:** P-54 (fecha de referencia del plazo de vencimiento) está abierto. El PO prefiere la opción más simple y todavía no ha elegido entre las dos opciones documentadas a continuación. Hasta que P-54 se resuelva, esta feature no puede planificarse ni implementarse.

**Objetivo:** Implementar el vencimiento de la habilitación económica: un límite de hasta 2 días antes de la fecha de referencia, inclusive, hasta 23:59:59 en `America/Argentina/Buenos_Aires`, evaluado al consultar (sin cron), sin estado nuevo del Estudio ("vencido" se calcula al leer y bloquea pagos y reservas). Con Pago validado o Autorizada no aplica. Si el estudio se pierde por vencimiento, no hay devolución (D-16, P-10).

**Análisis:** Decisión del PO (criterio: opción más lógica) registrada en `DECISIONES.md`:
- **D-37:** vencimiento de la habilitación económica (2 días antes de fecha de referencia, 23:59:59 America/Argentina/Buenos_Aires; sin cron; sin estado nuevo de Estudio; Pago o Autorizada vigentes eximen; sin devolución por vencimiento).
- **P-54 (abierto):** fecha de referencia del plazo. Hoy el Estudio no tiene fecha hasta reservar turno, y D-28 exige habilitación para reservar. Opciones abiertas:
  1. Reserva condicionada al pago, midiendo contra la fecha del turno.
  2. Medir contra otra fecha aún por definir (ej. fecha de emisión del presupuesto o de alta del estudio).
  El PO prefiere lo más simple y todavía no eligió.

Consulta a `analista-requerimientos` pendiente: se requiere definir la fecha de referencia antes de poder implementar.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `pytest-ninja`

---

## Decisiones que implementa

| ID | Qué implementa |
|----|----------------|
| D-37 | Vencimiento de la habilitación económica (2 días antes de fecha de referencia, 23:59:59 America/Argentina/Buenos_Aires; sin cron; sin estado nuevo de Estudio; Pago o Autorizada eximen; sin devolución). |

---

## Dependencias con otras features

| Feature | Tipo de dependencia |
|---------|---------------------|
| Feature 1 (`01-presupuestos-obras-sociales`) | Existe estudio con presupuesto y posible Autorizada. |
| Feature 3 (`03-pago-simulado-registro-financiero`) | El pago debe evaluar vencimiento antes de habilitar. |
| Feature 5 (`05-extension-mercadopago-arca`) | Mercado Pago bloqueado si vencido (sin Pago/Autorizada vigente). |
| Feature 6 (`06-pago-tarjeta-simulada`) | Pago tarjeta bloqueado si vencido (sin Pago/Autorizada vigente). |
| Feature 8 (`08-validaciones-habilitacion-economica`) | Las validaciones transversales (D-32/D-35/D-36) deben integrarse con el cálculo de vencimiento (D-37). |

---

## Opciones de fecha de referencia (P-54 abierto — no se elige aún)

| Opción | Descripción | Impacto |
|--------|-------------|---------|
| **(1) Fecha del turno** | La reserva del turno queda condicionada al pago/autorización; el vencimiento se mide contra la fecha del turno reservado. | Acopla vencimiento a fecha de turno: requiere tener un turno antes de poder pagar/autorizar. Crea dependencia circular con D-28 (habilitación para reservar turno). Complejo de implementar porque el turno no existe al momento de evaluar el vencimiento inicial. |
| **(2) Otra fecha** | Medir contra una fecha alternativa (ej. fecha de emisión del presupuesto o de alta del estudio). | Necesita definir y persistir esa fecha en el Estudio o en el Presupuesto. Más simple y desacoplado del turno, pero requiere elegir la fecha de referencia y agregarla al modelo (sin estados nuevos, solo un campo de fecha). |

P-54 queda abierto hasta que el PO elija. No se implementa nada de D-37 hasta entonces.

---

## Alcance backend (pendiente de P-54)

### Modelos
- Ninguno por ahora (pendiente de definir fecha de referencia; si se elige opción 2, agregar campo de fecha al Estudio o al Presupuesto, sin estados nuevos).

### Servicios
- `calcular_vencimiento_habilitacion(id_estudio) -> bool`: devuelve True si el estudio está vencido (sin Pago ni Autorizada vigente, y fecha de referencia - 2 días < ahora en America/Argentina/Buenos_Aires). Evaluado al consultar, sin cron.

### Endpoints
- No se crean endpoints; se agregan validaciones en los existentes de pago y reserva de turno (Fase 9).

### Validaciones
- Bloquear pagos y reservas de turno si el estudio está vencido (D-37).
- Pago validado o Autorizada vigente eximen del vencimiento.

---

## Alcance frontend (pendiente de P-54)

- Mostrar estado "vencido" calculado al leer (sin campo de estado en backend).
- Bloquear botones de pago y reserva si vencido.
- Mostrar mensaje de que no hay devolución si el estudio se pierde por vencimiento (D-16, P-10).

---

## Cambios en el adaptador `integraciones/obras_sociales/`

Ninguno.

---

## Tests a escribir (pendiente de P-54)

- `test_vencimiento_dos_dias_antes_fecha_referencia`: estudio sin pago/autorizada y fecha de referencia dentro de 2 días → vencido (bloquea pagos).
- `test_vencimiento_no_aplica_con_pago`: estudio con Pago vigente → no vencido.
- `test_vencimiento_no_aplica_con_autorizada`: estudio con Autorizada vigente → no vencido.
- `test_sin_devolucion_por_vencimiento`: estudio perdido por vencimiento → sin devolución de pago (si existiera).

---

## Checklist de pasos (pendiente de P-54)

1. **Paso 0 (bloqueado):** Cerrar P-54 (elegir opción de fecha de referencia).
2. **Commit 1 (pendiente):** Servicio `calcular_vencimiento_habilitacion` y validaciones en endpoints de pago.
3. **Commit 2 (pendiente):** Frontend: mostrar vencido, bloquear pagos/reservas.
4. **Commit 3 (pendiente):** Tests y verificación.

---

## Cómo se verifica (pendiente de P-54)

- Tests backend: `poetry run python manage.py test gestion_economica --settings=config.test_settings`
- Frontend: `npm run build && npm run lint && npm run typecheck` OK.
- Revisión: `revisor-backend` y `revisor-calidad` (una vez desbloqueado).
- Criterios: `sistema/app/docs/guias/revision.md`.

---

## Notas

- No se crean estados nuevos en el Estudio ("vencido" se calcula al leer).
- Pago validado o Autorizada eximen del vencimiento (D-37).
- Sin devolución si el estudio se pierde por vencimiento (D-16, P-10).
- Esta feature queda en estado **BLOQUEADO** hasta cerrar P-54.

---

## Cierre de seguimiento

- [ ] Documentación e índice global actualizados con evidencia (una vez desbloqueado).
- [ ] WBS compartido sincronizado o impedimento registrado (P-54 abierto es el impedimento), sin cambiar responsables/plazos.
