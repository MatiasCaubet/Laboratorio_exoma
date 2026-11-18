"""Reglas derivadas del Estudio sin persistencia propia."""
from calendar import monthrange
from datetime import date


def es_pompe_urgente(estudio, *, fecha_referencia: date) -> bool:
    """E19 / D-08: paciente menor de 4 meses y Pompe entre las patologías investigadas.

    El llamador elige explícitamente la fecha de evaluación: el momento sigue pendiente (zona 10).
    """
    if type(fecha_referencia) is not date:
        raise ValueError("Se requiere una fecha de referencia explícita.")
    nacimiento = estudio.id_paciente.fecha_nacimiento
    if fecha_referencia < nacimiento:
        raise ValueError("Fecha anterior al nacimiento.")
    meses = nacimiento.year * 12 + nacimiento.month - 1 + 4
    anio, mes = divmod(meses, 12)
    limite = date(anio, mes + 1, min(nacimiento.day, monthrange(anio, mes + 1)[1]))
    if fecha_referencia >= limite:
        return False
    nombres = [i.id_patologia.nombre for i in estudio.investiga_set.all()]
    return "Pompe" in nombres
