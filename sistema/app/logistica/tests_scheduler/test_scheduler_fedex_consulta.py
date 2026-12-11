"""Tests para la consulta periódica de retiros FedEx en el scheduler."""
import pytest
from unittest.mock import patch, MagicMock
from logistica import queries, services
from config.errores import IntegracionNoDisponible


class TestConsultaPeriodicaFedEx:
    """Tests para la consulta periódica de retiros FedEx."""

    def test_consultar_retiros_fedex_vacio(self):
        """Verifica comportamiento cuando no hay lotes con retiro pendiente."""
        with patch.object(queries, 'lotes_con_retiro_pendiente', return_value=[]):
            resultado = services.consultar_retiros_fedex()
            assert resultado == {"retirados": 0, "errores": 0}

    def test_consultar_retiros_fedex_exitoso(self):
        """Verifica consulta exitosa con lote retirado."""
        mock_lote = MagicMock()
        mock_lote.pk = 1
        
        with patch.object(queries, 'lotes_con_retiro_pendiente', return_value=[mock_lote]):
            with patch.object(services, 'actualizar_retiro_fedex', return_value='RETIRADO'):
                resultado = services.consultar_retiros_fedex()
                assert resultado == {"retirados": 1, "errores": 0}

    def test_consultar_retiros_fedex_error_integracion(self):
        """Verifica manejo de error de integración."""
        mock_lote = MagicMock()
        mock_lote.pk = 1
        
        from config.errores import IntegracionNoDisponible
        
        with patch.object(queries, 'lotes_con_retiro_pendiente', return_value=[mock_lote]):
            with patch.object(services, 'actualizar_retiro_fedex', side_effect=IntegracionNoDisponible("FedEx no disponible")):
                resultado = services.consultar_retiros_fedex()
                assert resultado == {"retirados": 0, "errores": 1}

    def test_consultar_retiros_fedex_error_inesperado(self):
        """Verifica manejo de error inesperado (no detiene otros lotes)."""
        mock_lote1 = MagicMock()
        mock_lote1.pk = 1
        mock_lote2 = MagicMock()
        mock_lote2.pk = 2
        
        with patch.object(queries, 'lotes_con_retiro_pendiente', return_value=[mock_lote1, mock_lote2]):
            with patch.object(services, 'actualizar_retiro_fedex', side_effect=[Exception("Error"), "RETIRADO"]):
                resultado = services.consultar_retiros_fedex()
                # Un error, uno exitoso
                assert resultado["errores"] == 1
                assert resultado["retirados"] == 1

    def test_actualizar_retiro_fedex_sin_retiro_programado(self):
        """Verifica que retorna estado actual si no hay retiro programado."""
        from logistica.models import SampleSet
        
        mock_lote = MagicMock()
        mock_lote.id_retiro_fedex = None
        mock_lote.localizacion = SampleSet.Localizacion.AUTORIZADO
        
        with patch('logistica.services._lote', return_value=mock_lote):
            resultado = services.actualizar_retiro_fedex(id_lote=1)
            assert resultado == SampleSet.Localizacion.AUTORIZADO

    def test_actualizar_retiro_fedex_ya_salio(self):
        """Verifica que retorna estado actual si ya salió."""
        from logistica.models import SampleSet
        from logistica import queries
        
        mock_lote = MagicMock()
        mock_lote.id_retiro_fedex = "R-1"
        mock_lote.localizacion = queries.EN_VIAJE
        
        with patch('logistica.services._lote', return_value=mock_lote):
            resultado = services.actualizar_retiro_fedex(id_lote=1)
            assert resultado == queries.EN_VIAJE


if __name__ == '__main__':
    pytest.main([__file__, '-v'])