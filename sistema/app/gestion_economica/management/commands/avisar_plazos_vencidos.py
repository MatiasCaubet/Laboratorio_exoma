"""D-43: avisa a los Pacientes con el plazo de pago vencido (D-40) que pueden pedir un plazo nuevo o desistir.

Comando de simulación, como `registrar_inasistencias`: no es cron ni Celery. El vencimiento se sigue calculando al
consultar (D-40); el comando solo emite los avisos que todavía no salieron, sin duplicarlos. En producción alguien
tiene que ejecutarlo periódicamente (P-68). La lectura del Presupuesto también avisa.
"""
import logging

from django.core.management.base import BaseCommand, CommandError

from gestion_economica.models import Presupuesto
from gestion_economica.services import ESTADOS_PAGABLES, avisar_plazo_vencido, calcular_plazo_pago

logger = logging.getLogger("gestion_economica")


class Command(BaseCommand):
    help = "Avisa por correo a los Pacientes cuyo plazo para pagar el presupuesto venció (D-43)."

    def handle(self, *args, **options):
        presupuestos = (Presupuesto.objects.select_related("id_estudio__id_paciente__id_usuario")
                        .filter(fecha_desistimiento__isnull=True, id_estudio__estado__in=ESTADOS_PAGABLES)
                        .order_by("id_estudio_id"))
        vencidos = avisados = errores = 0
        for presupuesto in presupuestos.iterator():
            estudio = presupuesto.id_estudio
            try:
                plazo = calcular_plazo_pago(estudio)
                if not plazo.vencido:
                    continue
                vencidos += 1
                if avisar_plazo_vencido(estudio, plazo):
                    avisados += 1
            except Exception:
                # Como consultar_retiros_fedex: se informa por Estudio y se sigue con los demás; el detalle va al log.
                errores += 1
                logger.exception("No se pudo procesar el plazo de pago del estudio %s.", estudio.pk)
                self.stderr.write(f"No se pudo procesar el estudio EST-{estudio.pk:04d}.")
        self.stdout.write(f"Estudios con el plazo vencido: {vencidos}. Avisos nuevos solicitados: {avisados}.")
        if errores:
            raise CommandError(f"{errores} estudio(s) no se pudieron procesar; ver el log.")
