"""D-49 (P-26 provisorio, 2026-12-09): Órdenes del próximo día hábil armadas por el sistema y revisadas por el
Administrativo. Plan: plans/features/logistica/plan-revision-ordenes-del-dia.md."""
from datetime import date, datetime, timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase
from django.utils import timezone

from config.errores import TransicionInvalida
from config.factories import estudio, usuario
from extracciones.models import CentroDeExtraccion, Muestra, Provincia, Turno
from usuarios.roles import ADMINISTRATIVO, PACIENTE, TRANSPORTISTA

from . import services
from .models import CambioOrdenDelDia, OrdenDelDia, Recorre

URL = "/api/logistica/admin/ordenes-del-dia"
LUNES = date(2030, 1, 7)          # lunes fijo, sin depender del día en que corre la suite


def sin_feriados():
    return mock.patch.multiple("extracciones.calendario", preparar=mock.DEFAULT,
                               es_feriado=mock.Mock(return_value=False))


class RecorridosDePrueba:
    """Doble de la API de Recorridos (D-51): conserva origen y destino y ordena las paradas de sur a norte, un
    orden distinto del de cercanía, para comprobar que la Orden usa lo que devuelve la API."""

    def __init__(self, falla=None):
        self.falla, self.enviadas = falla, []

    def optimizar(self, coordenadas):
        from integraciones.recorridos.protocolo import RecorridoOptimizado
        self.enviadas.append(list(coordenadas))
        if self.falla:
            raise self.falla
        intermedias = sorted(coordenadas[1:-1], key=lambda c: (c.lat, c.lon))
        return RecorridoOptimizado(coordenadas=[coordenadas[0], *intermedias, coordenadas[-1]], simulado=False)


def con_api(api=None):
    return mock.patch("logistica.services.obtener_cliente", return_value=api or RecorridosDePrueba())


class ProximoDiaHabilTests(TestCase):
    def test_saltea_fin_de_semana_y_feriados(self):
        viernes, sabado = LUNES - timedelta(days=3), LUNES - timedelta(days=2)
        with sin_feriados():
            self.assertEqual(services.proximo_dia_habil(viernes), LUNES)
            self.assertEqual(services.proximo_dia_habil(sabado), LUNES)
            self.assertEqual(services.proximo_dia_habil(LUNES), LUNES + timedelta(days=1))
        with mock.patch("extracciones.calendario.preparar"), \
                mock.patch("extracciones.calendario.es_feriado", side_effect=lambda d, **_: d == LUNES):
            self.assertEqual(services.proximo_dia_habil(viernes), LUNES + timedelta(days=1))


class OrdenesBase(TestCase):
    def setUp(self):
        self.admin = usuario("admin-o", ADMINISTRATIVO)
        self.tba = usuario("trans-ba", TRANSPORTISTA)
        self.tcba = usuario("trans-cba", TRANSPORTISTA)
        self.ba = Provincia.objects.create(nombre="Buenos Aires", id_usuario=self.tba)
        self.cba = Provincia.objects.create(nombre="Córdoba", id_usuario=self.tcba)
        self.cerca = CentroDeExtraccion.objects.create(nombre="Cerca", ubicacion="a", id_provincia=self.ba,
                                                       lat=-34.92, lon=-57.95)
        self.lejos = CentroDeExtraccion.objects.create(nombre="Lejos", ubicacion="b", id_provincia=self.ba,
                                                       lat=-38.0, lon=-57.5)
        self.medio = CentroDeExtraccion.objects.create(nombre="Medio", ubicacion="c", id_provincia=self.ba,
                                                       lat=-34.8, lon=-58.0)
        self.otro = CentroDeExtraccion.objects.create(nombre="Serrano", ubicacion="d", id_provincia=self.cba)
        self.n = 0
        self.a = Client()
        self.a.force_login(self.admin)

    def lista(self, centro):
        self.n += 1
        e = estudio(medico=usuario(f"med-o{self.n}"), paciente_usuario=usuario(f"pac-o{self.n}", PACIENTE))
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                     fecha_hora=timezone.now() - timedelta(hours=2))
        return Muestra.objects.create(id_turno=turno, volumen_ml=3,
                                      estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)

    def armar(self, api=None):
        with sin_feriados(), con_api(api), \
                mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)):
            return services.armar_ordenes_del_proximo_dia_habil()

    def paradas(self, orden):
        return [r.id_centro_de_extraccion.nombre for r in orden.recorre_set.order_by("posicion")]


class ArmadoTests(OrdenesBase):
    def test_arma_por_provincia_solo_con_muestras_e_idempotente(self):
        self.lista(self.lejos)
        self.lista(self.cerca)
        resultado = self.armar()
        self.assertEqual(resultado["fecha"], LUNES)
        por_provincia = {r["provincia"]: r for r in resultado["provincias"]}
        self.assertTrue(por_provincia["Buenos Aires"]["armada"])
        self.assertFalse(por_provincia["Córdoba"]["armada"])
        self.assertIn("No hay muestras", por_provincia["Córdoba"]["detalle"])
        orden = OrdenDelDia.objects.get(id_usuario=self.tba, fecha=LUNES)
        self.assertEqual(self.paradas(orden), ["Lejos", "Cerca"])        # orden de la API (sur a norte)
        self.assertFalse(orden.orden_por_cercania)
        self.assertIs(orden.optimizacion_simulada, False)
        # segunda corrida: no duplica ni pisa
        segunda = {r["provincia"]: r for r in self.armar()["provincias"]}
        self.assertFalse(segunda["Buenos Aires"]["armada"])
        self.assertEqual(segunda["Buenos Aires"]["detalle"], "ya estaba armada")
        import re
        for item in segunda.values():                                   # textos de pantalla sin códigos internos
            self.assertIsNone(re.search(r"\b(ESC|D|P|CT|N)-\d+", item["detalle"]), item["detalle"])
        self.assertEqual(OrdenDelDia.objects.filter(fecha=LUNES).count(), 1)

    def test_comando(self):
        self.lista(self.cerca)
        salida = StringIO()
        with sin_feriados(), con_api():
            call_command("armar_ordenes_del_dia", desde=LUNES - timedelta(days=3), stdout=salida)
        self.assertIn("07/01/2030", salida.getvalue())
        self.assertIn("Buenos Aires: 1 centro(s)", salida.getvalue())


class EdicionTests(OrdenesBase):
    def setUp(self):
        super().setUp()
        self.lista(self.cerca)
        self.lista(self.lejos)
        self.armar()
        self.orden = OrdenDelDia.objects.get(id_usuario=self.tba, fecha=LUNES)

    def editar(self, centros, motivo="El transportista empieza por el sur hoy"):
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)), sin_feriados():
            return self.a.put(f"{URL}/{self.orden.pk}", {"centros": centros, "motivo": motivo},
                              content_type="application/json")

    def test_reordenar_quitar_y_agregar_registran_el_cambio(self):
        r = self.editar([self.lejos.pk, self.cerca.pk, self.medio.pk])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.paradas(self.orden), ["Lejos", "Cerca", "Medio"])
        cambio = CambioOrdenDelDia.objects.get()
        self.assertEqual((cambio.id_usuario, cambio.motivo), (self.admin, "El transportista empieza por el sur hoy"))
        self.assertEqual([p["centro"] for p in cambio.antes], ["Lejos - b", "Cerca - a"])
        self.assertEqual([p["id_centro"] for p in cambio.despues], [self.lejos.pk, self.cerca.pk, self.medio.pk])
        provincia = next(p for p in r.json()["provincias"] if p["provincia"] == "Buenos Aires")
        self.assertEqual(len(provincia["orden"]["cambios"]), 1)
        self.assertEqual(self.editar([self.medio.pk]).status_code, 200)       # quitar
        self.assertEqual(self.paradas(self.orden), ["Medio"])
        self.assertEqual(CambioOrdenDelDia.objects.count(), 2)
        with self.assertRaises(ValueError):
            CambioOrdenDelDia.objects.first().delete()                       # registro inmutable

    def test_validaciones(self):
        self.assertEqual(self.editar([self.lejos.pk, self.cerca.pk], motivo="corto").status_code, 422)
        self.assertEqual(self.editar([self.lejos.pk, self.cerca.pk]).status_code, 422)          # sin cambios
        self.assertEqual(self.editar([]).status_code, 422)
        self.assertEqual(self.editar([self.cerca.pk, self.cerca.pk]).status_code, 422)
        self.assertEqual(self.editar([self.cerca.pk, self.otro.pk]).status_code, 400)          # otra Provincia
        self.medio.fecha_desactivacion = timezone.now()
        self.medio.save()
        self.assertEqual(self.editar([self.cerca.pk, self.medio.pk]).status_code, 400)         # desactivado sin Muestras
        self.assertFalse(CambioOrdenDelDia.objects.exists())

    def test_fija_desde_su_dia_y_permisos(self):
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES):
            r = self.a.put(f"{URL}/{self.orden.pk}", {"centros": [self.lejos.pk], "motivo": "Cambio tardío de recorrido"},
                           content_type="application/json")
        self.assertEqual(r.status_code, 409)
        for actor in (self.tba, usuario("pac-x", PACIENTE)):
            c = Client()
            c.force_login(actor)
            self.assertEqual(c.get(URL).status_code, 403)
            self.assertEqual(c.put(f"{URL}/{self.orden.pk}", {"centros": [self.lejos.pk], "motivo": "x" * 20},
                                   content_type="application/json").status_code, 403)

    def test_transportista_ve_la_orden_recien_en_su_dia_y_ajustada(self):
        self.editar([self.cerca.pk, self.lejos.pk])
        t = Client()
        t.force_login(self.tba)
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)):
            self.assertEqual(t.get(f"/api/logistica/orden-del-dia?fecha={LUNES}").status_code, 404)
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES):
            r = t.get("/api/logistica/orden-del-dia")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ajustada_por_laboratorio"])
        self.assertEqual([p["id_centro"] for p in r.json()["paradas"]], [self.cerca.pk, self.lejos.pk])

    def test_listado_del_administrativo(self):
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)), sin_feriados():
            r = self.a.get(URL)
        cuerpo = r.json()
        self.assertEqual((r.status_code, cuerpo["fecha"], cuerpo["editable"]), (200, str(LUNES), True))
        ba = next(p for p in cuerpo["provincias"] if p["provincia"] == "Buenos Aires")
        self.assertEqual([p["muestras_para_retirar"] for p in ba["orden"]["paradas"]], [1, 1])
        self.assertIn("Medio - c", [c["centro"] for c in ba["centros_disponibles"]])
        cba = next(p for p in cuerpo["provincias"] if p["provincia"] == "Córdoba")
        self.assertIsNone(cba["orden"])


class ArmarDesdeLaPestanaTests(OrdenesBase):
    def test_boton_armar(self):
        self.lista(self.cerca)
        with sin_feriados(), con_api(), \
                mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)):
            r = self.a.post(f"{URL}/armar")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["fecha"], str(LUNES))
        t = Client()
        t.force_login(self.tba)
        self.assertEqual(t.post(f"{URL}/armar").status_code, 403)

    def test_errores_del_armado_por_provincia(self):
        """Antes cubierto por el botón de simulaciones: fin de semana, repetida, sin Transportista y concurrencia."""
        self.lista(self.cerca)
        with sin_feriados():
            with self.assertRaises(TransicionInvalida):
                services.generar_orden_del_dia_de_provincia(id_provincia=self.ba.pk, fecha=LUNES - timedelta(days=1))
            services.generar_orden_del_dia_de_provincia(id_provincia=self.ba.pk, fecha=LUNES)
            with self.assertRaises(TransicionInvalida):
                services.generar_orden_del_dia_de_provincia(id_provincia=self.ba.pk, fecha=LUNES)
            sin = Provincia.objects.create(nombre="Jujuy")
            with self.assertRaises(TransicionInvalida):
                services.generar_orden_del_dia_de_provincia(id_provincia=sin.pk, fecha=LUNES)
        with mock.patch("logistica.models.OrdenDelDia.objects.filter") as filtro, \
                self.assertRaises(TransicionInvalida):
            filtro.return_value.exists.return_value = False
            services._persistir_orden_del_dia(transportista=self.tba, fecha=LUNES, centros=[self.cerca])


class ArmadoConApiDeRecorridosTests(OrdenesBase):
    """D-51 (P-75 provisorio, 2026-12-14): la Orden sale de la API de Recorridos, sin orden de respaldo; los Centros
    sin coordenadas no entran y se informan; el Transportista no los ve."""

    def test_envia_el_laboratorio_como_origen_y_destino_y_guarda_el_orden_de_la_api(self):
        from django.conf import settings
        from integraciones.recorridos.protocolo import Coordenada
        self.lista(self.cerca)
        self.lista(self.medio)
        self.lista(self.lejos)
        api = RecorridosDePrueba()
        self.armar(api)
        laboratorio = Coordenada(*settings.LABORATORIO_CENTRAL)
        (enviadas,) = api.enviadas
        self.assertEqual((enviadas[0], enviadas[-1], len(enviadas)), (laboratorio, laboratorio, 5))
        orden = OrdenDelDia.objects.get(id_usuario=self.tba, fecha=LUNES)
        self.assertEqual(self.paradas(orden), ["Lejos", "Cerca", "Medio"])
        self.assertEqual((orden.orden_por_cercania, orden.optimizacion_simulada), (False, False))

    def test_si_la_api_falla_no_arma_y_lo_informa_sin_cortar_las_demas(self):
        from config.errores import IntegracionNoDisponible
        con_punto = CentroDeExtraccion.objects.create(nombre="Córdoba centro", ubicacion="e", id_provincia=self.cba,
                                                      lat=-31.42, lon=-64.19)
        self.lista(self.cerca)
        self.lista(con_punto)
        falla = RecorridosDePrueba(falla=IntegracionNoDisponible("caída", servicio="Recorridos"))
        with self.assertLogs("logistica", level="ERROR"):
            resultado = {r["provincia"]: r for r in self.armar(falla)["provincias"]}
        self.assertEqual(len(falla.enviadas), 2)                               # se intentó cada Provincia
        for provincia in ("Buenos Aires", "Córdoba"):
            self.assertFalse(resultado[provincia]["armada"])
            self.assertIn("servicio de recorridos", resultado[provincia]["detalle"])
        self.assertFalse(OrdenDelDia.objects.exists())
        self.armar()                                                           # reintento: ahora sí
        self.assertEqual(OrdenDelDia.objects.count(), 2)

    def test_centros_sin_coordenadas_no_entran_y_se_informan(self):
        self.lista(self.cerca)
        self.lista(self.otro)                                                  # Córdoba: único Centro, sin punto
        sin_punto = CentroDeExtraccion.objects.create(nombre="Sin punto", ubicacion="f", id_provincia=self.ba)
        self.lista(sin_punto)
        resultado = {r["provincia"]: r for r in self.armar()["provincias"]}
        ba, cba = resultado["Buenos Aires"], resultado["Córdoba"]
        self.assertTrue(ba["armada"])
        self.assertEqual(ba["centros_sin_coordenadas"], ["Sin punto - f"])
        self.assertIn("sin coordenadas", ba["detalle"])
        orden = OrdenDelDia.objects.get(id_usuario=self.tba, fecha=LUNES)
        self.assertEqual(self.paradas(orden), ["Cerca"])
        self.assertFalse(cba["armada"])
        self.assertEqual(cba["centros_sin_coordenadas"], ["Serrano - d"])
        self.assertIn("no tienen coordenadas", cba["detalle"])
        self.assertFalse(OrdenDelDia.objects.filter(id_usuario=self.tcba).exists())

    def test_no_se_agrega_un_centro_sin_coordenadas_y_el_transportista_no_lo_ve(self):
        self.lista(self.cerca)
        self.armar()
        orden = OrdenDelDia.objects.get(id_usuario=self.tba, fecha=LUNES)
        sin_punto = CentroDeExtraccion.objects.create(nombre="Sin punto", ubicacion="f", id_provincia=self.ba)
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)), sin_feriados():
            r = self.a.put(f"{URL}/{orden.pk}", {"centros": [self.cerca.pk, sin_punto.pk],
                                                 "motivo": "Sumar el centro nuevo del barrio"},
                           content_type="application/json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("coordenadas", r.json()["detail"])
        Recorre.objects.create(id_orden_del_dia=orden, id_centro_de_extraccion=sin_punto, posicion=2)   # Orden previa
        t = Client()
        t.force_login(self.tba)
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES):
            paradas = t.get("/api/logistica/orden-del-dia").json()["paradas"]
        self.assertEqual([p["id_centro"] for p in paradas], [self.cerca.pk])

    def test_el_listado_informa_el_origen_del_orden(self):
        self.lista(self.cerca)
        self.armar()
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)), sin_feriados():
            cuerpo = self.a.get(URL).json()
        ba = next(p for p in cuerpo["provincias"] if p["provincia"] == "Buenos Aires")
        self.assertIs(ba["orden"]["optimizacion_simulada"], False)
        self.assertFalse(ba["orden"]["orden_por_cercania"])


class RecorridoAbiertoTests(OrdenesBase):
    """D-53: a lo sumo una Orden sin cerrar por Transportista; la cierra la llegada o el Administrativo."""
    MARTES = LUNES + timedelta(days=1)

    def setUp(self):
        super().setUp()
        self.muestra = self.lista(self.cerca)
        self.armar()
        self.orden = OrdenDelDia.objects.get(id_usuario=self.tba)
        self.t = Client()
        self.t.force_login(self.tba)

    def en(self, dia):
        return mock.patch("django.utils.timezone.localdate", return_value=dia)

    def recoger(self, muestra, dia):
        with self.en(dia):
            return self.t.post("/api/logistica/recogidas",
                               {"id_centro": self.cerca.pk, "muestras": [muestra.pk]}, content_type="application/json")

    def cerrar(self, motivo="El transportista no pudo salir", cliente=None, orden=None):
        with self.en(self.MARTES), sin_feriados():
            return (cliente or self.a).post(f"{URL}/{(orden or self.orden).pk}/cerrar", {"motivo": motivo},
                                            content_type="application/json")

    def test_restriccion_una_sola_sin_cerrar(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            OrdenDelDia.objects.create(id_usuario=self.tba, fecha=self.MARTES)
        with self.assertRaisesMessage(TransicionInvalida, "sin cerrar"):
            services._persistir_orden_del_dia(transportista=self.tba, fecha=self.MARTES, centros=[self.cerca])
        self.orden.cerrado_en = timezone.now()
        self.orden.save()
        services._persistir_orden_del_dia(transportista=self.tba, fecha=self.MARTES, centros=[self.cerca])

    def test_sigue_en_curso_al_dia_siguiente_y_la_llegada_la_cierra(self):
        with self.en(self.MARTES):
            r = self.t.get("/api/logistica/orden-del-dia")
        self.assertEqual((r.status_code, r.json()["fecha"], r.json()["cerrado_en"]), (200, str(LUNES), None))
        self.assertEqual(self.recoger(self.muestra, self.MARTES).status_code, 201)
        # La recogida usa la hora real; la suite trabaja sobre una fecha fija.
        Muestra.objects.filter(pk=self.muestra.pk).update(fecha_recogida=timezone.make_aware(datetime(2030, 1, 8, 10)))
        with self.en(self.MARTES):
            self.assertEqual(self.t.get("/api/logistica/orden-del-dia").json()["paradas"][0]["recogidas"], 1)
            self.assertEqual(self.t.post("/api/logistica/llegadas").status_code, 201)
            self.assertEqual(self.t.get("/api/logistica/orden-del-dia").status_code, 404)
            self.assertEqual(self.t.post("/api/logistica/llegadas").status_code, 404)
            # Igual que la recogida: el cierre usa la hora real y se lleva a la fecha fija de la suite.
            OrdenDelDia.objects.filter(pk=self.orden.pk).update(
                cerrado_en=timezone.make_aware(datetime(2030, 1, 8, 18)))
            historial = self.t.get("/api/logistica/historial").json()
        self.orden.refresh_from_db()
        self.assertEqual(historial["count"], 1)
        self.assertEqual(historial["items"][0]["muestras_recogidas"], 1)

    def test_historial_no_lista_la_orden_sin_cerrar_y_la_futura_no_se_usa(self):
        with self.en(self.MARTES):
            self.assertEqual(self.t.get("/api/logistica/historial").json()["count"], 0)
        with self.en(LUNES - timedelta(days=1)):
            self.assertEqual(self.t.get("/api/logistica/orden-del-dia").status_code, 404)
            self.assertEqual(self.t.post("/api/logistica/llegadas").status_code, 404)
        self.assertEqual(self.recoger(self.muestra, LUNES - timedelta(days=1)).status_code, 404)

    def test_el_armado_saltea_la_provincia_y_lo_informa(self):
        api = RecorridosDePrueba()
        with sin_feriados(), con_api(api), self.en(LUNES):
            resultado = services.armar_ordenes_del_proximo_dia_habil()
        ba = next(p for p in resultado["provincias"] if p["provincia"] == "Buenos Aires")
        self.assertFalse(ba["armada"])
        self.assertEqual(ba["detalle"], "El transportista ya tiene una orden sin cerrar")
        self.assertEqual(OrdenDelDia.objects.count(), 1)

    def test_el_administrativo_cierra_con_motivo(self):
        r = self.cerrar()
        self.assertEqual(r.status_code, 200)
        self.orden.refresh_from_db()
        self.assertIsNotNone(self.orden.cerrado_en)
        cambio = CambioOrdenDelDia.objects.get()
        self.assertEqual((cambio.id_usuario, cambio.motivo, cambio.despues),
                         (self.admin, "El transportista no pudo salir", []))
        self.assertEqual(cambio.antes[0]["id_centro"], self.cerca.pk)
        self.assertIsNone(next(p for p in r.json()["provincias"] if p["provincia"] == "Buenos Aires")["orden_abierta"])
        r = self.cerrar()
        self.assertEqual((r.status_code, r.json()["detail"]), (409, "La orden ya está cerrada."))

    def test_cierre_rechazado(self):
        self.assertEqual(self.cerrar(motivo="corto").status_code, 422)
        self.assertEqual(self.cerrar(cliente=self.t).status_code, 403)
        self.assertEqual(self.cerrar(cliente=Client()).status_code, 401)
        self.assertEqual(self.recoger(self.muestra, LUNES).status_code, 201)
        r = self.cerrar()
        self.assertEqual(r.status_code, 409)
        self.assertIn("muestras en transporte", r.json()["detail"])
        self.assertFalse(CambioOrdenDelDia.objects.exists())

    def test_cerrar_una_orden_inexistente_404(self):
        r = self.a.post(f"{URL}/999999/cerrar", {"motivo": "No existe esta orden"}, content_type="application/json")
        self.assertEqual(r.status_code, 404)

    def test_la_cancelada_no_es_un_recorrido(self):
        with self.en(LUNES - timedelta(days=3)), sin_feriados():
            self.a.post(f"{URL}/{self.orden.pk}/cerrar", {"motivo": "El centro avisó que no abre"},
                        content_type="application/json")
        with self.en(self.MARTES):
            self.assertEqual(self.t.get("/api/logistica/historial").json()["count"], 0)
            self.assertEqual(self.t.get(f"/api/logistica/orden-del-dia?fecha={LUNES}").status_code, 404)

    def test_cancelar_una_futura_y_no_se_edita_cerrada(self):
        with self.en(LUNES - timedelta(days=3)), sin_feriados():
            r = self.a.post(f"{URL}/{self.orden.pk}/cerrar", {"motivo": "El centro avisó que no abre"},
                            content_type="application/json")
            self.assertEqual(r.status_code, 200)
            detalle = next(p for p in r.json()["provincias"] if p["provincia"] == "Buenos Aires")["orden"]
            self.assertEqual((detalle["editable"], detalle["ajustada"]), (False, False))
            r = self.a.put(f"{URL}/{self.orden.pk}", {"centros": [self.lejos.pk], "motivo": "Cambio de recorrido"},
                           content_type="application/json")
        self.assertEqual(r.status_code, 409)
        resultado = {p["provincia"]: p for p in self.armar()["provincias"]}
        self.assertEqual(resultado["Buenos Aires"]["detalle"], "la orden de ese día ya está cerrada")

    def test_el_listado_muestra_la_orden_sin_cerrar_de_otro_dia(self):
        with self.en(LUNES), sin_feriados():
            r = self.a.get(URL)
        ba = next(p for p in r.json()["provincias"] if p["provincia"] == "Buenos Aires")
        self.assertIsNone(ba["orden"])
        self.assertEqual(ba["orden_abierta"], {"id_orden": self.orden.pk, "fecha": str(LUNES), "iniciada": True,
                                               "centros": ["Cerca - a"], "muestras_en_transporte": 0})


class MigracionCierreTests(TransactionTestCase):
    """D-53: las Órdenes anteriores quedan cerradas sin dejar Muestras en transporte sin Orden."""
    ANTES = [("logistica", "0007_cambio_orden_del_dia")]

    def test_deja_abierta_solo_la_que_se_esta_usando(self):
        hoy = timezone.localdate()
        ejecutor = MigrationExecutor(connection)
        despues = ejecutor.loader.graph.leaf_nodes("logistica")
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(despues))
        ejecutor.migrate(self.ANTES)
        sin_viaje = usuario("trans-mig-1", TRANSPORTISTA)
        con_viaje = usuario("trans-mig-2", TRANSPORTISTA)
        apps = MigrationExecutor(connection).loader.project_state(self.ANTES).apps
        Orden = apps.get_model("logistica", "OrdenDelDia")

        def orden(u, dias):
            return Orden.objects.create(id_usuario_id=u.pk, fecha=hoy + timedelta(days=dias)).pk

        vieja, de_hoy, futura = orden(sin_viaje, -5), orden(sin_viaje, 0), orden(sin_viaje, 1)
        anterior, con_muestras = orden(con_viaje, -3), orden(con_viaje, -1)
        orden_futura = orden(con_viaje, 2)
        provincia = Provincia.objects.create(nombre="Salta", id_usuario=con_viaje)
        centro = CentroDeExtraccion.objects.create(nombre="N", ubicacion="n", id_provincia=provincia)
        turno = Turno.objects.create(id_estudio=estudio(medico=usuario("med-mig"),
                                                        paciente_usuario=usuario("pac-mig", PACIENTE)),
                                     id_centro_de_extraccion=centro, fecha_hora=timezone.now() - timedelta(days=2))
        Muestra.objects.create(id_turno=turno, id_transportista=con_viaje,
                               estado_logistico=Muestra.EstadoLogistico.EN_TRANSPORTE)

        MigrationExecutor(connection).migrate(despues)

        cierres = {o.pk: o.cerrado_en for o in OrdenDelDia.objects.all()}
        self.assertEqual({pk for pk, c in cierres.items() if c is None}, {de_hoy, con_muestras})
        for pk, dias in ((vieja, -5), (anterior, -3)):
            self.assertEqual(timezone.localtime(cierres[pk]).date(), hoy + timedelta(days=dias))
        self.assertIsNotNone(cierres[futura])
        self.assertIsNotNone(cierres[orden_futura])


class MigracionCierreTrasLaEntregaTests(TransactionTestCase):
    """D-53: si la Orden de hoy ya se entregó, la que sigue en uso es la de mañana."""

    def test_cierra_la_de_hoy_y_deja_la_de_manana(self):
        hoy = timezone.localdate()
        ejecutor = MigrationExecutor(connection)
        despues = ejecutor.loader.graph.leaf_nodes("logistica")
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(despues))
        ejecutor.migrate(MigracionCierreTests.ANTES)
        transportista = usuario("trans-mig-3", TRANSPORTISTA)
        apps = MigrationExecutor(connection).loader.project_state(MigracionCierreTests.ANTES).apps
        Orden = apps.get_model("logistica", "OrdenDelDia")
        de_hoy, manana = [Orden.objects.create(id_usuario_id=transportista.pk, fecha=hoy + timedelta(days=d)).pk
                          for d in (0, 1)]
        provincia = Provincia.objects.create(nombre="Jujuy", id_usuario=transportista)
        centro = CentroDeExtraccion.objects.create(nombre="N", ubicacion="n", id_provincia=provincia)
        turno = Turno.objects.create(id_estudio=estudio(medico=usuario("med-mig3"),
                                                        paciente_usuario=usuario("pac-mig3", PACIENTE)),
                                     id_centro_de_extraccion=centro, fecha_hora=timezone.now() - timedelta(days=1))
        Muestra.objects.create(id_turno=turno, id_transportista=transportista, fecha_recogida=timezone.now(),
                               fecha_llegada_central=timezone.now(),
                               estado_logistico=Muestra.EstadoLogistico.RECIBIDA)

        MigrationExecutor(connection).migrate(despues)

        self.assertIsNotNone(OrdenDelDia.objects.get(pk=de_hoy).cerrado_en)
        self.assertIsNone(OrdenDelDia.objects.get(pk=manana).cerrado_en)


class OrdenDelDiaCerradoEnTests(TestCase):
    """Tests para el campo cerrado_en (D-53)."""

    def setUp(self):
        self.transportista = usuario("trans-cerrado", TRANSPORTISTA)
        self.provincia = Provincia.objects.create(nombre="Provincia Cerrado", id_usuario=self.transportista)
        self.centro = CentroDeExtraccion.objects.create(nombre="Centro Cerrado", ubicacion="x",
                                                         id_provincia=self.provincia, lat=-34.0, lon=-58.0)

    def _crear_orden_y_muestras(self, fecha, cerrada=False):
        """Crea una orden con una muestra lista para retirar."""
        self.n = getattr(self, 'n', 0) + 1
        e = estudio(medico=usuario(f"med-c{self.n}"), paciente_usuario=usuario(f"pac-c{self.n}", PACIENTE))
        ahora = timezone.now()
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=self.centro,
                                     fecha_hora=ahora - timedelta(hours=2))
        Muestra.objects.create(id_turno=turno, volumen_ml=3,
                               estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        from logistica.services import generar_orden_del_dia_de_provincia
        with mock.patch("extracciones.calendario.preparar"), mock.patch("extracciones.calendario.es_feriado", return_value=False):
            resultado = generar_orden_del_dia_de_provincia(id_provincia=self.provincia.pk, fecha=fecha)
        orden = resultado["orden"]
        if cerrada:
            OrdenDelDia.objects.filter(pk=orden.pk).update(cerrado_en=timezone.now())
            orden.refresh_from_db()
        return orden

    def test_campo_cerrado_en_existe_y_es_nullable(self):
        """El campo cerrado_en existe y permite null (orden abierta)."""
        orden = self._crear_orden_y_muestras(LUNES)
        self.assertTrue(hasattr(orden, 'cerrado_en'))
        self.assertIsNone(orden.cerrado_en)

    def test_orden_nueva_queda_con_cerrado_en_nulo(self):
        """Una orden recién creada queda con cerrado_en = None (abierta)."""
        orden = self._crear_orden_y_muestras(LUNES + timedelta(days=7))
        self.assertIsNone(orden.cerrado_en)


class OrdenDelDiaUnicaAbiertaTests(TestCase):
    """Tests para la restricción de una sola orden abierta por transportista (D-53)."""

    def setUp(self):
        self.transportista = usuario("trans-unico", TRANSPORTISTA)
        self.transportista2 = usuario("trans-unico2", TRANSPORTISTA)
        self.provincia = Provincia.objects.create(nombre="Provincia Unica", id_usuario=self.transportista)
        self.provincia2 = Provincia.objects.create(nombre="Provincia Unica 2", id_usuario=self.transportista2)
        self.centro = CentroDeExtraccion.objects.create(nombre="Centro Unico", ubicacion="x",
                                                         id_provincia=self.provincia, lat=-34.0, lon=-58.0)
        self.centro2 = CentroDeExtraccion.objects.create(nombre="Centro Unico 2", ubicacion="y",
                                                          id_provincia=self.provincia2, lat=-34.1, lon=-58.1)

    def _crear_orden(self, transportista, provincia, centro, fecha, cerrada=False):
        """Crea una orden con una muestra lista para retirar."""
        self.n = getattr(self, 'n', 0) + 1
        e = estudio(medico=usuario(f"med-u{self.n}"), paciente_usuario=usuario(f"pac-u{self.n}", PACIENTE))
        ahora = timezone.now()
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                     fecha_hora=ahora - timedelta(hours=2))
        Muestra.objects.create(id_turno=turno, volumen_ml=3,
                               estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        from logistica.services import generar_orden_del_dia_de_provincia
        with mock.patch("extracciones.calendario.preparar"), mock.patch("extracciones.calendario.es_feriado", return_value=False):
            resultado = generar_orden_del_dia_de_provincia(id_provincia=provincia.pk, fecha=fecha)
        orden = resultado["orden"]
        if cerrada:
            OrdenDelDia.objects.filter(pk=orden.pk).update(cerrado_en=timezone.now())
            orden.refresh_from_db()
        return orden

    def test_dos_abiertas_mismo_transportista_falla(self):
        """Crear una segunda orden abierta para el mismo transportista falla (constraint UNIQUE)."""
        from config.errores import TransicionInvalida
        orden1 = self._crear_orden(self.transportista, self.provincia, self.centro, LUNES)
        self.assertIsNone(orden1.cerrado_en)
        # El servicio envuelve el IntegrityError en TransicionInvalida
        with self.assertRaises(TransicionInvalida):
            self._crear_orden(self.transportista, self.provincia, self.centro, LUNES + timedelta(days=1))

    def test_cerrada_mas_abierta_mismo_transportista_valido(self):
        """Una orden cerrada y una abierta del mismo transportista es válido."""
        orden1 = self._crear_orden(self.transportista, self.provincia, self.centro, LUNES, cerrada=True)
        self.assertIsNotNone(orden1.cerrado_en)
        orden2 = self._crear_orden(self.transportista, self.provincia, self.centro, LUNES + timedelta(days=1))
        self.assertIsNone(orden2.cerrado_en)

    def test_dos_abiertas_transportistas_distintos_valido(self):
        """Dos órdenes abiertas de transportistas distintos es válido."""
        orden1 = self._crear_orden(self.transportista, self.provincia, self.centro, LUNES)
        orden2 = self._crear_orden(self.transportista2, self.provincia2, self.centro2, LUNES)
        self.assertIsNone(orden1.cerrado_en)
        self.assertIsNone(orden2.cerrado_en)
        self.assertNotEqual(orden1.id_usuario_id, orden2.id_usuario_id)
