---
name: api-error-handling
description: Estandarizar el manejo, formato y códigos de estado HTTP de errores entre el backend en Django Ninja y el frontend en React. Usar siempre que se creen endpoints, excepciones de negocio, formularios o llamadas HTTP en la API.
---

# Estándar de Manejo de Errores (Django Ninja + React)

Garantiza que todos los endpoints de Django Ninja devuelvan errores predecibles y que React los interprete de forma uniforme sin mensajes genéricos ni fallos silenciosos.

## Backend (Django Ninja) — Implementación real del proyecto

**Excepciones de dominio en `config/errores.py`:**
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

**Handlers globales en `config/api.py` (registrados una sola vez):**
```python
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

**En servicios (`services.py`):** lanzar excepciones de dominio, **nunca `HttpError`**:
```python
from config.errores import PermisoDenegado, TransicionInvalida, ErrorDeDominio, RecursoNoEncontrado

@transaction.atomic
def operacion(*, actor, datos):
    if not condicion:
        raise TransicionInvalida("Mensaje claro en español")
    if no_existe:
        raise RecursoNoEncontrado("Recurso inexistente.")
    if sin_permiso:
        raise PermisoDenegado("Operación no permitida para el rol del usuario.")
    ...
```

**Formato de respuesta:** `{"detail": "mensaje en español"}` (formato por defecto de Ninja). Cuando el error es de campos de una entrada (solo `DatosInvalidos` con `campos=...`), la respuesta suma `{"errores": {"campo": "mensaje"}}` junto al `detail` en texto, para que la SPA muestre cada mensaje junto a su input.

## Frontend (React) — Implementación real del proyecto

**Cliente HTTP centralizado en `src/services/api.ts`:**
```typescript
async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  // ... headers + X-CSRFToken + credentials: 'include'
  const response = await fetch(url, { ... });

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

**Uso en componentes/hooks:**
- `try/catch` captura `Error` con `.message` (el `detail` del backend) y opcionalmente `.status`.
- `401` → redirige a login automáticamente.
- `403` → muestra "Sin permiso".
- `404` / `409` / `422` / `500` → muestra `error.message` al usuario.
- `ApiError.errores` trae los errores por campo cuando vienen: el `errores` propio del backend de un 422, o el arreglo `{loc, msg}` de Pydantic (clave: primer segmento de `loc` tras `body`). Los formularios reparten ese mapa junto a cada input; el `detail` queda para el aviso general y para los consumidores que solo muestran un mensaje.

## Catálogo de códigos HTTP (del proyecto)

| Código | Cuándo se usa | Origen |
|---|---|---|
| `400` | Regla de negocio genérica violada | `ErrorDeDominio` |
| `401` | Sin autenticación / sesión expirada | `django_auth` + middleware |
| `403` | Rol sin permiso / debe cambiar contraseña | `PermisoDenegado` + `DebeCambiarContrasenaMiddleware` |
| `404` | Recurso inexistente o ajeno (no revelar existencia) | `RecursoNoEncontrado` / `get_object_or_404` |
| `409` | Transición de estado inválida / conflicto de concurrencia | `TransicionInvalida` |
| `422` | Validación de schema Pydantic (entrada mal formada) | Automático (Ninja) |
| `503` | Integración externa caída | Cliente de `integraciones/` |

## Reglas clave

- **Backend:** servicios lanzan excepciones de `config/errores.py`; handlers en `config/api.py` traducen a HTTP.
- **Frontend:** `src/services/api.ts` centraliza el parseo; componentes usan `try/catch` y muestran `error.message`.
- **Nunca** usar `HttpError` en servicios. **Nunca** devolver `str` de excepción ORM/integración.
- **Mensajes** en español, sin datos clínicos/genéticos (nombres, variantes, diagnósticos).