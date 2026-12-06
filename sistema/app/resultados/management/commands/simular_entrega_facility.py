"""Simula la entrega de datos crudos de la Facility de secuenciación (V15, ESC-24, R-05).

SIMULACIÓN: no hay endpoint ni señal real de la Facility. Solo procesa estudios ya en «Siendo procesado
en la Facility de secuenciación»; cómo se llega a ese estado sigue pendiente (P-03). No ejecutar contra
la base PostgreSQL compartida sin aviso del equipo.
"""
from django.core.management.base import BaseCommand, CommandError

from config.errores import ErrorDeIntegracion, RecursoNoEncontrado, TransicionInvalida
from estudios.estados import EstadoEstudio
from estudios.models import Estudio
from resultados.services import recibir_datos_crudos


class Command(BaseCommand):
    help = ("SIMULACIÓN: entrega datos crudos ACTG de la Facility a estudios en «Siendo procesado en la "
            "Facility de secuenciación» (P-03 sigue abierto).")

    def add_arguments(self, parser):
        grupo = parser.add_mutually_exclusive_group(required=True)
        grupo.add_argument("--estudio", type=int, help="Id del estudio.")
        grupo.add_argument("--todos", action="store_true", help="Todos los estudios en procesamiento.")

    def handle(self, *args, **opciones):
        if opciones["todos"]:
            ids = list(Estudio.objects.filter(estado=EstadoEstudio.PROCESANDO).values_list("pk", flat=True))
        else:
            ids = [opciones["estudio"]]
        for id_estudio in ids:
            try:
                recibir_datos_crudos(id_estudio=id_estudio)
            except (TransicionInvalida, RecursoNoEncontrado, ErrorDeIntegracion) as exc:
                raise CommandError(f"Estudio {id_estudio}: {exc}") from exc
            self.stdout.write(f"Estudio {id_estudio}: datos crudos recibidos (simulado).")
        self.stdout.write(f"Total: {len(ids)}.")
