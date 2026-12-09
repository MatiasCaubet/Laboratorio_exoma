"""SIMULACIÓN de P-26: carga la Orden del día de un Transportista. Quién la arma y cuándo queda fija sigue
pendiente; este comando no lo resuelve. No ejecutar contra la base PostgreSQL compartida sin aviso."""
from datetime import date

from django.core.management.base import BaseCommand, CommandError

from config.errores import TransicionInvalida
from extracciones import calendario
from extracciones import queries as extracciones_queries
from extracciones.models import CentroDeExtraccion
from integraciones.recorridos.protocolo import Coordenada
from logistica import services
from logistica.models import OrdenDelDia
from usuarios.models import Usuario
from usuarios.roles import TRANSPORTISTA


class Command(BaseCommand):
    help = ("SIMULACIÓN (P-26 abierto): carga la Orden del día de un Transportista con Centros de su provincia, "
            "en el orden indicado, para un día de lunes a viernes que no sea feriado. Los feriados salen del calendario "
            "oficial (D-42); --feriado si|no lo declara a mano, p. ej. sin conexión.")

    def add_arguments(self, parser):
        parser.add_argument("--transportista", required=True, help="Login del Transportista.")
        parser.add_argument("--fecha", required=True, type=date.fromisoformat, help="aaaa-mm-dd")
        parser.add_argument("--centros", required=True, help="Ids de Centros separados por coma, en orden.")
        parser.add_argument("--feriado", choices=["si", "no"],
                            help="Opcional: declara a mano si es feriado en lugar de consultar el calendario oficial "
                                 "(ESC-19, O34, D-42).")
        parser.add_argument("--optimizar", action="store_true",
                            help="CT P-11/P-26: optimiza antes de crear; exige coordenadas de origen y destino.")
        for extremo in ("origen", "destino"):
            parser.add_argument(f"--{extremo}-lat", type=float, help=f"Latitud de {extremo} para --optimizar.")
            parser.add_argument(f"--{extremo}-lon", type=float, help=f"Longitud de {extremo} para --optimizar.")

    def handle(self, *args, **opciones):
        try:
            transportista = Usuario.objects.get(login=opciones["transportista"], id_rol__nombre=TRANSPORTISTA)
        except Usuario.DoesNotExist as exc:
            raise CommandError("Transportista inexistente.") from exc
        fecha = opciones["fecha"]
        if fecha.weekday() >= 5:
            raise CommandError("La Orden del día se emite de lunes a viernes (ESC-19).")
        feriado = (opciones["feriado"] == "si") if opciones["feriado"] else calendario.es_feriado(fecha)
        if feriado:
            raise CommandError("La Orden del día no se emite en feriados (ESC-19).")
        extremos = [opciones[f"{extremo}_{eje}"] for extremo in ("origen", "destino") for eje in ("lat", "lon")]
        if not opciones["optimizar"] and any(valor is not None for valor in extremos):
            raise CommandError("Las coordenadas de origen/destino solo se usan con --optimizar.")
        if opciones["optimizar"] and any(valor is None for valor in extremos):
            raise CommandError("--optimizar exige --origen-lat/--origen-lon y --destino-lat/--destino-lon.")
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
        validos = set(extracciones_queries.centros_para_orden_del_dia(transportista.provincias_cubiertas.first().pk)
                      .filter(pk__in=ids).values_list("pk", flat=True))
        if validos != set(ids):
            raise CommandError("Hay Centros desactivados sin Muestras por recoger (D-48).")
        if OrdenDelDia.objects.filter(id_usuario=transportista, fecha=fecha).exists():
            raise CommandError("Ya existe una Orden del día para esa fecha: queda fija (ESC-19).")
        optimizacion_simulada = None
        if opciones["optimizar"]:
            # CT P-11/P-26: la llamada externa queda fuera de la transacción y antes de persistir la Orden.
            ids, optimizacion_simulada = services.optimizar_paradas_para_orden(
                centros=[centros[pk] for pk in ids],
                origen=Coordenada(opciones["origen_lat"], opciones["origen_lon"]),
                destino=Coordenada(opciones["destino_lat"], opciones["destino_lon"]),
            )
        try:
            orden = services._persistir_orden_del_dia(transportista=transportista, fecha=fecha,
                                                      centros=[centros[pk] for pk in ids],
                                                      optimizacion_simulada=optimizacion_simulada)
        except TransicionInvalida as exc:
            raise CommandError(str(exc)) from exc
        salida = f"Orden del día {orden.pk} cargada (simulación) con {len(ids)} paradas."
        if optimizacion_simulada is not None:
            salida += f" Optimización previa simulada={optimizacion_simulada}."
        self.stdout.write(salida)
