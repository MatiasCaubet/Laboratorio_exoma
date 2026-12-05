"""Tests del stub SNOMED; el adaptador HTTP real se verifica con MockTransport y smoke aparte."""
from unittest import mock

from django.test import SimpleTestCase

from integraciones import obtener_cliente
from integraciones.snomed.protocolo import BusquedaSintomas


class StubSnomedTests(SimpleTestCase):
    def test_d09_buscar_sintomas_devuelve_candidatos_marcados_como_simulados(self):
        with mock.patch.dict("os.environ", {"INTEGRACION_SNOMED_MODO": "stub"}):
            respuesta = obtener_cliente("snomed").buscar_sintomas("fiebre", limite=5)
        self.assertIsInstance(respuesta, BusquedaSintomas)
        self.assertTrue(respuesta.simulado)
        self.assertGreaterEqual(len(respuesta.resultados), 1)
        self.assertEqual(respuesta.resultados[0].sctid, "386661006")
