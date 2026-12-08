# Plan — Cupón no válido según el Módulo de cupones (ESC-58, Feature 11)

**Fase:** 08 (gestión económica). La fase la implementan colegas; este cambio lo pidió el usuario el 2026-12-08 («implementá los escenarios de excepción»).

**Objetivo:** cumplir los episodios 2 a 4 de ESC-58: al presentar el Cupón en el Pago particular, El sistema consulta su vigencia al Módulo de cupones e informa el resultado. Hasta ahora se validaba solo con el reflejo local y al Módulo se lo consultaba recién al canjear.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08. ESC-58 no dice cómo sigue el pago después del rechazo ni define reglas de vigencia (P-07).

**Estado:** aprobado (revisor-backend iteración 3, revisor-calidad iteración 2, 2026-12-08). WBS compartido sincronizado el 2026-12-08.

## Diseño
`validar_cupon_para_canje` hace primero las verificaciones locales: existe, pertenece al Paciente, está en estado `paciente` y no venció. Después llama a `validar_para_canje` del cliente `vouchers`, que ya existía y no se usaba:
- si el Módulo lo informa no válido, devuelve `ErrorDeDominio` (400) con el motivo del Módulo;
- si el Módulo no responde, devuelve el error de integración (503) y no da el cupón por válido solo con los datos locales.

La usan:
- `POST /api/gestion-economica/cupones/{codigo}/validar`;
- `crear_preferencia_mp`, que la llama cuando el Paciente paga con cupón en Mercado Pago.

## Cómo se verifica
- `gestion_economica/tests_cupon_modulo.py`: el cupón es válido según el Módulo, el Módulo lo informa no válido y el Módulo está caído.
- `tests_mercadopago.test_crear_preferencia_con_cupon_descuento_real` carga el cupón en el stub.

## Checklist
- [x] Implementación y tests.
- [x] `revisor-backend` APROBADO (iteración 3; la 1 fue NO APROBADO por una carrera entre «Datos recibidos» y «Muestra inutilizable», corregida).
- [x] `revisor-calidad` APROBADO (iteración 2; la 1 pidió distinguir la causa del remuestreo para el Paciente y usar la etiqueta N-01 en Envíos).
