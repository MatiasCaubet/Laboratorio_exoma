"""O26: persistencia mínima de operación y procedencia, CT de fase02."""
from django.db import transaction
from config.errores import ErrorDeDominio
from .models import Pago, Autorizacion, RegistroFinanciero


@transaction.atomic
def _registrar_pago(id_pago):
    pago = Pago.objects.select_for_update().get(pk=id_pago)
    return RegistroFinanciero.objects.get_or_create(pago=pago)[0]


@transaction.atomic
def _registrar_cobertura(id_autorizacion):
    autorizacion = Autorizacion.objects.select_for_update().get(pk=id_autorizacion)
    # No modificar ni borrar la identidad de una operación ya registrada.
    existente = RegistroFinanciero.objects.filter(autorizacion=autorizacion).first()
    if existente:
        return existente
    from estudios.models import Estudio
    estudio = Estudio.objects.select_for_update().get(pk=autorizacion.id_estudio_id)
    if autorizacion.resultado != Autorizacion.Resultado.AUTORIZADA or estudio.id_obra_social_id is None:
        raise ErrorDeDominio("La cobertura requiere autorización y obra social.")
    return RegistroFinanciero.objects.create(autorizacion=autorizacion, obra_social_id=estudio.id_obra_social_id)
