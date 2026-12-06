"""Carga el almacén de datos del tablero desde la base operativa (D-33, CT). Pensado para correr periódicamente
(cron o tarea programada) y a mano. Solo escribe en las tablas dw_* del almacén.

Uso: poetry run python manage.py actualizar_almacen
"""
from django.core.management.base import BaseCommand, CommandError

from almacen.etl import cargar


class Command(BaseCommand):
    help = "Reemplaza el contenido del almacén de datos del tablero con una carga completa desde la base operativa."

    def handle(self, *args, **opciones):
        try:
            carga = cargar()
        except Exception as exc:
            raise CommandError("La carga del almacén falló; ver el registro del servidor.") from exc
        total = sum(carga.filas.values())
        self.stdout.write(self.style.SUCCESS(
            f"Almacén actualizado: {total} filas en {len(carga.filas)} tablas "
            f"({(carga.fin - carga.inicio).total_seconds():.1f} s)."))
