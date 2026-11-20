# Plan — Feature Fix de la capa de integración: conexión a las APIs reales

**Fase:** 04 (instrucción del usuario del 2026-11-19: se incorpora a la etapa 04). WBS: t-3-1-8.

**Tipo de cambio:** **fix de la capa de integración**. No es funcionalidad nueva ni cambia reglas de dominio. Corrige cómo está configurada la capa `integraciones/` de la fase 03: hasta ahora, todas las integraciones salvo SNOMED corrían en modo `stub`, y por eso el sistema dependía de respuestas simuladas aunque los clientes HTTP ya estaban implementados.

**Objetivo:** que el backend use los servicios reales de la cátedra donde hay credenciales disponibles, sin cambiar los adaptadores ni las operaciones expuestas. Instrucción del usuario del 2026-11-19: «quisiera empezar a dejar de depender de mockups».

**Análisis:** no se consultó a `analista-requerimientos` porque no hay funcionalidad nueva; `revisor-backend` y `revisor-calidad` lo consideraron aceptable. Las restricciones de dominio no cambian: SNOMED solo sugiere Síntomas (D-09), el CDSS queda subordinado a V01 (D-23), FedEx se usa según D-24 y Obras sociales sigue limitada al catálogo (D-25). P-19, P-28, P-31, P-32, P-33 y P-34 siguen abiertos.

**Skills aplicadas:** ninguna (sin endpoints, schemas ni servicios nuevos).

**Estado:** aprobado (revisor-backend y revisor-calidad APROBADO en la iteración 1, 2026-11-19).

## Qué se corrigió

| Problema | Corrección |
|---|---|
| Las integraciones con credenciales disponibles corrían en `stub` | `.env` local con modo `http` para SNOMED, CDSS, Apigen, Familiograma, Obras sociales y FedEx |
| No había `.env` en `sistema/app/` y la regla impedía al agente escribirlo | Instrucción del usuario del 2026-11-19 registrada en `app/AGENTS.md` v1.4: un script copia las credenciales sin mostrarlas |
| El grupo de integración no estaba definido (GenLab P18) | El usuario fijó el **Grupo 4** el 2026-11-19 |
| Con el `.env` en `http`, la suite de tests llamaría a la red | `config/test_settings.py` fuerza `stub` en las 10 APIs |
| El CDSS (Render) tarda en despertar y daba 503 con el timeout de 10 s | `INTEGRACION_CDSS_TIMEOUT=60` (CT) |

Siguen en `stub`, con su motivo en `docs/guias/integraciones.md` §6: Chatbot (el token disponible es del G10), Avisos por email (credencial pendiente), Recorridos (autenticación no documentada) y Vouchers (sin contrato).

## Checklist de pasos
- [x] Regla del `.env` actualizada en `app/AGENTS.md` v1.4, con copia de la v1.3 en `historial/`.
- [x] `.env` local creado desde `.env.example` y credenciales del Grupo 4 cargadas por script, sin imprimir valores.
- [x] Tests aislados de la red en `config/test_settings.py`.
- [x] Pruebas de humo de solo lectura contra cada API real.
- [x] Prueba de punta a punta en el backend de demo (SQLite local).
- [x] Verificación de que ninguna credencial quedó en archivos versionados.
- [x] `docs/guias/integraciones.md` v1.2 (§6) actualizado.

## Archivos que toca
- `sistema/app/config/test_settings.py`
- `sistema/app/.env.example`
- `sistema/app/AGENTS.md` (v1.4) y `sistema/historial/app_AGENTS_v1.3_2026-11-11.md`
- `sistema/app/docs/guias/integraciones.md` (v1.2)
- `sistema/app/.env` (local, ignorado por git; no se versiona)

## Cómo se verifica
- Tests: `poetry run python manage.py test --settings=config.test_settings` → 169 tests OK (3 omitidos que requieren PostgreSQL), sin acceso a la red.
- Pruebas de humo de solo lectura: SNOMED, CDSS (después del arranque en frío), Apigen (cuatro operaciones), Familiograma (parentescos), Obras sociales (listado) y FedEx (`GET /retiros` con Basic Auth) OK.
- Punta a punta: `GET /api/sintomas/` y `GET /api/resultados/estudios/{id}/genes/GAA/variantes` responden con `simulado=False`.
- Revisión: revisor-backend APROBADO y revisor-calidad APROBADO (iteración 1).

## Notas
- `programar_retiro` (FedEx) y `generar_familiograma` no se probaron porque crean efectos reales en servicios de terceros. Con el `.env` en `http`, programar un retiro desde el backend de demo crea uno real para el Grupo 4.
- `INTEGRACION_APIGEN_GRUPO_ID` queda vacío: solo se consultan las patologías base.
- Pendientes: pedir el token del Chatbot del Grupo 4, la credencial de Email y el esquema de autenticación de Recorridos, y que se publique el contrato de Vouchers.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (fase 04, plan global, guía de integraciones).
- [x] WBS compartido sincronizado: t-3-1-8, sin cambiar responsables ni plazos de otras tareas.
