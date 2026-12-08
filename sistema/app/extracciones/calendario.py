"""Calendario de feriados de los turnos (O30, ESC-15) y de la Orden del día (ESC-19).

Fuente (instrucción del usuario del 2026-12-07): el calendario oficial de feriados nacionales de argentina.gob.ar,
por la integración `feriados`. Decisiones del usuario del mismo día:
- Bloquean los tipos inamovible, trasladable y turístico. No bloquean los «días no laborables» (optativos) ni los
  «especiales» (feriados de algunas jurisdicciones).
- Se guarda lo último descargado de cada año (`CalendarioFeriados`) y se vuelve a consultar cada `VIGENCIA`. Si el
  sitio no responde se usa esa copia; si no hay datos del año (no publicado o nunca descargado) se permite reservar y
  queda registrado en el log.
- `DJANGO_FERIADOS` (fechas ISO separadas por coma) sigue sumando feriados a mano, p. ej. un asueto no publicado.
Las consultas al sitio se hacen fuera de las transacciones: dentro de una se usa `consultar=False`.
"""
import logging
from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from config.errores import ErrorDeDominio, IntegracionNoDisponible, IntegracionRechazada

logger = logging.getLogger("extracciones")

TIPOS_QUE_BLOQUEAN = frozenset({"inamovible", "trasladable", "turistico"})
VIGENCIA = timedelta(hours=24)           # CT: el sitio cambia pocas veces al año
ESPERA_TRAS_FALLA = timedelta(hours=1)   # CT: no insistir en cada pedido si el sitio no responde
_avisados: set[tuple[int, object]] = set()   # años sin datos ya informados en el log (una vez por copia)


def anios_consultables() -> range:
    """CT: un pedido de usuario solo dispara la descarga del año actual y el siguiente, los únicos con turnos
    posibles. Otros años usan la copia local, si existe; así nadie fuerza descargas variando el año."""
    actual = timezone.localdate().year
    return range(actual, actual + 2)


def _registro(anio: int):
    from .models import CalendarioFeriados

    return CalendarioFeriados.objects.filter(pk=anio).first()


def _hay_que_consultar(registro, ahora: datetime) -> bool:
    if registro is None:
        return True
    if registro.ultimo_intento and ahora - registro.ultimo_intento < (
            VIGENCIA if registro.actualizado_en and registro.ultimo_intento <= registro.actualizado_en
            else ESPERA_TRAS_FALLA):
        return False
    return True


def actualizar_anio(anio: int, *, forzar: bool = False):
    """Descarga el calendario del año si la copia local venció (o siempre, con `forzar`). Nunca lanza por una falla
    del sitio: la registra y conserva la copia anterior. Devuelve el registro local (o None si no hay)."""
    from .models import CalendarioFeriados
    from integraciones import obtener_cliente

    ahora = timezone.now()
    registro = _registro(anio)
    if not forzar and not _hay_que_consultar(registro, ahora):
        return registro
    try:
        resultado = obtener_cliente("feriados").calendario(anio)
    except (IntegracionNoDisponible, IntegracionRechazada):
        logger.warning("No se pudo consultar el calendario oficial de feriados %s; se usa la copia local.", anio)
        valores = {"ultimo_intento": ahora}
    else:
        if resultado.simulado and registro is not None and registro.publicado and not registro.simulado:
            # Con la integración en stub no se pisa una copia real descargada antes.
            CalendarioFeriados.objects.filter(pk=anio).update(ultimo_intento=ahora)
            return _registro(anio)
        valores = {
            "feriados": [{"fecha": f.fecha.isoformat(), "nombre": f.nombre, "tipo": f.tipo}
                         for f in resultado.feriados],
            "publicado": resultado.publicado, "simulado": resultado.simulado,
            "actualizado_en": ahora, "ultimo_intento": ahora,
        }
        if not resultado.publicado:
            # Un año todavía no publicado no borra una copia anterior (p. ej. si el sitio lo retira por un rato).
            valores = {"publicado": registro.publicado if registro else False, "ultimo_intento": ahora,
                       **({} if registro and registro.publicado else {"actualizado_en": ahora, "feriados": []})}
    try:
        with transaction.atomic():
            registro, _ = CalendarioFeriados.objects.update_or_create(pk=anio, defaults=valores)
    except IntegrityError:          # otro pedido lo creó al mismo tiempo
        registro = _registro(anio)
    return registro


def preparar(*fechas: date, todos_los_anios: bool = False) -> None:
    """Asegura la copia local de los años de esas fechas antes de abrir una transacción. Sin `todos_los_anios`
    (pedidos de usuario) solo descarga los años de `anios_consultables`; los procesos internos (ETL) lo activan."""
    ventana = anios_consultables()
    for anio in sorted({f.year for f in fechas}):
        if todos_los_anios or anio in ventana:
            actualizar_anio(anio)


def _feriados_oficiales(anio: int, *, consultar: bool):
    registro = actualizar_anio(anio) if consultar and anio in anios_consultables() else _registro(anio)
    if registro is None or not registro.publicado:
        clave = (anio, registro.ultimo_intento if registro else None)
        if clave not in _avisados:
            _avisados.add(clave)
            logger.warning("Sin calendario oficial de feriados para %s: no se bloquea ningún día por feriado.", anio)
        return {}
    return {f["fecha"]: f["nombre"] for f in registro.feriados if f.get("tipo") in TIPOS_QUE_BLOQUEAN}


def es_feriado(fecha: date, *, consultar: bool = True) -> bool:
    iso = fecha.isoformat()
    if iso in set(settings.FERIADOS):
        return True
    return iso in _feriados_oficiales(fecha.year, consultar=consultar)


def feriados_entre(desde: date, hasta: date, *, consultar: bool = True) -> list[tuple[date, str]]:
    """Feriados que bloquean turnos entre dos fechas (inclusive), con su nombre, ordenados."""
    encontrados: dict[str, str] = {}
    for anio in range(desde.year, hasta.year + 1):
        encontrados.update(_feriados_oficiales(anio, consultar=consultar))
    for iso in settings.FERIADOS:
        encontrados.setdefault(iso, "Feriado")
    resultado = []
    for iso, nombre in encontrados.items():
        try:
            dia = date.fromisoformat(iso)
        except ValueError:
            continue
        if desde <= dia <= hasta:
            resultado.append((dia, nombre))
    return sorted(resultado)


def validar_bloque_turno(fecha_hora, *, es_feriado):
    """Calendario inyectado por el servicio futuro; no asumir ausencia de feriados.
    18:00 queda bloqueado hasta definir el último bloque (modelo_datos §3).
    """
    if timezone.is_naive(fecha_hora):
        raise ErrorDeDominio("Se requiere fecha con zona horaria.")
    local = timezone.localtime(fecha_hora)
    if local.weekday() >= 5 or local.minute % 15 or local.second or local.microsecond:
        raise ErrorDeDominio("Turno fuera de día hábil o bloque de 15 minutos.")
    if local.time() == time(18):
        raise ErrorDeDominio("Último bloque horario pendiente de definición.")
    if not time(9) <= local.time() < time(18):
        raise ErrorDeDominio("Turno fuera de la franja de 9 a 18.")
    if es_feriado is None:
        raise ErrorDeDominio("Fuente de feriados pendiente de configuración.")
    resultado = es_feriado(local.date())
    if resultado is not False:
        raise ErrorDeDominio("La fecha elegida es feriado.")
