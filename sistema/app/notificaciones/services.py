"""Avisos por correo compartidos entre módulos (O41). Canales distintos del correo: P-30; eventos: P-12.

Se invoca después del commit (`transaction.on_commit`). Si el envío falla solo queda en el log: el modelo
`Aviso` no tiene estado (fase 11). Extraído de `resultados/services.py` en la fase 09.
"""
from __future__ import annotations

import logging

from django.utils import timezone

from config.errores import ErrorDeDominio, ErrorDeIntegracion, PermisoDenegado, RecursoNoEncontrado
from integraciones import obtener_cliente

from usuarios.roles import ADMINISTRATIVO, PACIENTE
from usuarios.services import requiere_rol

from . import queries
from .models import Aviso

logger = logging.getLogger("notificaciones")
CANAL_CORREO = "correo"


def avisar(*, evento, usuarios, asunto, mensaje, clave, estudio):
    destinatarios = [u for u in usuarios if u.email]
    if not destinatarios:
        logger.warning("Aviso %s sin destinatarios con correo (estudio %s).", evento, estudio.pk)
        return
    try:
        obtener_cliente("avisos").enviar_aviso(
            asunto=asunto, mensaje=mensaje, destinatarios=[u.email for u in destinatarios],
            clave_idempotencia=clave, referencia=f"EST-{estudio.pk}",
        )
    except (ErrorDeIntegracion, ErrorDeDominio) as exc:
        logger.warning("No se pudo enviar el aviso %s del estudio %s: %s", evento, estudio.pk, exc)
        return
    ahora = timezone.now()
    Aviso.objects.bulk_create([
        Aviso(evento=evento, canal=CANAL_CORREO, fecha_envio=ahora, id_usuario=u, id_estudio=estudio)
        for u in destinatarios
    ])


# ---------------------------------------------------------------- Bandeja del Administrativo (t-3-12-1)
def resumen_bandeja(*, actor):
    """D-17 / O47 I1, I3 / ESC-70 ep. 1–2: grupos de actividades pendientes con su cantidad. Bandeja compartida
    (criterio provisorio de P-23): todos los Administrativos ven lo mismo. No transiciona estados."""
    requiere_rol(actor, ADMINISTRATIVO)
    return queries.resumen_bandeja()


def elementos_bandeja(*, actor, grupo: str):
    """O47 I2 / ESC-70 ep. 3–4: elementos de un grupo, para acceder al detalle desde la pantalla de su acción."""
    requiere_rol(actor, ADMINISTRATIVO)
    if grupo not in queries.GRUPOS:
        raise RecursoNoEncontrado("Grupo de la bandeja inexistente.")
    return queries.elementos_del_grupo(grupo)


# ---------------------------------------------------------------- Avisos internos (t-3-12-3, Deseable)
def mis_avisos(*, actor):
    """ESC-48 / O41 I3: cualquier usuario autenticado ve sus propios Avisos. Contenido de la lista: P-12."""
    if not getattr(actor, "is_authenticated", False):
        raise PermisoDenegado("Operación no permitida para el rol del usuario.")
    return queries.avisos_de(actor)


# ---------------------------------------------------------------- Chatbot de pacientes (ESC-34, S20)
def consultar_chatbot(*, actor, mensaje: str, conversacion_id: str | None = None) -> dict:
    """ESC-34 ep. 1–4: el Paciente pregunta, El sistema reenvía al Chatbot y muestra la respuesta.

    Solo el Paciente (Análisis v1.1 §2.9). No se guarda la conversación en el core (zona 23) y no se deriva
    a una persona (zona 29). Se envía únicamente el texto escrito por el Paciente (contrato §7.2).
    """
    from integraciones.chatbot.protocolo import validar_mensaje

    requiere_rol(actor, PACIENTE)
    validar_mensaje(mensaje)
    r = obtener_cliente("chatbot").consultar(mensaje, conversacion_id or None)
    return {"respuesta": r.respuesta, "conversacion_id": r.conversacion_id, "tipo": r.tipo, "simulado": r.simulado}
