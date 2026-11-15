"""
Tests del módulo logistica.
Casos por escenario ESC-19, ESC-20, ESC-44, ESC-45, ESC-71, ESC-72, ESC-21, ESC-22, ESC-23.
"""
from django.test import TestCase


class LogisticaTests(TestCase):
    def test_esc19_orden_dia_transportista(self):
        # ESC-19 Transportista consulta Orden del día
        self.skipTest("Servicios funcionales de fase 10 pendientes")

    def test_esc20_llegada_completa_sample_set(self):
        # ESC-20 llegada completa sample set a 10
        self.skipTest("Servicios funcionales de fase 10 pendientes")

    def test_esc44_llegada_deja_incompleto(self):
        # ESC-44 sample set incompleto espera
        self.skipTest("Servicios funcionales de fase 10 pendientes")

    def test_esc45_pompe_urgente(self):
        # ESC-45 Pompe urgente <4 meses sale con muestras disponibles
        self.skipTest("Servicios funcionales de fase 10 pendientes")

    def test_esc71_32_muestras(self):
        # ESC-71 32 muestras => 10+10+10+2
        self.skipTest("Servicios funcionales de fase 10 pendientes")

    def test_esc72_mezcla_transportistas(self):
        # ESC-72 3 + 7 completan 10 conservando origen
        self.skipTest("Servicios funcionales de fase 10 pendientes")

    def test_ct04_muestra_no_en_dos_lotes(self):
        # CT-04 exclusividad de Muestra por lote
        self.skipTest("Servicios funcionales de fase 10 pendientes")

    def test_ct05_capacidad_concurrencia(self):
        # CT-05 capacidad ante concurrencia
        self.skipTest("Servicios funcionales de fase 10 pendientes")

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime
from zoneinfo import ZoneInfo
from django.db import connection, close_old_connections
from django.test import TransactionTestCase
from config.factories import estudio, usuario
from config.errores import ErrorDeDominio
from usuarios.roles import TRANSPORTISTA
from extracciones.models import Provincia, CentroDeExtraccion, Turno, Muestra
from .models import SampleSet
from .integridad import _asignar_muestra_a_lote


class IntegridadLotesTests(TransactionTestCase):
    def setUp(self):
        e=estudio()
        self.transportista=usuario('transporte',TRANSPORTISTA)
        centro=CentroDeExtraccion.objects.create(ubicacion='Prueba',id_provincia=Provincia.objects.create(nombre='Prueba'))
        self.turno=Turno.objects.create(id_estudio=e,id_centro_de_extraccion=centro,
            fecha_hora=datetime(2026,11,16,9,tzinfo=ZoneInfo('America/Argentina/Buenos_Aires')))
        self.lote=SampleSet.objects.create()

    def muestra(self):
        return Muestra.objects.create(id_turno=self.turno,id_transportista=self.transportista,
            estado_logistico=Muestra.EstadoLogistico.RECIBIDA)

    def test_capacidad_exclusividad_y_sellado(self):
        for _ in range(10):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk,id_lote=self.lote.pk)
        with self.assertRaises(ErrorDeDominio):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk,id_lote=self.lote.pk)
        otro=SampleSet.objects.create(sellado=True)
        with self.assertRaises(ErrorDeDominio):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk,id_lote=otro.pk)
        with self.assertRaises(ErrorDeDominio):
            _asignar_muestra_a_lote(id_muestra=self.lote.muestras.first().pk,id_lote=otro.pk)
        self.assertEqual(self.lote.muestras.count(),10)

    def carrera(self, pares):
        if connection.vendor != 'postgresql':
            self.skipTest('Bloqueos reales requieren PostgreSQL aislado')
        barrera=Barrier(2)
        def asignar(par):
            close_old_connections()
            try:
                barrera.wait(timeout=10)
                _asignar_muestra_a_lote(id_muestra=par[0],id_lote=par[1])
                return True
            except ErrorDeDominio:
                return False
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(asignar,pares))

    def test_ct05_concurrencia_ultima_plaza(self):
        for _ in range(9):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk,id_lote=self.lote.pk)
        resultados=self.carrera([(self.muestra().pk,self.lote.pk),(self.muestra().pk,self.lote.pk)])
        self.assertEqual(sorted(resultados),[False,True])
        self.assertEqual(self.lote.muestras.count(),10)

    def test_ct04_concurrencia_misma_muestra(self):
        m=self.muestra(); otro=SampleSet.objects.create()
        resultados=self.carrera([(m.pk,self.lote.pk),(m.pk,otro.pk)])
        self.assertEqual(sorted(resultados),[False,True])


    def test_historial_lote_derivado(self):
        self.assertEqual(self.lote.estado_cantidad,SampleSet.EstadoCantidad.INCOMPLETO)
        for _ in range(10):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk,id_lote=self.lote.pk)
        self.assertEqual(self.lote.estado_cantidad,SampleSet.EstadoCantidad.COMPLETO)
        self.assertEqual(self.lote.historial_estados.count(),10)
        self.assertEqual(self.lote.historial_estados.latest('pk').cantidad,10)

    def test_turno_concurrente(self):
        if connection.vendor != 'postgresql':
            self.skipTest('Bloqueos reales requieren PostgreSQL aislado')
        from extracciones.integridad import _persistir_turno
        fecha=self.turno.fecha_hora.replace(minute=15)
        barrera=Barrier(2)
        def reservar(_):
            close_old_connections()
            try:
                barrera.wait(timeout=10)
                _persistir_turno(id_estudio=self.turno.id_estudio_id,
                    id_centro=self.turno.id_centro_de_extraccion_id,fecha_hora=fecha,es_feriado=lambda _:False)
                return True
            except ErrorDeDominio:
                return False
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados=list(pool.map(reservar,range(2)))
        self.assertEqual(sorted(resultados),[False,True])
