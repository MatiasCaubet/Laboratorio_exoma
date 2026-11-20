"""Servicios de gestión económica: presupuestos, obras sociales, autorizaciones."""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from config.errores import ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado
from usuarios.services import requiere_rol
from usuarios.roles import ADMINISTRATIVO, PACIENTE
from estudios.models import Estudio
from estudios.estados import EstadoEstudio
from .models import Presupuesto, Autorizacion, ObraSocial, RegistroFinanciero
from .integridad import _registrar_cobertura


def emitir_presupuesto(actor, payload) -> Presupuesto:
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

    # Actualizar modalidad económica del estudio
    estudio.modalidad_economica = "particular"
    estudio.save(update_fields=["modalidad_economica", "fecha_actualizacion"])

    return presupuesto


def obtener_presupuesto(actor, id_estudio: int):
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

    return presupuesto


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


@transaction.atomic
def registrar_decision_autorizacion(actor, payload):
    """Registra la decisión de obra social (Autorizada/Rechazada). Solo ADMINISTRATIVO."""
    requiere_rol(actor, ADMINISTRATIVO)

    try:
        estudio = Estudio.objects.select_for_update().get(pk=payload.id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio no encontrado.") from exc

    # Validar estado: Creado o Pendiente de autorización
    if estudio.estado not in [EstadoEstudio.CREADO, EstadoEstudio.PENDIENTE_AUTORIZACION]:
        raise ErrorDeDominio("El estudio no está en un estado que permita registrar autorización.")

    try:
        obra_social = ObraSocial.objects.get(pk=payload.id_obra_social)
    except ObraSocial.DoesNotExist as exc:
        raise RecursoNoEncontrado("Obra social no encontrada.") from exc

    if payload.resultado not in ["Autorizada", "Rechazada"]:
        raise ErrorDeDominio("Resultado inválido. Debe ser 'Autorizada' o 'Rechazada'.")

    # Crear registro de autorización (sin id_obra_social - se guarda en RegistroFinanciero)
    autorizacion = Autorizacion.objects.create(
        id_estudio=estudio,
        resultado=payload.resultado,
    )

    if payload.resultado == "Autorizada":
        # IMPORTANTE: Asignar obra social y modalidad ANTES de invocar _registrar_cobertura
        # porque integridad.py exige estudio.id_obra_social_id no nulo
        estudio.id_obra_social = obra_social
        estudio.modalidad_economica = "obra_social"
        estudio.save(update_fields=["id_obra_social", "modalidad_economica", "fecha_actualizacion"])

        # Invocar primitiva de integridad para generar RegistroFinanciero (O26)
        _registrar_cobertura(autorizacion.id_autorizacion)

        # Cambiar estado a Turno sacado (habilita reserva de turno - Fase 9)
        # Nota: La transición real la maneja el servicio de extracciones; aquí solo preparamos
        # El estado se cambiará cuando el paciente reserve el turno
    else:  # Rechazada
        # NO invoca _registrar_cobertura
        # El estudio queda en Pendiente de autorización (o vuelve a Por pagar si era particular)
        if estudio.estado == EstadoEstudio.CREADO:
            estudio.estado = EstadoEstudio.PENDIENTE_AUTORIZACION
            estudio.save(update_fields=["estado", "fecha_actualizacion"])

    return autorizacion


def listar_autorizaciones(actor, id_estudio: int = None):
    """Lista las autorizaciones registradas. Solo ADMINISTRATIVO."""
    requiere_rol(actor, ADMINISTRATIVO)

    queryset = Autorizacion.objects.select_related("id_estudio").order_by("-fecha_creacion")
    if id_estudio:
        queryset = queryset.filter(id_estudio=id_estudio)

    return list(queryset)