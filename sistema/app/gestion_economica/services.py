"""Servicios de gestión económica: presupuestos, obras sociales, autorizaciones, cupones."""
import logging
import os
from datetime import datetime, time, timedelta
from decimal import Decimal
from typing import Optional
from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction, models
from django.utils import timezone
from uuid import uuid4
from zoneinfo import ZoneInfo
import types

from config.errores import (ConflictoDeDominio, DatosInvalidos, ErrorDeDominio,
                            IntegracionNoDisponible, RecursoNoEncontrado,
                            PermisoDenegado)
from usuarios.services import requiere_rol
from usuarios.roles import ADMINISTRATIVO, PACIENTE, MEDICO_TRATANTE, GERENTE_MEDICO
from estudios.models import Estudio
from estudios.estados import EstadoEstudio
from .models import (Presupuesto, Autorizacion, ObraSocial, RegistroFinanciero,
                     Cupon, Pago, ComprobanteARCA, Solicitud, SolicitudEstado)
from . import schemas
from .integridad import _registrar_cobertura
from pacientes.models import Paciente
from integraciones import obtener_cliente

logger = logging.getLogger("gestion_economica")

# Estados del Estudio en los que se permite pagar (tarjeta, cupón o Mercado Pago).
# Fuente única para los tres chequeos de estado para pagar:
# registrar_pago_particular, _estudio_pagable_del_paciente y _aprobar_pago_mp.
ESTADOS_PAGABLES = (
    EstadoEstudio.CREADO,
    EstadoEstudio.POR_PAGAR,
    EstadoEstudio.PENDIENTE_AUTORIZACION,
)


def _elegir_modalidad(estudio, destino) -> None:
    """E01 I1-I2 / ESC-11 / ESC-13: el Estudio sale de Creado al elegir modalidad (Por pagar o Pendiente de
    autorización). No hay un paso propio de elección: la marca el Pago registrado o la Solicitud creada (decisión
    del usuario del 2026-12-14). Desde cualquier otro estado no cambia nada. El llamador bloquea el Estudio."""
    if estudio.estado != EstadoEstudio.CREADO:
        return
    from estudios.services import _transicionar_estudio
    _transicionar_estudio(id_estudio=estudio.pk, estado_esperado=EstadoEstudio.CREADO, destino=destino)
    estudio.estado = destino


@transaction.atomic
def emitir_presupuesto(actor, payload) -> types.SimpleNamespace:
    """Emite un presupuesto para un estudio. Solo ADMINISTRATIVO."""
    requiere_rol(actor, ADMINISTRATIVO)

    try:
        estudio = Estudio.objects.select_for_update().get(pk=payload.id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio no encontrado.") from exc

    # Validar estado: Creado, Por pagar o Pendiente de autorización (re-emisión)
    if estudio.estado not in [EstadoEstudio.CREADO, EstadoEstudio.POR_PAGAR, EstadoEstudio.PENDIENTE_AUTORIZACION]:
        raise ErrorDeDominio("El estudio no está en un estado que permita emitir presupuesto.")

    # Calcular importe
    base_usd = Decimal("500")
    adicional_por_gen = Decimal("30")
    cantidad_adicionales = max(0, payload.cantidad_genes_adicionales)
    total = base_usd + (adicional_por_gen * cantidad_adicionales)

    # Crear o actualizar presupuesto (un estudio puede tener un solo presupuesto vigente)
    presupuesto, created = Presupuesto.objects.update_or_create(
        id_estudio=estudio,
        defaults={
            "importe": total,
        },
    )

    # V03/D-13: el Administrativo emite el Presupuesto pero no cambia la solicitud del Médico.
    estudio.modalidad_economica = "particular"
    estudio.save(update_fields=["modalidad_economica", "fecha_actualizacion"])

    # Construir respuesta que coincide con PresupuestoOut.
    # Los campos de habilitación van en None en la emisión; se completan en el endpoint de lectura.
    data = {
        "id_presupuesto": presupuesto.id_presupuesto,
        "importe": presupuesto.importe,
        "estudio_base_usd": 500,
        "genes_adicionales_usd": 30,
        "cantidad_genes_adicionales": cantidad_adicionales,
        "hallazgos_secundarios_registrados": estudio.solicita_hallazgos_secundarios,
        "total_usd": total,
        "id_estudio": estudio.id_estudio,
        "fecha_creacion": presupuesto.fecha_creacion,
        "fecha_actualizacion": presupuesto.fecha_actualizacion,
        "habilitacion_completa": None,
        "porcentaje_cobertura": None,
        "saldo_a_pagar": None,
    }
    return types.SimpleNamespace(**data)


def obtener_presupuesto(actor, id_estudio: int) -> types.SimpleNamespace:
    """Obtiene el presupuesto de un estudio. PACIENTE (dueño) o ADMINISTRATIVO."""
    requiere_rol(actor, PACIENTE, ADMINISTRATIVO)

    try:
        estudio = Estudio.objects.get(pk=id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio no encontrado.") from exc

    # Verificar pertenencia para PACIENTE
    if actor.rol == 'paciente':
        try:
            from pacientes.models import Paciente
            paciente = Paciente.objects.get(id_usuario=actor)
            if estudio.id_paciente_id != paciente.id_paciente:
                raise PermisoDenegado("No tiene acceso a este estudio.")
        except Paciente.DoesNotExist as exc:
            raise PermisoDenegado("Usuario sin perfil de paciente asociado.") from exc

    try:
        presupuesto = Presupuesto.objects.get(id_estudio=estudio)
    except Presupuesto.DoesNotExist as exc:
        raise RecursoNoEncontrado("Presupuesto no emitido para este estudio.") from exc

    # Calcular cantidad genes adicionales a partir del importe
    base_usd = Decimal("500")
    adicional_por_gen = Decimal("30")
    importe = Decimal(presupuesto.importe)
    cantidad_genes_adicionales = int((importe - base_usd) / adicional_por_gen) if importe >= base_usd else 0

    # saldo_a_pagar = bruto x (1 - pct/100), antes del cupón, con 2 decimales.
    # Mismo modo de redondeo que commit 8-3 (registrar_pago_particular / preferencia MP).
    pct = porcentaje_cobertura_estudio(estudio.id_estudio)
    importe_bruto = Decimal(importe)
    if pct is None:
        saldo_a_pagar = importe_bruto.quantize(Decimal("0.01"))
    elif pct >= 100:
        saldo_a_pagar = Decimal("0.00")
    else:
        saldo_a_pagar = (importe_bruto * (Decimal("1") - pct / Decimal("100"))).quantize(Decimal("0.01"))

    # D-40: el plazo lo calcula el backend; null = no corre plazo
    # (habilitado, solicitud en curso o sin presupuesto).
    plazo = calcular_plazo_pago(estudio)
    # D-43: la primera lectura después del vencimiento avisa al Paciente (también lo hace avisar_plazos_vencidos).
    # Un error inesperado del aviso no hace fallar la lectura.
    try:
        avisar_plazo_vencido(estudio, plazo)
    except Exception:
        logger.exception("No se pudo emitir el aviso de plazo vencido del estudio %s.", estudio.pk)

    data = {
        "id_presupuesto": presupuesto.id_presupuesto,
        "importe": importe,
        "estudio_base_usd": 500,
        "genes_adicionales_usd": 30,
        "cantidad_genes_adicionales": cantidad_genes_adicionales,
        "hallazgos_secundarios_registrados": bool(estudio.solicita_hallazgos_secundarios),
        "total_usd": importe,
        "id_estudio": estudio.id_estudio,
        "fecha_creacion": presupuesto.fecha_creacion,
        "fecha_actualizacion": presupuesto.fecha_actualizacion,
        "porcentaje_cobertura": pct,
        "saldo_a_pagar": saldo_a_pagar,
        "vence_en": plazo.vence_en,
        "vencido": plazo.vencido,
        "puede_renovar_plazo": plazo.puede_renovar,
        "plazo_renovado": plazo.renovado,
        "desistido": plazo.desistido,
        "fecha_desistimiento": plazo.fecha_desistimiento,
    }
    return types.SimpleNamespace(**data)


def listar_obras_sociales_catalogo(actor, buscar: str = None, pagina: int = 1, por_pagina: int = 20):
    """Lista el catálogo de obras sociales desde la integración. PACIENTE o ADMINISTRATIVO."""
    requiere_rol(actor, PACIENTE, ADMINISTRATIVO)

    from integraciones import obtener_cliente
    cliente = obtener_cliente("obras_sociales")
    resultado = cliente.listar_obras_sociales(buscar=buscar, pagina=pagina, por_pagina=por_pagina)

    # Mapear a formato de salida
    items = [
        {
            "id": o.id,
            "rnos_codigo": o.rnos_codigo,
            "nombre": o.nombre,
            "sigla": o.sigla,
            "porcentaje_cobertura_informado": o.porcentaje_cobertura_informado,
            "simulado": resultado.simulado,
        }
        for o in resultado.obras_sociales
    ]

    return {
        "items": items,
        "count": resultado.total or len(items),
        "page": resultado.pagina,
        "page_size": resultado.por_pagina,
    }


def _registrar_decision_autorizacion_interno(
    id_estudio: int,
    id_obra_social: int,
    resultado: str,
    *,
    motivo: str = None,
    porcentaje_cobertura: Decimal = None,
    solicitud: Optional[Solicitud] = None,
    avisar: bool = True,
):
    """Escribe SOLO Autorizacion, estudio.id_obra_social / modalidad_economica
    y RegistroFinanciero (_registrar_cobertura). No recibe actor ni toca
    Solicitud. El caller ya debe tener el lock del Estudio (select_for_update)
    dentro de la misma transacción.

    Se usa tanto por el flujo viejo (registrar_decision_autorizacion) como por
    el flujo nuevo (autorizar_solicitud / rechazar_solicitud de Solicitud).
    `solicitud` es opcional: el flujo viejo no la pasa y la Autorizacion
    queda con id_solicitud NULL.
    `avisar=False` solo lo usa el seed de la demo para decisiones históricas, que no deben avisarse hoy (CT).
    """
    try:
        obra_social = ObraSocial.objects.get(pk=id_obra_social)
    except ObraSocial.DoesNotExist as exc:
        raise RecursoNoEncontrado("Obra social no encontrada.") from exc

    if resultado not in ["Autorizada", "Rechazada"]:
        raise ErrorDeDominio("Resultado inválido. Debe ser 'Autorizada' o 'Rechazada'.")

    # D-35: exclusividad Pago XOR Autorizada. No se puede autorizar si ya hay un Pago.
    if resultado == "Autorizada" and Pago.objects.filter(id_estudio_id=id_estudio).exists():
        raise ConflictoDeDominio(
            "No se puede autorizar la obra social: el estudio ya tiene un pago registrado."
        )

    autorizacion = Autorizacion.objects.create(
        id_estudio_id=id_estudio,
        resultado=resultado,
        id_solicitud=solicitud,
        # Congelar al momento de decidir: la Solicitud vinculada puede cambiar
        # después (al autorizar se borra el motivo y se pone el porcentaje).
        porcentaje_cobertura=porcentaje_cobertura if resultado == "Autorizada" else None,
        motivo_rechazo=motivo if resultado == "Rechazada" else None,
    )

    estudio = Estudio.objects.get(pk=id_estudio)
    _elegir_modalidad(estudio, EstadoEstudio.PENDIENTE_AUTORIZACION)

    if resultado == "Autorizada":
        estudio.id_obra_social = obra_social
        estudio.modalidad_economica = "obra_social"
        estudio.save(update_fields=["id_obra_social", "modalidad_economica", "fecha_actualizacion"])

        _registrar_cobertura(autorizacion.id_autorizacion)
        if avisar:
            _avisar_autorizacion(estudio, autorizacion)

    return autorizacion


def _avisar_autorizacion(estudio, autorizacion, clave=None):
    """O27 I7 / O41 I6 / ESC-14 ep. 8: avisa al Paciente (y en copia al Tutor del menor, D-50) que la obra social
    autorizó el estudio, después del commit. El próximo paso sale de D-36/D-38: con saldo, pagarlo; con cobertura
    total, reservar el turno. Sin porcentaje (flujo viejo, P-57) cuenta como cobertura total (D-38); sin
    Presupuesto remite a esa pantalla. El rechazo no se avisa: no está documentado (O27, O41, D-25, D-34)."""
    from notificaciones import catalogo
    from notificaciones.services import avisar
    # Sin porcentaje (flujo viejo) la autorización cuenta como cobertura total (D-38).
    porcentaje = autorizacion.porcentaje_cobertura if autorizacion.porcentaje_cobertura is not None else Decimal("100")
    saldo = None
    presupuesto = Presupuesto.objects.filter(id_estudio=estudio).first()
    if presupuesto is not None:
        saldo = max(Decimal("0"), presupuesto.importe * (Decimal("100") - Decimal(porcentaje)) / Decimal("100"))
        saldo = saldo.quantize(Decimal("0.01"))
    paciente = estudio.id_paciente
    copias = catalogo.copias_tutor(paciente)
    asunto, mensaje = catalogo.autorizacion_os(estudio, porcentaje=porcentaje, saldo=saldo)
    transaction.on_commit(lambda: avisar(
        evento=catalogo.AUTORIZACION_OS, usuarios=[paciente.id_usuario], asunto=asunto,
        mensaje=catalogo.con_nota_tutor(mensaje, copias), clave=clave or f"autorizacion-{autorizacion.id_autorizacion}",
        estudio=estudio, correos_adicionales=copias,
    ), robust=True)


@transaction.atomic
def registrar_decision_autorizacion(actor, payload):
    """Registra la decisión de obra social (Autorizada/Rechazada). Solo ADMINISTRATIVO.

    Wrapper del flujo viejo: valida rol y estado del Estudio, bloquea el
    Estudio y delega las escrituras en _registrar_decision_autorizacion_interno.
    Su comportamiento no cambia (sus tests siguen en verde sin modificarse).
    """
    requiere_rol(actor, ADMINISTRATIVO)

    try:
        estudio = Estudio.objects.select_for_update().get(pk=payload.id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio no encontrado.") from exc

    # Validar estado: Creado o Pendiente de autorización
    if estudio.estado not in [EstadoEstudio.CREADO, EstadoEstudio.PENDIENTE_AUTORIZACION]:
        raise ErrorDeDominio("El estudio no está en un estado que permita registrar autorización.")
    # D-43: una Autorizada sobre un Estudio desistido lo reactivaría.
    if estudio_desistido(estudio.id_estudio):
        raise ConflictoDeDominio("El Paciente desistió de este estudio: no se puede registrar la autorización.")

    return _registrar_decision_autorizacion_interno(
        estudio.id_estudio,
        payload.id_obra_social,
        payload.resultado,
    )


def listar_autorizaciones(actor, id_estudio: int = None):
    """Lista las autorizaciones registradas. ADMINISTRATIVO o PACIENTE (propio estudio)."""
    from usuarios.roles import PACIENTE as ROL_PACIENTE
    requiere_rol(actor, ADMINISTRATIVO, PACIENTE)

    if actor.rol == 'paciente':
        # PACIENTE solo puede consultar sus propios estudios
        if not id_estudio:
            return []
        try:
            estudio = Estudio.objects.get(pk=id_estudio)
        except Estudio.DoesNotExist:
            raise RecursoNoEncontrado("Estudio no encontrado.")
        try:
            from pacientes.models import Paciente
            paciente = Paciente.objects.get(id_usuario=actor)
            if estudio.id_paciente_id != paciente.id_paciente:
                raise PermisoDenegado("No tiene acceso a este estudio.")
        except Paciente.DoesNotExist:
            raise PermisoDenegado("Usuario sin perfil de paciente asociado.")

    queryset = Autorizacion.objects.select_related("id_estudio").order_by("-fecha_creacion")
    if id_estudio:
        queryset = queryset.filter(id_estudio=id_estudio)

    result = []
    for a in queryset:
        result.append({
            'id_autorizacion': a.id_autorizacion,
            'resultado': a.resultado,
            'id_estudio': a.id_estudio_id,
            'id_obra_social': None,  # Autorizacion no tiene id_obra_social
            'fecha_creacion': a.fecha_creacion,
            'fecha_actualizacion': a.fecha_actualizacion,
        })
    return result


def porcentaje_cobertura_estudio(id_estudio: int) -> Optional[Decimal]:
    """Devuelve el % de cobertura de obra social del estudio, o None si no hay Autorizada.

    Opción A (commit 8-2b):
    - None si no existe Autorizacion con resultado 'Autorizada'.
    - Si hay Solicitud del estudio en estado 'autorizada' (la más reciente), devuelve
      su porcentaje_cobertura; si es NULL, 100.
    - Si hay Autorizada pero ninguna Solicitud autorizada (flujo viejo), devuelve 100.
    Cobertura total = 100.
    """
    tiene_autorizada = Autorizacion.objects.filter(
        id_estudio_id=id_estudio, resultado=Autorizacion.Resultado.AUTORIZADA
    ).exists()
    if not tiene_autorizada:
        return None
    solicitud = (Solicitud.objects
                 .filter(referencia_externa_id=id_estudio,
                         estado=SolicitudEstado.AUTORIZADA)
                 .order_by('-id_solicitud')
                 .first())
    if solicitud is not None:
        if solicitud.porcentaje_cobertura is not None:
            return Decimal(solicitud.porcentaje_cobertura)
        return Decimal("100")
    # Flujo viejo: Autorizada sin Solicitud -> cobertura total por compatibilidad.
    return Decimal("100")


def listar_estudios_con_decisiones(actor):
    """Lista estudios con decisiones de autorización, para paginación en servidor.

    Solo ADMINISTRATIVO. Devuelve una fila por estudio con su decisión más
    reciente y el recorrido completo de decisiones.

    El vínculo Autorizacion.id_solicitud es opcional: decisiones anteriores a
    este cambio (flujo viejo) tienen id_solicitud NULL y su obra_social_nombre
    devuelve None. El porcentaje y el motivo de rechazo se leen de la propia
    Autorizacion (congelados al momento de decidir), no de la Solicitud
    vinculada, porque ésta cambia con el tiempo (al autorizar se borra el
    motivo y se pone el porcentaje).
    """
    requiere_rol(actor, ADMINISTRATIVO)

    queryset = (
        Estudio.objects
        .annotate(ultima=models.Max('autorizacion__fecha_creacion'))
        .filter(ultima__isnull=False)
        .order_by('-ultima', '-id_estudio')
        .prefetch_related(
            models.Prefetch(
                'autorizacion_set',
                queryset=(
                    Autorizacion.objects
                    .select_related('id_solicitud__id_obra_social')
                    .order_by('-fecha_creacion', '-id_autorizacion')
                ),
                to_attr='decisiones',
            )
        )
    )

    resultado = []
    for estudio in queryset:
        decisiones = []
        for autorizacion in estudio.decisiones:
            solicitud = autorizacion.id_solicitud  # Solicitud o None
            decisiones.append(schemas.DecisionOut(
                id_autorizacion=autorizacion.id_autorizacion,
                resultado=autorizacion.resultado,
                fecha_creacion=autorizacion.fecha_creacion,
                obra_social_nombre=(
                    solicitud.id_obra_social.nombre
                    if solicitud and solicitud.id_obra_social_id
                    else None
                ),
                porcentaje_cobertura=autorizacion.porcentaje_cobertura,
                motivo_rechazo=autorizacion.motivo_rechazo,
            ))
        primera = decisiones[0]
        resultado.append(schemas.EstudioConDecisionesOut(
            id_estudio=estudio.id_estudio,
            ultima_decision=primera.resultado,
            ultima_decision_fecha=primera.fecha_creacion,
            obra_social_nombre=primera.obra_social_nombre,
            decisiones=decisiones,
        ))
    return resultado


# ==================== CUPONES ====================

@transaction.atomic
def crear_cupones_gerencia(actor, payload) -> list:
    """Crea un lote de cupones por el Gerente. Solo GERENTE_MEDICO."""
    requiere_rol(actor, GERENTE_MEDICO)

    # Validar que el gerente_id coincida con el actor (CT: gerente_id = ID interno)
    if str(actor.id_usuario) != payload.gerente_id:
        raise PermisoDenegado("El gerente solo puede crear cupones para sí mismo.")

    medico_pk = None
    if getattr(payload, 'medico_id', None):
        from usuarios.models import Usuario
        medico_pk = _id_numerico(payload.medico_id)
        if not medico_pk or not Usuario.objects.filter(pk=medico_pk, id_rol__nombre=MEDICO_TRATANTE).exists():
            raise RecursoNoEncontrado("El médico tratante indicado no existe.")

    from integraciones import obtener_cliente
    cliente = obtener_cliente("vouchers")
    cupones_externos = cliente.generar_lote(payload.gerente_id, payload.cantidad, payload.porcentaje_descuento)

    # Persistir localmente
    cupones_creados = []
    for ce in cupones_externos:
        # Supabase solo devuelve codigo_cupon y porcentaje; fecha_vencimiento puede venir None.
        porcentaje = ce.porcentaje if ce.porcentaje is not None else Decimal("0")
        fecha_venc = ce.fecha_vencimiento or (timezone.now() + timedelta(days=30))
        if timezone.is_naive(fecha_venc):
            fecha_venc = timezone.make_aware(fecha_venc)
        cupon = Cupon.objects.create(
            codigo=ce.codigo,
            porcentaje_descuento=porcentaje,
            id_usuario=actor,
            estado="disponible",
            fecha_vencimiento=fecha_venc,
        )
        # Si se indicó médico, asignar el cupón a ese médico (local + API externa)
        if medico_pk:
            resultado = cliente.asignar_a_medico(payload.gerente_id, str(medico_pk), ce.codigo)
            if not resultado.valido:
                raise ErrorDeDominio(resultado.motivo or "Error al asignar cupón a médico en API externa.")
            cupon.estado = "medico"
            cupon.id_medico_id = medico_pk
            cupon.save(update_fields=["estado", "id_medico", "fecha_actualizacion"])
        cupones_creados.append(cupon)

    return cupones_creados


@transaction.atomic
def asignar_cupon_a_medico(actor, codigo: str, payload) -> dict:
    """Asigna un cupón a un médico. Solo GERENTE_MEDICO."""
    requiere_rol(actor, GERENTE_MEDICO)

    if str(actor.id_usuario) != payload.gerente_id:
        raise PermisoDenegado("El gerente solo puede asignar sus propios cupones.")

    try:
        cupon = Cupon.objects.select_for_update().get(codigo=codigo)
    except Cupon.DoesNotExist as exc:
        raise RecursoNoEncontrado("Cupón no encontrado.") from exc

    # Validar estado y pertenencia
    if cupon.estado != "disponible":
        raise ErrorDeDominio(f"El cupón no está disponible (estado: {cupon.estado}).")
    if cupon.id_usuario_id != actor.id_usuario:
        raise PermisoDenegado("El cupón no pertenece a este gerente.")
    # D-19: se asigna a un Médico tratante registrado.
    from usuarios.models import Usuario
    medico_pk = _id_numerico(payload.medico_id)
    if not medico_pk or not Usuario.objects.filter(pk=medico_pk, id_rol__nombre=MEDICO_TRATANTE).exists():
        raise RecursoNoEncontrado("El médico tratante indicado no existe.")

    from integraciones import obtener_cliente
    cliente = obtener_cliente("vouchers")
    resultado = cliente.asignar_a_medico(payload.gerente_id, payload.medico_id, codigo)

    if not resultado.valido:
        raise ErrorDeDominio(resultado.motivo or "Error al asignar cupón a médico.")

    # Actualizar local
    cupon.estado = "medico"
    cupon.id_medico_id = medico_pk
    cupon.save(update_fields=["estado", "id_medico", "fecha_actualizacion"])

    return {"codigo": codigo, "valido": True, "estado_nuevo": "medico"}


@transaction.atomic
def asignar_cupon_a_paciente(actor, codigo: str, payload) -> dict:
    """Asigna un cupón a un paciente. Solo MEDICO_TRATANTE."""
    requiere_rol(actor, MEDICO_TRATANTE)

    if str(actor.id_usuario) != payload.medico_id:
        raise PermisoDenegado("El médico solo puede asignar sus propios cupones.")

    try:
        cupon = Cupon.objects.select_for_update().get(codigo=codigo)
    except Cupon.DoesNotExist as exc:
        raise RecursoNoEncontrado("Cupón no encontrado.") from exc

    # Validar estado y pertenencia
    if cupon.estado != "medico":
        raise ErrorDeDominio(f"El cupón no está asignado a médico (estado: {cupon.estado}).")
    if cupon.id_medico_id != actor.id_usuario:
        raise PermisoDenegado("El cupón no está asignado a este médico.")
    # Mismo alcance D-32 que GET /api/pacientes: propios por id_medico_alta o con Estudios del Médico.
    from pacientes.services import pacientes_visibles
    paciente_pk = _id_numerico(payload.paciente_id)
    if not paciente_pk or not pacientes_visibles(actor).filter(pk=paciente_pk).exists():
        raise RecursoNoEncontrado("El paciente indicado no existe.")

    from integraciones import obtener_cliente
    cliente = obtener_cliente("vouchers")
    resultado = cliente.asignar_a_paciente(payload.medico_id, payload.paciente_id, codigo)

    if not resultado.valido:  # stub; el cliente HTTP levanta el 409/404 de la API con su mensaje
        raise ErrorDeDominio(resultado.motivo or "Error al asignar cupón a paciente.")

    # Actualizar local
    cupon.estado = "paciente"
    cupon.id_paciente_id = paciente_pk
    cupon.save(update_fields=["estado", "id_paciente", "fecha_actualizacion"])

    return {"codigo": codigo, "valido": True, "estado_nuevo": "paciente"}


def validar_cupon_para_canje(actor, codigo: str, paciente_id: int = None) -> dict:
    """Valida un cupón para canje (verifica vigencia, estado, pertenencia)."""
    requiere_rol(actor, PACIENTE, MEDICO_TRATANTE)

    try:
        cupon = Cupon.objects.get(codigo=codigo)
    except Cupon.DoesNotExist as exc:
        raise RecursoNoEncontrado("Cupón no encontrado.") from exc

    # Determinar paciente_id
    if paciente_id is None:
        if actor.rol == 'paciente':
            from pacientes.models import Paciente
            try:
                paciente = Paciente.objects.get(id_usuario=actor)
                paciente_id = paciente.id_paciente
            except Paciente.DoesNotExist as exc:
                raise PermisoDenegado("Usuario sin perfil de paciente.") from exc
        else:
            raise ErrorDeDominio("Debe proporcionar paciente_id.")

    # Validar pertenencia
    if cupon.id_paciente_id != paciente_id:
        raise PermisoDenegado("El cupón no pertenece a este paciente.")

    # Validar estado
    if cupon.estado != "paciente":
        raise ErrorDeDominio(f"El cupón no está en estado válido para canje (estado: {cupon.estado}).")

    # Validar vigencia
    from django.utils import timezone
    if cupon.fecha_vencimiento < timezone.now():
        raise ErrorDeDominio("El cupón ha vencido.")

    # ESC-58 ep. 2–4: además del reflejo local, El sistema consulta la vigencia al Módulo de cupones (fuente del
    # estado del cupón) e informa su resultado. Si el Módulo no responde, el error de integración (503) se propaga:
    # no se da por válido solo con los datos locales.
    from integraciones import obtener_cliente
    resultado = obtener_cliente("vouchers").validar_para_canje(str(paciente_id), codigo)
    if not resultado.valido:
        raise ErrorDeDominio(f"El Módulo de cupones informa que el cupón no es válido: {resultado.motivo}."
                             if resultado.motivo else "El Módulo de cupones informa que el cupón no es válido.")

    return {
        "codigo": codigo,
        "valido": True,
        "porcentaje": cupon.porcentaje_descuento,
        "fecha_vencimiento": cupon.fecha_vencimiento,
    }


@transaction.atomic
def canjear_cupon(actor, paciente_id: int, codigo: str) -> dict:
    """Canjea un cupón (marca como usado). Solo PACIENTE."""
    requiere_rol(actor, PACIENTE)

    # Validar que el actor es el paciente dueño
    from pacientes.models import Paciente
    try:
        paciente = Paciente.objects.get(id_usuario=actor)
        if paciente.id_paciente != paciente_id:
            raise PermisoDenegado("Solo puede canjear sus propios cupones.")
    except Paciente.DoesNotExist as exc:
        raise PermisoDenegado("Usuario sin perfil de paciente.") from exc

    try:
        cupon = Cupon.objects.select_for_update().get(codigo=codigo)
    except Cupon.DoesNotExist as exc:
        raise RecursoNoEncontrado("Cupón no encontrado.") from exc

    # Validaciones
    if cupon.estado != "paciente":
        raise ErrorDeDominio(f"El cupón no está en estado válido para canje (estado: {cupon.estado}).")
    if cupon.id_paciente_id != paciente_id:
        raise PermisoDenegado("El cupón no pertenece a este paciente.")

    from django.utils import timezone
    if cupon.fecha_vencimiento < timezone.now():
        raise ErrorDeDominio("El cupón ha vencido.")

    from integraciones import obtener_cliente
    cliente = obtener_cliente("vouchers")
    resultado = cliente.canjear(str(paciente_id), codigo)

    if not resultado.valido:
        raise ErrorDeDominio(resultado.motivo or "Error al canjear cupón.")

    # Actualizar local
    cupon.estado = "usado"
    cupon.save(update_fields=["estado", "fecha_actualizacion"])

    return {"codigo": codigo, "valido": True, "estado_nuevo": "usado"}


LIMITE_POR_PAGINA_API = 100   # Límite de la API de cupones (ver CUPONES-API.md)
PAGINAS_MAX_API = 20          # Tope de páginas de API para no hacer peticiones ilimitadas


def _traer_todos_los_items(cliente, listar_fn, filtro_valor: str, estado: Optional[str] = None):
    """Trae TODOS los ítems de la API con limit=100 y offset creciente hasta agotar `total`.

    Respeta el tope PAGINAS_MAX_API; si se supera, loguea warning y devuelve lo traído.
    Devuelve (items, total).
    """
    todos = []
    pagina = 1
    paginas_llamadas = 0
    total = None

    while True:
        paginas_llamadas += 1
        if paginas_llamadas > PAGINAS_MAX_API:
            logger.warning(
                "Tope de %d páginas de la API de cupones alcanzado; se devuelven %d ítems traídos.",
                PAGINAS_MAX_API, len(todos),
            )
            break

        page = listar_fn(filtro_valor, pagina=pagina, por_pagina=LIMITE_POR_PAGINA_API, estado=estado)
        items = page.items or []
        if total is None:
            total = int(page.count or 0)

        todos.extend(items)

        if not items or len(todos) >= total:
            break

        pagina += 1

    return todos, total


def _sincronizar_y_paginar_todos(items_todos, pagina: int, por_pagina: int, actor) -> schemas.CuponPageOut:
    """Sincroniza todos los ítems, ordena por id_cupon DESCENDENTE y pagina localmente."""
    gerente_por_defecto = actor if actor.rol == "gerente" else None
    # select_for_update en _sincronizar_cupon requiere transacción; la traída de páginas queda afuera.
    with transaction.atomic():
        cupones = [
            c for c in (_sincronizar_cupon(ce, gerente_por_defecto=gerente_por_defecto) for ce in items_todos) if c
        ]
    # Más nuevos primero: id_cupon descendente (AutoField incremental).
    cupones.sort(key=lambda c: c.id_cupon, reverse=True)
    total = len(cupones)

    # Paginación local
    inicio = (pagina - 1) * por_pagina
    fin = inicio + por_pagina
    cupones_pagina = cupones[inicio:fin]

    ids = [c.pk for c in cupones_pagina]
    if ids:
        por_id = Cupon.objects.select_related(
            "id_medico__id_persona", "id_paciente__id_usuario__id_persona", "pago",
        ).in_bulk(ids)
        cupones_pagina = [por_id[i] for i in ids if i in por_id]
    else:
        cupones_pagina = []

    ver_paciente = actor.rol != "gerente"

    def _estudio_uso(c):
        pago = getattr(c, "pago", None)
        return pago.id_estudio_id if pago else None

    return schemas.CuponPageOut(
        items=[
            {
                "id_cupon": c.id_cupon,
                "codigo": c.codigo,
                "porcentaje_descuento": c.porcentaje_descuento,
                "estado": c.estado,
                "fecha_vencimiento": c.fecha_vencimiento,
                "id_usuario": c.id_usuario_id,
                "id_medico": c.id_medico_id,
                "id_paciente": c.id_paciente_id,
                "fecha_creacion": c.fecha_creacion,
                "fecha_actualizacion": c.fecha_actualizacion,
                "medico_nombre": c.id_medico.nombre_completo if c.id_medico_id else None,
                "paciente_nombre": (
                    c.id_paciente.id_usuario.nombre_completo
                    if ver_paciente and c.id_medico_id == actor.pk and c.id_paciente_id else None
                ),
                "id_estudio_uso": _estudio_uso(c),
            }
            for c in cupones_pagina
        ],
        count=total,
        page=pagina,
        page_size=por_pagina,
    )


def listar_cupones_medico(actor, pagina: int = 1, por_pagina: int = 20, estado: Optional[str] = None):
    """Lista cupones asignados al médico. Solo MEDICO_TRATANTE."""
    requiere_rol(actor, MEDICO_TRATANTE)

    from integraciones import obtener_cliente
    cliente = obtener_cliente("vouchers")
    items_todos, total = _traer_todos_los_items(
        cliente, cliente.listar_por_medico, str(actor.id_usuario), estado=estado
    )
    # Forzar count real si la API no lo devolvió
    if total is None or total == 0:
        total = len(items_todos)
    return _sincronizar_y_paginar_todos(items_todos, pagina, por_pagina, actor)


def listar_cupones_gerente(actor, pagina: int = 1, por_pagina: int = 20, estado: Optional[str] = None):
    """Lista cupones creados por el gerente. Solo GERENTE_MEDICO."""
    requiere_rol(actor, GERENTE_MEDICO)

    from integraciones import obtener_cliente
    cliente = obtener_cliente("vouchers")
    items_todos, total = _traer_todos_los_items(
        cliente, cliente.listar_por_gerente, str(actor.id_usuario), estado=estado
    )
    if total is None or total == 0:
        total = len(items_todos)
    return _sincronizar_y_paginar_todos(items_todos, pagina, por_pagina, actor)


def obtener_cupon_asignado_paciente(actor) -> dict:
    """
    Obtiene el cupón asignado al paciente (estado 'paciente' y vigente).
    Solo PACIENTE. Retorna None si no hay cupón asignado vigente.
    """
    requiere_rol(actor, PACIENTE)

    from pacientes.models import Paciente
    try:
        paciente = Paciente.objects.get(id_usuario=actor)
    except Paciente.DoesNotExist as exc:
        raise PermisoDenegado("Usuario sin perfil de paciente.") from exc

    # La API es la fuente del estado: se sincronizan los cupones asignados a este paciente antes de leer.
    # Si el módulo no responde, se muestra lo último sincronizado (no bloquea el presupuesto).
    from integraciones import obtener_cliente
    from config.errores import ErrorDeIntegracion
    try:
        asignados = obtener_cliente("vouchers").listar_asignados_a_pacientes()
        with transaction.atomic():
            for ce in asignados:
                if _id_numerico(ce.paciente_id) == paciente.id_paciente:
                    _sincronizar_cupon(ce)
    except ErrorDeIntegracion:
        pass

    # Buscar cupón asignado al paciente en estado 'paciente' y vigente
    cupon = Cupon.objects.filter(
        id_paciente=paciente,
        estado="paciente",
        fecha_vencimiento__gt=timezone.now()
    ).first()

    if not cupon:
        return None

    # Obtener médico asignado si existe
    id_medico = cupon.id_medico_id if cupon.id_medico_id else None

    return {
        "codigo": cupon.codigo,
        "porcentaje": cupon.porcentaje_descuento,
        "estado": cupon.estado,
        "fecha_vencimiento": cupon.fecha_vencimiento,
        "id_medico": id_medico,
        "fecha_asignacion": cupon.fecha_actualizacion,  # Usamos actualizacion como aproximación
    }


def _id_numerico(valor) -> Optional[int]:
    texto = "" if valor is None else str(valor).strip()
    return int(texto) if texto.isdigit() else None


def _sincronizar_cupon(ce, *, gerente_por_defecto=None) -> Optional[Cupon]:
    """Refleja localmente un cupón del Módulo de cupones (contrato Grupo 4), que es la fuente del estado.

    Los IDs de la API son los IDs internos del core (CT de la fase 08): gerente y médico = id_usuario,
    paciente = id_paciente. Si el gerente dueño no existe en esta base y no hay uno por defecto, el cupón no se
    guarda localmente (no se puede satisfacer la FK de quien lo creó).
    """
    from usuarios.models import Usuario

    existente = Cupon.objects.select_for_update().filter(codigo=ce.codigo).first()
    gerente_pk = _id_numerico(ce.gerente_id)
    if ce.gerente_id and gerente_pk is None:
        logger.warning("ID de gerente no numérico para cupón %s: gerente_id=%r", ce.codigo, ce.gerente_id)
    gerente = Usuario.objects.filter(pk=gerente_pk).first() if gerente_pk else None
    gerente = gerente or gerente_por_defecto
    if existente is None and gerente is None:
        return None
    medico_pk = _id_numerico(ce.medico_id)
    if ce.medico_id and medico_pk is None:
        logger.warning("ID de médico no numérico para cupón %s: medico_id=%r", ce.codigo, ce.medico_id)
    paciente_pk = _id_numerico(ce.paciente_id)
    if ce.paciente_id and paciente_pk is None:
        logger.warning("ID de paciente no numérico para cupón %s: paciente_id=%r", ce.codigo, ce.paciente_id)
    valores = {
        "porcentaje_descuento": ce.porcentaje if ce.porcentaje is not None else Decimal("0"),
        "estado": ce.estado if ce.estado in dict(Cupon.ESTADO_CHOICES) else (existente.estado if existente else "disponible"),
        "id_medico": Usuario.objects.filter(pk=medico_pk).first() if medico_pk else None,
        "id_paciente": Paciente.objects.filter(pk=paciente_pk).first() if paciente_pk else None,
    }
    if ce.fecha_vencimiento is not None:
        valores["fecha_vencimiento"] = ce.fecha_vencimiento
    if existente is None:
        return Cupon.objects.create(codigo=ce.codigo, id_usuario=gerente, **valores)
    if gerente is not None:
        valores["id_usuario"] = gerente
    for campo, valor in valores.items():
        setattr(existente, campo, valor)
    existente.save()
    return existente


# ==================== PAGOS ====================

def validar_bloqueo_por_solicitud(id_estudio: int) -> None:
    """D-32: mientras exista una Solicitud del estudio en pendiente o
    en_reclamo, se bloquean tarjeta y Mercado Pago. No bloquean
    rechazada, desistida ni autorizada."""
    bloqueada = Solicitud.objects.filter(
        referencia_externa_id=id_estudio,
        estado__in=[SolicitudEstado.PENDIENTE, SolicitudEstado.EN_RECLAMO],
    ).exists()
    if bloqueada:
        raise ConflictoDeDominio(
            "No se puede pagar: existe una solicitud de obra social pendiente "
            "o un reclamo en curso para este estudio."
        )


# ==================== PLAZO DE PAGO (D-40, D-43) ====================

PLAZO_PAGO_DIAS = 2  # D-40: 2 días calendario desde la referencia, hasta las
                     # 23:59:59 America/Argentina/Buenos_Aires del segundo día.
from notificaciones.catalogo import PLAZO_VENCIDO as EVENTO_PLAZO_VENCIDO  # noqa: E402  (D-43)


def _sin_plazo(desistido: bool = False, fecha_desistimiento=None) -> types.SimpleNamespace:
    return types.SimpleNamespace(vence_en=None, vencido=False, puede_renovar=False, renovado=False,
                                 desistido=desistido, fecha_desistimiento=fecha_desistimiento)


def calcular_plazo_pago(estudio, ahora=None) -> types.SimpleNamespace:
    """D-40: calcula el vencimiento del plazo para pagar el presupuesto.

    Referencia = la más reciente entre Presupuesto.fecha_creacion, el último
    cierre de una Solicitud del estudio (rechazada/desistida/autorizada) medido
    con Solicitud.fecha_actualizacion y el plazo nuevo pedido por el Paciente
    (D-43, Presupuesto.fecha_renovacion_plazo). Reemitir el presupuesto no
    reinicia el plazo (fecha_creacion no se actualiza al hacer update_or_create).

    Devuelve un SimpleNamespace con:
      - vence_en: datetime aware (BA) con el límite (23:59:59.999999 del segundo
        día), o None si no aplica (sin presupuesto, habilitación vigente,
        solicitud pendiente/en_reclamo o Estudio desistido).
      - vencido: bool, True si ahora > vence_en.
      - puede_renovar: vencido y todavía sin el plazo nuevo de D-43.
      - renovado: el Paciente ya usó el plazo nuevo.
      - desistido / fecha_desistimiento: D-43, el Paciente desistió del Estudio.
    """
    if ahora is None:
        ahora = timezone.now()

    # Sin presupuesto -> no aplica.
    presupuesto = Presupuesto.objects.filter(id_estudio=estudio).first()
    if presupuesto is None:
        return _sin_plazo()
    if presupuesto.fecha_desistimiento is not None:
        return _sin_plazo(desistido=True, fecha_desistimiento=presupuesto.fecha_desistimiento)

    # Habilitación vigente -> no aplica.
    # Import local: extracciones/queries importa de gestion_economica.services,
    # por lo que un import de nivel módulo generaría un ciclo.
    from extracciones.queries import habilitacion_vigente
    if habilitacion_vigente(estudio):
        return _sin_plazo()

    # Solicitud pendiente o en_reclamo (D-32) -> no aplica.
    bloqueada = Solicitud.objects.filter(
        referencia_externa_id=estudio.id_estudio,
        estado__in=[SolicitudEstado.PENDIENTE, SolicitudEstado.EN_RECLAMO],
    ).exists()
    if bloqueada:
        return _sin_plazo()

    # Referencia = max(fecha_creacion del presupuesto, fecha_actualizacion de
    # solicitudes rechazada/desistida/autorizada, plazo nuevo de D-43).
    referencia = presupuesto.fecha_creacion
    cierre_solicitudes = (
        Solicitud.objects
        .filter(referencia_externa_id=estudio.id_estudio,
                estado__in=[SolicitudEstado.RECHAZADA, SolicitudEstado.DESISTIDA,
                            SolicitudEstado.AUTORIZADA])
        .aggregate(models.Max("fecha_actualizacion"))["fecha_actualizacion__max"]
    )
    for fecha in (cierre_solicitudes, presupuesto.fecha_renovacion_plazo):
        if fecha is not None and fecha > referencia:
            referencia = fecha

    # Hora local BA y solo la fecha local.
    fecha_local = timezone.localtime(referencia).date()
    vence_en_naive = datetime.combine(
        fecha_local + timedelta(days=PLAZO_PAGO_DIAS), time(23, 59, 59, 999999))
    vence_en = timezone.make_aware(vence_en_naive, ZoneInfo(settings.TIME_ZONE))

    vencido = ahora > vence_en
    renovado = presupuesto.fecha_renovacion_plazo is not None
    return types.SimpleNamespace(vence_en=vence_en, vencido=vencido, puede_renovar=vencido and not renovado,
                                 renovado=renovado, desistido=False, fecha_desistimiento=None)


def validar_plazo_pago(estudio, ahora=None) -> None:
    """D-40: si el plazo para pagar venció, levanta ConflictoDeDominio.
    D-43: un Estudio desistido tampoco se paga.

    No hay devolución una vez vencido el plazo. La llaman crear_preferencia_mp
    (Mercado Pago, el canal de pago vigente) y registrar_pago_particular.
    """
    plazo = calcular_plazo_pago(estudio, ahora=ahora)
    if plazo.desistido:
        raise ConflictoDeDominio("Desististe de este estudio: ya no se puede pagar.")
    if plazo.vencido:
        raise ConflictoDeDominio(
            f"El plazo para pagar el presupuesto venció el "
            f"{plazo.vence_en:%d/%m/%Y %H:%M:%S} (hora de Buenos Aires). "
            "No hay devolución."
        )


def _presupuesto_del_paciente(actor, id_estudio: int) -> Presupuesto:
    """D-43: Presupuesto (y su Estudio) bloqueados, de un Estudio del Paciente autenticado. Un Estudio ajeno da 404,
    igual que en Mercado Pago, para no revelar que existe."""
    requiere_rol(actor, PACIENTE)
    paciente = Paciente.objects.filter(id_usuario=actor).first()
    # Mismo orden de bloqueo que los pagos y las Solicitudes: primero el Estudio, después el Presupuesto.
    # Así un pago (o el webhook de Mercado Pago) y un desistimiento simultáneos se serializan.
    estudio = Estudio.objects.select_for_update().filter(pk=id_estudio).first()
    if paciente is None or estudio is None or estudio.id_paciente_id != paciente.id_paciente:
        raise RecursoNoEncontrado("Presupuesto no emitido para este estudio.")
    presupuesto = Presupuesto.objects.select_for_update().filter(id_estudio=estudio).first()
    if presupuesto is None:
        raise RecursoNoEncontrado("Presupuesto no emitido para este estudio.")
    if estudio.estado not in ESTADOS_PAGABLES:
        raise ConflictoDeDominio("El estudio no está en la etapa de pago.")
    return presupuesto


@transaction.atomic
def renovar_plazo_pago(actor, id_estudio: int) -> types.SimpleNamespace:
    """D-43: con el plazo vencido, el Paciente pide un plazo nuevo de PLAZO_PAGO_DIAS días, una sola vez."""
    presupuesto = _presupuesto_del_paciente(actor, id_estudio)
    plazo = calcular_plazo_pago(presupuesto.id_estudio)
    if plazo.desistido:
        raise ConflictoDeDominio("Desististe de este estudio.")
    if not plazo.vencido:
        raise ConflictoDeDominio("El plazo para pagar todavía no venció.")
    if plazo.renovado:
        raise ConflictoDeDominio("Ya usaste el plazo adicional. Si no vas a pagar, podés desistir del estudio.")
    presupuesto.fecha_renovacion_plazo = timezone.now()
    presupuesto.save(update_fields=["fecha_renovacion_plazo", "fecha_actualizacion"])
    return obtener_presupuesto(actor, id_estudio)


@transaction.atomic
def desistir_estudio(actor, id_estudio: int) -> types.SimpleNamespace:
    """D-43: con el plazo vencido, el Paciente desiste del Estudio. Es una marca, no un estado: no borra el
    Presupuesto, los Pagos ni el Cupón asignado (P-66), y no se revierte (P-67)."""
    presupuesto = _presupuesto_del_paciente(actor, id_estudio)
    plazo = calcular_plazo_pago(presupuesto.id_estudio)
    if plazo.desistido:
        raise ConflictoDeDominio("Ya desististe de este estudio.")
    if not plazo.vencido:
        raise ConflictoDeDominio("Solo podés desistir cuando venció el plazo para pagar.")
    presupuesto.fecha_desistimiento = timezone.now()
    presupuesto.save(update_fields=["fecha_desistimiento", "fecha_actualizacion"])
    return obtener_presupuesto(actor, id_estudio)


def estudio_desistido(id_estudio: int) -> bool:
    """D-43: el Paciente desistió del Estudio."""
    return Presupuesto.objects.filter(id_estudio_id=id_estudio, fecha_desistimiento__isnull=False).exists()


def avisar_plazo_vencido(estudio, plazo=None) -> bool:
    """D-43: avisa al Paciente que venció el plazo para pagar y qué puede hacer. Un solo Aviso por Estudio y por
    plazo: si ya hay uno enviado después del vencimiento actual, no se repite; un plazo nuevo genera otro.
    Se envía después del commit; si el correo falla, no falla la operación y se reintenta en la próxima
    consulta o corrida del comando. Devuelve si quedó pendiente de envío."""
    from notificaciones.models import Aviso
    from notificaciones.services import avisar

    if estudio.estado not in ESTADOS_PAGABLES:   # mismo criterio que avisar_plazos_vencidos
        return False
    plazo = plazo or calcular_plazo_pago(estudio)
    if not plazo.vencido:
        return False
    # Solo cuenta un aviso aceptado: uno fallido se reintenta acá (misma clave) o con `reintentar_avisos`.
    if Aviso.objects.filter(id_estudio=estudio, evento=EVENTO_PLAZO_VENCIDO, estado=Aviso.Estado.ENVIADO,
                            fecha_envio__gt=plazo.vence_en).exists():
        return False
    if plazo.puede_renovar:
        opciones = (f"Podés pedir un plazo nuevo de {PLAZO_PAGO_DIAS} días, una sola vez, o desistir del estudio "
                    "desde la pantalla del presupuesto.")
    else:
        opciones = ("Ya usaste el plazo adicional. Si no vas a pagar, podés desistir del estudio desde la pantalla "
                    "del presupuesto.")
    from notificaciones import catalogo
    destinatario = estudio.id_paciente.id_usuario
    copias = catalogo.copias_tutor(estudio.id_paciente)              # D-50
    asunto, mensaje = catalogo.plazo_vencido(estudio, vence=timezone.localtime(plazo.vence_en), opciones=opciones)
    # robust: si el envío falla después de un commit, no rompe la operación que lo disparó.
    transaction.on_commit(lambda: avisar(
        evento=EVENTO_PLAZO_VENCIDO, usuarios=[destinatario], asunto=asunto,
        mensaje=catalogo.con_nota_tutor(mensaje, copias),
        clave=f"plazo-vencido-{estudio.pk}-{int(plazo.vence_en.timestamp())}", estudio=estudio,
        correos_adicionales=copias,
    ), robust=True)
    return True


def avisar_plazos_vencidos(*, al_fallar=None) -> dict:
    """D-43 / P-68: recorre los Presupuestos no desistidos en etapa de pago y avisa los plazos vencidos que todavía
    no se avisaron. Un Estudio que falla se informa (`al_fallar`) y queda en el log; se sigue con los demás.
    La usan el comando `avisar_plazos_vencidos` y el botón de la demo."""
    presupuestos = (Presupuesto.objects.select_related("id_estudio__id_paciente__id_usuario")
                    .filter(fecha_desistimiento__isnull=True, id_estudio__estado__in=ESTADOS_PAGABLES)
                    .order_by("id_estudio_id"))
    vencidos = avisados = errores = 0
    for presupuesto in presupuestos.iterator():
        estudio = presupuesto.id_estudio
        try:
            plazo = calcular_plazo_pago(estudio)
            if not plazo.vencido:
                continue
            vencidos += 1
            if avisar_plazo_vencido(estudio, plazo):
                avisados += 1
        except Exception:
            # Como consultar_retiros_fedex: se informa por Estudio y se sigue con los demás; el detalle va al log.
            errores += 1
            logger.exception("No se pudo procesar el plazo de pago del estudio %s.", estudio.pk)
            if al_fallar is not None:
                al_fallar(estudio)
    return {"vencidos": vencidos, "avisados": avisados, "errores": errores}


def validar_presupuesto_emitido(estudio) -> Presupuesto:
    """Misma regla que registrar_pago_particular y crear solicitud de obra
    social: el estudio debe tener un Presupuesto emitido antes de avanzar."""
    try:
        return Presupuesto.objects.get(id_estudio=estudio)
    except Presupuesto.DoesNotExist as exc:
        raise RecursoNoEncontrado(
            "El estudio todavía no tiene presupuesto emitido."
        ) from exc


@transaction.atomic
def registrar_pago_particular(actor, payload) -> dict:
    """
    Registra un pago particular simulado (V04, ESC-12).
    Si se proporciona cupon_codigo, valida y canjea el cupón en la misma transacción (ESC-59, ESC-60).
    Invoca _registrar_pago() para generar RegistroFinanciero inmutable (O26).
    """
    requiere_rol(actor, PACIENTE)

    try:
        estudio = Estudio.objects.select_for_update().get(pk=payload.id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio no encontrado.") from exc

    # Validar pertenencia: el estudio debe ser del paciente (actor)
    from pacientes.models import Paciente
    try:
        paciente = Paciente.objects.get(id_usuario=actor)
    except Paciente.DoesNotExist as exc:
        raise PermisoDenegado("Usuario sin perfil de paciente.") from exc

    if estudio.id_paciente_id != paciente.id_paciente:
        raise PermisoDenegado("El estudio no pertenece a este paciente.")

    # Validar estado: CREADO, POR_PAGAR o PENDIENTE_AUTORIZACION (ESTADOS_PAGABLES)
    if estudio.estado not in ESTADOS_PAGABLES:
        raise ErrorDeDominio("El estudio no está en un estado que permita pagar.")

    # Obtener presupuesto (misma regla que crear solicitud de obra social)
    presupuesto = validar_presupuesto_emitido(estudio)

    # D-32: bloqueo de pago mientras exista solicitud pendiente o reclamo en curso.
    validar_bloqueo_por_solicitud(estudio.id_estudio)
    # D-40: plazo para pagar vencido -> no se puede pagar
    validar_plazo_pago(estudio)

    # D-35: exclusividad Pago XOR Autorizada. Con cobertura total (100%), una
    # Autorizada ya habilita y no se puede pagar. Con cobertura parcial se puede
    # pagar el saldo (el importe se ajusta en el commit 8-3).
    pct = porcentaje_cobertura_estudio(estudio.id_estudio)
    if pct is not None and pct >= 100:
        raise ConflictoDeDominio(
            "No se puede pagar: el estudio ya tiene una autorización de obra social vigente con cobertura total."
        )

    importe_bruto = presupuesto.importe
    # D-36 (commit 8-3): con cobertura parcial p<100, importe_base = bruto × (1 − p/100);
    # sin Autorizada (pct=None) no hay descuento de obra social: importe_base = bruto.
    if pct is None:
        importe_base = importe_bruto
    else:
        importe_base = (importe_bruto * (Decimal("1") - pct / Decimal("100"))).quantize(Decimal("0.01"))
    origen = payload.origen or "particular_simulado"
    porcentaje_descuento_aplicado = None
    importe_neto = importe_base
    cupon = None

    if payload.cupon_codigo:
        # Validar y canjear cupón en la misma transacción
        from integraciones import obtener_cliente
        cliente_vouchers = obtener_cliente("vouchers")

        try:
            cupon = Cupon.objects.select_for_update().get(codigo=payload.cupon_codigo)
        except Cupon.DoesNotExist as exc:
            raise RecursoNoEncontrado("Cupón no encontrado.") from exc

        # Validar pertenencia al paciente
        if cupon.id_paciente_id != paciente.id_paciente:
            raise PermisoDenegado("El cupón no pertenece a este paciente.")

        # Validar estado
        if cupon.estado != "paciente":
            raise ErrorDeDominio(f"El cupón no está en estado válido para canje (estado: {cupon.estado}).")

        # Validar vigencia
        from django.utils import timezone
        if cupon.fecha_vencimiento < timezone.now():
            raise ErrorDeDominio("El cupón ha vencido.")

        # Calcular descuento sobre importe_base (saldo tras cobertura parcial)
        porcentaje_descuento_aplicado = cupon.porcentaje_descuento
        importe_neto = (importe_base * (Decimal("1") - porcentaje_descuento_aplicado / Decimal("100"))).quantize(
            Decimal("0.01")
        )

    # Calcular cuotas y monto por cuota (formato consistente con Mercado Pago)
    cuotas_totales = int(getattr(payload, 'cuotas_totales', 1)) if getattr(payload, 'cuotas_totales', 1) else 1
    importe_dec = Decimal(importe_neto)
    monto_por_cuota = float((importe_dec / Decimal(cuotas_totales)).quantize(Decimal('0.01'))) if cuotas_totales > 0 else float(importe_dec)

    # Crear Pago
    pago = Pago.objects.create(
        id_estudio=estudio,
        importe=importe_base,
        origen=origen,
        id_cupon=cupon,
        cuotas_totales=cuotas_totales,
    )

    # Invocar primitiva de integridad para RegistroFinanciero (O26)
    from .integridad import _registrar_pago
    _registrar_pago(pago.id_pago)
    _elegir_modalidad(estudio, EstadoEstudio.POR_PAGAR)

    if cupon is not None:
        # Canje en el Módulo de cupones al final: si falla, la transacción revierte el pago local (ESC-60).
        resultado = cliente_vouchers.canjear(str(paciente.id_paciente), payload.cupon_codigo)
        if not resultado.valido:
            raise ErrorDeDominio(resultado.motivo or "Error al canjear cupón.")
        cupon.estado = "usado"
        cupon.save(update_fields=["estado", "fecha_actualizacion"])

    # Emitir comprobante ARCA de forma idempotente y no bloqueante
    try:
        from .services_facturacion import emitir_comprobante_pago
        emitir_comprobante_pago(pago)
    except Exception:
        # No bloquear la habilitación económica
        pass

    # Cambiar estado del estudio a Turno sacado (habilita reserva - Fase 9)
    # Nota: La transición real la maneja el servicio de extracciones
    # Aquí solo preparamos el terreno

    # Retornar datos para response
    return {
        "id_pago": pago.id_pago,
        "importe": pago.importe,
        "origen": pago.origen,
        "id_estudio": pago.id_estudio_id,
        "id_cupon": pago.id_cupon_id,
        "fecha_creacion": pago.fecha_creacion,
        "fecha_actualizacion": pago.fecha_actualizacion,
        "importe_neto": importe_neto,
        "porcentaje_descuento_aplicado": porcentaje_descuento_aplicado,
        "cuotas_totales": cuotas_totales,
        "cuota_actual": 1,
        "monto_por_cuota": monto_por_cuota,
    }

@transaction.atomic
def aplicar_cupon_a_pago(actor, pago_id: int, cupon_codigo: str) -> dict:
    """
    Endpoint auxiliar: aplica un cupón a un pago ya creado sin cupón.
    Solo PACIENTE. Valida CT-07 (un pago admite un solo cupón, OneToOne).
    """
    requiere_rol(actor, PACIENTE)

    try:
        pago = Pago.objects.select_for_update().get(pk=pago_id)
    except Pago.DoesNotExist as exc:
        raise RecursoNoEncontrado("Pago no encontrado.") from exc

    try:
        estudio = Estudio.objects.get(pk=pago.id_estudio_id)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio no encontrado.") from exc

    # Validar pertenencia: el estudio debe ser del paciente (actor)
    from pacientes.models import Paciente
    try:
        paciente = Paciente.objects.get(id_usuario=actor)
    except Paciente.DoesNotExist as exc:
        raise PermisoDenegado("Usuario sin perfil de paciente.") from exc

    if estudio.id_paciente_id != paciente.id_paciente:
        raise PermisoDenegado("El pago no pertenece a este paciente.")

    # CT-07: un pago admite un solo cupón (OneToOne)
    if pago.id_cupon_id is not None:
        raise ErrorDeDominio("El pago ya tiene un cupón aplicado.")

    # Validar y canjear cupón
    try:
        cupon = Cupon.objects.select_for_update().get(codigo=cupon_codigo)
    except Cupon.DoesNotExist as exc:
        raise RecursoNoEncontrado("Cupón no encontrado.") from exc

    # Validar pertenencia al paciente
    if cupon.id_paciente_id != paciente.id_paciente:
        raise PermisoDenegado("El cupón no pertenece a este paciente.")

    # Validar estado
    if cupon.estado != "paciente":
        raise ErrorDeDominio(f"El cupón no está en estado válido para canje (estado: {cupon.estado}).")

    # Validar vigencia
    from django.utils import timezone
    if cupon.fecha_vencimiento < timezone.now():
        raise ErrorDeDominio("El cupón ha vencido.")

    # Canjear en integración
    from integraciones import obtener_cliente
    cliente_vouchers = obtener_cliente("vouchers")
    # Usar el paciente_id del estudio, no el id_estudio (convertir a string para el stub)
    resultado = cliente_vouchers.canjear(str(estudio.id_paciente_id), cupon_codigo)
    if not resultado.valido:
        raise ErrorDeDominio(resultado.motivo or "Error al canjear cupón.")

    # Actualizar cupón local
    cupon.estado = "usado"
    cupon.save(update_fields=["estado", "fecha_actualizacion"])

    # Actualizar pago
    pago.id_cupon = cupon
    pago.save(update_fields=["id_cupon", "fecha_actualizacion"])

    # _registrar_pago es idempotente, ya se invocó al crear el pago

    return {
        "id_pago": pago.id_pago,
        "importe": pago.importe,
        "origen": pago.origen,
        "id_estudio": pago.id_estudio_id,
        "id_cupon": pago.id_cupon_id,
        "fecha_creacion": pago.fecha_creacion,
        "fecha_actualizacion": pago.fecha_actualizacion,
        "importe_neto": pago.importe * (Decimal("1") - cupon.porcentaje_descuento / Decimal("100")),
        "porcentaje_descuento_aplicado": cupon.porcentaje_descuento,
    }


def _formatear_cuit(cuit_raw: str) -> str:
    """Formatea un CUIT de 11 dígitos como XX-XXXXXXXX-X. Fallback si está vacío."""
    if not cuit_raw:
        return ''
    digitos = ''.join(c for c in cuit_raw if c.isdigit())
    if len(digitos) == 11:
        return f"{digitos[:2]}-{digitos[2:10]}-{digitos[10:]}"
    return cuit_raw


def _doc_tipo_y_nro_para_persona(persona) -> tuple[str, str]:
    """Devuelve (tipo, nro) para el receptor: CUIT (80), DNI (96) o Consumidor Final (99)."""
    dni_raw = (getattr(persona, 'dni', None) or '').strip()
    dni_digits = ''.join(c for c in dni_raw if c.isdigit())
    if len(dni_digits) == 11:
        return 'CUIT', dni_digits
    if len(dni_digits) == 8:
        return 'DNI', dni_digits
    return 'Consumidor Final', ''


def _serializar_comprobante_arca(comprobante: ComprobanteARCA, estudio: Estudio) -> dict:
    """Serializa un ComprobanteARCA incluyendo datos reales de emisor y receptor."""
    cuit_raw = getattr(settings, 'ARCA_CUIT', '') or ''
    modo = os.getenv('ARCA_MODO', 'stub')
    if not cuit_raw and modo != 'homologacion':
        cuit_raw = '20123456789'
    emisor_cuit = _formatear_cuit(cuit_raw) or '20-12345678-9'

    # Receptor: paciente del estudio
    receptor_nombre = 'Paciente'
    receptor_doc_tipo = 'Consumidor Final'
    receptor_doc_nro = ''
    try:
        paciente = estudio.id_paciente
        if paciente:
            usuario = paciente.id_usuario
            if usuario and usuario.id_persona:
                p = usuario.id_persona
                nombre = f"{p.nombre or ''} {p.apellido or ''}".strip()
                if nombre:
                    receptor_nombre = nombre
                receptor_doc_tipo, receptor_doc_nro = _doc_tipo_y_nro_para_persona(p)
    except Exception:
        pass

    return {
        'estado': comprobante.estado,
        'tipo_comprobante': comprobante.tipo_comprobante,
        'punto_venta': comprobante.punto_venta,
        'numero_comprobante': comprobante.numero_comprobante,
        'cae': comprobante.cae,
        'vencimiento_cae': comprobante.vencimiento_cae,
        'importe_usd': comprobante.importe_usd,
        'cotizacion_usd': comprobante.cotizacion_usd,
        'importe_ars': comprobante.importe_ars,
        'emisor_cuit': emisor_cuit,
        'receptor_nombre': receptor_nombre,
        'receptor_doc_tipo': receptor_doc_tipo,
        'receptor_doc_nro': receptor_doc_nro,
    }


def obtener_pagos_estudio(actor, id_estudio: int):
    """Lista todos los pagos de un estudio. PACIENTE (dueño) o ADMINISTRATIVO."""
    from usuarios.roles import ADMINISTRATIVO
    requiere_rol(actor, PACIENTE, ADMINISTRATIVO)

    try:
        estudio = Estudio.objects.get(pk=id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio no encontrado.") from exc

    # Verificar pertenencia para PACIENTE
    if actor.rol == 'paciente':
        from pacientes.models import Paciente
        try:
            paciente = Paciente.objects.get(id_usuario=actor)
            if estudio.id_paciente_id != paciente.id_paciente:
                raise PermisoDenegado("No tiene acceso a este estudio.")
        except Paciente.DoesNotExist as exc:
            raise PermisoDenegado("Usuario sin perfil de paciente asociado.") from exc

    pagos = Pago.objects.filter(id_estudio=id_estudio).select_related('comprobante_arca').order_by('-fecha_creacion')
    # Obtener cuotas de la preferencia MP si existe
    from gestion_economica.models import MPPreference
    pref = MPPreference.objects.filter(id_estudio=id_estudio, estado='aprobado').order_by('-id_preferencia').first()
    pref_cuotas = int(pref.cuotas) if pref else 1
    # Mapear a dicts compatibles con PagoOut (evita FK object en id_estudio)
    result = []
    for p in pagos:
        cuotas_totales = int(p.cuotas_totales) if p.cuotas_totales and p.cuotas_totales > 1 else pref_cuotas
        if not cuotas_totales:
            cuotas_totales = 1
        importe_dec = Decimal(p.importe)
        monto_por_cuota = (importe_dec / Decimal(cuotas_totales)).quantize(Decimal('0.01')) if cuotas_totales > 0 else importe_dec
        comprobante = getattr(p, 'comprobante_arca', None)
        comprobante_dict = None
        if comprobante:
            comprobante_dict = _serializar_comprobante_arca(comprobante, estudio)
        result.append({
            'id_pago': p.id_pago,
            'importe': p.importe,
            'origen': p.origen,
            'id_estudio': p.id_estudio_id,
            'id_cupon': p.id_cupon_id if p.id_cupon_id else None,
            'fecha_creacion': p.fecha_creacion,
            'fecha_actualizacion': p.fecha_actualizacion,
            'importe_neto': getattr(p, 'importe_neto', None),
            'porcentaje_descuento_aplicado': getattr(p, 'porcentaje_descuento_aplicado', None),
            'cuotas_totales': cuotas_totales,
            'cuota_actual': 1,
            'monto_por_cuota': float(monto_por_cuota),
            'comprobante_arca': comprobante_dict,
        })
    return result


def obtener_pagos_paciente(actor, estudio_id: Optional[int] = None):
    """Lista todos los pagos del paciente autenticado, opcionalmente filtrado por estudio.
    PACIENTE (dueño) o ADMINISTRATIVO."""
    from usuarios.roles import ADMINISTRATIVO
    requiere_rol(actor, PACIENTE, ADMINISTRATIVO)

    from pacientes.models import Paciente
    from estudios.models import Estudio
    from gestion_economica.models import MPPreference

    if actor.rol == 'paciente':
        try:
            paciente = Paciente.objects.get(id_usuario=actor)
        except Paciente.DoesNotExist as exc:
            raise PermisoDenegado("Usuario sin perfil de paciente asociado.") from exc
        estudios_qs = Estudio.objects.filter(id_paciente=paciente)
        if estudio_id:
            estudios_qs = estudios_qs.filter(id_estudio=estudio_id)
    else:
        # ADMINISTRATIVO
        if estudio_id:
            estudios_qs = Estudio.objects.filter(id_estudio=estudio_id)
        else:
            estudios_qs = Estudio.objects.all()

    estudios_ids = list(estudios_qs.values_list('id_estudio', flat=True))
    if not estudios_ids:
        return []

    pagos = Pago.objects.filter(id_estudio__in=estudios_ids).select_related('comprobante_arca').order_by('-fecha_creacion')
    # Prefetch cuotas por estudio - solo preferencias aprobadas
    from django.db.models import Max
    pref_max = MPPreference.objects.filter(id_estudio__in=estudios_ids, estado='aprobado').values('id_estudio').annotate(max_id=Max('id_preferencia'))
    pref_map = {}
    for row in pref_max:
        pref = MPPreference.objects.filter(id_estudio=row['id_estudio'], id_preferencia=row['max_id']).first()
        if pref:
            pref_map[row['id_estudio']] = pref.cuotas

    result = []
    for p in pagos:
        cuotas_pago = int(p.cuotas_totales) if p.cuotas_totales and p.cuotas_totales > 1 else 1
        cuotas_pref = int(pref_map.get(p.id_estudio_id, 1))
        cuotas_totales = cuotas_pago if cuotas_pago > 1 else cuotas_pref
        importe_dec = Decimal(p.importe)
        monto_por_cuota = (importe_dec / Decimal(cuotas_totales)).quantize(Decimal('0.01')) if cuotas_totales > 0 else importe_dec
        # Obtener info básica del estudio para mostrar en frontend
        estudio = estudios_qs.filter(id_estudio=p.id_estudio_id).first()
        comprobante = getattr(p, 'comprobante_arca', None)
        comprobante_dict = None
        if comprobante:
            comprobante_dict = _serializar_comprobante_arca(comprobante, estudio)
        result.append({
            'id_pago': p.id_pago,
            'importe': p.importe,
            'origen': p.origen,
            'id_estudio': p.id_estudio_id,
            'id_cupon': p.id_cupon_id if p.id_cupon_id else None,
            'fecha_creacion': p.fecha_creacion,
            'fecha_actualizacion': p.fecha_actualizacion,
            'importe_neto': getattr(p, 'importe_neto', None),
            'porcentaje_descuento_aplicado': getattr(p, 'porcentaje_descuento_aplicado', None),
            'cuotas_totales': cuotas_totales,
            'cuota_actual': 1,
            'monto_por_cuota': float(monto_por_cuota),
            'estudio_estado': estudio.estado if estudio else None,
            'modalidad_economica': estudio.modalidad_economica if estudio else None,
            'comprobante_arca': comprobante_dict,
        })
    return result


def obtener_registro_financiero(actor, id_estudio: int):
    """Obtiene el registro financiero de un estudio. Solo ADMINISTRATIVO."""
    from usuarios.roles import ADMINISTRATIVO
    requiere_rol(actor, ADMINISTRATIVO)

    from .models import RegistroFinanciero
    rf = RegistroFinanciero.objects.filter(
        models.Q(pago__id_estudio=id_estudio) | models.Q(autorizacion__id_estudio=id_estudio)
    ).first()
    return rf


def fecha_para_solicitud_externa() -> str:
    """Fecha actual en America/Argentina/Buenos_Aires, formato YYYY-MM-DD.

    Criterio tecnico PROVISORIO (P-54, P-58): pendiente de confirmacion
    de la catedra o del Grupo 9 sobre el significado real de "fecha" en
    POST /solicitudes del modulo de obras sociales (GenLab §10.4).
    """
    tz_arg = ZoneInfo("America/Argentina/Buenos_Aires")
    return timezone.localtime(timezone.now(), tz_arg).date().isoformat()


def obtener_o_crear_obra_social_local(id_externo: str) -> ObraSocial:
    """Resuelve el id externo del catálogo de obras sociales a la fila local ObraSocial.

    Lee el listado del catálogo vía el adaptador paginando (GenLab §10.3: solo hay
    listado, no consulta por id) y filtra localmente por id. Recorre las páginas hasta
    encontrar el id o agotar el catálogo, con un tope de 100 páginas para no quedar en
    un bucle. Si no existe en el catálogo, lanza ErrorDeDominio sin llamar a la API de
    solicitudes.
    Hace update_or_create por id_externo dentro de transaction.atomic (apoyándose en la
    unicidad de la base ante pedidos simultáneos). Devuelve la fila local, que es la FK
    de Solicitud.
    """
    from integraciones import obtener_cliente
    cliente = obtener_cliente("obras_sociales")
    pagina = 1
    tope_paginas = 100
    while pagina <= tope_paginas:
        catalogo = cliente.listar_obras_sociales(pagina=pagina, por_pagina=100)
        entrada = next((o for o in catalogo.obras_sociales if o.id == id_externo), None)
        if entrada is not None:
            break
        if pagina >= catalogo.total_paginas:
            pagina = tope_paginas + 1  # forzar salida del bucle
        else:
            pagina += 1
    else:
        entrada = None
    if entrada is None:
        raise ErrorDeDominio(
            f"La obra social con id '{id_externo}' no existe en el catálogo del módulo de obras sociales."
        )
    defaults = {"nombre": entrada.nombre}
    if entrada.porcentaje_cobertura_informado is not None:
        defaults["porcentaje_cobertura"] = entrada.porcentaje_cobertura_informado
    obra_social, creado = ObraSocial.objects.update_or_create(
        id_externo=id_externo,
        defaults=defaults,
    )
    return obra_social


def crear_solicitud(actor, id_estudio: int, id_obra_social: str,
                    numero_afiliado: str) -> Solicitud:
    """PACIENTE crea una solicitud de cobertura de obra social.

    Valida: pertenencia del estudio al paciente, estado del estudio,
    existencia de la obra social, numero_afiliado no vacio y unicidad
    de solicitud pendiente/en_reclamo por estudio.

    Resuelve la obra social (consulta al catálogo y update_or_create) ANTES
    de abrir la transacción con el Estudio bloqueado. Dentro del atomic quedan
    solo: select_for_update del Estudio, revalidación de pertenencia/estado/
    unicidad, la llamada de crear al adaptador y el guardado local.

    Si el adaptador falla, no se guarda nada local y se propaga el error.
    Si la API responde bien pero el guardado local falla, queda una
    solicitud huérfana en el modulo (no hay cancelar): limitacion conocida.

    D-35 (Feature 8): la exclusividad con un Pago ya registrado se
    validara aqui; por ahora solo queda anotada como comentario.
    """
    requiere_rol(actor, PACIENTE)

    # Resolver el id externo del catálogo a la fila local ObraSocial (fuera
    # de la transacción con el Estudio bloqueado: es una consulta de lectura
    # externa que no debe retener el lock).
    obra_social = obtener_o_crear_obra_social_local(id_obra_social)

    # Si la fila local no tiene id_externo, no se puede llamar a la API
    if not obra_social.id_externo:
        raise ErrorDeDominio(
            f"La obra social '{obra_social.nombre}' no tiene id de catálogo externo asignado."
        )

    # Validar numero_afiliado no vacio (sin inventar formato)
    if not numero_afiliado or not numero_afiliado.strip():
        raise ErrorDeDominio("El número de afiliado es obligatorio.")

    # Dentro de la transacción con el Estudio bloqueado: select_for_update,
    # revalidaciones, llamada al adaptador y guardado local.
    with transaction.atomic():
        # Obtener el Estudio con bloqueo para evitar condiciones de carrera
        try:
            estudio = Estudio.objects.select_for_update().get(pk=id_estudio)
        except Estudio.DoesNotExist as exc:
            raise RecursoNoEncontrado("Estudio no encontrado.") from exc

        # Validar pertenencia del estudio al Paciente autenticado
        try:
            paciente = Paciente.objects.get(id_usuario=actor)
        except Paciente.DoesNotExist as exc:
            raise PermisoDenegado("Usuario sin perfil de paciente asociado.") from exc

        if estudio.id_paciente_id != paciente.id_paciente:
            raise PermisoDenegado("El estudio no pertenece a este paciente.")

        # Validar estado del Estudio: Creado o Pendiente de autorización
        # (criterio tecnico PROVISORIO: los mismos estados que acepta
        # registrar_decision_autorizacion)
        if estudio.estado not in [EstadoEstudio.CREADO, EstadoEstudio.PENDIENTE_AUTORIZACION]:
            raise ErrorDeDominio(
                f"El estudio no está en un estado que permita crear una solicitud de obra social "
                f"(estado actual: {estudio.estado})."
            )
        # D-43: un Estudio desistido no admite una solicitud nueva.
        if estudio_desistido(estudio.id_estudio):
            raise ConflictoDeDominio("Desististe de este estudio: no se puede pedir cobertura.")

        # Validar que no exista otra solicitud pendiente o en_reclamo para este estudio
        solicitud_existente = Solicitud.objects.filter(
            referencia_externa=estudio,
            estado__in=['pendiente', 'en_reclamo']
        ).exists()
        if solicitud_existente:
            raise ConflictoDeDominio("Ya existe una solicitud pendiente o en reclamo para este estudio.")

        # Validar presupuesto emitido (misma regla que registrar_pago_particular)
        validar_presupuesto_emitido(estudio)

        # Armar paciente_nombre: "nombre apellido" desde Paciente.id_persona
        # (Paciente.id_usuario.id_persona es el acceso válido al objeto Persona).
        try:
            persona = paciente.id_usuario.id_persona
        except AttributeError as exc:
            raise ErrorDeDominio("El paciente no tiene datos de persona asociados.") from exc
        paciente_nombre = f"{persona.nombre or ''} {persona.apellido or ''}".strip()
        if not paciente_nombre:
            raise ErrorDeDominio("No se pudo obtener el nombre del paciente.")

        fecha = fecha_para_solicitud_externa()

        # Llamar al adaptador dentro de la transacción, enviando el id externo del catálogo
        try:
            cliente = obtener_cliente("obras_sociales")
            solicitud_externa = cliente.crear_solicitud(
                obra_social_id=obra_social.id_externo,
                paciente_nombre=paciente_nombre,
                fecha=fecha,
                referencia_externa=str(estudio.id_estudio),
            )
        except (IntegracionNoDisponible, ConflictoDeDominio, ErrorDeDominio):
            # No se guarda nada local; se propaga el error mapeado
            raise

        # Guardar la Solicitud localmente
        solicitud = Solicitud.objects.create(
            referencia_externa=estudio,
            id_solicitud_externa=solicitud_externa.id,
            id_obra_social=obra_social,
            numero_afiliado=numero_afiliado.strip(),
            estado=SolicitudEstado.PENDIENTE,
            url_autorizar=solicitud_externa.urls_simulacion.get("autorizar", ""),
            url_rechazar=solicitud_externa.urls_simulacion.get("rechazar", ""),
        )
        _elegir_modalidad(estudio, EstadoEstudio.PENDIENTE_AUTORIZACION)

    # TODO (D-35, Feature 8): validar exclusividad con un Pago ya registrado
    # para este estudio (un Estudio no puede tener a la vez un Pago y una
    # Autorizada). Pendiente de implementar en Feature 8.

    return solicitud


def desistir_solicitud(actor, id_solicitud: int) -> Solicitud:
    """PACIENTE desiste de una solicitud (cierre local, sin llamada externa; D-33).

    Criterio PROVISORIO (P-59 pendiente del PO): se puede desistir si el estado
    es pendiente o en_reclamo. Autorizada, rechazada o desistida:
    ConflictoDeDominio (409) con mensaje claro. No toca el Estudio ni invoca
    el adaptador (la API no tiene "cancelar"; el cierre es solo local).
    """
    requiere_rol(actor, PACIENTE)

    with transaction.atomic():
        try:
            solicitud = (
                Solicitud.objects.select_for_update()
                .select_related("referencia_externa")
                .get(pk=id_solicitud)
            )
        except Solicitud.DoesNotExist as exc:
            raise RecursoNoEncontrado("Solicitud no encontrada.") from exc

        # La solicitud debe ser de un Estudio del Paciente autenticado
        # (mismo error que usa crear_solicitud).
        try:
            paciente = Paciente.objects.get(id_usuario=actor)
        except Paciente.DoesNotExist as exc:
            raise PermisoDenegado("Usuario sin perfil de paciente asociado.") from exc

        if solicitud.referencia_externa_id is None or \
                solicitud.referencia_externa.id_paciente_id != paciente.id_paciente:
            raise PermisoDenegado("La solicitud no pertenece a este paciente.")

        # Criterio PROVISORIO de estados desistibles (P-56 pendiente del PO).
        # En en_reclamo la demanda sigue viva en la API (no tiene "cancelar");
        # el cierre es solo local.
        if solicitud.estado not in [SolicitudEstado.PENDIENTE, SolicitudEstado.EN_RECLAMO]:
            raise ConflictoDeDominio(
                f"No se puede desistir: la solicitud está '{solicitud.estado}'. "
                "Solo se puede desistir cuando está pendiente o en reclamo."
            )

        solicitud.estado = SolicitudEstado.DESISTIDA
        solicitud.save(update_fields=["estado", "fecha_actualizacion"])

    # TODO (D-32, Feature 8): tras el desistimiento se habilita el pago del
    # estudio (la exclusividad Pago/Autorizada se valida en Feature 8).
    # No se implementa en este commit.

    return solicitud


def autorizar_solicitud(actor, id_solicitud: int,
                        porcentaje: Optional[int] = None) -> Solicitud:
    """ADMINISTRATIVO autoriza una solicitud de obra social (D-25).

    Orden: valida rol, abre transaction.atomic, select_for_update sobre la
    Solicitud (misma fila que bloquea desistir_solicitud) y luego sobre el
    Estudio; revalida estado dentro del lock; llama al adaptador; y hace
    todas las escrituras locales (Solicitud, Autorizacion, RegistroFinanciero,
    estudio) en esa misma transacción.

    Desde en_reclamo, si no se informa porcentaje se usa el de la obra social
    de la solicitud (id_obra_social.porcentaje_cobertura); si la obra social no
    tiene ninguno, DatosInvalidos sin llamar al adaptador. Desde pendiente,
    porcentaje se ignora y se envía None al adaptador.

    Si la API responde 409 (ya resuelta), se propaga sin cambios locales.
    Si el guardado local falla, rollback y la solicitud no queda resuelta.
    """
    requiere_rol(actor, ADMINISTRATIVO)

    with transaction.atomic():
        # Mismo orden de bloqueo que desistir_solicitud: Solicitud primero,
        # Estudio después (evita deadlocks entre ambos flujos).
        try:
            solicitud = (
                Solicitud.objects.select_for_update()
                .select_related("referencia_externa")
                .get(pk=id_solicitud)
            )
        except Solicitud.DoesNotExist as exc:
            raise RecursoNoEncontrado("Solicitud no encontrada.") from exc

        # Solo desde pendiente o desde en_reclamo con demanda presentada
        # (criterio P-59: desistida/autorizada/rechazada -> 409; la desistida
        # bloquea acciones del Administrativo, P-56).
        if solicitud.estado == SolicitudEstado.PENDIENTE:
            pass
        elif solicitud.estado == SolicitudEstado.EN_RECLAMO:
            if solicitud.demanda_presentada_en is None:
                raise ConflictoDeDominio(
                    "No se puede autorizar: la solicitud está 'en_reclamo' "
                    "pero la demanda aún no fue presentada."
                )
            if isinstance(porcentaje, bool):
                raise DatosInvalidos("El porcentaje no puede ser un booleano.")
            if porcentaje is not None:
                if porcentaje < 1 or porcentaje > 100:
                    raise DatosInvalidos("El porcentaje debe estar entre 1 y 100.")
            if porcentaje is None:
                porcentaje = solicitud.id_obra_social.porcentaje_cobertura
                if porcentaje is None:
                    raise DatosInvalidos(
                        "La obra social no tiene porcentaje de cobertura informado."
                    )
        else:
            raise ConflictoDeDominio(
                f"No se puede autorizar: la solicitud está '{solicitud.estado}'. "
                "Solo se puede autorizar desde pendiente o desde en_reclamo "
                "con demanda presentada."
            )

        estudio = solicitud.referencia_externa
        if estudio is None:
            raise ErrorDeDominio("La solicitud no referencia un Estudio válido.")

        # Bloquear el Estudio (después de la Solicitud, orden fijo).
        estudio = Estudio.objects.select_for_update().get(pk=estudio.id_estudio)

        if estudio.estado not in [EstadoEstudio.CREADO, EstadoEstudio.PENDIENTE_AUTORIZACION]:
            raise ErrorDeDominio(
                f"El estudio no está en un estado que permita autorizar la solicitud "
                f"(estado actual: {estudio.estado})."
            )
        # D-43: defensa; con una Solicitud abierta el plazo no vence y no se puede desistir.
        if estudio_desistido(estudio.id_estudio):
            raise ConflictoDeDominio("El Paciente desistió de este estudio: no se puede autorizar la cobertura.")

        # D-35: exclusividad Pago XOR Autorizada. No se autoriza si ya hay un Pago;
        # se comprueba antes de invocar el adaptador para no llamar a la API externa en vano.
        if Pago.objects.filter(id_estudio=estudio).exists():
            raise ConflictoDeDominio(
                "No se puede autorizar la obra social: el estudio ya tiene un pago registrado."
            )

        if not solicitud.url_autorizar:
            raise ErrorDeDominio("La solicitud no tiene URL de simulación de autorizar.")

        # Llamada al adaptador. Si responde 409 (ya resuelta en el módulo), se
        # propaga sin cambios locales. Limitación: no hay GET de solicitud en el
        # módulo, así que si lo resolvió por su web el core no puede reconciliarla.
        try:
            cliente = obtener_cliente("obras_sociales")
            porcentaje_api = (
                int(porcentaje) if solicitud.estado == SolicitudEstado.EN_RECLAMO else None
            )
            resultado_api = cliente.autorizar_solicitud(
                url_autorizar=solicitud.url_autorizar, porcentaje=porcentaje_api)
        except ConflictoDeDominio:
            raise

        # Escrituras locales en la misma transacción.
        _registrar_decision_autorizacion_interno(
            estudio.id_estudio,
            solicitud.id_obra_social_id,
            "Autorizada",
            porcentaje_cobertura=(
                Decimal(resultado_api.porcentaje_cobertura)
                if resultado_api.porcentaje_cobertura is not None
                else None
            ),
            solicitud=solicitud,
        )

        solicitud.estado = SolicitudEstado.AUTORIZADA
        solicitud.porcentaje_cobertura = (
            Decimal(resultado_api.porcentaje_cobertura)
            if resultado_api.porcentaje_cobertura is not None
            else None
        )
        solicitud.motivo_rechazo = None
        solicitud.save(
            update_fields=["estado", "porcentaje_cobertura", "motivo_rechazo", "fecha_actualizacion"]
        )

    # TODO (D-35, Feature 8): exclusividad con un Pago ya registrado para este
    # estudio (un Estudio no puede tener a la vez un Pago y una Autorizada).
    # Pendiente de implementar en Feature 8.

    return solicitud


def rechazar_solicitud(actor, id_solicitud: int, motivo: str) -> Solicitud:
    """ADMINISTRATIVO rechaza una solicitud de obra social (D-25).

    Exige un motivo no vacío (validado antes de llamar a la API). Mismo orden
    de bloqueo y transacción que autorizar_solicitud.
    """
    requiere_rol(actor, ADMINISTRATIVO)

    if not motivo or not motivo.strip():
        raise ErrorDeDominio("El motivo de rechazo es obligatorio.")

    with transaction.atomic():
        try:
            solicitud = (
                Solicitud.objects.select_for_update()
                .select_related("referencia_externa")
                .get(pk=id_solicitud)
            )
        except Solicitud.DoesNotExist as exc:
            raise RecursoNoEncontrado("Solicitud no encontrada.") from exc

        # Solo desde pendiente o desde en_reclamo con demanda presentada
        # (criterio P-59: desistida/autorizada/rechazada -> 409; la desistida
        # bloquea acciones del Administrativo, P-56).
        if solicitud.estado == SolicitudEstado.PENDIENTE:
            pass
        elif solicitud.estado == SolicitudEstado.EN_RECLAMO:
            if solicitud.demanda_presentada_en is None:
                raise ConflictoDeDominio(
                    "No se puede rechazar: la solicitud está 'en_reclamo' "
                    "pero la demanda aún no fue presentada."
                )
        else:
            raise ConflictoDeDominio(
                f"No se puede rechazar: la solicitud está '{solicitud.estado}'. "
                "Solo se puede rechazar desde pendiente o desde en_reclamo "
                "con demanda presentada."
            )

        estudio = solicitud.referencia_externa
        if estudio is None:
            raise ErrorDeDominio("La solicitud no referencia un Estudio válido.")

        estudio = Estudio.objects.select_for_update().get(pk=estudio.id_estudio)

        if estudio.estado not in [EstadoEstudio.CREADO, EstadoEstudio.PENDIENTE_AUTORIZACION]:
            raise ErrorDeDominio(
                f"El estudio no está en un estado que permita rechazar la solicitud "
                f"(estado actual: {estudio.estado})."
            )

        if not solicitud.url_rechazar:
            raise ErrorDeDominio("La solicitud no tiene URL de simulación de rechazar.")

        try:
            cliente = obtener_cliente("obras_sociales")
            cliente.rechazar_solicitud(url_rechazar=solicitud.url_rechazar, motivo=motivo.strip())
        except ConflictoDeDominio:
            raise

        _registrar_decision_autorizacion_interno(
            estudio.id_estudio,
            solicitud.id_obra_social_id,
            "Rechazada",
            motivo=motivo.strip(),
            solicitud=solicitud,
        )

        solicitud.estado = SolicitudEstado.RECHAZADA
        solicitud.motivo_rechazo = motivo.strip()
        solicitud.porcentaje_cobertura = None
        solicitud.save(
            update_fields=["estado", "motivo_rechazo", "porcentaje_cobertura", "fecha_actualizacion"]
        )

    return solicitud


def presentar_reclamo(actor, id_solicitud: int) -> Solicitud:
    """ADMINISTRATIVO presenta el reclamo de una solicitud en en_reclamo.

    Pasa la solicitud a tener demanda_presentada_en seteada. El estado
    sigue en_reclamo.

    Orden de operaciones:
    1. requiere_rol(ADMINISTRATIVO).
    2. transaction.atomic; select_for_update sobre la Solicitud sola, y
       después sobre el Estudio con su propia consulta (mismo patrón que
       autorizar_solicitud). Sin select_related en el lock.
    3. Dentro del lock, revalidar: solicitud existe (404); estado ==
       en_reclamo (409); demanda_presentada_en es None (409, "ya
       presentada"); archivo_demanda presente (409 claro si no hay
       archivo).
    4. Leer el archivo guardado dentro de un try: si falta en disco
       (OSError / FileNotFoundError), error claro (400).
    5. Llamar a presentar_demanda_con_pdf(id_solicitud_externa, pdf) del
       adaptador, mapeando los errores igual que en el Commit 6 (409 de
       la API, caída, timeout). Si la API falla: nada local.
    6. Solo si la API respondió bien: demanda_presentada_en =
       timezone.now(); save(update_fields=[...]). El estado sigue
       en_reclamo.
    7. Limitación documentada: si falla el guardado local tras la llamada
       ya hecha, la solicitud queda presentada en el módulo y sin reflejo
       local.
    """
    requiere_rol(actor, ADMINISTRATIVO)

    with transaction.atomic():
        # (a) Bloquear la Solicitud sola, sin select_related.
        try:
            solicitud = Solicitud.objects.select_for_update().get(pk=id_solicitud)
        except Solicitud.DoesNotExist as exc:
            raise RecursoNoEncontrado("Solicitud no encontrada.") from exc

        # (b) Leer el estudio y bloquearlo con select_for_update separado.
        estudio = solicitud.referencia_externa
        if estudio is None:
            raise ErrorDeDominio("La solicitud no referencia un Estudio válido.")
        estudio = Estudio.objects.select_for_update().get(pk=estudio.id_estudio)

        # Estado debe ser en_reclamo (dentro del lock).
        if solicitud.estado != SolicitudEstado.EN_RECLAMO:
            raise ConflictoDeDominio(
                f"No se puede presentar el reclamo: la solicitud está '{solicitud.estado}'. "
                "Solo se puede presentar desde en_reclamo."
            )

        # demanda_presentada_en debe ser None (no se presenta dos veces).
        if solicitud.demanda_presentada_en is not None:
            raise ConflictoDeDominio(
                "No se puede presentar el reclamo: la demanda ya fue presentada."
            )

        # Debe haber un archivo de reclamo cargado.
        if not solicitud.archivo_demanda:
            raise ConflictoDeDominio(
                "No se puede presentar el reclamo: no hay un archivo de reclamo cargado."
            )

        # Leer el archivo guardado.
        try:
            with solicitud.archivo_demanda.open("rb") as f:
                contenido = f.read()
        except (OSError, FileNotFoundError) as exc:
            raise ConflictoDeDominio(
                "No se puede presentar el reclamo: el archivo del reclamo no está disponible en el servidor."
            ) from exc

        # Llamar al adaptador. Si la API responde 409 (ya resuelta en el módulo),
        # se propaga sin cambios locales. Mismo patrón que autorizar_solicitud
        # (Commit 6): errores de conexión/timeout/otros se propagan tal cual.
        cliente = obtener_cliente("obras_sociales")
        cliente.presentar_demanda_con_pdf(
            id_solicitud=solicitud.id_solicitud_externa,
            pdf_bytes=contenido,
            nombre_archivo="reclamo.pdf",
        )

        # Escritura local solo si la API respondió bien.
        solicitud.demanda_presentada_en = timezone.now()
        solicitud.save(
            update_fields=["demanda_presentada_en", "fecha_actualizacion"]
        )

    return solicitud


def _borrar_archivo_si_existe(ruta: str) -> None:
    """Borra un archivo de disco si existe. No levanta si no existe ni si falla."""
    try:
        if ruta and os.path.exists(ruta):
            os.remove(ruta)
    except OSError:
        pass


def cargar_reclamo(actor, id_solicitud: int, pdf) -> Solicitud:
    """PACIENTE carga el PDF de un reclamo para una solicitud rechazada.

    Pasa la solicitud a en_reclamo y guarda el PDF. NO llama al adaptador.

    Orden de operaciones:
    1. requiere_rol(PACIENTE).
    2. Validar el PDF ANTES de abrir la transacción (extensión .pdf, firma
       %PDF- en los primeros bytes, máximo 5 MB). Leer con tope: no cargar en
       memoria más de 5 MB + 1 byte; si supera, rechazar con ErrorDeDominio
       (400, regla de dominio).
    3. transaction.atomic; select_for_update sobre la Solicitud y después
       sobre el Estudio (mismo orden que desistir/autorizar/rechazar).
    4. Dentro del lock, revalidar: pertenencia del Estudio al Paciente (403);
       estado == rechazada (409); que NO exista otra Solicitud del mismo
       Estudio en pendiente o en_reclamo (409 con mensaje claro, nunca
       IntegrityError).
    5. Nombre en disco generado por el servidor (uuid4 + ".pdf"); nunca usar
       el nombre del cliente. Guardar con ContentFile y save=False; si se
       reemplaza un archivo previo (segundo reclamo), borrarlo recién cuando
       la transacción confirme (transaction.on_commit).
    6. Pasar la Solicitud a en_reclamo, demanda_presentada_en = None, save().
    7. Si falla algo dentro de la transacción, borrar el archivo recién
       escrito (limpieza explícita). NO llama al adaptador.
    """
    requiere_rol(actor, PACIENTE)

    # --- Validar PDF ANTES de abrir la transacción ---
    MAX_PDF_SIZE = 5 * 1024 * 1024  # 5 MB

    # 1. Extensión .pdf
    nombre_cliente = getattr(pdf, 'name', '') or ''
    if not nombre_cliente.lower().endswith('.pdf'):
        raise ErrorDeDominio("El archivo debe tener extensión .pdf.")

    # 2. Lectura con tope: lee MAX + 1 bytes; si supera MAX, ErrorDeDominio.
    # No depende de pdf.size. Firma sobre contenido[:5].
    pdf.seek(0)
    contenido = pdf.read(MAX_PDF_SIZE + 1)
    if len(contenido) > MAX_PDF_SIZE:
        raise ErrorDeDominio(
            f"El PDF supera los 5 MB ({len(contenido)} bytes). "
            f"Máximo permitido: {MAX_PDF_SIZE} bytes."
        )

    # 3. Firma %PDF- en los primeros bytes del contenido leído.
    if contenido[:5] != b"%PDF-":
        raise ErrorDeDominio(
            "El archivo no tiene firma de PDF válida (debe comenzar con %PDF-)."
        )

    archivo_guardado_path = None

    try:
        with transaction.atomic():
            # (a) Bloquear la Solicitud sola, sin select_related.
            try:
                solicitud = Solicitud.objects.select_for_update().get(pk=id_solicitud)
            except Solicitud.DoesNotExist as exc:
                raise RecursoNoEncontrado("Solicitud no encontrada.") from exc

            # (b) Leer el estudio y bloquearlo con select_for_update separado.
            estudio = solicitud.referencia_externa
            if estudio is None:
                raise ErrorDeDominio("La solicitud no referencia un Estudio válido.")
            estudio = Estudio.objects.select_for_update().get(pk=estudio.id_estudio)

            # Pertenencia del estudio al Paciente autenticado (dentro del lock).
            try:
                paciente = Paciente.objects.get(id_usuario=actor)
            except Paciente.DoesNotExist as exc:
                raise PermisoDenegado("Usuario sin perfil de paciente asociado.") from exc

            if estudio.id_paciente_id != paciente.id_paciente:
                raise PermisoDenegado("La solicitud no pertenece a este paciente.")
            # D-43: un Estudio desistido no admite reclamo (lo reactivaría por la cobertura).
            if estudio_desistido(estudio.id_estudio):
                raise ConflictoDeDominio("Desististe de este estudio: no se puede reclamar a la obra social.")

            # Estado debe ser rechazada (dentro del lock).
            if solicitud.estado != SolicitudEstado.RECHAZADA:
                raise ConflictoDeDominio(
                    f"No se puede cargar reclamo: la solicitud está '{solicitud.estado}'. "
                    "Solo se puede reclamar desde rechazada."
                )

            # Que NO exista otra solicitud pendiente o en_reclamo del mismo estudio
            # (excluyendo la propia, que está rechazada). 409 claro, nunca IntegrityError.
            otra_solicitud = Solicitud.objects.filter(
                referencia_externa=estudio,
                estado__in=['pendiente', 'en_reclamo']
            ).exclude(pk=id_solicitud).exists()
            if otra_solicitud:
                raise ConflictoDeDominio(
                    "Ya existe otra solicitud pendiente o en reclamo para este estudio. "
                    "No se puede cargar un nuevo reclamo."
                )

            # Nombre en disco generado por el servidor (uuid4 + .pdf), nunca el del cliente
            nombre_disco = f"{uuid4().hex}.pdf"

            # Si hay un archivo previo (segundo reclamo), anotarlo para borrarlo en on_commit
            archivo_previo = None
            if solicitud.archivo_demanda:
                try:
                    archivo_previo = solicitud.archivo_demanda.path
                except ValueError:
                    archivo_previo = None

            # Guardar con ContentFile y save=False (el archivo se escribe en disco
            # pero el modelo no se guarda todavía)
            solicitud.archivo_demanda.save(nombre_disco, ContentFile(contenido), save=False)
            archivo_guardado_path = solicitud.archivo_demanda.path

            solicitud.demanda_presentada_en = None
            solicitud.estado = SolicitudEstado.EN_RECLAMO
            solicitud.save(
                update_fields=[
                    "archivo_demanda", "demanda_presentada_en",
                    "estado", "fecha_actualizacion",
                ]
            )

            # Borrar archivo previo recién cuando la transacción confirme
            if archivo_previo:
                transaction.on_commit(
                    lambda p=archivo_previo: _borrar_archivo_si_existe(p)
                )

    except Exception:
        # Si falló algo dentro de la transacción, borrar el archivo recién
        # escrito (limpieza explícita). La transacción ya hizo rollback de la BD.
        if archivo_guardado_path:
            _borrar_archivo_si_existe(archivo_guardado_path)
        raise

    return solicitud


def descargar_reclamo(actor, id_solicitud: int) -> bytes:
    """ADMINISTRATIVO o PACIENTE dueño descarga el PDF del reclamo.

    Orden de operaciones:
    1. requiere_rol(PACIENTE, ADMINISTRATIVO).
    2. Buscar la Solicitud por id_solicitud (404 si no existe).
    3. Validar pertenencia: PACIENTE debe ser dueño del Estudio
       (estudio.id_paciente.id_usuario_id == actor.pk); ADMINISTRATIVO puede
       descargar cualquier solicitud. Otro rol: 403. Paciente de otro dueño: 403.
    4. Validar que archivo_demanda exista (404 claro si no hay archivo).
    5. Leer el archivo con archivo_demanda.open("rb").
    6. Si el archivo falta en disco (OSError/FileNotFoundError), error claro
       (ConflictoDeDominio), nunca un traceback crudo.
    """
    requiere_rol(actor, PACIENTE, ADMINISTRATIVO)

    try:
        solicitud = Solicitud.objects.get(pk=id_solicitud)
    except Solicitud.DoesNotExist as exc:
        raise RecursoNoEncontrado("Solicitud no encontrada.") from exc

    estudio = solicitud.referencia_externa
    if estudio is None:
        raise ErrorDeDominio("La solicitud no referencia un Estudio válido.")

    # Validar pertenencia del estudio al Paciente autenticado.
    # Mismo mecanismo que requiere_rol: nombre persistido del rol
    # (actor.id_rol.nombre) comparado en forma exacta contra la constante
    # PACIENTE, sin normalización de texto. actor.rol es la property técnica
    # del frontend ('paciente', 'medico', 'gerente'), no el rol persistido.
    rol_nombre = getattr(getattr(actor, 'id_rol', None), 'nombre', None)
    if rol_nombre == PACIENTE:
        try:
            paciente = Paciente.objects.get(id_usuario=actor)
        except Paciente.DoesNotExist as exc:
            raise PermisoDenegado("Usuario sin perfil de Paciente.") from exc
        if estudio.id_paciente_id != paciente.id_paciente:
            raise PermisoDenegado("La solicitud no pertenece a este paciente.")

    # Debe haber un archivo de reclamo cargado.
    if not solicitud.archivo_demanda:
        raise RecursoNoEncontrado("La solicitud no tiene un archivo de reclamo.")

    # Leer el archivo guardado.
    try:
        with solicitud.archivo_demanda.open("rb") as f:
            return f.read()
    except (OSError, FileNotFoundError) as exc:
        raise ConflictoDeDominio(
            "El archivo del reclamo no está disponible en el servidor."
        ) from exc


def obtener_solicitud_estudio(actor, id_estudio: int) -> Solicitud:
    """PACIENTE dueño o ADMINISTRATIVO consulta la solicitud vigente de un Estudio.

    Orden de operaciones:
    1. requiere_rol(PACIENTE, ADMINISTRATIVO). Otro rol: 403.
    2. Buscar el Estudio por id_estudio (404 si no existe).
    3. Acceso decidido por rol con el mismo mecanismo de descargar_reclamo:
       actor.id_rol.nombre comparado en forma exacta contra la constante
       PACIENTE (nunca por la property actor.rol ni por la existencia del
       perfil). PACIENTE exige perfil de Paciente (403 si falta) y ser
       dueño del Estudio (403 si no); ADMINISTRATIVO consulta cualquiera
       sin consultar Paciente.
    4. Devolver la solicitud vigente: la pendiente o en_reclamo si existe
       (a lo sumo una por Estudio, por la restricción única parcial del
       modelo); si no hay ninguna activa, la más reciente por id_solicitud
       (AutoField monotónico; fecha_creacion puede empatar). Sin
       solicitudes: 404 claro.
    """
    requiere_rol(actor, PACIENTE, ADMINISTRATIVO)

    try:
        estudio = Estudio.objects.get(pk=id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio no encontrado.") from exc

    rol_nombre = getattr(getattr(actor, 'id_rol', None), 'nombre', None)
    if rol_nombre == PACIENTE:
        try:
            paciente = Paciente.objects.get(id_usuario=actor)
        except Paciente.DoesNotExist as exc:
            raise PermisoDenegado("Usuario sin perfil de Paciente.") from exc
        if estudio.id_paciente_id != paciente.id_paciente:
            raise PermisoDenegado("La solicitud no pertenece a este paciente.")

    # Solicitud vigente: activa (pendiente o en_reclamo) primero. La
    # restricción única parcial garantiza a lo sumo una por Estudio, así
    # que esta consulta devuelve una fila o nada; el orden explícito la
    # vuelve determinista de todos modos. Sin activas, la más reciente.
    activa = (Solicitud.objects
              .filter(referencia_externa=estudio)
              .filter(estado__in=[SolicitudEstado.PENDIENTE,
                                  SolicitudEstado.EN_RECLAMO])
              .order_by('-id_solicitud')
              .first())
    if activa is not None:
        return activa
    solicitud = (Solicitud.objects
                 .filter(referencia_externa=estudio)
                 .order_by('-id_solicitud')
                 .first())
    if solicitud is None:
        raise RecursoNoEncontrado("El estudio no tiene solicitudes de obra social.")
    return solicitud


def listar_solicitudes(actor, estado: Optional[str] = None, pagina: int = 1, por_pagina: int = 20):
    """ADMINISTRATIVO lista solicitudes con filtro opcional por estado.

    Orden de operaciones:
    1. requiere_rol(ADMINISTRATIVO). PACIENTE y Médico: 403.
    2. Validar estado contra SolicitudEstado.values si se proporciona (400 ErrorDeDominio si inválido).
    3. Paginación: pagina >= 1, por_pagina 1..100 (tope).
    4. Orden: -id_solicitud (más recientes primero).
    5. Response: lista de SolicitudOut con reclamo_cargado y demanda_presentada_en; nunca la ruta del archivo.
    """
    requiere_rol(actor, ADMINISTRATIVO)

    # Validar estado contra los valores permitidos
    if estado is not None:
        estados_validos = [c[0] for c in SolicitudEstado.choices]
        if estado not in estados_validos:
            raise ErrorDeDominio(f"Estado inválido: '{estado}'. Valores permitidos: {', '.join(estados_validos)}")

    # Validar y normalizar paginación
    if pagina < 1:
        pagina = 1
    if por_pagina < 1:
        por_pagina = 20
    if por_pagina > 100:
        por_pagina = 100

    qs = Solicitud.objects.select_related('id_obra_social').all().order_by('-id_solicitud')
    if estado is not None:
        qs = qs.filter(estado=estado)

    offset = (pagina - 1) * por_pagina
    return list(qs[offset:offset + por_pagina])
