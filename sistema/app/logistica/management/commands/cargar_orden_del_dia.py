"""SIMULACIÓN de P-26: carga la Orden del día de un Transportista. Quién la arma y cuándo queda fija sigue
pendiente; este comando no lo resuelve. No ejecutar contra la base PostgreSQL compartida sin aviso."""
from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from extracciones.models import CentroDeExtraccion
from logistica.models import OrdenDelDia, Recorre
from usuarios.models import Usuario
from usuarios.roles import TRANSPORTISTA


class Command(BaseCommand):
    help = ("SIMULACIÓN (P-26 abierto): carga la Orden del día de un Transportista con Centros de su provincia, "
            "en el orden indicado, para un día de lunes a viernes. Exige declarar --feriado si|no: no hay fuente de feriados.")

    def add_arguments(self, parser):
        parser.add_argument("--transportista", required=True, help="Login del Transportista.")
        parser.add_argument("--fecha", required=True, type=date.fromisoformat, help="aaaa-mm-dd")
        parser.add_argument("--centros", required=True, help="Ids de Centros separados por coma, en orden.")
        parser.add_argument("--feriado", required=True, choices=["si", "no"],
                            help="Declaración explícita: no hay fuente de feriados configurada (ESC-19, O34).")

    @transaction.atomic
    def handle(self, *args, **opciones):
        try:
            transportista = Usuario.objects.get(login=opciones["transportista"], id_rol__nombre=TRANSPORTISTA)
        except Usuario.DoesNotExist as exc:
            raise CommandError("Transportista inexistente.") from exc
        fecha = opciones["fecha"]
        if fecha.weekday() >= 5:
            raise CommandError("La Orden del día se emite de lunes a viernes (ESC-19).")
        if opciones["feriado"] == "si":
            raise CommandError("La Orden del día no se emite en feriados (ESC-19).")
        try:
            ids = [int(x) for x in opciones["centros"].split(",") if x.strip()]
        except ValueError as exc:
            raise CommandError("Ids de Centros inválidos.") from exc
        if not ids or len(set(ids)) != len(ids):
            raise CommandError("Indicá Centros distintos.")
        centros = {c.pk: c for c in CentroDeExtraccion.objects.filter(
            pk__in=ids, id_provincia__id_usuario=transportista)}
        if len(centros) != len(ids):
            raise CommandError("Todos los Centros deben ser de la provincia del Transportista (S07).")
        if OrdenDelDia.objects.filter(id_usuario=transportista, fecha=fecha).exists():
            raise CommandError("Ya existe una Orden del día para esa fecha: queda fija (ESC-19).")
        orden = OrdenDelDia.objects.create(id_usuario=transportista, fecha=fecha)
        Recorre.objects.bulk_create([Recorre(id_orden_del_dia=orden, id_centro_de_extraccion=centros[i], posicion=p)
                                     for p, i in enumerate(ids, start=1)])
        self.stdout.write(f"Orden del día {orden.pk} cargada (simulación) con {len(ids)} paradas.")
