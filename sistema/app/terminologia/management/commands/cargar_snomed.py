import os
import csv
from datetime import datetime
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from terminologia.models import TerminologyRelease, Concept, Description
from terminologia.normalizacion import normalizar


class Command(BaseCommand):
    help = "Carga SNOMED CT RF2 Snapshot desde carpeta."

    def add_arguments(self, parser):
        parser.add_argument("--ruta", required=True, help="Carpeta con archivos Snapshot RF2")
        parser.add_argument("--release", required=True, help="Nombre del lanzamiento")
        parser.add_argument("--fecha", required=True, help="Fecha YYYY-MM-DD")

    def handle(self, *args, **options):
        ruta = options["ruta"]
        nombre_release = options["release"]
        fecha_str = options["fecha"]

        if not os.path.isdir(ruta):
            raise CommandError(f"La ruta no existe: {ruta}")

        try:
            fecha = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        except ValueError:
            raise CommandError("Fecha inválida, usar YYYY-MM-DD")

        self.stdout.write(self.style.NOTIFY(f"Iniciando carga para {nombre_release}"))

        with transaction.atomic():
            release, created = TerminologyRelease.objects.get_or_create(
                name=nombre_release,
                defaults={"effective_date": fecha, "source": "SNOMED CT AR", "is_published": False},
            )

            # Cargar Concepts
            archivo_conceptos = self._encontrar_archivo(ruta, "sct2_Concept_Snapshot")
            conceptos_cargados = self._cargar_conceptos(release, archivo_conceptos)

            # Cargar Descriptions
            archivo_descripciones = self._encontrar_archivo(ruta, "sct2_Description_Snapshot")
            descripciones_cargadas = self._cargar_descripciones(release, archivo_descripciones)

            # TODO: cargar LanguageRefsetMember desde der2_cRefset_LanguageSnapshot

            release.is_published = True
            release.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Carga completada. Conceptos: {conceptos_cargados}, Descripciones: {descripciones_cargadas}"
            )
        )

    def _encontrar_archivo(self, ruta, prefijo):
        for nombre in os.listdir(ruta):
            if nombre.startswith(prefijo) and nombre.endswith(".txt"):
                return os.path.join(ruta, nombre)
        raise CommandError(f"No se encontró archivo con prefijo {prefijo}")

    def _parse_fecha(self, valor):
        # SNOMED RF2 usa YYYYMMDD
        try:
            return datetime.strptime(valor, "%Y%m%d").date()
        except Exception:
            return None

    def _cargar_conceptos(self, release, archivo):
        batch = []
        contador = 0
        with open(archivo, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                if row.get("active") != "1":
                    continue
                fecha = self._parse_fecha(row["effectiveTime"])
                if not fecha:
                    continue
                batch.append(
                    Concept(
                        release=release,
                        sctid=row["id"],
                        effective_time=fecha,
                        active=True,
                        module_id=row["moduleId"],
                        definition_status_id=row["definitionStatusId"],
                    )
                )
                if len(batch) >= 5000:
                    Concept.objects.bulk_create(batch)
                    contador += len(batch)
                    self.stdout.write(f"  Conceptos cargados: {contador}")
                    batch = []
        if batch:
            Concept.objects.bulk_create(batch)
            contador += len(batch)
        return contador

    def _cargar_descripciones(self, release, archivo):
        batch = []
        contador = 0
        # Mapeo de conceptos para FK rápida
        conceptos_map = {c.sctid: c for c in Concept.objects.filter(release=release)}

        with open(archivo, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                if row.get("active") != "1":
                    continue
                if row.get("languageCode") != "es":
                    continue
                concept_sctid = row["conceptId"]
                concepto = conceptos_map.get(concept_sctid)
                if not concepto:
                    continue
                fecha = self._parse_fecha(row["effectiveTime"])
                if not fecha:
                    continue
                term_normalized = normalizar(row["term"])
                batch.append(
                    Description(
                        release=release,
                        description_id=row["id"],
                        concept=concepto,
                        effective_time=fecha,
                        active=True,
                        module_id=row["moduleId"],
                        language_code=row["languageCode"],
                        type_id=row["typeId"],
                        term=row["term"],
                        term_normalized=term_normalized,
                        case_significance_id=row["caseSignificanceId"],
                    )
                )
                if len(batch) >= 5000:
                    Description.objects.bulk_create(batch)
                    contador += len(batch)
                    self.stdout.write(f"  Descripciones cargadas: {contador}")
                    batch = []
        if batch:
            Description.objects.bulk_create(batch)
            contador += len(batch)
        return contador
