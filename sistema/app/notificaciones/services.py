"""Avisos por correo compartidos entre módulos (O41). Canales distintos del correo: P-30; eventos: P-12.

Se invoca después del commit (`transaction.on_commit`). Si el envío falla solo queda en el log: el modelo
`Aviso` no tiene estado (fase 11). Extraído de `resultados/services.py` en la fase 09.
"""
from __future__ import annotations

import logging

from django.utils import timezone

from config.errores import ErrorDeDominio, ErrorDeIntegracion
from integraciones import obtener_cliente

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
