"""Consulta el estado de los retiros de FedEx (D-24) y aplica «En viaje a la Facility de secuenciación»
cuando FedEx informa RETIRADO. Tarea del sistema; no hay callback de FedEx."""
import logging

from django.core.management.base import BaseCommand, CommandError

from config.errores import ErrorDeIntegracion
from logistica import queries, services

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Consulta los retiros de FedEx programados y registra «En viaje…» con estado RETIRADO (D-24)."

    def handle(self, *args, **opciones):
        fallidos = 0
        for lote in queries.lotes_con_retiro_pendiente():
            try:
                estado = services.actualizar_retiro_fedex(id_lote=lote.pk)
            except ErrorDeIntegracion as exc:
                fallidos += 1
                self.stderr.write(f"Lote {lote.pk}: FedEx no disponible ({exc}).")
                continue
            except Exception:
                # CT: un lote inesperado no impide consultar los restantes; el detalle queda solo en el log.
                fallidos += 1
                logger.exception("Error inesperado al consultar el retiro FedEx del lote %s.", lote.pk)
                self.stderr.write(f"Lote {lote.pk}: error inesperado; se continúa con los restantes.")
                continue
            self.stdout.write(f"Lote {lote.pk}: {estado}.")
        if fallidos:
            # CT: procesa todos los lotes, pero no presenta una ejecución con errores como exitosa.
            raise CommandError(f"Consulta finalizada con {fallidos} lote(s) con error.")
