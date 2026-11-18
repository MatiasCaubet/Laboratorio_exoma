"""Consulta el estado de los retiros de FedEx (D-24) y aplica «En viaje a la Facility de secuenciación»
cuando FedEx informa RETIRADO. Tarea del sistema; no hay callback de FedEx."""
from django.core.management.base import BaseCommand

from config.errores import ErrorDeIntegracion
from logistica import queries, services


class Command(BaseCommand):
    help = "Consulta los retiros de FedEx programados y registra «En viaje…» con estado RETIRADO (D-24)."

    def handle(self, *args, **opciones):
        for lote in queries.lotes_con_retiro_pendiente():
            try:
                estado = services.actualizar_retiro_fedex(id_lote=lote.pk)
            except ErrorDeIntegracion as exc:
                self.stderr.write(f"Lote {lote.pk}: FedEx no disponible ({exc}).")
                continue
            self.stdout.write(f"Lote {lote.pk}: {estado}.")
