from datetime import datetime
from zoneinfo import ZoneInfo
from django.test import TestCase
from django.db import IntegrityError,transaction
from config.factories import estudio
from config.errores import ErrorDeDominio
from .models import Provincia, CentroDeExtraccion, Turno
from .services import validar_bloque_turno


class TurnosTests(TestCase):
    def test_bloques_y_calendario(self):
        zona=ZoneInfo('America/Argentina/Buenos_Aires')
        valido=datetime(2026,11,16,9,15,tzinfo=zona)
        validar_bloque_turno(valido,es_feriado=lambda _:False)
        for fecha,calendario in [(valido,None),(valido,lambda _:True),
                (valido.replace(minute=7),lambda _:False),
                (valido.replace(day=15),lambda _:False),
                (valido.replace(hour=20,minute=0),lambda _:False),
                (valido.replace(hour=8,minute=45),lambda _:False)]:
            with self.assertRaises(ErrorDeDominio):
                validar_bloque_turno(fecha,es_feriado=calendario)

    def test_integridad_ocupacion_y_cancelacion(self):
        e=estudio()
        centro=CentroDeExtraccion.objects.create(ubicacion='Prueba',id_provincia=Provincia.objects.create(nombre='Prueba'))
        datos=dict(id_estudio=e,id_centro_de_extraccion=centro,
                   fecha_hora=datetime(2026,11,16,9,tzinfo=ZoneInfo('America/Argentina/Buenos_Aires')))
        t=Turno.objects.create(**datos)
        with self.assertRaises(IntegrityError),transaction.atomic():
            Turno.objects.create(**datos)
        t.cancelado=True;t.save()
        Turno.objects.create(**datos)
        with self.assertRaises(IntegrityError),transaction.atomic():
            Turno.objects.filter(pk=t.pk).update(inasistencia=True)
