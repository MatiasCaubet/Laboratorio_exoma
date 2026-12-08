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
        r = self.a.put(f"{URL}/{creado['id_centro']}", {"nombre": "Centro Sur", "ubicacion": "Calle 2",
                                                        "id_provincia": self.ba.pk},
                       content_type="application/json")
        self.assertEqual(r.status_code, 200)
        centro = CentroDeExtraccion.objects.get()
        self.assertEqual((centro.nombre, centro.lat, centro.lon), ("Centro Sur", None, None))
        # el Paciente lo ve con su nombre
        p = Client()
        p.force_login(self.paciente)
        self.assertEqual(p.get("/api/extracciones/centros").json()[0]["nombre"], "Centro Sur")

    def test_validaciones(self):
        self.assertEqual(self.crear(nombre="  ").status_code, 422)
        self.assertEqual(self.crear(ubicacion="").status_code, 422)
        self.assertEqual(self.crear(lon=None).status_code, 422)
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
                             {"nombre": "Dos", "ubicacion": "Dir 2", "provincia": "Buenos Aires"}])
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
