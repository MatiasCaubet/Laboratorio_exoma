"""Tests para _simbolos_obligatorios_apigen con nombre directo - Commit 2 de 7"""
import unittest
from unittest.mock import patch, MagicMock
from django.test import TestCase
from estudios.models import Patologia
from estudios.services import _simbolos_obligatorios_apigen
from config.factories import usuario
from usuarios.roles import MEDICO_TRATANTE
from integraciones.recorridos.protocolo import Coordenada


class SimbolosObligatoriosApigenTests(TestCase):
    """Tests para _simbolos_obligatorios_apigen con nombre directo de patología"""

    def setUp(self):
        self.medico = usuario('medico-test', 'MEDICO_TRATANTE')
        self.patologia = Patologia.objects.create(nombre='NuevaPatologia')

    @patch('estudios.services.obtener_cliente')
    def test_simbolos_obligatorios_con_nombre_directo(self, mock_obtener_cliente):
        """Test que _simbolos_obligatorios_apigen usa el nombre directo si no está en _CODIGOS_APIGEN"""
        # Mock del cliente Apigen
        mock_cliente = MagicMock()
        mock_cliente.genes_por_patologia.return_value = MagicMock(
            genes=['GEN1', 'GEN2'],
            simulado=False
        )
        mock_obtener_cliente.return_value = mock_cliente

        # Patología NO está en _CODIGOS_APIGEN
        from estudios.services import _CODIGOS_APIGEN
        self.assertNotIn('nuevapatologia', _CODIGOS_APIGEN)

        # Debe usar el nombre directo como código
        simbolos, simulado = _simbolos_obligatorios_apigen(self.patologia)

        # Verificar que se llamó con el nombre de la patología
        mock_cliente.genes_por_patologia.assert_called_once_with('NuevaPatologia')
        self.assertEqual(simbolos, ['GEN1', 'GEN2'])
        self.assertFalse(simulado)

    @patch('estudios.services.obtener_cliente')
    def test_simbolos_obligatorios_usa_codigos_apigen_si_existe(self, mock_obtener_cliente):
        """Test que usa _CODIGOS_APIGEN si la patología está en el diccionario"""
        mock_cliente = MagicMock()
        mock_cliente.genes_por_patologia.return_value = MagicMock(
            genes=['GLA'],
            simulado=False
        )
        mock_obtener_cliente.return_value = mock_cliente

        # Patología SÍ está en _CODIGOS_APIGEN
        pat_fabry = Patologia.objects.create(nombre='Fabry')
        
        simbolos, simulado = _simbolos_obligatorios_apigen(pat_fabry)
        
        # Debe usar el código FABRY de _CODIGOS_APIGEN
        mock_cliente.genes_por_patologia.assert_called_once_with('FABRY')


if __name__ == '__main__':
    unittest.main()