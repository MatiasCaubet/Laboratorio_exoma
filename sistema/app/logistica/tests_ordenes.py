"""D-49 (P-26 provisorio, 2026-12-09): Órdenes del próximo día hábil armadas por el sistema y revisadas por el
Administrativo. Plan: plans/features/logistica/plan-revision-ordenes-del-dia.md."""
from datetime import date, timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import Client, TestCase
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

    def armar(self):
        with sin_feriados(), mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)):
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
        self.assertEqual(self.paradas(orden), ["Cerca", "Lejos"])
        self.assertTrue(orden.orden_por_cercania)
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
        with sin_feriados():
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
        self.assertEqual([p["centro"] for p in cambio.antes], ["Cerca - a", "Lejos - b"])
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
        self.assertEqual(self.editar([self.cerca.pk, self.lejos.pk]).status_code, 422)          # sin cambios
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
        self.editar([self.lejos.pk, self.cerca.pk])
        t = Client()
        t.force_login(self.tba)
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)):
            self.assertEqual(t.get(f"/api/logistica/orden-del-dia?fecha={LUNES}").status_code, 404)
        with mock.patch("django.utils.timezone.localdate", return_value=LUNES):
            r = t.get("/api/logistica/orden-del-dia")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ajustada_por_laboratorio"])
        self.assertEqual([p["id_centro"] for p in r.json()["paradas"]], [self.lejos.pk, self.cerca.pk])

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
        with sin_feriados(), mock.patch("django.utils.timezone.localdate", return_value=LUNES - timedelta(days=3)):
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
