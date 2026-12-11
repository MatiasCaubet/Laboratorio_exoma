"""D-49 (P-26 provisorio): arma la Orden del día del próximo día hábil de cada Transportista con los Centros que
tienen Muestras listas para retirar, por cercanía desde el laboratorio central. Pensado para correr cada día hábil
al cierre; el programador (cron, Celery) no está implementado (P-68). Es idempotente."""
from datetime import date

from django.core.management.base import BaseCommand

from logistica.services import armar_ordenes_del_proximo_dia_habil


class Command(BaseCommand):
    help = "Arma las Órdenes del día del próximo día hábil (saltea fines de semana y feriados)."

    def add_arguments(self, parser):
        parser.add_argument("--desde", type=date.fromisoformat,
                            help="aaaa-mm-dd: tomar este día como «hoy» (para pruebas).")

    def handle(self, *args, **opciones):
        resultado = armar_ordenes_del_proximo_dia_habil(hoy=opciones["desde"])
        self.stdout.write(f"Órdenes del día del {resultado['fecha']:%d/%m/%Y}:")
        for item in resultado["provincias"]:
            self.stdout.write(f"  {item['provincia']}: {item['detalle']}")
