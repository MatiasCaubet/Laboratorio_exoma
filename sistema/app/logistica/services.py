"""Servicios del módulo logística (fase 10, WBS t-3-8). Plan: plans/fases/10-logistica.md.

Reciben el actor, nunca el request. Decisiones y pendientes:
- D-18: la llegada registrada dispara el armado; no hay botón ni endpoint de armado.
- D-08 / E19: un lote con Pompe urgente sale tal como esté.
- D-17: CSV y Autorización del Ministerio automáticos (Ministerio simulado; P-23, zona 17).
- D-27: el Administrativo registra el sellado tras la Autorización.
- D-24: FedEx devuelve id y URL de estado; el paso a «En viaje…» sale del estado informado.
- P-24: CT provisorio, se llena primero el lote incompleto más antiguo. P-26: Orden del día por comando.
- P-37: CT provisorio, la Muestra insuficiente no entra en un lote.
- D-44 (P-03 provisorio): el Administrativo registra en viaje, en secuenciación y datos recibidos (Facility sin
  usuarios en el core). D-46 (P-17 provisorio): también registra la Muestra inutilizable que informa la Facility.
"""
from __future__ import annotations

import csv
import io
import logging
from datetime import date, datetime
from urllib.parse import urlparse

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from config.errores import (
    DatosInvalidos, ErrorDeDominio, ErrorDeIntegracion, IntegracionRechazada, RecursoNoEncontrado,
    TransicionInvalida,
)
from estudios import services as estudios_services
from estudios.estados import EstadoEstudio
from extracciones.integridad import _transicionar_muestra
from extracciones.models import Muestra
from integraciones import obtener_cliente
from integraciones.fedex.protocolo import ESTADO_RETIRADO
from integraciones.recorridos.protocolo import Coordenada, validar_coordenadas, verificar_extremos
from usuarios.roles import ADMINISTRATIVO, TRANSPORTISTA
from usuarios.services import requiere_rol

from . import queries
from .integridad import LoteSinCapacidad, MuestraYaAsignada, _asignar_muestra_a_lote, _registrar_estado_lote
from .models import CAPACIDAD_LOTE, SampleSet
from .reglas import en_franja_de_retiro, lote_pompe_urgente

logger = logging.getLogger("logistica")
EN_VIAJE = Muestra.EstadoLogistico.EN_VIAJE_FACILITY


# ---------------------------------------------------------------- Transportista (S07)
def optimizar_paradas_para_orden(*, centros, origen: Coordenada, destino: Coordenada):
    """CT de P-11/P-26: optimiza solo antes de crear una Orden; nunca reordena una ya persistida.

    La identidad se reconstruye con una cola de ocurrencias por coordenada. El proveedor no recibe ni devuelve IDs.
    """
    centros = list(centros)
    coordenadas_centros = []
    for centro in centros:
        if centro.lat is None or centro.lon is None:
            raise ErrorDeDominio("Todas las paradas intermedias necesitan coordenadas para optimizar.")
        coordenadas_centros.append(Coordenada(centro.lat, centro.lon))
    enviadas = [origen, *coordenadas_centros, destino]
    validar_coordenadas(enviadas)
    resultado = obtener_cliente("recorridos").optimizar(enviadas)
    recibidas = resultado.coordenadas
    verificar_extremos(enviadas, recibidas)
    ocurrencias: dict[tuple[float, float], list[int]] = {}
    for indice, coordenada in enumerate(coordenadas_centros):
        ocurrencias.setdefault((coordenada.lat, coordenada.lon), []).append(indice)
    ids_ordenados = [centros[ocurrencias[(c.lat, c.lon)].pop(0)].pk for c in recibidas[1:-1]]
    return ids_ordenados, resultado.simulado


def orden_del_dia(*, actor, fecha: date | None = None):
    """O34 I3 / ESC-19: la Orden del día propia en su orden fijo. Sin fecha, la que está en curso (D-53: sin cerrar
    y ya iniciada, puede ser de un día anterior); con fecha, la de ese día. Quién la arma: P-26."""
    requiere_rol(actor, TRANSPORTISTA)
    hoy = timezone.localdate()
    if fecha is None:
        orden = queries.orden_en_curso(actor, hoy)
        if orden is None:
            raise RecursoNoEncontrado("No tenés una Orden del día en curso.")
    else:
        if fecha > hoy:
            # D-49 (P-73 provisorio): una Orden futura todavía es editable por el Administrativo; el Transportista
            # la ve recién desde las 00:00 de su día, ya fija.
            raise RecursoNoEncontrado("La Orden del día se publica al comenzar su día.")
        orden = queries.orden_del_dia(actor, fecha)
        if orden is None:
            raise RecursoNoEncontrado("No hay Orden del día para esa fecha.")
        if orden.cancelada:
            raise RecursoNoEncontrado("La Orden del día de esa fecha fue cancelada.")
    paradas = []
    for recorre in orden.recorre_set.all():
        centro = recorre.id_centro_de_extraccion
        if centro.lat is None or centro.lon is None:
            # D-51 (P-75 provisorio): una parada sin coordenadas no llega al Transportista. El armado y la edición
            # ya no la incluyen; esto cubre Órdenes anteriores a D-51.
            continue
        paradas.append({
            "id_recorre": recorre.pk,
            "posicion": recorre.posicion, "id_centro": centro.id_centro, "centro": centro.etiqueta,
            "lat": centro.lat, "lon": centro.lon,
            "muestras_para_retirar": list(queries.muestras_para_retirar(centro.id_centro)
                                          .values_list("id_muestra", flat=True)),
            "recogidas": queries.recogidas_de_orden(orden, actor, centro),
        })
    return {"id_orden": orden.id_orden, "fecha": orden.fecha, "paradas": paradas,
            "en_transporte": queries.muestras_en_transporte_de(actor).count(),
            "optimizacion_simulada": orden.optimizacion_simulada, "orden_por_cercania": orden.orden_por_cercania,
            "ajustada_por_laboratorio": _ajustada(orden.cambios.all()), "cerrado_en": orden.cerrado_en}


def _ajustada(cambios) -> bool:
    """Un cierre (D-53) se registra sin paradas posteriores: no es un ajuste del recorrido."""
    return any(c.despues for c in cambios)


def _orden_en_curso_bloqueada(actor):
    """D-53: la Orden en curso, bloqueada para que recogida, llegada y cierre no se crucen."""
    return (queries.ordenes_sin_cerrar(actor).filter(fecha__lte=timezone.localdate())
            .select_for_update().first())


def historial_recorridos(*, actor):
    """CT (P-54, consulta no respaldada por LEL/escenarios; decisión del equipo 2026-12-04): Órdenes del día
    cerradas del Transportista (D-53), de solo lectura."""
    requiere_rol(actor, TRANSPORTISTA)
    return queries.historial_ordenes(actor, timezone.localdate())


@transaction.atomic
def registrar_recogida(*, actor, id_centro: int, ids_muestras: list[int]):
    """V10 / ESC-19: Listo para retirar → En transporte al laboratorio central, con origen (D-18)."""
    requiere_rol(actor, TRANSPORTISTA)
    orden = _orden_en_curso_bloqueada(actor)
    if orden is None or not orden.recorre_set.filter(id_centro_de_extraccion_id=id_centro).exists():
        raise RecursoNoEncontrado("El Centro no está en tu Orden del día en curso.")
    ids = sorted(set(ids_muestras))
    if not ids:
        raise DatosInvalidos("Indicá al menos una Muestra.")
    del_centro = set(Muestra.objects.filter(pk__in=ids, id_turno__id_centro_de_extraccion_id=id_centro)
                     .values_list("pk", flat=True))
    if del_centro != set(ids):
        raise ErrorDeDominio("Alguna Muestra no pertenece a este Centro de extracción.")
    return [_transicionar_muestra(id_muestra=pk, estado_esperado=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR,
                                  destino=Muestra.EstadoLogistico.EN_TRANSPORTE, id_transportista=actor.pk)
            for pk in ids]


@transaction.atomic
def registrar_llegada(*, actor):
    """V11 / ESC-20 ep. 1–2: todas las Muestras transportadas pasan a Recibida y se arman los lotes (D-18).
    D-53: la llegada cierra la Orden en curso."""
    requiere_rol(actor, TRANSPORTISTA)
    orden = _orden_en_curso_bloqueada(actor)
    if orden is None:
        raise RecursoNoEncontrado("No tenés una orden abierta para registrar la llegada.")
    ids = list(queries.muestras_en_transporte_de(actor).values_list("pk", flat=True))
    if not ids:
        raise TransicionInvalida("No hay Muestras en transporte para registrar la llegada.")
    recibidas = [_transicionar_muestra(id_muestra=pk, estado_esperado=Muestra.EstadoLogistico.EN_TRANSPORTE,
                                       destino=Muestra.EstadoLogistico.RECIBIDA) for pk in ids]
    orden.cerrado_en = timezone.now()
    orden.save(update_fields=["cerrado_en", "fecha_actualizacion"])
    lotes = _armar_sample_sets()
    listos = [lote.pk for lote in lotes if lote.fecha_listo_envio is not None]
    transaction.on_commit(lambda: _solicitar_autorizaciones(listos))
    return {"recibidas": recibidas, "lotes": lotes}


# ---------------------------------------------------------------- armado (V12, sin endpoint)
def _armar_sample_sets():
    """D-18 / O35 / V12: cada Muestra recibida sin lote completa el lote abierto más antiguo (CT de P-24) o abre
    uno. Muestra insuficiente (< 2 ml) queda fuera (P-37); sin volumen cargado (P-02) se considera apta (CT).
    Si el lote elegido se llenó o congeló en paralelo, se prueba el siguiente (CT-05); si la Muestra ya quedó
    asignada en paralelo, se saltea (CT-04). Devuelve los lotes afectados."""
    afectados: dict[int, SampleSet] = {}
    for muestra in queries.muestras_sin_lote():
        if muestra.es_insuficiente:
            continue
        lote, ya_asignada = None, False
        for candidato in queries.lotes_abiertos():
            try:
                _asignar_muestra_a_lote(id_muestra=muestra.pk, id_lote=candidato.pk)
            except LoteSinCapacidad:
                continue
            except MuestraYaAsignada:
                ya_asignada = True
                break
            lote = candidato
            break
        if lote is None and not ya_asignada:
            lote = _abrir_lote_para(muestra.pk)
        if lote is not None:
            afectados[lote.pk] = lote
    # D-08 / ESC-45: la marca de «listo para envío» se evalúa después de asignar todas las Muestras de la
    # llegada, así un lote con Pompe urgente sale con todas las Muestras disponibles.
    return [_marcar_si_listo(pk) for pk in afectados]


@transaction.atomic
def _abrir_lote_para(id_muestra):
    """Abre un lote nuevo solo si la Muestra, releída bajo bloqueo, sigue sin lote (CT-04). Si no, devuelve None
    sin crear un Sample set vacío."""
    muestra = Muestra.objects.select_for_update().get(pk=id_muestra)
    if muestra.id_sample_set_id is not None:
        return None
    lote = SampleSet.objects.create()
    _asignar_muestra_a_lote(id_muestra=id_muestra, id_lote=lote.pk)
    return lote


def _contiene_pompe_urgente(lote, hoy: date) -> bool:
    """E19 / D-08. CT: la edad se evalúa a la fecha del armado (momento pendiente, zona 10)."""
    return lote_pompe_urgente(queries.sample_set(lote.pk), hoy)


@transaction.atomic
def _marcar_si_listo(id_lote):
    """V13 / D-08: completo (10) o con Pompe urgente → queda en condiciones de envío y congelado (CT).
    El reintento posterior no reevalúa la edad: usa esta marca."""
    lote = SampleSet.objects.select_for_update().get(pk=id_lote)
    if lote.fecha_listo_envio is None and (lote.muestras.count() == CAPACIDAD_LOTE
                                           or _contiene_pompe_urgente(lote, timezone.localdate())):
        lote.fecha_listo_envio = timezone.now()
        lote.save(update_fields=["fecha_listo_envio", "fecha_actualizacion"])
    return lote


# ---------------------------------------------------------------- Ministerio (V13, D-17)
def _solicitar_autorizaciones(ids_lotes):
    """Después del commit de la llegada. Falla del Ministerio: solo log (zona 17); se reintenta por comando
    (`reintentar_autorizaciones_ministerio`). Un error inesperado tampoco se propaga: la llegada ya está
    confirmada y el lote queda pendiente de autorización para el reintento."""
    for id_lote in ids_lotes:
        try:
            solicitar_autorizacion_ministerio(id_lote=id_lote)
        except (ErrorDeIntegracion, ErrorDeDominio, TransicionInvalida) as exc:
            logger.warning("No se obtuvo la Autorización del Ministerio para el lote %s: %s", id_lote, exc)
        except Exception:
            logger.exception("Error inesperado al solicitar la Autorización del Ministerio para el lote %s.", id_lote)


def _csv_del_lote(lote) -> str:
    """CT: columnas mínimas para identificar a los Pacientes del lote (V13 paso 1)."""
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(["muestra", "estudio", "apellido", "nombre", "dni", "fecha_nacimiento"])
    for muestra in queries.muestras_de_lote(lote):
        estudio = muestra.id_turno.id_estudio
        persona = estudio.id_paciente.id_usuario.id_persona
        escritor.writerow([muestra.pk, f"EST-{estudio.pk:04d}", persona.apellido, persona.nombre,
                           persona.dni or "", estudio.id_paciente.fecha_nacimiento.isoformat()])
    return salida.getvalue()


def _nombre_pdf_ministerio(lote) -> str:
    return lote.pdf_autorizacion_ministerio.field.generate_filename(
        lote, f"autorizacion-sample-set-{lote.pk}.pdf")


def _conciliar_autorizacion_almacenada(lote):
    """CT: una solicitud previa no se reemite; recupera una respuesta que ya quedó en storage."""
    nombre_pdf = lote.pdf_autorizacion_ministerio.name or _nombre_pdf_ministerio(lote)
    if not lote.pdf_autorizacion_ministerio.storage.exists(nombre_pdf):
        logger.warning("La autorización %s sigue pendiente de conciliación local; no se reenvía al Ministerio.",
                       f"SS-{lote.pk:04d}")
        return lote
    try:
        with transaction.atomic():
            lote = _lote(lote.pk, bloquear=True)
            if lote.fecha_autorizacion_ministerio is not None:
                return lote
            lote.pdf_autorizacion_ministerio.name = nombre_pdf
            lote.fecha_autorizacion_ministerio = timezone.now()
            lote.save(update_fields=["pdf_autorizacion_ministerio", "fecha_autorizacion_ministerio",
                                     "fecha_actualizacion"])
    except Exception:
        logger.error("La autorización %s quedó emitida pero no pudo conciliarse localmente.", f"SS-{lote.pk:04d}")
        raise
    return lote


def _es_falla_garantizada_sin_emision(exc) -> bool:
    """Solo un rechazo explícito del proveedor o un error local antes de enviar garantiza
    que el Ministerio no procesó la solicitud. Timeout, red, 5xx o excepciones inesperadas
    dejan el resultado incierto y conservan la marca para conciliación."""
    return isinstance(exc, (IntegracionRechazada, ErrorDeDominio))


def _descartar_solicitud_ministerio(id_lote: int) -> None:
    """Libera la marca solo cuando el flujo garantiza que no se invocó al tercero o que no hubo emisión."""
    try:
        with transaction.atomic():
            lote = _lote(id_lote, bloquear=True)
            if lote.fecha_autorizacion_ministerio is not None:
                return
            archivo = lote.archivo_csv
            lote.archivo_csv = None
            lote.save(update_fields=["archivo_csv", "fecha_actualizacion"])
        if archivo:
            archivo.delete(save=False)
    except Exception:
        # Si la marca no puede liberarse, una llamada posterior solo intentará conciliar y no reemitirá.
        logger.exception("No se pudo liberar la solicitud del Ministerio para el lote %s.", id_lote)


def solicitar_autorizacion_ministerio(*, id_lote: int, cliente=None):
    """V13: registra la solicitud, emite fuera de `atomic` y concilia sin reenvíos ciegos."""
    lote = _lote(id_lote)
    if lote.fecha_autorizacion_ministerio is not None:
        return lote
    if lote.fecha_listo_envio is None:
        raise TransicionInvalida("El lote todavía no está en condiciones de envío.")
    if lote.archivo_csv:
        return _conciliar_autorizacion_almacenada(lote)
    contenido = _csv_del_lote(lote)
    with transaction.atomic():
        lote = _lote(id_lote, bloquear=True)
        if lote.fecha_autorizacion_ministerio is not None:
            return lote
        if lote.archivo_csv:
            return _conciliar_autorizacion_almacenada(lote)
        # CT: el CSV persistido marca una solicitud iniciada. Su presencia impide reemitir ante un resultado local
        # todavía no conciliado; no es un estado nuevo del dominio.
        lote.archivo_csv.save(f"sample-set-{lote.pk}.csv", ContentFile(contenido.encode("utf-8")), save=False)
        lote.save(update_fields=["archivo_csv", "fecha_actualizacion"])
    try:
        autorizacion = (cliente or obtener_cliente("ministerio")).solicitar_autorizacion(
            referencia_sample_set=f"SS-{lote.pk:04d}", csv=contenido)
    except Exception as exc:
        if _es_falla_garantizada_sin_emision(exc):
            _descartar_solicitud_ministerio(id_lote)
        else:
            # Resultado incierto (timeout, red, 5xx u otra excepción): el Ministerio pudo haber
            # procesado la solicitud. Se conserva la marca y no se reenvía automáticamente.
            logger.warning("La emisión al Ministerio resultó incierta para el lote %s; "
                           "se conserva la solicitud pendiente de conciliación sin reenviar.",
                           f"SS-{id_lote:04d}")
        raise
    try:
        # Storage queda fuera de la transacción de base; si falla el guardado posterior, ambos archivos y la marca
        # se conservan para conciliar por la referencia estable SS-<id>, sin otra emisión automática.
        lote.pdf_autorizacion_ministerio.save(
            f"autorizacion-sample-set-{lote.pk}.pdf", ContentFile(autorizacion.pdf), save=False)
        nombre_pdf = lote.pdf_autorizacion_ministerio.name
        with transaction.atomic():
            lote = _lote(id_lote, bloquear=True)
            if lote.fecha_autorizacion_ministerio is not None:
                return lote
            lote.pdf_autorizacion_ministerio.name = nombre_pdf
            lote.fecha_autorizacion_ministerio = timezone.now()
            lote.save(update_fields=["pdf_autorizacion_ministerio", "fecha_autorizacion_ministerio",
                                     "fecha_actualizacion"])
    except Exception:
        logger.error("La autorización %s quedó emitida pero no pudo registrarse localmente; no se reenviará.",
                     f"SS-{id_lote:04d}")
        raise
    return lote


# ---------------------------------------------------------------- Administrativo (S05)
def _lote(id_lote, *, bloquear=False):
    consulta = SampleSet.objects.select_for_update() if bloquear else SampleSet.objects.all()
    try:
        return consulta.get(pk=id_lote)
    except SampleSet.DoesNotExist as exc:
        raise RecursoNoEncontrado("Sample set inexistente.") from exc


def muestras_recibidas(*, actor):
    """QuerySet ordenado y paginable. Pompe urgente se deriva por objeto en el schema, solo sobre la página
    (`reglas.muestra_pompe_urgente`, con las patologías precargadas)."""
    requiere_rol(actor, ADMINISTRATIVO)
    return queries.muestras_recibidas()


def sample_sets(*, actor, etapa: str | None = None):
    """V12 paso 5 / O35 I22: el Administrativo ve los lotes generados; no los arma (D-18). Filtro por etapa en el
    servidor (CT). Origen y Pompe urgente se derivan en el schema, solo sobre la página (`reglas`)."""
    requiere_rol(actor, ADMINISTRATIVO)
    return queries.sample_sets(etapa)


def resumen_sample_sets(*, actor) -> dict[str, int]:
    """CT: cantidades por etapa calculadas en el servidor, independientes de la paginación."""
    requiere_rol(actor, ADMINISTRATIVO)
    return queries.resumen_sample_sets()


def _lote_para_salida(id_lote):
    """Un solo lote con sus Muestras precargadas, para devolverlo tras una operación (origen y Pompe urgente
    se derivan en el schema con las mismas reglas que el listado)."""
    return queries.sample_set(id_lote)


@transaction.atomic
def registrar_sellado(*, actor, id_lote: int):
    """D-27: el Administrativo registra el cierre físico después de la Autorización. No se reabre (R-04)."""
    requiere_rol(actor, ADMINISTRATIVO)
    lote = _lote(id_lote, bloquear=True)
    if lote.fecha_autorizacion_ministerio is None:
        raise TransicionInvalida("El lote necesita la Autorización del Ministerio antes del sellado.")
    if lote.sellado:
        raise TransicionInvalida("El lote ya está sellado.")
    lote.sellado = True
    lote.save(update_fields=["sellado", "fecha_actualizacion"])
    _registrar_estado_lote(lote)
    return _lote_para_salida(lote.pk)


def _validar_franja(fecha_hora: datetime) -> None:
    if fecha_hora.tzinfo is None:
        raise DatosInvalidos("La fecha y hora del retiro debe indicar zona horaria.")
    if not en_franja_de_retiro(fecha_hora):
        raise DatosInvalidos("El retiro se programa entre las 9 y las 18 (V14).")
    if fecha_hora <= timezone.now():
        raise DatosInvalidos("La fecha del retiro debe ser futura.")


def _validar_url_de_estado(url: str) -> None:
    """D-24: la URL de estado que devuelve FedEx se guarda y se muestra como enlace; solo se acepta https."""
    partes = urlparse(url or "")
    if partes.scheme != "https" or not partes.netloc:
        raise IntegracionRechazada("FedEx devolvió una URL de estado inválida.", servicio="FedEx")


def _validar_lote_para_retiro(lote) -> None:
    if not lote.sellado:
        raise TransicionInvalida("Solo se programa el retiro de un Sample set sellado.")
    if lote.id_retiro_fedex:
        raise TransicionInvalida("El lote ya tiene un retiro programado.")
    if lote.fecha_hora_retiro_fedex is not None:
        # CT: la fecha persistida antes de llamar al proveedor marca una solicitud iniciada. Si el resultado
        # externo o el guardado posterior quedó incierto, reintentar podría duplicar el recurso en FedEx.
        raise TransicionInvalida("El lote tiene una solicitud de retiro pendiente de conciliación.")


def programar_retiro(*, actor, id_lote: int, fecha_hora: datetime, lugar: str, cliente=None):
    """ESC-21 / D-24: registra la intención antes de FedEx y no reemite ante una conciliación pendiente."""
    requiere_rol(actor, ADMINISTRATIVO)
    lote = _lote(id_lote)
    _validar_lote_para_retiro(lote)
    lugar = (lugar or "").strip()
    if not lugar:
        raise DatosInvalidos("Indicá el lugar del retiro.")
    _validar_franja(fecha_hora)
    with transaction.atomic():
        lote = _lote(id_lote, bloquear=True)
        _validar_lote_para_retiro(lote)
        lote.fecha_hora_retiro_fedex = fecha_hora
        lote.save(update_fields=["fecha_hora_retiro_fedex", "fecha_actualizacion"])
    retiro = (cliente or obtener_cliente("fedex")).programar_retiro(lugar=lugar, fecha_programada=fecha_hora)
    try:
        _validar_url_de_estado(retiro.url_seguimiento)
        with transaction.atomic():
            lote = _lote(id_lote, bloquear=True)
            if lote.id_retiro_fedex:
                logger.error("Se creó un retiro externo mientras otro se registraba para el mismo lote (id %s).", id_lote)
                raise TransicionInvalida("El lote ya tiene un retiro programado.")
            lote.id_retiro_fedex = retiro.id
            lote.url_retiro_fedex = retiro.url_seguimiento
            lote.fecha_hora_retiro_fedex = retiro.fecha_programada
            lote.retiro_fedex_simulado = retiro.simulado
            lote.save(update_fields=["id_retiro_fedex", "url_retiro_fedex", "fecha_hora_retiro_fedex",
                                     "retiro_fedex_simulado", "fecha_actualizacion"])
    except Exception:
        logger.error("El retiro externo %s requiere revisión porque no pudo registrarse localmente (lote %s).",
                     getattr(retiro, "id", "desconocido"), id_lote)
        raise
    return _lote_para_salida(lote.pk)


def _salio_del_laboratorio(lote) -> bool:
    return lote.localizacion in queries.SALIDOS_DEL_LABORATORIO


def _mover_lote(lote, *, muestra_desde, muestra_hasta, estudio_desde, estudio_hasta, motivo):
    """Pasa las Muestras y los Estudios del lote (bloqueado por el llamador) a la etapa siguiente y registra el
    cambio de localización del lote. Una Muestra marcada inutilizable (D-46) y su Estudio no avanzan."""
    estudios = set()
    for muestra in queries.muestras_de_lote(lote):
        if muestra.fecha_inutilizable is not None:
            continue
        _transicionar_muestra(id_muestra=muestra.pk, estado_esperado=muestra_desde, destino=muestra_hasta)
        estudios.add(muestra.id_turno.id_estudio_id)
    for id_estudio in sorted(estudios):
        estudio = estudios_services.obtener_estudio(id_estudio)
        if estudio.estado == estudio_desde:
            estudios_services._transicionar_estudio(id_estudio=id_estudio, estado_esperado=estudio_desde,
                                                    destino=estudio_hasta)
        elif estudio.estado != estudio_hasta:
            logger.warning("Estudio %s en estado inesperado al %s el lote %s.", id_estudio, motivo, lote.pk)
    lote.localizacion = muestra_hasta
    lote.save(update_fields=["localizacion", "fecha_actualizacion"])
    _registrar_estado_lote(lote)


def _pasar_lote_a_en_viaje(lote) -> None:
    """D-24 / D-44: el lote sale hacia la Facility (E12 → E13). El llamador bloquea el lote."""
    _mover_lote(lote, muestra_desde=Muestra.EstadoLogistico.RECIBIDA, muestra_hasta=EN_VIAJE,
                estudio_desde=EstadoEstudio.LISTO_PARA_RETIRAR, estudio_hasta=EstadoEstudio.EN_VIAJE,
                motivo="retirar")


def actualizar_retiro_fedex(*, id_lote: int, cliente=None) -> str:
    """Consulta FedEx fuera de la transacción y aplica la transición solo si sigue pendiente (D-24)."""
    lote = _lote(id_lote)
    if not lote.id_retiro_fedex or _salio_del_laboratorio(lote):
        return lote.localizacion
    estado = (cliente or obtener_cliente("fedex")).consultar_estado(lote.id_retiro_fedex)
    if estado.estado != ESTADO_RETIRADO:
        return estado.estado
    with transaction.atomic():
        lote = _lote(id_lote, bloquear=True)
        if not lote.id_retiro_fedex or _salio_del_laboratorio(lote):
            return lote.localizacion
        _pasar_lote_a_en_viaje(lote)
    return estado.estado


def verificar_puede_tener_orden(transportista, fecha) -> None:
    """Una Orden por día (O34) y, como máximo, una sin cerrar por Transportista (D-53)."""
    from .models import OrdenDelDia
    if OrdenDelDia.objects.filter(id_usuario=transportista, fecha=fecha).exists():
        raise TransicionInvalida("Ya existe una Orden del día para esa fecha.")
    if queries.ordenes_sin_cerrar(transportista).exists():
        raise TransicionInvalida("El transportista ya tiene una orden sin cerrar.")


@transaction.atomic
def _persistir_orden_del_dia(*, transportista, fecha, centros, optimizacion_simulada=None, orden_por_cercania=False):
    """O34 / ESC-19: crea la Orden con los Centros en el orden dado. Queda fija desde las 00:00 de su día (D-49);
    antes la puede ajustar el Administrativo. La validan sus llamadores (comando `cargar_orden_del_dia`, armado del
    próximo día hábil y seed)."""
    from django.db import IntegrityError
    from .models import OrdenDelDia, Recorre
    verificar_puede_tener_orden(transportista, fecha)
    try:
        with transaction.atomic():      # dos pedidos simultáneos: la restricción única decide (409, no 500)
            orden = OrdenDelDia.objects.create(id_usuario=transportista, fecha=fecha,
                                               optimizacion_simulada=optimizacion_simulada,
                                               orden_por_cercania=orden_por_cercania)
    except IntegrityError as exc:
        verificar_puede_tener_orden(transportista, fecha)    # informa cuál de las dos restricciones fue
        raise TransicionInvalida("Ya existe una Orden del día para esa fecha.") from exc
    Recorre.objects.bulk_create([
        Recorre(id_orden_del_dia=orden, id_centro_de_extraccion=centro, posicion=posicion)
        for posicion, centro in enumerate(centros, start=1)
    ])
    return orden


class CentrosSinCoordenadas(TransicionInvalida):
    """D-51: hay Muestras para retirar, pero ningún Centro de la provincia tiene coordenadas para la API."""

    def __init__(self, centros: list[str]):
        super().__init__("Los centros con muestras para retirar no tienen coordenadas: cargalas en Centros.")
        self.centros = centros


def generar_orden_del_dia_de_provincia(*, id_provincia: int, fecha: date):
    """D-49/D-51: la Orden del día del Transportista de la provincia con los Centros que tienen Muestras para
    retirar, en el orden que devuelve la API de Recorridos (origen y destino: el laboratorio central). Mismas reglas
    que el comando: lunes a viernes, sin feriados, una sola Orden por día.

    D-51 (P-75 provisorio): un Centro sin coordenadas no entra en la Orden y se informa para que el Administrativo
    se las cargue; sin ningún Centro con coordenadas no se arma. La API se llama fuera de toda transacción y, si
    falla, el error de integración sube sin crear la Orden: no hay orden de respaldo."""
    from extracciones import calendario
    from extracciones import queries as extracciones_queries
    from extracciones.models import Provincia
    provincia = Provincia.objects.select_related("id_usuario").filter(pk=id_provincia).first()
    if provincia is None:
        raise RecursoNoEncontrado("Provincia inexistente.")
    if provincia.id_usuario is None:
        raise TransicionInvalida("La provincia no tiene un transportista asignado.")
    if fecha < timezone.localdate():
        raise TransicionInvalida("La Orden del día se genera para hoy o un día posterior.")
    if fecha.weekday() >= 5:
        raise TransicionInvalida("La Orden del día se emite de lunes a viernes.")
    calendario.preparar(fecha)
    if calendario.es_feriado(fecha, consultar=False):
        raise TransicionInvalida("La Orden del día no se emite en feriados.")
    verificar_puede_tener_orden(provincia.id_usuario, fecha)    # antes de llamar a la API de Recorridos
    # Solo los Centros con Muestras Listo para retirar (incluye desactivados, D-48).
    candidatos = list(extracciones_queries.centros_con_muestras_por_retirar(provincia.pk))
    if not candidatos:
        raise TransicionInvalida("No hay muestras listas para retirar en la provincia.")
    con_punto = [c for c in candidatos if c.lat is not None and c.lon is not None]
    sin_coordenadas = sorted(c.etiqueta for c in candidatos if c.lat is None or c.lon is None)
    if not con_punto:
        raise CentrosSinCoordenadas(sin_coordenadas)
    from django.conf import settings
    laboratorio = Coordenada(*settings.LABORATORIO_CENTRAL)
    ids_ordenados, simulado = optimizar_paradas_para_orden(centros=con_punto, origen=laboratorio,
                                                           destino=laboratorio)
    por_id = {c.pk: c for c in con_punto}
    centros = [por_id[pk] for pk in ids_ordenados]
    orden = _persistir_orden_del_dia(transportista=provincia.id_usuario, fecha=fecha, centros=centros,
                                     optimizacion_simulada=simulado, orden_por_cercania=False)
    return {"orden": orden, "paradas": len(centros), "transportista": provincia.id_usuario.nombre_completo,
            "sin_coordenadas": sin_coordenadas}


# ---------------------------------------------------------------- D-49: Órdenes del próximo día hábil
LARGO_MINIMO_MOTIVO = 10        # CT: el motivo tiene que explicar algo


def proximo_dia_habil(desde: date) -> date:
    """D-49: primer día posterior a `desde` de lunes a viernes que no sea feriado oficial (D-42). Prepara el
    calendario antes de consultar (fuera de cualquier transacción)."""
    from datetime import timedelta
    from extracciones import calendario
    candidatos = [desde + timedelta(days=n) for n in range(1, 15)]
    calendario.preparar(*candidatos)
    for dia in candidatos:
        if dia.weekday() < 5 and not calendario.es_feriado(dia, consultar=False):
            return dia
    raise TransicionInvalida("No se encontró un día hábil en las próximas dos semanas.")


def armar_ordenes_del_proximo_dia_habil(*, hoy: date | None = None) -> dict:
    """D-49/D-51: arma, por Provincia con Transportista, la Orden del próximo día hábil con los Centros que tienen
    Muestras para retirar, ordenados por la API de Recorridos. Idempotente: una Orden ya armada, un Transportista con
    una Orden sin cerrar (D-53), una Provincia sin Muestras, Centros sin coordenadas o una falla de la API se informan por Provincia y no cortan a las demás; el
    Administrativo reintenta con el mismo botón."""
    from extracciones.models import Provincia
    from .models import OrdenDelDia
    fecha = proximo_dia_habil(hoy or timezone.localdate())
    resultados = []
    for provincia in Provincia.objects.exclude(id_usuario=None).select_related("id_usuario").order_by("nombre"):
        resultado = {"provincia": provincia.nombre, "armada": False, "paradas": 0, "centros_sin_coordenadas": []}
        existente = OrdenDelDia.objects.filter(id_usuario=provincia.id_usuario, fecha=fecha).first()
        if existente is not None:
            detalle = "ya estaba armada" if existente.cerrado_en is None else "la orden de ese día ya está cerrada"
            resultados.append({**resultado, "detalle": detalle})
            continue
        try:
            armada = generar_orden_del_dia_de_provincia(id_provincia=provincia.pk, fecha=fecha)
            detalle = f"{armada['paradas']} centro(s)"
            if armada["sin_coordenadas"]:
                detalle += f"; sin coordenadas, no incluidos: {len(armada['sin_coordenadas'])}"
            resultados.append({**resultado, "armada": True, "paradas": armada["paradas"], "detalle": detalle,
                               "centros_sin_coordenadas": armada["sin_coordenadas"]})
        except CentrosSinCoordenadas as exc:
            resultados.append({**resultado, "detalle": str(exc).rstrip("."), "centros_sin_coordenadas": exc.centros})
        except TransicionInvalida as exc:
            resultados.append({**resultado, "detalle": str(exc).rstrip(".")})
        except ErrorDeIntegracion:
            logger.exception("Falló la API de Recorridos al armar la Orden de %s.", provincia.nombre)
            resultados.append({**resultado, "detalle": "no se pudo consultar el servicio de recorridos; "
                                                       "volvé a intentarlo en unos minutos"})
    return {"fecha": fecha, "provincias": resultados}


def armar_ordenes_del_dia(*, actor) -> dict:
    """D-49: el Administrativo arma desde la pestaña las Órdenes que falten para el próximo día hábil."""
    requiere_rol(actor, ADMINISTRATIVO)
    return armar_ordenes_del_proximo_dia_habil()


def _paradas_de(orden) -> list[dict]:
    return [{"posicion": r.posicion, "id_centro": r.id_centro_de_extraccion_id,
             "centro": r.id_centro_de_extraccion.etiqueta}
            for r in orden.recorre_set.select_related("id_centro_de_extraccion").order_by("posicion")]


def _resumen_sin_cerrar(transportista, hoy):
    """D-53: la Orden sin cerrar del Transportista (de cualquier fecha) y si todavía tiene Muestras en transporte."""
    orden = queries.ordenes_sin_cerrar(transportista).first()
    if orden is None:
        return None
    return {"id_orden": orden.id_orden, "fecha": orden.fecha, "iniciada": orden.fecha <= hoy,
            "centros": [p["centro"] for p in _paradas_de(orden)],
            "muestras_en_transporte": queries.muestras_en_transporte_de(transportista).count()}


def ordenes_para_revisar(*, actor, fecha: date | None = None) -> dict:
    """D-49: Órdenes del próximo día hábil (o de `fecha`) por Provincia con Transportista, con sus paradas, si se
    pueden editar (hasta el día anterior), los cambios registrados y los Centros que se pueden agregar."""
    from extracciones import queries as extracciones_queries
    from extracciones.models import Provincia
    from .models import OrdenDelDia
    requiere_rol(actor, ADMINISTRATIVO)
    hoy = timezone.localdate()
    fecha = fecha or proximo_dia_habil(hoy)
    provincias = []
    for provincia in Provincia.objects.exclude(id_usuario=None).select_related("id_usuario__id_persona") \
            .order_by("nombre"):
        orden = (OrdenDelDia.objects.filter(id_usuario=provincia.id_usuario, fecha=fecha)
                 .prefetch_related("cambios__id_usuario__id_persona").first())
        def con_datos(centro):
            return {"id_centro": centro.id_centro, "centro": centro.etiqueta, "lat": centro.lat, "lon": centro.lon,
                    "muestras_para_retirar": queries.muestras_para_retirar(centro.id_centro).count()}

        disponibles = [con_datos(c) for c in extracciones_queries.centros_para_orden_del_dia(provincia.pk)]
        detalle = None
        if orden is not None:
            paradas = [{"posicion": r.posicion, **con_datos(r.id_centro_de_extraccion)}
                       for r in orden.recorre_set.select_related("id_centro_de_extraccion").order_by("posicion")]
            detalle = {
                "id_orden": orden.id_orden, "paradas": paradas,
                "editable": orden.fecha > hoy and orden.cerrado_en is None, "cerrado_en": orden.cerrado_en,
                "ajustada": _ajustada(orden.cambios.all()),
                "orden_por_cercania": orden.orden_por_cercania,
                "optimizacion_simulada": orden.optimizacion_simulada,
                "cambios": [{"fecha": c.fecha_creacion, "usuario": c.id_usuario.nombre_completo, "motivo": c.motivo,
                             "antes": c.antes, "despues": c.despues} for c in orden.cambios.all()],
            }
        provincias.append({"id_provincia": provincia.pk, "provincia": provincia.nombre,
                           "transportista": provincia.id_usuario.nombre_completo, "orden": detalle,
                           "orden_abierta": _resumen_sin_cerrar(provincia.id_usuario, hoy),
                           "centros_disponibles": disponibles})
    from django.conf import settings
    return {"fecha": fecha, "editable": fecha > hoy, "provincias": provincias,
            "laboratorio_lat": settings.LABORATORIO_CENTRAL[0], "laboratorio_lon": settings.LABORATORIO_CENTRAL[1]}


@transaction.atomic
def editar_orden_del_dia(*, actor, id_orden: int, centros: list[int], motivo: str):
    """D-49: el Administrativo reordena, quita o agrega Centros de la Provincia en una Orden todavía no fija, con
    motivo obligatorio. Queda registrado (CambioOrdenDelDia). El Transportista no edita (ESC-19)."""
    from extracciones import queries as extracciones_queries
    from .models import CambioOrdenDelDia, OrdenDelDia, Recorre
    requiere_rol(actor, ADMINISTRATIVO)
    orden = OrdenDelDia.objects.select_for_update().filter(pk=id_orden).first()
    if orden is None:
        raise RecursoNoEncontrado("Orden del día inexistente.")
    if orden.cerrado_en is not None:
        raise TransicionInvalida("La orden ya está cerrada.")
    if orden.fecha <= timezone.localdate():
        raise TransicionInvalida("La Orden del día ya está fija: solo se editan las de días siguientes.")
    motivo = (motivo or "").strip()
    if len(motivo) < LARGO_MINIMO_MOTIVO:
        raise DatosInvalidos(f"Explicá el motivo del cambio (al menos {LARGO_MINIMO_MOTIVO} caracteres).")
    if not centros:
        raise DatosInvalidos("La Orden del día necesita al menos una parada.")
    if len(set(centros)) != len(centros):
        raise DatosInvalidos("Un centro no puede repetirse en la Orden del día.")
    provincia = orden.id_usuario.provincias_cubiertas.first()
    validos = {c.id_centro: c for c in extracciones_queries.centros_para_orden_del_dia(provincia.pk)} \
        if provincia else {}
    if any(pk not in validos for pk in centros):
        # Regla de dominio (D-49/D-48, P-73): 400 según CT-O1; lo estructural (vacía, repetidos, sin cambios) va 422.
        raise ErrorDeDominio("Hay centros que no son de la provincia del transportista o que están desactivados "
                             "sin muestras para retirar.")
    sin_punto = [validos[pk].etiqueta for pk in centros
                 if validos[pk].lat is None or validos[pk].lon is None]
    if sin_punto:
        # D-51 (P-75 provisorio): el Transportista no ve Centros sin coordenadas; primero se cargan en Centros.
        raise ErrorDeDominio("Cargá las coordenadas del centro antes de agregarlo a la Orden: "
                             + ", ".join(sin_punto) + ".")
    antes = _paradas_de(orden)
    if [p["id_centro"] for p in antes] == list(centros):
        raise DatosInvalidos("No hay cambios para guardar.")
    Recorre.objects.filter(id_orden_del_dia=orden).delete()
    Recorre.objects.bulk_create([Recorre(id_orden_del_dia=orden, id_centro_de_extraccion=validos[pk], posicion=n)
                                 for n, pk in enumerate(centros, start=1)])
    CambioOrdenDelDia.objects.create(id_orden=orden, id_usuario=actor, motivo=motivo, antes=antes,
                                     despues=_paradas_de(orden))
    orden.save(update_fields=["fecha_actualizacion"])
    return orden


@transaction.atomic
def reoptimizar_orden_del_dia(*, actor, id_orden: int):
    """D-49/D-51: reordena los centros actuales de la Orden consultando la API de Optimización de Recorrido.

    Útil si el Administrativo editó la Orden manualmente y quiere volver a la propuesta óptima.
    Toma los centros que ya están en la Orden (los que se agregaron/quedaron tras ediciones previas),
    los reordena con el servicio de recorridos y registra el cambio con motivo automático."""
    from django.conf import settings
    from .models import CambioOrdenDelDia, OrdenDelDia, Recorre
    requiere_rol(actor, ADMINISTRATIVO)
    orden = OrdenDelDia.objects.select_for_update().filter(pk=id_orden).first()
    if orden is None:
        raise RecursoNoEncontrado("Orden del día inexistente.")
    if orden.cerrado_en is not None:
        raise TransicionInvalida("La orden ya está cerrada.")
    if orden.fecha <= timezone.localdate():
        raise TransicionInvalida("La Orden del día ya está fija: solo se editan las de días siguientes.")

    # 1. Tomar los centros actuales de la orden (los que el administrativo dejó, en el orden que sea)
    centros_actuales = [r.id_centro_de_extraccion for r in
                        orden.recorre_set.select_related("id_centro_de_extraccion").order_by("posicion")]
    if not centros_actuales:
        raise DatosInvalidos("La orden no tiene centros para reoptimizar.")

    # 2. Llamar a la API de optimización con esos centros + laboratorio como origen y destino
    laboratorio = Coordenada(*settings.LABORATORIO_CENTRAL)
    ids_ordenados, simulado = optimizar_paradas_para_orden(
        centros=centros_actuales, origen=laboratorio, destino=laboratorio
    )

    # 3. Persistir el nuevo orden (mismo patrón que editar_orden_del_dia)
    antes = _paradas_de(orden)
    if [p["id_centro"] for p in antes] == ids_ordenados:
        # Ya coincide con la optimización del servicio: no hay cambios que persistir.
        # Se devuelve la orden igual para que el frontend informe al usuario.
        return orden

    Recorre.objects.filter(id_orden_del_dia=orden).delete()
    por_id = {c.pk: c for c in centros_actuales}
    Recorre.objects.bulk_create([
        Recorre(id_orden_del_dia=orden, id_centro_de_extraccion=por_id[pk], posicion=n)
        for n, pk in enumerate(ids_ordenados, start=1)
    ])

    # 4. Registrar el cambio con motivo automático
    motivo = "Reoptimización automática vía API de Recorridos"
    CambioOrdenDelDia.objects.create(
        id_orden=orden, id_usuario=actor, motivo=motivo,
        antes=antes, despues=_paradas_de(orden)
    )
    orden.optimizacion_simulada = simulado
    orden.orden_por_cercania = False
    orden.save(update_fields=["fecha_actualizacion", "optimizacion_simulada", "orden_por_cercania"])
    return orden


@transaction.atomic
def cerrar_orden_del_dia(*, actor, id_orden: int, motivo: str) -> None:
    """D-53 (del proyecto, no del PO): el Administrativo cierra una Orden iniciada o cancela una futura, con motivo
    registrado. Con Muestras en transporte no: primero el Transportista registra la llegada."""
    from .models import CambioOrdenDelDia, OrdenDelDia
    requiere_rol(actor, ADMINISTRATIVO)
    orden = OrdenDelDia.objects.select_for_update().filter(pk=id_orden).first()
    if orden is None:
        raise RecursoNoEncontrado("Orden del día inexistente.")
    if orden.cerrado_en is not None:
        raise TransicionInvalida("La orden ya está cerrada.")
    motivo = (motivo or "").strip()
    if len(motivo) < LARGO_MINIMO_MOTIVO:
        raise DatosInvalidos(f"Explicá el motivo del cierre (al menos {LARGO_MINIMO_MOTIVO} caracteres).")
    if queries.muestras_en_transporte_de(orden.id_usuario).exists():
        raise TransicionInvalida("La orden tiene muestras en transporte; no se puede cerrar o cancelar hasta que "
                                 "se registre la llegada.")
    CambioOrdenDelDia.objects.create(id_orden=orden, id_usuario=actor, motivo=motivo, antes=_paradas_de(orden),
                                     despues=[])
    orden.cerrado_en = timezone.now()
    orden.save(update_fields=["cerrado_en", "fecha_actualizacion"])


def consultar_retiros_fedex() -> dict:
    """D-24: consulta los retiros pendientes; un lote con error no impide consultar los demás (como el comando)."""
    retirados = errores = 0
    for lote in queries.lotes_con_retiro_pendiente():
        try:
            if actualizar_retiro_fedex(id_lote=lote.pk) == ESTADO_RETIRADO:
                retirados += 1
        except Exception:
            errores += 1
            logger.exception("Error al consultar el retiro FedEx del lote %s.", lote.pk)
    return {"retirados": retirados, "errores": errores}


def reintentar_autorizaciones_ministerio() -> int:
    """D-17 / zona 17: reintenta la Autorización de los lotes en condiciones de envío que no la tienen."""
    pendientes = list(queries.lotes_pendientes_de_autorizacion().values_list("pk", flat=True))
    _solicitar_autorizaciones(pendientes)
    return len(pendientes)


# ---------------------------------------------------------------- Facility de secuenciación (D-44, P-03 provisorio)
@transaction.atomic
def marcar_lote_en_viaje(*, actor, id_lote: int):
    """D-44: el Administrativo registra que FedEx retiró el lote (lo mismo que hace el comando cuando FedEx informa
    el retiro, D-24), sin consultar al proveedor. Exige un retiro programado."""
    requiere_rol(actor, ADMINISTRATIVO)
    lote = _lote(id_lote, bloquear=True)
    if not lote.id_retiro_fedex:
        raise TransicionInvalida("El lote necesita un retiro de FedEx programado.")
    if _salio_del_laboratorio(lote):
        raise TransicionInvalida("El lote ya salió hacia la Facility de secuenciación.")
    _pasar_lote_a_en_viaje(lote)
    return _lote_para_salida(lote.pk)


@transaction.atomic
def marcar_lote_en_secuenciacion(*, actor, id_lote: int):
    """D-44 (P-03 provisorio): el Administrativo registra que la Facility empezó a procesar el lote (E13 → E14)."""
    requiere_rol(actor, ADMINISTRATIVO)
    lote = _lote(id_lote, bloquear=True)
    if lote.localizacion != EN_VIAJE:
        raise TransicionInvalida("Solo se pasa a secuenciación un lote que está en viaje.")
    _mover_lote(lote, muestra_desde=EN_VIAJE, muestra_hasta=Muestra.EstadoLogistico.PROCESANDO_FACILITY,
                estudio_desde=EstadoEstudio.EN_VIAJE, estudio_hasta=EstadoEstudio.PROCESANDO,
                motivo="pasar a secuenciación")
    return _lote_para_salida(lote.pk)


def estudios_de_lote(*, actor, id_lote: int):
    """D-44: Estudios del lote con lo necesario para registrar la entrega de la Facility. Sin datos clínicos."""
    requiere_rol(actor, ADMINISTRATIVO)
    lote = _lote(id_lote)
    return list(queries.muestras_de_lote_con_estudio(lote))


def _lote_en_secuenciacion_de(id_estudio):
    """El Estudio y su Muestra vigente dentro de un lote en secuenciación, o 404/409."""
    from estudios.models import Estudio
    if not Estudio.objects.filter(pk=id_estudio).exists():
        raise RecursoNoEncontrado("Estudio inexistente.")
    muestra = (Muestra.objects.select_related("id_sample_set")
               .filter(id_turno__id_estudio_id=id_estudio, id_sample_set__isnull=False)
               .order_by("-id_muestra").first())
    if muestra is None or muestra.id_sample_set.localizacion != Muestra.EstadoLogistico.PROCESANDO_FACILITY:
        raise TransicionInvalida("El estudio no está en un lote en secuenciación.")
    if muestra.fecha_inutilizable is not None:
        raise TransicionInvalida("La muestra del estudio fue informada como inutilizable.")
    return muestra


@transaction.atomic
def registrar_datos_recibidos(*, actor, id_estudio: int):
    """D-44 / ESC-24: el Administrativo registra que llegaron los datos crudos del Estudio (E14 → E15). Delega en
    `resultados.services.recibir_datos_crudos`, que guarda el archivo y avisa a los Bioinformáticos.

    Bloquea el Estudio y después la Muestra, el mismo orden que `registrar_muestra_inutilizable`: así una Muestra
    informada inutilizable en paralelo no termina con el Estudio en Datos recibidos."""
    from estudios.models import Estudio
    from resultados.services import recibir_datos_crudos
    requiere_rol(actor, ADMINISTRATIVO)
    if Estudio.objects.select_for_update().filter(pk=id_estudio).values_list("pk", flat=True).first() is None:
        raise RecursoNoEncontrado("Estudio inexistente.")
    muestra = _lote_en_secuenciacion_de(id_estudio)
    if Muestra.objects.select_for_update().get(pk=muestra.pk).fecha_inutilizable is not None:
        raise TransicionInvalida("La muestra del estudio fue informada como inutilizable.")
    recibir_datos_crudos(id_estudio=id_estudio)
    return _muestra_para_salida(muestra.pk)


def _muestra_para_salida(id_muestra):
    return (Muestra.objects.select_related("id_turno__id_estudio")
            .prefetch_related("id_turno__id_estudio__investiga_set__id_patologia").get(pk=id_muestra))


@transaction.atomic
def registrar_muestra_inutilizable(*, actor, id_estudio: int):
    """ESC-50 / V19 con D-46 (P-17 provisorio): la Facility informa que la Muestra no sirve y el Administrativo lo
    registra. Se marca la Muestra (no es un estado), se habilita el remuestreo sin nuevo cobro y se avisa al
    Paciente y al Médico tratante (V19 pasos 2–3). El Estudio sigue en «Siendo procesado» hasta que el Paciente
    reserva: ahí pasa a Turno sacado (ESC-50 ep. 2; estado intermedio: P-14). El lote no se reabre."""
    from estudios.models import Estudio
    from extracciones.services import EVENTO_REMUESTREO
    from notificaciones.services import avisar

    requiere_rol(actor, ADMINISTRATIVO)
    estudio = Estudio.objects.select_for_update().select_related("id_paciente__id_usuario", "id_usuario").filter(
        pk=id_estudio).first()
    if estudio is None:
        raise RecursoNoEncontrado("Estudio inexistente.")
    muestra = _lote_en_secuenciacion_de(id_estudio)
    if estudio.estado != EstadoEstudio.PROCESANDO:
        raise TransicionInvalida("Solo se informa una muestra inutilizable mientras el estudio se procesa.")
    muestra = Muestra.objects.select_for_update().get(pk=muestra.pk)
    if muestra.fecha_inutilizable is not None:
        raise TransicionInvalida("La muestra del estudio fue informada como inutilizable.")
    muestra.fecha_inutilizable = timezone.now()
    muestra.save(update_fields=["fecha_inutilizable", "fecha_actualizacion"])
    from notificaciones import catalogo
    from notificaciones.services import avisar_paciente_y_medico
    asunto, mensaje = catalogo.remuestreo_inutilizable(estudio)
    # D-50: Paciente (con copia al Tutor) y Médico en pedidos separados. robust: el envío no rompe la operación.
    transaction.on_commit(lambda: avisar_paciente_y_medico(
        evento=EVENTO_REMUESTREO, estudio=estudio, asunto=asunto, mensaje=mensaje, clave=f"inutilizable-{muestra.pk}",
    ), robust=True)
    return _muestra_para_salida(muestra.pk)


def obtener_csv(*, actor, id_lote: int) -> bytes:
    requiere_rol(actor, ADMINISTRATIVO)
    lote = _lote(id_lote)
    if not lote.archivo_csv:
        raise RecursoNoEncontrado("El lote no tiene CSV.")
    with lote.archivo_csv.open("rb") as archivo:
        return archivo.read()


def obtener_autorizacion_pdf(*, actor, id_lote: int) -> bytes:
    requiere_rol(actor, ADMINISTRATIVO)
    lote = _lote(id_lote)
    if not lote.pdf_autorizacion_ministerio:
        raise RecursoNoEncontrado("El lote no tiene Autorización.")
    with lote.pdf_autorizacion_ministerio.open("rb") as archivo:
        return archivo.read()
