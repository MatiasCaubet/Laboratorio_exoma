# Corrección postmerge de fase 02

Fecha: 2026-11-15. Estado: aprobado; corrección y verificación completas.

Pedido: corregir lo necesario para dejar la fase 2 completa y subirla a development.
Base: cc4ca72; el merge sustituyó los tests validados en f91aa24 por una versión anterior incompatible con Rol (D-22), eliminando pruebas de semillas/CSRF. No cambia dominio ni modelos.

Análisis: evidencia de esta conversación y consulta compatible de analista-requerimientos; recuperar los tests previamente aprobados y conservar pruebas explícitas de cookie CSRF/bloqueo de contraseña inicial con HTTP real. Skill aplicada: django-ninja-api (pruebas de sesión y CSRF).

- [x] Recuperar suite compatible con roles exactos, CSRF y semillas.
- [x] Conservar pruebas explícitas de cookie y bloqueo API.
- [x] Cerrar fase02 en índice/plan y registrar las aprobaciones anteriores y el estado observado del WBS, sin afirmar recarga verificada.
- [x] Tests/check/migraciones y revisiones del delta: backend APROBADO iteración 1 y calidad APROBADO iteración 1.
Entrega Git autorizada: commit y push normales a development, excluyendo .junie/. La coincidencia del SHA remoto se comprueba al finalizar y se informa en la respuesta de entrega.

Verificación: suite SQLite aislada, PostgreSQL desechable para regresiones/concurrencia, check, makemigrations --check --dry-run y diff --check. No base compartida ni llamadas a APIs; .junie/ no forma parte del cambio.

Evidencia postmerge: 34 tests PostgreSQL desechable OK (8 omitidos fase10); 34 SQLite OK (11 omitidos:8fase10+3concurrencia). check sin incidencias, makemigrations --check --dry-run sin cambios, poetry check --lock y git diff --check satisfactorios. PostgreSQL detenido; datos temporales eliminados. No se aplicaron migraciones ni semillas a la base compartida.
