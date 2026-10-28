from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.terminologia.importacion import ErrorDeImportacion, importar


class Command(BaseCommand):
    help = (
        "Importa de la release RF2 Snapshot los síntomas de la curaduría CUR-01 y CUR-02 (o su "
        "subconjunto de trabajo CUR-05) y sus auxiliares (RN14), en una sola transacción (RN15)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--release",
            default=settings.SNOMED_RELEASE_PATH,
            help="Carpeta del paquete RF2 que contiene Snapshot/ (por defecto SNOMED_RELEASE_PATH)",
        )
        parser.add_argument(
            "--refset",
            default=settings.SNOMED_REFSET_IDIOMA,
            help="Refset de idioma (por defecto SNOMED_REFSET_IDIOMA)",
        )
        parser.add_argument(
            "--maximo",
            type=int,
            default=settings.SNOMED_SINTOMAS_MAX,
            help="Máximo de síntomas del subconjunto CUR-05; 0 = conjunto completo (por defecto SNOMED_SINTOMAS_MAX)",
        )
        parser.add_argument(
            "--exportar",
            default=settings.SNOMED_EXPORTACION_PATH,
            help="Carpeta no versionada donde se exportan el conjunto completo y el subconjunto (por defecto data/)",
        )

    def handle(self, *args, **options):
        if not options["release"]:
            raise CommandError("Indicar --release o definir SNOMED_RELEASE_PATH")

        if options["maximo"] < 0:
            raise CommandError("--maximo no puede ser negativo")
        maximo = options["maximo"] or "sin límite"
        self.stdout.write(f"Importando desde {options['release']} (refset {options['refset']}, máximo {maximo})")
        try:
            resultado = importar(options["release"], options["refset"], options["maximo"], options["exportar"])
        except ErrorDeImportacion as error:
            raise CommandError(f"{error}. No se modificó la base.") from error

        informe = resultado.informe
        self.stdout.write(f"Curaduría: {informe.candidatos} hallazgos clínicos activos")
        for motivo, cantidad in informe.excluidos.items():
            self.stdout.write(f"  excluidos por {motivo}: {cantidad}")
        self.stdout.write(f"  agregados por la lista cerrada CUR-02: {informe.lista_cerrada}")
        self.stdout.write(
            f"Subconjunto CUR-05: {len(informe.sintomas_completos) - len(informe.fuera_del_subconjunto)} "
            f"de {len(informe.sintomas_completos)} síntomas"
        )
        for tabla, cantidad in resultado.seleccionadas.items():
            escritas = resultado.escritas[tabla]
            self.stdout.write(f"  {tabla}: {cantidad} seleccionadas, {escritas} insertadas o actualizadas")
        self.stdout.write(
            f"  clasificaciones nuevas: {resultado.aprobadas} aprobadas, {resultado.rechazadas} rechazadas "
            f"por CUR-03 y {resultado.rechazadas_por_subconjunto} por quedar fuera del subconjunto"
        )
        for ruta in resultado.exportados:
            self.stdout.write(f"  exportado: {ruta}")
        if resultado.advertencias:
            self.stdout.write(
                self.style.WARNING(
                    f"  {len(resultado.advertencias)} síntomas aprobados que no se ofrecen "
                    f"(primeros: {resultado.advertencias[:5]})"
                )
            )
        self.stdout.write(self.style.SUCCESS("Importación completada"))
