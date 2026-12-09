from ninja import Field, Schema
from typing import Optional
from datetime import date


class EstudioOut(Schema):
    id_estudio: int
    estado: str
    solicita_hallazgos_secundarios: bool
    modalidad_economica: str | None = None
    fecha_creacion: str
    fecha_actualizacion: str
    id_paciente: int
    id_usuario: int
    patologias: list[str] = []
    genes_adicionales: list[int] = []
    cantidad_genes: int = 0


class AltaEstudioIn(Schema):
    """Entrada de alta de estudio. Solo campos que el cliente puede fijar.

    Sin estado ni fechas de auditoría (D-21). D-30: no contiene Síntomas; las Patologías iniciales
    se leen del Paciente y los Genes adicionales son símbolos seleccionados mediante Apigen.
    """

    id_paciente: int
    patologias: list[int]
    genes_adicionales: list[str] = []
    solicita_hallazgos_secundarios: bool = False


class EstudioListOut(Schema):
    id: int
    paciente: str
    patologias: str
    genes: int
    hallazgos: str
    estado: str


class EstudioAdministrativoOut(EstudioListOut):
    """Detalle para revisar el precálculo: R, M exclusivo y H exclusivo, sin duplicados."""
    genes_requeridos: list[str]
    genes_adicionales: list[str]
    genes_hallazgos_exclusivos: list[str]
    cantidad_genes_requeridos: int
    cantidad_genes_manuales: int
    cantidad_genes_hallazgos_exclusivos: int
    cantidad_genes_considerados: int
    cantidad_genes_adicionales_sugerida: int


class EstudioPageOut(Schema):
    items: list[EstudioAdministrativoOut]
    count: int
    page: int
    page_size: int


class SintomaCandidatoOut(Schema):
    """Síntoma estandarizado sugerido por SNOMED (S13). `sctid` es texto (integraciones.md §4)."""

    sctid: str
    termino_preferido: str
    estrategia: str
    termino_coincidente: str | None = None
    similitud: float | None = None
    origen: str | None = None


class BusquedaSintomasOut(Schema):
    publicacion: str | None
    resultados: list[SintomaCandidatoOut]
    simulado: bool  # skill django-ninja-api §11: la marca de simulado llega al frontend


class AsociarPatologiasIn(Schema):
    """Entrada para asociar patologías a un estudio existente."""
    id_estudio: int
    patologias: list[int]


class AgregarGenesAdicionalesIn(Schema):
    """Entrada para agregar genes adicionales a un estudio existente."""
    id_estudio: int
    genes: list[int]


class SetHallazgosSecundariosIn(Schema):
    """Entrada para activar/desactivar solicitud de hallazgos secundarios."""
    id_estudio: int
    solicita_hallazgos_secundarios: bool


class SintomaPatologiaOut(Schema):
    """Síntoma de una Patología con su tipo (cardinal/secundario)."""
    sctid: str
    termino_preferido: str
    tipo: str


class SintomaElegidoIn(Schema):
    """Síntoma elegido en el buscador SNOMED; el backend lo vuelve a verificar en SNOMED (no confía en el término)."""
    sctid: str = Field(..., min_length=1, max_length=50)
    termino_preferido: str = Field(..., min_length=3, max_length=255)


class ConfigurarSintomasPatologiaIn(Schema):
    """Entrada para configurar síntomas de una Patología (Gerente médico)."""
    cardinal: str
    secundarios: list[str] = []
    # Síntomas que todavía no están en el catálogo local: se registran tras verificarlos en SNOMED (P-33).
    nuevos: list[SintomaElegidoIn] = []


class CDSSConsultaIn(Schema):
    """Consulta complementaria al CDSS; no es el origen del alta del Estudio desde D-30."""
    sctids: list[str]


class CDSSConsultaOut(Schema):
    """Salida de la consulta al CDSS con Patologías sugeridas (P-19, decisión (b))."""
    compatible: bool
    estrategia: str | None = None
    patologias: list[dict] = []
    mensaje: str | None = None


class PatologiaOut(Schema):
    """Patología del catálogo (Gerente médico / alta de estudio)."""
    id_patologia: int
    nombre: str


class GenesPatologiaOut(Schema):
    genes: list[str]
    simulado: bool = False


class BusquedaGenesOut(Schema):
    resultados: list[str]
    simulado: bool = False
