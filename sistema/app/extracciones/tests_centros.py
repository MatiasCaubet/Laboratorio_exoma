"""D-45 (P-27 provisorio): alta y edición de Centros de extracción por el Administrativo y comando de carga.
Plan: plans/features/extracciones/plan-alta-centros.md."""
import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import CommandError, call_command
from django.test import Client, TestCase

from config.factories import usuario
from usuarios.roles import ADMINISTRATIVO, PACIENTE

from .models import CentroDeExtraccion, Provincia

URL = "/api/extracciones/admin/centros"


class CentrosAdminTests(TestCase):
    def setUp(self):
        self.admin = usuario("admin-c", ADMINISTRATIVO)
        self.paciente = usuario("pac-c", PACIENTE)
        self.ba = Provincia.objects.create(nombre="Buenos Aires")
        self.a = Client()
        self.a.force_login(self.admin)

    def crear(self, **cambios):
        datos = {"nombre": "Centro Norte", "ubicacion": "Calle 1 nro 100", "id_provincia": self.ba.pk,
                 "lat": -34.9, "lon": -57.9, **cambios}
        return self.a.post(URL, datos, content_type="application/json")

    def test_alta_listado_y_edicion(self):
        r = self.crear()
        self.assertEqual(r.status_code, 201)
        creado = r.json()
        self.assertEqual((creado["nombre"], creado["provincia"], creado["lat"]), ("Centro Norte", "Buenos Aires", -34.9))
        self.assertEqual(self.a.get(URL).json()["count"], 1)
        sin_punto = {"nombre": "Centro Sur", "ubicacion": "Calle 2", "id_provincia": self.ba.pk}
        r = self.a.put(f"{URL}/{creado['id_centro']}", sin_punto, content_type="application/json")
        self.assertEqual(r.status_code, 422)                    # D-51: no se puede quitar el punto del mapa
        r = self.a.put(f"{URL}/{creado['id_centro']}", {**sin_punto, "lat": -34.95, "lon": -57.98},
                       content_type="application/json")
        self.assertEqual(r.status_code, 200)
        centro = CentroDeExtraccion.objects.get()
        self.assertEqual((centro.nombre, centro.lat, centro.lon), ("Centro Sur", -34.95, -57.98))
        # el Paciente lo ve con su nombre
        p = Client()
        p.force_login(self.paciente)
        self.assertEqual(p.get("/api/extracciones/centros").json()[0]["nombre"], "Centro Sur")

    def test_validaciones(self):
        self.assertEqual(self.crear(nombre="  ").status_code, 422)
        self.assertEqual(self.crear(ubicacion="").status_code, 422)
        self.assertEqual(self.crear(lon=None).status_code, 422)
        sin_punto = self.crear(lat=None, lon=None)              # D-51: coordenadas obligatorias
        self.assertEqual(sin_punto.status_code, 422)
        self.assertIn("ubicación del centro en el mapa", sin_punto.json()["detail"])
        self.assertEqual(self.crear(lat=95).status_code, 422)
        self.assertEqual(self.crear(id_provincia=9999).status_code, 422)
        self.assertEqual(self.crear().status_code, 201)
        self.assertEqual(self.crear(nombre="centro norte").status_code, 409)
        otra = Provincia.objects.create(nombre="Córdoba")
        self.assertEqual(self.crear(id_provincia=otra.pk).status_code, 201)
        self.assertEqual(self.a.post(URL, {"nombre": "X"}, content_type="application/json").status_code, 422)

    def test_permisos(self):
        self.assertEqual(Client().get(URL).status_code, 401)
        p = Client()
        p.force_login(self.paciente)
        self.assertEqual(p.get(URL).status_code, 403)
        self.assertEqual(p.get("/api/extracciones/admin/provincias").status_code, 403)
        self.assertEqual(self.a.put(f"{URL}/9999", {"nombre": "a", "ubicacion": "b", "id_provincia": self.ba.pk},
                                    content_type="application/json").status_code, 404)
        self.assertEqual(self.a.get("/api/extracciones/admin/provincias").json(),
                         [{"id_provincia": self.ba.pk, "nombre": "Buenos Aires"}])


class CargarCentrosTests(TestCase):
    def setUp(self):
        Provincia.objects.create(nombre="Buenos Aires")
        self.directorio = tempfile.TemporaryDirectory()
        self.addCleanup(self.directorio.cleanup)

    def archivo(self, centros):
        ruta = Path(self.directorio.name) / "centros.json"
        ruta.write_text(json.dumps({"centros": centros}), encoding="utf-8")
        return str(ruta)

    def test_carga_idempotente(self):
        ruta = self.archivo([{"nombre": "Uno", "ubicacion": "Dir 1", "provincia": "buenos aires", "lat": -34.9,
                              "lon": -57.9},
                             {"nombre": "Dos", "ubicacion": "Dir 2", "provincia": "Buenos Aires", "lat": -34.8,
                              "lon": -58.0}])
        salida = StringIO()
        call_command("cargar_centros", ruta, stdout=salida)
        self.assertIn("Centros creados: 2", salida.getvalue())
        call_command("cargar_centros", ruta, stdout=salida)
        self.assertIn("Ya existentes (sin cambios): 2", salida.getvalue())
        self.assertEqual(CentroDeExtraccion.objects.count(), 2)

    def test_todo_o_nada(self):
        ruta = self.archivo([{"nombre": "Uno", "ubicacion": "Dir 1", "provincia": "Buenos Aires"},
                             {"nombre": "Dos", "ubicacion": "Dir 2", "provincia": "Inexistente"}])
        with self.assertRaises(CommandError):
            call_command("cargar_centros", ruta, stdout=StringIO())
        self.assertFalse(CentroDeExtraccion.objects.exists())

    def test_rechaza_la_plantilla_y_coordenadas_incompletas(self):
        plantilla = Path(__file__).parent / "datos" / "centros.plantilla.json"
        with self.assertRaisesMessage(CommandError, "marcadores"):
            call_command("cargar_centros", str(plantilla), stdout=StringIO())
        ruta = self.archivo([{"nombre": "Uno", "ubicacion": "Dir", "provincia": "Buenos Aires", "lat": -34.9}])
        with self.assertRaises(CommandError):
            call_command("cargar_centros", ruta, stdout=StringIO())
        ruta = self.archivo([{"nombre": "Uno", "ubicacion": "Dir", "provincia": "Buenos Aires"}])
        with self.assertRaisesMessage(CommandError, "falta la ubicación en el mapa"):      # D-51
            call_command("cargar_centros", ruta, stdout=StringIO())


class DesactivarCentrosTests(TestCase):
    """D-48 (P-72 provisorio): baja como desactivación; Transportista de la Provincia en solo lectura."""

    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone
        from config.factories import estudio
        from usuarios.roles import TRANSPORTISTA
        from .models import Turno
        self.admin = usuario("admin-d", ADMINISTRATIVO)
        self.pac = usuario("pac-d", PACIENTE)
        self.transportista = usuario("trans-d", TRANSPORTISTA)
        self.ba = Provincia.objects.create(nombre="Buenos Aires", id_usuario=self.transportista)
        self.cba = Provincia.objects.create(nombre="Córdoba")
        self.norte = CentroDeExtraccion.objects.create(nombre="Norte", ubicacion="Calle 1", id_provincia=self.ba)
        self.sur = CentroDeExtraccion.objects.create(nombre="Sur", ubicacion="Calle 2", id_provincia=self.ba)
        self.serrano = CentroDeExtraccion.objects.create(nombre="Serrano", ubicacion="Calle 3", id_provincia=self.cba)
        self.estudio = estudio(paciente_usuario=self.pac)
        self.turno = Turno.objects.create(id_estudio=self.estudio, id_centro_de_extraccion=self.norte,
                                          fecha_hora=timezone.now() + timedelta(days=3))
        self.a, self.p = Client(), Client()
        self.a.force_login(self.admin)
        self.p.force_login(self.pac)

    def post(self, centro, accion, cliente=None):
        return (cliente or self.a).post(f"{URL}/{centro.pk}/{accion}")

    def test_desactivar_conserva_turnos_y_sale_de_la_reserva(self):
        r = self.post(self.norte, "desactivar")
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual((cuerpo["activo"], cuerpo["turnos_futuros"]), (False, 1))
        self.assertIsNotNone(cuerpo["fecha_desactivacion"])
        self.turno.refresh_from_db()
        self.assertFalse(self.turno.cancelado)                          # solo el Paciente cancela (V08)
        nombres = [c["nombre"] for c in self.p.get("/api/extracciones/centros").json()]
        self.assertNotIn("Norte", nombres)
        self.assertIn("Sur", nombres)
        r = self.p.get(f"/api/extracciones/centros/{self.norte.pk}/disponibilidad?fecha=2030-01-07")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.post(self.norte, "desactivar").status_code, 409)
        # el listado del Administrativo lo sigue mostrando
        self.assertIn("Norte", [c["nombre"] for c in self.a.get(URL).json()["items"]])

    def test_reactivar(self):
        self.post(self.norte, "desactivar")
        r = self.post(self.norte, "reactivar")
        self.assertEqual((r.status_code, r.json()["activo"]), (200, True))
        self.assertIsNone(r.json()["fecha_desactivacion"])
        self.assertEqual(self.post(self.norte, "reactivar").status_code, 409)
        self.assertIn("Norte", [c["nombre"] for c in self.p.get("/api/extracciones/centros").json()])

    def test_solo_el_administrativo_y_centro_inexistente(self):
        self.assertEqual(self.post(self.norte, "desactivar", self.p).status_code, 403)
        self.assertEqual(self.a.post(f"{URL}/99999/desactivar").status_code, 404)

    def test_transportista_de_la_provincia_en_solo_lectura(self):
        items = {c["nombre"]: c for c in self.a.get(URL).json()["items"]}
        self.assertEqual(items["Norte"]["transportista"], "trans-d Prueba")
        self.assertIsNone(items["Serrano"]["transportista"])
        self.assertNotIn("transportista", self.p.get("/api/extracciones/centros").json()[0])

    def test_orden_del_dia_sin_desactivados_salvo_con_muestras_por_recoger(self):
        from .models import Muestra
        from . import queries
        self.post(self.sur, "desactivar")
        self.post(self.norte, "desactivar")
        Muestra.objects.create(id_turno=self.turno, volumen_ml=3,
                               estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        nombres = [c.nombre for c in queries.centros_para_orden_del_dia(self.ba.pk)]
        self.assertEqual(nombres, ["Norte"])                          # desactivado, pero con una Muestra lista
