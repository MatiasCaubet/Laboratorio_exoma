"""SIMULACIÓN de P-10: registra como inasistencia los turnos vencidos sin Muestra avisada. Contador por Estudio,
sin reinicio (CT provisorio). Con más de 5 inasistencias el Estudio vuelve a Por pagar (D-16).
No ejecutar contra la base PostgreSQL compartida sin aviso del equipo."""
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand
from django.utils import timezone

from extracciones.services import registrar_inasistencias

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")


class Command(BaseCommand):
    help = ("SIMULACIÓN (P-10 abierto): marca inasistencias de turnos vencidos sin Muestra y aplica D-16 "
            "(más de 5 vuelve a Por pagar). Los turnos ya excluyen feriados al reservarse (calendario CT).")

    def add_arguments(self, parser):
        parser.add_argument("--hasta", type=date.fromisoformat,
                            help="aaaa-mm-dd: considera vencidos los turnos anteriores al fin de ese día.")

    def handle(self, *args, **opciones):
        ahora = timezone.now()
        if opciones["hasta"]:
            ahora = min(ahora, datetime.combine(opciones["hasta"], time.max, tzinfo=ZONA))
        resultado = registrar_inasistencias(ahora=ahora)
        self.stdout.write(f"Inasistencias registradas: {resultado['inasistencias']}. "
                          f"Estudios que vuelven a Por pagar: {resultado['vuelven_a_por_pagar'] or 'ninguno'}.")
