from django.test import TestCase
from django.db import IntegrityError, transaction
from config.factories import estudio
from config.errores import ErrorDeDominio
from .models import Pago, ObraSocial, Autorizacion, RegistroFinanciero
from .integridad import _registrar_pago, _registrar_cobertura


class RegistroFinancieroTests(TestCase):
    def test_o26_pago_cobertura_y_conservacion(self):
        e = estudio()
        pago = Pago.objects.create(id_estudio=e, importe=500, origen='Particular')
        registro = _registrar_pago(pago.pk)
        self.assertEqual(_registrar_pago(pago.pk).pk, registro.pk)
        with self.assertRaises(ValueError):
            registro.save()
        with self.assertRaises(ValueError):
            registro.delete()
        a = Autorizacion.objects.create(id_estudio=e, resultado='Rechazada')
        with self.assertRaises(ErrorDeDominio):
            _registrar_cobertura(a.pk)
        a.resultado='Autorizada'; a.save()
        os = ObraSocial.objects.create(nombre='Prueba', porcentaje_cobertura=100)
        e.id_obra_social=os; e.save()
        cobertura = _registrar_cobertura(a.pk)
        self.assertEqual(_registrar_cobertura(a.pk).pk,cobertura.pk)
        self.assertEqual(cobertura.obra_social_id,os.pk)
        self.assertEqual(Pago.objects.count(),1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            RegistroFinanciero.objects.create()
