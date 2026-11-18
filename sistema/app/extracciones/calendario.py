"""Calendario de feriados (fase 09, CT): lee `settings.FERIADOS` (variable DJANGO_FERIADOS).
No es una fuente oficial; la fuente de feriados sigue pendiente (O30, ESC-15)."""
from datetime import date, time

from django.conf import settings
from django.utils import timezone

from config.errores import ErrorDeDominio


def es_feriado(fecha: date) -> bool:
    return fecha.isoformat() in set(settings.FERIADOS)


def validar_bloque_turno(fecha_hora, *, es_feriado):
    """Calendario inyectado por el servicio futuro; no asumir ausencia de feriados.
    18:00 queda bloqueado hasta definir el último bloque (modelo_datos §3).
    """
    if timezone.is_naive(fecha_hora):
        raise ErrorDeDominio("Se requiere fecha con zona horaria.")
    local = timezone.localtime(fecha_hora)
    if local.weekday() >= 5 or local.minute % 15 or local.second or local.microsecond:
        raise ErrorDeDominio("Turno fuera de día hábil o bloque de 15 minutos.")
    if local.time() == time(18):
        raise ErrorDeDominio("Último bloque horario pendiente de definición.")
    if not time(9) <= local.time() < time(18):
        raise ErrorDeDominio("Turno fuera de la franja de 9 a 18.")
    if es_feriado is None:
        raise ErrorDeDominio("Fuente de feriados pendiente de configuración.")
    resultado = es_feriado(local.date())
    if resultado is not False:
        raise ErrorDeDominio("Fecha feriada o calendario no verificable.")
