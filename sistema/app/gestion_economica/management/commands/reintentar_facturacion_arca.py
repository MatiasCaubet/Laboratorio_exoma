from django.core.management.base import BaseCommand
from gestion_economica.models import ComprobanteARCA
from gestion_economica.services_facturacion import emitir_comprobante_pago


class Command(BaseCommand):
    help = 'Reintenta emisión de comprobantes ARCA en estado pendiente_reintento'

    def handle(self, *args, **options):
        qs = ComprobanteARCA.objects.filter(estado='pendiente_reintento')
        total = qs.count()
        self.stdout.write(f'Comprobantes a reintentar: {total}')
        success = 0
        failed = 0
        for comp in qs:
            try:
                emitir_comprobante_pago(comp.pago)
                success += 1
            except Exception as e:
                failed += 1
                self.stdout.write(self.style.WARNING(f'Pago {comp.pago_id}: {e}'))
        self.stdout.write(self.style.SUCCESS(f'Reintento finalizado. Exitosos: {success}, Fallidos: {failed}'))
