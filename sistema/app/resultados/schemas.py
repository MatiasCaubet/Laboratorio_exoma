"""Contratos del módulo resultados (fase 11). Estados con la etiqueta N-01 exacta.
Salidas por rol: el Paciente no ve al Bioinformático ni los datos crudos."""
from datetime import date, datetime
from typing import Literal

from ninja import Field, Schema

from estudios.estados import EstadoEstudio


def _patologias(estudio) -> list[str]:
    return [i.id_patologia.nombre for i in estudio.investiga_set.all()]


def _nombre(usuario) -> str | None:
    return usuario.nombre_completo if usuario else None


class EstudioBandejaOut(Schema):
    id_estudio: int
    estado: str
    patologias: list[str]
    cantidad_genes: int
    solicita_hallazgos_secundarios: bool
    fecha_recepcion_datos_crudos: datetime | None
    pompe_urgente: bool

    @staticmethod
    def resolve_patologias(obj):
        return _patologias(obj)


class GenIncluidoOut(Schema):
    nombre: str
    obligatorio: bool

    @staticmethod
    def resolve_nombre(obj):
        return obj.id_gen.nombre

    @staticmethod
    def resolve_obligatorio(obj):
        from estudios.services import _ids_genes_requeridos_por_patologias
        return obj.id_gen_id in _ids_genes_requeridos_por_patologias(obj.id_estudio)


class VarianteRegistradaOut(Schema):
    id_variante: int
    gen: str
    identificador: str
    clasificacion: str

    @staticmethod
    def resolve_id_variante(obj):
        return obj.id_variante_id

    @staticmethod
    def resolve_gen(obj):
        return obj.id_variante.id_gen.nombre

    @staticmethod
    def resolve_identificador(obj):
        return obj.id_variante.nombre


class DetalleEstudioOut(Schema):
    id_estudio: int
    estado: str
    paciente: str
    medico_tratante: str | None
    patologias: list[str]
    solicita_hallazgos_secundarios: bool
    fecha_recepcion_datos_crudos: datetime | None
    tiene_datos_crudos: bool
    genes: list[GenIncluidoOut]
    variantes: list[VarianteRegistradaOut]


class VarianteDisponibleOut(Schema):
    identificador: str
    hgvs_c: str | None
    proteina: str | None
    clasificacion: str | None


class VariantesDisponiblesOut(Schema):
    gen: str
    variantes: list[VarianteDisponibleOut]
    total: int | None
    limite: int
    desplazamiento: int
    simulado: bool


class RegistrarVarianteIn(Schema):
    gen: str = Field(..., min_length=1, max_length=30)
    identificador: str = Field(..., min_length=3, max_length=255)


class EmitirInformeIn(Schema):
    # O38 y Modelo conceptual v1.1 (entidad 10): mismos valores que estudios.estados.ResultadoEstudio.
    resultado: Literal["Positivo", "Negativo"]


class InformeOut(Schema):
    id_informe: int
    id_estudio: int
    fecha_publicacion: datetime

    @staticmethod
    def resolve_id_estudio(obj):
        return obj.id_estudio_id


class InformadoOut(Schema):
    id_estudio: int
    patologias: list[str]
    cantidad_genes: int
    cantidad_variantes: int
    resultado: str | None
    fecha_publicacion: datetime | None = Field(None, alias="fecha_informe")

    @staticmethod
    def resolve_patologias(obj):
        return _patologias(obj)


class HistorialOut(Schema):
    """Vista del Paciente y del Médico tratante solicitante: sin Bioinformático ni datos crudos."""

    id_estudio: int
    estado: str
    patologias: list[str]
    medico_tratante: str | None
    fecha_creacion: datetime
    informe_disponible: bool
    habilitado: bool        # derivado: habilitación económica vigente (D-28/D-38), no es un estado
    fecha_publicacion: datetime | None = Field(None, alias="fecha_informe")

    @staticmethod
    def resolve_patologias(obj):
        return _patologias(obj)

    @staticmethod
    def resolve_habilitado(obj):
        from extracciones.queries import habilitacion_vigente
        return habilitacion_vigente(obj)

    @staticmethod
    def resolve_medico_tratante(obj):
        return _nombre(obj.id_usuario)

    @staticmethod
    def resolve_informe_disponible(obj):
        return obj.fecha_informe is not None and obj.estado == EstadoEstudio.INFORMADO


class FiltrosInformados(Schema):
    estudio: int | None = None
    patologia: str | None = Field(None, max_length=100)
    desde: date | None = None
    hasta: date | None = None
