"""Infraestructura de fase 02; no endpoint de reserva ni disparadores externos."""
from django.db import transaction, IntegrityError
from config.errores import ErrorDeDominio, TransicionInvalida
from .models import Turno, CentroDeExtraccion, Muestra, CambioEstadoMuestra
from .calendario import validar_bloque_turno


@transaction.atomic
def _persistir_turno(*, id_estudio, id_centro, fecha_hora, es_feriado):
    """Servicio de fase09 valida actor/habilitación y transición P-13 antes de llamar."""
    validar_bloque_turno(fecha_hora, es_feriado=es_feriado)
    # Serializa las reservas por centro; la restricción única protege también escrituras directas.
    centro = CentroDeExtraccion.objects.select_for_update().get(pk=id_centro)
    if Turno.objects.filter(id_centro_de_extraccion=centro, fecha_hora=fecha_hora, cancelado=False).exists():
        raise TransicionInvalida("Horario ocupado.")
    try:
        with transaction.atomic():
            return Turno.objects.create(id_estudio_id=id_estudio,
                id_centro_de_extraccion=centro, fecha_hora=fecha_hora)
    except IntegrityError as exc:
        raise TransicionInvalida("Horario ocupado.") from exc


@transaction.atomic
def _transicionar_muestra(*, id_muestra, estado_esperado, destino, id_transportista=None):
    """O33: recogida, llegada, retiro de FedEx (D-24, fase 10) e inicio del procesamiento en la Facility
    (D-44, P-03 provisorio: lo registra el Administrativo)."""
    from django.utils import timezone
    muestra = Muestra.objects.select_for_update().get(pk=id_muestra)
    permitidas = {
        Muestra.EstadoLogistico.LISTO_PARA_RETIRAR: Muestra.EstadoLogistico.EN_TRANSPORTE,
        Muestra.EstadoLogistico.EN_TRANSPORTE: Muestra.EstadoLogistico.RECIBIDA,
        Muestra.EstadoLogistico.RECIBIDA: Muestra.EstadoLogistico.EN_VIAJE_FACILITY,
        Muestra.EstadoLogistico.EN_VIAJE_FACILITY: Muestra.EstadoLogistico.PROCESANDO_FACILITY,
    }
    if muestra.estado_logistico != estado_esperado or permitidas.get(estado_esperado) != destino:
        raise TransicionInvalida("Transición de muestra no respaldada.")
    if destino == Muestra.EstadoLogistico.EN_TRANSPORTE:
        from usuarios.models import Usuario
        from usuarios.roles import TRANSPORTISTA
        if not Usuario.objects.filter(pk=id_transportista, id_rol__nombre=TRANSPORTISTA).exists():
            raise ErrorDeDominio("Debe conservarse un transportista válido.")
        muestra.id_transportista_id = id_transportista
    if muestra.id_transportista_id is None:
        raise ErrorDeDominio("Origen de transporte requerido.")
    muestra.estado_logistico = destino
    campos = ['estado_logistico', 'id_transportista', 'fecha_actualizacion']
    if destino == Muestra.EstadoLogistico.EN_TRANSPORTE:
        muestra.fecha_recogida = timezone.now()
        campos.append('fecha_recogida')
    elif destino == Muestra.EstadoLogistico.RECIBIDA:
        muestra.fecha_llegada_central = timezone.now()
        campos.append('fecha_llegada_central')
    muestra.save(update_fields=campos)
    CambioEstadoMuestra.objects.create(muestra=muestra, estado=destino)
    return muestra


@transaction.atomic
def _crear_muestra_avisada(*, id_turno, volumen_ml=None):
    """V09 pasos 3–6 (fase 09, CT): al recibir el aviso del Bot se crea la Muestra del turno en «Listo para
    retirar». Una sola Muestra por turno. El volumen lo registra un actor pendiente (P-02)."""
    turno = Turno.objects.select_for_update().get(pk=id_turno)
    if turno.cancelado or turno.inasistencia:
        raise TransicionInvalida("El turno no está activo.")
    if Muestra.objects.filter(id_turno=turno).exists():
        raise TransicionInvalida("El turno ya tiene una Muestra avisada.")
    muestra = Muestra.objects.create(id_turno=turno, volumen_ml=volumen_ml,
                                     estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
    CambioEstadoMuestra.objects.create(muestra=muestra, estado=muestra.estado_logistico)
    return muestra
