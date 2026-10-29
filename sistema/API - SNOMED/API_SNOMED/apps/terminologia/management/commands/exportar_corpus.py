import csv
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.terminologia.importacion import ErrorDeImportacion, localizar_archivos, seleccionar
from apps.terminologia.semantica import corpus_del_modelo


class Command(BaseCommand):
    help = (
        "Exporta de la release RF2 las descripciones del corpus con que se recorta el vocabulario del "
        "modelo semántico (SEM-01, scripts/modelo/). Usa el conjunto completo de CUR-01 y CUR-02, sin "
        "el subconjunto CUR-05, y no toca la base."
    )

    def add_arguments(self, parser):
        parser.add_argument("--release", default=settings.SNOMED_RELEASE_PATH,
                            help="Carpeta del paquete RF2 que contiene Snapshot/ (por defecto SNOMED_RELEASE_PATH)")
        parser.add_argument("--refset", default=settings.SNOMED_REFSET_IDIOMA,
                            help="Refset de idioma (por defecto SNOMED_REFSET_IDIOMA)")
        parser.add_argument("--salida", default="data/modelo/corpus_descripciones.tsv",
                            help="Archivo TSV de salida, no versionado (deriva de SNOMED)")

    def handle(self, *args, **options):
        if not options["release"]:
            raise CommandError("Indicar --release o definir SNOMED_RELEASE_PATH")
        try:
            seleccion, criterios, _ = seleccionar(localizar_archivos(options["release"]), options["refset"], 0)
        except ErrorDeImportacion as error:
            raise CommandError(str(error)) from error
        filas = corpus_del_modelo(seleccion, criterios, options["refset"])

        salida = Path(options["salida"])
        salida.parent.mkdir(parents=True, exist_ok=True)
        with salida.open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.writer(archivo, delimiter="\t", lineterminator="\n")
            escritor.writerow(["sctid", "sctid_descripcion", "termino", "termino_preferido"])
            escritor.writerows(filas)
        conceptos = len({fila[0] for fila in filas})
        self.stdout.write(self.style.SUCCESS(f"{len(filas)} descripciones de {conceptos} síntomas en {salida}"))
