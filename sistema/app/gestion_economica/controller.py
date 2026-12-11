from ninja import File, Query, Router, UploadedFile
from ninja.pagination import paginate, PageNumberPagination
from ninja.security import django_auth
from django.http import HttpRequest, HttpResponse
from typing import List, Optional, Union

from . import schemas, services
from config.errores import (ConflictoDeDominio, ErrorDeDominio,
                            IntegracionNoDisponible, RecursoNoEncontrado,
                            PermisoDenegado)
from estudios.models import Estudio
from extracciones.queries import habilitacion_vigente
from usuarios.roles import ADMINISTRATIVO, PACIENTE

router = Router(tags=["gestion_economica"], auth=django_auth)
webhook_router = Router(tags=["gestion_economica"], auth=None)
TAMANIO_PAGINA = 25  # CT: tamaño de página

ESTADOS_CUPON_VALIDOS = {"disponible", "medico", "paciente", "usado"}


# ==================== CUPONES ====================

@router.post("/cupones/gerencia", response=schemas.CuponLoteOut)
def crear_cupones_gerencia(request: HttpRequest, payload: schemas.CuponLoteIn):
    """Crea un lote de cupones. Solo GERENTE_MEDICO."""
    try:
        cupones = services.crear_cupones_gerencia(request.user, payload)
        return {
            "cupones": [
                {
                    "codigo": c.codigo,
                    "porcentaje": c.porcentaje_descuento,
                    "estado": c.estado,
                    "fecha_vencimiento": c.fecha_vencimiento,
                    "gerente_id": str(c.id_usuario_id),
                }
                for c in cupones
            ]
        }
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/cupones/{codigo}/asignar-medico", response=schemas.CuponValidarOut)
def asignar_cupon_a_medico(request: HttpRequest, codigo: str, payload: schemas.CuponAsignarMedicoIn):
    """Asigna un cupón a un médico. Solo GERENTE_MEDICO."""
    try:
        return services.asignar_cupon_a_medico(request.user, codigo, payload)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/cupones/{codigo}/asignar-paciente", response=schemas.CuponValidarOut)
def asignar_cupon_a_paciente(request: HttpRequest, codigo: str, payload: schemas.CuponAsignarPacienteIn):
    """Asigna un cupón a un paciente. Solo MEDICO_TRATANTE."""
    try:
        return services.asignar_cupon_a_paciente(request.user, codigo, payload)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/cupones/{codigo}/validar", response=schemas.CuponValidarOut)
def validar_cupon(request: HttpRequest, codigo: str, payload: schemas.CuponCanjearIn):
    """Valida un cupón para canje. PACIENTE o MEDICO_TRATANTE."""
    try:
        # El servicio validar_cupon_para_canje no usa CuponCanjearIn, adaptamos
        from django.http import QueryDict
        paciente_id = int(payload.paciente_id) if payload.paciente_id else None
        return services.validar_cupon_para_canje(request.user, codigo, paciente_id)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/cupones/{codigo}/canjear", response=schemas.CuponValidarOut)
def canjear_cupon(request: HttpRequest, codigo: str, payload: schemas.CuponCanjearIn):
    """Canjea un cupón (marca como usado). Solo PACIENTE."""
    try:
        return services.canjear_cupon(request.user, int(payload.paciente_id), codigo)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/cupones/medico", response=schemas.CuponPageOut)
def listar_cupones_medico(request: HttpRequest, pagina: int = Query(1, ge=1), por_pagina: int = Query(20, ge=1, le=100), estado: Optional[str] = Query(None)):
    """Lista cupones asignados al médico. Solo MEDICO_TRATANTE."""
    if estado is not None and estado not in ESTADOS_CUPON_VALIDOS:
        raise ErrorDeDominio(
            f"Estado inválido '{estado}'. Valores permitidos: {', '.join(sorted(ESTADOS_CUPON_VALIDOS))}."
        )
    try:
        return services.listar_cupones_medico(request.user, pagina, por_pagina, estado=estado)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/cupones/gerente", response=schemas.CuponPageOut)
def listar_cupones_gerente(request: HttpRequest, pagina: int = Query(1, ge=1), por_pagina: int = Query(20, ge=1, le=100), estado: Optional[str] = Query(None)):
    """Lista cupones creados por el gerente. Solo GERENTE_MEDICO."""
    if estado is not None and estado not in ESTADOS_CUPON_VALIDOS:
        raise ErrorDeDominio(
            f"Estado inválido '{estado}'. Valores permitidos: {', '.join(sorted(ESTADOS_CUPON_VALIDOS))}."
        )
    try:
        return services.listar_cupones_gerente(request.user, pagina, por_pagina, estado=estado)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/cupones/paciente", response=Optional[schemas.CuponAsignadoOut])
def obtener_cupon_paciente(request: HttpRequest):
    """Obtiene el cupón asignado al paciente (estado 'paciente' y vigente). Solo PACIENTE."""
    try:
        return services.obtener_cupon_asignado_paciente(request.user)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/presupuestos/emitir", response=schemas.PresupuestoOut)
def emitir_presupuesto(request: HttpRequest, payload: schemas.EmitirPresupuestoIn):
    """Emite un presupuesto para un estudio. Solo ADMINISTRATIVO."""
    try:
        return services.emitir_presupuesto(request.user, payload)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/presupuestos/{id_estudio}", response=schemas.PresupuestoOut)
def obtener_presupuesto(request: HttpRequest, id_estudio: int):
    """Obtiene el presupuesto de un estudio. PACIENTE (dueño) o ADMINISTRATIVO."""
    try:
        result = services.obtener_presupuesto(request.user, id_estudio)
        # Habilitacion_completa se completa en el endpoint con la fuente de verdad.
        estudio = Estudio.objects.get(pk=id_estudio)
        result.habilitacion_completa = habilitacion_vigente(estudio)
        return result
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/presupuestos/{id_estudio}/plazo/renovacion", response=schemas.PresupuestoOut)
def renovar_plazo_pago(request: HttpRequest, id_estudio: int):
    """D-43: con el plazo de pago vencido, el Paciente dueño pide un plazo nuevo (una sola vez). 409 si no
    venció, si ya lo usó o si desistió; 404 si el Estudio no es suyo."""
    result = services.renovar_plazo_pago(request.user, id_estudio)
    result.habilitacion_completa = habilitacion_vigente(Estudio.objects.get(pk=id_estudio))
    return result


@router.post("/presupuestos/{id_estudio}/desistimiento", response=schemas.PresupuestoOut)
def desistir_estudio(request: HttpRequest, id_estudio: int):
    """D-43: con el plazo de pago vencido, el Paciente dueño desiste del Estudio. 409 si no venció o si ya
    desistió; 404 si el Estudio no es suyo."""
    result = services.desistir_estudio(request.user, id_estudio)
    result.habilitacion_completa = habilitacion_vigente(Estudio.objects.get(pk=id_estudio))
    return result


@router.get("/obras-sociales", response=schemas.ObraSocialPageOut)
def listar_obras_sociales(
    request: HttpRequest,
    buscar: Optional[str] = None,
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(20, ge=1, le=100),
):
    """Lista el catálogo de obras sociales (proxy a integración). PACIENTE o ADMINISTRATIVO."""
    try:
        return services.listar_obras_sociales_catalogo(request.user, buscar, pagina, por_pagina)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/solicitudes", response=schemas.SolicitudOutPaciente)
def crear_solicitud_endpoint(request: HttpRequest, payload: schemas.CrearSolicitudIn):
    """PACIENTE crea una solicitud de cobertura de obra social (D-31).
    Devuelve el esquema sin URLs de simulación (solo el Administrativo las ve)."""
    solicitud = services.crear_solicitud(
        request.user, payload.id_estudio, payload.id_obra_social, payload.numero_afiliado
    )
    return {
        "id_solicitud": solicitud.id_solicitud,
        "referencia_externa": solicitud.referencia_externa_id,
        "id_solicitud_externa": solicitud.id_solicitud_externa,
        "id_obra_social": solicitud.id_obra_social_id,
        "numero_afiliado": solicitud.numero_afiliado,
        "estado": solicitud.estado,
        "porcentaje_cobertura": solicitud.porcentaje_cobertura,
        "motivo_rechazo": solicitud.motivo_rechazo,
        "fecha_creacion": solicitud.fecha_creacion,
        "fecha_actualizacion": solicitud.fecha_actualizacion,
    }


@router.post("/solicitudes/{id_solicitud}/desistir", response=schemas.SolicitudOutPaciente)
def desistir_solicitud_endpoint(request: HttpRequest, id_solicitud: int):
    """PACIENTE desiste de una solicitud (cierre local, D-33).

    Devuelve SolicitudOutPaciente (sin url_autorizar ni url_rechazar).
    Errores: 403 rol, 404 inexistente, 403 no pertenece, 409 estado no desistible.
    """
    solicitud = services.desistir_solicitud(request.user, id_solicitud)
    return {
        "id_solicitud": solicitud.id_solicitud,
        "referencia_externa": solicitud.referencia_externa_id,
        "id_solicitud_externa": solicitud.id_solicitud_externa,
        "id_obra_social": solicitud.id_obra_social_id,
        "numero_afiliado": solicitud.numero_afiliado,
        "estado": solicitud.estado,
        "porcentaje_cobertura": solicitud.porcentaje_cobertura,
        "motivo_rechazo": solicitud.motivo_rechazo,
        "fecha_creacion": solicitud.fecha_creacion,
        "fecha_actualizacion": solicitud.fecha_actualizacion,
    }


@router.post("/solicitudes/{id_solicitud}/autorizar", response=schemas.SolicitudOut)
def autorizar_solicitud_endpoint(request: HttpRequest, id_solicitud: int, payload: schemas.AutorizarSolicitudIn):
    """ADMINISTRATIVO autoriza una solicitud pendiente o en_reclamo (D-25).

    Devuelve SolicitudOut (con url_autorizar y url_rechazar, solo el
    Administrativo las ve). Errores: 403 rol, 404 inexistente, 409 estado
    no pendiente (incluida desistida, P-56), 400 porcentaje inválido.
    """
    solicitud = services.autorizar_solicitud(request.user, id_solicitud, payload.porcentaje)
    return {
        "id_solicitud": solicitud.id_solicitud,
        "referencia_externa": solicitud.referencia_externa_id,
        "id_solicitud_externa": solicitud.id_solicitud_externa,
        "id_obra_social": solicitud.id_obra_social_id,
        "numero_afiliado": solicitud.numero_afiliado,
        "estado": solicitud.estado,
        "url_autorizar": solicitud.url_autorizar,
        "url_rechazar": solicitud.url_rechazar,
        "porcentaje_cobertura": solicitud.porcentaje_cobertura,
        "motivo_rechazo": solicitud.motivo_rechazo,
        "reclamo_cargado": bool(solicitud.archivo_demanda),
        "demanda_presentada_en": solicitud.demanda_presentada_en,
        "fecha_creacion": solicitud.fecha_creacion,
        "fecha_actualizacion": solicitud.fecha_actualizacion,
    }


@router.post("/solicitudes/{id_solicitud}/rechazar", response=schemas.SolicitudOut)
def rechazar_solicitud_endpoint(request: HttpRequest, id_solicitud: int, payload: schemas.RechazarSolicitudIn):
    """ADMINISTRATIVO rechaza una solicitud pendiente (D-25).

    Devuelve SolicitudOut (con url_autorizar y url_rechazar). El rechazo
    lleva motivo. Errores: 403 rol, 404 inexistente, 422 motivo vacío,
    409 estado no pendiente (incluida desistida, P-56).
    """
    solicitud = services.rechazar_solicitud(request.user, id_solicitud, payload.motivo)
    return {
        "id_solicitud": solicitud.id_solicitud,
        "referencia_externa": solicitud.referencia_externa_id,
        "id_solicitud_externa": solicitud.id_solicitud_externa,
        "id_obra_social": solicitud.id_obra_social_id,
        "numero_afiliado": solicitud.numero_afiliado,
        "estado": solicitud.estado,
        "url_autorizar": solicitud.url_autorizar,
        "url_rechazar": solicitud.url_rechazar,
        "porcentaje_cobertura": solicitud.porcentaje_cobertura,
        "motivo_rechazo": solicitud.motivo_rechazo,
        "reclamo_cargado": bool(solicitud.archivo_demanda),
        "demanda_presentada_en": solicitud.demanda_presentada_en,
        "fecha_creacion": solicitud.fecha_creacion,
        "fecha_actualizacion": solicitud.fecha_actualizacion,
    }


@router.post("/solicitudes/{id_solicitud}/reclamo", response=schemas.SolicitudOutPaciente)
def cargar_reclamo_endpoint(request: HttpRequest, id_solicitud: int,
                            archivo: UploadedFile = File(...)):
    """PACIENTE carga el PDF de un reclamo para una solicitud rechazada (D-20, P-61).

    Endpoint multipart con el PDF. `UploadedFile = File(...)` es el patrón
    correcto de Django Ninja: genera el schema OpenAPI y devuelve 422 cuando
    falta el archivo. El objeto UploadedFile real llega inyectado por Ninja;
    no es necesario leer request.FILES.
    Pasa la solicitud a en_reclamo y guarda el PDF. El Administrativo lo
    presenta después (POST /solicitudes/{id}/reclamo/presentar).
    Devuelve SolicitudOutPaciente (SIN ruta ni URL del archivo).
    Errores: 403 rol/no pertenece, 404 inexistente, 400 PDF inválido,
    409 estado no rechazado o ya existe otra solicitud activa del mismo estudio.
    """
    solicitud = services.cargar_reclamo(request.user, id_solicitud, archivo)
    return {
        "id_solicitud": solicitud.id_solicitud,
        "referencia_externa": solicitud.referencia_externa_id,
        "id_solicitud_externa": solicitud.id_solicitud_externa,
        "id_obra_social": solicitud.id_obra_social_id,
        "numero_afiliado": solicitud.numero_afiliado,
        "estado": solicitud.estado,
        "porcentaje_cobertura": solicitud.porcentaje_cobertura,
        "motivo_rechazo": solicitud.motivo_rechazo,
        "reclamo_cargado": bool(solicitud.archivo_demanda),
        "demanda_presentada_en": solicitud.demanda_presentada_en,
        "fecha_creacion": solicitud.fecha_creacion,
        "fecha_actualizacion": solicitud.fecha_actualizacion,
    }


@router.get("/solicitudes/{id_solicitud}/reclamo/archivo")
def descargar_reclamo_endpoint(request: HttpRequest, id_solicitud: int):
    """PACIENTE dueño o ADMINISTRATIVO descarga el PDF del reclamo (D-20, P-61).

    Endpoint sin cuerpo. Devuelve el PDF como attachment con nombre fijo
    ("reclamo.pdf") y cabecera X-Content-Type-Options: nosniff.
    Nunca expone la ruta interna ni la URL del archivo.
    Sin ruta pública de media: no se toca urls.py ni se agregan rutas MEDIA.
    Errores: 403 rol/no pertenece, 404 inexistente o sin archivo.
    """
    contenido = services.descargar_reclamo(request.user, id_solicitud)
    respuesta = HttpResponse(contenido, content_type="application/pdf")
    respuesta["Content-Disposition"] = 'attachment; filename="reclamo.pdf"'
    respuesta["X-Content-Type-Options"] = "nosniff"
    return respuesta


@router.post("/solicitudes/{id_solicitud}/reclamo/presentar", response=schemas.SolicitudOut)
def presentar_reclamo_endpoint(request: HttpRequest, id_solicitud: int):
    """ADMINISTRATIVO presenta el reclamo de una solicitud en en_reclamo (D-20, P-61).

    Endpoint sin cuerpo. Lee el archivo PDF guardado, lo presenta al módulo
    de obras sociales y registra demanda_presentada_en.
    Devuelve SolicitudOut (con url_autorizar y url_rechazar, igual que
    autorizar/rechazar), porque es un endpoint solo de Administrativo.
    Nunca expone la ruta ni URL del archivo.
    Errores: 403 rol/no pertenece, 404 inexistente, 409 estado no en_reclamo
    o demanda ya presentada o sin archivo.
    """
    solicitud = services.presentar_reclamo(request.user, id_solicitud)
    return {
        "id_solicitud": solicitud.id_solicitud,
        "referencia_externa": solicitud.referencia_externa_id,
        "id_solicitud_externa": solicitud.id_solicitud_externa,
        "id_obra_social": solicitud.id_obra_social_id,
        "numero_afiliado": solicitud.numero_afiliado,
        "estado": solicitud.estado,
        "url_autorizar": solicitud.url_autorizar,
        "url_rechazar": solicitud.url_rechazar,
        "porcentaje_cobertura": solicitud.porcentaje_cobertura,
        "motivo_rechazo": solicitud.motivo_rechazo,
        "demanda_presentada_en": solicitud.demanda_presentada_en,
        "fecha_creacion": solicitud.fecha_creacion,
        "fecha_actualizacion": solicitud.fecha_actualizacion,
    }


@router.get("/solicitudes", response=List[schemas.SolicitudOut])
def listar_solicitudes_endpoint(
    request: HttpRequest,
    estado: Optional[str] = Query(None, description="Filtrar por estado: pendiente, autorizada, rechazada, desistida, en_reclamo"),
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(20, ge=1, le=100),
):
    """ADMINISTRATIVO lista solicitudes con filtro opcional por estado.

    Uso principal: estado=en_reclamo para la tabla de reclamos pendientes de presentar.
    Solo ADMINISTRATIVO (rol por nombre persistido: id_rol.nombre == ADMINISTRATIVO).
    PACIENTE y Médico: 403.
    Paginación: pagina (>=1), por_pagina (1..100). Orden: -id_solicitud.
    Response: List[SolicitudOut] con reclamo_cargado y demanda_presentada_en; nunca la ruta del archivo.
    Errores: 403 rol, 400 ErrorDeDominio estado inválido.
    """
    solicitudes = services.listar_solicitudes(request.user, estado, pagina, por_pagina)
    return [
        {
            "id_solicitud": s.id_solicitud,
            "referencia_externa": s.referencia_externa_id,
            "id_solicitud_externa": s.id_solicitud_externa,
            "id_obra_social": s.id_obra_social_id,
            "numero_afiliado": s.numero_afiliado,
            "estado": s.estado,
            "url_autorizar": s.url_autorizar,
            "url_rechazar": s.url_rechazar,
            "porcentaje_cobertura": s.porcentaje_cobertura,
            "porcentaje_cobertura_defecto": s.id_obra_social.porcentaje_cobertura,
            "obra_social_nombre": s.id_obra_social.nombre,
            "motivo_rechazo": s.motivo_rechazo,
            "reclamo_cargado": bool(s.archivo_demanda),
            "demanda_presentada_en": s.demanda_presentada_en,
            "fecha_creacion": s.fecha_creacion,
            "fecha_actualizacion": s.fecha_actualizacion,
        }
        for s in solicitudes
    ]


@router.get("/solicitudes/estudio/{id_estudio}",
            response=Union[schemas.SolicitudOutPaciente, schemas.SolicitudOut])
def obtener_solicitud_estudio_endpoint(request: HttpRequest, id_estudio: int):
    """PACIENTE dueño o ADMINISTRATIVO consulta la solicitud vigente del Estudio.

    Ruta declarada al final del bloque /solicitudes, a propósito: 'estudio'
    es un literal y las demás rutas usan {id_solicitud} seguido de un
    literal ('/desistir', '/reclamo/archivo', ...), así que ninguna
    expresión captura a otra sin importar el orden.
    test_endpoint_rutas_no_se_tapan verifica la convivencia con las URLs
    hoy existentes (desistir, reclamo/archivo, reclamo/presentar); no
    cubre rutas futuras: si algún día se agrega un patrón con 2 segmentos
    tras /solicitudes, hay que reevaluar el orden. Ninja convierte {param}
    a <param> sin conversor de tipo.

    Response por rol, documentado en OpenAPI como anyOf de los dos schemas:
    el controller arma el schema según el rol decidido con el mismo
    mecanismo de descargar_reclamo, y ninja lo serializa a través de la
    Union.
    - ADMINISTRATIVO: SolicitudOut, con url_autorizar y url_rechazar.
    - PACIENTE: SolicitudOutPaciente, SIN url_autorizar ni url_rechazar,
      con reclamo_cargado y demanda_presentada_en.
    Nunca la ruta ni URL del archivo.
    Errores: 403 rol/no dueño/sin perfil de Paciente, 404 estudio
    inexistente o sin solicitudes.
    """
    solicitud = services.obtener_solicitud_estudio(request.user, id_estudio)
    datos = {
        "id_solicitud": solicitud.id_solicitud,
        "referencia_externa": solicitud.referencia_externa_id,
        "id_solicitud_externa": solicitud.id_solicitud_externa,
        "id_obra_social": solicitud.id_obra_social_id,
        "numero_afiliado": solicitud.numero_afiliado,
        "estado": solicitud.estado,
        "porcentaje_cobertura": solicitud.porcentaje_cobertura,
        "motivo_rechazo": solicitud.motivo_rechazo,
        "reclamo_cargado": bool(solicitud.archivo_demanda),
        "demanda_presentada_en": solicitud.demanda_presentada_en,
        "fecha_creacion": solicitud.fecha_creacion,
        "fecha_actualizacion": solicitud.fecha_actualizacion,
    }
    # Mismo mecanismo que descargar_reclamo y que el servicio: rol
    # persistido (id_rol.nombre) contra la constante, no la property
    # actor.rol ni la existencia del perfil.
    rol_nombre = getattr(getattr(request.user, 'id_rol', None), 'nombre', None)
    if rol_nombre == ADMINISTRATIVO:
        datos["url_autorizar"] = solicitud.url_autorizar
        datos["url_rechazar"] = solicitud.url_rechazar
        return schemas.SolicitudOut(**datos)
    return schemas.SolicitudOutPaciente(**datos)


@router.post("/autorizaciones", response=schemas.AutorizacionOut)
def registrar_decision_autorizacion(request: HttpRequest, payload: schemas.AutorizacionIn):
    """Registra la decisión de obra social (Autorizada/Rechazada). Solo ADMINISTRATIVO."""
    try:
        return services.registrar_decision_autorizacion(request.user, payload)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/autorizaciones", response=List[schemas.AutorizacionOut])
def listar_autorizaciones(request: HttpRequest, id_estudio: Optional[int] = None):
    """Lista las autorizaciones registradas. Solo ADMINISTRATIVO."""
    try:
        return services.listar_autorizaciones(request.user, id_estudio)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/autorizaciones/estudios", response=List[schemas.EstudioConDecisionesOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)
def listar_estudios_con_decisiones_endpoint(request: HttpRequest):
    """Estudios con sus decisiones de autorización, una fila por estudio.

    Solo ADMINISTRATIVO. Paginación por estudio en el servidor.
    No incluye estudios sin decisiones.
    """
    return services.listar_estudios_con_decisiones(request.user)


# ==================== PAGOS ====================

@router.post("/pagos", response=schemas.PagoOut)
def registrar_pago_particular(request: HttpRequest, payload: schemas.PagoIn):
    """Registra un pago particular simulado (V04, ESC-12).
    Si viene cupon_codigo, valida y canjea en la misma transacción (ESC-59, ESC-60).
    """
    try:
        return services.registrar_pago_particular(request.user, payload)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/pagos/{pago_id}/aplicar-cupon", response=schemas.PagoOut)
def aplicar_cupon_a_pago(request: HttpRequest, pago_id: int, payload: schemas.PagoConCuponIn):
    """Aplica un cupón a un pago existente (auxiliar si el pago se creó sin cupón).
    Solo PACIENTE. CT-07: un pago admite un solo cupón (OneToOne).
    """
    try:
        return services.aplicar_cupon_a_pago(request.user, pago_id, payload.cupon_codigo)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/pagos/estudio/{estudio_id}", response=List[schemas.PagoOut])
def obtener_pagos_estudio(request: HttpRequest, estudio_id: int):
    """Lista todos los pagos de un estudio. PACIENTE (dueño) o ADMINISTRATIVO."""
    try:
        return services.obtener_pagos_estudio(request.user, estudio_id)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/pagos/mis-pagos", response=List[schemas.PagoOut])
def obtener_pagos_paciente(request: HttpRequest, estudio_id: int = None):
    """Lista todos los pagos del paciente autenticado, opcionalmente filtrado por estudio.
    PACIENTE o ADMINISTRATIVO."""
    try:
        return services.obtener_pagos_paciente(request.user, estudio_id)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.get("/pagos/{id_pago}/comprobante-arca", response=schemas.ComprobanteARCAOut)
def obtener_comprobante_arca(request: HttpRequest, id_pago: int):
    """Obtiene el comprobante ARCA de un pago. PACIENTE dueño o ADMINISTRATIVO."""
    from .models import Pago, ComprobanteARCA
    from estudios.models import Estudio
    from pacientes.models import Paciente
    from usuarios.roles import ADMINISTRATIVO
    # Verificar permiso básico
    try:
        pago = Pago.objects.select_related('id_estudio', 'comprobante_arca').get(id_pago=id_pago)
    except Pago.DoesNotExist:
        raise RecursoNoEncontrado("Pago no encontrado.")
    estudio = pago.id_estudio
    if request.user.rol.nombre != ADMINISTRATIVO:
        try:
            paciente = Paciente.objects.get(id_usuario=request.user)
            if estudio.id_paciente_id != paciente.id_paciente:
                raise PermisoDenegado("No tiene acceso a este pago.")
        except Paciente.DoesNotExist:
            raise PermisoDenegado("Usuario sin perfil de paciente.")
    comprobante = pago.comprobante_arca
    if not comprobante:
        raise RecursoNoEncontrado("Comprobante ARCA no encontrado.")
    from .services import _serializar_comprobante_arca
    return _serializar_comprobante_arca(comprobante, estudio)


@router.post("/pagos/{id_pago}/comprobante-arca/reintentar", response={200: dict})
def reintentar_comprobante_arca(request: HttpRequest, id_pago: int):
    """Reintenta emisión de comprobante ARCA. Solo ADMINISTRATIVO."""
    from usuarios.roles import ADMINISTRATIVO
    if request.user.rol.nombre != ADMINISTRATIVO:
        raise PermisoDenegado("Solo administrativo.")
    from .models import Pago
    try:
        pago = Pago.objects.select_for_update().get(id_pago=id_pago)
    except Pago.DoesNotExist:
        raise RecursoNoEncontrado("Pago no encontrado.")
    from .services_facturacion import emitir_comprobante_pago
    try:
        emitir_comprobante_pago(pago)
        return {'ok': True, 'message': 'Reintento ejecutado'}
    except Exception as e:
        raise ErrorDeDominio(f'Error al reintentar: {e}')


@router.get("/registros-financieros/{estudio_id}", response=schemas.RegistroFinancieroOut)
def obtener_registro_financiero(request: HttpRequest, estudio_id: int):
    """Obtiene el registro financiero de un estudio. Solo ADMINISTRATIVO."""
    try:
        return services.obtener_registro_financiero(request.user, estudio_id)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@router.post("/pagos/mercadopago/preferencia", response=schemas.MPPreferenciaOut)
def crear_preferencia_mp(request: HttpRequest, payload: schemas.MPPreferenciaIn):
    from .services_mercadopago import crear_preferencia_mp as svc
    try:
        return svc(request.user, payload)
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e


@webhook_router.post("/pagos/mercadopago/webhook")
def webhook_mp(request: HttpRequest):
    # público, sin auth ni CSRF
    from .services_mercadopago import procesar_webhook_mp
    from config.errores import ErrorDeDominio
    import json
    # Soportar notificaciones legacy/ IPN con query params
    raw_body = request.body
    if not raw_body:
        # Intentar leer de query params ?id=...&topic=payment o ?data.id=...
        qs = request.GET
        payment_id = qs.get('id') or qs.get('data.id')
        topic = qs.get('topic') or qs.get('type')
        if payment_id:
            payload_dict = {
                'id': f'legacy-{payment_id}',
                'type': topic or 'payment',
                'data': {'id': payment_id}
            }
            raw_body = json.dumps(payload_dict).encode('utf-8')
    signature = request.headers.get('x-signature', '')
    try:
        procesar_webhook_mp(raw_body, signature, request.headers.get('x-request-id', ''),
                            request.GET.get('data.id', ''))
    except ErrorDeDominio:
        # Firma inválida - retornar 200 para que MP no reintente (según especificación)
        pass
    except Exception:
        import logging
        logging.getLogger('gestion_economica.mp').exception('Error procesando webhook de Mercado Pago')
    return {"received": True}


@webhook_router.get("/pagos/mercadopago/retorno")
def retorno_mp(request: HttpRequest):
    """Puente público de retorno de Mercado Pago (cuando las back_urls son https públicas): solo redirige al
    frontend con los mismos parámetros. No confirma pagos: lo hace el Paciente autenticado con
    POST /pagos/mercadopago/confirmar-retorno al llegar a la pantalla."""
    from django.conf import settings
    from django.http import HttpResponseRedirect
    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
    base = f'{frontend_url.rstrip("/")}/paciente/presupuesto'
    query_string = request.META.get('QUERY_STRING', '')
    return HttpResponseRedirect(f'{base}?{query_string}' if query_string else base)


@router.post("/pagos/mercadopago/confirmar-retorno", response={200: dict})
def confirmar_retorno_mp(request: HttpRequest, payload: schemas.MPConfirmarRetornoIn):
    from .services_mercadopago import confirmar_retorno_mp as svc_confirm
    try:
        return svc_confirm(request.user, payload.model_dump())
    except (ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado) as e:
        raise e
