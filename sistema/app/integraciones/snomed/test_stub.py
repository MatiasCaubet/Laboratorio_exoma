"""Tests SNOMED stub."""
from unittest import mock
from integraciones import obtener_cliente
from integraciones.snomed.protocolo import RespuestaSintomas

def test_stub_buscar_sintomas():
    with mock.patch.dict(__import__('os').environ, {"INTEGRACION_SNOMED_MODO": "stub"}):
        cliente = obtener_cliente("snomed")
        resp = cliente.buscar_sintomas("fiebre", limite=5)
        assert isinstance(resp, RespuestaSintomas)
        assert resp.simulado is True
        assert len(resp.resultados) >= 1
        assert resp.resultados[0].sctid == "386661006"
