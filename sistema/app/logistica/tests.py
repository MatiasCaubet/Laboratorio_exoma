"""Tests de la fase 10 (logística). Plan: plans/fases/10-logistica.md, «Cómo se verifica».

Integraciones forzadas a stub (FedEx; el Ministerio es simulador) y MEDIA_ROOT temporal.
Los tests de concurrencia real (CT-04/CT-05) requieren PostgreSQL y se omiten en SQLite.
"""
import os
import re
import shutil
from contextlib import contextmanager
from pathlib import Path
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from decimal import Decimal
from io import StringIO
from threading import Barrier
from unittest import mock
from zoneinfo import ZoneInfo

from django.core.management import CommandError, call_command
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.test import Client, SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from config.api import api as ninja_api
from config.errores import (
    DatosInvalidos, ErrorDeDominio, IntegracionNoDisponible, IntegracionRechazada, RecursoNoEncontrado,
    TransicionInvalida,
)
from config.factories import estudio as crear_estudio, usuario
from .controller import TAMANIO_PAGINA
from estudios.estados import EstadoEstudio
from estudios.models import Investiga, Patologia
from extracciones.models import CentroDeExtraccion, Muestra, Provincia, Turno
from integraciones.fedex.protocolo import EstadoRetiro, RetiroProgramado
from integraciones.recorridos.protocolo import Coordenada, RecorridoOptimizado
from integraciones.simuladores import AutorizacionMinisterio
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE, TRANSPORTISTA

from . import queries, services
from .integridad import LoteSinCapacidad, MuestraYaAsignada, _asignar_muestra_a_lote
from .models import OrdenDelDia, Recorre, SampleSet

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
MEDIA_TMP = tempfile.mkdtemp(prefix="exoma-logistica-")


def tearDownModule():
    shutil.rmtree(MEDIA_TMP, ignore_errors=True)


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class BaseLogistica(TestCase):
    contador = 0

    def setUp(self):
        entorno = mock.patch.dict(os.environ, {"INTEGRACION_FEDEX_MODO": "stub"})
        entorno.start()
        self.addCleanup(entorno.stop)
        self.admin = usuario("admin-l", ADMINISTRATIVO)
        self.medico = usuario("medico-l", MEDICO_TRATANTE)
        self.t1 = usuario("trans-1", TRANSPORTISTA)
        self.t2 = usuario("trans-2", TRANSPORTISTA)
        # D-51: todo Centro tiene coordenadas; el Transportista no ve paradas sin ellas.
        self.centro1 = CentroDeExtraccion.objects.create(
            ubicacion="Centro La Plata", id_provincia=Provincia.objects.create(nombre="Buenos Aires", id_usuario=self.t1),
            lat=-34.92, lon=-57.95)
        self.centro2 = CentroDeExtraccion.objects.create(
            ubicacion="Centro Córdoba", id_provincia=Provincia.objects.create(nombre="Córdoba", id_usuario=self.t2),
            lat=-31.42, lon=-64.19)
        self.orden(self.t1, self.centro1)
        self.orden(self.t2, self.centro2)
        self.pompe = Patologia.objects.create(nombre="Pompe")

    def orden(self, transportista, centro):
        orden = OrdenDelDia.objects.create(id_usuario=transportista, fecha=timezone.localdate())
        Recorre.objects.create(id_orden_del_dia=orden, id_centro_de_extraccion=centro, posicion=1)

    def muestra(self, centro=None, *, pompe=False, volumen=None):
        BaseLogistica.contador += 1
        n = BaseLogistica.contador
        nacimiento = timezone.localdate() - timedelta(days=30) if pompe else date(1990, 1, 1)
        e = crear_estudio(EstadoEstudio.LISTO_PARA_RETIRAR, medico=self.medico,
                          paciente_usuario=usuario(f"pac-l-{n}", PACIENTE), nacimiento=nacimiento)
        if pompe:
            Investiga.objects.create(id_estudio=e, id_patologia=self.pompe)
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro or self.centro1,
                                     fecha_hora=datetime(2026, 11, 16, 9, tzinfo=ZONA) + timedelta(minutes=15 * n))
        return Muestra.objects.create(id_turno=turno, estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR,
                                      volumen_ml=volumen)

    def traer(self, transportista, centro, muestras):
        # D-53: la llegada cierra la Orden; cada llamada representa un recorrido nuevo, así que se la reabre.
        OrdenDelDia.objects.filter(id_usuario=transportista, fecha=timezone.localdate()).update(cerrado_en=None)
        services.registrar_recogida(actor=transportista, id_centro=centro.pk, ids_muestras=[m.pk for m in muestras])
        with self.captureOnCommitCallbacks(execute=True):
            return services.registrar_llegada(actor=transportista)

    def retiro_valido(self):
        manana = timezone.localdate() + timedelta(days=1)
        return datetime(manana.year, manana.month, manana.day, 10, 0, tzinfo=ZONA)


class TransportistaTests(BaseLogistica):
    def test_esc19_orden_del_dia_y_recogida(self):
        m = self.muestra()
        orden = services.orden_del_dia(actor=self.t1, fecha=timezone.localdate())
        self.assertEqual(orden["paradas"][0]["muestras_para_retirar"], [m.pk])
        services.registrar_recogida(actor=self.t1, id_centro=self.centro1.pk, ids_muestras=[m.pk])
        m.refresh_from_db()
        self.assertEqual(m.estado_logistico, Muestra.EstadoLogistico.EN_TRANSPORTE)
        self.assertEqual(m.id_transportista, self.t1)
        self.assertIsNotNone(m.fecha_recogida)
        with self.assertRaises(TransicionInvalida):
            services.registrar_recogida(actor=self.t1, id_centro=self.centro1.pk, ids_muestras=[m.pk])

    def test_recogida_parcial_ct(self):
        elegida, otra = self.muestra(), self.muestra()
        services.registrar_recogida(actor=self.t1, id_centro=self.centro1.pk, ids_muestras=[elegida.pk])
        otra.refresh_from_db()
        self.assertEqual(otra.estado_logistico, Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)

    def test_esc19_centro_fuera_de_la_orden_404(self):
        m = self.muestra(self.centro2)
        with self.assertRaises(RecursoNoEncontrado):
            services.registrar_recogida(actor=self.t1, id_centro=self.centro2.pk, ids_muestras=[m.pk])

    def test_muestra_de_otro_centro_400(self):
        m = self.muestra(self.centro2)
        with self.assertRaises(ErrorDeDominio) as ctx:
            services.registrar_recogida(actor=self.t1, id_centro=self.centro1.pk, ids_muestras=[m.pk])
        self.assertEqual(ctx.exception.status_code, 400)

    def test_llegada_sin_muestras_409(self):
        with self.assertRaises(TransicionInvalida):
            services.registrar_llegada(actor=self.t1)


class ComandoOrdenTests(BaseLogistica):
    def test_p26_comando_valida_dias_habiles_feriados_y_provincia(self):
        lunes = date(2026, 11, 23)
        OrdenDelDia.objects.filter(id_usuario=self.t1).delete()
        with self.assertRaises(CommandError):
            call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", "2026-11-22",
                         "--centros", str(self.centro1.pk), "--feriado", "no", stdout=StringIO())
        with self.assertRaises(CommandError):
            call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", lunes.isoformat(),
                         "--centros", str(self.centro1.pk), "--feriado", "si", stdout=StringIO())
        with self.assertRaises(CommandError):
            call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", lunes.isoformat(),
                         "--centros", str(self.centro2.pk), "--feriado", "no", stdout=StringIO())
        call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", lunes.isoformat(),
                     "--centros", str(self.centro1.pk), "--feriado", "no", stdout=StringIO())
        self.assertTrue(OrdenDelDia.objects.filter(id_usuario=self.t1, fecha=lunes).exists())

    def test_d42_sin_declaracion_consulta_el_calendario_oficial(self):
        from integraciones.feriados.protocolo import CalendarioAnual, FeriadoOficial

        lunes = date(2026, 11, 23)
        OrdenDelDia.objects.filter(id_usuario=self.t1).delete()
        oficial = CalendarioAnual(anio=2026, publicado=True,
                                  feriados=[FeriadoOficial(lunes, "Día de la Soberanía Nacional", "trasladable")])
        with mock.patch("integraciones.obtener_cliente") as obtener:
            obtener.return_value.calendario.return_value = oficial
            with self.assertRaisesMessage(CommandError, "feriados"):
                call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", lunes.isoformat(),
                             "--centros", str(self.centro1.pk), stdout=StringIO())
            martes = lunes + timedelta(days=1)
            call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", martes.isoformat(),
                         "--centros", str(self.centro1.pk), stdout=StringIO())
        self.assertTrue(OrdenDelDia.objects.filter(id_usuario=self.t1, fecha=martes).exists())

    def test_p26_comando_conserva_orden_y_no_reemplaza_la_orden(self):
        lunes = date(2026, 11, 23)
        OrdenDelDia.objects.filter(id_usuario=self.t1).delete()
        centro_extra = CentroDeExtraccion.objects.create(
            ubicacion="Segundo centro de la provincia", id_provincia=self.centro1.id_provincia)
        salida = StringIO()
        call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", lunes.isoformat(),
                     "--centros", f"{centro_extra.pk},{self.centro1.pk}", "--feriado", "no", stdout=salida)
        orden = OrdenDelDia.objects.get(id_usuario=self.t1, fecha=lunes)
        paradas = list(orden.recorre_set.order_by("posicion").values_list("id_centro_de_extraccion_id", "posicion"))
        self.assertEqual(paradas, [(centro_extra.pk, 1), (self.centro1.pk, 2)])
        self.assertIn("2 paradas", salida.getvalue())
        with self.assertRaises(CommandError):
            call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", lunes.isoformat(),
                         "--centros", str(self.centro1.pk), "--feriado", "no", stdout=StringIO())
        self.assertEqual(orden.recorre_set.count(), 2)
        self.assertEqual(list(orden.recorre_set.order_by("posicion").values_list(
            "id_centro_de_extraccion_id", "posicion")), paradas)

    def test_p26_argumentos_invalidos_no_crean_orden(self):
        lunes = date(2026, 11, 23)
        OrdenDelDia.objects.filter(id_usuario=self.t1).delete()
        casos = ("", "abc", f"{self.centro1.pk},{self.centro1.pk}")
        for centros in casos:
            with self.subTest(centros=centros):
                with self.assertRaises(CommandError):
                    call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", lunes.isoformat(),
                                 "--centros", centros, "--feriado", "no", stdout=StringIO())
        with self.assertRaises(CommandError):
            call_command("cargar_orden_del_dia", "--transportista", "medico-l", "--fecha", lunes.isoformat(),
                         "--centros", str(self.centro1.pk), "--feriado", "no", stdout=StringIO())
        # Sin --feriado ya no es un error: se consulta el calendario oficial (D-42, test_d42_*).
        self.assertFalse(OrdenDelDia.objects.filter(id_usuario=self.t1, fecha=lunes).exists())


class RecorridosOrdenTests(BaseLogistica):
    def preparar_centros(self):
        OrdenDelDia.objects.filter(id_usuario=self.t1).delete()     # D-53: no puede quedar otra sin cerrar
        centro_a = self.centro1
        centro_b = CentroDeExtraccion.objects.create(
            ubicacion="Centro B recorridos", id_provincia=self.centro1.id_provincia)
        centro_c = CentroDeExtraccion.objects.create(
            ubicacion="Centro C recorridos", id_provincia=self.centro1.id_provincia)
        for centro in (centro_a, centro_b):
            centro.lat, centro.lon = -34.9, -58.0
            centro.save(update_fields=["lat", "lon", "fecha_actualizacion"])
        centro_c.lat, centro_c.lon = -35.1, -58.2
        centro_c.save(update_fields=["lat", "lon", "fecha_actualizacion"])
        self.origen = Coordenada(-34.5, -57.8)
        self.destino = Coordenada(-34.6, -58.1)
        return centro_a, centro_b, centro_c

    def argumentos_optimizacion(self):
        return ["--origen-lat", str(self.origen.lat), "--origen-lon", str(self.origen.lon),
                "--destino-lat", str(self.destino.lat), "--destino-lon", str(self.destino.lon)]

    def test_p11_servicio_conserva_identidad_duplicados_y_extremos(self):
        centro_a, centro_b, centro_c = self.preparar_centros()
        cliente = mock.Mock()
        cliente.optimizar.return_value = RecorridoOptimizado(coordenadas=[
            self.origen,
            Coordenada(centro_c.lat, centro_c.lon),
            Coordenada(centro_a.lat, centro_a.lon),
            Coordenada(centro_b.lat, centro_b.lon),
            self.destino,
        ], simulado=False)
        with mock.patch("logistica.services.obtener_cliente", return_value=cliente):
            ids, simulado = services.optimizar_paradas_para_orden(
                centros=[centro_a, centro_b, centro_c], origen=self.origen, destino=self.destino)
        self.assertEqual(ids, [centro_c.pk, centro_a.pk, centro_b.pk])
        self.assertFalse(simulado)
        enviadas = cliente.optimizar.call_args.args[0]
        self.assertEqual((enviadas[0], enviadas[-1]), (self.origen, self.destino))
        self.assertEqual([c.lat for c in enviadas[1:-1]], [centro_a.lat, centro_b.lat, centro_c.lat])

    def test_p11_coordenadas_incompletas_o_invalidas_no_llaman_proveedor(self):
        centro_a, centro_b, centro_c = self.preparar_centros()
        centro_b.lat = None
        cliente = mock.Mock()
        with mock.patch("logistica.services.obtener_cliente", return_value=cliente):
            with self.assertRaises(ErrorDeDominio):
                services.optimizar_paradas_para_orden(
                    centros=[centro_a, centro_b, centro_c], origen=self.origen, destino=self.destino)
            for valor in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(valor=valor):
                    with self.assertRaises(ErrorDeDominio):
                        services.optimizar_paradas_para_orden(
                            centros=[centro_a, centro_c], origen=Coordenada(valor, self.origen.lon),
                            destino=self.destino)
        cliente.optimizar.assert_not_called()

    def test_p27_constraint_coordenadas_forman_par_y_rango(self):
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                CentroDeExtraccion.objects.create(
                    ubicacion="Par incompleto", id_provincia=self.centro1.id_provincia, lat=-34.0)
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                CentroDeExtraccion.objects.create(
                    ubicacion="Fuera de rango", id_provincia=self.centro1.id_provincia, lat=91, lon=0)

    def test_p11_comando_optimiza_antes_de_persistir_y_get_no_reoptimiza(self):
        centro_a, centro_b, centro_c = self.preparar_centros()
        cliente = mock.Mock()
        cliente.optimizar.return_value = RecorridoOptimizado(coordenadas=[
            self.origen,
            Coordenada(centro_c.lat, centro_c.lon),
            Coordenada(centro_a.lat, centro_a.lon),
            Coordenada(centro_b.lat, centro_b.lon),
            self.destino,
        ], simulado=False)
        fecha = date(2026, 11, 23)
        with mock.patch("logistica.services.obtener_cliente", return_value=cliente):
            call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", fecha.isoformat(),
                         "--centros", f"{centro_a.pk},{centro_b.pk},{centro_c.pk}", "--feriado", "no",
                         "--optimizar", *self.argumentos_optimizacion(), stdout=StringIO())
            primera = services.orden_del_dia(actor=self.t1, fecha=fecha)
            segunda = services.orden_del_dia(actor=self.t1, fecha=fecha)
        self.assertEqual(cliente.optimizar.call_count, 1)
        orden = OrdenDelDia.objects.get(id_usuario=self.t1, fecha=fecha)
        self.assertFalse(orden.optimizacion_simulada)
        posiciones = list(orden.recorre_set.order_by("posicion").values_list("id_centro_de_extraccion_id", flat=True))
        self.assertEqual(posiciones, [centro_c.pk, centro_a.pk, centro_b.pk])
        self.assertEqual(primera, segunda)
        self.assertFalse(primera["optimizacion_simulada"])
        self.assertEqual([p["id_centro"] for p in primera["paradas"]], posiciones)
        self.assertTrue(all(p["id_recorre"] for p in primera["paradas"]))
        self.assertTrue(all(p["lat"] is not None and p["lon"] is not None for p in primera["paradas"]))

    def test_p11_comando_stub_conserva_orden_y_marca_simulada(self):
        centro_a, centro_b, centro_c = self.preparar_centros()
        fecha = date(2026, 11, 23)
        salida = StringIO()
        with mock.patch.dict(os.environ, {"INTEGRACION_RECORRIDOS_MODO": "stub"}):
            call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", fecha.isoformat(),
                         "--centros", f"{centro_a.pk},{centro_b.pk},{centro_c.pk}", "--feriado", "no",
                         "--optimizar", *self.argumentos_optimizacion(), stdout=salida)
        orden = OrdenDelDia.objects.get(id_usuario=self.t1, fecha=fecha)
        self.assertTrue(orden.optimizacion_simulada)
        self.assertFalse(orden.orden_por_cercania)       # P-26 (2026-12-09): no se rotula como orden por cercanía
        self.assertEqual(list(orden.recorre_set.order_by("posicion").values_list(
            "id_centro_de_extraccion_id", flat=True)), [centro_a.pk, centro_b.pk, centro_c.pk])
        self.assertIn("Optimización previa simulada=True", salida.getvalue())

    def test_p11_falla_proveedor_no_crea_orden_y_existente_no_reoptimiza(self):
        centro_a, centro_b, centro_c = self.preparar_centros()
        fecha = date(2026, 11, 23)
        cliente = mock.Mock()
        cliente.optimizar.side_effect = IntegracionNoDisponible("caído")
        with mock.patch("logistica.services.obtener_cliente", return_value=cliente):
            with self.assertRaises(IntegracionNoDisponible):
                call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", fecha.isoformat(),
                             "--centros", f"{centro_a.pk},{centro_b.pk},{centro_c.pk}", "--feriado", "no",
                             "--optimizar", *self.argumentos_optimizacion(), stdout=StringIO())
        self.assertFalse(OrdenDelDia.objects.filter(id_usuario=self.t1, fecha=fecha).exists())
        OrdenDelDia.objects.create(id_usuario=self.t1, fecha=fecha)
        cliente.optimizar.reset_mock()
        with mock.patch("logistica.services.obtener_cliente", return_value=cliente):
            with self.assertRaises(CommandError):
                call_command("cargar_orden_del_dia", "--transportista", "trans-1", "--fecha", fecha.isoformat(),
                             "--centros", str(centro_a.pk), "--feriado", "no", "--optimizar",
                             *self.argumentos_optimizacion(), stdout=StringIO())
        cliente.optimizar.assert_not_called()


class ArmadoTests(BaseLogistica):
    def test_esc20_llegada_arma_lote_de_10_y_autoriza(self):
        resultado = self.traer(self.t1, self.centro1, [self.muestra() for _ in range(10)])
        lote = SampleSet.objects.get()
        self.assertEqual(lote.muestras.count(), 10)
        self.assertEqual(len(resultado["recibidas"]), 10)
        self.assertIsNotNone(lote.fecha_autorizacion_ministerio)
        with lote.pdf_autorizacion_ministerio.open("rb") as f:
            self.assertTrue(f.read().startswith(b"%PDF"))
        with lote.archivo_csv.open("rb") as f:
            self.assertEqual(len(f.read().decode().strip().splitlines()), 11)
        self.assertTrue(all(m.fecha_llegada_central for m in lote.muestras.all()))

    def test_esc20_autorizacion_asociada_al_estudio_por_derivacion(self):
        muestras = [self.muestra() for _ in range(10)]
        self.traer(self.t1, self.centro1, muestras)
        estudio = muestras[0].id_turno.id_estudio
        lote = queries.lote_de_estudio(estudio)
        self.assertEqual(lote, SampleSet.objects.get())
        self.assertTrue(lote.pdf_autorizacion_ministerio and lote.archivo_csv)

    def test_esc44_incompleto_espera(self):
        self.traer(self.t1, self.centro1, [self.muestra() for _ in range(3)])
        lote = SampleSet.objects.get()
        self.assertEqual(lote.estado_cantidad, SampleSet.EstadoCantidad.INCOMPLETO)
        self.assertIsNone(lote.fecha_listo_envio)
        self.assertIsNone(lote.fecha_autorizacion_ministerio)

    def test_esc45_pompe_urgente_sale_tal_como_esta_y_se_congela(self):
        # La Pompe llega con otras Muestras: todas las de la misma llegada viajan en su lote (D-08).
        self.traer(self.t1, self.centro1, [self.muestra(pompe=True), self.muestra(), self.muestra()])
        lote = SampleSet.objects.get()
        self.assertEqual(lote.muestras.count(), 3)
        self.assertIsNotNone(lote.fecha_listo_envio)
        self.assertIsNotNone(lote.fecha_autorizacion_ministerio)
        self.traer(self.t1, self.centro1, [self.muestra()])
        self.assertEqual(SampleSet.objects.count(), 2)
        self.assertEqual(lote.muestras.count(), 3)

    def test_esc71_32_muestras_10_10_10_2(self):
        self.traer(self.t1, self.centro1, [self.muestra() for _ in range(32)])
        cantidades = sorted(l.muestras.count() for l in SampleSet.objects.all())
        self.assertEqual(cantidades, [2, 10, 10, 10])
        self.assertEqual(SampleSet.objects.filter(fecha_autorizacion_ministerio__isnull=False).count(), 3)

    def test_esc72_dos_transportistas_completan_un_lote(self):
        self.traer(self.t1, self.centro1, [self.muestra() for _ in range(3)])
        self.traer(self.t2, self.centro2, [self.muestra(self.centro2) for _ in range(7)])
        lote = SampleSet.objects.get()
        origen = sorted(lote.muestras.values_list("id_transportista__login", flat=True))
        self.assertEqual(origen, ["trans-1"] * 3 + ["trans-2"] * 7)
        self.assertIsNotNone(lote.fecha_autorizacion_ministerio)

    def test_p24_ct_se_llena_el_lote_mas_antiguo(self):
        antiguo, nuevo = SampleSet.objects.create(), SampleSet.objects.create()
        for lote in (antiguo, nuevo):
            m = self.muestra()
            Muestra.objects.filter(pk=m.pk).update(estado_logistico=Muestra.EstadoLogistico.RECIBIDA,
                                                   id_transportista=self.t1)
            _asignar_muestra_a_lote(id_muestra=m.pk, id_lote=lote.pk)
        self.traer(self.t1, self.centro1, [self.muestra()])
        self.assertEqual((antiguo.muestras.count(), nuevo.muestras.count()), (2, 1))

    def test_p37_muestra_insuficiente_queda_fuera_y_sin_volumen_es_apta(self):
        insuficiente = self.muestra(volumen=Decimal("1.50"))
        self.traer(self.t1, self.centro1, [insuficiente, self.muestra(volumen=Decimal("3")), self.muestra()])
        insuficiente.refresh_from_db()
        self.assertEqual(insuficiente.estado_logistico, Muestra.EstadoLogistico.RECIBIDA)
        self.assertIsNone(insuficiente.id_sample_set_id)
        self.assertEqual(SampleSet.objects.get().muestras.count(), 2)

    def test_falla_garantizada_sin_emision_reintenta_y_autoriza(self):
        # IntegracionRechazada indica que el proveedor rechazó la solicitud: no hay emisión
        # que preservar, así que se libera la marca y el reintento puede volver a invocar.
        with mock.patch("integraciones.simuladores.SimuladorMinisterio.solicitar_autorizacion",
                        side_effect=IntegracionRechazada("rechazado", servicio="ministerio")):
            self.traer(self.t1, self.centro1, [self.muestra() for _ in range(10)])
        lote = SampleSet.objects.get()
        self.assertIsNotNone(lote.fecha_listo_envio)
        self.assertIsNone(lote.fecha_autorizacion_ministerio)
        call_command("reintentar_autorizaciones_ministerio", stdout=StringIO())
        lote.refresh_from_db()
        primera = lote.fecha_autorizacion_ministerio
        self.assertIsNotNone(primera)
        cliente = mock.Mock()
        services.solicitar_autorizacion_ministerio(id_lote=lote.pk, cliente=cliente)
        cliente.solicitar_autorizacion.assert_not_called()
        lote.refresh_from_db()
        self.assertEqual(lote.fecha_autorizacion_ministerio, primera)

    def test_timeout_no_reenvia_ciego(self):
        # Timeout / red / 5xx dejan el resultado incierto: se conserva la marca y no se reenvía.
        with mock.patch("integraciones.simuladores.SimuladorMinisterio.solicitar_autorizacion",
                        side_effect=IntegracionNoDisponible("timeout")):
            self.traer(self.t1, self.centro1, [self.muestra() for _ in range(10)])
        lote = SampleSet.objects.get()
        self.assertIsNotNone(lote.fecha_listo_envio)
        self.assertIsNone(lote.fecha_autorizacion_ministerio)
        self.assertTrue(lote.archivo_csv)
        # Limpiar la marca para probar que una nueva emisión no se dispara ante falla incierta.
        SampleSet.objects.filter(pk=lote.pk).update(archivo_csv=None)
        cliente = mock.Mock()
        cliente.solicitar_autorizacion.side_effect = IntegracionNoDisponible("timeout")
        with self.assertLogs("logistica", level="WARNING") as logs:
            with self.assertRaises(IntegracionNoDisponible):
                services.solicitar_autorizacion_ministerio(id_lote=lote.pk, cliente=cliente)
        self.assertIn("incierta", "\n".join(logs.output))
        cliente.solicitar_autorizacion.assert_called_once()
        # Un segundo intento no reenvía: encuentra la marca y concilia sin PDF.
        cliente2 = mock.Mock()
        services.solicitar_autorizacion_ministerio(id_lote=lote.pk, cliente=cliente2)
        cliente2.solicitar_autorizacion.assert_not_called()
        lote_db = SampleSet.objects.get(pk=lote.pk)
        self.assertTrue(lote_db.archivo_csv)

    def test_exito_ministerio_y_falla_local_no_reenvia_al_conciliar(self):
        # Lote limpio, listo para envío, sin CSV ni autorización.
        with mock.patch("integraciones.simuladores.SimuladorMinisterio.solicitar_autorizacion",
                        side_effect=IntegracionNoDisponible("caído")):
            self.traer(self.t1, self.centro1, [self.muestra() for _ in range(10)])
        lote = SampleSet.objects.get()
        self.assertIsNotNone(lote.fecha_listo_envio)
        SampleSet.objects.filter(pk=lote.pk).update(archivo_csv=None, fecha_autorizacion_ministerio=None)
        cliente = mock.Mock()
        emitida = {"valor": False}
        guardar = SampleSet.save

        def fallar_guardado_tras_emision(instancia, *args, **kwargs):
            if emitida["valor"]:
                raise RuntimeError("falla local simulada")
            return guardar(instancia, *args, **kwargs)

        cliente.solicitar_autorizacion.side_effect = lambda **kwargs: (
            emitida.__setitem__("valor", True)
            or AutorizacionMinisterio(referencia_sample_set=f"SS-{lote.pk:04d}", pdf=b"%PDF-autorizacion"))
        with mock.patch.object(SampleSet, "save", new=fallar_guardado_tras_emision):
            with self.assertLogs("logistica", level="ERROR") as logs:
                with self.assertRaisesRegex(RuntimeError, "falla local simulada"):
                    services.solicitar_autorizacion_ministerio(id_lote=lote.pk, cliente=cliente)
        self.assertIn(f"SS-{lote.pk:04d}", "\n".join(logs.output))
        services.solicitar_autorizacion_ministerio(id_lote=lote.pk, cliente=cliente)
        self.assertEqual(cliente.solicitar_autorizacion.call_count, 1)
        lote_db = SampleSet.objects.get(pk=lote.pk)
        self.assertIsNotNone(lote_db.fecha_autorizacion_ministerio)
        self.assertTrue(lote_db.archivo_csv)
        self.assertTrue(lote_db.pdf_autorizacion_ministerio)

    def test_reintento_no_reevalua_pompe(self):
        # Una nueva emisión solo es válida tras una falla garantizada sin emisión; un timeout conserva la marca.
        with mock.patch("integraciones.simuladores.SimuladorMinisterio.solicitar_autorizacion",
                        side_effect=IntegracionRechazada("rechazado", servicio="ministerio")):
            self.traer(self.t1, self.centro1, [self.muestra(pompe=True)])
        despues = timezone.localdate() + timedelta(days=200)
        with mock.patch("logistica.services.timezone.localdate", return_value=despues):
            call_command("reintentar_autorizaciones_ministerio", stdout=StringIO())
        self.assertIsNotNone(SampleSet.objects.get().fecha_autorizacion_ministerio)

    def test_ministerio_continua_tras_error_inesperado_y_reporta_seleccionados(self):
        primero = SampleSet.objects.create(fecha_listo_envio=timezone.now())
        segundo = SampleSet.objects.create(fecha_listo_envio=timezone.now())
        salida = StringIO()
        with mock.patch("logistica.services.solicitar_autorizacion_ministerio",
                        side_effect=[RuntimeError("falla inesperada"), mock.DEFAULT]) as solicitar:
            with self.assertLogs("logistica", level="ERROR"):
                call_command("reintentar_autorizaciones_ministerio", stdout=salida)
        self.assertEqual([llamada.kwargs["id_lote"] for llamada in solicitar.call_args_list],
                         [primero.pk, segundo.pk])
        self.assertIn("Lotes seleccionados para reintento: 2", salida.getvalue())
        self.assertNotIn("autorizados", salida.getvalue().lower())


class EnvioTests(BaseLogistica):
    def lote_autorizado(self):
        self.traer(self.t1, self.centro1, [self.muestra() for _ in range(10)])
        return SampleSet.objects.get()

    def test_d27_sellado_requiere_autorizacion(self):
        self.traer(self.t1, self.centro1, [self.muestra()])
        with self.assertRaises(TransicionInvalida):
            services.registrar_sellado(actor=self.admin, id_lote=SampleSet.objects.get().pk)

    def test_d27_sellado_y_no_reabre(self):
        lote = self.lote_autorizado()
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        with self.assertRaises(TransicionInvalida):
            services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        lote.refresh_from_db()
        self.assertTrue(lote.sellado)

    def test_esc21_programar_retiro(self):
        lote = self.lote_autorizado()
        with self.assertRaises(TransicionInvalida):
            services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(), lugar="LP")
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        with self.assertRaises(DatosInvalidos):
            services.programar_retiro(actor=self.admin, id_lote=lote.pk,
                                      fecha_hora=self.retiro_valido().replace(hour=20), lugar="LP")
        ayer = self.retiro_valido() - timedelta(days=2)
        with self.assertRaises(DatosInvalidos):        # fecha pasada: 422 antes de llamar a FedEx
            services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=ayer, lugar="LP")
        services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(),
                                  lugar="Laboratorio central, La Plata")
        lote.refresh_from_db()
        self.assertTrue(lote.id_retiro_fedex and lote.url_retiro_fedex.endswith(lote.id_retiro_fedex))
        with self.assertRaises(TransicionInvalida):
            services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(), lugar="LP")

    def test_d24_retiro_conserva_marca_de_simulado(self):
        lote = self.lote_autorizado()
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        devuelto = services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(),
                                             lugar="LP")
        self.assertTrue(devuelto.retiro_fedex_simulado)
        self.assertEqual(devuelto.cantidad, 10)

    def test_fedex_se_llama_fuera_de_la_transaccion_local(self):
        lote = self.lote_autorizado()
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        estado = {"activa": False, "externa_durante_atomic": None}

        @contextmanager
        def atomic_simulada():
            estado["activa"] = True
            try:
                yield
            finally:
                estado["activa"] = False

        cliente = mock.Mock()
        cliente.programar_retiro.side_effect = lambda **kwargs: (
            estado.__setitem__("externa_durante_atomic", estado["activa"])
            or RetiroProgramado(id="R-1", lugar="LP", fecha_programada=self.retiro_valido(),
                                url_seguimiento="https://fedex.example/R-1")
        )
        with mock.patch("logistica.services.transaction.atomic", side_effect=lambda: atomic_simulada()):
            services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(),
                                      lugar="LP", cliente=cliente)
        self.assertFalse(estado["externa_durante_atomic"])

    def test_falla_local_tras_crear_retiro_no_lo_duplica_al_reintentar(self):
        lote = self.lote_autorizado()
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        emitida = {"valor": False}
        cliente = mock.Mock()

        def crear_externo(**kwargs):
            emitida["valor"] = True
            return RetiroProgramado(id="R-externo-1", lugar="LP", fecha_programada=self.retiro_valido(),
                                    url_seguimiento="https://fedex.example/R-externo-1")

        cliente.programar_retiro.side_effect = crear_externo
        guardar = SampleSet.save

        def fallar_guardado_tras_emision(instancia, *args, **kwargs):
            if emitida["valor"]:
                raise RuntimeError("falla local simulada")
            return guardar(instancia, *args, **kwargs)

        with mock.patch.object(SampleSet, "save", new=fallar_guardado_tras_emision):
            with self.assertLogs("logistica", level="ERROR") as logs:
                with self.assertRaisesRegex(RuntimeError, "falla local simulada"):
                    services.programar_retiro(actor=self.admin, id_lote=lote.pk,
                                              fecha_hora=self.retiro_valido(), lugar="LP", cliente=cliente)
        self.assertIn("R-externo-1", "\n".join(logs.output))
        self.assertEqual(cliente.programar_retiro.call_count, 1)
        lote.refresh_from_db()
        self.assertIsNotNone(lote.fecha_hora_retiro_fedex)
        self.assertIsNone(lote.id_retiro_fedex)
        self.assertIsNone(lote.url_retiro_fedex)
        reintento = mock.Mock()
        with self.assertRaises(TransicionInvalida):
            services.programar_retiro(actor=self.admin, id_lote=lote.pk,
                                      fecha_hora=self.retiro_valido(), lugar="LP", cliente=reintento)
        reintento.programar_retiro.assert_not_called()

    def test_actualizar_retiro_consulta_estado_fuera_de_la_transaccion_local(self):
        lote = self.lote_autorizado()
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(), lugar="LP")
        estado = {"activa": False, "externa_durante_atomic": None}

        @contextmanager
        def atomic_simulada():
            estado["activa"] = True
            try:
                yield
            finally:
                estado["activa"] = False

        cliente = mock.Mock()
        cliente.consultar_estado.side_effect = lambda id_retiro: (
            estado.__setitem__("externa_durante_atomic", estado["activa"])
            or EstadoRetiro(id=id_retiro, estado="RETIRADO", fecha_programada=self.retiro_valido())
        )
        with mock.patch("logistica.services.transaction.atomic", side_effect=lambda: atomic_simulada()):
            services.actualizar_retiro_fedex(id_lote=lote.pk, cliente=cliente)
        self.assertFalse(estado["externa_durante_atomic"])

    def test_ministerio_se_llama_fuera_de_la_transaccion_local(self):
        lote = self.lote_autorizado()
        estado = {"activa": False, "externa_durante_atomic": None}

        @contextmanager
        def atomic_simulada():
            estado["activa"] = True
            try:
                yield
            finally:
                estado["activa"] = False

        cliente = mock.Mock()
        cliente.solicitar_autorizacion.side_effect = lambda **kwargs: (
            estado.__setitem__("externa_durante_atomic", estado["activa"])
            or mock.Mock(pdf=b"PDF")
        )
        with mock.patch("logistica.services.transaction.atomic", side_effect=lambda: atomic_simulada()):
            services.solicitar_autorizacion_ministerio(id_lote=lote.pk, cliente=cliente)
        self.assertFalse(estado["externa_durante_atomic"])

    def test_d24_url_de_estado_no_https_es_error_de_integracion(self):
        lote = self.lote_autorizado()
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        for url in ("javascript:alert(1)", "http://fedex.example/retiros/1", ""):
            with self.subTest(url=url):
                # Cada subcaso parte de una solicitud independiente; en producción la marca no se libera.
                SampleSet.objects.filter(pk=lote.pk).update(fecha_hora_retiro_fedex=None)
                cliente = mock.Mock()
                cliente.programar_retiro.return_value = RetiroProgramado(
                    id="R-1", lugar="LP", fecha_programada=self.retiro_valido(), url_seguimiento=url)
                with self.assertRaises(IntegracionRechazada):
                    services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(),
                                              lugar="LP", cliente=cliente)
                lote.refresh_from_db()
                self.assertIsNone(lote.id_retiro_fedex)
                self.assertIsNone(lote.url_retiro_fedex)
                self.assertIsNotNone(lote.fecha_hora_retiro_fedex)
                reintento = mock.Mock()
                with self.assertRaises(TransicionInvalida):
                    services.programar_retiro(actor=self.admin, id_lote=lote.pk,
                                              fecha_hora=self.retiro_valido(), lugar="LP", cliente=reintento)
                reintento.programar_retiro.assert_not_called()

    def test_error_inesperado_del_ministerio_no_se_propaga_tras_el_commit(self):
        with mock.patch("integraciones.simuladores.SimuladorMinisterio.solicitar_autorizacion",
                        side_effect=RuntimeError("inesperado")), self.assertLogs("logistica", level="ERROR"):
            resultado = self.traer(self.t1, self.centro1, [self.muestra() for _ in range(10)])
        self.assertEqual(len(resultado["recibidas"]), 10)
        lote = SampleSet.objects.get()
        self.assertIsNotNone(lote.fecha_listo_envio)
        self.assertIsNone(lote.fecha_autorizacion_ministerio)

    def test_esc22_retirado_pasa_a_en_viaje(self):
        lote = self.lote_autorizado()
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(), lugar="LP")
        call_command("consultar_retiros_fedex", stdout=StringIO())
        lote.refresh_from_db()
        self.assertEqual(lote.localizacion, "")          # PROGRAMADO: todavía no viaja
        despues = timezone.now() + timedelta(days=3)
        with mock.patch("integraciones.fedex.stub.timezone.now", return_value=despues):
            call_command("consultar_retiros_fedex", stdout=StringIO())
        lote.refresh_from_db()
        self.assertEqual(lote.localizacion, Muestra.EstadoLogistico.EN_VIAJE_FACILITY)
        for m in lote.muestras.select_related("id_turno__id_estudio"):
            self.assertEqual(m.estado_logistico, Muestra.EstadoLogistico.EN_VIAJE_FACILITY)
            self.assertEqual(m.id_turno.id_estudio.estado, EstadoEstudio.EN_VIAJE)

    def test_consulta_procesa_todos_y_falla_al_final_si_hay_errores(self):
        lotes = [SampleSet.objects.create(id_retiro_fedex=f"R-{indice}") for indice in range(3)]
        salida, errores = StringIO(), StringIO()

        def actualizar(*, id_lote, cliente=None):
            if id_lote == lotes[0].pk:
                raise IntegracionNoDisponible("caído")
            if id_lote == lotes[1].pk:
                raise RuntimeError("detalle interno")
            return "PROGRAMADO"

        ruta = "logistica.management.commands.consultar_retiros_fedex.services.actualizar_retiro_fedex"
        with mock.patch(ruta, side_effect=actualizar) as actualizar_mock:
            with self.assertLogs("logistica.management.commands.consultar_retiros_fedex", level="ERROR"):
                with self.assertRaises(CommandError) as ctx:
                    call_command("consultar_retiros_fedex", stdout=salida, stderr=errores)
        self.assertEqual([llamada.kwargs["id_lote"] for llamada in actualizar_mock.call_args_list],
                         [lote.pk for lote in lotes])
        self.assertIn("2 lote(s) con error", str(ctx.exception))
        self.assertIn(f"Lote {lotes[2].pk}: PROGRAMADO.", salida.getvalue())
        self.assertNotIn("PROGRAMADO", salida.getvalue().replace(f"Lote {lotes[2].pk}: PROGRAMADO.", ""))
        self.assertIn(f"Lote {lotes[0].pk}: FedEx no disponible (caído).", errores.getvalue())
        self.assertIn(f"Lote {lotes[1].pk}: error inesperado; se continúa con los restantes.", errores.getvalue())
        self.assertNotIn("detalle interno", errores.getvalue())
        self.assertEqual(list(SampleSet.objects.order_by("pk").values_list("localizacion", flat=True)), ["", "", ""])


class ApiLogisticaTests(BaseLogistica):
    def cliente(self, actor=None):
        c = Client()
        if actor:
            c.force_login(actor)
        return c

    def pedir(self, actor, metodo, ruta, datos=None):
        c = self.cliente(actor)
        return c.get(ruta) if metodo == "get" else c.post(ruta, datos or {}, content_type="application/json")

    def test_flujo_http(self):
        muestras = [self.muestra() for _ in range(10)]
        t = self.cliente(self.t1)
        orden = t.get("/api/logistica/orden-del-dia").json()
        self.assertEqual(len(orden["paradas"][0]["muestras_para_retirar"]), 10)
        self.assertNotIn("volumen", str(orden))
        r = t.post("/api/logistica/recogidas", {"id_centro": self.centro1.pk, "muestras": [m.pk for m in muestras]},
                   content_type="application/json")
        self.assertEqual(r.status_code, 201)
        with self.captureOnCommitCallbacks(execute=True):
            r = t.post("/api/logistica/llegadas")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["lotes"][0]["cantidad"], 10)
        a = self.cliente(self.admin)
        lote = a.get("/api/logistica/sample-sets").json()["items"][0]
        self.assertIsNotNone(lote["fecha_autorizacion_ministerio"])
        self.assertEqual(lote["origen"], [{"transportista": "trans-1 Prueba", "cantidad": 10}])
        self.assertEqual(a.get("/api/logistica/muestras-recibidas").json()["count"], 10)
        self.assertEqual(a.get(f"/api/logistica/sample-sets/{lote['id_sample_set']}/csv").status_code, 200)
        self.assertEqual(a.get(f"/api/logistica/sample-sets/{lote['id_sample_set']}/autorizacion.pdf")["Content-Type"],
                         "application/pdf")
        self.assertTrue(a.post(f"/api/logistica/sample-sets/{lote['id_sample_set']}/sellado").json()["sellado"])
        r = a.post(f"/api/logistica/sample-sets/{lote['id_sample_set']}/retiro",
                   {"fecha_hora": self.retiro_valido().isoformat(), "lugar": "La Plata"}, content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.json()["url_retiro_fedex"])
        self.assertTrue(r.json()["retiro_fedex_simulado"])
        self.assertEqual(r.json()["origen"], [{"transportista": "trans-1 Prueba", "cantidad": 10}])

    def test_esc19_http_orden_propia_fecha_y_paradas_ordenadas(self):
        centro_extra = CentroDeExtraccion.objects.create(
            ubicacion="Segundo centro", id_provincia=self.centro1.id_provincia, lat=-34.87, lon=-58.05)
        Recorre.objects.create(
            id_orden_del_dia=OrdenDelDia.objects.get(id_usuario=self.t1, fecha=timezone.localdate()),
            id_centro_de_extraccion=centro_extra, posicion=2)
        primera, segunda = self.muestra(), self.muestra(centro_extra)
        t = self.cliente(self.t1)
        hoy = timezone.localdate()
        id_orden_t1 = OrdenDelDia.objects.get(id_usuario=self.t1, fecha=hoy).pk
        self.assertNotEqual(id_orden_t1, OrdenDelDia.objects.get(id_usuario=self.t2, fecha=hoy).pk)
        for sufijo in ("", f"?fecha={hoy.isoformat()}"):
            with self.subTest(consulta=sufijo or "fecha por defecto"):
                respuesta = t.get(f"/api/logistica/orden-del-dia{sufijo}")
                self.assertEqual(respuesta.status_code, 200)
                cuerpo = respuesta.json()
                self.assertEqual(cuerpo["id_orden"], id_orden_t1)
                self.assertEqual(cuerpo["fecha"], hoy.isoformat())
                self.assertEqual(cuerpo["en_transporte"], 0)
                self.assertEqual([p["posicion"] for p in cuerpo["paradas"]], [1, 2])
                self.assertEqual([p["id_centro"] for p in cuerpo["paradas"]], [self.centro1.pk, centro_extra.pk])
                self.assertEqual(cuerpo["paradas"][0]["muestras_para_retirar"], [primera.pk])
                self.assertEqual(cuerpo["paradas"][1]["muestras_para_retirar"], [segunda.pk])
                self.assertIsNone(cuerpo["optimizacion_simulada"])
                for parada in cuerpo["paradas"]:
                    self.assertEqual(set(parada), {"id_recorre", "posicion", "id_centro", "centro", "lat", "lon",
                                                  "muestras_para_retirar", "recogidas"})
        self.assertEqual(t.get("/api/logistica/orden-del-dia?fecha=fecha-invalida").status_code, 422)

    def test_esc19_http_recogida_parcial_conserva_restantes_y_no_arma(self):
        elegida, pendiente = self.muestra(), self.muestra()
        t = self.cliente(self.t1)
        respuesta = t.post("/api/logistica/recogidas", {"id_centro": self.centro1.pk, "muestras": [elegida.pk]},
                           content_type="application/json")
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(len(respuesta.json()), 1)
        self.assertEqual(respuesta.json()[0]["id_muestra"], elegida.pk)
        self.assertEqual(respuesta.json()[0]["estado_logistico"], Muestra.EstadoLogistico.EN_TRANSPORTE)
        self.assertIsNotNone(respuesta.json()[0]["fecha_recogida"])
        self.assertIsNone(respuesta.json()[0]["fecha_llegada_central"])
        elegida.refresh_from_db()
        pendiente.refresh_from_db()
        self.assertEqual(elegida.id_transportista, self.t1)
        self.assertEqual(elegida.estado_logistico, Muestra.EstadoLogistico.EN_TRANSPORTE)
        self.assertEqual(pendiente.estado_logistico, Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        self.assertEqual(elegida.id_turno.id_estudio.estado, EstadoEstudio.LISTO_PARA_RETIRAR)
        self.assertEqual(SampleSet.objects.count(), 0)
        orden = t.get("/api/logistica/orden-del-dia").json()
        self.assertEqual(orden["en_transporte"], 1)
        self.assertEqual(orden["paradas"][0]["muestras_para_retirar"], [pendiente.pk])
        self.assertEqual(orden["paradas"][0]["recogidas"], 1)

    def test_esc19_http_errores_de_recogida_y_lista_mixta_atomica(self):
        valida, repetida = self.muestra(), self.muestra()
        t = self.cliente(self.t1)
        inicial = t.post("/api/logistica/recogidas", {"id_centro": self.centro1.pk, "muestras": [repetida.pk]},
                         content_type="application/json")
        self.assertEqual(inicial.status_code, 201)
        mixta = t.post("/api/logistica/recogidas", {"id_centro": self.centro1.pk, "muestras": [valida.pk, repetida.pk]},
                       content_type="application/json")
        self.assertEqual(mixta.status_code, 409)
        valida.refresh_from_db()
        self.assertEqual(valida.estado_logistico, Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        self.assertIsNone(valida.id_transportista)
        self.assertIsNone(valida.fecha_recogida)
        ajena = self.muestra(self.centro2)
        otro_centro = t.post("/api/logistica/recogidas", {"id_centro": self.centro1.pk, "muestras": [ajena.pk]},
                             content_type="application/json")
        self.assertEqual(otro_centro.status_code, 400)
        centro_fuera = t.post("/api/logistica/recogidas", {"id_centro": self.centro2.pk, "muestras": [ajena.pk]},
                              content_type="application/json")
        self.assertEqual(centro_fuera.status_code, 404)
        repeticion = t.post("/api/logistica/recogidas", {"id_centro": self.centro1.pk, "muestras": [repetida.pk]},
                            content_type="application/json")
        self.assertEqual(repeticion.status_code, 409)
        ajena.refresh_from_db()
        self.assertEqual(ajena.estado_logistico, Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        self.assertIsNone(ajena.id_transportista)

    def test_filtro_por_etapa_y_resumen_no_dependen_de_la_pagina(self):
        # El lote autorizado es el más antiguo; quedan TAMANIO_PAGINA + 5 pendientes
        # (5 de ellos se ven en la página 2).
        autorizado = SampleSet.objects.create(fecha_listo_envio=timezone.now(),
                                              fecha_autorizacion_ministerio=timezone.now())
        for _ in range(TAMANIO_PAGINA + 5):
            SampleSet.objects.create()
        a = self.cliente(self.admin)
        todos = a.get("/api/logistica/sample-sets").json()
        self.assertEqual(todos["count"], TAMANIO_PAGINA + 6)
        self.assertNotIn(autorizado.pk, [l["id_sample_set"] for l in todos["items"]])
        filtrado = a.get("/api/logistica/sample-sets?etapa=autorizados").json()
        self.assertEqual(filtrado["count"], 1)
        self.assertEqual(filtrado["items"][0]["id_sample_set"], autorizado.pk)
        self.assertEqual(a.get("/api/logistica/sample-sets?etapa=autorizado").json()["count"], 1)
        self.assertEqual(a.get("/api/logistica/sample-sets?etapa=sellado").json()["count"], 0)
        segunda = a.get("/api/logistica/sample-sets?etapa=pendiente_autorizacion&page=2").json()
        self.assertEqual((segunda["count"], len(segunda["items"])), (TAMANIO_PAGINA + 5, 5))
        resumen = a.get("/api/logistica/sample-sets/resumen").json()
        self.assertEqual(resumen, {"pendiente_autorizacion": TAMANIO_PAGINA + 5, "autorizados": 1, "autorizado": 1, "sellado": 0,
                                   "retiro_programado": 0, "en_viaje": 0,
                                   "en_secuenciacion": 0})
        self.assertEqual(a.get("/api/logistica/sample-sets?etapa=otra").status_code, 422)
        self.assertEqual(self.pedir(self.t1, "get", "/api/logistica/sample-sets/resumen").status_code, 403)
        self.assertEqual(self.pedir(None, "get", "/api/logistica/sample-sets/resumen").status_code, 401)

    def test_listado_marca_pompe_urgente_en_la_pagina(self):
        self.traer(self.t1, self.centro1, [self.muestra(pompe=True), self.muestra()])
        a = self.cliente(self.admin)
        muestras = a.get("/api/logistica/muestras-recibidas").json()["items"]
        self.assertEqual(sorted(m["pompe_urgente"] for m in muestras), [False, True])
        self.assertTrue(a.get("/api/logistica/sample-sets").json()["items"][0]["pompe_urgente"])

    def test_v13_lote_listo_sin_autorizacion_y_motivo_pompe_persistido(self):
        """Lote congelado por Pompe urgente con falla del Ministerio (zona 17): se ve en condiciones de envío
        y conserva el motivo aunque hoy el Paciente ya tenga más de 4 meses."""
        m = self.muestra(pompe=True)
        self.traer(self.t1, self.centro1, [m, self.muestra()])
        lote = SampleSet.objects.get(muestras=m)
        self.assertIsNotNone(lote.fecha_listo_envio)
        # Solo preparación del escenario (falla del Ministerio, zona 17): el update de QuerySet no es una
        # operación de dominio; la API no expone ninguna mutación que quite la Autorización.
        SampleSet.objects.filter(pk=lote.pk).update(fecha_autorizacion_ministerio=None)
        paciente = m.id_turno.id_estudio.id_paciente
        paciente.fecha_nacimiento = date(1990, 1, 1)
        paciente.save(update_fields=["fecha_nacimiento"])
        item = self.cliente(self.admin).get("/api/logistica/sample-sets").json()["items"][0]
        self.assertTrue(item["listo_envio"])
        self.assertIsNotNone(item["fecha_listo_envio"])
        self.assertIsNone(item["fecha_autorizacion_ministerio"])
        self.assertTrue(item["pompe_urgente"])

    def test_matriz_401_403_404_409_422(self):
        rutas_t = [("get", "/api/logistica/orden-del-dia", None),
                   ("post", "/api/logistica/recogidas", {"id_centro": self.centro1.pk, "muestras": [1]}),
                   ("post", "/api/logistica/llegadas", None)]
        rutas_a = [("get", "/api/logistica/muestras-recibidas", None), ("get", "/api/logistica/sample-sets", None),
                   ("get", "/api/logistica/sample-sets/999/csv", None),
                   ("get", "/api/logistica/sample-sets/999/autorizacion.pdf", None),
                   ("post", "/api/logistica/sample-sets/999/sellado", None),
                   ("post", "/api/logistica/sample-sets/999/retiro",
                    {"fecha_hora": self.retiro_valido().isoformat(), "lugar": "LP"})]
        for metodo, ruta, datos in rutas_t + rutas_a:
            with self.subTest(ruta=ruta, caso=401):
                self.assertEqual(self.pedir(None, metodo, ruta, datos).status_code, 401)
        for metodo, ruta, datos in rutas_t:
            with self.subTest(ruta=ruta, caso=403):
                self.assertEqual(self.pedir(self.admin, metodo, ruta, datos).status_code, 403)
        for metodo, ruta, datos in rutas_a:
            with self.subTest(ruta=ruta, caso=403):
                self.assertEqual(self.pedir(self.t1, metodo, ruta, datos).status_code, 403)
        for metodo, ruta, datos in rutas_a[2:]:
            with self.subTest(ruta=ruta, caso=404):
                self.assertEqual(self.pedir(self.admin, metodo, ruta, datos).status_code, 404)
        self.assertEqual(self.pedir(self.t1, "post", "/api/logistica/llegadas").status_code, 409)
        self.assertEqual(self.pedir(self.t1, "post", "/api/logistica/recogidas",
                                    {"id_centro": self.centro1.pk, "muestras": []}).status_code, 422)
        self.assertEqual(self.pedir(self.t1, "get", "/api/logistica/orden-del-dia?fecha=2026-01-02").status_code, 404)
        fuera = self.retiro_valido().replace(hour=20).isoformat()
        self.assertEqual(self.pedir(self.admin, "post", "/api/logistica/sample-sets/999/retiro",
                                    {"fecha_hora": fuera, "lugar": "LP"}).status_code, 422)


class HistorialRecorridosTests(BaseLogistica):
    """CT (P-54): historial de Órdenes del día del Transportista, de solo lectura."""
    cliente = ApiLogisticaTests.cliente
    pedir = ApiLogisticaTests.pedir

    def orden_pasada(self, transportista, dias, centros):
        dia = timezone.localdate() - timedelta(days=dias)
        orden = OrdenDelDia.objects.create(id_usuario=transportista, fecha=dia,       # D-53: cerrada ese día
                                           cerrado_en=datetime(dia.year, dia.month, dia.day, 18, 0, tzinfo=ZONA))
        for posicion, centro in enumerate(centros, start=1):
            Recorre.objects.create(id_orden_del_dia=orden, id_centro_de_extraccion=centro, posicion=posicion)
        return orden

    def recogida_el(self, transportista, dias, *, llegada):
        m = self.muestra()
        dia = timezone.localdate() - timedelta(days=dias)
        m.id_transportista = transportista
        m.fecha_recogida = datetime(dia.year, dia.month, dia.day, 10, 0, tzinfo=ZONA)
        if llegada:
            m.estado_logistico = Muestra.EstadoLogistico.RECIBIDA
            m.fecha_llegada_central = m.fecha_recogida + timedelta(hours=3)
        else:
            m.estado_logistico = Muestra.EstadoLogistico.EN_TRANSPORTE
        m.save()
        return m

    def test_historial_excluye_hoy_ordena_y_cuenta_por_fecha(self):
        otro = CentroDeExtraccion.objects.create(ubicacion="Centro Berisso", id_provincia=self.centro1.id_provincia)
        ayer = self.orden_pasada(self.t1, 1, [otro, self.centro1])
        antes = self.orden_pasada(self.t1, 3, [self.centro1])
        self.recogida_el(self.t1, 1, llegada=True)
        self.recogida_el(self.t1, 1, llegada=False)
        self.recogida_el(self.t2, 1, llegada=True)          # de otro Transportista: no cuenta
        respuesta = self.pedir(self.t1, "get", "/api/logistica/historial")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(datos["count"], 2)
        self.assertEqual([o["id_orden"] for o in datos["items"]], [ayer.pk, antes.pk])
        primero = datos["items"][0]
        self.assertEqual(primero["paradas"], [{"posicion": 1, "centro": "Centro Berisso"},
                                              {"posicion": 2, "centro": "Centro La Plata"}])
        self.assertEqual((primero["muestras_recogidas"], primero["muestras_con_llegada"]), (2, 1))
        self.assertEqual((datos["items"][1]["muestras_recogidas"], datos["items"][1]["muestras_con_llegada"]), (0, 0))
        self.assertEqual(set(primero), {"id_orden", "fecha", "paradas", "muestras_recogidas", "muestras_con_llegada"})

    def test_d53_cuenta_las_recogidas_de_todo_el_recorrido(self):
        orden = self.orden_pasada(self.t1, 5, [self.centro1])
        cierre = timezone.localdate() - timedelta(days=2)
        orden.cerrado_en = datetime(cierre.year, cierre.month, cierre.day, 18, 0, tzinfo=ZONA)
        orden.save()
        for dias in (5, 3, 1):              # la última es posterior al cierre: no cuenta
            self.recogida_el(self.t1, dias, llegada=True)
        item = self.pedir(self.t1, "get", "/api/logistica/historial").json()["items"][0]
        self.assertEqual((item["muestras_recogidas"], item["muestras_con_llegada"]), (2, 2))

    def test_historial_solo_propio(self):
        self.orden_pasada(self.t2, 1, [self.centro2])
        datos = self.pedir(self.t1, "get", "/api/logistica/historial").json()
        self.assertEqual(datos["count"], 0)

    def test_historial_permisos(self):
        self.assertEqual(self.pedir(None, "get", "/api/logistica/historial").status_code, 401)
        for actor in (self.admin, self.medico):
            with self.subTest(actor=actor.login):
                self.assertEqual(self.pedir(actor, "get", "/api/logistica/historial").status_code, 403)

    def test_historial_paginado(self):
        for dias in range(1, TAMANIO_PAGINA + 3):
            self.orden_pasada(self.t1, dias, [self.centro1])
        pagina2 = self.pedir(self.t1, "get", "/api/logistica/historial?page=2").json()
        self.assertEqual(pagina2["count"], TAMANIO_PAGINA + 2)
        self.assertEqual(len(pagina2["items"]), 2)


class ContratosNinjaTypeScriptTests(SimpleTestCase):
    """CT: regresiones estáticas entre el OpenAPI real y los tipos compartidos del frontend."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.schemas = ninja_api.get_openapi_schema()["components"]["schemas"]
        ruta = Path(__file__).resolve().parents[2] / "frontend" / "src" / "types" / "index.ts"
        cls.typescript = ruta.read_text(encoding="utf-8")

    @classmethod
    def campos_ts(cls, interfaz):
        patron = rf"export interface {re.escape(interfaz)}(?:<[^>]+>)?\s*\{{(?P<cuerpo>.*?)^}}"
        coincidencia = re.search(patron, cls.typescript, flags=re.MULTILINE | re.DOTALL)
        if not coincidencia:
            raise AssertionError(f"No se encontró la interface {interfaz}")
        cuerpo = re.sub(r"/\*.*?\*/", "", coincidencia.group("cuerpo"), flags=re.DOTALL)
        campos, buffer, nivel = {}, "", 0
        for caracter in cuerpo:
            if caracter == "{":
                nivel += 1
            elif caracter == "}":
                nivel -= 1
            if caracter == ";" and nivel == 0:
                declaracion = re.match(r"(\w+)\??\s*:\s*(.*)$", buffer.strip(), flags=re.DOTALL)
                if declaracion:
                    campos[declaracion.group(1)] = declaracion.group(2).strip()
                buffer = ""
            else:
                buffer += caracter
        return campos

    @classmethod
    def tipo_esperado(cls, propiedad):
        if "anyOf" in propiedad:
            return "|".join(sorted({cls.tipo_esperado(variante) for variante in propiedad["anyOf"]}))
        if "$ref" in propiedad:
            referencia = propiedad["$ref"].rsplit("/", 1)[-1]
            if referencia == "OrigenOut":
                return cls.tipo_esperado(cls.schemas[referencia])
            interfaces = {
                "AvisoMuestraOut": "AvisoMuestra",
                "MuestraRecibidaOut": "MuestraRecibida",
                "MuestraTransporteOut": "MuestraTransporte",
                "LlegadaOut": "Llegada",
                "LoteResumenOut": "LoteResumen",
                "OrdenDelDiaOut": "OrdenDelDia",
                "ParadaOut": "ParadaOrden",
                "SampleSetOut": "SampleSetLote",
                "ParadaHistorialOut": "ParadaHistorial",
                "RecorridoHistorialOut": "RecorridoHistorial",
                "ParadaRevisionOut": "ParadaRevision",
                "ParadaRegistradaOut": "ParadaRegistrada",
                "CambioOrdenOut": "CambioOrden",
                "OrdenRevisionOut": "OrdenRevision",
                "OrdenAbiertaOut": "OrdenAbierta",
                "CentroDisponibleOut": "CentroDisponible",
                "ProvinciaOrdenOut": "ProvinciaOrden",
                "ResultadoArmadoProvinciaOut": "ResultadoArmadoProvincia",
            }
            return interfaces[referencia]
        tipo = propiedad.get("type")
        if tipo == "array":
            items = propiedad["items"]
            if "$ref" in items:
                referencia = items["$ref"].rsplit("/", 1)[-1]
                if referencia == "OrigenOut":
                    return f"Array<{cls.tipo_esperado(items)}>"
                return f"{cls.tipo_esperado(items)}[]"
            if items.get("type") == "object":
                return f"Array<{cls.tipo_esperado(items)}>"
            return f"{cls.tipo_esperado(items)}[]"
        if tipo == "object":
            return "{" + ";".join(
                f"{nombre}:{cls.tipo_esperado(campo)}"
                for nombre, campo in propiedad["properties"].items()
            ) + "}"
        return {"integer": "number", "number": "number", "string": "string",
                "boolean": "boolean", "null": "null"}[tipo]

    @staticmethod
    def normalizar(tipo):
        sin_espacios = "".join(tipo.split())
        return "|".join(sorted(sin_espacios.split("|")))

    def afirmar_tipo(self, propiedad, tipo_ts):
        self.assertEqual(self.normalizar(tipo_ts), self.normalizar(self.tipo_esperado(propiedad)))

    def test_ct_alta_usuario_coincide_con_typescript(self):
        """D-47: mismos campos y mismos roles permitidos en AltaUsuarioIn y en AltaUsuarioPayload / RolAltaUsuario."""
        esquema = self.schemas["AltaUsuarioIn"]
        self.assertEqual(set(self.campos_ts("AltaUsuarioPayload")), set(esquema["properties"]))
        roles_ts = set(re.findall(r"'([^']+)'", re.search(r"export type RolAltaUsuario =([^;]+);",
                                                          self.typescript).group(1)))
        self.assertEqual(roles_ts, set(esquema["properties"]["rol"]["enum"]))

    def test_ct_schemas_logistica_coinciden_con_typescript(self):
        contratos = {
            "AvisoMuestraOut": "AvisoMuestra",
            "MuestraRecibidaOut": "MuestraRecibida",
            "MuestraTransporteOut": "MuestraTransporte",
            "LlegadaOut": "Llegada",
            "LoteResumenOut": "LoteResumen",
            "OrdenDelDiaOut": "OrdenDelDia",
            "OrdenAbiertaOut": "OrdenAbierta",
            "CierreOrdenIn": "CierreOrdenIn",
            "ParadaOut": "ParadaOrden",
            "SampleSetOut": "SampleSetLote",
            "ParadaHistorialOut": "ParadaHistorial",
            "RecorridoHistorialOut": "RecorridoHistorial",
            # D-44 / D-45 (2026-12-08)
            "EstudioDeLoteOut": "EstudioDeLote",
            "CentroOut": "CentroExtraccion",
            "CentroIn": "CentroIn",
            "TurnoSinAvisoOut": "TurnoSinAviso",
            # D-49 (2026-12-09)
            "ParadaRevisionOut": "ParadaRevision",
            "ParadaRegistradaOut": "ParadaRegistrada",
            "CambioOrdenOut": "CambioOrden",
            "OrdenRevisionOut": "OrdenRevision",
            "OrdenAbiertaOut": "OrdenAbierta",
            "CentroDisponibleOut": "CentroDisponible",
            "ProvinciaOrdenOut": "ProvinciaOrden",
            "OrdenesRevisionOut": "OrdenesRevision",
            "ResultadoArmadoProvinciaOut": "ResultadoArmadoProvincia",
            "ArmadoOrdenesOut": "ArmadoOrdenes",
            "EdicionOrdenIn": "EdicionOrdenIn",
        }
        for schema, interfaz in contratos.items():
            with self.subTest(schema=schema):
                propiedades = self.schemas[schema]["properties"]
                campos = self.campos_ts(interfaz)
                self.assertEqual(set(campos), set(propiedades))
                for nombre, propiedad in propiedades.items():
                    with self.subTest(schema=schema, campo=nombre):
                        self.afirmar_tipo(propiedad, campos[nombre])

    def test_ct_paginacion_logistica_solo_items_y_count(self):
        campos_genericos = self.campos_ts("Page")
        self.assertEqual(set(campos_genericos), {"items", "count"})
        self.assertEqual(self.normalizar(campos_genericos["items"]), "T[]")
        self.assertEqual(campos_genericos["count"], "number")
        elementos = {"PagedMuestraRecibidaOut": "MuestraRecibida[]", "PagedSampleSetOut": "SampleSetLote[]"}
        for schema, tipo_elemento in elementos.items():
            with self.subTest(schema=schema):
                propiedades = self.schemas[schema]["properties"]
                self.assertEqual(set(propiedades), set(campos_genericos))
                self.afirmar_tipo(propiedades["count"], "number")
                self.afirmar_tipo(propiedades["items"], tipo_elemento)

    def test_ct_comparador_rechaza_derivas_de_tipos_y_referencias(self):
        casos = {
            "array primitivo incorrecto": ({"type": "array", "items": {"type": "integer"}}, "string[]"),
            "null indebido": ({"type": "boolean"}, "boolean | null"),
            "unión adicional": ({"anyOf": [{"type": "integer"}, {"type": "null"}]}, "number | string | null"),
        }
        for nombre, (propiedad, tipo_ts) in casos.items():
            with self.subTest(caso=nombre):
                with self.assertRaises(AssertionError):
                    self.afirmar_tipo(propiedad, tipo_ts)
        with self.assertRaises(AssertionError):
            self.afirmar_tipo(self.schemas["PagedMuestraRecibidaOut"]["properties"]["items"], "SampleSetLote[]")


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class LlegadaConcurrenteTests(TransactionTestCase):
    """CT-04/05 de la operación completa; requiere bloqueos reales de PostgreSQL."""

    def setUp(self):
        self.medico = usuario("conc-llegada-medico", MEDICO_TRATANTE)
        self.t1 = usuario("conc-llegada-t1", TRANSPORTISTA)
        self.t2 = usuario("conc-llegada-t2", TRANSPORTISTA)
        self.centro1 = CentroDeExtraccion.objects.create(
            ubicacion="Centro concurrencia A",
            id_provincia=Provincia.objects.create(nombre="Provincia concurrencia A", id_usuario=self.t1))
        self.centro2 = CentroDeExtraccion.objects.create(
            ubicacion="Centro concurrencia B",
            id_provincia=Provincia.objects.create(nombre="Provincia concurrencia B", id_usuario=self.t2))
        for actor in (self.t1, self.t2):        # D-53: la llegada cierra la Orden en curso
            OrdenDelDia.objects.create(id_usuario=actor, fecha=timezone.localdate())
        self.lote = SampleSet.objects.create()
        base = datetime(2026, 12, 1, 9, tzinfo=ZONA)
        for actor, centro, prefijo in ((self.t1, self.centro1, "a"), (self.t2, self.centro2, "b")):
            for indice in range(5):
                est = crear_estudio(EstadoEstudio.LISTO_PARA_RETIRAR, medico=self.medico,
                                    paciente_usuario=usuario(f"conc-llegada-{prefijo}-{indice}", PACIENTE))
                turno = Turno.objects.create(id_estudio=est, id_centro_de_extraccion=centro,
                                             fecha_hora=base + timedelta(minutes=15 * indice))
                Muestra.objects.create(id_turno=turno, id_transportista=actor,
                                       estado_logistico=Muestra.EstadoLogistico.EN_TRANSPORTE,
                                       fecha_recogida=timezone.now())

    def test_ct05_dos_llegadas_concurrentes_completan_un_lote(self):
        if connection.vendor != 'postgresql':
            self.skipTest('Dos llegadas con bloqueos reales requieren PostgreSQL aislado')
        barrera_armado = Barrier(2)
        armado = services._armar_sample_sets

        def armado_sincronizado():
            # Ambas llegadas ya transicionaron E08→E09; no se reemplaza la lógica de armado.
            barrera_armado.wait(timeout=10)
            return armado()

        def llegar(actor):
            close_old_connections()
            try:
                services.registrar_llegada(actor=actor)
                return None
            except Exception as exc:  # se informa la excepción real de cualquier conexión
                return exc
            finally:
                close_old_connections()

        with mock.patch("logistica.services._armar_sample_sets", new=armado_sincronizado):
            with ThreadPoolExecutor(max_workers=2) as pool:
                resultados = list(pool.map(llegar, (self.t1, self.t2)))
        self.assertEqual(resultados, [None, None])
        muestras = list(Muestra.objects.order_by("pk"))
        self.assertEqual(len(muestras), 10)
        self.assertTrue(all(m.estado_logistico == Muestra.EstadoLogistico.RECIBIDA for m in muestras))
        self.assertTrue(all(m.fecha_llegada_central is not None for m in muestras))
        self.assertTrue(all(m.id_sample_set_id == self.lote.pk for m in muestras))
        self.assertEqual(SampleSet.objects.count(), 1)
        self.lote.refresh_from_db()
        self.assertEqual(self.lote.muestras.count(), 10)
        self.assertEqual(self.lote.muestras.filter(id_transportista=self.t1).count(), 5)
        self.assertEqual(self.lote.muestras.filter(id_transportista=self.t2).count(), 5)
        self.assertEqual(self.lote.estado_cantidad, SampleSet.EstadoCantidad.COMPLETO)
        self.assertIsNotNone(self.lote.fecha_listo_envio)
        self.assertIsNotNone(self.lote.fecha_autorizacion_ministerio)
        self.assertFalse(self.lote.sellado)
        self.assertNotEqual(self.lote.localizacion, Muestra.EstadoLogistico.EN_VIAJE_FACILITY)
        with mock.patch("integraciones.simuladores.SimuladorMinisterio.solicitar_autorizacion") as duplicada:
            services._solicitar_autorizaciones([self.lote.pk])
        duplicada.assert_not_called()

    def test_d53_cierre_contra_recogida_no_deja_muestras_sin_orden(self):
        if connection.vendor != 'postgresql':
            self.skipTest('El bloqueo de la Orden requiere PostgreSQL aislado')
        admin = usuario("conc-admin", ADMINISTRATIVO)
        Muestra.objects.filter(id_transportista=self.t1).update(
            estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR, id_transportista=None, fecha_recogida=None)
        orden = OrdenDelDia.objects.get(id_usuario=self.t1)
        Recorre.objects.create(id_orden_del_dia=orden, id_centro_de_extraccion=self.centro1, posicion=1)
        ids = list(Muestra.objects.filter(id_turno__id_centro_de_extraccion=self.centro1).values_list("pk", flat=True))
        salida = Barrier(2)

        def correr(operacion):
            close_old_connections()
            try:
                salida.wait(timeout=10)
                operacion()
                return True
            except (RecursoNoEncontrado, TransicionInvalida):
                return False
            finally:
                close_old_connections()

        operaciones = [
            lambda: services.registrar_recogida(actor=self.t1, id_centro=self.centro1.pk, ids_muestras=ids),
            lambda: services.cerrar_orden_del_dia(actor=admin, id_orden=orden.pk, motivo="No pudo salir hoy"),
        ]
        with ThreadPoolExecutor(max_workers=2) as pool:
            recogio, cerro = pool.map(correr, operaciones)
        self.assertNotEqual(recogio, cerro)         # nunca las dos: quedarían Muestras en transporte sin Orden

    def test_d53_dos_llegadas_del_mismo_transportista_cierran_una_sola_vez(self):
        if connection.vendor != 'postgresql':
            self.skipTest('El bloqueo de la Orden requiere PostgreSQL aislado')
        salida = Barrier(2)

        def llegar(_):
            close_old_connections()
            try:
                salida.wait(timeout=10)
                services.registrar_llegada(actor=self.t1)
                return "ok"
            except (RecursoNoEncontrado, TransicionInvalida) as exc:
                return type(exc).__name__
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = sorted(pool.map(llegar, range(2)))
        self.assertEqual(resultados, ["RecursoNoEncontrado", "ok"])
        self.assertEqual(Muestra.objects.filter(estado_logistico=Muestra.EstadoLogistico.RECIBIDA).count(), 5)


class IntegridadLotesTests(TransactionTestCase):
    def setUp(self):
        e = crear_estudio()
        self.transportista = usuario('transporte', TRANSPORTISTA)
        centro = CentroDeExtraccion.objects.create(ubicacion='Prueba', id_provincia=Provincia.objects.create(nombre='Prueba'))
        self.turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                          fecha_hora=datetime(2026, 11, 16, 9, tzinfo=ZONA))
        self.lote = SampleSet.objects.create()

    def muestra(self):
        return Muestra.objects.create(id_turno=self.turno, id_transportista=self.transportista,
                                      estado_logistico=Muestra.EstadoLogistico.RECIBIDA)

    def test_capacidad_exclusividad_y_sellado(self):
        for _ in range(10):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk, id_lote=self.lote.pk)
        with self.assertRaises(LoteSinCapacidad):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk, id_lote=self.lote.pk)
        otro = SampleSet.objects.create(sellado=True)
        with self.assertRaises(LoteSinCapacidad):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk, id_lote=otro.pk)
        with self.assertRaises(MuestraYaAsignada):
            _asignar_muestra_a_lote(id_muestra=self.lote.muestras.first().pk, id_lote=otro.pk)
        self.assertEqual(self.lote.muestras.count(), 10)

    def test_ct04_no_abre_lote_vacio_si_la_muestra_ya_tiene_lote(self):
        m = self.muestra()
        _asignar_muestra_a_lote(id_muestra=m.pk, id_lote=self.lote.pk)
        antes = SampleSet.objects.count()
        self.assertIsNone(services._abrir_lote_para(m.pk))
        self.assertEqual(SampleSet.objects.count(), antes)

    def test_armado_saltea_muestra_asignada_en_paralelo(self):
        m = self.muestra()
        with mock.patch("logistica.services._asignar_muestra_a_lote",
                        side_effect=MuestraYaAsignada("ya asignada")):
            self.assertEqual(services._armar_sample_sets(), [])
        self.assertEqual(SampleSet.objects.count(), 1)          # solo el lote del setUp; no se abrió uno vacío
        m.refresh_from_db()
        self.assertIsNone(m.id_sample_set_id)

    def test_lote_listo_para_envio_no_admite_muestras(self):
        listo = SampleSet.objects.create(fecha_listo_envio=timezone.now())
        with self.assertRaises(ErrorDeDominio):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk, id_lote=listo.pk)

    def carrera(self, pares):
        if connection.vendor != 'postgresql':
            self.skipTest('Bloqueos reales requieren PostgreSQL aislado')
        barrera = Barrier(2)

        def asignar(par):
            close_old_connections()
            try:
                barrera.wait(timeout=10)
                _asignar_muestra_a_lote(id_muestra=par[0], id_lote=par[1])
                return True
            except ErrorDeDominio:
                return False
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(asignar, pares))

    def test_ct05_concurrencia_ultima_plaza(self):
        for _ in range(9):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk, id_lote=self.lote.pk)
        resultados = self.carrera([(self.muestra().pk, self.lote.pk), (self.muestra().pk, self.lote.pk)])
        self.assertEqual(sorted(resultados), [False, True])
        self.assertEqual(self.lote.muestras.count(), 10)

    def test_ct04_concurrencia_misma_muestra(self):
        m = self.muestra()
        otro = SampleSet.objects.create()
        resultados = self.carrera([(m.pk, self.lote.pk), (m.pk, otro.pk)])
        self.assertEqual(sorted(resultados), [False, True])

    def test_historial_lote_derivado(self):
        self.assertEqual(self.lote.estado_cantidad, SampleSet.EstadoCantidad.INCOMPLETO)
        for _ in range(10):
            _asignar_muestra_a_lote(id_muestra=self.muestra().pk, id_lote=self.lote.pk)
        self.assertEqual(self.lote.estado_cantidad, SampleSet.EstadoCantidad.COMPLETO)
        self.assertEqual(self.lote.historial_estados.count(), 10)
        self.assertEqual(self.lote.historial_estados.latest('pk').cantidad, 10)

    def test_turno_concurrente(self):
        if connection.vendor != 'postgresql':
            self.skipTest('Bloqueos reales requieren PostgreSQL aislado')
        from extracciones.integridad import _persistir_turno
        fecha = self.turno.fecha_hora.replace(minute=15)
        barrera = Barrier(2)

        def reservar(_):
            close_old_connections()
            try:
                barrera.wait(timeout=10)
                _persistir_turno(id_estudio=self.turno.id_estudio_id,
                                 id_centro=self.turno.id_centro_de_extraccion_id, fecha_hora=fecha,
                                 es_feriado=lambda _: False)
                return True
            except (ErrorDeDominio, TransicionInvalida):
                return False
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = list(pool.map(reservar, range(2)))
        self.assertEqual(sorted(resultados), [False, True])


class OrdenDelDiaConsultaTests(BaseLogistica):
    """Tests para la consulta de la orden del día (GET /api/logistica/orden-del-dia)."""

    def setUp(self):
        super().setUp()
        # Crear centro extra para el transportista t1
        self.centro_extra = CentroDeExtraccion.objects.create(
            ubicacion="Centro Extra", id_provincia=self.centro1.id_provincia,
            lat=-34.93, lon=-57.96
        )
        # Asegurar que el centro1 y centro_extra están en la orden del día actual
        hoy = timezone.localdate()
        self.orden_hoy = OrdenDelDia.objects.get(id_usuario=self.t1, fecha=timezone.localdate())
        if not self.orden_hoy.recorre_set.filter(id_centro_de_extraccion=self.centro_extra).exists():
            Recorre.objects.create(id_orden_del_dia=self.orden_hoy, id_centro_de_extraccion=self.centro_extra, posicion=2)

    def _cerrar_orden_hoy(self):
        """Cierra la orden de hoy para t1."""
        hoy = timezone.localdate()
        orden = OrdenDelDia.objects.get(id_usuario=self.t1, fecha=timezone.localdate())
        orden.cerrado_en = timezone.now()
        orden.save(update_fields=["cerrado_en"])
        return orden

    def _crear_orden_futura(self, transportista, provincia, centro, dias=1):
        """Crea una orden futura para un transportista."""
        fecha = timezone.localdate() + timedelta(days=dias)
        OrdenDelDia.objects.filter(id_usuario=transportista, fecha=fecha).delete()
        orden = OrdenDelDia.objects.create(id_usuario=transportista, fecha=fecha, cerrado_en=None)
        Recorre.objects.create(id_orden_del_dia=orden, id_centro_de_extraccion=centro, posicion=1)
        return orden

    def _crear_muestra_recogida(self, transportista, centro, dias_atras=1):
        """Crea una muestra recogida hace N días."""
        dia = timezone.localdate() - timedelta(days=dias_atras)
        m = self.muestra(centro=centro)
        m.fecha_recogida = timezone.make_aware(datetime.combine(dia, datetime.min.time())) + timedelta(hours=10)
        m.estado_logistico = Muestra.EstadoLogistico.EN_TRANSPORTE
        m.id_transportista = transportista
        m.save(update_fields=["fecha_recogida", "estado_logistico", "id_transportista"])
        return m

    def cliente(self, actor):
        """Helper para crear un cliente autenticado."""
        from django.test import Client
        c = Client()
        if actor:
            c.force_login(actor)
        return c

    def pedir(self, actor, metodo, ruta, datos=None):
        c = self.cliente(actor)
        return c.get(ruta) if metodo == "get" else c.post(ruta, datos or {}, content_type="application/json")

    def test_a_sin_fecha_devuelve_orden_abierta_con_fecha_anterior_a_hoy(self):
        """(a) Sin fecha devuelve la orden abierta con fecha anterior a hoy."""
        # Cerrar la orden de hoy (creada en setUp) para no violar constraint de única abierta
        self._cerrar_orden_hoy()
        
        # Crear orden para ayer (abierta) con Recorre
        ayer = timezone.localdate() - timedelta(days=1)
        orden_ayer = OrdenDelDia.objects.create(
            id_usuario=self.t1, fecha=ayer, cerrado_en=None
        )
        Recorre.objects.create(id_orden_del_dia=orden_ayer, id_centro_de_extraccion=self.centro1, posicion=1)

        # Consultar sin fecha -> debe devolver la de ayer (abierta)
        t = self.cliente(self.t1)
        r = t.get("/api/logistica/orden-del-dia")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["id_orden"], orden_ayer.id_orden)
        self.assertEqual(r.json()["fecha"], ayer.isoformat())

    def test_b_sin_fecha_y_orden_cerrada_404(self):
        """(b) Sin fecha y con la orden cerrada → 404."""
        # Cerrar la orden de hoy
        hoy = timezone.localdate()
        orden_hoy = OrdenDelDia.objects.get(id_usuario=self.t1, fecha=timezone.localdate())
        orden_hoy.cerrado_en = timezone.now()
        orden_hoy.save(update_fields=["cerrado_en"])

        t = self.cliente(self.t1)
        r = t.get("/api/logistica/orden-del-dia")
        self.assertEqual(r.status_code, 404)
        self.assertIn("en curso", r.json().get("detail", "").lower())

    def test_c_sin_fecha_con_orden_futura_abierta_404(self):
        """(c) Sin fecha con orden futura abierta → 404."""
        # Cerrar la orden de hoy para poder crear la de mañana (constraint de única abierta)
        self._cerrar_orden_hoy()
        
        # Crear orden futura abierta para mañana
        manana = timezone.localdate() + timedelta(days=1)
        orden_manana = OrdenDelDia.objects.create(
            id_usuario=self.t1, fecha=manana, cerrado_en=None
        )
        Recorre.objects.create(id_orden_del_dia=orden_manana, id_centro_de_extraccion=self.centro1, posicion=1)
 
        t = self.cliente(self.t1)
        r = t.get("/api/logistica/orden-del-dia")
        self.assertEqual(r.status_code, 404)
        self.assertIn("en curso", r.json().get("detail", "").lower())

    def test_d_con_fecha_devuelve_la_de_ese_dia_aunque_cerrada(self):
        """(d) Con fecha devuelve la de ese día aunque esté cerrada."""
        hoy = timezone.localdate()
        orden_hoy = OrdenDelDia.objects.get(id_usuario=self.t1, fecha=hoy)
        orden_hoy.cerrado_en = timezone.now()
        orden_hoy.save(update_fields=["cerrado_en"])

        t = self.cliente(self.t1)
        r = t.get(f"/api/logistica/orden-del-dia?fecha={hoy.isoformat()}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["id_orden"], self.orden_hoy.pk)

    def test_e_fecha_futura_explicita_404(self):
        """(e) Fecha futura explícita → 404."""
        manana = timezone.localdate() + timedelta(days=1)
        t = self.cliente(self.t1)
        r = t.get(f"/api/logistica/orden-del-dia?fecha={manana.isoformat()}")
        self.assertEqual(r.status_code, 404)

    def test_f_otro_transportista_no_ve_orden_ajena(self):
        """(f) Otro transportista no ve la orden ajena (t1 tiene orden abierta de hoy; t2 consulta sin fecha y debe recibir 404)."""
        # Cerrar la orden de t2 para que no tenga orden abierta
        OrdenDelDia.objects.filter(id_usuario=self.t2, cerrado_en__isnull=True).update(cerrado_en=timezone.now())
        
        # t1 tiene orden abierta de hoy (creada en setUp), t2 consulta sin fecha y debe recibir 404
        t2 = self.cliente(self.t2)
        r = t2.get("/api/logistica/orden-del-dia")
        self.assertEqual(r.status_code, 404)

    def test_g_muestra_recogida_dia_1_cuenta_en_recogidas_dia_2_sin_fecha(self):
        """(g) Una muestra recogida el día 1 cuenta en 'recogidas' el día 2 consultando sin fecha."""
        # Cerrar la orden de hoy para poder crear la de ayer (constraint de única abierta)
        self._cerrar_orden_hoy()
        
        # Crear orden para ayer (abierta) con muestra recogida ayer
        ayer = timezone.localdate() - timedelta(days=1)
        orden_ayer = OrdenDelDia.objects.create(
            id_usuario=self.t1, fecha=ayer, cerrado_en=None
        )
        Recorre.objects.create(id_orden_del_dia=orden_ayer, id_centro_de_extraccion=self.centro1, posicion=1)
        
        # Crear muestra recogida ayer
        m = self._crear_muestra_recogida(self.t1, self.centro1, dias_atras=1)
        
        # Consultar hoy sin fecha -> debe contar la recogida de ayer
        hoy = timezone.localdate()
        t = self.cliente(self.t1)
        r = t.get("/api/logistica/orden-del-dia")
        self.assertEqual(r.status_code, 200)
        # La parada del centro1 debe tener recogidas = 1 (la de ayer)
        paradas = r.json()["paradas"]
        parada_centro1 = next(p for p in paradas if p["id_centro"] == self.centro1.pk)
        self.assertEqual(parada_centro1["recogidas"], 1)
