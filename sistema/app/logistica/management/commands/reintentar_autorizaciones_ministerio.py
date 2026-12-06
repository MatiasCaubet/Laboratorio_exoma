"""Reintenta la Autorización del Ministerio (simulado) de los lotes en condiciones de envío que no la tienen.
Tarea del sistema (D-17); el flujo de rechazo sigue en la zona 17."""
from django.core.management.base import BaseCommand

from logistica import queries, services


class Command(BaseCommand):
    help = "Reintenta la Autorización del Ministerio de los lotes en condiciones de envío (D-17, zona 17)."

    def handle(self, *args, **opciones):
        # CT: reintento técnico ante una falla (zona 17); usa la marca del armado, no reevalúa Pompe.
        pendientes = list(queries.lotes_pendientes_de_autorizacion().values_list("pk", flat=True))
        services._solicitar_autorizaciones(pendientes)
        self.stdout.write(f"Lotes seleccionados para reintento: {len(pendientes)}.")
