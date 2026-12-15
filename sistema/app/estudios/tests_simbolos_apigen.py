"""Genes obligatorios desde Apigen: solo para las cinco Patologías de D-01 (D-30, D-31)."""
from unittest.mock import MagicMock

from django.test import TestCase

from config.errores import ErrorDeDominio
from estudios.models import Patologia
from estudios.services import _simbolos_obligatorios_apigen


class SimbolosObligatoriosApigenTests(TestCase):
    def setUp(self):
        self.apigen = MagicMock()
        self.apigen.genes_por_patologia.return_value = MagicMock(genes=["gla"], simulado=False)

    def test_patologia_del_catalogo_se_consulta_por_su_codigo(self):
        simbolos, simulado = _simbolos_obligatorios_apigen(Patologia.objects.create(nombre="Fabry"), self.apigen)
        self.apigen.genes_por_patologia.assert_called_once_with("FABRY")
        self.assertEqual((simbolos, simulado), (["GLA"], False))

    def test_patologia_ajena_se_rechaza_sin_consultar(self):
        with self.assertRaises(ErrorDeDominio):
            _simbolos_obligatorios_apigen(Patologia.objects.create(nombre="MPS2"), self.apigen)
        self.apigen.genes_por_patologia.assert_not_called()
