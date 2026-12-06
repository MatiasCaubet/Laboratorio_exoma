# Plan — Feature cupones y SNOMED contra las APIs reales

**Fase:** 08 (cupones) y 07 (catálogo del Gerente); integraciones de la fase 03.

**Objetivo:** pedido del usuario del 2026-11-25.
- Cargar en el `.env` las credenciales del Módulo de cupones del grupo (`INTEGRACION_VOUCHERS_*`, modo `http`) y que el flujo de cupones funcione completo contra la API real, no simulado.
- Revisar si la clave de SNOMED está en el repositorio e integrar la API al sistema.

**Análisis:**
- Cupones: contrato en `explicaciones-APIs/explicaciones-individual/CUPONES-API.md` (v2). Reglas de dominio D-19 (Gerente crea, asigna a Médico, el Médico asigna una unidad al Paciente; asignar no es aplicar al Pago) y P-07.
- SNOMED: la clave del `.env` es la del grupo en `sistema/API - SNOMED/API_SNOMED/data/claves_api.env` (gitignoreado) y la API ya respondía. Faltaba que el catálogo del Gerente pudiera cargar Síntomas: solo aceptaba SCTID ya presentes en la tabla local, que nada creaba. Consulta a `analista-requerimientos` del 2026-11-25: el LEL (Síntoma: «se selecciona utilizando terminología provista por SNOMED») y la decisión del usuario del 2026-11-22 (P-33, fase 07 §3.4) lo respaldan; nada lo impide; no afecta D-09.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `react-feature-ui`.

**Estado:** aprobado el 2026-11-25: `revisor-backend` (iteración 3) y `revisor-calidad` (iteración 3). Probado contra las APIs reales.

## Checklist de pasos
- [x] `.env`: `INTEGRACION_VOUCHERS_MODO=http`, URL y clave (script sin mostrar valores; `.env` en `.gitignore`).
- [x] Cliente de cupones:
  - errores de negocio con el mensaje de la API (400, 403, 404, 409);
  - forma real de `GET /cupones` (`codigo`, `porcentaje_descuento`, IDs, vencimiento por día);
  - listado de los asignados a pacientes, con paginación.
- [x] Servicio de cupones:
  - sincronización sin repaginar ni pisar al gerente;
  - el cupón del Paciente se lee desde la API;
  - el canje es lo último del pago y el monto por cuota es sobre el neto;
  - respuestas con `codigo` (antes daban 500 al asignar);
  - médico y paciente validados antes de escribir en la API.
- [x] SNOMED en el catálogo:
  - el Gerente usa el buscador;
  - `configurar_sintomas_patologia` registra en `Sintoma` los SCTID nuevos solo si SNOMED los confirma;
  - la pantalla Catálogo busca en SNOMED en lugar de pedir el código a mano; un cardinal nuevo reemplaza al anterior (ESC-08/09) y el cardinal no se puede quitar sin reemplazo.
- [x] Tests:
  - cliente de cupones (409, 400/403/404, forma real del listado);
  - servicio (no repagina, cupón del paciente desde la API, canje rechazado revierte el pago, cuotas sobre el neto);
  - SNOMED del Gerente (busca, registra confirmado, rechaza no confirmado).
- [x] Recorrido real por el backend local:
  - cupones: generar, asignar al médico, asignar al paciente 9001, pagar con 15 % de descuento (500 → 425 en 3 cuotas) y rechazo del segundo uso; un 409 de la API llega con su mensaje;
  - SNOMED: el Gerente busca «hepatomegalia» y la carga como cardinal de Gaucher; un SCTID inventado se rechaza.
- [x] DECISIONES v1.11 (P-33) y `app/AGENTS.md` v1.7 (CT).
- [x] `revisor-backend` en APROBADO (iteración 2).
- [x] `revisor-calidad` en APROBADO (iteración 3).
- [x] WBS sincronizado (t-3-11-5, t-3-6-2, t-3-6-4 y t-3-5-4).

## Archivos que toca
- `sistema/app/integraciones/vouchers/`: cliente_http.py, protocolo.py, stub.py; `integraciones/tests.py`
- `sistema/app/gestion_economica/services.py` y tests.py
- `sistema/app/estudios/`: services.py, schemas.py, controller.py y tests.py
- `sistema/frontend/src/pages/gerente/Catalogo.tsx`, `src/services/estudios.ts`
- `sistema/DECISIONES.md`, `sistema/app/AGENTS.md`

## Notas
- El recorrido real creó cupones de prueba en el módulo compartido del grupo (gerente 5, médico 1, paciente 9001 de la base local). Uno quedó usado y otro asignado al médico 1.
- Correcciones de la revisión técnica (iteración 1):
  - el lote con médico valida al Médico tratante antes de escribir en la API;
  - `config/api.py` ya no devuelve `detalle_proveedor` al cliente (venía del commit `725da44`): queda en el log y la suite vuelve a estar en verde;
  - paginación acotada a `limit` 1–100 y página ≥ 1;
  - la confirmación SNOMED usa el máximo de resultados;
  - ARCA factura el importe cobrado (neto del cupón) y no el bruto;
  - integraciones.md y la nota de la fase 03 en app/AGENTS.md reflejan que el Gerente usa el proxy SNOMED;
  - Catálogo muestra «Simulado» si SNOMED está en modo stub.
- Pendientes señalados por la revisión (no bloqueantes):
  - `POST /cupones/{codigo}/canjear` (canje sin Pago) y `POST /pagos/{id}/aplicar-cupon` (descuento sobre un Pago ya registrado) son endpoints previos de la fase 08 que la SPA no usa; contra la API real queman el único cupón del Paciente. Hay que decidir si se deshabilitan (responsable de la fase 08);
  - si `asignar_a_medico` falla a mitad de un lote con médico, la API conserva los cupones ya generados; el listado del gerente los vuelve a sincronizar;
  - con SNOMED en modo stub, los SCTID simulados que se guardan en `Sintoma` no llevan marca de simulado (la pantalla sí avisa);
  - CONTEXTO_DOMINIO.md no refleja P-33 (tampoco D-26 a D-28).
  - `aplicar_cupon_a_pago` (cupón sobre un pago ya registrado, sin uso en la SPA): el comprobante ARCA ya emitido no se recalcula con el descuento;
  - `CUPONES-API.md` tiene en texto plano las claves de los diez grupos; el usuario indicó que circulan libremente;
  - stub y cliente HTTP difieren en el código de un segundo canje (400 frente a 409);
  - el cupón del Paciente se sincroniza solo en estado «paciente»;
  - las bases locales de cada integrante comparten el módulo de cupones con IDs que pueden chocar.
- `services_facturacion.py` lee `ARCA_CERT`/`ARCA_KEY` del entorno (como el `.env.example`); `config/settings.py` define además `ARCA_CERT_PATH`/`ARCA_KEY_PATH`, que no se usan.

## Iteración 2026-11-25: «Ver detalle» de cupones
- El botón «Ver detalle» del Gerente y del Médico no tenía acción. Ahora abre `components/cupones/DetalleCupon.tsx`.
- El listado (`CuponOut`) agrega `medico_nombre`, `paciente_nombre` (solo para el Médico dueño del cupón) e `id_estudio_uso` (estudio del Pago donde se aplicó el cupón).
- Se corrigieron la marca «Vencido», que se mostraba como texto literal, y la columna «Médico asignado», que salía vacía. Se quitó el modal «Crear cupones», que nunca se abría.
- Revisión: revisor-backend APROBADO y revisor-calidad APROBADO (iteración 1); se aplicaron sus observaciones no bloqueantes.

## Iteración 2026-11-25: alcance del padrón de Pacientes
- Pedido del usuario: corregir `GET /api/pacientes`, que devolvía todos los Pacientes con DNI a cualquier usuario autenticado.
- Consulta a `analista-requerimientos`: ninguna fuente da a otros roles acceso al padrón. El filtro del Médico es criterio técnico provisorio, porque el alcance de D-15 sigue abierto y el Paciente sin Estudio no queda vinculado a ningún médico (Modelo conceptual v1.1 C11).
- `pacientes/services.py::pacientes_visibles`: el Administrativo ve todos; el Médico tratante, los Pacientes de sus Estudios; el resto de los roles recibe 403. El detalle de un Paciente ajeno da 404. `asignar_cupon_a_paciente` usa el mismo alcance.
- Además se corrigió el detalle `GET /api/pacientes/{id}`, que daba 500 porque el schema pedía `id_persona_id`, un campo que `Paciente` no tiene.
- Tests: `pacientes/tests.py` (antes solo había un placeholder) y la base de `CuponesServicesTests` con Estudios del Médico.
- Pendiente para el equipo (P-43 en DECISIONES v1.11): cómo ve el Médico al Paciente que todavía no tiene Estudio suyo, ya sea para asignarle un cupón (ESC-32) o para elegir un Paciente existente al dar de alta un Estudio (Análisis §2.2).
- Actualización D-30 (2026-12-02): `Paciente.id_medico_alta` cubre inicialmente la primera precarga clínica. **Actualización D-32 (2026-12-05):** el alcance del padrón y de Cupones se amplió a `id_medico_alta=actor` o Estudios solicitados, incluidos propios sin Estudio. No abre Pacientes ajenos ni resuelve P-43 en general.
