"""Contratos del módulo logística (fase 10). Tipos reales y etiquetas N-01.
Salida por rol: el Transportista no ve ml ni datos de Pacientes (no documentado para ese actor)."""
from datetime import date, datetime
from decimal import Decimal

from zoneinfo import ZoneInfo

from ninja import Field, Schema
from pydantic import field_validator


# ---------------------------------------------------------------- Transportista
class ParadaOut(Schema):
    posicion: int
    id_centro: int
    centro: str
    muestras_para_retirar: list[int]
    recogidas: int


class OrdenDelDiaOut(Schema):
    id_orden: int
    fecha: date
    paradas: list[ParadaOut]
    en_transporte: int


class RecogidaIn(Schema):
    id_centro: int
    muestras: list[int] = Field(..., min_length=1, max_length=200)


class MuestraTransporteOut(Schema):
    id_muestra: int
    estado_logistico: str
    fecha_recogida: datetime | None = None
    fecha_llegada_central: datetime | None = None


class LoteResumenOut(Schema):
    id_sample_set: int
    cantidad: int
    estado_cantidad: str

    @staticmethod
    def resolve_cantidad(obj):
        return obj.muestras.count()


class LlegadaOut(Schema):
    recibidas: list[MuestraTransporteOut]
    lotes: list[LoteResumenOut]


# ---------------------------------------------------------------- Administrativo
class MuestraRecibidaOut(Schema):
    id_muestra: int
    estudio: str
    paciente: str
    centro: str
    transportista: str | None
    fecha_llegada_central: datetime | None
    volumen_ml: Decimal | None
    insuficiente: bool | None
    pompe_urgente: bool
    id_sample_set: int | None

    @staticmethod
    def resolve_estudio(obj):
        return f"EST-{obj.id_turno.id_estudio_id:04d}"

    @staticmethod
    def resolve_paciente(obj):
        return obj.id_turno.id_estudio.id_paciente.id_usuario.nombre_completo

    @staticmethod
    def resolve_centro(obj):
        return obj.id_turno.id_centro_de_extraccion.ubicacion

    @staticmethod
    def resolve_transportista(obj):
        return obj.id_transportista.nombre_completo if obj.id_transportista else None

    @staticmethod
    def resolve_insuficiente(obj):
        return obj.es_insuficiente

    @staticmethod
    def resolve_id_sample_set(obj):
        return obj.id_sample_set_id


class OrigenOut(Schema):
    transportista: str
    cantidad: int


class SampleSetOut(Schema):
    """Dimensiones independientes (ajuste 24): cantidad, sellado y localización."""

    id_sample_set: int
    cantidad: int
    estado_cantidad: str
    pompe_urgente: bool
    origen: list[OrigenOut]
    fecha_autorizacion_ministerio: datetime | None
    tiene_csv: bool
    sellado: bool
    fecha_hora_retiro_fedex: datetime | None
    url_retiro_fedex: str | None
    localizacion: str
    fecha_creacion: datetime

    @staticmethod
    def resolve_estado_cantidad(obj):
        return obj.estado_cantidad

    @staticmethod
    def resolve_tiene_csv(obj):
        return bool(obj.archivo_csv)


class ProgramarRetiroIn(Schema):
    """V14: día y hora entre las 9 y las 18 (hora local) y lugar (D-24). La franja se valida acá → 422."""

    fecha_hora: datetime
    lugar: str = Field(..., min_length=1, max_length=500)

    @field_validator("fecha_hora")
    @classmethod
    def _franja(cls, valor: datetime) -> datetime:
        if valor.tzinfo is None:
            raise ValueError("La fecha y hora debe indicar zona horaria.")
        local = valor.astimezone(ZoneInfo("America/Argentina/Buenos_Aires"))
        if not 9 * 60 <= local.hour * 60 + local.minute <= 18 * 60:
            raise ValueError("El retiro se programa entre las 9 y las 18.")
        return valor
