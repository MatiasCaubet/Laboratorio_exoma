"""Tests para jobs del scheduler de Logística."""
import pytest
from unittest.mock import patch, MagicMock
from logistica.scheduler import obtener_estado_scheduler, iniciar_scheduler


class TestSchedulerJobs:
    """Tests para jobs del scheduler."""

    def test_obtener_estado_scheduler_sin_iniciar(self):
        """Verifica estado cuando scheduler no iniciado."""
        import logistica.scheduler.scheduler as scheduler_module
        scheduler_module.scheduler = None

        estado = obtener_estado_scheduler()

        assert estado['activo'] is False
        assert estado['jobs'] == []
        assert estado['proximo_fedex'] is None

    def test_obtener_estado_scheduler_con_jobs(self):
        """Verifica estado con jobs programados."""
        import logistica.scheduler.scheduler as scheduler_module
        mock_scheduler = MagicMock()
        mock_scheduler.running = True
        
        mock_job = MagicMock()
        mock_job.id = 'consultar_retiros_fedex'
        mock_job.name = 'Consulta periódica de retiros FedEx (D-24)'
        mock_job.next_run_time = None
        mock_job.trigger = 'interval[0:05:00]'
        
        mock_scheduler.get_jobs.return_value = [mock_job]
        mock_scheduler.get_job.return_value = mock_job
        scheduler_module.scheduler = mock_scheduler

        estado = obtener_estado_scheduler()

        assert estado['activo'] is True
        assert len(estado['jobs']) == 1
        assert estado['jobs'][0]['id'] == 'consultar_retiros_fedex'
        assert estado['jobs'][0]['name'] == 'Consulta periódica de retiros FedEx (D-24)'
        assert estado['proximo_fedex'] is None

    def test_obtener_estado_scheduler_con_proxima_ejecucion(self):
        """Verifica próximo tiempo de ejecución."""
        import logistica.scheduler.scheduler as scheduler_module
        from datetime import datetime, timedelta, timezone
        
        mock_scheduler = MagicMock()
        mock_scheduler.running = True
        
        proxima = datetime.now(timezone.utc) + timedelta(minutes=3)
        mock_job = MagicMock()
        mock_job.id = 'consultar_retiros_fedex'
        mock_job.name = 'Consulta periódica de retiros FedEx (D-24)'
        mock_job.next_run_time = proxima
        mock_job.trigger = 'interval[0:05:00]'
        
        mock_scheduler.get_jobs.return_value = [mock_job]
        mock_scheduler.get_job.return_value = mock_job
        scheduler_module.scheduler = mock_scheduler

        estado = obtener_estado_scheduler()

        assert estado['proximo_fedex'] is not None
        assert 'consultar_retiros_fedex' in estado['jobs'][0]['id']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])