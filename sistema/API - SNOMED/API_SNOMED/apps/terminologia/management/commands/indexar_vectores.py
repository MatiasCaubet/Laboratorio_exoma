from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.terminologia.semantica import CodificadorOnnx, indexar


class Command(BaseCommand):
    help = (
        "Calcula los vectores de la capa semántica (SEM-01) de las descripciones y expresiones "
        "coloquiales de los síntomas ofrecibles, con el modelo recortado (q8 por defecto). Reemplaza los del "
        "mismo modelo. Requiere el grupo de dependencias 'semantica' (poetry install --with semantica)."
    )

    def add_arguments(self, parser):
        parser.add_argument("--modelo-dir", default=settings.SNOMED_MODELO_DIR,
                            help="Carpeta del modelo recortado (config.json, tokenizer.json, onnx/)")
        parser.add_argument("--modelo", default=settings.SNOMED_MODELO_SEMANTICO,
                            help="Nombre con que se guardan los vectores; la Edge Function usa el mismo")
        parser.add_argument("--archivo-onnx", default=settings.SNOMED_MODELO_ONNX,
                            help="Variante del modelo dentro de --modelo-dir (por defecto la q8)")
        parser.add_argument("--refset", default=settings.SNOMED_REFSET_IDIOMA)

    def handle(self, *args, **options):
        try:
            codificador = CodificadorOnnx(options["modelo_dir"], options["archivo_onnx"])
        except (ImportError, OSError, Exception) as error:  # dependencias o archivos faltantes
            raise CommandError(f"No se pudo cargar el modelo de {options['modelo_dir']}: {error}") from error
        filas = indexar(codificador, options["modelo"], options["refset"])
        coloquiales = sum(1 for f in filas if f.origen == "coloquial")
        self.stdout.write(self.style.SUCCESS(
            f"{len(filas)} vectores ({coloquiales} coloquiales) guardados para el modelo {options['modelo']}"
        ))
