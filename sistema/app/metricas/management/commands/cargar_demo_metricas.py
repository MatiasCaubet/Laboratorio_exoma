"""Datos de demostración del tablero de la Dirección (D-41). **Solo para la base local de desarrollo.**

Uso: poetry run python manage.py cargar_demo_metricas --base-local

Crea su propio personal (médicos y un bioinformático sin contraseña utilizable) y un historial de 12 meses con el
generador compartido `metricas.demo_historia` (el mismo que usa el seed funcional `cargar_demo`). Escribe directo y
retrocede las fechas de auditoría con `update()`, algo que el código de producción no debe hacer. Por eso se niega a
correr sin DEBUG, sin `--base-local` o si ya cargó la demo (personas con DNI 9901xxxx), y comprueba que la base sea
SQLite o un PostgreSQL en esta máquina. Los Pagos no tienen RegistroFinanciero (O26). Los Informes llevan su PDF,
generado con el mismo armado que el informe emitido; para una demo cargada antes, `--solo-pdfs` genera los que
faltan. No ejecutar contra la base PostgreSQL compartida."""
from __future__ import annotations

import random
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from estudios.models import Gen, Patologia, Sintoma, Variante
from extracciones import calendario
from extracciones.models import CentroDeExtraccion
from metricas.demo_historia import GeneradorHistoria, base_es_local, fechar, generar_pdfs_demo
from usuarios.models import Declara, Especialidad, Persona, Rol, Usuario
from usuarios.roles import BIOINFORMATICO, GERENTE_MEDICO, MEDICO_TRATANTE, PACIENTE, TRANSPORTISTA

MARCA_DNI = "9901"
CANTIDAD = 180
MEDICOS = (("Laura", "Benítez"), ("Martín", "Quiroga"), ("Sofía", "Ledesma"), ("Diego", "Arrieta"),
           ("Valeria", "Sosa"), ("Pablo", "Méndez"))


class Command(BaseCommand):
    help = "Carga 12 meses de datos de demostración para el tablero de la Dirección (solo base local)."

    def add_arguments(self, parser):
        parser.add_argument("--base-local", action="store_true",
                            help="Confirma que la base es local de desarrollo y no la compartida.")
        parser.add_argument("--semilla", type=int, default=2026)
        parser.add_argument("--solo-pdfs", action="store_true",
                            help="No carga datos: genera los PDF que faltan de los informes de la demo ya cargada.")

    def handle(self, *args, **opciones):
        if not settings.DEBUG or not opciones["base_local"] or not base_es_local():
            raise CommandError("Solo para la base local de desarrollo: requiere DEBUG, --base-local y una base en "
                               "esta máquina (SQLite o PostgreSQL en localhost).")
        if opciones["solo_pdfs"]:
            self.stdout.write(self.style.SUCCESS(f"PDF de informes generados: {generar_pdfs_demo()}."))
            return
        if Persona.objects.filter(dni__startswith=MARCA_DNI).exists():
            raise CommandError("La demo ya está cargada en esta base.")
        r = random.Random(opciones["semilla"])
        ahora = timezone.now()
        # Feriados oficiales antes de la transacción; adentro `habil` usa la copia local (D-42).
        desde, hasta = ahora.date() - timedelta(days=370), ahora.date() + timedelta(days=30)
        calendario.preparar(*(desde.replace(year=anio, month=1, day=1) for anio in range(desde.year, hasta.year + 1)),
                            todos_los_anios=True)
        with transaction.atomic():
            GeneradorHistoria(r, ahora, cantidad=CANTIDAD, marca_dni=MARCA_DNI, **self._preparar(r, ahora)).generar()
        pdfs = generar_pdfs_demo()
        self.stdout.write(self.style.SUCCESS(f"Demo cargada: {CANTIDAD} estudios en 12 meses y {pdfs} informes en PDF."))

    # ------------------------------------------------------------------ catálogo y personal
    @staticmethod
    def _persona(dni, nombre, apellido):
        return Persona.objects.create(dni=dni, nombre=nombre, apellido=apellido, correo=f"{dni}@demo.local")

    def _preparar(self, r, ahora) -> dict:
        rol = {n: Rol.objects.get(nombre=n) for n in (MEDICO_TRATANTE, PACIENTE, BIOINFORMATICO, TRANSPORTISTA,
                                                     GERENTE_MEDICO)}
        especialidades = list(Especialidad.objects.all()) or [Especialidad.objects.create(nombre="Genética clínica")]
        medicos = []
        for i, (nombre, apellido) in enumerate(MEDICOS):
            alta = ahora - timedelta(days=r.randint(200, 400))
            usuario = Usuario.objects.create(login=f"demo_medico_{i}", password=make_password(None),
                                             id_rol=rol[MEDICO_TRATANTE], matricula=f"MP {41000 + i}",
                                             id_persona=self._persona(f"{MARCA_DNI}9{i:03d}", nombre, apellido))
            fechar(Usuario, usuario.pk, alta)
            Declara.objects.create(id_usuario=usuario, id_especialidad=especialidades[i % len(especialidades)])
            medicos.append(usuario)
        bios = list(Usuario.objects.filter(id_rol=rol[BIOINFORMATICO]))
        bios.append(Usuario.objects.create(login="demo_bio_0", password=make_password(None), id_rol=rol[BIOINFORMATICO],
                                           id_persona=self._persona(f"{MARCA_DNI}8000", "Ignacio", "Paredes")))
        transportistas = list(Usuario.objects.filter(id_rol=rol[TRANSPORTISTA]).order_by("pk"))
        centros = list(CentroDeExtraccion.objects.select_related("id_provincia").order_by("pk"))
        if not centros or not transportistas:
            raise CommandError("Faltan centros de extracción o transportistas en la base local.")
        provincias = sorted({c.id_provincia_id for c in centros if c.id_provincia_id})
        patologias = {p.nombre: p for p in Patologia.objects.all()}
        if not patologias:
            raise CommandError("Faltan las patologías: correr cargar_datos_iniciales.")
        genes = list(Gen.objects.all()) or [Gen.objects.create(nombre=f"GEN-DEMO-{i}") for i in range(3)]
        return {
            "rol_paciente": rol[PACIENTE], "medicos": medicos, "pesos_medicos": [6, 5, 4, 3, 2, 1], "bios": bios,
            "centros": centros,
            "transportista_de": {p: transportistas[i % len(transportistas)] for i, p in enumerate(provincias)},
            "patologias": patologias, "sintomas": list(Sintoma.objects.all()),
            "variantes": [Variante.objects.create(nombre=f"demo-var-{i}", id_gen=genes[i % len(genes)])
                          for i in range(12)],
            "gerente": Usuario.objects.filter(id_rol=rol[GERENTE_MEDICO]).first(),
        }
