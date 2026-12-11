"""Helpers compartidos para los tests de gestión económica (solo tests, no producción)."""

from django.conf import settings


def _plazo_dias():
    """Lee el setting PLAZO_PAGO_DIAS directamente. Falla claro si no está definido."""
    return settings.PLAZO_PAGO_DIAS
