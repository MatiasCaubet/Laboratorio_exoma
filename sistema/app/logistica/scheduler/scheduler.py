"""Scheduler de Logística para tareas periódicas (FedEx, Ministerio, etc.).

Usa APScheduler para ejecutar tareas periódicas en segundo plano.
No requiere cron ni Celery; corre dentro del proceso de Django.
"""
import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from django.conf import settings

logger = logging.getLogger(__name__)

# Instancia global del scheduler
scheduler: Optional[BackgroundScheduler] = None


def _ejecutar_consulta_fedex():
    """Wrapper para ejecutar la consulta de FedEx en un hilo separado con contexto de Django."""
    import os
    import django
    from django.conf import settings as django_settings

    # Configurar Django si no está configurado
    if not django_settings.configured:
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
        django.setup()

    from logistica import queries, services
    from config.errores import ErrorDeIntegracion

    logger.info("Iniciando consulta periódica de retiros FedEx...")
    fallidos = 0
    for lote in queries.lotes_con_retiro_pendiente():
        try:
            estado = services.actualizar_retiro_fedex(id_lote=lote.pk)
            logger.info(f"Lote {lote.pk}: {estado}.")
        except Exception as exc:
            logger.exception("Error inesperado al consultar el retiro FedEx del lote %s.", lote.pk)
            logger.error(f"Lote {lote.pk}: error inesperado; se continúa con los restantes.")

    logger.info("Consulta periódica de retiros FedEx finalizada.")


def iniciar_scheduler(intervalo_minutos: int = 5) -> BackgroundScheduler:
    """Inicia el scheduler de tareas periódicas.

    Args:
        intervalo_minutos: Intervalo en minutos entre ejecuciones de la consulta FedEx.
                           Por defecto 5 minutos.

    Returns:
        La instancia del BackgroundScheduler iniciado.
    """
    global scheduler

    if scheduler is not None and scheduler.running:
        logger.warning("Scheduler ya está en ejecución.")
        return scheduler

    scheduler = BackgroundScheduler(timezone=settings.TIME_ZONE)

    # Agregar job para consulta periódica de FedEx
    scheduler.add_job(
        _ejecutar_consulta_fedex,
        trigger=IntervalTrigger(minutes=intervalo_minutos),
        id="consultar_retiros_fedex",
        name="Consulta periódica de retiros FedEx (D-24)",
        replace_existing=True,
        max_instances=1,  # Evitar ejecuciones concurrentes
        coalesce=True,    # Si se pierden ejecuciones, solo ejecutar la última
    )

    scheduler.start()
    logger.info(f"Scheduler iniciado con consulta FedEx cada {intervalo_minutos} minutos.")
    return scheduler


def detener_scheduler() -> None:
    """Detiene el scheduler si está en ejecución."""
    global scheduler

    if scheduler is not None and scheduler.running:
        scheduler.shutdown(wait=True)
        logger.info("Scheduler detenido.")
    else:
        logger.warning("Scheduler no estaba en ejecución.")


def obtener_estado_scheduler() -> dict:
    """Obtiene el estado actual del scheduler.

    Returns:
        Diccionario con información del estado del scheduler y próximos jobs.
    """
    if scheduler is None:
        return {
            "activo": False,
            "jobs": [],
            "proximo_fedex": None,
        }

    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
            "trigger": str(job.trigger),
        })

    fedex_job = scheduler.get_job("consultar_retiros_fedex")
    return {
        "activo": scheduler.running,
        "jobs": jobs,
        "proximo_fedex": fedex_job.next_run_time.isoformat() if fedex_job and fedex_job.next_run_time else None,
    }


# Función para iniciar automáticamente al importar (solo en modo DEBUG y no en tests)
def _auto_iniciar():
    """Inicia el scheduler automáticamente si DEBUG=True y no estamos en tests."""
    import os
    import sys

    if os.environ.get("DJANGO_SETTINGS_MODULE") and not os.environ.get("TESTING"):
        from django.conf import settings
        if settings.DEBUG and "test" not in sys.argv:
            try:
                iniciar_scheduler()
            except Exception as exc:
                logger.exception("Error al auto-iniciar scheduler: %s", exc)


# Auto-iniciar al importar el módulo
_auto_iniciar()