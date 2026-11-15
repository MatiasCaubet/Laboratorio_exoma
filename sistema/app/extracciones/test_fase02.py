from datetime import date
from decimal import Decimal
from unittest.mock import patch
from django.test import TestCase
from config.factories import estudio, usuario
from config.errores import TransicionInvalida
from usuarios.roles import TRANSPORTISTA
from estudios.models import Patologia, Investiga
from .models import Provincia, CentroDeExtraccion, Turno, Muestra, CambioEstadoMuestra
from .integridad import _transicionar_muestra
from django.utils import timezone


class CondicionesHistorialTests(TestCase):
    def setUp(self):
        self.e=estudio()
        centro=CentroDeExtraccion.objects.create(ubicacion='Prueba',id_provincia=Provincia.objects.create(nombre='Prueba'))
        turno=Turno.objects.create(id_estudio=self.e,id_centro_de_extraccion=centro,fecha_hora=timezone.now())
        self.m=Muestra.objects.create(id_turno=turno,estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)

    def test_e18_y_e19_sin_decidir_momento(self):
        self.assertIsNone(self.m.es_insuficiente)
        self.m.volumen_ml=Decimal('1.99');self.assertTrue(self.m.es_insuficiente)
        self.m.volumen_ml=Decimal('2');self.assertFalse(self.m.es_insuficiente)
        paciente=self.e.id_paciente
        paciente.fecha_nacimiento=date(2026,7,31);paciente.save()
        p=Patologia.objects.create(nombre='Pompe')
        Investiga.objects.create(id_estudio=self.e,id_patologia=p)
        self.assertTrue(self.m.es_pompe_urgente(fecha_referencia=date(2026,11,29)))
        self.assertFalse(self.m.es_pompe_urgente(fecha_referencia=date(2026,11,30)))
        with self.assertRaises(ValueError):
            self.m.es_pompe_urgente(fecha_referencia=date(2026,7,30))

    def test_historia_muestra_atomica(self):
        trans=usuario('trans',TRANSPORTISTA)
        _transicionar_muestra(id_muestra=self.m.pk,estado_esperado=self.m.estado_logistico,
            destino=Muestra.EstadoLogistico.EN_TRANSPORTE,id_transportista=trans.pk)
        with patch('extracciones.integridad.CambioEstadoMuestra.objects.create',side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                _transicionar_muestra(id_muestra=self.m.pk,estado_esperado=Muestra.EstadoLogistico.EN_TRANSPORTE,
                    destino=Muestra.EstadoLogistico.RECIBIDA)
        self.m.refresh_from_db()
        self.assertEqual(self.m.estado_logistico,Muestra.EstadoLogistico.EN_TRANSPORTE)
        self.assertEqual(CambioEstadoMuestra.objects.count(),1)
        with self.assertRaises(TransicionInvalida):
            _transicionar_muestra(id_muestra=self.m.pk,estado_esperado=self.m.estado_logistico,
                destino=Muestra.EstadoLogistico.PROCESANDO_FACILITY)
