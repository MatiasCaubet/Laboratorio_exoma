"""Servicios del módulo resultados (fase 11, WBS t-3-9). Plan: plans/fases/11-resultados.md.

Orquestan las primitivas de `estudios.services` (estado, historial, toma y variantes) y los
adaptadores de `integraciones`. Reciben el actor, nunca el request. Pendientes visibles: P-03, P-05,
P-14, P-08, P-12, P-29, P-30, P-31, P-35, P-36 y zonas 10, 19 y 20.
"""
from __future__ import annotations

import logging
from datetime import date

from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction
from django.utils import timezone

from config.errores import (
    DatosInvalidos, ErrorDeDominio, ErrorDeIntegracion, PermisoDenegado, RecursoNoEncontrado,
    TransicionInvalida,
)
from estudios import services as estudios_services
from estudios.estados import EstadoEstudio, ResultadoEstudio
from estudios.models import Estudio, Gen, Incluye, Variante
from estudios.reglas import es_pompe_urgente
from integraciones import obtener_cliente
from notificaciones.services import avisar
from usuarios.models import Usuario
from usuarios.roles import BIOINFORMATICO, MEDICO_TRATANTE, PACIENTE
from usuarios.services import requiere_rol

from . import queries
from .models import Informe
from .pdf import generar_informe_pdf

logger = logging.getLogger("resultados")

CANAL_CORREO = "correo"
from notificaciones.catalogo import DATOS_CRUDOS as EVENTO_DATOS_CRUDOS  # noqa: E402
from notificaciones.catalogo import INFORME_DISPONIBLE as EVENTO_INFORME  # noqa: E402


def _obtener_estudio(id_estudio, *, bloquear=False):
    consulta = Estudio.objects.select_for_update() if bloquear else Estudio.objects.all()
    try:
        return consulta.get(pk=id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio inexistente.") from exc


def _rol(actor) -> str:
    return getattr(getattr(actor, "id_rol", None), "nombre", "")


def _estudio_asignado(actor, id_estudio, *, bloquear=False):
    """El Bioinformático solo opera el estudio que tomó; los demás reciben 404 (no revela existencia)."""
    requiere_rol(actor, BIOINFORMATICO)
    estudio = _obtener_estudio(id_estudio, bloquear=bloquear)
    if estudio.id_bioinformatico_id != actor.pk:
        raise RecursoNoEncontrado("Estudio inexistente.")
    return estudio


# ---------------------------------------------------------------- avisos (O41)
_avisar = avisar        # fase 09: aviso compartido en notificaciones/services.py


# ---------------------------------------------------------------- V15 / ESC-24
@transaction.atomic
def recibir_datos_crudos(*, id_estudio, cliente_facility=None):
    """El sistema asocia los datos crudos de la Facility y pasa a E15. Sin actor humano ni endpoint.

    Exige «Siendo procesado en la Facility de secuenciación»: no inventa la señal E13→E14 (P-03).
    Formato, tamaño y retención: zona 19.
    """
    estudio = _obtener_estudio(id_estudio, bloquear=True)
    if estudio.estado != EstadoEstudio.PROCESANDO:
        raise TransicionInvalida("El estudio no está siendo procesado en la Facility de secuenciación.")
    datos = (cliente_facility or obtener_cliente("facility")).entregar_datos_crudos(
        referencia_estudio=f"EST-{estudio.pk}")
    estudio.archivo_datos_crudos.save(f"estudio-{estudio.pk}.actg",
                                      ContentFile(datos.contenido_actg.encode("ascii")), save=False)
    try:
        estudio.fecha_recepcion_datos_crudos = timezone.now()
        estudio.save(update_fields=["archivo_datos_crudos", "fecha_recepcion_datos_crudos", "fecha_actualizacion"])
        estudio = estudios_services._transicionar_estudio(
            id_estudio=estudio.pk, estado_esperado=EstadoEstudio.PROCESANDO, destino=EstadoEstudio.DATOS_RECIBIDOS)
    except Exception:
        estudio.archivo_datos_crudos.delete(save=False)     # sin archivo huérfano si la transacción falla
        raise
    from notificaciones import catalogo
    bioinformaticos = list(Usuario.objects.select_related("id_persona").filter(id_rol__nombre=BIOINFORMATICO))
    asunto, mensaje = catalogo.datos_crudos(estudio)
    transaction.on_commit(lambda: _avisar(
        evento=EVENTO_DATOS_CRUDOS, usuarios=bioinformaticos, asunto=asunto, mensaje=mensaje,
        clave=f"datos-crudos-{estudio.pk}", estudio=estudio,
    ), robust=True)
    return estudio


# ---------------------------------------------------------------- V16 / ESC-25
def _pompe_urgente(estudio, hoy: date) -> bool:
    """Una fecha de nacimiento posterior a hoy es un dato inválido del alta: no rompe la bandeja."""
    try:
        return es_pompe_urgente(estudio, fecha_referencia=hoy)
    except ValueError:
        logger.warning("Fecha de nacimiento inválida en el estudio %s.", estudio.pk)
        return False


def bandeja(*, actor, hoy: date | None = None):
    """Pompe urgente primero (D-08, E19 A4); después por recepción de datos crudos (CT).
    La edad se evalúa a la fecha de la consulta (CT; momento pendiente, zona 10)."""
    requiere_rol(actor, BIOINFORMATICO)
    hoy = hoy or timezone.localdate()
    estudios = list(queries.disponibles_para_tomar())
    for estudio in estudios:
        estudio.pompe_urgente = _pompe_urgente(estudio, hoy)
    ahora = timezone.now()
    return sorted(estudios, key=lambda e: (not e.pompe_urgente, e.fecha_recepcion_datos_crudos is None,
                                           e.fecha_recepcion_datos_crudos or ahora, e.id_estudio))


def estudios_en_analisis(*, actor, hoy: date | None = None):
    requiere_rol(actor, BIOINFORMATICO)
    hoy = hoy or timezone.localdate()
    estudios = list(queries.en_analisis_de(actor))
    for estudio in estudios:
        estudio.pompe_urgente = _pompe_urgente(estudio, hoy)
    return estudios


def tomar(*, actor, id_estudio):
    """V16 pasos 3–4, S06 I1: toma exclusiva (select_for_update en estudios.services)."""
    return estudios_services.tomar_estudio(actor=actor, id_estudio=id_estudio)


def detalle_estudio(*, actor, id_estudio):
    estudio = _estudio_asignado(actor, id_estudio)
    estudio = queries.estudio_completo(estudio.pk)
    return {
        "estudio": estudio,
        "genes": list(queries.genes_incluidos(estudio)),
        "variantes": list(queries.variantes_registradas(estudio)),
    }


def obtener_datos_crudos(*, actor, id_estudio) -> bytes:
    """S06 I4: el Bioinformático asignado recupera los datos crudos del estudio."""
    estudio = _estudio_asignado(actor, id_estudio)
    if not estudio.archivo_datos_crudos:
        raise RecursoNoEncontrado("El estudio no tiene datos crudos.")
    with estudio.archivo_datos_crudos.open("rb") as archivo:
        return archivo.read()


# ---------------------------------------------------------------- V17 / ESC-26
def _gen_incluido(estudio, gen: str) -> Gen:
    incluye = Incluye.objects.select_related("id_gen").filter(id_estudio=estudio, id_gen__nombre__iexact=gen).first()
    if incluye is None:
        raise ErrorDeDominio("El gen no está incluido en el estudio.")
    return incluye.id_gen


def variantes_disponibles(*, actor, id_estudio, gen: str, limite: int, desplazamiento: int, cliente_apigen=None):
    """S12 I5 / V17 pasos 1–3: la API bioinformática informa las variantes del gen."""
    estudio = _estudio_asignado(actor, id_estudio)
    if estudio.estado != EstadoEstudio.EN_ANALISIS:
        raise TransicionInvalida("El estudio no está en análisis.")
    gen_incluido = _gen_incluido(estudio, gen)
    return (cliente_apigen or obtener_cliente("apigen")).variantes_por_gen(
        gen_incluido.nombre, limite=limite, desplazamiento=desplazamiento)


def registrar_variante_informada(*, actor, id_estudio, gen: str, identificador: str, cliente_apigen=None):
    """V17 pasos 4–5, S06 I11: se registra la variante y la clasificación que informa la API.

    Si Apigen no informa la variante o su clasificación, se rechaza (422): no se infiere ni se carga
    a mano (P-35, P-08).
    """
    estudio = _estudio_asignado(actor, id_estudio)
    if estudio.estado != EstadoEstudio.EN_ANALISIS:
        raise TransicionInvalida("Estudio no disponible para registrar variantes.")
    gen_incluido = _gen_incluido(estudio, gen)
    pagina = (cliente_apigen or obtener_cliente("apigen")).variantes_por_gen(
        gen_incluido.nombre, limite=1, identificador=identificador)
    informada = next((v for v in pagina.variantes if v.identificador == identificador), None)
    if informada is None:
        raise DatosInvalidos("La API bioinformática no informa esa variante para el gen.")
    if not informada.clasificacion:
        raise DatosInvalidos("La API bioinformática no informó la clasificación de la variante (pendiente P-35).")
    try:
        with transaction.atomic():
            variante, _ = Variante.objects.get_or_create(nombre=identificador, id_gen=gen_incluido)
    except IntegrityError:
        variante = Variante.objects.get(nombre=identificador, id_gen=gen_incluido)
    return estudios_services.registrar_variante(
        actor=actor, id_estudio=estudio.pk, id_variante=variante.pk, clasificacion=informada.clasificacion)


# ---------------------------------------------------------------- V18 / ESC-26 / ESC-27
def pdf_del_informe(estudio) -> bytes:
    """O39: arma el PDF del informe con los Genes incluidos, las Variantes registradas y el resultado del Estudio.
    `estudio` viene de `queries.estudio_completo` (Paciente, Médico y Patologías precargados)."""
    genes = [i.id_gen.nombre for i in queries.genes_incluidos(estudio)]
    variantes = [(r.id_variante.nombre, r.clasificacion) for r in queries.variantes_registradas(estudio)]
    return generar_informe_pdf(estudio=estudio, genes=genes, variantes=variantes, resultado=estudio.resultado or "")


@transaction.atomic
def emitir_informe(*, actor, id_estudio, resultado: str):
    """S06 I13, O38, O39, V18. El Bioinformático consigna el resultado; El sistema genera el PDF,
    lo publica y pasa a Informado. No infiere diagnóstico. Avisos después del commit (CT provisorio, P-36).
    """
    estudio = _estudio_asignado(actor, id_estudio, bloquear=True)
    if estudio.estado != EstadoEstudio.EN_ANALISIS:
        raise TransicionInvalida("El estudio no está en análisis.")
    resultado = (resultado or "").strip()
    if resultado not in ResultadoEstudio.values:
        # O38: el resultado es positivo o negativo; el sistema no lo deduce de Apigen (ESC-26/27).
        raise DatosInvalidos("El resultado debe ser Positivo o Negativo.")
    if Informe.objects.filter(id_estudio=estudio).exists():
        raise TransicionInvalida("El estudio ya tiene un informe emitido.")
    estudio.resultado = resultado
    estudio.save(update_fields=["resultado", "fecha_actualizacion"])
    completo = queries.estudio_completo(estudio.pk)
    pdf = pdf_del_informe(completo)
    informe = Informe(id_estudio=estudio)
    informe.archivo_pdf.save(f"informe-estudio-{estudio.pk}.pdf", ContentFile(pdf), save=False)
    try:
        informe.save()
        estudios_services._transicionar_estudio(
            id_estudio=estudio.pk, estado_esperado=EstadoEstudio.EN_ANALISIS, destino=EstadoEstudio.INFORMADO)
    except Exception:
        informe.archivo_pdf.delete(save=False)              # sin PDF huérfano si la transacción falla
        raise
    from notificaciones import catalogo
    from notificaciones.services import avisar_paciente_y_medico
    asunto, mensaje = catalogo.informe_disponible(estudio)
    # D-50: Paciente (con copia al Tutor) y Médico en pedidos separados. robust: el envío no rompe la operación.
    transaction.on_commit(lambda: avisar_paciente_y_medico(
        evento=EVENTO_INFORME, estudio=completo, asunto=asunto, mensaje=mensaje, clave=f"informe-{estudio.pk}",
    ), robust=True)
    return informe


# ---------------------------------------------------------------- consultas y descarga
def informados(*, actor, id_estudio=None, patologia=None, desde=None, hasta=None):
    requiere_rol(actor, BIOINFORMATICO)
    return queries.informados_de(actor, id_estudio=id_estudio, patologia=patologia, desde=desde, hasta=hasta)


def historial(*, actor):
    """ESC-28/29 y D-26: Paciente (sus estudios) o Médico tratante (los que solicitó; D-15 amplio pendiente)."""
    requiere_rol(actor, PACIENTE, MEDICO_TRATANTE)
    return queries.historial_de(actor, como_paciente=_rol(actor) == PACIENTE)


def historial_detalle(*, actor, id_estudio: int):
    """ESC-28/29 y D-26: un estudio del historial del Paciente o del Médico tratante.
    404 si no existe o no pertenece al actor (nunca 403)."""
    requiere_rol(actor, PACIENTE, MEDICO_TRATANTE)
    como_paciente = _rol(actor) == PACIENTE
    try:
        return queries.historial_de(actor, como_paciente=como_paciente).get(pk=id_estudio)
    except Estudio.DoesNotExist as exc:
        raise RecursoNoEncontrado("Estudio inexistente.") from exc


def obtener_informe_pdf(*, actor, id_estudio) -> tuple[bytes, Estudio]:
    """D-26: Paciente dueño, Médico tratante solicitante o Bioinformático asignado. Otros: 404."""
    if not getattr(actor, "is_authenticated", False):
        raise PermisoDenegado("Operación no permitida para el rol del usuario.")
    estudio = _obtener_estudio(id_estudio)
    rol = _rol(actor)
    autorizado = (
        (rol == PACIENTE and estudio.id_paciente.id_usuario_id == actor.pk)
        or (rol == MEDICO_TRATANTE and estudio.id_usuario_id == actor.pk)
        or (rol == BIOINFORMATICO and estudio.id_bioinformatico_id == actor.pk)
    )
    informe = Informe.objects.filter(id_estudio=estudio).first() if autorizado else None
    if informe is None or estudio.estado != EstadoEstudio.INFORMADO:
        raise RecursoNoEncontrado("Informe inexistente.")
    try:
        with informe.archivo_pdf.open("rb") as archivo:
            return archivo.read(), estudio
    except (FileNotFoundError, ValueError) as exc:
        # El registro existe pero el archivo no (borrado, almacenamiento mal montado o datos de demostración): se
        # informa sin romper la descarga con un 500 y queda en el log para revisión. El informe no se regenera solo.
        logger.error("Falta el archivo del informe del estudio %s (%s).", estudio.pk, informe.archivo_pdf.name)
        raise RecursoNoEncontrado("El archivo del informe no está disponible por el momento.") from exc
