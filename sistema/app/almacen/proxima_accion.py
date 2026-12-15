"""Próxima acción requerida de cada Estudio activo (propuesta v1.1 §3.1.1, ajustada con analista-requerimientos el
2026-12-05). **Criterio técnico derivado:** combina el estado del Estudio con datos de Presupuesto, Pago,
Autorización, Turno, Muestra y lote. No crea estados ni reglas; las condiciones son disjuntas y se evalúan en orden.
Lo que los datos no permiten determinar queda en «Sin determinar» (no se fuerza en otra fila)."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from django.utils import timezone

from estudios.estados import EstadoEstudio
from extracciones.models import Muestra, Turno
from gestion_economica.models import Autorizacion, Pago, Presupuesto, Solicitud, SolicitudEstado

from .extraccion import ultimo_retorno_a_pago

E = EstadoEstudio
L = Muestra.EstadoLogistico
SIN_DETERMINAR = ("Sin determinar", "—")


@dataclass
class Contexto:
    presupuestos: set
    pagos: dict            # id_estudio → [fecha]
    autorizaciones: dict   # id_estudio → [(fecha, resultado)] en orden
    retornos: dict         # id_estudio → fecha del último retorno a Por pagar (D-16)
    turnos: dict           # id_estudio → [Turno]
    turnos_con_muestra: set
    ultima_muestra: dict   # id_estudio → Muestra (con id_sample_set)
    ahora: object = None   # momento de la carga: la condición se evalúa a esa fecha, no a «ahora»
    desistidas: set = field(default_factory=set)    # id_estudio cuya última Solicitud está desistida (D-33)
    parciales: set = field(default_factory=set)     # id_estudio cuya cobertura autorizada es menor al 100 % (D-38)


def armar_contexto(ids: list[int], ahora=None) -> Contexto:
    pagos, autorizaciones, turnos, ultima_muestra = defaultdict(list), defaultdict(list), defaultdict(list), {}
    for id_e, fecha in Pago.objects.filter(id_estudio__in=ids).values_list("id_estudio", "fecha_creacion"):
        pagos[id_e].append(fecha)
    for id_e, fecha, res in (Autorizacion.objects.filter(id_estudio__in=ids).order_by("fecha_creacion", "pk")
                             .values_list("id_estudio", "fecha_creacion", "resultado")):
        autorizaciones[id_e].append((fecha, res))
    for turno in Turno.objects.filter(id_estudio__in=ids).order_by("fecha_hora"):
        turnos[turno.id_estudio_id].append(turno)
    turnos_con_muestra = set(Muestra.objects.filter(id_turno__id_estudio__in=ids).values_list("id_turno", flat=True))
    for muestra in (Muestra.objects.filter(id_turno__id_estudio__in=ids).select_related("id_sample_set", "id_turno")
                    .order_by("fecha_creacion", "pk")):
        ultima_muestra[muestra.id_turno.id_estudio_id] = muestra
    ultima_solicitud = dict(Solicitud.objects.filter(referencia_externa__in=ids).order_by("id_solicitud")
                            .values_list("referencia_externa", "estado"))
    # Misma regla que porcentaje_cobertura_estudio: la última Solicitud autorizada; sin porcentaje o sin Solicitud, 100.
    cobertura = dict(Solicitud.objects.filter(referencia_externa__in=ids, estado=SolicitudEstado.AUTORIZADA)
                     .order_by("id_solicitud").values_list("referencia_externa", "porcentaje_cobertura"))
    return Contexto(
        parciales={e for e, pct in cobertura.items() if pct is not None and pct < 100},
        desistidas={e for e, estado in ultima_solicitud.items() if estado == SolicitudEstado.DESISTIDA},
        presupuestos=set(Presupuesto.objects.filter(id_estudio__in=ids).values_list("id_estudio", flat=True)),
        pagos=pagos, autorizaciones=autorizaciones,
        retornos=ultimo_retorno_a_pago(ids),
        turnos=turnos, turnos_con_muestra=turnos_con_muestra, ultima_muestra=ultima_muestra,
        ahora=ahora or timezone.now(),
    )


def _turno_activo(turnos, con_muestra):
    """Turno no cancelado, sin inasistencia y todavía sin Muestra (P-14 CT, D-16)."""
    return next((t for t in reversed(turnos)
                 if not t.cancelado and not t.inasistencia and t.pk not in con_muestra), None)


def _etapa_economica(estudio, ctx: Contexto):
    corte = ctx.retornos.get(estudio.id_estudio)
    posteriores = (lambda fecha: corte is None or fecha > corte)
    pago_vigente = any(posteriores(f) for f in ctx.pagos.get(estudio.id_estudio, []))      # D-28 con el corte D-16
    decisiones = [r for f, r in ctx.autorizaciones.get(estudio.id_estudio, []) if posteriores(f)]
    ultima = decisiones[-1] if decisiones else None
    parcial = ultima == Autorizacion.Resultado.AUTORIZADA and estudio.id_estudio in ctx.parciales
    habilitado = pago_vigente or (ultima == Autorizacion.Resultado.AUTORIZADA and not parcial)
    activo = _turno_activo(ctx.turnos.get(estudio.id_estudio, []), ctx.turnos_con_muestra)
    if habilitado and activo is None:
        if estudio.estado == E.CREADO:
            # Al pagar o pedir cobertura el Estudio sale de Creado: habilitado en Creado solo quedan datos
            # anteriores a ese cambio, sobre los que no se propone una acción.
            return SIN_DETERMINAR
        return "Reservar el turno", "Paciente"
    if parcial and not pago_vigente:
        return "Pagar el saldo", "Paciente"                        # D-38: cobertura parcial
    if ultima == Autorizacion.Resultado.RECHAZADA:
        # D-20 / ESC-40: el reclamo no habilita el turno por sí solo; lo que sigue en el core es P-25.
        return "Reclamar ante la obra social", "Paciente"
    if estudio.estado == E.PENDIENTE_AUTORIZACION and estudio.id_estudio in ctx.desistidas and not decisiones:
        return "Pago o autorización pendiente", "Paciente o Administrativo"
    if estudio.estado == E.PENDIENTE_AUTORIZACION and not decisiones:
        return "Registrar la decisión de la obra social", "Administrativo"
    if corte is not None and ctx.autorizaciones.get(estudio.id_estudio) and not decisiones:
        return SIN_DETERMINAR          # retorno D-16 de un Estudio de obra social: tratamiento económico P-10
    if not pago_vigente and not decisiones:
        return "Pago o autorización pendiente", "Paciente o Administrativo"
    return SIN_DETERMINAR


def _etapa_logistica(estudio, ctx: Contexto):
    muestra = ctx.ultima_muestra.get(estudio.id_estudio)
    if muestra is None:
        return SIN_DETERMINAR
    if muestra.es_insuficiente is True:
        return "Reservar un turno nuevo (remuestreo sin costo)", "Paciente"          # ESC-43, P-14, P-37
    if muestra.estado_logistico == L.LISTO_PARA_RETIRAR:
        return "Recoger la muestra", "Transportista"
    if muestra.estado_logistico == L.EN_TRANSPORTE:
        return "Entregar en el laboratorio central", "Transportista"
    if muestra.estado_logistico != L.RECIBIDA:
        return SIN_DETERMINAR
    lote = muestra.id_sample_set
    if lote is None or lote.fecha_listo_envio is None:
        return "Esperar más muestras para el lote", "El sistema"          # D-18: armado automático
    if lote.fecha_autorizacion_ministerio is None:
        if lote.archivo_csv:
            return "Conciliar la solicitud al Ministerio", "Sin responsable definido (conciliación)"
        # Sin CSV: la solicitud todavía no salió o falló sin emisión; el reintento es automático (comando).
        return "Solicitar o reintentar la autorización del Ministerio", "El sistema"
    if not lote.sellado:
        return "Sellar el lote", "Administrativo"
    if lote.id_retiro_fedex is None:
        if lote.fecha_hora_retiro_fedex is not None:
            return "Conciliar la solicitud de retiro", "Sin responsable definido (conciliación)"
        return "Programar el retiro", "Administrativo"
    return "Esperar el retiro", "FedEx (externo)"


def proxima_accion(estudio, ctx: Contexto) -> tuple[str, str]:
    estado = estudio.estado
    if estado == E.CREADO and estudio.id_estudio not in ctx.presupuestos:
        return "Emitir el presupuesto", "Administrativo"
    if estado in (E.CREADO, E.POR_PAGAR, E.PENDIENTE_AUTORIZACION):
        return _etapa_economica(estudio, ctx)
    if estado == E.TURNO_SACADO:
        activo = _turno_activo(ctx.turnos.get(estudio.id_estudio, []), ctx.turnos_con_muestra)
        if activo is None:
            return "Reservar un turno nuevo", "Paciente"
        if activo.fecha_hora >= ctx.ahora:
            return "Asistir a la extracción", "Paciente y centro"
        return "Esperando el aviso del centro", "Centro de extracción"      # P-16 / P-10, sin plazo inventado
    if estado == E.LISTO_PARA_RETIRAR:
        return _etapa_logistica(estudio, ctx)
    if estado in (E.EN_VIAJE, E.PROCESANDO):
        return "Esperar a la Facility", "Facility (externo)"                 # P-03
    if estado == E.DATOS_RECIBIDOS:
        return "Tomar el estudio", "Bioinformático"
    if estado == E.EN_ANALISIS:
        return "Cargar las variantes y publicar el informe", "Bioinformático"
    return SIN_DETERMINAR


__all__ = ["Contexto", "armar_contexto", "proxima_accion", "SIN_DETERMINAR"]
