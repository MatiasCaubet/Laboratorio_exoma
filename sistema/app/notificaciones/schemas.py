"""Contratos de la bandeja del Administrativo y de los Avisos internos (fase 12)."""
from datetime import datetime
from typing import Literal

from ninja import Schema

from .queries import TIPO_ESTUDIO

class GrupoBandejaOut(Schema):
    clave: str
    nombre: str
    tipo: Literal["estudio", "sample_set"]
    cantidad: int
    # true para el grupo del Ministerio: informativo, sin acción del Administrativo (P-23, ACLARACIONES §8).
    solo_lectura: bool
    ruta: str


class ElementoBandejaOut(Schema):
    """Un Estudio (presupuesto, obra social) o un Sample set (sellado, retiro, Ministerio)."""
    tipo: Literal["estudio", "sample_set"]
    id: int
    codigo: str
    detalle: str
    estado: str
    fecha: datetime

    @staticmethod
    def _es_estudio(obj):
        return obj._meta.model_name == TIPO_ESTUDIO

    @staticmethod
    def resolve_tipo(obj):
        return "estudio" if ElementoBandejaOut._es_estudio(obj) else "sample_set"

    @staticmethod
    def resolve_id(obj):
        return obj.pk

    @staticmethod
    def resolve_codigo(obj):
        prefijo = "EST" if ElementoBandejaOut._es_estudio(obj) else "SS"
        return f"{prefijo}-{obj.pk:04d}"

    @staticmethod
    def resolve_detalle(obj):
        if ElementoBandejaOut._es_estudio(obj):
            persona = obj.id_paciente.id_usuario.id_persona
            return f"{persona.apellido}, {persona.nombre}"
        return f"{obj.cantidad} muestra(s)"

    @staticmethod
    def resolve_estado(obj):
        if ElementoBandejaOut._es_estudio(obj):
            return obj.estado
        if obj.sellado:
            return "Sample set sellado"
        if obj.fecha_autorizacion_ministerio:
            return "Autorizado por el Ministerio"
        return "En condiciones de envío · pendiente de Autorización del Ministerio"

    @staticmethod
    def resolve_fecha(obj):
        return obj.fecha_creacion


class AvisoOut(Schema):
    id: int
    evento: str
    canal: str
    fecha_envio: datetime
    id_estudio: int | None
    codigo_estudio: str | None

    @staticmethod
    def resolve_id(obj):
        return obj.id_aviso

    @staticmethod
    def resolve_id_estudio(obj):
        return obj.id_estudio_id

    @staticmethod
    def resolve_codigo_estudio(obj):
        return f"EST-{obj.id_estudio_id:04d}" if obj.id_estudio_id else None
