"""CT-04/05: asignación interna; selección automática de lote sigue P-24."""
from django.db import transaction
from config.errores import ErrorDeDominio
from extracciones.models import Muestra
from .models import CAPACIDAD_LOTE, SampleSet, CambioEstadoSampleSet


class MuestraYaAsignada(ErrorDeDominio):
    """La Muestra ya pertenece a otro lote (CT-04)."""


class LoteSinCapacidad(ErrorDeDominio):
    """El lote está sellado, lleno o congelado para el envío (CT-05): el armado prueba el siguiente."""


@transaction.atomic
def _asignar_muestra_a_lote(*, id_muestra, id_lote):
    muestra = Muestra.objects.select_for_update().get(pk=id_muestra)
    lote = SampleSet.objects.select_for_update().get(pk=id_lote)
    if muestra.id_sample_set_id == lote.pk:
        return muestra
    if muestra.id_sample_set_id is not None:
        raise MuestraYaAsignada("La muestra ya pertenece a un lote.")
    if muestra.estado_logistico != Muestra.EstadoLogistico.RECIBIDA:
        raise ErrorDeDominio("La muestra debe haber llegado al laboratorio.")
    if muestra.id_transportista_id is None:
        raise ErrorDeDominio("Debe conservarse el transportista de origen.")
    if lote.sellado or lote.muestras.count() >= CAPACIDAD_LOTE:
        raise LoteSinCapacidad("Lote sellado o sin capacidad.")
    if lote.fecha_listo_envio is not None or lote.fecha_autorizacion_ministerio is not None:
        raise LoteSinCapacidad("El lote ya está en condiciones de envío: no admite Muestras.")
    if muestra.es_insuficiente:
        # P-37 (CT provisorio): la Muestra insuficiente no entra en un lote; queda para el remuestreo (E18).
        raise ErrorDeDominio("Muestra insuficiente: no se asigna a un lote.")
    muestra.id_sample_set = lote
    muestra.save(update_fields=['id_sample_set', 'fecha_actualizacion'])
    _registrar_estado_lote(lote)
    return muestra


def _registrar_estado_lote(lote):
    """Invocar dentro de la transacción y bloqueo del lote de la operación concreta."""
    return CambioEstadoSampleSet.objects.create(sample_set=lote,
        cantidad=lote.muestras.count(), sellado=lote.sellado, localizacion=lote.localizacion)
