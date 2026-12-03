"""Carga el catálogo clínico inicial para V01 (fase 06, feature 4). La lógica está en `estudios/catalogo_clinico.py`."""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from config.errores import ErrorDeDominio, ErrorDeIntegracion
from estudios.catalogo_clinico import (
    ACCION_CREAR, ACCION_REEMPLAZAR, ACCION_SIN_CAMBIOS, cargar_catalogo_clinico, leer_archivo,
)

_TEXTO_ACCION = {
    False: {ACCION_CREAR: "cargada", ACCION_REEMPLAZAR: "reemplazada", ACCION_SIN_CAMBIOS: "sin cambios"},
    True: {ACCION_CREAR: "se cargaría", ACCION_REEMPLAZAR: "se reemplazaría", ACCION_SIN_CAMBIOS: "sin cambios"},
}


class Command(BaseCommand):
    help = (
        "Carga los Síntomas (SCTID de SNOMED) y su tipo, Cardinal o Secundario, de cada Patología sembrada, desde un "
        "JSON del equipo médico (docs/guias/catalogo_clinico.md). Idempotente. Requiere haber ejecutado "
        "cargar_datos_iniciales. No ejecutar contra la base PostgreSQL compartida sin aviso del equipo."
    )

    def add_arguments(self, parser):
        parser.add_argument("archivo", type=Path, help="JSON con las Patologías y sus Síntomas.")
        parser.add_argument("--sin-confirmar-snomed", action="store_true",
                            help="No confirma los Síntomas nuevos en SNOMED; los registra tal como vienen en el "
                                 "archivo (solo desarrollo sin red; se aparta de P-33).")
        parser.add_argument("--reemplazar", action="store_true",
                            help="Sustituye el catálogo de una Patología que ya tiene uno distinto (p. ej. el que "
                                 "configuró el Gerente médico). Sin esta opción, un catálogo distinto es un conflicto.")
        parser.add_argument("--dry-run", action="store_true",
                            help="Valida el archivo y muestra qué haría, sin consultar a SNOMED ni escribir.")

    def handle(self, *args, **options):
        try:
            resultado = cargar_catalogo_clinico(
                leer_archivo(options["archivo"]),
                confirmar_snomed=not options["sin_confirmar_snomed"],
                reemplazar=options["reemplazar"],
                dry_run=options["dry_run"],
            )
        except ErrorDeDominio as exc:
            raise CommandError(str(exc)) from exc
        except ErrorDeIntegracion as exc:
            raise CommandError(f"{exc.mensaje_publico} No se cargó el catálogo clínico.") from exc

        if resultado.simulacion:
            self.stdout.write(self.style.WARNING("Simulación (--dry-run): no se consultó a SNOMED ni se escribió nada."))
        if not resultado.confirmado_en_snomed:
            self.stdout.write(self.style.WARNING(
                "Síntomas sin confirmar en SNOMED (--sin-confirmar-snomed): solo para desarrollo."))
        for paso in resultado.acciones:
            detalle = f"{paso.sintomas} síntoma{'' if paso.sintomas == 1 else 's'}"
            if paso.sintomas_nuevos:
                detalle += (f", {paso.sintomas_nuevos} nuevo{'' if paso.sintomas_nuevos == 1 else 's'} "
                            "en el catálogo")
            self.stdout.write(f"{paso.nombre}: {_TEXTO_ACCION[resultado.simulacion][paso.accion]} ({detalle}).")
        for texto in resultado.advertencias:
            self.stdout.write(self.style.WARNING(f"Advertencia — {texto}"))
        self.stdout.write(
            "Catálogo clínico procesado. Los Genes obligatorios vienen de Apigen y se registran en el alta del "
            "Paciente (D-30): sin ellos la Patología no queda habilitada para validar_catalogo_clinico."
        )
