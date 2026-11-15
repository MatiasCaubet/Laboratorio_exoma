# Checklist de endpoints — cierre fase 01

Aplicación de `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md`, 2026-11-15.

| Endpoint | Contrato/capas | Acceso | Estados/concurrencia | Errores/pruebas |
|---|---|---|---|---|
| POST usuarios/login | Schema explícito, sesión CT fase01 | Público con CSRF explícito | N/A | 200/401/403; HTTP real |
| POST usuarios/logout | Cierre de sesión, sin payload clínico | django_auth + CSRF | N/A | 200/401/403; HTTP real |
| GET usuarios/me | Solo cuenta actual | django_auth, pertenencia por sesión | N/A | 200/401; HTTP real |
| POST usuarios/cambiar-contrasena | ESC-05, servicio sin request | django_auth + CSRF, contraseña actual | atomic + bloqueo usuario | 200/403/422; contraseña débil, incorrecta, sesión conservada |
| GET usuarios/csrf-token | Infraestructura de sesión CT | Público, sin datos personales | N/A | Cookie verificada por login |

- [x] Rutas existentes, schemas explícitos, sin fechas como texto ni mínimos dependientes de P-xx.
- [x] Salidas sin contraseña ni información clínica. Sin consultas externas.
- [x] Roles por constantes en servicios de negocio; endpoints de cuenta operan solo sobre sesión actual, sin rol adicional.
- [x] Ningún endpoint modifica estados de estudio ni activa una operación pendiente.
- [x] Tests HTTP con CSRF habilitado y bloqueo ESC-05; errores sin datos clínicos.
- [x] Nuevas primitivas de dominio son internas; no se exponen como HTTP.
- [x] Routers restantes requieren sesión. Logística conserva operaciones provisionales: no se certifica su implementación funcional ni permisos de operación hasta fase10.

404 ajeno y 409 de negocio: N/A en estas operaciones de sesión; no reciben identificadores de otros recursos. Otros endpoints funcionales no se desarrollaron en este alcance.
