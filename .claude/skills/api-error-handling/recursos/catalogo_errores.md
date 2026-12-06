# Catálogo de Códigos HTTP y Formato de Error (Proyecto Exoma)

## Tabla de códigos HTTP en el proyecto

| Código | Cuándo se usa | Origen en el proyecto |
|---|---|---|
| `400 Bad Request` | Regla de negocio genérica violada | `ErrorDeDominio` (services) → handler global (config/api.py) |
| `401 Unauthorized` | Sin autenticación / sesión expirada | `django_auth` (Ninja) + middleware `DebeCambiarContrasenaMiddleware` |
| `403 Forbidden` | Rol sin permiso / debe cambiar contraseña | `PermisoDenegado` (services) → handler global; o middleware |
| `404 Not Found` | Recurso inexistente o ajeno (no revelar existencia) | `RecursoNoEncontrado` / `get_object_or_404` (queries/services) |
| `409 Conflict` | Transición de estado inválida / conflicto de concurrencia | `TransicionInvalida` (services) → handler global |
| `422 Unprocessable Entity` | Validación de schema Pydantic (entrada mal formada) | Automático (Ninja schema validation) |
| `503 Service Unavailable` | Integración externa caída | Cliente de `integraciones/` |

## Excepciones de dominio (`config/errores.py`)

```python
class PermisoDenegado(Exception):
    status_code = 403

class TransicionInvalida(Exception):
    status_code = 409

class ErrorDeDominio(Exception):
    status_code = 400

class RecursoNoEncontrado(ErrorDeDominio):
    status_code = 404
```

## Handlers globales (`config/api.py`) — registrados una sola vez

```python
from config.errores import PermisoDenegado, TransicionInvalida, ErrorDeDominio

@api.exception_handler(PermisoDenegado)
def permiso_denegado_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)

@api.exception_handler(TransicionInvalida)
def transicion_invalida_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)

@api.exception_handler(ErrorDeDominio)
def error_dominio_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)
```

## Cómo lanzar errores en servicios (`services.py`)

```python
from config.errores import PermisoDenegado, TransicionInvalida, ErrorDeDominio, RecursoNoEncontrado
from django.db import transaction

@transaction.atomic
def tomar_estudio(*, actor, id_estudio: int):
    from usuarios.services import requiere_rol
    from usuarios.roles import BIOINFORMATICO
    from .models import Estudio
    from .estados import EstadoEstudio

    requiere_rol(actor, BIOINFORMATICO)
    estudio = Estudio.objects.select_for_update().filter(pk=id_estudio).first()
    if not estudio:
        raise RecursoNoEncontrado("Recurso inexistente.")
    if estudio.estado != EstadoEstudio.DATOS_CRUDOS_RECIBIDOS:
        raise TransicionInvalida("El estudio no está disponible para tomar.")
    if estudio.id_bioinformatico_id is not None:
        raise TransicionInvalida("El estudio ya está asignado.")
    # ...
```

**Reglas:**
- Usar **exclusivamente** las excepciones de `config/errores.py` en servicios.
- **Nunca** usar `HttpError` de Ninja en servicios.
- Mensajes en **español**, claros, **sin datos clínicos/genéticos** (nombres, variantes, diagnósticos).
- No revelar existencia de recursos ajenos: usar 404, no 403, cuando sea dato de salud.

## Formato de respuesta (estándar Ninja)

```json
{ "detail": "Mensaje en español" }
```

## Frontend: Parseo centralizado en `src/services/api.ts`

```typescript
async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(url, { headers, credentials: 'include' });

  if (response.status === 401) {
    window.location.href = '/login';
    throw new Error('No autorizado');
  }
  if (response.status === 403) {
    throw new Error('Sin permiso');
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Error desconocido' }));
    throw new Error(error.detail || `Error ${response.status}`);
  }
  // ...
}
```

**Uso en hooks/componentes:**
```typescript
try {
  const data = await api.get<Estudio[]>('/estudios/');
} catch (error) {
  // error.message = detail del backend (ej. "El estudio no está disponible para tomar.")
  // error.status disponible si se adjuntó (opcional)
  setError(error.message);
}
```

**Notas:**
- `422` llega como string en `detail` (no array de Pydantic), se muestra tal cual.
- No hay función `parseApiError` separada; el parseo está en `request()` dentro de `api.ts`.
- `401` redirige a `/login` automáticamente; `403` muestra "Sin permiso".