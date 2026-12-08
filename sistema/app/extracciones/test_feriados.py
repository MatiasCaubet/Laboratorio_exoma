"""Calendario oficial de feriados (D-42) y mapa de Centros (V07 paso 1, ESC-15 ep. 1). Sin red: el cliente HTTP se
prueba con httpx.MockTransport y el calendario con un cliente falso."""
import os
from datetime import date, timedelta
from io import StringIO
from unittest import mock

import httpx
from django.core.management import call_command
from django.db import connection
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from config.errores import ErrorDeDominio, IntegracionNoDisponible, PermisoDenegado
from integraciones import obtener_cliente
from integraciones.feriados.protocolo import CalendarioAnual, FeriadoOficial, interpretar

from . import calendario, services
from .models import CalendarioFeriados
from .test_fase09 import BaseExtracciones, proximo_habil


def _json(anio, *items):
    return {"mainEntity": {"itemListElement": [
        {"item": {"name": nombre, "startDate": fecha, "additionalProperty": {"name": "tipo", "value": tipo}}}
        for fecha, nombre, tipo in items]}, "temporalCoverage": str(anio)}


class ClienteFalso:
    """Registra cuántas veces se consultó y si alguna fue dentro de una transacción abierta por el código."""

    def __init__(self, feriados=(), *, publicado=True, falla=False):
        self.feriados, self.publicado, self.falla, self.llamadas = list(feriados), publicado, falla, 0
        self.base_atomic = len(connection.atomic_blocks)   # el TestCase ya tiene sus propios bloques
        self.dentro_de_transaccion = False

    def calendario(self, anio):
        self.llamadas += 1
        self.dentro_de_transaccion |= len(connection.atomic_blocks) > self.base_atomic
        if self.falla:
            raise IntegracionNoDisponible("La integración Feriados no responde.", servicio="Feriados")
        return CalendarioAnual(anio=anio, publicado=self.publicado,
                               feriados=[f for f in self.feriados if f.fecha.year == anio])


def _con_cliente(test, cliente):
    parche = mock.patch("integraciones.obtener_cliente", return_value=cliente)
    parche.start()
    test.addCleanup(parche.stop)
    return cliente


class InterpretacionTests(TestCase):
    def test_toma_solo_el_anio_pedido_y_normaliza_el_tipo(self):
        cuerpo = _json(2026, ("2026-05-25", "Día de la Revolución de Mayo", "inamovible"),
                       ("2027-01-01", "Año nuevo", "inamovible"), ("2026-07-10", "Puente", "Turistico"),
                       ("sin-fecha", "Roto", "inamovible"))
        feriados = interpretar(2026, cuerpo)
        self.assertEqual([(f.fecha, f.tipo) for f in feriados],
                         [(date(2026, 5, 25), "inamovible"), (date(2026, 7, 10), "turistico")])

    def test_estructura_inesperada(self):
        with self.assertRaises(ValueError):
            interpretar(2026, {"otra": "cosa"})


class ClienteHttpTests(TestCase):
    def _cliente(self, manejador):
        with mock.patch.dict(os.environ, {"INTEGRACION_FERIADOS_MODO": "http"}):
            return obtener_cliente("feriados", transport=httpx.MockTransport(manejador))

    def test_200_publicado_con_url_oficial_por_defecto(self):
        pedidas = []

        def manejador(request):
            pedidas.append(str(request.url))
            return httpx.Response(200, json=_json(2026, ("2026-12-25", "Navidad", "inamovible")))

        resultado = self._cliente(manejador).calendario(2026)
        self.assertEqual(pedidas, ["https://www.argentina.gob.ar/sites/default/files/holidays-2026-es.json"])
        self.assertTrue(resultado.publicado)
        self.assertFalse(resultado.simulado)
        self.assertEqual(resultado.feriados, [FeriadoOficial(date(2026, 12, 25), "Navidad", "inamovible")])

    def test_404_es_anio_no_publicado(self):
        resultado = self._cliente(lambda request: httpx.Response(404, text="<html>")).calendario(2027)
        self.assertFalse(resultado.publicado)
        self.assertEqual(resultado.feriados, [])

    def test_5xx_y_formato_invalido_son_no_disponible(self):
        with mock.patch("integraciones.base.time.sleep"), self.assertRaises(IntegracionNoDisponible):
            self._cliente(lambda request: httpx.Response(503)).calendario(2026)
        with self.assertRaises(IntegracionNoDisponible):
            self._cliente(lambda request: httpx.Response(200, json={"x": 1})).calendario(2026)

    def test_formato_cambiado_no_es_calendario_vacio(self):
        casos = ({"mainEntity": []},
                 {"mainEntity": {"itemListElement": [{"item": {"startDate": "2026-05-01", "name": "x"}}]}},
                 {"mainEntity": {"itemListElement": []}})
        for cuerpo in casos:
            with self.subTest(cuerpo=cuerpo), self.assertRaises(IntegracionNoDisponible):
                self._cliente(lambda request, c=cuerpo: httpx.Response(200, json=c)).calendario(2026)


def _ventana(test, desde, hasta):
    """Los años de prueba (2030…) quedan dentro de la ventana que un pedido puede descargar."""
    parche = mock.patch.object(calendario, "anios_consultables", return_value=range(desde, hasta + 1))
    parche.start()
    test.addCleanup(parche.stop)
    calendario._avisados.clear()


class CalendarioTests(TestCase):
    def setUp(self):
        _ventana(self, 2030, 2032)

    FERIADOS = [FeriadoOficial(date(2030, 5, 1), "Día del Trabajador", "inamovible"),
                FeriadoOficial(date(2030, 6, 17), "Güemes", "trasladable"),
                FeriadoOficial(date(2030, 7, 8), "Puente", "turistico"),
                FeriadoOficial(date(2030, 4, 18), "Jueves Santo", "no_laborable"),
                FeriadoOficial(date(2030, 11, 11), "Regional", "especial")]

    def test_bloquean_solo_inamovible_trasladable_y_turistico(self):
        _con_cliente(self, ClienteFalso(self.FERIADOS))
        bloquean = [f.fecha for f in self.FERIADOS if calendario.es_feriado(f.fecha)]
        self.assertEqual(bloquean, [date(2030, 5, 1), date(2030, 6, 17), date(2030, 7, 8)])
        self.assertFalse(calendario.es_feriado(date(2030, 5, 2)))

    def test_copia_local_vigente_no_vuelve_a_consultar(self):
        cliente = _con_cliente(self, ClienteFalso(self.FERIADOS))
        calendario.es_feriado(date(2030, 5, 1))
        calendario.es_feriado(date(2030, 6, 17))
        self.assertEqual(cliente.llamadas, 1)
        CalendarioFeriados.objects.filter(pk=2030).update(
            ultimo_intento=timezone.now() - calendario.VIGENCIA - timedelta(minutes=1),
            actualizado_en=timezone.now() - calendario.VIGENCIA - timedelta(minutes=1))
        calendario.es_feriado(date(2030, 5, 1))
        self.assertEqual(cliente.llamadas, 2)

    def test_sitio_caido_usa_la_copia_anterior(self):
        _con_cliente(self, ClienteFalso(self.FERIADOS))
        calendario.actualizar_anio(2030)
        caido = _con_cliente(self, ClienteFalso(falla=True))
        with self.assertLogs("extracciones", "WARNING"):
            registro = calendario.actualizar_anio(2030, forzar=True)
        self.assertEqual(caido.llamadas, 1)
        self.assertTrue(registro.publicado)
        self.assertTrue(calendario.es_feriado(date(2030, 5, 1), consultar=False))
        # Tras una falla espera antes de reintentar.
        calendario.es_feriado(date(2030, 5, 1))
        self.assertEqual(caido.llamadas, 1)

    def test_reintenta_despues_de_la_espera_tras_una_falla(self):
        caido = _con_cliente(self, ClienteFalso(falla=True))
        calendario.es_feriado(date(2030, 5, 1))
        calendario.es_feriado(date(2030, 5, 1))
        self.assertEqual(caido.llamadas, 1)
        CalendarioFeriados.objects.filter(pk=2030).update(
            ultimo_intento=timezone.now() - calendario.ESPERA_TRAS_FALLA - timedelta(minutes=1))
        bueno = _con_cliente(self, ClienteFalso(self.FERIADOS))
        self.assertTrue(calendario.es_feriado(date(2030, 5, 1)))
        self.assertEqual(bueno.llamadas, 1)

    def test_resultado_simulado_no_pisa_una_copia_real(self):
        _con_cliente(self, ClienteFalso(self.FERIADOS))
        calendario.actualizar_anio(2030)
        simulado = mock.Mock()
        simulado.calendario.return_value = CalendarioAnual(anio=2030, publicado=True, simulado=True)
        _con_cliente(self, simulado)
        calendario.actualizar_anio(2030, forzar=True)
        self.assertTrue(calendario.es_feriado(date(2030, 5, 1), consultar=False))

    def test_pedido_fuera_de_la_ventana_no_descarga(self):
        cliente = _con_cliente(self, ClienteFalso(self.FERIADOS))
        with self.assertLogs("extracciones", "WARNING"):
            self.assertFalse(calendario.es_feriado(date(2099, 5, 1)))
        self.assertEqual(calendario.feriados_entre(date(2099, 1, 1), date(2099, 12, 31)), [])
        self.assertEqual(cliente.llamadas, 0)
        self.assertFalse(CalendarioFeriados.objects.filter(pk=2099).exists())

    def test_sin_datos_permite_y_registra(self):
        _con_cliente(self, ClienteFalso(falla=True))
        with self.assertLogs("extracciones", "WARNING") as registro:
            self.assertFalse(calendario.es_feriado(date(2031, 5, 1)))
        self.assertTrue(any("Sin calendario oficial" in linea for linea in registro.output))

    def test_anio_no_publicado_no_borra_una_copia_anterior(self):
        _con_cliente(self, ClienteFalso(self.FERIADOS))
        calendario.actualizar_anio(2030)
        _con_cliente(self, ClienteFalso(publicado=False))
        calendario.actualizar_anio(2030, forzar=True)
        self.assertTrue(calendario.es_feriado(date(2030, 5, 1), consultar=False))

    def test_configuracion_suma_feriados_y_rango(self):
        _con_cliente(self, ClienteFalso(self.FERIADOS))
        with override_settings(FERIADOS=["2030-05-02"]):
            self.assertTrue(calendario.es_feriado(date(2030, 5, 2)))
            self.assertEqual(calendario.feriados_entre(date(2030, 4, 1), date(2030, 6, 30)),
                             [(date(2030, 5, 1), "Día del Trabajador"), (date(2030, 5, 2), "Feriado"),
                              (date(2030, 6, 17), "Güemes")])

    def test_comando_actualizar_feriados(self):
        _con_cliente(self, ClienteFalso(self.FERIADOS))
        salida = StringIO()
        call_command("actualizar_feriados", "--anio", "2030", stdout=salida)
        self.assertIn("2030: 5 fechas descargadas, 3 bloquean turnos.", salida.getvalue())
        _con_cliente(self, ClienteFalso(publicado=False))
        salida = StringIO()
        call_command("actualizar_feriados", "--anio", "2032", stdout=salida)
        self.assertIn("no publicó", salida.getvalue())


class TurnosConFeriadosTests(BaseExtracciones):
    def setUp(self):
        super().setUp()
        self.fecha = proximo_habil(dias=3)
        _con_cliente(self, ClienteFalso([FeriadoOficial(self.fecha.date(), "Feriado de prueba", "inamovible")]))

    def test_reserva_y_disponibilidad_respetan_el_calendario_oficial(self):
        e = self.estudio()
        self.assertEqual(services.disponibilidad(actor=self.paciente, id_centro=self.centro.pk,
                                                 fecha=self.fecha.date()), [])
        with self.assertRaisesMessage(ErrorDeDominio, "feriado"):
            self.reservar(e, self.fecha)
        otro_dia = self.fecha + timedelta(days=1)
        while otro_dia.weekday() >= 5:
            otro_dia += timedelta(days=1)
        self.reservar(e, otro_dia)

    def test_reserva_consulta_fuera_de_la_transaccion(self):
        cliente = _con_cliente(self, ClienteFalso())
        self.reservar(self.estudio(), self.fecha)
        self.assertEqual(cliente.llamadas, 1)
        self.assertFalse(cliente.dentro_de_transaccion)

    def test_otro_rol_o_turno_pasado_no_consultan_el_sitio(self):
        cliente = _con_cliente(self, ClienteFalso())
        e = self.estudio()
        with self.assertRaises(PermisoDenegado):
            services.reservar_turno(actor=self.admin, id_estudio=e.pk, id_centro=self.centro.pk,
                                    fecha_hora=self.fecha)
        with self.assertRaises(ErrorDeDominio):
            self.reservar(e, timezone.now() - timedelta(days=400))
        self.assertEqual(cliente.llamadas, 0)

    def test_endpoint_feriados(self):
        cliente = Client()
        cliente.force_login(self.paciente)
        desde = self.fecha.date() - timedelta(days=1)
        r = cliente.get(f"/api/extracciones/feriados?desde={desde}&hasta={self.fecha.date()}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [{"fecha": self.fecha.date().isoformat(), "nombre": "Feriado de prueba"}])
        self.assertEqual(cliente.get(f"/api/extracciones/feriados?desde={self.fecha.date()}&hasta={desde}")
                         .status_code, 422)
        self.assertEqual(cliente.get(f"/api/extracciones/feriados?desde={desde}&hasta={desde + timedelta(days=500)}")
                         .status_code, 422)
        otro = Client()
        otro.force_login(self.admin)
        self.assertEqual(otro.get(f"/api/extracciones/feriados?desde={desde}&hasta={desde}").status_code, 403)
        self.assertEqual(Client().get(f"/api/extracciones/feriados?desde={desde}&hasta={desde}").status_code, 401)

    def test_centros_exponen_coordenadas_opcionales(self):
        self.centro.lat, self.centro.lon = -34.92, -57.95
        self.centro.save()
        cliente = Client()
        cliente.force_login(self.paciente)
        r = cliente.get("/api/extracciones/centros")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()[0], {"id_centro": self.centro.pk, "nombre": "", "ubicacion": "Centro La Plata",
                                             "id_provincia": self.centro.id_provincia_id,
                                             "provincia": "Buenos Aires", "lat": -34.92, "lon": -57.95})


class AlmacenConFeriadosTests(TestCase):
    def test_etl_prepara_todo_el_periodo_fuera_de_la_transaccion(self):
        from almacen import etl
        from almacen.models import DimFecha
        from metricas.catalogo import PERIODO_MAXIMO_DIAS

        hoy = timezone.localdate()
        viejo = hoy - timedelta(days=PERIODO_MAXIMO_DIAS - 40)     # dentro del período, dos años atrás
        while viejo.weekday() >= 5:
            viejo += timedelta(days=1)
        cliente = _con_cliente(self, ClienteFalso([FeriadoOficial(viejo, "Feriado viejo", "inamovible")]))
        etl.cargar()
        self.assertFalse(cliente.dentro_de_transaccion)
        self.assertGreaterEqual(cliente.llamadas, 3)       # todos los años del período, no solo actual ± 1
        fila = DimFecha.objects.get(fecha=viejo)
        self.assertTrue(fila.es_feriado)
        self.assertFalse(fila.es_habil)
