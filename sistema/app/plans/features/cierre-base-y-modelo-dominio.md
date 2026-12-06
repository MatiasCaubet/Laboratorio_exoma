# Cierre de base técnica y modelo de dominio

**Fases:** 01 y 02. **Estado:** alcance implementado aprobado; fase 02 en curso. **Fecha:** 2026-11-14.

**Análisis:** consulta a `analista-requerimientos` en esta conversación: D-21/D-22, D-12/D-13, D-16/D-18, N-01, CT-02/04/05/07 y ajustes 1–28 de modelo_datos. Plan aprobado por `revisor-calidad` (iteración 1, planificación). No equivale a aprobación del código.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`.

**Acuerdos del usuario:** completar fase 01, avanzar fase 02 solamente en lo definido; no resolver P-xx por suposición; importar especialidades y provincias desde archivo. Incorporar GenLab al flujo técnico, subordinado al dominio.

## Implementación
- [x] Base: dependencias del lock, sesión/CSRF, contraseña inicial, roles, cookies y paquete de integraciones.
- [x] Auditable, roles, enums por entidad, restricciones y servicios internos transaccionales.
- [x] Migraciones incrementales, semillas idempotentes y catálogo JSON opcional.
- [x] Matriz de modelos y conciliación GenLab; actualizar instrucciones y planes.
- [x] Tests SQLite y PostgreSQL desechable, nunca base compartida.
- [x] Revisor-backend APROBADO (iteración 2); después revisor-calidad APROBADO (iteración 1, implementación).
- [x] Seguimiento documental actualizado; WBS compartido registrado como sincronización pendiente por falta de acceso.

## Límites
Historial solo de Estudio; P-13/P-14/P-03/P-10/P-18/P-24 bloquean sus operaciones. Turnos: validar reglas independientes sin habilitar reservas completas mientras falten feriados/último bloque. No nuevos endpoints de negocio, clientes remotos ni historia de muestras/lotes. Pompe urgente no se pierde: despacho pertenece a su fase. Conservar tablas, claves y ubicación de modelos como CT; la distribución de Estructura es propuesta. Auditoría en entidades principales, incl. Aviso; no en enlaces ni historial inmutable.

## Verificación
`poetry check --lock`, `manage.py check`, `makemigrations --check --dry-run`, suite Django en configuración aislada. HTTP real para sesión/CSRF; integridad, rollback, semillas repetidas, actualización de esquema y concurrencia PostgreSQL. No declarar fase 02 completa con criterios pendientes.

## Evidencia de ejecución 2026-11-15
- poetry install --no-root y poetry check --lock: OK.
- manage.py check --settings=config.test_settings: sin incidencias.
- manage.py makemigrations --check --dry-run --settings=config.test_settings: sin cambios.
- manage.py test --settings=config.test_postgres_settings: 28 tests, OK, 8 omitidos (fase10 pendiente).
- manage.py test --settings=config.test_settings: 28 tests, OK, 10 omitidos (8 fase10 y 2 concurrencia PostgreSQL).
- Incluye upgrade desde0001 conservando datos y diagnóstico ante datos incompatibles; pruebas de capacidad/exclusividad concurrentes.
- PostgreSQL desechable: initdb con usuario exoma_test, loopback puerto55441; detenido después de verificar. Sin migración/semillas en la base compartida.
- Revisor-backend APROBADO, iteración2; corrigió observaciones de etiquetas, diagnóstico, upgrade y recursos inexistentes.
- WBS compartido: sincronización pendiente, no se modificó copia estática ni responsables.

Compuerta final: revisor-calidad APROBADO, iteración 1 de implementación, 2026-11-15. La aprobación cubre esta entrega, no la fase 02 integral ni logística funcional.
