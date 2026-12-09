"""Reenvío de las credenciales iniciales del Paciente (fase 06, feature 9, reenvío).

Plan: plans/features/pacientes/plan-reenvio-credenciales.md. Criterio técnico provisorio del proyecto (2026-12-07),
no del PO. Quién: el Médico tratante que dio de alta al Paciente (`Paciente.id_medico_alta`). Cuándo: solo mientras el
Paciente no cambió su contraseña inicial (`Usuario.debe_cambiar_contrasena`). Qué: una contraseña nueva que reemplaza
la anterior, que deja de servir de inmediato, y un correo nuevo con una clave de idempotencia nueva.

Feature 10 (plans/features/pacientes/plan-tutor.md): si el Paciente sigue siendo menor en la fecha del reenvío, el
correo del Tutor recibe la misma copia (`tutor.correos_en_copia`).
"""
from __future__ import annotations

import logging
import secrets

from django.db import transaction

from config.errores import ConflictoDeDominio, RecursoNoEncontrado
from usuarios.models import Usuario
from usuarios.roles import MEDICO_TRATANTE
from usuarios.services import requiere_rol

from . import services, tutor
from .models import Paciente

logger = logging.getLogger("pacientes")

MENSAJE_YA_CAMBIADA = "El Paciente ya cambió su contraseña inicial; no se pueden reenviar las credenciales."
MENSAJE_NO_ENCONTRADO = "Paciente no encontrado."


def _clave_reenvio(usuario_pk: int) -> str:
    """Clave nueva en cada reenvío: GenLab §13.5 exige el mismo contenido para la misma clave, y aquí la contraseña
    cambia. Un reintento del mismo pedido genera otra contraseña, por eso cada llamada tiene su propia clave."""
    return f"credenciales-paciente-{usuario_pk}-reenvio-{secrets.token_hex(8)}"


def reenviar_credenciales_iniciales(*, actor, paciente_id: int) -> bool:
    """Genera una contraseña nueva y la envía al correo del Paciente. Devuelve si el módulo de avisos aceptó el envío.

    Si el envío falla, la contraseña nueva ya rige (el Médico puede reintentar). La contraseña solo viaja en el correo:
    no se guarda en claro, no se registra en el log y no aparece en la respuesta.
    """
    requiere_rol(actor, MEDICO_TRATANTE)
    paciente = Paciente.objects.filter(pk=paciente_id, id_medico_alta=actor).first()
    if paciente is None:
        raise RecursoNoEncontrado(MENSAJE_NO_ENCONTRADO)
    with transaction.atomic():
        # select_for_update: si el Paciente cambia su contraseña en paralelo, una de las dos operaciones espera.
        cuenta = Usuario.objects.select_for_update().get(pk=paciente.id_usuario_id)
        if not cuenta.debe_cambiar_contrasena:
            raise ConflictoDeDominio(MENSAJE_YA_CAMBIADA)
        password = secrets.token_urlsafe(12)
        cuenta.set_password(password)
        cuenta.save(update_fields=["password", "fecha_actualizacion"])
    # Fuera de la transacción: la llamada HTTP al módulo de avisos no sostiene la transacción abierta.
    return _enviar(cuenta, password, correos_en_copia=tutor.correos_en_copia(paciente))


def _enviar(cuenta: Usuario, password: str, correos_en_copia=()) -> bool:
    from notificaciones.services import EVENTO_CREDENCIALES, avisar
    try:
        enviado = avisar(
            evento=EVENTO_CREDENCIALES,
            usuarios=[cuenta],
            asunto=services.ASUNTO_CREDENCIALES,
            mensaje=services._mensaje_credenciales(cuenta, password, con_tutor=bool(correos_en_copia)),
            clave=_clave_reenvio(cuenta.pk),
            estudio=None,
            correos_adicionales=correos_en_copia,
            guardar_contenido=False,            # lleva la contraseña: no se guarda ni se reintenta
        )
    except Exception as exc:  # noqa: BLE001 — la contraseña nueva ya rige; el error no debe llegar al cliente.
        logger.error("Falló el reenvío de las credenciales de la cuenta %s (error=%s).",
                     cuenta.pk, exc.__class__.__name__)
        return False
    if not enviado:
        logger.warning("El reenvío de credenciales de la cuenta %s no fue aceptado por el módulo de avisos.", cuenta.pk)
    return enviado
