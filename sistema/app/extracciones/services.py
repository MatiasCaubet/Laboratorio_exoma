"""Servicios del módulo extracciones (fase 09, WBS t-3-7). Plan: plans/fases/09-extracciones.md.

Reciben el actor, nunca el request. Decisiones y pendientes:
- Con habilitación vigente la reserva pasa el Estudio de Por pagar / Pendiente de autorización a Turno sacado.
- D-16: más de 5 inasistencias vuelven el Estudio a Por pagar y bloquean la habilitación anterior.
- P-14 (CT): tras cancelación o inasistencia (5 o menos) el Estudio queda en Turno sacado sin turno activo.
- P-10 (CT): contador por Estudio, registro por comando de simulación. P-02/P-16 (CT): el Bot se simula por comando.
- Feriados: calendario oficial de argentina.gob.ar con copia local (D-42), en `extracciones/calendario.py`. Tutor: P-29. Muestra inutilizable: D-46 (P-17 provisorio), registrada desde logística; acá solo habilita el remuestreo.
"""
import logging
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from config.errores import DatosInvalidos, ErrorDeDominio, RecursoNoEncontrado, TransicionInvalida
from config.pdf import generar_pdf
from estudios import services as estudios_services
from estudios.estados import EstadoEstudio
from estudios.models import Estudio
from gestion_economica.services import porcentaje_cobertura_estudio
from integraciones import obtener_cliente
from notificaciones.services import avisar
from usuarios.roles import ADMINISTRATIVO, PACIENTE
from usuarios.services import requiere_rol

from . import calendario, queries
from .calendario import validar_bloque_turno  # noqa: F401  (reexportado: O30/V07)
from .integridad import _crear_muestra_avisada, _persistir_turno
from .models import Turno

logger = logging.getLogger("extracciones")
ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
PRIMER_BLOQUE, ULTIMO_BLOQUE = time(9), time(19, 45)        # CT (hasta las 20:00, 2026-12-15): último bloque, igual que validar_bloque_turno
LIMITE_INASISTENCIAS = 5                                    # D-16: más de 5 (la sexta) vuelve a Por pagar
from notificaciones.catalogo import REMUESTREO as EVENTO_REMUESTREO  # noqa: E402
DIAS_AVISOS = 90          # instrucción del usuario (2026-11-18): la vista de avisos muestra los últimos 90 días


def _estudio_propio(actor, id_estudio, *, bloquear=False):
    requiere_rol(actor, PACIENTE)
    consulta = Estudio.objects.select_for_update() if bloquear else Estudio.objects.all()
    estudio = consulta.filter(pk=id_estudio, id_paciente__id_usuario=actor).first()
    if estudio is None:
        raise RecursoNoEncontrado("Estudio inexistente.")
    return estudio


def _turno_propio(actor, id_turno, *, bloquear=False):
    requiere_rol(actor, PACIENTE)
    consulta = Turno.objects.select_for_update() if bloquear else Turno.objects.all()
    turno = (consulta.select_related("id_centro_de_extraccion__id_provincia", "id_estudio")
             .filter(pk=id_turno, id_estudio__id_paciente__id_usuario=actor).first())
    if turno is None:
        raise RecursoNoEncontrado("Turno inexistente.")
    return turno


def remuestreo_habilitado(estudio) -> bool:
    """V19: nuevo turno sin nuevo cobro cuando la última Muestra del Estudio es insuficiente (< 2 ml, ESC-43) o la
    Facility la informó inutilizable (ESC-50, D-46). El Estudio conserva su estado hasta la reserva (P-14)."""
    muestra = queries.ultima_muestra(estudio)
    if muestra is None:
        return False
    if estudio.estado == EstadoEstudio.LISTO_PARA_RETIRAR:
        return muestra.es_insuficiente is True
    return estudio.estado == EstadoEstudio.PROCESANDO and muestra.fecha_inutilizable is not None


def motivo_remuestreo(estudio) -> str | None:
    """Por qué hay remuestreo, para que el Paciente lea la causa real: «insuficiente» (ESC-43) o «inutilizable»
    (ESC-50, D-46). None si no hay remuestreo."""
    if not remuestreo_habilitado(estudio):
        return None
    return "inutilizable" if estudio.estado == EstadoEstudio.PROCESANDO else "insuficiente"


def situacion_reserva(estudio) -> tuple[bool, str]:
    """Si el Paciente puede reservar y por qué (D-16, P-14 CT, ESC-43)."""
    if queries.turno_activo(estudio) is not None:
        return False, "Ya tiene un turno activo."
    if estudio.estado in (EstadoEstudio.CREADO, EstadoEstudio.POR_PAGAR, EstadoEstudio.PENDIENTE_AUTORIZACION):
        if queries.habilitacion_vigente(estudio):
            return True, "Habilitado por pago o autorización."
        # Cobertura parcial sin pago: motivo específico.
        pct = porcentaje_cobertura_estudio(estudio.id_estudio)
        if pct is not None and pct < 100:
            return False, f"Tu obra social cubre el {format(pct.normalize(), 'f')}%. Pagá el saldo para habilitar el estudio."
        return False, "Requiere pago o autorización de la obra social."
    if estudio.estado == EstadoEstudio.TURNO_SACADO:
        return True, "Puede reservar un nuevo turno."
    if remuestreo_habilitado(estudio):
        return True, "Remuestreo: nuevo turno sin nuevo cobro."
    return False, "El estudio no admite reservas en su estado actual."


def mis_estudios(*, actor):
    requiere_rol(actor, PACIENTE)
    resultado = []
    for estudio in queries.estudios_de_paciente(actor):
        habilitado, motivo = situacion_reserva(estudio)
        causa = motivo_remuestreo(estudio)
        resultado.append({
            "id_estudio": estudio.id_estudio, "estado": estudio.estado,
            "patologias": [i.id_patologia.nombre for i in estudio.investiga_set.all()],
            "medico_tratante": estudio.id_usuario.nombre_completo,
            "habilitado": habilitado, "motivo": motivo, "inasistencias": estudio.inasistencias,
            "remuestreo": causa is not None, "motivo_remuestreo": causa,
            "turno_activo": queries.turno_activo(estudio),
            "habilitacion_economica": queries.habilitacion_vigente(estudio),
        })
    return resultado


def centros(*, actor):
    requiere_rol(actor, PACIENTE)
    return list(queries.centros_activos())


DIAS_MAXIMOS_FERIADOS = 400     # CT: el calendario del Paciente consulta a lo sumo un año y algo


def feriados(*, actor, desde: date, hasta: date):
    """O30 / V07 paso 3: feriados que bloquean turnos entre dos fechas (D-42), para el calendario del Paciente."""
    requiere_rol(actor, PACIENTE)
    if hasta < desde:
        raise DatosInvalidos("La fecha final no puede ser anterior a la inicial.")
    if (hasta - desde).days > DIAS_MAXIMOS_FERIADOS:
        raise DatosInvalidos("El rango de fechas es demasiado largo.")
    return calendario.feriados_entre(desde, hasta)


def disponibilidad(*, actor, id_centro: int, fecha: date):
    """V07 pasos 2–3 / O30: franjas libres de 15 min, lunes a viernes de 9:00 a 19:45, sin feriados (CT)."""
    requiere_rol(actor, PACIENTE)
    _validar_centro_para_turno(id_centro)
    if fecha.weekday() >= 5 or calendario.es_feriado(fecha):
        return []
    ocupados = queries.ocupados(id_centro, fecha)
    ahora = timezone.now()
    franjas, actual = [], datetime.combine(fecha, PRIMER_BLOQUE, tzinfo=ZONA)
    fin = datetime.combine(fecha, ULTIMO_BLOQUE, tzinfo=ZONA)
    while actual <= fin:
        if actual > ahora and actual not in ocupados:
            franjas.append(actual)
        actual += timedelta(minutes=15)
    return franjas


def _validar_centro_para_turno(id_centro: int, *, bloquear: bool = False):
    """D-48: un Centro desactivado no recibe Turnos nuevos; los ya reservados se conservan (P-72). Al reservar se
    bloquea la fila, así una desactivación simultánea espera y no queda un Turno nuevo en un Centro desactivado."""
    from .models import CentroDeExtraccion
    consulta = CentroDeExtraccion.objects.select_for_update() if bloquear else CentroDeExtraccion.objects
    centro = consulta.filter(pk=id_centro).first()
    if centro is None:
        raise RecursoNoEncontrado("Centro de extracción inexistente.")
    if centro.fecha_desactivacion is not None:
        raise ErrorDeDominio("Ese centro de extracción ya no da turnos nuevos. Elegí otro.")


def reservar_turno(*, actor, id_estudio: int, id_centro: int, fecha_hora: datetime):
    """ESC-15 / V07: reserva con habilitación vigente; ESC-42 nuevo turno; ESC-43 remuestreo. El calendario oficial
    de feriados se consulta antes de abrir la transacción; adentro se usa la copia local."""
    requiere_rol(actor, PACIENTE)
    if timezone.is_aware(fecha_hora) and fecha_hora > timezone.now():
        calendario.preparar(timezone.localtime(fecha_hora).date())
    return _reservar_turno(actor=actor, id_estudio=id_estudio, id_centro=id_centro, fecha_hora=fecha_hora)


@transaction.atomic
def _reservar_turno(*, actor, id_estudio: int, id_centro: int, fecha_hora: datetime):
    estudio = _estudio_propio(actor, id_estudio, bloquear=True)
    habilitado, motivo = situacion_reserva(estudio)
    if not habilitado:
        raise TransicionInvalida(motivo)
    if fecha_hora <= timezone.now():
        raise ErrorDeDominio("El turno debe ser posterior al momento actual.")
    _validar_centro_para_turno(id_centro, bloquear=True)
    turno = _persistir_turno(id_estudio=estudio.pk, id_centro=id_centro, fecha_hora=fecha_hora,
                             es_feriado=lambda dia: calendario.es_feriado(dia, consultar=False))
    if estudio.estado != EstadoEstudio.TURNO_SACADO:
        estudios_services._transicionar_estudio(id_estudio=estudio.pk, estado_esperado=estudio.estado,
                                                destino=EstadoEstudio.TURNO_SACADO)
    return Turno.objects.select_related("id_centro_de_extraccion__id_provincia").get(pk=turno.pk)


@transaction.atomic
def cancelar_turno(*, actor, id_turno: int):
    """ESC-41 / V08: sin penalidad, conserva el Pago y no cuenta como inasistencia (D-16). P-14 (CT): el
    Estudio queda en Turno sacado. Plazo mínimo de cancelación: zona 7."""
    turno = _turno_propio(actor, id_turno, bloquear=True)
    if turno.cancelado or turno.inasistencia or turno.muestra_set.exists():
        raise TransicionInvalida("El turno no está activo.")
    if turno.fecha_hora <= timezone.now():
        raise TransicionInvalida("Solo se cancela un turno futuro.")
    turno.cancelado = True
    turno.save(update_fields=["cancelado", "fecha_actualizacion"])
    return turno


def _documento(turno, titulo, lineas):
    local = timezone.localtime(turno.fecha_hora)
    centro = turno.id_centro_de_extraccion
    persona = turno.id_estudio.id_paciente.id_usuario.id_persona
    return generar_pdf([
        "GENOMIT - LABORATORIO CENTRAL DE EXOMA CLINICO", titulo, "",
        f"Estudio: EST-{turno.id_estudio_id:04d}",
        f"Paciente: {persona.apellido}, {persona.nombre} - DNI {persona.dni or '-'}",
        f"Centro de extraccion: {centro.etiqueta} ({centro.id_provincia.nombre})",
        f"Fecha y hora del turno: {local:%d/%m/%Y %H:%M}", "", *lineas,
    ])


def orden_extraccion_pdf(*, actor, id_turno: int) -> bytes:
    """ESC-16 / O31: fecha, hora y la indicación de que no hace falta preparación especial."""
    turno = _turno_propio(actor, id_turno)
    if turno.cancelado:
        raise TransicionInvalida("El turno está cancelado.")
    return _documento(turno, "Orden de extraccion", ["No requiere preparacion especial."])


def consentimiento_pdf(*, actor, id_turno: int) -> bytes:
    """ESC-16 / O32 / R-06: se imprime, se completa y se firma en papel; el sistema no lo almacena."""
    turno = _turno_propio(actor, id_turno)
    if turno.cancelado:
        raise TransicionInvalida("El turno está cancelado.")
    return _documento(turno, "Consentimiento informado", [
        "Leo y acepto la realizacion del estudio de exoma clinico.",
        "Este documento se imprime, se completa y se firma en papel (si el paciente es menor, firma el tutor).",
        "El laboratorio no almacena el consentimiento escaneado.", "",
        "Firma: ______________________   Aclaracion: ______________________   Fecha: ____/____/______",
    ])


# ---------------------------------------------------------------- sistema (comandos)
@transaction.atomic
def registrar_inasistencias(*, ahora: datetime) -> dict:
    """D-16 / ESC-42 / ESC-69 con P-10 (CT): marca los turnos vencidos sin Muestra; con más de 5 inasistencias
    del mismo Estudio, Turno sacado → Por pagar. No borra el Pago ni inventa una devolución."""
    estudios, marcados = set(), 0
    for candidato in queries.turnos_vencidos_sin_muestra(ahora):
        # Mismo orden de bloqueo que recibir_aviso_bot (Estudio y luego Turno) para evitar interbloqueos.
        Estudio.objects.select_for_update().get(pk=candidato.id_estudio_id)
        turno = Turno.objects.select_for_update().get(pk=candidato.pk)      # carrera con aviso o cancelación
        if turno.cancelado or turno.inasistencia or turno.muestra_set.exists():
            continue
        turno.inasistencia = True
        turno.save(update_fields=["inasistencia", "fecha_actualizacion"])
        estudios.add(turno.id_estudio_id)
        marcados += 1
    vuelven = []
    for id_estudio in sorted(estudios):
        estudio = Estudio.objects.select_for_update().get(pk=id_estudio)
        if (estudio.estado == EstadoEstudio.TURNO_SACADO
                and queries.cantidad_inasistencias(estudio) > LIMITE_INASISTENCIAS):
            estudios_services._transicionar_estudio(id_estudio=id_estudio, estado_esperado=EstadoEstudio.TURNO_SACADO,
                                                    destino=EstadoEstudio.POR_PAGAR)
            vuelven.append(id_estudio)
    return {"inasistencias": marcados, "vuelven_a_por_pagar": vuelven}


@transaction.atomic
def recibir_aviso_bot(*, id_turno: int, volumen_ml=None, cliente=None):
    """ESC-18 / V09 pasos 3–6 (simulado, P-16): crea la Muestra del turno (CT) y pasa Estudio y Muestra a
    Listo para retirar. Con menos de 2 ml (E18) habilita el remuestreo y avisa al Paciente y al Médico (V19)."""
    turno = Turno.objects.select_related("id_estudio").filter(pk=id_turno).first()
    if turno is None:
        raise RecursoNoEncontrado("Turno inexistente.")
    estudio = Estudio.objects.select_for_update().get(pk=turno.id_estudio_id)
    if estudio.estado != EstadoEstudio.TURNO_SACADO:
        raise TransicionInvalida("El estudio no está en Turno sacado.")
    if volumen_ml is not None and not Decimal("0") < Decimal(volumen_ml) < Decimal("10000"):
        raise DatosInvalidos("El volumen debe ser positivo y menor que 10000 ml.")
    (cliente or obtener_cliente("bot_mensajeria")).transmitir_aviso_extraccion(referencia_muestra=f"TURNO-{turno.pk}")
    muestra = _crear_muestra_avisada(id_turno=turno.pk, volumen_ml=volumen_ml)
    estudios_services._transicionar_estudio(id_estudio=estudio.pk, estado_esperado=EstadoEstudio.TURNO_SACADO,
                                            destino=EstadoEstudio.LISTO_PARA_RETIRAR)
    if muestra.es_insuficiente:
        from notificaciones import catalogo
        from notificaciones.services import avisar_paciente_y_medico
        asunto, mensaje = catalogo.remuestreo_insuficiente(estudio)
        # D-50: Paciente (con copia al Tutor) y Médico en pedidos separados. robust: el envío no rompe la operación.
        transaction.on_commit(lambda: avisar_paciente_y_medico(
            evento=EVENTO_REMUESTREO, estudio=estudio, asunto=asunto, mensaje=mensaje,
            clave=f"remuestreo-{muestra.pk}",
        ), robust=True)
    return muestra


# ---------------------------------------------------------------- Administrativo
def avisos_recibidos(*, actor):
    """CT (maqueta Admin_Muestras): Muestras avisadas por el Bot, con volumen y remuestreo. P-23."""
    requiere_rol(actor, ADMINISTRATIVO)
    desde = timezone.now() - timedelta(days=DIAS_AVISOS)
    return queries.muestras_avisadas().filter(fecha_creacion__gte=desde)


def turnos_sin_aviso(*, actor):
    """Simulación de demo (CT, P-16): turnos de hoy o anteriores, activos y sin Muestra, para registrar el aviso
    del Centro de extracción desde la pantalla. En el dominio el aviso llega del Bot, no del Administrativo."""
    from config.simulaciones import requiere_simulaciones
    requiere_simulaciones()
    requiere_rol(actor, ADMINISTRATIVO)
    return queries.turnos_sin_aviso(hasta=timezone.localdate())


def simular_aviso_centro(*, actor, id_turno: int, volumen_ml=None):
    """Simulación de demo (CT, P-16/P-02): lo mismo que el comando `simular_aviso_bot`."""
    from config.simulaciones import requiere_simulaciones
    requiere_simulaciones()
    requiere_rol(actor, ADMINISTRATIVO)
    return recibir_aviso_bot(id_turno=id_turno, volumen_ml=volumen_ml)


def aviso_para_salida(id_muestra):
    return queries.muestras_avisadas().get(pk=id_muestra)


# ---------------------------------------------------------------- Centros de extracción (D-45, P-27 provisorio)
def provincias(*, actor):
    requiere_rol(actor, ADMINISTRATIVO)
    from .models import Provincia
    return Provincia.objects.order_by("nombre")


def centros_admin(*, actor):
    requiere_rol(actor, ADMINISTRATIVO)
    return queries.centros_admin()


def _datos_de_centro(*, nombre, ubicacion, id_provincia, lat, lon):
    from .models import Provincia
    nombre, ubicacion = (nombre or "").strip(), (ubicacion or "").strip()
    if not nombre:
        raise DatosInvalidos("Indicá el nombre del centro.")
    if not ubicacion:
        raise DatosInvalidos("Indicá la dirección del centro.")
    if lat is None or lon is None:
        # D-51 (2026-12-14): todo Centro tiene su punto en el mapa; la API de Recorridos ordena la Orden del día
        # con él. Se elige a mano, sin geocodificar (D-45).
        raise DatosInvalidos("Indicá la ubicación del centro en el mapa (latitud y longitud).")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise DatosInvalidos("El punto del mapa está fuera de rango.")
    provincia = Provincia.objects.filter(pk=id_provincia).first()
    if provincia is None:
        raise DatosInvalidos("La provincia no existe.")
    return {"nombre": nombre, "ubicacion": ubicacion, "id_provincia": provincia, "lat": lat, "lon": lon}


def _validar_nombre_unico(datos, excluir=None):
    from config.errores import ConflictoDeDominio
    from .models import CentroDeExtraccion
    repetidos = CentroDeExtraccion.objects.filter(nombre__iexact=datos["nombre"], id_provincia=datos["id_provincia"])
    if excluir is not None:
        repetidos = repetidos.exclude(pk=excluir)
    if repetidos.exists():
        raise ConflictoDeDominio("Ya hay un centro con ese nombre en la provincia.")


@transaction.atomic
def crear_centro(*, actor, nombre, ubicacion, id_provincia, lat=None, lon=None):
    """D-45/D-51: alta de un Centro de extracción. Sin geocodificación: el punto del mapa es obligatorio y se elige a
    mano."""
    from .models import CentroDeExtraccion
    requiere_rol(actor, ADMINISTRATIVO)
    datos = _datos_de_centro(nombre=nombre, ubicacion=ubicacion, id_provincia=id_provincia, lat=lat, lon=lon)
    _validar_nombre_unico(datos)
    centro = CentroDeExtraccion.objects.create(**datos)
    return queries.centros_admin().get(pk=centro.pk)


@transaction.atomic
def editar_centro(*, actor, id_centro: int, nombre, ubicacion, id_provincia, lat=None, lon=None):
    """D-45: edición. Los Turnos ya reservados conservan el Centro; cambiar la provincia no los mueve."""
    from .models import CentroDeExtraccion
    requiere_rol(actor, ADMINISTRATIVO)
    centro = CentroDeExtraccion.objects.select_for_update().filter(pk=id_centro).first()
    if centro is None:
        raise RecursoNoEncontrado("Centro de extracción inexistente.")
    datos = _datos_de_centro(nombre=nombre, ubicacion=ubicacion, id_provincia=id_provincia, lat=lat, lon=lon)
    _validar_nombre_unico(datos, excluir=centro.pk)
    for campo, valor in datos.items():
        setattr(centro, campo, valor)
    centro.save()
    return queries.centros_admin().get(pk=centro.pk)


@transaction.atomic
def desactivar_centro(*, actor, id_centro: int):
    """D-48 (P-72 provisorio): deja de ofrecerse para Turnos nuevos. No borra ni cancela nada: los Turnos ya
    reservados, las Muestras pendientes de recogida y el historial se conservan (solo el Paciente cancela, V08)."""
    return _marcar_centro(actor=actor, id_centro=id_centro, activo=False)


@transaction.atomic
def reactivar_centro(*, actor, id_centro: int):
    """D-48: vuelve a ofrecerse para Turnos nuevos."""
    return _marcar_centro(actor=actor, id_centro=id_centro, activo=True)


def _marcar_centro(*, actor, id_centro: int, activo: bool):
    from .models import CentroDeExtraccion
    requiere_rol(actor, ADMINISTRATIVO)
    centro = CentroDeExtraccion.objects.select_for_update().filter(pk=id_centro).first()
    if centro is None:
        raise RecursoNoEncontrado("Centro de extracción inexistente.")
    if (centro.fecha_desactivacion is None) == activo:
        raise TransicionInvalida("El centro ya está activo." if activo else "El centro ya está desactivado.")
    centro.fecha_desactivacion = None if activo else timezone.now()
    centro.save(update_fields=["fecha_desactivacion", "fecha_actualizacion"])
    return queries.centros_admin().get(pk=centro.pk)
