# Plan — Fase 03 Integraciones (WBS t-3-11)

**Objetivo:** dejar en `integraciones/` un adaptador por cada sistema externo, con protocolo, cliente HTTP y stub intercambiables por `INTEGRACION_<API>_MODO=stub|http`; SNOMED en HTTP real (D-09); el proxy `GET /api/sintomas/` para el Médico tratante; y los simuladores internos de Ministerio, Facility de secuenciación, Bot de mensajería y pago particular. La fase **no** implementa flujos de negocio de los módulos (alta de paciente, presupuesto, logística, etc.): esos servicios usarán estos adaptadores en sus fases.

Criterios de terminado:
- Cada integración se obtiene con `integraciones.obtener_cliente("<api>")` y su modo sale del entorno; un modo http sin configuración falla como «no configurada» y nunca cae en stub en silencio (GenLab §16.1.7).
- Todo lo que devuelve un stub o simulador lleva `simulado=True`, y la marca llega al frontend en el proxy de síntomas.
- Los adaptadores exponen solo las operaciones autorizadas por el análisis (tabla de abajo).
- Los clientes HTTP están probados contra el contrato con `httpx.MockTransport`; ningún test llama a servicios reales.
- `revisor-backend` y `revisor-calidad` en APROBADO.

**Análisis:** consulta a `analista-requerimientos` del 2026-11-17 (fuentes: DECISIONES v1.5, LEL v3.2, Escenarios v1.1, Análisis v1.1 §5, guías del backend y GenLab §§4–15). Resumen aplicado:

| API | Operaciones expuestas | No se exponen | Referencias |
|---|---|---|---|
| SNOMED | `buscar_sintomas` (`sctid` como texto, `publicacion`) | Sugerir patologías; interpretar negaciones | D-09, S13, ESC-03 ep. 3 |
| CDSS | `sugerir_patologias`, `obtener_configuracion` | Cambio de estrategia (P-28); evaluar V01 (D-23) | D-10, D-23, S22, P-19 |
| Apigen | `genes_por_patologia`, `genes_hallazgos_secundarios`, `buscar_genes`, `variantes_por_gen` | `confirma_diagnostico`, `resultado_diagnostico`, `hallazgos_secundarios` (P-31, O38); `alta_patologia` (ESC-08) | S12 I1/I2/I5, D-01, D-12, P-22 |
| Familiograma | `obtener_parentescos`, `generar_familiograma` | Decidir cuándo se regenera (P-20) | S14, O22, O46, D-11, CT-01, P-34 |
| Vouchers | `crear_cupon`, `validar_cupon`, `marcar_utilizado` (solo stub; sin contrato) | Asignación y disponibilidad (son del core, D-19) | S15, O29, D-19, P-07 |
| Obras sociales | `listar_obras_sociales` (catálogo; % solo como dato informado) | Solicitudes (P-32), URLs de simulación (D-25), demandas (D-20, P-25), aplicar el % (P-06) | S21, D-25, ESC-14 |
| Avisos | `enviar_aviso` (solo correo, idempotente), `consultar_aviso` | WhatsApp/Telegram (P-30); qué eventos avisan (P-12) | O41 |
| Chatbot | `consultar` | Datos personales; derivación a una persona (zona 29) | S20, ESC-34 |
| Recorridos | `optimizar` (conserva origen y destino) | Fijar la Orden del día (P-26); direcciones (P-27) | O34, P-11 (deseable) |
| FedEx | `programar_retiro`, `consultar_estado` | Entregar URL del Sample set (sustituido por D-24) | S17, V14, D-24 |

Simuladores: Ministerio (CSV → PDF, sin rechazos: zona 17), Facility (datos crudos ACTG por Estudio, sin señal de inicio: P-03), Bot (aviso de extracción, sin mililitros: P-02/P-16) y pago particular (una operación, ESC-12).

Proxy de síntomas: solo **Médico tratante** (S13 I1, ESC-03 ep. 3). El Gerente médico no figura como consumidor de SNOMED (ESC-08/09); se registró el vacío como P-33.

**Skills aplicadas:** `.claude/skills/django-ninja-api/` (§§2, 5, 6, 7, 11 y 12) para el proxy, y `docs/guias/integraciones.md` para el patrón.

**Estado:** aprobado (revisor-backend APROBADO en iteración 2; revisor-calidad APROBADO en iteración 1; 2026-11-17).

## Checklist de pasos
- [x] Consulta a `analista-requerimientos` (2026-11-17).
- [x] Infraestructura común `integraciones/base.py`: configuración por entorno, timeout, reintento limitado solo en lecturas, traducción de errores (GenLab §5.2/§5.3).
- [x] Errores `IntegracionNoDisponible` (503) e `IntegracionRechazada` (502) en `config/errores.py`, con handler en `config/api.py`; el detalle del proveedor no se devuelve al cliente.
- [x] Fábrica `integraciones.obtener_cliente()` con registro de las 14 integraciones (10 módulos + 4 simuladores).
- [x] Adaptadores `snomed`, `cdss`, `apigen`, `familiograma`, `vouchers`, `obras_sociales`, `avisos`, `chatbot`, `recorridos` y `fedex` (protocolo, cliente HTTP y stub).
- [x] Simuladores internos en `integraciones/simuladores.py`.
- [x] Proxy `GET /api/sintomas/?q=&limite=` (router en `estudios/controller.py`, servicio `estudios.services.buscar_sintomas`).
- [x] Tests: `integraciones/tests.py` y `estudios/tests.py::ProxySintomasApiTests`.
- [x] `.env.example`, `docs/guias/integraciones.md`, `app/AGENTS.md` y `DECISIONES.md` (P-33, P-34).
- [ ] Smoke test real de SNOMED: bloqueado, el `.env` local no tiene `INTEGRACION_SNOMED_KEY` ni `SNOMED_API_KEY`.
- [x] `revisor-backend` APROBADO (iteración 2; la 1 marcó mensajes de error con detalle de configuración, PDF no tolerante a caracteres fuera de latin-1 y tests dependientes del `.env`).
- [x] `revisor-calidad` APROBADO (iteración 1).

## Archivos que toca
- `sistema/app/integraciones/` (`__init__.py`, `base.py`, `simuladores.py`, `tests.py` y un paquete por API).
- `sistema/app/config/errores.py`, `sistema/app/config/api.py`.
- `sistema/app/estudios/controller.py`, `schemas.py`, `services.py`, `tests.py`.
- `sistema/app/.env.example`.
- `sistema/app/docs/guias/integraciones.md`, `sistema/app/AGENTS.md`, `sistema/DECISIONES.md`.

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` (89 tests, OK, 11 omitidos que requieren PostgreSQL).
- `poetry run python manage.py check` y `makemigrations --check --dry-run`: sin cambios de modelos.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y luego `revisor-calidad`.
- Criterios: `sistema/app/docs/guias/revision.md`.

## Checklist del endpoint `GET /api/sintomas/` (skill `recursos/checklist_endpoint.md`)
- Contrato: operación del Médico tratante (S13 I1); `Query` con `min_length=3` y `1 ≤ limite ≤ 50`; salida sin datos de pacientes; `sctid` texto; `simulado` visible.
- Capas: el controller llama a un servicio; el servicio recibe `actor`; la API externa solo por `integraciones/`.
- Acceso: `auth=django_auth`; `requiere_rol(MEDICO_TRATANTE)` en el servicio; no hay pertenencia que filtrar (no devuelve datos del core).
- Estados: no aplica (solo lectura, no persiste).
- Errores: 401 sin sesión, 403 por rol, 422 por entrada, 503 si SNOMED no responde o no está configurado, 502 si SNOMED rechaza el pedido; mensajes genéricos.
- Tests: feliz, 401, 403, 422 (q corta y límite), 503 sin filtrar el detalle del proveedor. No hay 404 ni 409: el recurso no pertenece a nadie y no hay regla de negocio que violar.

## Notas
- Los paquetes de simuladores se agrupan en un solo módulo (`simuladores.py`) con protocolo e implementación por sistema; no tienen modo http.
- Los stubs con estado (Vouchers y Avisos) lo guardan en memoria del proceso: sirven para desarrollo y tests, no persisten (CT). El stub de FedEx es deliberadamente **stateless**: su identificador codifica la fecha programada para que `consultar_retiros_fedex` funcione también en otro proceso.
- Códigos de Apigen: POMPE y ASMD están documentados; FABRY, GAUCHER y MPS1 se verifican con `listar_patologias` antes de pasar a http (GenLab P05).
- Divergencias GenLab ↔ nivel 0 registradas en `docs/guias/integraciones.md` §5; prevalece el nivel 0.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia.
- [x] WBS compartido sincronizado (t-3-11) el 2026-11-17, sin cambiar responsables ni plazos.
- [ ] Para el equipo: ratificar el CT de FedEx (estado consultado por base + id en lugar de la URL guardada, D-24) y resolver P-33/P-34.

## Conexión a las APIs reales (2026-11-19)
Por instrucción del usuario del 2026-11-19, este fix de la capa de integración se incorpora a la **etapa 04**. Detalle: `plans/features/integraciones/plan-fix-capa-integracion-apis-reales.md`.
