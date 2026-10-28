from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.terminologia.semantica import ErrorDeGlosario, cargar_glosario


class Command(BaseCommand):
    help = (
        "Carga el glosario coloquial (SEM-02) desde glosario/coloquiales.tsv, validando que cada "
        "expresión apunte a un síntoma ofrecible con el término esperado. Reemplaza el anterior."
    )

    def add_arguments(self, parser):
        parser.add_argument("--archivo", default=None, help="TSV del glosario (por defecto el del repositorio)")
        parser.add_argument("--refset", default=settings.SNOMED_REFSET_IDIOMA)

    def handle(self, *args, **options):
        try:
            cantidad = cargar_glosario(options["refset"], options["archivo"])
        except ErrorDeGlosario as error:
            raise CommandError(f"{error}\nNo se modificó la base.") from error
        self.stdout.write(self.style.SUCCESS(f"Glosario cargado: {cantidad} expresiones"))
