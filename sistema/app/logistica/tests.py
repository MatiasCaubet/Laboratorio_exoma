"""
Tests del módulo logistica.
Casos por escenario ESC-19, ESC-20, ESC-44, ESC-45, ESC-71, ESC-72, ESC-21, ESC-22, ESC-23.
"""
from django.test import TestCase


class LogisticaTests(TestCase):
    def test_esc19_orden_dia_transportista(self):
        # ESC-19 Transportista consulta Orden del día
        raise NotImplementedError("Pendiente models")

    def test_esc20_llegada_completa_sample_set(self):
        # ESC-20 llegada completa sample set a 10
        raise NotImplementedError("Pendiente models")

    def test_esc44_llegada_deja_incompleto(self):
        # ESC-44 sample set incompleto espera
        raise NotImplementedError("Pendiente models")

    def test_esc45_pompe_urgente(self):
        # ESC-45 Pompe urgente <4 meses sale con muestras disponibles
        raise NotImplementedError("Pendiente models")

    def test_esc71_32_muestras(self):
        # ESC-71 32 muestras => 10+10+10+2
        raise NotImplementedError("Pendiente models")

    def test_esc72_mezcla_transportistas(self):
        # ESC-72 3 + 7 completan 10 conservando origen
        raise NotImplementedError("Pendiente models")

    def test_ct04_muestra_no_en_dos_lotes(self):
        # CT-04 exclusividad de Muestra por lote
        raise NotImplementedError("Pendiente models")

    def test_ct05_capacidad_concurrencia(self):
        # CT-05 capacidad ante concurrencia
        raise NotImplementedError("Pendiente models")
