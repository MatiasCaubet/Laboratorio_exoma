"""SIMULACIÓN del Bot de mensajería del laboratorio (ESC-18, V09): el Centro avisa que la Muestra está lista.
Origen, formato y duplicados del aviso: P-16. El volumen lo registra un actor pendiente (P-02); acá es opcional.
No ejecutar contra la base PostgreSQL compartida sin aviso del equipo."""
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError

from config.errores import DatosInvalidos, ErrorDeIntegracion, RecursoNoEncontrado, TransicionInvalida
from extracciones.services import recibir_aviso_bot


class Command(BaseCommand):
    help = ("SIMULACIÓN (P-16, P-02): aviso del Bot para un turno; crea la Muestra «Listo para retirar» y pasa el "
            "Estudio a Listo para retirar. --volumen es opcional (menos de 2 ml habilita el remuestreo).")

    def add_arguments(self, parser):
        parser.add_argument("--turno", type=int, required=True, help="Id del turno.")
        parser.add_argument("--volumen", help="Mililitros de la Muestra (opcional, P-02).")

    def handle(self, *args, **opciones):
        volumen = None
        if opciones["volumen"] is not None:
            try:
                volumen = Decimal(opciones["volumen"])
            except InvalidOperation as exc:
                raise CommandError("Volumen inválido.") from exc
        try:
            muestra = recibir_aviso_bot(id_turno=opciones["turno"], volumen_ml=volumen)
        except (TransicionInvalida, RecursoNoEncontrado, DatosInvalidos, ErrorDeIntegracion) as exc:
            raise CommandError(f"Turno {opciones['turno']}: {exc}") from exc
        extra = " · Muestra insuficiente: remuestreo habilitado" if muestra.es_insuficiente else ""
        self.stdout.write(f"Muestra {muestra.pk} lista para retirar (simulado){extra}.")
