"""Avisos por correo compartidos entre módulos (O41). Canales distintos del correo: P-30; eventos: P-12.

Se invoca después del commit (`transaction.on_commit`). Si el envío falla solo queda en el log: el modelo
`Aviso` no tiene estado (fase 11). Extraído de `resultados/services.py` en la fase 09.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.utils import timezone

from config.errores import ErrorDeDominio, ErrorDeIntegracion, IntegracionNoDisponible, PermisoDenegado, RecursoNoEncontrado
from integraciones import obtener_cliente, modo_configurado

from usuarios.roles import ADMINISTRATIVO, PACIENTE
from usuarios.services import requiere_rol

from . import queries
from .models import Aviso

logger = logging.getLogger("notificaciones")
CANAL_CORREO = "correo"
EVENTO_CREDENCIALES = "credenciales iniciales"


def enviar_codigo_2fa(*, destinatario_email: str, codigo: str, intento_id: int, n_envio: int, huella: str) -> bool:
    """Envía código 2FA por correo usando el cliente de avisos.
    
    Retorna True si el envío es aceptado (200/202), False si falla tras reintento o es rechazado.
    No crea Aviso; solo usa el cliente de avisos para el envío.
    
    Args:
        destinatario_email: Email destino
        codigo: Código en claro (solo para log en DEBUG/stub)
        intento_id: ID del Intento2FA
        n_envio: Número de envío (1 = inicial, 2/3/4 = reenvíos)
        huella: Primeros 8 caracteres del codigo_hmac del envío (para clave de idempotencia)
    """
    from config.errores import ErrorDeIntegracion, IntegracionNoDisponible, IntegracionRechazada
    
    expiracion_min = getattr(settings, "SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN", 15)
    asunto = "Código de verificación GenomIT"
    mensaje = (
        f"Tu código es {codigo}. Expira en {expiracion_min} min. "
        f"Puede tardar unos minutos en llegar. Si reenvías, usá el último recibido."
    )
    referencia = f"2FA-{intento_id}"
    # Clave de idempotencia incluye huella (8 chars del codigo_hmac) para distinguir
    # reenvíos con mismo n_envio pero código distinto
    clave_idempotencia = f"2fa-{intento_id}-{n_envio}-{huella}"
    
    modo = modo_configurado("avisos")
    
    # Manejo especial para modo stub
    if modo == "stub":
        if settings.DEBUG:
            print(f"[2FA-DEV] Código: {codigo}")
            cliente = obtener_cliente("avisos")
            try:
                cliente.enviar_aviso(
                    asunto="Código de verificación GenomIT",
                    mensaje=(
                        f"Tu código es {codigo}. Expira en {expiracion_min} min. "
                        f"Puede tardar unos minutos en llegar. Si reenvías, usá el último recibido."
                    ),
                    destinatarios=[destinatario_email],
                    clave_idempotencia=clave_idempotencia,
                    referencia=referencia,
                )
                return True
            except Exception:
                return False
        else:
            # DEBUG=False con 2FA activo: no enviar, loggear error sin código
            logger.error("2FA en modo stub con DEBUG=False (intento_id=%s)", intento_id)
            return False
    
    # Modo HTTP real
    cliente = obtener_cliente("avisos")
    for intento in range(2):  # 1 intento inicial + 1 reintento
        try:
            cliente.enviar_aviso(
                asunto="Código de verificación GenomIT",
                mensaje=(
                    f"Tu código es {codigo}. Expira en {expiracion_min} min. "
                    f"Puede tardar unos minutos en llegar. Si reenvías, usá el último recibido."
                ),
                destinatarios=[destinatario_email],
                clave_idempotencia=clave_idempotencia,
                referencia=referencia,
            )
            return True
        except IntegracionNoDisponible as e:
            # Reintentar UNA vez solo para errores de red/5xx (IntegracionNoDisponible)
            if intento == 0:
                logger.warning("Reintento envío 2FA (intento_id=%s)", intento_id)
                continue
            logger.error("Falló envío 2FA tras reintento (intento_id=%s, error=%s)", intento_id, e.__class__.__name__)
            return False
        except Exception as e:
            # IntegracionRechazada (409/4xx) y otros errores: no reintentar
            logger.error("Envío 2FA rechazado (intento_id=%s, error=%s)", intento_id, e.__class__.__name__)
            return False
    
    return False


def _correos(destinatarios, correos_adicionales) -> list[str]:
    """Correos de los Usuarios, más los adicionales que no estén repetidos (sin distinguir mayúsculas)."""
    correos = [u.email for u in destinatarios]
    vistos = {c.lower() for c in correos}
    for correo in correos_adicionales or ():
        correo = (correo or "").strip()
        if correo and correo.lower() not in vistos:
            correos.append(correo)
            vistos.add(correo.lower())
    return correos


def avisar(*, evento, usuarios, asunto, mensaje, clave, estudio=None, correos_adicionales=()):
    """Envía un aviso y devuelve si el proveedor lo aceptó; no afirma entrega efectiva.

    `estudio=None` se usa para credenciales iniciales del Paciente (ESC-03 ep. 13, ESC-05; fase 06, feature 9). La
    referencia y el Aviso local pueden quedar desvinculados de Estudios (ajuste 13). Los mensajes del log nombran la
    referencia (`EST-<id>` o `PACIENTE-<id_usuario>`), nunca el contenido ni los correos: un mensaje puede llevar una
    contraseña inicial.

    `correos_adicionales` (fase 06, feature 10): correos sin cuenta que reciben el mismo aviso en copia, como el del
    Tutor de un Paciente menor (`pacientes/tutor.py`). Se suman a los de `usuarios` sin repetir. Hace falta al menos un
    Usuario con correo: sin él no se envía nada. Solo los `usuarios` quedan registrados como `Aviso`, porque `Aviso`
    exige un `Usuario`.
    """
    destinatarios = [u for u in usuarios if u.email]
    if not destinatarios:
        logger.warning("Aviso %s sin destinatarios con correo (estudio %s).", evento, estudio.pk if estudio else None)
        return False
    referencia = f"EST-{estudio.pk}" if estudio else f"PACIENTE-{destinatarios[0].id_usuario}"
    try:
        obtener_cliente("avisos").enviar_aviso(
            asunto=asunto, mensaje=mensaje, destinatarios=_correos(destinatarios, correos_adicionales),
            clave_idempotencia=clave, referencia=referencia,
        )
    except (ErrorDeIntegracion, ErrorDeDominio) as exc:
        logger.warning("No se pudo enviar el aviso %s (%s): %s", evento, referencia, exc)
        return False
    ahora = timezone.now()
    Aviso.objects.bulk_create([
        Aviso(evento=evento, canal=CANAL_CORREO, fecha_envio=ahora, id_usuario=u, id_estudio=estudio)
        for u in destinatarios
    ])
    return True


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
