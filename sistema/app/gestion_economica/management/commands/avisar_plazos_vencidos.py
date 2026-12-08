"""D-43: avisa a los Pacientes con el plazo de pago vencido (D-40) que pueden pedir un plazo nuevo o desistir.

Comando de simulación, como `registrar_inasistencias`: no es cron ni Celery. El vencimiento se sigue calculando al
consultar (D-40); el comando solo emite los avisos que todavía no salieron, sin duplicarlos. En producción alguien
tiene que ejecutarlo periódicamente (P-68). La lectura del Presupuesto también avisa. La lógica está en
`services.avisar_plazos_vencidos`, que comparte con el botón de la demo.
"""
from django.core.management.base import BaseCommand, CommandError

from gestion_economica.services import avisar_plazos_vencidos


class Command(BaseCommand):
    help = "Avisa por correo a los Pacientes cuyo plazo para pagar el presupuesto venció (D-43)."

    def handle(self, *args, **options):
        resultado = avisar_plazos_vencidos(
            al_fallar=lambda estudio: self.stderr.write(f"No se pudo procesar el estudio EST-{estudio.pk:04d}."))
        self.stdout.write(f"Estudios con el plazo vencido: {resultado['vencidos']}. "
                          f"Avisos nuevos solicitados: {resultado['avisados']}.")
        if resultado["errores"]:
            raise CommandError(f"{resultado['errores']} estudio(s) no se pudieron procesar; ver el log.")
