from django.test import TestCase
from ninja.testing import TestClient
from config.api import api

client = TestClient(api)

class RoutesTest(TestCase):
    def test_autocompletar_no_se_interpreta_como_sctid(self):
        # La ruta /terminologia/sintomas/autocompletar debe existir
        # y no ser capturada por /terminologia/sintomas/{sctid}
        # Hacemos request con q param, debe devolver 200 o esquema válido
        resp = client.get("/terminologia/sintomas/autocompletar?q=test&limite=1")
        # No debe dar 404 por ruta mal interpretada
        self.assertNotEqual(resp.status_code, 404)
