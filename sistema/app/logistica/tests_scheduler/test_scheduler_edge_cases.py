"""Tests para casos edge del scheduler de Logística."""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta
from logistica.scheduler import _ejecutar_consulta_fedex, iniciar_scheduler
from logistica import queries, services
from logistica.models import SampleSet


class TestSchedulerEdgeCases:
    """Tests para casos edge del scheduler."""

    def test_ejecutar_consulta_fedex_sin_lotes(self):
        """Verifica comportamiento cuando no hay lotes pendientes."""
        with patch.object(queries, 'lotes_con_retiro_pendiente', return_value=[]):
            # No debe lanzar excepción
            _ejecutar_consulta_fedex()

    def test_ejecutar_consulta_fedex_error_integracion(self):
        """Verifica que error de integración no rompe el loop."""
        mock_lote = MagicMock()
        mock_lote.pk = 1
        
        from config.errores import IntegracionNoDisponible
        
        with patch.object(queries, 'lotes_con_retiro_pendiente', return_value=[MagicMock(pk=1)]):
            with patch.object(services, 'actualizar_retiro_fedex', side_effect=IntegracionNoDisponible("FedEx caído")):
                # No debe lanzar excepción
                _ejecutar_consulta_fedex()

    def test_ejecutar_consulta_fedex_error_inesperado(self):
        """Verifica que error inesperado no rompe el loop."""
        with patch.object(queries, 'lotes_con_retiro_pendiente', return_value=[MagicMock(pk=1)]):
            with patch.object(services, 'actualizar_retiro_fedex', side_effect=Exception("Error inesperado")):
                # No debe lanzar excepción
                _ejecutar_consulta_fedex()

    def test_iniciar_scheduler_intervalo_cero(self):
        """Verifica comportamiento con intervalo inválido."""
        with patch('logistica.scheduler.scheduler.BackgroundScheduler') as mock_scheduler_class:
            mock_scheduler = MagicMock()
            mock_scheduler_class.return_value = mock_scheduler
            mock_scheduler.running = True

            # Intervalo 0 debería ser manejado
            with pytest.raises(Exception):
                iniciar_scheduler(intervalo_minutos=0)

    def test_obtener_estado_scheduler_con_jobs_multiples(self):
        """Verifica estado con múltiples jobs."""
        import logistica.scheduler.scheduler as scheduler_module
        from datetime import datetime, timezone, timedelta
        
        mock_scheduler = MagicMock()
        mock_scheduler.running = True
        
        ahora = datetime.now(timezone.utc)
        job1 = MagicMock()
        job1.id = 'job1'
        job1.name = 'Job 1'
        job1.next_run_time = datetime.now(timezone.utc) + timedelta(minutes=2)
        job1.trigger = 'interval[0:05:00]'
        
        job2 = MagicMock()
        job2.id = 'job2'
        job2.name = 'Job 2'
        job2.next_run_time = datetime.now(timezone.utc) + timedelta(minutes=7)
        job2.trigger = 'cron[hour=0]'
        
        mock_scheduler.get_jobs.return_value = [job1, job2]
        mock_scheduler.get_job.side_effect = lambda id: job1 if id == 'job1' else job2
        
        import logistica.scheduler.scheduler as scheduler_module
        scheduler_module.scheduler = mock_scheduler
        
        from logistica.scheduler import obtener_estado_scheduler
        estado = obtener_estado_scheduler()
        
        assert estado['activo'] is True
        assert len(estado['jobs']) == 2
        assert estado['proximo_fedex'] is not None

    def test_detener_scheduler_none(self):
        """Verifica que detener scheduler None no falla."""
        import logistica.scheduler.scheduler as scheduler_module
        scheduler_module.scheduler = None
        
        from logistica.scheduler import detener_scheduler
        # No debe lanzar excepción
        detener_scheduler()

    def test_ejecutar_consulta_fedex_multiples_lotes(self):
        """Verifica procesamiento de múltiples lotes en una ejecución."""
        lote1 = MagicMock()
        lote1.pk = 1
        lote2 = MagicMock()
        lote2.pk = 2
        
        with patch.object(queries, 'lotes_con_retiro_pendiente', return_value=[lote1, lote2]):
            with patch.object(services, 'actualizar_retiro_fedex', side_effect=['RETIRADO', 'PROGRAMADO']):
                _ejecutar_consulta_fedex()
                # Ambos lotes procesados


if __name__ == '__main__':
    pytest.main([__file__, '-v'])