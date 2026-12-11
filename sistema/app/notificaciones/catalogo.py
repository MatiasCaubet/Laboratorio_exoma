"""Catálogo de los avisos documentados (O41; plan-avisos-completos.md). Cada evento tiene su nombre y una función que
arma el asunto y el mensaje. Los textos no llevan identificadores internos. No se inventan avisos: cada uno cita su
fuente. Las credenciales iniciales arman su mensaje en `pacientes/services.py` porque lleva la contraseña inicial,
que no se guarda.
"""
from __future__ import annotations

from django.conf import settings

# Eventos (texto que ve el usuario en «Mis avisos»).
CREDENCIALES = "Credenciales iniciales"                  # V01 p.11, ESC-03 ep. 13
AUTORIZACION_OS = "Autorización de obra social"          # O27 I7, O41 I6, ESC-14 ep. 8
REMUESTREO = "Remuestreo"                                # V19 p.2–3, ESC-43, ESC-50 (D-46)
DATOS_CRUDOS = "Datos crudos recibidos"                  # V15 p.4, ESC-24
INFORME_DISPONIBLE = "Informe disponible"                # V18, ESC-26, ESC-27
PLAZO_VENCIDO = "Plazo de pago vencido"                  # D-43

EVENTOS = (CREDENCIALES, AUTORIZACION_OS, REMUESTREO, DATOS_CRUDOS, INFORME_DISPONIBLE, PLAZO_VENCIDO)

NOTA_TUTOR = ("Este correo también se envió al padre, madre o tutor registrado, porque el paciente es menor de "
              "18 años.")             # mismo texto que la copia de las credenciales (pacientes/services.py)


def codigo(estudio) -> str:
    return f"EST-{estudio.pk:04d}"


def con_nota_tutor(mensaje: str, copias) -> str:
    """D-50: si el aviso va en copia al Tutor del menor, el mensaje lo aclara (como las credenciales)."""
    return f"{mensaje}\n\n{NOTA_TUTOR}" if copias else mensaje


def autorizacion_os(estudio, *, porcentaje, saldo) -> tuple[str, str]:
    """ESC-14 ep. 8: la obra social autorizó el estudio. Próximo paso según D-36/D-38: con saldo, pagarlo; sin
    saldo, reservar el turno."""
    if saldo is None:
        paso = ("Revisá la pantalla del presupuesto: si queda un saldo a tu cargo, pagalo para reservar el turno de "
                "extracción.")
    elif saldo > 0:
        paso = (f"La obra social cubre el {porcentaje:g} % del estudio. Para reservar el turno de extracción tenés "
                f"que pagar el saldo de USD {saldo} (antes de aplicar un cupón, si tenés uno) desde la pantalla del "
                "presupuesto.")
    else:
        paso = "La obra social cubre el estudio. Ya podés reservar el turno de extracción."
    return (f"Tu obra social autorizó el estudio {codigo(estudio)}",
            f"La obra social autorizó el estudio {codigo(estudio)}. {paso} {settings.FRONTEND_URL}")


def remuestreo_insuficiente(estudio) -> tuple[str, str]:
    """ESC-43 / V19: muestra de menos de 2 ml."""
    return ("Remuestreo del estudio",
            f"La muestra del estudio {codigo(estudio)} no alcanzó el volumen requerido. "
            "Se habilitó un nuevo turno de extracción sin costo adicional.")


def remuestreo_inutilizable(estudio) -> tuple[str, str]:
    """ESC-50 / D-46: la Facility informó la muestra como inutilizable."""
    return ("Remuestreo del estudio",
            f"La muestra del estudio {codigo(estudio)} no se pudo usar para el análisis. "
            "Se habilitó un nuevo turno de extracción sin costo adicional.")


def datos_crudos(estudio) -> tuple[str, str]:
    """V15 p.4 / ESC-24: a todos los Bioinformáticos."""
    return ("Datos crudos disponibles para análisis",
            f"Se recibieron los datos crudos del estudio {codigo(estudio)}. Está disponible en la bandeja.")


def informe_disponible(estudio) -> tuple[str, str]:
    """V18 / ESC-26, ESC-27: al Médico y al Paciente."""
    return ("Informe del estudio disponible",
            f"El informe del estudio {codigo(estudio)} está disponible. Puede consultarlo ingresando al sistema.")


def plazo_vencido(estudio, *, vence, opciones) -> tuple[str, str]:
    """D-43: venció el plazo para pagar."""
    return (f"Venció el plazo para pagar el estudio {codigo(estudio)}",
            f"El plazo para pagar el estudio {codigo(estudio)} venció el {vence:%d/%m/%Y} a las {vence:%H:%M}. "
            f"{opciones} {settings.FRONTEND_URL}/paciente/presupuesto")


def copias_tutor(paciente) -> list[str]:
    """D-50 (P-29 provisorio): correo del Tutor si el Paciente es menor; va en copia de todo aviso al Paciente."""
    from pacientes.tutor import correos_en_copia
    return correos_en_copia(paciente)
