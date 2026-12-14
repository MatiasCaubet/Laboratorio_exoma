"""Seed funcional de la demo. **Solo para una base local de desarrollo vacía.**

Uso (ver docs/demo/GUIA_DEMO.md):
    poetry run python manage.py migrate
    poetry run python manage.py cargar_demo --base-local

Carga los catálogos (roles, Patologías, Provincias, Especialidades, Centros, catálogo clínico de DEMOSTRACIÓN, Genes,
variantes y obras sociales), el personal con cuentas para cada rol, los escenarios del circuito con nombres propios
(`demo.escenarios`) y, salvo `--sin-historia`, 12 meses de historia para el tablero de la Dirección
(`metricas.demo_historia`). Al final genera los PDF de los informes de la historia, el Familiograma del escenario
que lo tiene y actualiza el almacén del tablero.

Desde el 2026-12-14 (instrucción del usuario) no fuerza ningún stub: usa cada integración en su modo configurado.
Antes de la carga lee de Apigen y de Obras sociales los catálogos reales y confirma los Síntomas en SNOMED; después
del commit crea en los módulos reales las solicitudes de obra social y su decisión, el retiro de FedEx a futuro, la
Orden del día (Recorridos, D-51), el Familiograma y los avisos, que van a alias de la casilla de prueba del grupo
(`demo/externos.py`). Lo que no tiene API (Ministerio, Facility, bot de mensajería) sigue con su simulador interno.
Cada carga crea datos nuevos en esos módulos. Los feriados se leen del calendario oficial (D-42) si hay conexión.
Escribe directo y retrocede fechas: se niega a correr sin DEBUG, sin `--base-local`, fuera de una base local o con Pacientes ya cargados.
"""
from __future__ import annotations

import json
import random
from io import StringIO
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from demo import datos
from demo.constructor import Constructor, habil_desde
from demo.escenarios import GUION, Escenarios

CATALOGO_DEMO = Path(settings.BASE_DIR) / "docs" / "catalogo_clinico" / "catalogo_clinico.demo.json"


class Command(BaseCommand):
    help = "Carga la base de la demo: catálogos, personal, escenarios del circuito e historia del tablero (solo local)."

    def add_arguments(self, parser):
        parser.add_argument("--base-local", action="store_true",
                            help="Confirma que la base es local de desarrollo y no la compartida.")
        parser.add_argument("--sin-historia", action="store_true", help="Solo los escenarios, sin los 12 meses.")
        # ~75 Estudios por mes: alcanza para que la mayoría de los cruces del tablero superen la supresión (< 5).
        parser.add_argument("--estudios-historia", type=int, default=900)
        parser.add_argument("--semilla", type=int, default=2026)
        parser.add_argument("--gerente-id-cupones", type=int, default=datos.GERENTE_ID_CUPONES,
                            help="id_usuario del gerente que el Módulo de cupones tiene registrado para el grupo.")

    def handle(self, *args, **opciones):
        from metricas.demo_historia import base_es_local
        from pacientes.models import Paciente

        if not settings.DEBUG or not opciones["base_local"] or not base_es_local() or not self._almacen_es_local():
            raise CommandError("Solo para la base local de desarrollo: requiere DEBUG, --base-local y una base en "
                               "esta máquina (SQLite o PostgreSQL en localhost), también la del almacén si está "
                               "configurada aparte.")
        if Paciente.objects.exists():
            raise CommandError("La base ya tiene Pacientes. La demo se carga sobre una base local vacía: recreala y "
                               "corré migrate (ver docs/demo/GUIA_DEMO.md).")
        from estudios.models import Patologia
        from demo import externos as _externos

        ahora = timezone.now()
        self._preparar_feriados(ahora)
        dia = habil_desde(timezone.localdate())
        if dia != timezone.localdate():
            self.stdout.write(self.style.WARNING(
                f"Hoy no es día hábil: la demo queda armada para el {dia:%d/%m/%Y} (turnos del día y Órdenes del día)."))

        r = random.Random(opciones["semilla"])
        self.gerente_id_cupones = opciones["gerente_id_cupones"]
        call_command("cargar_datos_iniciales", stdout=StringIO())
        # Lecturas de Apigen y Obras sociales, fuera de la transacción (sin catálogo real no se carga la demo).
        externo = _externos.catalogo_externo(Patologia.objects.order_by("nombre"),
                                             json.loads(CATALOGO_DEMO.read_text(encoding="utf-8")))
        with transaction.atomic():
            base = self._catalogos(externo)
            personal = self._personal(base, ahora)
            # La historia va primero: los escenarios arman la logística en curso (lote abierto, Muestras en camino)
            # y reciben las Muestras de la historia que no completaron un lote.
            resto, ventanas = ([], []) if opciones["sin_historia"] else self._historia(
                r, ahora, dia, base, personal, opciones["estudios_historia"])
            constructor = Constructor(
                ahora=ahora, dia=dia, rol_paciente=base["roles"]["Paciente"], patologias=base["patologias"],
                genes=base["genes"], genes_hallazgos=base["genes_hallazgos"], variantes=base["variantes"],
                obras_sociales=base["obras_sociales"], sintomas=base["sintomas"])
            escenarios = Escenarios(constructor, r, medicos=personal["medicos"], bios=personal["bios"],
                                    centros=base["centros"], transportista_de=personal["transportista_de"],
                                    resto=resto, ventanas=ventanas)
            resumen = escenarios.cargar()
        self._despues(escenarios, personal)
        self._informar(personal, resumen, dia)

    # ------------------------------------------------------------------ pasos
    @staticmethod
    def _almacen_es_local() -> bool:
        """`actualizar_almacen` escribe en la base del almacén, que puede ser otra (ALMACEN_DATABASE_URL)."""
        from django.db import connections
        if "almacen" not in settings.DATABASES:
            return True
        conexion = connections["almacen"]
        return conexion.vendor == "sqlite" or (conexion.settings_dict.get("HOST") or "") in (
            "", "localhost", "127.0.0.1", "::1")

    def _preparar_feriados(self, ahora):
        from extracciones import calendario
        try:
            desde, hasta = ahora.date() - timedelta(days=380), ahora.date() + timedelta(days=60)
            calendario.preparar(*(desde.replace(year=anio, month=1, day=1) for anio in range(desde.year, hasta.year + 1)),
                                todos_los_anios=True)
        except Exception:                      # sin conexión: los turnos se arman igual, de lunes a viernes
            self.stdout.write(self.style.WARNING("No se pudo leer el calendario oficial de feriados; se usan solo "
                                                 "los fines de semana."))

    def _catalogos(self, externo) -> dict:
        from estudios.catalogo_clinico import cargar_catalogo_clinico
        from estudios.models import Gen, Patologia, SeAsocia, Sintoma, Variante
        from extracciones.models import CentroDeExtraccion, Provincia
        from gestion_economica.models import ObraSocial
        from usuarios.models import Especialidad, Rol

        provincias = {nombre: Provincia.objects.get_or_create(nombre=nombre)[0] for nombre in datos.PROVINCIAS}
        for nombre in datos.ESPECIALIDADES:
            Especialidad.objects.get_or_create(nombre=nombre)
        centros = {}
        for nombre, ubicacion, provincia, lat, lon in datos.CENTROS:
            centros[nombre] = CentroDeExtraccion.objects.create(nombre=nombre, ubicacion=ubicacion,
                                                                id_provincia=provincias[provincia], lat=lat, lon=lon)
        catalogo = json.loads(CATALOGO_DEMO.read_text(encoding="utf-8"))
        # Los Síntomas ya se confirmaron en SNOMED antes de la transacción (P-33): se guarda lo que informó SNOMED.
        cargar_catalogo_clinico({"patologias": catalogo["patologias"]}, confirmar_snomed=False)
        for sctid, (termino, publicacion) in externo.sintomas.items():
            Sintoma.objects.filter(sctid=sctid).update(termino_preferido=termino, publicacion=publicacion)
        patologias = {p.nombre: p for p in Patologia.objects.all()}
        genes, variantes = {}, {}
        for patologia, simbolos in externo.genes.items():          # Genes de Apigen (D-30)
            genes[patologia] = [Gen.objects.get_or_create(nombre=s)[0] for s in simbolos]
            for gen in genes[patologia]:
                SeAsocia.objects.get_or_create(id_patologia=patologias[patologia], id_gen=gen)
        # Conjunto completo de Hallazgos secundarios de Apigen (D-13).
        genes_hallazgos = [Gen.objects.get_or_create(nombre=s)[0] for s in externo.hallazgos]
        for simbolo, lista in externo.variantes.items():              # variantes reales de Apigen
            gen = Gen.objects.get(nombre=simbolo)
            variantes[simbolo] = [(Variante.objects.get_or_create(nombre=nombre, id_gen=gen)[0], clasificacion)
                                  for nombre, clasificacion in lista]
        # Obras sociales del catálogo real, ya leído antes de la transacción (mismo guardado que el core).
        obras = [(ObraSocial.objects.update_or_create(id_externo=id_externo, defaults={
                     "nombre": nombre, "porcentaje_cobertura": porcentaje})[0], porcentaje)
                 for id_externo, nombre, porcentaje in externo.obras_sociales]
        return {
            "roles": {r.nombre: r for r in Rol.objects.all()}, "provincias": provincias, "centros": centros,
            "patologias": patologias, "genes": genes, "genes_hallazgos": genes_hallazgos, "variantes": variantes,
            "obras_sociales": obras, "sintomas": {s.sctid: s for s in Sintoma.objects.all()},
        }

    def _usuario(self, base, rol, login, nombre, apellido, *, dni, matricula=None, pk=None):
        from usuarios.models import Persona, Usuario
        persona = Persona.objects.create(dni=dni, nombre=nombre, apellido=apellido,
                                         correo=datos.correo(login), telefono=f"221 5{dni[-6:]}")
        extra = {} if pk is None else {"pk": pk}
        return Usuario.objects.create(login=login, password=make_password(datos.CONTRASENA_DEMO),
                                      id_rol=base["roles"][rol], id_persona=persona, matricula=matricula,
                                      debe_cambiar_contrasena=False, **extra)

    def _gerente_con_id_del_modulo(self, base, dni, id_gerente):
        """P-70: el Módulo de cupones guarda un solo gerente por grupo, por nuestro id_usuario. Se crea el gerente
        de la demo con ese id (antes que el resto del personal) y se ajusta la secuencia para que los demás sigan."""
        from django.core.management.color import no_style
        from django.db import connection
        from usuarios.models import Usuario
        from usuarios.roles import GERENTE_MEDICO
        if Usuario.objects.filter(pk=id_gerente).exists():
            raise CommandError(f"El id {id_gerente} ya está en uso: el gerente de la demo no coincidiría con el del "
                               "Módulo de cupones. Usá una base vacía.")
        gerente = self._usuario(base, GERENTE_MEDICO, *datos.GERENTE, dni=dni, pk=id_gerente)
        with connection.cursor() as cursor:
            for sql in connection.ops.sequence_reset_sql(no_style(), [Usuario]):
                cursor.execute(sql)
        return gerente

    def _personal(self, base, ahora) -> dict:
        from metricas.demo_historia import fechar
        from usuarios.models import Declara, Especialidad, Usuario
        from usuarios.roles import (
            ADMINISTRATIVO, BIOINFORMATICO, DIRECTOR, GERENTE_MEDICO, MEDICO_TRATANTE, TRANSPORTISTA,
        )

        n = iter(range(100, 200))
        dni = lambda: f"{datos.MARCA_DNI}{next(n):04d}"           # noqa: E731
        gerente = self._gerente_con_id_del_modulo(base, dni(), self.gerente_id_cupones)
        medicos = []
        for login, nombre, apellido, extra in datos.MEDICOS:
            medico = self._usuario(base, MEDICO_TRATANTE, login, nombre, apellido, dni=dni(),
                                   matricula=extra["matricula"])
            for especialidad in extra["especialidades"]:
                Declara.objects.create(id_usuario=medico, id_especialidad=Especialidad.objects.get(nombre=especialidad))
            medicos.append(medico)
        administrativos = [self._usuario(base, ADMINISTRATIVO, *p, dni=dni()) for p in datos.ADMINISTRATIVOS]
        bios = [self._usuario(base, BIOINFORMATICO, *p, dni=dni()) for p in datos.BIOINFORMATICOS]
        director = self._usuario(base, DIRECTOR, *datos.DIRECTOR, dni=dni())
        transportista_de = {}
        transportistas = []
        for login, nombre, apellido, provincia in datos.TRANSPORTISTAS:
            usuario = self._usuario(base, TRANSPORTISTA, login, nombre, apellido, dni=dni())
            base["provincias"][provincia].id_usuario = usuario
            base["provincias"][provincia].save(update_fields=["id_usuario"])
            transportista_de[base["provincias"][provincia].pk] = usuario
            transportistas.append(usuario)
        hace_un_anio = ahora - timedelta(days=420)
        for usuario in [*medicos, *administrativos, *bios, gerente, director, *transportistas]:
            fechar(Usuario, usuario.pk, hace_un_anio)
        return {"medicos": medicos, "administrativos": administrativos, "bios": bios, "gerente": gerente,
                "director": director, "transportistas": transportistas, "transportista_de": transportista_de}

    def _historia(self, r, ahora, dia, base, personal, cantidad):
        from metricas.demo_historia import GeneradorHistoria
        variantes = [v for lista in base["variantes"].values() for v, _ in lista[:4]]
        generador = GeneradorHistoria(
            r, ahora, rol_paciente=base["roles"]["Paciente"], medicos=personal["medicos"], pesos_medicos=[5, 4, 3],
            bios=personal["bios"], centros=list(base["centros"].values()),
            transportista_de=personal["transportista_de"], patologias=base["patologias"],
            sintomas=list(base["sintomas"].values()), variantes=variantes, gerente=personal["gerente"],
            marca_dni=datos.MARCA_DNI_HISTORIA, cantidad=cantidad, email_dominio=datos.DOMINIO,
            clasificaciones=datos.CLASIFICACIONES, genes_por_patologia=base["genes"],
            genes_hallazgos=base["genes_hallazgos"], obras_sociales=base["obras_sociales"], dejar_pendientes=False,
            dia_demo=dia, nombres_reservados=GUION,
        )
        generador.generar()
        return generador.resto, generador.ventanas

    def _despues(self, escenarios, personal):
        from metricas.demo_historia import generar_pdfs_demo
        from pacientes import familia
        from demo import externos as _externos
        generar_pdfs_demo()
        marca = timezone.now().strftime("%Y%m%d%H%M%S")
        for aviso in _externos.conectar(escenarios.c.pendientes, administrativo=personal["administrativos"][0],
                                        marca=marca):
            self.stdout.write(self.style.WARNING(aviso))
        for aviso in escenarios.ordenes_del_dia():
            self.stdout.write(self.style.WARNING(aviso))
        for id_paciente in escenarios.familiograma_pendiente:
            familia.generar_familiograma(id_paciente)
        try:
            call_command("actualizar_almacen", stdout=StringIO())
        except Exception as exc:               # el tablero lo carga en el primer uso igual
            self.stdout.write(self.style.WARNING(f"No se pudo actualizar el almacén del tablero: {exc}"))

    def _informar(self, personal, resumen, dia):
        from estudios.models import Estudio
        self.stdout.write(self.style.SUCCESS(f"Demo cargada para el {dia:%d/%m/%Y}."))
        self.stdout.write("Cuentas (contraseña común de la demo en demo/datos.py):")
        for rol, usuarios in (("Médicos", personal["medicos"]), ("Administrativos", personal["administrativos"]),
                              ("Bioinformáticos", personal["bios"]), ("Gerente médico", [personal["gerente"]]),
                              ("Director/a", [personal["director"]]), ("Transportistas", personal["transportistas"])):
            self.stdout.write(f"  {rol}: {', '.join(u.login for u in usuarios)}")
        self.stdout.write("Pacientes de los escenarios: usuario paciente<n> (cada escenario indica el suyo).")
        self.stdout.write("Escenarios:")
        for clave, valor in resumen.items():
            self.stdout.write(f"  {clave}: {valor}")
        self.stdout.write("Estudios por estado:")
        for fila in Estudio.objects.values("estado").annotate(n=Count("pk")).order_by("estado"):
            self.stdout.write(f"  {fila['estado']}: {fila['n']}")
