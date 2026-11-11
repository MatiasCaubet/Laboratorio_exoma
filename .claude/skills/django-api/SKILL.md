---
name: django-api
description: Desarrollo de API Django con Django Ninja para el sistema core del laboratorio de exoma clínico. Cubre esquemas, routers, separación controller/services, filtros por query params, paginación, manejo de errores y buenas prácticas de ORM.
---

# Django Ninja para el core Exoma

## Estructura del módulo

Siguiendo `sistema/Estructura_Repositorio_Exoma.md`:
```
modulo/
  controller.py  # Router de Ninja, endpoints HTTP
  schemas.py     # Contratos de entrada/salida
  services.py    # Lógica de negocio
  models.py
```

`controller.py` declara el `Router` y delega a `services.py`. No contiene reglas de negocio.

## Registro de routers

La instancia `NinjaAPI` se crea en `sistema/app/config/api.py` y se monta en `config/urls.py`.

```python
# sistema/app/config/api.py
from ninja import NinjaAPI
from logistica.controller import router as logistica_router

api = NinjaAPI(title="Sistema core Exoma Clínico", version="1.0.0")
api.add_router("/logistica/", logistica_router)
```

```python
# sistema/app/config/urls.py
from django.urls import path
from config.api import api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api.urls),
]
```

## Schemas

Usar `ninja.Schema` para entrada/salida. `ModelSchema` solo si se mapea directamente a un modelo.

```python
# logistica/schemas.py
from ninja import Schema
from typing import Optional

class RecogidaIn(Schema):
    muestra_id: int
    parada_id: int
    hora_recogida: str

class LlegadaOut(Schema):
    muestra_id: int
    estado: str
```

Patrones útiles:
- `Schema` para entrada, salida o ambos.
- `resolve_*` en ModelSchema para campos calculados.
- Tipado estricto para validación automática y OpenAPI.

## Controller y servicios

El controller expone rutas y llama a servicios. No crea/actualiza modelos directamente.

```python
# logistica/controller.py
from ninja import Router
from . import schemas, services

router = Router(tags=["logistica"])

@router.get("/orden-dia/{transportista_id}/{fecha}", response=schemas.OrdenDiaOut)
def orden_dia(request, transportista_id: int, fecha: str):
    # Control de rol: Transportista
    return services.obtener_orden_dia(transportista_id, fecha)

@router.post("/llegada", response=schemas.LlegadaOut)
def llegada(request, payload: schemas.LlegadaIn):
    # Control de rol: Transportista
    return services.registrar_llegada(
        payload.muestra_id, payload.hora_llegada, payload.volumen_ml
    )
```

Creación / actualización siempre vía servicio:
```python
@router.post("/recogida", response={200: dict})
def recogida(request, payload: schemas.RecogidaIn):
    services.registrar_recogida(
        payload.muestra_id, payload.parada_id, payload.hora_recogida
    )
    return {}
```

## Filtros y paginación

Parámetros opcionales en la firma de la función.

```python
@router.get("/", response=list[schemas.OrdenDiaOut])
def listar_ordenes(request, provincia: str | None = None):
    qs = ...
    if provincia:
        qs = qs.filter(provincia=provincia)
    return qs
```

Paginación con Ninja:
```python
from ninja.pagination import paginate, PageNumberPagination

@router.get("/", response=list[schemas.OrdenDiaOut])
@paginate(PageNumberPagination, page_size=20)
def listar(request):
    return queryset
```

## Manejo de errores

```python
from ninja.errors import HttpError

@router.get("/{id}")
def get_item(request, id: int):
    try:
        return ...
    except ...:
        raise HttpError(404, "No encontrado")
```

## Buenas prácticas ORM

- Evitar N+1: usar `select_related` y `prefetch_related` en queries de lectura.
- El controller no contiene lógica de negocio; las reglas viven en `services.py`.
- Los schemas no reemplazan reglas de dominio ni autorización.

Autenticación y permisos: se definen por plan del módulo. No se inventan mecanismos; consultar `sistema/app/AGENTS.md` y `sistema/AGENTS.md` y el plan correspondiente antes de implementar.
