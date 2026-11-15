"""Semillas confirmadas; no construye un catálogo clínico habilitado."""
import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from usuarios.models import Rol, Especialidad
from usuarios.roles import ROLES
from estudios.models import Patologia
from extracciones.models import Provincia

PATOLOGIAS = ("Fabry", "Pompe", "Mucopolisacaridosis I", "Gaucher", "ASMD")


class Command(BaseCommand):
    help = "Carga roles/patologías y catálogos JSON opcionales; no ejecutar en la base compartida."

    def add_arguments(self, parser):
        parser.add_argument('--catalogos', type=Path)

    def handle(self, *args, **options):
        catalogos = {}
        if options['catalogos']:
            try:
                catalogos = json.loads(options['catalogos'].read_text(encoding='utf-8'))
            except (OSError, ValueError) as exc:
                raise CommandError("No se pudo leer el archivo JSON de catálogos.") from exc
            if not isinstance(catalogos, dict) or set(catalogos) != {'especialidades', 'provincias'}:
                raise CommandError("Se requieren las listas especialidades y provincias.")
            for clave, valores in catalogos.items():
                if not isinstance(valores, list):
                    raise CommandError(f"{clave} debe ser una lista.")
                nombres = []
                for item in valores:
                    if not isinstance(item, dict) or set(item) != {'nombre'}:
                        raise CommandError("Cada elemento debe contener únicamente nombre.")
                    nombre = item['nombre']
                    if not isinstance(nombre, str) or not nombre.strip() or len(nombre.strip()) > 150:
                        raise CommandError("Nombre vacío o demasiado largo.")
                    nombres.append(nombre.strip())
                if len(set(n.casefold() for n in nombres)) != len(nombres):
                    raise CommandError(f"Nombres duplicados en {clave}.")
                catalogos[clave] = nombres
        with transaction.atomic():
            for modelo, nombres in (
                (Rol, ROLES), (Patologia, PATOLOGIAS),
                (Especialidad, catalogos.get('especialidades', [])),
                (Provincia, catalogos.get('provincias', [])),
            ):
                for nombre in nombres:
                    existentes = modelo.objects.filter(nombre__iexact=nombre)
                    if existentes.count() > 1:
                        raise CommandError("Catálogo existente ambiguo; revisar duplicados antes de cargar.")
                    if not existentes.exists():
                        modelo.objects.create(nombre=nombre)
        if not catalogos:
            self.stdout.write("Especialidades y provincias pendientes: aportar --catalogos.")
        self.stdout.write("Carga completada. Patologías sin cardinal/genes no habilitadas clínicamente.")
