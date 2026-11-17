---
name: ninja-react-contract
description: Sincronizar los contratos de API entre Django Ninja (schemas, routers, docs/CONTRATO_API.md y swagger) y los servicios o hooks de React. Usar antes y después de crear o modificar cualquier endpoint que consuma el frontend.
---

# Sincronización de Contratos (Django Ninja <-> React)

Evita desfasajes entre lo que expone el backend en Python y lo que envía o espera el frontend en JavaScript/React.

## Estructura real del proyecto

**Backend (Django Ninja):** `sistema/app/<modulo>/schemas.py` + `controller.py` → expone en `/api/<modulo>/`
**Frontend (React):** `sistema/frontend/src/types/index.ts` (tipos compartidos) + `src/services/api.ts` + `src/services/auth.ts`
**Documentación automática:** `/api/docs` (Swagger/OpenAPI generado por Django Ninja)

## Flujo de trabajo obligatorio

1. **Fuente de verdad única:**
   - Antes de escribir código en React, leer los `Schema` (`In`, `Out`, `Patch`, filtros) y decoradores `@router` del módulo correspondiente en Django Ninja (`sistema/app/<modulo>/schemas.py`, `controller.py`).
   - Consultar `/api/docs` (Swagger) para ver la especificación completa.
   - Nunca asumir nombres de campos ni rutas de memoria.

2. **Reglas de consistencia de datos:**
   - **Naming:** Backend usa `snake_case` (Pydantic). Frontend usa `camelCase` en TypeScript (`src/types/index.ts`). La conversión es automática al hacer `response.json()` — **no** mapear manualmente.
   - **Tipos y nulabilidad:** Verificar `Optional[...]`, valores por defecto y `list[]` en schemas backend. Reflejar en `src/types/index.ts` con `?` o valores por defecto.
   - **Paginación:** El proyecto usa `PageNumberPagination` con `page_size=20` (CT). Respuesta: **lista directa** (no objeto `{items, count}`). Verificar en `controller.py` el decorador `@paginate(PageNumberPagination, page_size=20)`.
   - **Filtros:** Parámetros de query declarados en la firma del endpoint (`def listar(request, actividad: str, estado?: str)`). Enviar con `URLSearchParams`.
   - **Rutas base:** `/api/usuarios/`, `/api/pacientes/`, `/api/estudios/`, `/api/gestion-economica/`, `/api/extracciones/`, `/api/logistica/`, `/api/resultados/`, `/api/notificaciones/`.

3. **Convención de tipos compartidos (`src/types/index.ts`):**
   - Espejo de schemas `Out` del backend.
   - Nombres en `camelCase` (ej: `id_estudio` → `idEstudio`, `fecha_creacion` → `fechaCreacion`).
   - `date`/`datetime` backend → `string` ISO en frontend.
   - `Decimal` backend → `number` en frontend.

4. **Verificación cruzada al cerrar la tarea:**
   - Ejecutar la revisión de `recursos/checklist_contrato.md` antes de dar por integrada una funcionalidad entre backend y frontend.