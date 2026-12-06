---
name: django-ninja-api
description: Cómo implementar la API del backend del laboratorio de exoma con Django Ninja (routers, schemas, servicios, permisos por rol, errores, transacciones, listados y tests). Usar al crear o modificar endpoints, schemas o servicios en sistema/app/, y como criterio de revisión técnica.
---

# Skill — API del backend con Django Ninja

**Versión:** 1.2 · **Fecha:** 2026-11-17 · **Nivel:** 1 (hija técnica), subordinada a `sistema/AGENTS.md` y a `sistema/app/AGENTS.md`. Ubicación: `.claude/skills/django-ninja-api/`, según la convención de `sistema/app/docs/guias/skills.md`.
**Cambios v1.2:** adapta la skill 100% a la estructura real del proyecto: autenticación con `django_auth` de `ninja.security`, helper `requiere_rol` en `usuarios/services.py`, excepciones de dominio en `config/errores.py`, middleware `DebeCambiarContrasenaMiddleware`, roles en `usuarios/roles.py` con valores exactos de `modelo_datos.md` ítem 28, paginación `PageNumberPagination` con `page_size=20`, tests con `django.test.TestCase` + `ninja.testing.TestClient` (no pytest), comando `poetry run python manage.py test --settings=config.test_settings`.
**Origen:** instrucción del usuario del 2026-11-11 (armar una skill de framework de API para implementar el sistema e incorporarla al flujo). El usuario eligió mantener **Django Ninja**, el stack ya fijado, en lugar de Django REST Framework.
**Versiones verificadas en el entorno:** django-ninja 1.7.1, Django 6.1.2, Pydantic 2.14.1.

> Esta skill define el **cómo**. No define reglas de dominio: las cita por identificador (D-xx, P-xx, CT-xx, símbolo LEL, ESC-xx). Ante una contradicción con `sistema/AGENTS.md`, `sistema/DECISIONES.md` o `sistema/Estructura_Repositorio_Exoma.md`, prevalecen esos documentos y la contradicción se señala, no se resuelve en silencio.
> Los puntos marcados **CT** son *criterio técnico derivado*: no son decisiones del PO.

Recursos:
- [`recursos/plantilla_modulo.md`](recursos/plantilla_modulo.md): esqueletos de `schemas.py`, `controller.py`, `services.py`, `queries.py` y `tests.py`.
- [`recursos/checklist_endpoint.md`](recursos/checklist_endpoint.md): checklist por endpoint, para el implementador y para `revisor-backend`.

---

## 1. Dónde encaja en el flujo

```text
analista-requerimientos ─► plan (plans/plantilla-feature.md, «Skills aplicadas») ─► implementación CON ESTA SKILL
      ─► tests ─► revisor-backend (usa recursos/checklist_endpoint.md) ⇄ corrección ─► revisor-calidad
```

Antes de escribir un endpoint ya tenés que tener el análisis de `analista-requerimientos` para esa funcionalidad (`sistema/app/AGENTS.md`, «Flujo de trabajo y calidad», paso 1). Esta skill no reemplaza ese análisis.

---

## 2. Capas y responsabilidades

La arquitectura la fija `sistema/Estructura_Repositorio_Exoma.md`. Acá se resume solo lo que hace falta para aplicarla con Ninja:

```text
frontend (React + Vite) ──HTTP JSON──► /api/  (config/urls.py)
                                         │
                                 config/api.py  NinjaAPI + add_router por módulo
                                         │
                          <modulo>/controller.py  Router: HTTP, auth, schemas, códigos
                                         │  (datos validados + actor)
                          <modulo>/services.py    reglas, permisos de la operación,
                                         │        transiciones, transacciones
                          <modulo>/queries.py     consultas reutilizables (opcional)
                                         │
                          <modulo>/models.py      ORM + restricciones de BD
```

| Capa | Hace | No hace |
|---|---|---|
| `controller.py` | Declara el `Router`, valida la entrada con schemas, obtiene el actor autenticado, llama **un** servicio y elige el código HTTP | Reglas de negocio, consultas complejas, llamadas a otros controladores, HTTP hacia APIs externas |
| `schemas.py` | Contratos de entrada y salida (tipos, obligatoriedad, formatos) | Autorización ni reglas de negocio (Estructura: «los schemas no reemplazan las reglas de negocio ni la autorización») |
| `services.py` | Reglas del dominio, permisos ligados a la operación, transiciones de estado, `transaction.atomic` | Depender de `request` (Estructura: «la lógica de negocio no debe depender del objeto HTTP `request`») |
| `queries.py` | Consultas reutilizables y orden de listados | Mutaciones |
| `integraciones/` | Clientes HTTP y stubs de APIs externas (`sistema/app/docs/guias/integraciones.md`) | Lógica del core |

Regla corta: **el controller traduce HTTP ↔ Python; el servicio decide.**

---

## 3. Registro de routers

```python
# config/api.py
from ninja import NinjaAPI
from usuarios.controller import router as usuarios_router
from pacientes.controller import router as pacientes_router
from estudios.controller import router as estudios_router
from logistica.controller import router as logistica_router
from resultados.controller import router as resultados_router
from notificaciones.controller import router as notificaciones_router
from config.errores import PermisoDenegado, TransicionInvalida, ErrorDeDominio

api = NinjaAPI(title="Sistema core Exoma Clínico", version="1.0.0")

@api.exception_handler(PermisoDenegado)
def permiso_denegado_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)

@api.exception_handler(TransicionInvalida)
def transicion_invalida_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)

@api.exception_handler(ErrorDeDominio)
def error_dominio_handler(request, exc):
    return api.create_response(request, {"detail": str(exc)}, status=exc.status_code)

api.add_router("/usuarios/", usuarios_router)
api.add_router("/pacientes/", pacientes_router)
api.add_router("/estudios/", estudios_router)
api.add_router("/gestion-economica/", gestion_economica_router)
api.add_router("/extracciones/", extracciones_router)
api.add_router("/logistica/", logistica_router)
api.add_router("/resultados/", resultados_router)
api.add_router("/notificaciones/", notificaciones_router)
```

- Un `Router` por módulo, con `tags=["<modulo>"]` para agruparlo en la documentación OpenAPI (`/api/docs`).
- Prefijo del router = nombre del módulo, con guiones en lugar de guiones bajos (`gestion_economica` → `/gestion-economica/`). Rutas en minúscula con guiones (`/sample-sets/{id}`). (CT)
- Los nombres de recursos usan el vocabulario del LEL v3.2. No se inventan sinónimos (V5).
- No hay un endpoint por cada operación interna: solo se expone lo que un **rol** del core ejecuta (ver §9).
- Los exception handlers para `PermisoDenegado` (403), `TransicionInvalida` (409) y `ErrorDeDominio` (400/404) se registran **una sola vez** en `config/api.py`.

---

## 4. Schemas

```python
from datetime import datetime
from ninja import Schema, ModelSchema, Field
from estudios.models import Estudio


class EstudioOut(ModelSchema):          # salida que refleja columnas del modelo
    class Meta:
        model = Estudio
        fields = ["id_estudio", "estado", "fecha_creacion"]


class AltaEstudioIn(Schema):            # entrada: siempre explícita, nunca ModelSchema con fields="__all__"
    id_paciente: int
    sintomas_sctid: list[str] = []        # sin mínimo en el schema: depende de V01 y P-01 (ver regla 4)
    genes_adicionales: list[int] = []
    solicita_hallazgos_secundarios: bool = False
```

Reglas:
1. **Entrada con `Schema` explícito.** No uses `ModelSchema` con `fields="__all__"` para entrada: expone campos que el cliente no debe fijar (estado, bioinformático asignado, fechas de auditoría D-21).
2. **Salida sin datos que el rol no debe ver.** Si dos roles ven el mismo recurso con distinto detalle, usá dos schemas de salida. Protección de la información genética: Análisis v1.1 §3 (Firme).
3. **Tipos reales:** `datetime`, `date`, `Decimal`, `int`. No uses `str` para fechas u horas (el código actual de `logistica/schemas.py` usa `str`: corregilo al tocar ese módulo).
4. **Validación estructural en el schema; validación de negocio en el servicio.** Ejemplo: que cada `sctid` sea texto no vacío puede ir en el schema. La cantidad de síntomas exigida depende de V01 (cardinal o dos secundarios) y del pendiente P-01 (sospecha familiar asintomática), así que **no se fija en el schema**: se valida en el servicio sin resolver P-01.
5. **Estados con su etiqueta N-01 exacta.** No los traduzcas ni los abrevies en la salida. Los valores persistidos no se renombran sin revisar los contratos (CT-03).
6. Los valores de enumeración (estados, roles) salen de una sola definición en el módulo dueño, no de literales repetidos.
7. Los campos `sctid` de SNOMED son **texto** (`sistema/app/docs/guias/integraciones.md` §4).

---

## 5. Controllers

```python
from ninja import Router
from ninja.security import django_auth   # sesión de Django + CSRF (§6.1)
from . import schemas, services

router = Router(tags=["estudios"], auth=django_auth)


@router.post("/", response={201: schemas.EstudioOut})
def dar_alta_estudio(request, payload: schemas.AltaEstudioIn):
    estudio = services.dar_alta_estudio(actor=request.auth, datos=payload)
    return 201, estudio
```

- Firma: `request` primero, después los parámetros de path y query y por último el `payload`.
- Declará en `response={...}` los códigos de **éxito** que devuelve el endpoint: `201` en altas, `200` en consultas y `204` sin cuerpo. Los errores (401, 403, 404, 409, 422, 503) los producen `auth`, la validación, `HttpError` o los handlers de §7, y no hace falta declararlos en cada endpoint (CT).
- El controller **no** consulta el ORM directamente salvo para lecturas triviales delegadas en `queries.py`. Nunca llama a otro controller (Estructura: «no se llaman entre controladores»).
- El actor se pasa explícito al servicio (`actor=request.auth`). Es la forma en que el servicio «recibe el actor» sin depender de `request`.
- Comentarios de trazabilidad: una línea con ESC-xx, símbolo LEL o D-xx cuando el endpoint implementa una regla documentada.

---

## 6. Autenticación y control de acceso por rol

### 6.1 Autenticación: sesión de Django + CSRF (CT)

El mecanismo lo fija el equipo en `sistema/app/plans/fases/01-base-tecnica.md`: **sesión de Django + CSRF, con `django_auth` de Ninja**. Es criterio técnico derivado, no requisito del PO (el análisis del 2026-11-11 no encontró el mecanismo documentado en los requerimientos).

- Los routers se declaran con `auth=django_auth` (`from ninja.security import django_auth`). En Ninja 1.7.1, `django_auth` es una instancia de `SessionAuth`: reutiliza la sesión de Django, devuelve `request.user` si está autenticado y **exige CSRF**, porque hereda de `APIKeyCookie` con `csrf=True`.
- **`request.auth` lo completa solo el objeto `auth`.** Sin `auth` en el router, `request.auth` es `None` y todo chequeo de rol falla. El valor que devuelve `authenticate(...)` (con `django_auth`, el `request.user`) es el actor que se pasa al servicio.
- Endpoints de sesión según la fase 01: login, logout, me y cambiar-contraseña (ESC-05). El autoregistro del Médico tratante y de los administrativos es Firme (ESC-01; Análisis §2.1), igual que el cambio obligatorio de la contraseña inicial del Paciente. Pendiente P-09: quién da de alta a Transportista, Bioinformático y Gerente médico, y cómo se protege el autoregistro de administrativos.
- El middleware `config/middleware.py` (`DebeCambiarContrasenaMiddleware`) intercepta peticiones a `/api/` y bloquea con 403 si `usuario.debe_cambiar_contrasena` es True, salvo en `/usuarios/me`, `/usuarios/logout`, `/usuarios/cambiar-contrasena`, `/usuarios/login`, `/usuarios/csrf-token`.
- Ningún endpoint del core queda sin `auth`, salvo login (y el autoregistro, cuando se implemente). Los endpoints que reciben avisos de simuladores tienen autenticación propia, que se define como CT en la fase de cada módulo (`sistema/app/docs/guias/integraciones.md` §3).

### 6.2 Roles (D-22)

Valores de Rol, con sus **nombres exactos del LEL v3.2**: Médico tratante (S02), Paciente (S03), Administrativo del laboratorio central (S05), Bioinformático (S06), Transportista (S07) y Gerente médico (S08).

**No son roles:** Tutor (S04; P-29), Administrador general (S09; P-11), Centro de extracción (S10) ni ningún participante externo. Tampoco se inventan roles como `admin`, `superusuario` o `staff` para el negocio. El modelo actual (`Usuario.id_rol`, FK única) asume **un rol por usuario**: es CT pendiente de confirmar por el equipo (Modelo conceptual v1.1, R1 y §6).

**Valor persistido de `Rol.nombre` (CT):** D-22 y `sistema/app/docs/guias/modelo_datos.md` (ítem 28) enumeran «Administrativo», mientras que el LEL S05 lo denomina «Administrativo del laboratorio central» (sinónimo «Administrativo del central»). La skill **no** elige un literal distinto del que siembra el modelo de datos: las constantes de `usuarios/roles.py` reproducen exactamente los valores de modelo_datos ítem 28. La denominación completa del LEL se usa en textos visibles y documentación. Si el equipo decide persistir la denominación completa, se cambia en modelo_datos y en las constantes en el mismo cambio.

### 6.3 Dónde se chequea el rol

**En el servicio, siempre.** El controller puede repetirlo como defensa temprana, pero el servicio es la autoridad: se lo puede llamar desde otros servicios o tests, y la regla «Médico tratante es el único que da de alta un estudio» (R-01, S02 I2) tiene que valer en todos los caminos.

```python
# usuarios/roles.py  (CT: una sola fuente; valores = modelo_datos.md ítem 28 / D-22)
MEDICO_TRATANTE = "Médico tratante"
PACIENTE = "Paciente"
ADMINISTRATIVO = "Administrativo"          # LEL S05: Administrativo del laboratorio central
BIOINFORMATICO = "Bioinformático"
TRANSPORTISTA = "Transportista"
GERENTE_MEDICO = "Gerente médico"


# usuarios/services.py  (helper de la fase 01; sin dependencia de HTTP: la traducción a 403 está en config/api.py, §7)
from config.errores import PermisoDenegado

def requiere_rol(actor, *roles: str) -> None:
    if (not getattr(actor, 'is_authenticated', False)
            or getattr(getattr(actor, 'id_rol', None), 'nombre', None) not in roles):
        raise PermisoDenegado("Operación no permitida para el rol del usuario.")
```

```python
# estudios/services.py
from django.db import transaction
from usuarios.services import requiere_rol
from usuarios.roles import MEDICO_TRATANTE

@transaction.atomic
def dar_alta_estudio(*, actor, datos):
    requiere_rol(actor, MEDICO_TRATANTE)          # R-01, S02 I2
    ...
```

> Los servicios no lanzan `HttpError`: lanzan excepciones de dominio, que se traducen a HTTP en `config/api.py` (§7).

### 6.4 Pertenencia (qué objetos ve cada rol)

| Regla | Estado | Cómo se aplica |
|---|---|---|
| Solo el Médico tratante da de alta Paciente y Estudio | **Firme** (R-01; S02 I1–I2) | `requiere_rol` en el servicio |
| «Estudios de mis pacientes» (D-15) | Denominación **Firme**; **alcance pendiente, sin ID P** (`Modelo de datos/Modelo_Conceptual_Core_v1.1.md` §6): si son los estudios que el médico solicitó o todos los de sus pacientes. Conviene registrarlo como P-xx en `DECISIONES.md` | No lo resuelvas: implementá solo cuando el equipo defina el alcance o dejalo como pendiente visible en el plan |
| El Paciente solo ve lo propio | **CT** de seguridad (inferencia; no hay regla del PO) | Filtrar por el paciente vinculado al actor en `queries.py` |
| El Transportista solo opera su provincia u Orden del día | **CT** (inferencia) | Filtro en la consulta; marcar CT en el código |
| El Bioinformático toma un estudio en «Datos crudos recibidos desde la Facility de secuenciación» y pasa a «En análisis de un bioinformático» | **Firme** (E15 I1; S06 I1) | Servicio con rol + validación del estado de origen |
| Que dos bioinformáticos no tomen el mismo estudio | **CT** (de la cardinalidad 0..1 de R33) | `select_for_update` (ver §8) |

Si la pertenencia no se cumple, respondé **404**, no 403, cuando revelar la existencia del recurso ya sea un dato de salud (CT).

---

## 7. Errores

**CT (el formato de errores no está documentado):** se conserva el formato por defecto de Ninja, `{"detail": ...}`, para que el frontend tenga un solo formato.

| Situación | Código | Cómo |
|---|---|---|
| Entrada mal formada | 422 | Automático: lo produce el schema |
| Sin autenticación | 401 | Automático: lo produce `auth` |
| Rol no permitido | 403 | `PermisoDenegado` (handler en config/api.py) |
| Recurso inexistente o ajeno | 404 | `get_object_or_404` o `RecursoNoEncontrado` |
| Regla de negocio violada (transición inválida, lote sellado, turno ocupado) | 409 | `TransicionInvalida` (handler en config/api.py) |
| Integración externa caída | 503 | El cliente de `integraciones/` la traduce |

Patrón preferido: los servicios lanzan **excepciones de dominio** y `config/api.py` las traduce a HTTP una sola vez:

```python
# config/errores.py
class PermisoDenegado(Exception):
    status_code = 403

class TransicionInvalida(Exception):
    status_code = 409

class ErrorDeDominio(Exception):
    status_code = 400

class RecursoNoEncontrado(ErrorDeDominio):
    status_code = 404

# config/api.py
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

- Los mensajes de error **no incluyen datos clínicos ni genéticos**: ni nombres de pacientes, ni variantes, ni diagnósticos.
- Nunca devuelvas el `str` de una excepción del ORM o de una integración.

---

## 8. Estados, transiciones y concurrencia

- **Un Estudio está en un único estado a la vez** (O01; Firme). Cada transición del Estudio registra una fila en `CambioDeEstado` (O44; P-15 para eventos y granularidad). `CambioDeEstado` existe **solo para Estudio**: el historial de Muestra y Sample set está sin modelar (modelo_datos.md ítem 26, P-15). No crees tablas de historial no decididas.
- Las transiciones viven en **un** servicio por entidad. Ese servicio valida el estado de origen y escribe el estado nuevo (y, en el Estudio, su `CambioDeEstado`) en la misma transacción. No hay endpoints que hagan `PATCH` del campo `estado`.
- No fusiones los cuatro estados de la Facility de secuenciación (D-02, D-14, N-01). No confundas los estados de Estudio, Muestra, Sample set y autorización.
- **No inventes transiciones** pendientes: P-13 (estado posterior a pago o autorización), P-14 (cancelación y reanálisis) y P-10 (inasistencias: contador, actor y reinicio).
- Un Sample set sellado no admite muestras ni se reabre (R-04; E12 A2). Quién registra el sellado: P-18.

Concurrencia (**CT**: PO-20261021 §9 no impone una estrategia, así que esta es elección técnica):

```python
from django.db import transaction
from django.shortcuts import get_object_or_404

@transaction.atomic
def tomar_estudio(*, actor, id_estudio: int):
    requiere_rol(actor, BIOINFORMATICO)
    estudio = get_object_or_404(Estudio.objects.select_for_update(), pk=id_estudio)   # 404, no 500
    if estudio.estado != DATOS_CRUDOS_RECIBIDOS:
        raise TransicionInvalida("El estudio no está disponible para tomar.")
    ...
```

Se aplica a CT-04 (una muestra en un solo lote), CT-05 (capacidad de 10 ante entregas simultáneas), CT-06 y CT-07 (cupones) y a la toma del estudio. En SQLite `select_for_update` no bloquea: los tests de concurrencia reales necesitan PostgreSQL. Recordá que **no se corre `migrate` contra la base compartida sin aviso**.

---

## 9. Qué NO se expone como endpoint

| No exponer | Por qué |
|---|---|
| Armado de Sample set (botón o `POST /armar`) | Lo dispara la llegada registrada (D-18; O35 I1). El Administrativo solo consulta |
| Envío del CSV al Ministerio como tarea manual | Integración automática (D-17, O47); su intervención posible es P-23 |
| Callback de FedEx hacia el laboratorio | D-24 lo sustituye: el core consulta la URL de estado que devuelve FedEx |
| Señal de recepción o inicio del procesamiento en la Facility de secuenciación (E13→E14) | P-03 |
| Reclamo del Paciente ante la Obra social o carga de documento judicial | D-20; canal y endpoint P-25 |
| Endpoints con actor pendiente: carga de ml (P-02), inasistencias (P-10), muestra inutilizable (P-17), sellado (P-18) | No asignar un rol por suposición |
| Lógica de terceros (CDSS, Apigen, Vouchers, Obras sociales, FedEx, Ministerio) | Se consumen por `integraciones/`; no se implementan (V7) |
| Tablero gerencial, pagos reales, WhatsApp | Fuera de alcance; P-30 |

**Sí se reciben**, mediante los simuladores internos de `sistema/app/docs/guias/integraciones.md` §3 (autenticación CT por definir en la fase de cada módulo):
- La **entrega de datos crudos por Estudio** desde la Facility de secuenciación (E14→E15, V15; Análisis v1.1 §2.8). Es Firme.
- El **aviso del Bot de mensajería** (V09). P-16 queda visible para el origen, el formato y los duplicados.

Si una pantalla del prototipo sugiere uno de estos endpoints, prevalecen los documentos vigentes.

---

## 10. Listados y paginación

**CT:** nada documentado fija el tamaño de página, el tipo de paginación, los filtros ni el orden de la mayoría de los listados.

```python
from ninja.pagination import paginate, PageNumberPagination

@router.get("/bandeja/{actividad}", response=list[schemas.ElementoBandejaOut])
@paginate(PageNumberPagination, page_size=20)        # CT: tamaño de página
def elementos_bandeja(request, actividad: str):
    return queries.elementos_de_actividad(actor=request.auth, actividad=actividad)
```

- Devolvé un **QuerySet ordenado** desde `queries.py`. El orden explícito evita páginas inestables.
- El orden documentado es firme y va en la consulta:
  - Orden general de llegada (R-01).
  - **Pompe urgente primero en la bandeja del Bioinformático** (D-08; Análisis §2.8). El momento en que se evalúa la edad está pendiente (Análisis v1.1 §5, zona gris 10).
  - La Orden del día del Transportista tiene un orden **fijo** durante el recorrido (S07 I8). Quién la arma: P-26.
- La bandeja del Administrativo agrupa por tipo de actividad, con cantidades (D-17). El catálogo de actividades y si la bandeja es compartida o asignada siguen pendientes (P-23): no agregues reparto, prioridades ni vencimientos.
- Usá `select_related` y `prefetch_related` en `queries.py` para evitar N+1 en listados con relaciones.
- Si el valor por defecto se aplica a todo el proyecto, se configura con `NINJA_PAGINATION_CLASS` y `NINJA_PAGINATION_PER_PAGE` en `settings.py`. Los valores por defecto de Ninja 1.7.1 son `LimitOffsetPagination` y 100.

---

## 11. Integraciones

Seguí `sistema/app/docs/guias/integraciones.md`. Desde la API:
- El servicio recibe el cliente con `integraciones.obtener_cliente("<api>")`. Ni el controller ni el servicio conocen URLs ni claves.
- El frontend nunca llama a una API externa: pasa por un endpoint del backend (por ejemplo, el proxy SNOMED con un mínimo de 3 caracteres).
- CT (extiende integraciones.md §1): si una respuesta simulada de un stub llega al frontend, su schema de salida conserva la marca de simulada.

---

## 12. Tests

Comando estándar: `poetry run python manage.py test --settings=config.test_settings`. No inventes otros comandos (no se usa pytest).

Dos niveles:

1. **Servicios** con `django.test.TestCase`: reglas, transiciones y permisos. Es donde va la mayoría de los casos de los escenarios (ESC-xx).
2. **Endpoints** con `ninja.testing.TestClient`: contrato HTTP, códigos y schemas.

```python
from django.test import TestCase
from ninja.testing import TestClient
from estudios.controller import router

class AltaEstudioApiTests(TestCase):
    def setUp(self):
        self.client = TestClient(router)            # crea una NinjaAPI temporal; no muta config.api
        self.medico = crear_usuario(rol=MEDICO_TRATANTE)
        self.paciente_usr = crear_usuario(rol=PACIENTE)

    def test_esc03_medico_da_de_alta_estudio(self):
        r = self.client.post("/", json=payload_valido(), user=self.medico)
        self.assertEqual(r.status_code, 201)

    def test_r01_otro_rol_no_da_de_alta(self):
        r = self.client.post("/", json=payload_valido(), user=self.paciente_usr)
        self.assertEqual(r.status_code, 403)
```

Cómo se comporta `TestClient` en 1.7.1 (verificado en el código instalado):
- `user=` se asigna a `request.user`. Sin `user=`, el usuario es anónimo.
- `request.auth` arranca en `None` y lo completa **solo** el `auth` del router (§6.1). Los tests de rol con `user=` valen únicamente si el router declara `auth`. Con `django_auth` (`SessionAuth`), el `authenticate` devuelve ese `request.user`.
- Desactiva el chequeo CSRF (`_dont_enforce_csrf_checks = True`) y **no ejecuta middleware**. Para probar sesión y CSRF de punta a punta usá `django.test.Client` contra `/api/...`.

Mínimo por endpoint:
- caso feliz;
- rol no permitido (403);
- recurso ajeno (404);
- entrada inválida (422);
- regla de negocio violada (409), si aplica;
- un test por excepción documentada (escenarios independientes, D-04).

El nombre del test lleva el ESC-xx, la R-xx o el D-xx que verifica, como ya hace `logistica/tests.py`.

---

## 13. Antipatrones

| ❌ No | ✅ Sí |
|---|---|
| `ModelSchema` con `fields="__all__"` como entrada | `Schema` de entrada explícito |
| Lógica de negocio en el controller | Controller → un servicio |
| Pasar `request` al servicio | Pasar `actor` y datos |
| Chequear el rol solo en el frontend o solo en el controller | `requiere_rol` en el servicio |
| `PATCH /estudios/{id}` que acepta `estado` | Un endpoint por operación del dominio (`/tomar`, `/informar`) |
| Literales de estado o rol repetidos | Una sola definición |
| `str` para fechas y horas | `date`, `time` o `datetime` |
| Endpoint para un actor pendiente (P-xx) | Pendiente visible en el plan |
| Llamar a una API externa desde el controller | `integraciones/` + servicio |
| Devolver datos genéticos a un rol que no los necesita | Schema de salida por rol |
| Probar solo el caso feliz | Feliz + 403 + 404 + 422 + 409 + excepciones |

---

## 14. Mantenimiento de esta skill

- Si cambia la versión de Ninja, se reverifica §6.1 y §12 contra el código instalado y se actualiza la cabecera.
- Si el equipo cambia el mecanismo de autenticación o el helper de roles (hoy en `sistema/app/plans/fases/01-base-tecnica.md`), se actualizan `sistema/app/AGENTS.md` («Criterios técnicos derivados») y §6.1 en el mismo cambio.
- Los cambios de esta skill pasan por `revisor-calidad` como cualquier artefacto.
