"""Seed del laboratorio de genética. **Solo para una base local de desarrollo vacía.**

Uso (ver docs/seed/GUIA_SEED.md):
    poetry run python manage.py migrate
    poetry run python manage.py cargar_seed --base-local

Carga los catálogos (roles, Patologías, Provincias, Especialidades, los seis Centros de extracción con las coordenadas
de `docs/cordenadasCentros.txt`, el catálogo clínico, Genes y variantes de Apigen), el personal con una cuenta por rol y
los 46 casos del documento `docs/seed-laboratorio-genetica.md` (`seed/casos.py`), cada uno en el punto del ciclo que
describe, más los Pacientes de relleno que completan los lotes.

Todo sale de las fuentes reales: antes de la carga lee de Apigen los Genes y las variantes, de Obras sociales las dos
que usa (IOMA, cobertura total, y una de cobertura del 75 %) y confirma los Síntomas en SNOMED; después del commit crea,
con los servicios del core y contra los módulos reales, las Solicitudes de obra social, los cupones, las Órdenes del día
(API de Recorridos), el retiro de FedEx y los avisos, que van a alias de la casilla de prueba del grupo
(`seed/flujos.py`, `seed/externos.py`). Sin API (Ministerio, Facility, bot de mensajería) queda el simulador interno.
Cada carga crea datos nuevos en esos módulos. Las fechas son relativas a hoy (o al próximo día hábil): el plazo de pago
es de 2 días, así que conviene cargar el seed el mismo día en que se lo usa.

Se niega a correr sin DEBUG, sin `--base-local`, fuera de una base local o con Pacientes ya cargados. Termina con error
si algún paso de la segunda fase falló.
"""
from __future__ import annotations

import json
from datetime import timedelta
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Count
from django.utils import timezone

from seed import datos
from seed import externos
from seed.casos import Casos
from seed.constructor import Constructor, fechar, habil_desde
from seed.flujos import Flujos

CATALOGO_CLINICO = Path(__file__).resolve().parents[2] / "catalogo_clinico.json"


def base_es_local() -> bool:
    """La base es SQLite o un servidor en esta máquina; nunca la PostgreSQL compartida del equipo."""
    if connection.vendor == "sqlite":
        return True
    return (connection.settings_dict.get("HOST") or "") in ("", "localhost", "127.0.0.1", "::1")


class Command(BaseCommand):
    help = "Carga el seed del laboratorio: catálogos, personal y los 46 casos de prueba (solo base local vacía)."

    def add_arguments(self, parser):
        parser.add_argument("--base-local", action="store_true",
                            help="Confirma que la base es local de desarrollo y no la compartida.")
        parser.add_argument("--semilla", type=int, default=2026, help="Semilla del azar de los Pacientes de relleno.")
        parser.add_argument("--gerente-id-cupones", type=int, default=datos.GERENTE_ID_CUPONES,
                            help="id_usuario del gerente que el Módulo de cupones tiene registrado para el grupo.")

    def handle(self, *args, **opciones):
        import random
        from estudios.models import Patologia
        from pacientes.models import Paciente

        if not settings.DEBUG or not opciones["base_local"] or not base_es_local() or not self._almacen_es_local():
            raise CommandError("Solo para la base local de desarrollo: requiere DEBUG, --base-local y una base en "
                               "esta máquina (SQLite o PostgreSQL en localhost), también la del almacén si está "
                               "configurada aparte.")
        if Paciente.objects.exists():
            raise CommandError("La base ya tiene Pacientes. El seed se carga sobre una base local vacía: recreala y "
                               "corré migrate (ver docs/seed/GUIA_SEED.md).")

        ahora = timezone.now()
        self._preparar_feriados(ahora)
        dia = habil_desde(timezone.localdate())
        if dia != timezone.localdate():
            self.stdout.write(self.style.WARNING(
                f"Hoy no es día hábil: el seed queda armado para el {dia:%d/%m/%Y} (Órdenes del día y recorridos)."))

        self.gerente_id_cupones = opciones["gerente_id_cupones"]
        call_command("cargar_datos_iniciales", stdout=StringIO())
        # Lecturas de Apigen, Obras sociales y SNOMED, fuera de la transacción (sin catálogo real no se carga).
        externo = externos.catalogo_externo(Patologia.objects.order_by("nombre"),
                                            json.loads(CATALOGO_CLINICO.read_text(encoding="utf-8")))
        r = random.Random(opciones["semilla"])
        with transaction.atomic():
            base = self._catalogos(externo)
            personal = self._personal(base, ahora)
            constructor = Constructor(
                ahora=ahora, dia=dia, rol_paciente=base["roles"]["Paciente"], patologias=base["patologias"],
                genes=base["genes"], genes_hallazgos=base["genes_hallazgos"], variantes=base["variantes"],
                sintomas=base["sintomas"])
            obligatorios = {simbolo for simbolos in externo.genes.values() for simbolo in simbolos}
            adicionales = [s for s in externo.hallazgos if s not in obligatorios][:7]
            casos = Casos(constructor, r, medicos=personal["medicos"], bio=personal["bio"], centros=base["centros"],
                          transportista_de=personal["transportista_de"], adicionales=adicionales)
            resumen = casos.cargar()

        fallos = self._despues(constructor, casos, externo, base, personal)
        self._informar(personal, casos, resumen, dia, fallos)
        if fallos:
            raise CommandError(f"La carga quedó incompleta: {len(fallos)} paso(s) fallaron (ver arriba).")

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
        from usuarios.models import Especialidad, Rol

        provincias = {nombre: Provincia.objects.get_or_create(nombre=nombre)[0] for nombre in datos.PROVINCIAS}
        for nombre in datos.ESPECIALIDADES:
            Especialidad.objects.get_or_create(nombre=nombre)
        centros = {}
        for clave, nombre, ubicacion, provincia, lat, lon in datos.CENTROS:
            centros[clave] = CentroDeExtraccion.objects.create(nombre=nombre, ubicacion=ubicacion,
                                                               id_provincia=provincias[provincia], lat=lat, lon=lon)
        catalogo = json.loads(CATALOGO_CLINICO.read_text(encoding="utf-8"))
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
        return {
            "roles": {rol.nombre: rol for rol in Rol.objects.all()}, "provincias": provincias, "centros": centros,
            "patologias": patologias, "genes": genes, "genes_hallazgos": genes_hallazgos, "variantes": variantes,
            "sintomas": {s.sctid: s for s in Sintoma.objects.all()},
        }

    def _usuario(self, base, rol, login, nombre, apellido, *, dni, matricula=None, pk=None):
        from usuarios.models import Persona, Usuario
        persona = Persona.objects.create(dni=dni, nombre=nombre, apellido=apellido,
                                         correo=datos.correo(login), telefono=f"221 5{dni[-6:]}")
        extra = {} if pk is None else {"pk": pk}
        return Usuario.objects.create(login=login, password=make_password(datos.CONTRASENA_SEED),
                                      id_rol=base["roles"][rol], id_persona=persona, matricula=matricula,
                                      debe_cambiar_contrasena=False, **extra)

    def _gerente_con_id_del_modulo(self, base, dni, id_gerente):
        """P-70: el Módulo de cupones guarda un solo gerente por grupo, por nuestro id_usuario. Se crea el gerente
        con ese id (antes que el resto del personal) y se ajusta la secuencia para que los demás sigan."""
        from django.core.management.color import no_style
        from usuarios.models import Usuario
        from usuarios.roles import GERENTE_MEDICO
        if Usuario.objects.filter(pk=id_gerente).exists():
            raise CommandError(f"El id {id_gerente} ya está en uso: el gerente del seed no coincidiría con el del "
                               "Módulo de cupones. Usá una base vacía.")
        gerente = self._usuario(base, GERENTE_MEDICO, *datos.GERENTE, dni=dni, pk=id_gerente)
        with connection.cursor() as cursor:
            for sql in connection.ops.sequence_reset_sql(no_style(), [Usuario]):
                cursor.execute(sql)
        return gerente

    def _personal(self, base, ahora) -> dict:
        from usuarios.models import Declara, Especialidad, Usuario
        from usuarios.roles import ADMINISTRATIVO, BIOINFORMATICO, DIRECTOR, MEDICO_TRATANTE, TRANSPORTISTA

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
        administrativo = self._usuario(base, ADMINISTRATIVO, *datos.ADMINISTRATIVO, dni=dni())
        bio = self._usuario(base, BIOINFORMATICO, *datos.BIOINFORMATICO, dni=dni())
        director = self._usuario(base, DIRECTOR, *datos.DIRECTOR, dni=dni())
        transportista_de, transportistas = {}, []
        for login, nombre, apellido, provincia in datos.TRANSPORTISTAS:
            usuario = self._usuario(base, TRANSPORTISTA, login, nombre, apellido, dni=dni())
            base["provincias"][provincia].id_usuario = usuario
            base["provincias"][provincia].save(update_fields=["id_usuario"])
            transportista_de[base["provincias"][provincia].pk] = usuario
            transportistas.append(usuario)
        hace_un_anio = ahora - timedelta(days=420)
        for usuario in [*medicos, administrativo, bio, gerente, director, *transportistas]:
            fechar(Usuario, usuario.pk, hace_un_anio)
        return {"medicos": medicos, "administrativo": administrativo, "bio": bio, "gerente": gerente,
                "director": director, "transportistas": transportistas, "transportista_de": transportista_de,
                "provincias": {nombre: base["provincias"][nombre] for _, _, _, nombre in datos.TRANSPORTISTAS}}

    def _despues(self, constructor, casos, externo, base, personal) -> list[str]:
        """Segunda fase, fuera de la transacción: servicios del core y módulos externos reales."""
        from pacientes import familia
        marca = timezone.now().strftime("%Y%m%d%H%M%S")
        flujos = Flujos(constructor, casos, administrativo=personal["administrativo"], gerente=personal["gerente"],
                        medico=personal["medicos"][0], provincias=personal["provincias"], obras=externo.obras_sociales,
                        marca=marca)
        fallos = flujos.ejecutar()
        self.cupones = flujos.cupones
        for aviso in flujos.avisos:
            self.stdout.write(self.style.WARNING(aviso))
        for aviso in externos.conectar(constructor.pendientes, administrativo=personal["administrativo"], marca=marca):
            fallos.append(aviso)
        for id_paciente in casos.familiograma_pendiente:
            try:
                familia.generar_familiograma(id_paciente)
            except Exception as exc:           # noqa: BLE001 - el Familiograma es un módulo externo
                fallos.append(f"Familiograma del Paciente {id_paciente}: {exc}")
        try:
            call_command("actualizar_almacen", stdout=StringIO())
        except Exception as exc:               # el tablero lo carga en el primer uso igual
            self.stdout.write(self.style.WARNING(f"No se pudo actualizar el almacén del tablero: {exc}"))
        return fallos

    def _informar(self, personal, casos, resumen, dia, fallos):
        from estudios.models import Estudio
        self.stdout.write(self.style.SUCCESS(f"Seed cargado para el {dia:%d/%m/%Y}."))
        self.stdout.write("Cuentas (contraseña común en seed/datos.py): medico-01, medico-02, admin-01, gerente-01, "
                          "director-01, bioinf-01, transp-cba, transp-bsas y paciente-NN (NN = número del caso).")
        self.stdout.write("Casos:")
        for clave in sorted(casos.mapa):
            estudio = casos.mapa[clave]
            self.stdout.write(f"  {clave}: EST-{estudio.pk:04d} · {casos.pacientes[clave].id_usuario.login}")
        for clave, valor in resumen.items():
            self.stdout.write(f"  {clave}: {valor}")
        if getattr(self, "cupones", None):
            self.stdout.write("Cupones del 10 % (Módulo de cupones):")
            for rol, codigo in self.cupones.items():
                self.stdout.write(f"  {rol}: {codigo}")
        self.stdout.write("Estudios por estado:")
        for fila in Estudio.objects.values("estado").annotate(n=Count("pk")).order_by("estado"):
            self.stdout.write(f"  {fila['estado']}: {fila['n']}")
        for fallo in fallos:
            self.stdout.write(self.style.ERROR(f"FALLO: {fallo}"))
