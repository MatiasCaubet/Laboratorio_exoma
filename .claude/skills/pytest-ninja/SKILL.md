---
name: pytest-ninja
description: Escribir y ejecutar tests automatizados con pytest y TestClient de Django Ninja para validar endpoints, reglas de negocio y códigos de error. Usar al crear endpoints nuevos o al ejecutar tareas de revisión de backend y calidad.
---

# Testing de Endpoints con Django TestCase y Django Ninja TestClient

Estándar para verificar el comportamiento de los routers y servicios de Django Ninja mediante pruebas automatizadas reproducibles.

**El proyecto NO usa pytest.** Usa `django.test.TestCase` + `ninja.testing.TestClient`.
Comando: `poetry run python manage.py test --settings=config.test_settings`

## Flujo obligatorio

1. **Ubicación y alcance:**
   - Ubicar los tests en `tests.py` del módulo correspondiente (ej: `sistema/app/estudios/tests.py`).
   - Dos niveles: **Servicios** (`django.test.TestCase`) y **Endpoints** (`ninja.testing.TestClient` sobre el router).
   - Nombres de tests con trazabilidad: `test_escXX_...`, `test_rXX_...`, `test_dXX_...`, `test_ctXX_...`.

2. **Cobertura mínima por endpoint:**
   - **Camino feliz:** Respuesta `200` o `201` con la estructura esperada del `Schema` de salida.
   - **Validación de entrada:** Payload inválido o con campos faltantes devuelve `422`.
   - **Regla de negocio / recurso inexistente:** Devuelve `400`, `403`, `404` o `409` según corresponda.
   - **Seguridad:** Si el endpoint requiere autenticación, verificar que sin credenciales (usuario anónimo) devuelva `401` o `403` (según `django_auth`).
   - **Rol no permitido:** Usuario autenticado con rol incorrecto → `403`.
   - **Recurso ajeno:** Usuario autenticado sin pertenencia → `404`.
   - **Excepción documentada:** Un test por cada ESC-xx/D-xx de escenario independiente.

3. **Comportamiento de `TestClient` (Ninja 1.7.1):**
   - `client = TestClient(router)` crea una NinjaAPI temporal; no muta `config.api`.
   - `client.post("/", json=payload, user=usuario)` asigna `request.user = usuario`.
   - `request.auth` arranca en `None` y lo completa **solo** el `auth` del router (`django_auth`).
   - Tests de rol con `user=` valen únicamente si el router declara `auth=django_auth`.
   - Desactiva CSRF (`_dont_enforce_csrf_checks = True`) y **no ejecuta middleware**.
   - Para probar sesión/CSRF de punta a punta: `django.test.Client` contra `/api/...`.