"""D-45 (P-27 provisorio): carga Centros de extracción desde un archivo JSON, para preparar un entorno o la demo.
El Administrativo también los da de alta y los edita desde la aplicación.

Formato: {"centros": [{"nombre": "...", "ubicacion": "...", "provincia": "<nombre de una Provincia cargada>",
"lat": -34.9, "lon": -57.9}]}. lat/lon son opcionales (las dos o ninguna) y nunca se geocodifican.
Todo o nada: si una entrada es inválida no se carga ninguna. Un Centro que ya existe (mismo nombre en la misma
Provincia) no se modifica. El repositorio solo trae la plantilla con marcadores, sin datos reales.
No ejecutar contra la base PostgreSQL compartida sin aviso del equipo."""
import json

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from extracciones.models import CentroDeExtraccion, Provincia


class Command(BaseCommand):
    help = "Carga Centros de extracción desde un archivo JSON (D-45). Idempotente; no modifica los existentes."

    def add_arguments(self, parser):
        parser.add_argument("archivo", help="Ruta del archivo JSON.")

    def handle(self, *args, **opciones):
        try:
            with open(opciones["archivo"], encoding="utf-8") as archivo:
                datos = json.load(archivo)
        except (OSError, json.JSONDecodeError) as exc:
            raise CommandError(f"No se pudo leer el archivo: {exc}") from exc
        entradas = datos.get("centros") if isinstance(datos, dict) else None
        if not isinstance(entradas, list) or not entradas:
            raise CommandError('El archivo necesita una lista no vacía en "centros".')
        provincias = {p.nombre.strip().lower(): p for p in Provincia.objects.all()}
        nuevos, vistos = [], set()
        for numero, entrada in enumerate(entradas, start=1):
            nuevos.append(self._validar(numero, entrada, provincias, vistos))
        creados = existentes = 0
        with transaction.atomic():
            for centro in nuevos:
                if CentroDeExtraccion.objects.filter(nombre__iexact=centro["nombre"],
                                                     id_provincia=centro["id_provincia"]).exists():
                    existentes += 1
                    continue
                CentroDeExtraccion.objects.create(**centro)
                creados += 1
        self.stdout.write(f"Centros creados: {creados}. Ya existentes (sin cambios): {existentes}.")

    @staticmethod
    def _validar(numero, entrada, provincias, vistos):
        if not isinstance(entrada, dict):
            raise CommandError(f"Centro {numero}: formato inválido.")
        nombre = str(entrada.get("nombre") or "").strip()
        ubicacion = str(entrada.get("ubicacion") or "").strip()
        nombre_provincia = str(entrada.get("provincia") or "").strip()
        textos = (nombre, ubicacion, nombre_provincia)
        if not all(textos):
            raise CommandError(f"Centro {numero}: faltan nombre, ubicación o provincia.")
        if any(t.startswith("<") and t.endswith(">") for t in textos):
            raise CommandError(f"Centro {numero}: la plantilla todavía tiene marcadores sin completar.")
        if len(nombre) > 150 or len(ubicacion) > 255:
            raise CommandError(f"Centro {numero}: nombre o ubicación demasiado largos.")
        provincia = provincias.get(nombre_provincia.lower())
        if provincia is None:
            raise CommandError(f"Centro {numero}: la provincia «{nombre_provincia}» no está cargada.")
        lat, lon = entrada.get("lat"), entrada.get("lon")
        if (lat is None) != (lon is None):
            raise CommandError(f"Centro {numero}: el punto del mapa necesita latitud y longitud.")
        if lat is not None:
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (lat, lon)):
                raise CommandError(f"Centro {numero}: latitud y longitud deben ser números.")
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise CommandError(f"Centro {numero}: el punto del mapa está fuera de rango.")
        clave = (nombre.lower(), provincia.pk)
        if clave in vistos:
            raise CommandError(f"Centro {numero}: repetido en el archivo.")
        vistos.add(clave)
        return {"nombre": nombre, "ubicacion": ubicacion, "id_provincia": provincia,
                "lat": None if lat is None else float(lat), "lon": None if lon is None else float(lon)}
