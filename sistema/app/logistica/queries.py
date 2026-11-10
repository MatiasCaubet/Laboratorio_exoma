# Consultas reutilizables del módulo logistica
# No crear queries complejas hasta que los models estén definidos en el equipo de Modelo de dominio
# P-26, P-27, P-24 afectan qué consultas son necesarias

def get_orden_dia_transportista(transportista_id: int, fecha: str):
    """Obtener Orden del día para un transportista en una fecha.
    Pendiente P-26 quién arma la Orden y cuándo queda fija.
    """
    raise NotImplementedError("Pendiente definición de models y P-26")


def get_sample_sets_pendientes_ministerio():
    """Sample sets listos para envío al Ministerio."""
    raise NotImplementedError("Pendiente definición de models")
