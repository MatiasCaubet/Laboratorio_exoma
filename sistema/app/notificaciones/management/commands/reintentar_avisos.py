"""CT (2026-12-09): reintenta los avisos por correo que fallaron, con su misma clave. Pensado para correr
periódicamente; el programador (cron, Celery) no está implementado (P-68). Comparte servicio con el botón de la demo."""
from django.core.management.base import BaseCommand

from notificaciones.services import reintentar_avisos_fallidos


class Command(BaseCommand):
    help = "Reintenta los avisos por correo que fallaron."

    def handle(self, *args, **opciones):
        r = reintentar_avisos_fallidos()
        self.stdout.write(f"Avisos reenviados: {r['enviados']}. Siguen fallando: {r['fallidos']}. "
                          f"Sin más reintentos: {r['agotados']}. Sin contenido (credenciales): {r['sin_contenido']}.")
