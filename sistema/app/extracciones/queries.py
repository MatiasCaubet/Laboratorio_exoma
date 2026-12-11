"""Consultas reutilizables del módulo extracciones (fase 09). Sin mutaciones."""
from django.db.models import BooleanField, Case, Count, Exists, OuterRef, Q, Subquery, Value, When
from django.utils import timezone

from estudios.models import CambioDeEstado, Estudio
from estudios.estados import EstadoEstudio
from gestion_economica.models import Autorizacion, Pago

from .models import CentroDeExtraccion, Muestra, Turno


def estudios_de_paciente(actor):
    return (Estudio.objects.filter(id_paciente__id_usuario=actor)
            .select_related("id_usuario__id_persona")
            .prefetch_related("investiga_set__id_patologia")
            .annotate(inasistencias=Count("turno", filter=Q(turno__inasistencia=True)))
            .order_by("-fecha_creacion", "-id_estudio"))


def turno_activo(estudio):
    """Turno vigente: no cancelado, sin inasistencia y sin Muestra avisada."""
    return (Turno.objects.select_related("id_centro_de_extraccion__id_provincia")
            .filter(id_estudio=estudio, cancelado=False, inasistencia=False, muestra__isnull=True)
            .order_by("-fecha_hora").first())


def ultimo_retorno_a_por_pagar(estudio):
    cambio = CambioDeEstado.objects.filter(id_estudio=estudio, estado=EstadoEstudio.POR_PAGAR).order_by("-fecha_creacion").first()
    return cambio.fecha_creacion if cambio else None


def habilitacion_vigente(estudio) -> bool:
    """D-28: un Pago habilita. Una Autorizada habilita SOLO si su cobertura es 100%.
    Con cobertura parcial no habilita por sí sola; requiere Pago del saldo.
    Tras un retorno a Por pagar por más de 5 inasistencias (D-16) solo rehabilita
    un Pago posterior: cómo sigue un estudio de obra social queda en P-10 (CT)."""
    from gestion_economica.services import porcentaje_cobertura_estudio
    pagos = Pago.objects.filter(id_estudio=estudio)
    if not CambioDeEstado.objects.filter(id_estudio=estudio, estado=EstadoEstudio.POR_PAGAR,
                                         fecha_creacion__gt=_primer_turno(estudio)).exists():
        autorizada = Autorizacion.objects.filter(id_estudio=estudio, resultado=Autorizacion.Resultado.AUTORIZADA)
        if autorizada.exists():
            pct = porcentaje_cobertura_estudio(estudio.id_estudio)
            if pct is not None and pct < 100:
                # Cobertura parcial: no habilita por sí sola.
                return pagos.exists()
        return pagos.exists() or autorizada.exists()
    return pagos.filter(fecha_creacion__gt=ultimo_retorno_a_por_pagar(estudio)).exists()


def _primer_turno(estudio):
    """Antes del primer turno, un pase a Por pagar es la elección de modalidad (no un retorno por D-16)."""
    turno = Turno.objects.filter(id_estudio=estudio).order_by("fecha_creacion").first()
    return turno.fecha_creacion if turno else timezone.now()


def ultima_muestra(estudio):
    return Muestra.objects.filter(id_turno__id_estudio=estudio).order_by("-id_muestra").first()


def cantidad_inasistencias(estudio) -> int:
    """P-10 (CT provisorio): contador por Estudio, sin reinicio."""
    return Turno.objects.filter(id_estudio=estudio, inasistencia=True).count()


def centros():
    return CentroDeExtraccion.objects.select_related("id_provincia").order_by("id_provincia__nombre", "nombre",
                                                                              "ubicacion")


def centros_activos():
    """D-48: los que se ofrecen para Turnos nuevos (mapa, disponibilidad y reserva)."""
    return centros().filter(fecha_desactivacion__isnull=True)


def centros_admin():
    """D-45/D-48: todos, con el Transportista de la Provincia (S07, D-33) y los Turnos futuros reservados."""
    futuros = Q(turno__fecha_hora__gt=timezone.now(), turno__cancelado=False)
    return (centros().select_related("id_provincia__id_usuario__id_persona")
            .annotate(turnos_futuros=Count("turno", filter=futuros)))


def _muestras_por_retirar_en(centro_ref):
    return Muestra.objects.filter(id_turno__id_centro_de_extraccion=centro_ref,
                                  estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)


def centros_con_muestras_por_retirar(id_provincia):
    """P-26 provisorio (decisión del usuario del 2026-12-09): la Orden del día armada por el sistema incluye solo los
    Centros de la Provincia con Muestras Listo para retirar; activos o no (D-48)."""
    return CentroDeExtraccion.objects.filter(id_provincia_id=id_provincia).filter(
        Exists(_muestras_por_retirar_en(OuterRef("pk"))))


def centros_para_orden_del_dia(id_provincia):
    """D-48 (P-72 provisorio), para la Orden armada a mano con el comando: activos de la Provincia y, si están
    desactivados, los que todavía tienen Muestras Listo para retirar (ESC-19). También define los Centros que el
    Administrativo puede agregar a una Orden editable (D-49). La Orden fijada no cambia (O34)."""
    pendientes = Muestra.objects.filter(id_turno__id_centro_de_extraccion=OuterRef("pk"),
                                        estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
    return (CentroDeExtraccion.objects.filter(id_provincia_id=id_provincia)
            .filter(Q(fecha_desactivacion__isnull=True) | Exists(pendientes)).order_by("nombre", "ubicacion"))


def turnos_sin_aviso(hasta):
    """Turnos activos hasta `hasta` (inclusive) todavía sin Muestra avisada, del más reciente al más antiguo."""
    return (Turno.objects.select_related("id_estudio", "id_centro_de_extraccion__id_provincia")
            .filter(fecha_hora__date__lte=hasta, cancelado=False, inasistencia=False, muestra__isnull=True,
                    id_estudio__estado=EstadoEstudio.TURNO_SACADO)
            .order_by("-fecha_hora", "-id_turno"))


def ocupados(id_centro, fecha):
    return set(Turno.objects.filter(id_centro_de_extraccion_id=id_centro, fecha_hora__date=fecha, cancelado=False)
               .values_list("fecha_hora", flat=True))


def turnos_vencidos_sin_muestra(ahora):
    return (Turno.objects.select_related("id_estudio")
            .filter(fecha_hora__lt=ahora, cancelado=False, inasistencia=False, muestra__isnull=True)
            .order_by("fecha_hora"))


def muestras_avisadas():
    """Avisos del Bot con `remuestreo` calculado en la consulta (sin N+1): el Estudio está en Listo para retirar
    y su última Muestra es insuficiente (< 2 ml, E18). Es la observación del aviso del Centro: la Muestra
    inutilizable (D-46) la informa la Facility mucho después y se ve en Envíos, no acá."""
    ultimo_volumen = Subquery(Muestra.objects.filter(id_turno__id_estudio=OuterRef("id_turno__id_estudio"))
                              .order_by("-id_muestra").values("volumen_ml")[:1])
    return (Muestra.objects.select_related("id_turno__id_estudio", "id_turno__id_centro_de_extraccion__id_provincia")
            .annotate(ultimo_volumen=ultimo_volumen)
            .annotate(remuestreo=Case(
                When(Q(id_turno__id_estudio__estado=EstadoEstudio.LISTO_PARA_RETIRAR, ultimo_volumen__lt=2),
                     then=Value(True)),
                default=Value(False), output_field=BooleanField()))
            .order_by("-fecha_creacion", "-id_muestra"))
