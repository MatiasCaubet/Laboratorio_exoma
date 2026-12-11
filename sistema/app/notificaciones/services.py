"""Avisos por correo compartidos entre módulos (O41). Canales distintos del correo: P-30; eventos: P-12.

Se invoca después del commit (`transaction.on_commit`). Desde 2026-12-09 (CT, plan-avisos-completos.md) cada pedido
queda registrado en `Aviso` como `enviado` o `fallido`; los fallidos se reintentan con `reintentar_avisos_fallidos`
(comando `reintentar_avisos` y botón de la demo). Los textos están en `catalogo.py`. Extraído de
`resultados/services.py` en la fase 09.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.db import models
from django.utils import timezone

from config.errores import ErrorDeDominio, ErrorDeIntegracion, IntegracionNoDisponible, PermisoDenegado, RecursoNoEncontrado
from integraciones import obtener_cliente, modo_configurado

from usuarios.roles import ADMINISTRATIVO, PACIENTE
from usuarios.services import requiere_rol

from . import queries
from .models import Aviso

logger = logging.getLogger("notificaciones")
CANAL_CORREO = "correo"
from .catalogo import CREDENCIALES as EVENTO_CREDENCIALES  # noqa: E402  (nombre histórico)
MAX_INTENTOS_AVISO = 5          # CT: después de 5 intentos el aviso fallido queda para revisión manual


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


def avisar(*, evento, usuarios, asunto, mensaje, clave, estudio=None, correos_adicionales=(),
           guardar_contenido=True):
    """Envía un aviso y devuelve si el proveedor lo aceptó; no afirma entrega efectiva.

    `estudio=None` se usa para credenciales iniciales del Paciente (ESC-03 ep. 13, ESC-05; fase 06, feature 9). La
    referencia y el Aviso local pueden quedar desvinculados de Estudios (ajuste 13). Los mensajes del log nombran la
    referencia (`EST-<id>` o `PACIENTE-<id_usuario>`), nunca el contenido ni los correos: un mensaje puede llevar una
    contraseña inicial.

    `correos_adicionales` (fase 06, feature 10; D-50): correos sin cuenta que reciben el mismo aviso en copia, como
    el del Tutor de un Paciente menor. Se suman a los de `usuarios` sin repetir. Hace falta al menos un Usuario con
    correo: sin él no se envía nada. Solo los `usuarios` quedan registrados como `Aviso`.

    Registro (CT 2026-12-09): siempre queda un `Aviso` por Usuario, `enviado` o `fallido` (con la clase del error,
    sin datos personales). Un nuevo intento con una clave que había fallado actualiza ese mismo registro; la
    idempotencia frente a reenvíos la resuelve el módulo de avisos con la clave (una clave con otro contenido: 409).
    Con `guardar_contenido=False` (credenciales) no se guardan asunto, mensaje ni copias, y no se reintenta.
    """
    destinatarios = [u for u in usuarios if u.email]
    if not destinatarios:
        logger.warning("Aviso %s sin destinatarios con correo (estudio %s).", evento, estudio.pk if estudio else None)
        if clave:          # un reintento sin correo suma el intento: así llega al tope y no se reintenta siempre
            Aviso.objects.filter(clave=clave, estado=Aviso.Estado.FALLIDO).update(
                intentos=models.F("intentos") + 1, fecha_ultimo_intento=timezone.now())
        return False
    referencia = f"EST-{estudio.pk}" if estudio else f"PACIENTE-{destinatarios[0].id_usuario}"
    copias = [c for c in _correos(destinatarios, correos_adicionales) if c not in {u.email for u in destinatarios}]
    error = ""
    try:
        obtener_cliente("avisos").enviar_aviso(
            asunto=asunto, mensaje=mensaje, destinatarios=_correos(destinatarios, correos_adicionales),
            clave_idempotencia=clave, referencia=referencia,
        )
    except (ErrorDeIntegracion, ErrorDeDominio) as exc:
        logger.warning("No se pudo enviar el aviso %s (%s): %s", evento, referencia, exc)
        error = exc.__class__.__name__
    estado = Aviso.Estado.FALLIDO if error else Aviso.Estado.ENVIADO
    ahora = timezone.now()
    previos = list(Aviso.objects.filter(clave=clave, estado=Aviso.Estado.FALLIDO)) if clave else []
    if not error and not previos and clave and Aviso.objects.filter(clave=clave, estado=Aviso.Estado.ENVIADO).exists():
        return True                     # el módulo lo aceptó de nuevo (misma clave y contenido): sin filas duplicadas
    if not error and not guardar_contenido:
        # Un envío sin contenido guardado (credenciales) que sale bien reemplaza a los fallidos anteriores del mismo
        # evento y usuario, que se mandaron con otra clave y ya no están pendientes.
        Aviso.objects.filter(evento=evento, estado=Aviso.Estado.FALLIDO, id_usuario__in=destinatarios) \
            .exclude(clave=clave).update(estado=Aviso.Estado.REEMPLAZADO, fecha_actualizacion=ahora)
    if previos:
        for aviso in previos:
            aviso.estado, aviso.error, aviso.fecha_envio = estado, error, ahora
            aviso.intentos += 1
            aviso.fecha_ultimo_intento = ahora
            aviso.save(update_fields=["estado", "error", "fecha_envio", "intentos", "fecha_ultimo_intento",
                                      "fecha_actualizacion"])
    else:
        contenido = ({"asunto": asunto[:200], "mensaje": mensaje, "correos_copia": copias}
                     if guardar_contenido else {})
        Aviso.objects.bulk_create([
            Aviso(evento=evento, canal=CANAL_CORREO, fecha_envio=ahora, id_usuario=u, id_estudio=estudio,
                  estado=estado, clave=clave or "", error=error, fecha_ultimo_intento=ahora, **contenido)
            for u in destinatarios
        ])
    return not error


def avisar_paciente_y_medico(*, evento, estudio, asunto, mensaje, clave):
    """D-50: dos pedidos separados. Al Paciente, con copia al Tutor del menor y la nota que lo aclara (clave
    `<clave>-paciente`); al Médico tratante, sin copia ni nota (`<clave>-medico`), para que el aviso al Médico no
    cambie ni se compartan direcciones entre el Médico y el Tutor. Devuelve si los dos fueron aceptados."""
    from . import catalogo
    paciente = estudio.id_paciente
    copias = catalogo.copias_tutor(paciente)
    pedidos = (
        dict(usuarios=[paciente.id_usuario], mensaje=catalogo.con_nota_tutor(mensaje, copias),
             clave=f"{clave}-paciente", correos_adicionales=copias),
        dict(usuarios=[estudio.id_usuario], mensaje=mensaje, clave=f"{clave}-medico"),
    )
    aceptados = []
    for pedido in pedidos:                       # una falla inesperada en uno no impide el otro
        try:
            aceptados.append(avisar(evento=evento, asunto=asunto, estudio=estudio, **pedido))
        except Exception:                        # noqa: BLE001 — ya hubo commit; queda en el log
            logger.exception("Falló el aviso %s (%s).", evento, pedido["clave"])
            aceptados.append(False)
    return all(aceptados)


def reintentable(aviso) -> bool:
    """Un fallido se reintenta si guardó su contenido y no llegó al tope de intentos."""
    return (aviso.estado == Aviso.Estado.FALLIDO and bool(aviso.clave) and bool(aviso.mensaje)
            and aviso.intentos < MAX_INTENTOS_AVISO)


def reintentar_avisos_fallidos(*, max_intentos: int = MAX_INTENTOS_AVISO) -> dict:
    """CT (2026-12-09): reenvía los avisos `fallido` con su misma clave, asunto, mensaje y copias, agrupados por
    clave (un pedido por aviso, como el original). No toca los que no guardaron contenido (credenciales: se usa el
    reenvío de credenciales) ni los que llegaron al tope de intentos. Lo usan el comando `reintentar_avisos` y el
    botón de la demo; sin cron (P-68)."""
    pendientes = (Aviso.objects.filter(estado=Aviso.Estado.FALLIDO, intentos__lt=max_intentos)
                  .exclude(clave="").exclude(mensaje="").select_related("id_usuario__id_persona", "id_estudio")
                  .order_by("id_aviso"))
    grupos: dict[str, list[Aviso]] = {}
    for aviso in pendientes:
        grupos.setdefault(aviso.clave, []).append(aviso)
    enviados = fallidos = 0
    for clave, avisos in grupos.items():
        primero = avisos[0]
        ok = avisar(evento=primero.evento, usuarios=[a.id_usuario for a in avisos], asunto=primero.asunto,
                    mensaje=primero.mensaje, clave=clave, estudio=primero.id_estudio,
                    correos_adicionales=primero.correos_copia)
        enviados, fallidos = (enviados + 1, fallidos) if ok else (enviados, fallidos + 1)
    agotados = Aviso.objects.filter(estado=Aviso.Estado.FALLIDO, intentos__gte=max_intentos).values("clave")         .distinct().count()
    sin_contenido = Aviso.objects.filter(estado=Aviso.Estado.FALLIDO, mensaje="").values("clave").distinct().count()
    return {"enviados": enviados, "fallidos": fallidos, "agotados": agotados, "sin_contenido": sin_contenido}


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
