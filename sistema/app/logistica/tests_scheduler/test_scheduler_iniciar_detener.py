"""Tests para iniciar y detener el scheduler de Logística."""
import pytest
from unittest.mock import patch, MagicMock
from logistica.scheduler import iniciar_scheduler, detener_scheduler, obtener_estado_scheduler


class TestSchedulerIniciarDetener:
    """Tests para iniciar y detener el scheduler."""

    def test_iniciar_scheduler_crea_background_scheduler(self):
        """Verifica que iniciar_scheduler crea un BackgroundScheduler."""
        with patch('logistica.scheduler.scheduler.BackgroundScheduler') as mock_scheduler_class:
            mock_scheduler = MagicMock()
            mock_scheduler_class.return_value = mock_scheduler
            mock_scheduler.running = True

            scheduler = iniciar_scheduler(intervalo_minutos=5)

            mock_scheduler_class.assert_called_once()
            mock_scheduler.add_job.assert_called_once()
            mock_scheduler.start.assert_called_once()
            assert scheduler.running is True

    def test_iniciar_scheduler_intervalo_personalizado(self):
        """Verifica que se puede configurar intervalo personalizado."""
        with patch('logistica.scheduler.scheduler.BackgroundScheduler') as mock_scheduler_class:
            mock_scheduler = MagicMock()
            mock_scheduler_class.return_value = mock_scheduler
            mock_scheduler.running = True

            iniciar_scheduler(intervalo_minutos=10)

            args, kwargs = mock_scheduler.add_job.call_args
            trigger = kwargs.get('trigger')
            assert trigger.interval.length == 10

    def test_iniciar_scheduler_ya_en_ejecucion(self):
        """Verifica que no se inicia dos veces."""
        with patch('logistica.scheduler.scheduler.BackgroundScheduler') as mock_scheduler_class:
            mock_scheduler = MagicMock()
            mock_scheduler_class.return_value = mock_scheduler
            mock_scheduler.running = True

            iniciar_scheduler()
            iniciar_scheduler()  # Segunda llamada

            assert mock_scheduler_class.call_count == 1

    def test_detener_scheduler_funcionando(self):
        """Verifica que detener_scheduler apaga el scheduler."""
        with patch('logistica.scheduler.scheduler.scheduler', None) as mock_global:
            mock_scheduler = MagicMock()
            mock_scheduler.running = True
            
            # Simular que el scheduler global existe
            import logistica.scheduler.scheduler as scheduler_module
            scheduler_module.scheduler = MagicMock()
            scheduler_module.scheduler.running = True
            scheduler_module.scheduler.shutdown = MagicMock()

            detener_scheduler()

            scheduler_module.scheduler.shutdown.assert_called_once_with(wait=True)

    def test_detener_scheduler_ya_detenido(self):
        """Verifica que no falla si ya está detenido."""
        import logistica.scheduler.scheduler as scheduler_module
        scheduler_module.scheduler = None

        # No debe lanzar excepción
        detener_scheduler()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])