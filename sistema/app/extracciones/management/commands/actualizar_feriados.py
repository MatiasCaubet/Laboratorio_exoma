"""Descarga el calendario oficial de feriados de argentina.gob.ar (D-42) y guarda su copia local.
El servidor también lo hace solo cuando la copia vence; este comando sirve para precargarlo o forzarlo."""
from django.core.management.base import BaseCommand
from django.utils import timezone

from extracciones import calendario


class Command(BaseCommand):
    help = ("Descarga el calendario oficial de feriados (argentina.gob.ar) del año indicado o, por defecto, del año "
            "actual y el siguiente, y guarda la copia local (D-42).")

    def add_arguments(self, parser):
        parser.add_argument("--anio", type=int, action="append", help="Año a descargar; se puede repetir.")

    def handle(self, *args, **opciones):
        actual = timezone.localdate().year
        for anio in opciones["anio"] or [actual, actual + 1]:
            registro = calendario.actualizar_anio(anio, forzar=True)
            if registro is None or registro.actualizado_en is None:
                self.stderr.write(f"{anio}: el sitio no respondió y no hay copia anterior; no se bloquea ningún día.")
            elif not registro.publicado:
                self.stdout.write(f"{anio}: el sitio todavía no publicó el calendario; no se bloquea ningún día.")
            elif registro.actualizado_en >= registro.ultimo_intento:
                bloquean = sum(f["tipo"] in calendario.TIPOS_QUE_BLOQUEAN for f in registro.feriados)
                origen = " (simulado)" if registro.simulado else ""
                self.stdout.write(f"{anio}: {len(registro.feriados)} fechas descargadas{origen}, "
                                  f"{bloquean} bloquean turnos.")
            else:
                self.stderr.write(f"{anio}: no se pudo actualizar (sitio sin respuesta o año retirado); "
                                  "se conserva la copia anterior.")
