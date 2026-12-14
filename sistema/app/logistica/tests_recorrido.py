"""Orden de paradas por cercanía (CT, P-26 provisorio, 2026-12-09; desde D-51 solo la usa el seed de demo) y armado
de la Orden con la API de Recorridos (D-51). Planes: plan-orden-por-cercania.md y plan-orden-con-api-recorridos.md."""
from datetime import timedelta

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from config.factories import estudio, usuario
from extracciones.models import CentroDeExtraccion, Muestra, Provincia, Turno
from usuarios.roles import TRANSPORTISTA

from .recorrido import distancia_km, ordenar_por_cercania

LA_PLATA = (-34.9214, -57.9545)


class _C:
    def __init__(self, nombre, lat, lon, pk=1):
        self.nombre, self.lat, self.lon, self.pk = nombre, lat, lon, pk


class OrdenarPorCercaniaTests(SimpleTestCase):
    def test_vecino_mas_cercano_desde_el_laboratorio(self):
        quilmes = _C("Quilmes", -34.723, -58.254)
        mdp = _C("Mar del Plata", -38.0055, -57.5426)
        city_bell = _C("City Bell", -34.872, -58.0475)
        centro = _C("La Plata Centro", -34.9205, -57.9536)
        orden = ordenar_por_cercania([quilmes, mdp, city_bell, centro], LA_PLATA)
        self.assertEqual([c.nombre for c in orden], ["La Plata Centro", "City Bell", "Quilmes", "Mar del Plata"])

    def test_sin_punto_al_final_por_nombre(self):
        a, b = _C("B sin punto", None, None, 2), _C("A sin punto", None, None, 3)
        cerca = _C("Cerca", -34.92, -57.95)
        self.assertEqual([c.nombre for c in ordenar_por_cercania([a, cerca, b], LA_PLATA)],
                         ["Cerca", "A sin punto", "B sin punto"])

    def test_distancia(self):
        self.assertAlmostEqual(distancia_km(LA_PLATA, LA_PLATA), 0)
        self.assertTrue(330 < distancia_km(LA_PLATA, (-38.0055, -57.5426)) < 380)


class GenerarOrdenTests(TestCase):
    def setUp(self):
        self.transportista = usuario("trans-r", TRANSPORTISTA)
        self.ba = Provincia.objects.create(nombre="Buenos Aires", id_usuario=self.transportista)
        self.lejos = CentroDeExtraccion.objects.create(nombre="Lejos", ubicacion="x", id_provincia=self.ba,
                                                       lat=-38.0, lon=-57.5)
        self.cerca = CentroDeExtraccion.objects.create(nombre="Cerca", ubicacion="y", id_provincia=self.ba,
                                                       lat=-34.92, lon=-57.95)
        self.vacio = CentroDeExtraccion.objects.create(nombre="Vacío", ubicacion="z", id_provincia=self.ba,
                                                       lat=-34.8, lon=-58.0)

    def lista(self, centro, n):
        e = estudio(medico=usuario(f"med-{n}"), paciente_usuario=usuario(f"pac-{n}", "Paciente"))
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                     fecha_hora=timezone.now() - timedelta(hours=2))
        Muestra.objects.create(id_turno=turno, volumen_ml=3, estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)

    def test_solo_centros_con_muestras_en_el_orden_de_la_api(self):
        """D-51: el armado ya no ordena por cercanía; usa la API de Recorridos (acá, un doble de sur a norte)."""
        from logistica.services import generar_orden_del_dia_de_provincia
        from logistica.tests_ordenes import con_api
        self.lista(self.cerca, 1)
        self.lista(self.lejos, 2)
        fecha = timezone.localdate() + timedelta(days=1)
        while fecha.weekday() >= 5:
            fecha += timedelta(days=1)
        from unittest import mock
        with mock.patch("extracciones.calendario.preparar"), con_api(), \
                mock.patch("extracciones.calendario.es_feriado", return_value=False):
            resultado = generar_orden_del_dia_de_provincia(id_provincia=self.ba.pk, fecha=fecha)
        orden = resultado["orden"]
        self.assertEqual([r.id_centro_de_extraccion.nombre for r in orden.recorre_set.order_by("posicion")],
                         ["Lejos", "Cerca"])                   # «Vacío» no tiene Muestras
        self.assertFalse(orden.orden_por_cercania)
        self.assertIs(orden.optimizacion_simulada, False)

    def test_sin_muestras_no_hay_orden(self):
        from config.errores import TransicionInvalida
        from logistica.services import generar_orden_del_dia_de_provincia
        from unittest import mock
        fecha = timezone.localdate() + timedelta(days=1)
        while fecha.weekday() >= 5:
            fecha += timedelta(days=1)
        with mock.patch("extracciones.calendario.preparar"), \
                mock.patch("extracciones.calendario.es_feriado", return_value=False), \
                self.assertRaisesMessage(TransicionInvalida, "No hay muestras listas"):
            generar_orden_del_dia_de_provincia(id_provincia=self.ba.pk, fecha=fecha)
