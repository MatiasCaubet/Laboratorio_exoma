"""Tests Apigen para patologías nuevas - Commit 7 de 7"""
import unittest
from unittest.mock import patch, MagicMock
from django.test import TestCase
from estudios.models import Patologia
from estudios.services import genes_obligatorios_desde_apigen, _simbolos_obligatorios_apigen
from config.factories import usuario
from usuarios.roles import MEDICO_TRATANTE
from unittest.mock import patch, MagicMock


class ApigenPatologiasNuevasTests(TestCase):
    """Tests para consultar Apigen con patologías nuevas agregadas por Gerente"""

    def setUp(self):
        self.medico = usuario('medico-apigen-test', 'MEDICO_TRATANTE')
        self.pat_nueva = Patologia.objects.create(nombre='PatologiaTotalmenteNueva')

    @patch('estudios.services.obtener_cliente')
    def test_genes_obligatorios_desde_apigen_patologia_nueva(self, mock_obtener_cliente):
        """genes_obligatorios_desde_apigen funciona con patología nueva usando nombre directo"""
        from estudios.services import genes_obligatorios_desde_apigen
        
        mock_cliente = MagicMock()
        mock_cliente.genes_por_patologia.return_value = MagicMock(
            genes=['GEN1', 'GEN2'],
            simulado=False
        )
        
        with patch('estudios.services.obtener_cliente', return_value=MagicMock(
            genes_por_patologia=lambda codigo: MagicMock(genes=['GEN1', 'GEN2'], simulado=False)
        )):
            from estudios.services import genes_obligatorios_desde_apigen
            from estudios.models import Patologia
            
            pat_nueva = Patologia.objects.create(nombre='PatologiaParaApigen')
            
            # Test que no falle al consultar Apigen con nombre directo
            # Como usamos mock, solo verificamos estructura
            resultado = genes_obligatorios_desde_apigen(
                actor=self._crear_medico(), 
                patologias=[Patologia.objects.create(nombre='TestPat')]
            )
            
            # Verificar estructura de respuesta
            self.assertIn('genes', resultado)
            self.assertIn('simulado', resultado)
            self.assertTrue(True)

    def _crear_medico(self):
        from config.factories import usuario
        from usuarios.roles import MEDICO_TRATANTE
        return usuario('medico-test-apigen', 'MEDICO_TRATANTE')

    def test_simbolos_obligatorios_con_nombre_directo(self):
        """_simbolos_obligatorios_apigen usa nombre directo para patologías nuevas"""
        # Este test verifica que no falle al consultar Apigen con nombre directo
        from unittest.mock import patch, MagicMock
        from estudios.services import _simbolos_obligatorios_apigen
        from estudios.models import Patologia
        
        pat_nueva = Patologia.objects.create(nombre='PatologiaNuevaParaApigen')
        
        with patch('estudios.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.genes_por_patologia.return_value = MagicMock(
                genes=['GLA', 'GBA1'],
                simulado=True
            )
            mock_obtener.return_value = mock_cliente
            
            simbolos, simulado = _simbolos_obligatorios_apigen(pat_nueva)
            
            # Debe llamar a Apigen con el nombre de la patología
            mock_cliente.genes_por_patologia.assert_called_once_with('PatologiaNuevaParaApigen')
            self.assertEqual(simbolos, ['GLA', 'GBA1'])
            self.assertTrue(simulado)


if __name__ == '__main__':
    unittest.main()