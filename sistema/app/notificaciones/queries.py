"""Consultas de la bandeja del Administrativo y de los Avisos internos (fase 12, t-3-12-1 y t-3-12-3).
Sin mutaciones: la bandeja cuenta y lista según los estados vigentes y no transiciona nada (plan 12 §2).

CT: las condiciones de pertenencia a cada grupo no son estados de dominio. El catálogo de grupos, que la bandeja
sea compartida y el grupo de solo lectura del Ministerio son el criterio provisorio de P-23 del 2026-11-24
(decisión del proyecto, no del PO; ver DECISIONES.md P-23).
"""
from django.db.models import Count, Exists, OuterRef, Q, Subquery

from estudios.estados import EstadoEstudio
from estudios.models import Estudio
from gestion_economica.models import Autorizacion, Pago, Presupuesto, Solicitud, SolicitudEstado
from logistica.models import SampleSet
from logistica.queries import FILTROS_ETAPA

from .models import Aviso

TIPO_ESTUDIO = "estudio"
TIPO_SAMPLE_SET = "sample_set"


def _estudios(estado):
    return (Estudio.objects.filter(estado=estado)
            .select_related("id_paciente__id_usuario__id_persona")
            .order_by("fecha_creacion", "id_estudio"))


def _presupuesto():
    # ESC-70 ep. 2 / ESC-10: Estudio Creado sin Presupuesto emitido.
    con_presupuesto = Presupuesto.objects.filter(id_estudio=OuterRef("pk"))
    return _estudios(EstadoEstudio.CREADO).filter(~Exists(con_presupuesto))


def _autorizacion_os():
    # ESC-14 / ESC-39: Pendiente de autorización sin decisión Autorizada. Tras un Rechazo el Administrativo puede
    # registrar una nueva decisión favorable, por eso el Estudio rechazado sigue en el grupo.
    autorizada = Autorizacion.objects.filter(id_estudio=OuterRef("pk"), resultado=Autorizacion.Resultado.AUTORIZADA)
    # Con un Pago (particular tras un rechazo o un desistimiento) ya no hay decisión que registrar (D-35).
    pagado = Pago.objects.filter(id_estudio=OuterRef("pk"))
    # D-33: si la última Solicitud fue desistida, el paso siguiente es del Paciente. Sin Solicitud (flujo viejo) queda.
    ultima = Solicitud.objects.filter(referencia_externa=OuterRef("pk")).order_by("-id_solicitud").values("estado")[:1]
    return (_estudios(EstadoEstudio.PENDIENTE_AUTORIZACION).filter(~Exists(autorizada), ~Exists(pagado))
            .annotate(estado_solicitud=Subquery(ultima))
            .filter(Q(estado_solicitud__isnull=True) | ~Q(estado_solicitud=SolicitudEstado.DESISTIDA)))


def _lotes(filtro):
    return SampleSet.objects.filter(filtro).annotate(cantidad=Count("muestras")).order_by("fecha_creacion", "pk")


def _sellado():
    return _lotes(FILTROS_ETAPA["autorizado"])          # D-27: lo sella el Administrativo tras la autorización


def _retiro():
    return _lotes(FILTROS_ETAPA["sellado"])             # ESC-21 / D-24: sellado sin retiro de FedEx


def _ministerio():
    # Solo lectura: lotes en condiciones de envío esperando la Autorización del Ministerio. La integración sigue
    # siendo automática (O47, ACLARACIONES §8); la bandeja no ofrece acciones ni reintentos.
    return _lotes(FILTROS_ETAPA["pendiente_autorizacion"]).filter(fecha_listo_envio__isnull=False)


# clave → (nombre, tipo de elemento, solo lectura, ruta de la pantalla donde se resuelve, consulta)
GRUPOS = {
    "presupuesto": ("Generación de presupuesto", TIPO_ESTUDIO, False, "/admin/presupuestos", _presupuesto),
    "autorizacion_os": ("Registro de decisión de obra social", TIPO_ESTUDIO, False, "/admin/presupuestos",
                        _autorizacion_os),
    "sellado": ("Sample sets autorizados por sellar", TIPO_SAMPLE_SET, False, "/admin/envios", _sellado),
    "retiro": ("Retiro de FedEx por programar", TIPO_SAMPLE_SET, False, "/admin/envios", _retiro),
    "ministerio": ("Esperando Autorización del Ministerio", TIPO_SAMPLE_SET, True, "/admin/muestras", _ministerio),
}


def elementos_del_grupo(clave):
    return GRUPOS[clave][4]()


def resumen_bandeja():
    return [
        {"clave": clave, "nombre": nombre, "tipo": tipo, "solo_lectura": solo_lectura, "ruta": ruta,
         "cantidad": consulta().count()}
        for clave, (nombre, tipo, solo_lectura, ruta, consulta) in GRUPOS.items()
    ]


def avisos_de(usuario):
    """ESC-48 / O41 I3: cada usuario ve solo sus Avisos. Sin estado leído/no leído (no documentado; P-12)."""
    # O41/ESC-48: la lista interna muestra todos los Avisos del usuario, también los que el correo no pudo enviar
    # (es cuando más sirve); el estado se reintenta aparte (CT 2026-12-09).
    return (Aviso.objects.filter(id_usuario=usuario).exclude(estado=Aviso.Estado.REEMPLAZADO)
            .order_by("-fecha_envio", "-id_aviso"))
