from django.test import TestCase, override_settings
from unittest.mock import patch

from ..services.orquestador import obtener_sintoma

CLAVES = {"test": "clave-de-prueba"}


@override_settings(SNOMED_PUBLICACION="2026-08-20", SNOMED_API_KEYS=CLAVES)
class ControllerTest(TestCase):
    def setUp(self):
        self.client.defaults["HTTP_X_API_KEY"] = "clave-de-prueba"
    def test_obtener_sintoma_elegible(self):
        with patch("apps.terminologia.services.orquestador.connection") as mock_conn:
            mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
            mock_cursor.fetchone.return_value = ("123456", "Termino")
            res = obtener_sintoma("123456", "450828004")
            self.assertEqual(res["sctid"], "123456")

    def test_obtener_sintoma_no_elegible(self):
        with patch("apps.terminologia.services.orquestador.connection") as mock_conn:
            mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
            mock_cursor.fetchone.return_value = None
            res = obtener_sintoma("999999", "450828004")
            self.assertIsNone(res)

    def test_obtener_sintoma_formato_invalido(self):
        with self.assertRaises(ValueError):
            obtener_sintoma("abc", "450828004")
        with self.assertRaises(ValueError):
            obtener_sintoma("12345", "450828004")


@override_settings(SNOMED_PUBLICACION="2026-08-20", SNOMED_API_KEYS=CLAVES)
class ControllerHttpTest(TestCase):
    def setUp(self):
        self.client.defaults["HTTP_X_API_KEY"] = "clave-de-prueba"
    def test_get_sintoma_elegible_200(self):
        from ..services.orquestador import obtener_sintoma
        with patch("apps.terminologia.services.orquestador.connection") as mock_conn:
            mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
            mock_cursor.fetchone.return_value = ("12345678", "Fiebre")
            resp = self.client.get("/api/terminologia/sintomas/12345678")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data["sctid"], "12345678")

    def test_get_sintoma_no_elegible_404(self):
        with patch("apps.terminologia.services.orquestador.connection") as mock_conn:
            mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
            mock_cursor.fetchone.return_value = None
            resp = self.client.get("/api/terminologia/sintomas/99999999")
            self.assertEqual(resp.status_code, 404)

    def test_get_sintoma_formato_invalido_422(self):
        for sctid in ["abc", "123", "0123456"]:
            resp = self.client.get(f"/api/terminologia/sintomas/{sctid}")
            self.assertEqual(resp.status_code, 422)

    def test_autocompletar_no_se_interpreta_como_sctid(self):
        resp = self.client.get("/api/terminologia/sintomas/autocompletar?q=fieb&limite=1")
        self.assertNotEqual(resp.status_code, 404)
        self.assertEqual(resp.status_code, 200)

    def test_busqueda_sintomas_funciona(self):
        resp = self.client.get("/api/terminologia/sintomas?q=fiebre&limite=1")
        self.assertEqual(resp.status_code, 200)
