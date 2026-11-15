Fase 1 — Base técnica (WBS t-3-1-2, t-3-1-3, t-3-1-6)

- Crear las apps de Estructura_Repositorio_Exoma.md: pacientes, estudios, gestion_economica, extracciones, logistica, resultados y notificaciones, más el paquete integraciones/ sin app. Seguir la estructura interna models/schemas/services/controller/tests.
- Crear config/api.py con la NinjaAPI y el registro de routers; config/urls.py lo importa.
- Ajustar settings: AUTH_USER_MODEL = "usuarios.Usuario", que se define antes de la primera migración. Además es-ar, America/Argentina/Buenos_Aires, las apps y las variables de integraciones en .env.example.
- Autenticación con sesión de Django + CSRF, usando django_auth de Ninja. Endpoints login, logout, me y cambiar-contraseña (ESC-05). Un helper requiere_rol(...) en usuarios/services.py; los servicios reciben el actor, no el request.
- Agregar httpx en pyproject.toml para los clientes.
- Conexión React+Vite en desarrollo: usar proxy de Vite hacia Django en http://localhost:8000 para mantener cookies de sesión y CSRF sin CORS. Frontend consume rutas relativas /api/...; Django responde con sesión y cookie csrftoken. Evita exponer credenciales y simplifica CSRF frente a CORS con credentials.


Actualización 2026-11-15: cierre reforzado (CSRF login, sesión persistente al cambiar contraseña, validadores, bloqueo inicial JSON, cookies y configuración de integraciones). Evidencias y revisiones en plans/features/cierre-base-y-modelo-dominio.md.
