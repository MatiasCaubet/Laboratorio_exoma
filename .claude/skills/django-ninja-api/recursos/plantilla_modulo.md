# Plantilla de módulo — skill `django-ninja-api`

Esqueletos para empezar un módulo o un endpoint nuevo. Reemplazá `<modulo>`, `<Recurso>` y las referencias de trazabilidad. Los nombres de dominio salen del LEL v3.2; los de abajo son marcadores.

Estructura de archivos: `sistema/Estructura_Repositorio_Exoma.md` («Estructura interna de un módulo»).

## schemas.py

```python
from datetime import datetime
from ninja import Schema, ModelSchema
from .models import <Recurso>


class <Recurso>In(Schema):
    # Solo los campos que el cliente puede fijar. Sin estado ni fechas de auditoría (D-21).
    ...


class <Recurso>Out(ModelSchema):
    class Meta:
        model = <Recurso>
        fields = ["...", "fecha_creacion"]   # lista explícita
```

## controller.py

```python
from ninja import Router
from ninja.pagination import paginate, PageNumberPagination
from ninja.security import django_auth   # sesión de Django + CSRF (SKILL §6.1)
from . import schemas, services, queries

router = Router(tags=["<modulo>"], auth=django_auth)   # sin auth, request.auth es None


@router.post("/", response={201: schemas.<Recurso>Out})
def crear_<recurso>(request, payload: schemas.<Recurso>In):
    # ESC-xx / símbolo LEL / D-xx
    return 201, services.crear_<recurso>(actor=request.auth, datos=payload)


@router.get("/", response=list[schemas.<Recurso>Out])
@paginate(PageNumberPagination, page_size=20)   # CT
def listar_<recursos>(request):
    return queries.<recursos>_visibles_para(actor=request.auth)


@router.get("/{id_<recurso>}", response=schemas.<Recurso>Out)
def detalle_<recurso>(request, id_<recurso>: int):
    return queries.<recurso>_visible_o_404(actor=request.auth, id_<recurso>=id_<recurso>)
```

## services.py

```python
"""
Servicios de negocio del módulo <modulo>.
Reglas trazadas a: D-xx, ESC-xx, símbolo LEL.
Pendientes visibles: P-xx (no resolver por suposición).
"""
from django.db import transaction
from config.errores import PermisoDenegado, TransicionInvalida, ErrorDeDominio, RecursoNoEncontrado
from usuarios.services import requiere_rol
from usuarios.roles import <ROL>


@transaction.atomic
def crear_<recurso>(*, actor, datos):
    requiere_rol(actor, <ROL>)             # regla de acceso con su fuente; lanza PermisoDenegado
    # validaciones de negocio -> excepciones de dominio (config/errores.py), nunca HttpError
    # crear; si es una transición de Estudio, registrar CambioDeEstado (solo existe para Estudio)
    ...
```

## queries.py

```python
from django.shortcuts import get_object_or_404
from .models import <Recurso>


def <recursos>_visibles_para(*, actor):
    # Filtro de pertenencia (marcar CT si no es regla del PO) + orden explícito
    return <Recurso>.objects.select_related(...).filter(...).order_by("fecha_creacion")


def <recurso>_visible_o_404(*, actor, id_<recurso>: int):
    return get_object_or_404(<recursos>_visibles_para(actor=actor), pk=id_<recurso>)
```

## tests.py

```python
from django.test import TestCase
from ninja.testing import TestClient
from .controller import router


class <Recurso>ServiciosTests(TestCase):
    def test_escxx_caso_feliz(self): ...
    def test_rxx_rol_no_permitido(self): ...
    def test_escxx_excepcion_documentada(self): ...


class <Recurso>ApiTests(TestCase):
    def setUp(self):
        self.client = TestClient(router)

    def test_201_alta(self): ...
    def test_403_rol(self): ...
    def test_404_ajeno(self): ...
    def test_422_entrada_invalida(self): ...
```
