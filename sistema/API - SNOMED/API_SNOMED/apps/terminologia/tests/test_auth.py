from django.test import TestCase, override_settings

URL = "/api/terminologia/sintomas/autocompletar?q=fie"


@override_settings(SNOMED_API_KEYS={"grupo_a": "clave-a", "grupo_b": "clave-b"})
class ApiKeyTest(TestCase):
    def test_sin_clave_401(self):
        r = self.client.get(URL)
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json(), {"detalle": "API key ausente o inválida"})

    def test_clave_incorrecta_401(self):
        r = self.client.get(URL, headers={"X-API-Key": "otra"})
        self.assertEqual(r.status_code, 401)

    def test_cada_grupo_con_su_clave_200(self):
        for clave in ("clave-a", "clave-b"):
            r = self.client.get(URL, headers={"X-API-Key": clave})
            self.assertEqual(r.status_code, 200)

    def test_todos_los_endpoints_protegidos(self):
        for url in ("/api/terminologia/sintomas?q=fiebre", "/api/terminologia/sintomas/386661006"):
            self.assertEqual(self.client.get(url).status_code, 401)

    @override_settings(SNOMED_API_KEYS={})
    def test_sin_claves_configuradas_se_rechaza_todo(self):
        r = self.client.get(URL, headers={"X-API-Key": "lo-que-sea"})
        self.assertEqual(r.status_code, 401)