"""CT-04/05: asignación interna; selección automática de lote sigue P-24."""
from django.db import transaction
from config.errores import ErrorDeDominio
from extracciones.models import Muestra
from .models import SampleSet, CambioEstadoSampleSet


@transaction.atomic
def _asignar_muestra_a_lote(*, id_muestra, id_lote):
    muestra = Muestra.objects.select_for_update().get(pk=id_muestra)
    lote = SampleSet.objects.select_for_update().get(pk=id_lote)
    if muestra.id_sample_set_id == lote.pk:
        return muestra
    if muestra.id_sample_set_id is not None:
        raise ErrorDeDominio("La muestra ya pertenece a un lote.")
    if muestra.estado_logistico != Muestra.EstadoLogistico.RECIBIDA:
        raise ErrorDeDominio("La muestra debe haber llegado al laboratorio.")
    if muestra.id_transportista_id is None:
        raise ErrorDeDominio("Debe conservarse el transportista de origen.")
    if lote.sellado or lote.muestras.count() >= 10:
        raise ErrorDeDominio("Lote sellado o sin capacidad.")
    muestra.id_sample_set = lote
    muestra.save(update_fields=['id_sample_set', 'fecha_actualizacion'])
    _registrar_estado_lote(lote)
    return muestra


def _registrar_estado_lote(lote):
    """Invocar dentro de la transacción y bloqueo del lote de la operación concreta."""
    return CambioEstadoSampleSet.objects.create(sample_set=lote,
        cantidad=lote.muestras.count(), sellado=lote.sellado, localizacion=lote.localizacion)
