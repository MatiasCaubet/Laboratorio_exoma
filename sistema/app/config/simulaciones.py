"""CT (instrucción del usuario del 2026-12-08): los botones de simulación de la demo existen solo con
`settings.SIMULACIONES_DEMO`. Apagados, el endpoint responde 404, como si no existiera."""
from django.conf import settings

from config.errores import RecursoNoEncontrado


def simulaciones_activas() -> bool:
    return bool(getattr(settings, "SIMULACIONES_DEMO", False))


def requiere_simulaciones() -> None:
    if not simulaciones_activas():
        raise RecursoNoEncontrado("Recurso inexistente.")
