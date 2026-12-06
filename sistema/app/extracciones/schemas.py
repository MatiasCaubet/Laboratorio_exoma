"""Contratos del módulo extracciones (fase 09). Tipos reales y etiquetas N-01."""
from datetime import datetime
from decimal import Decimal

from ninja import Schema


class CentroOut(Schema):
    id_centro: int
    ubicacion: str
    provincia: str

    @staticmethod
    def resolve_provincia(obj):
        return obj.id_provincia.nombre


class TurnoOut(Schema):
    id_turno: int
    id_estudio: int
    fecha_hora: datetime
    centro: str
    cancelado: bool

    @staticmethod
    def resolve_id_estudio(obj):
        return obj.id_estudio_id

    @staticmethod
    def resolve_centro(obj):
        centro = obj.id_centro_de_extraccion
        return f"{centro.ubicacion} ({centro.id_provincia.nombre})"


class EstudioTurnoOut(Schema):
    id_estudio: int
    estado: str
    patologias: list[str]
    medico_tratante: str | None = None
    habilitado: bool
    motivo: str
    inasistencias: int
    remuestreo: bool
    turno_activo: TurnoOut | None
    habilitacion_economica: bool = False


class ReservaIn(Schema):
    id_centro: int
    fecha_hora: datetime


class AvisoMuestraOut(Schema):
    """CT (maqueta Admin_Muestras): aviso del Bot recibido por El sistema (V09). Volumen: P-02."""

    id_muestra: int
    recibido: datetime
    estudio: str
    centro: str
    provincia: str
    volumen_ml: Decimal | None
    insuficiente: bool | None
    estado_logistico: str
    remuestreo: bool

    @staticmethod
    def resolve_recibido(obj):
        return obj.fecha_creacion

    @staticmethod
    def resolve_estudio(obj):
        return f"EST-{obj.id_turno.id_estudio_id:04d}"

    @staticmethod
    def resolve_centro(obj):
        return obj.id_turno.id_centro_de_extraccion.ubicacion

    @staticmethod
    def resolve_provincia(obj):
        return obj.id_turno.id_centro_de_extraccion.id_provincia.nombre

    @staticmethod
    def resolve_insuficiente(obj):
        return obj.es_insuficiente
