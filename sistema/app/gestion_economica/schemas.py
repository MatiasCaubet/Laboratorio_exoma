from ninja import Schema
from decimal import Decimal
from datetime import datetime
from typing import Optional, List


class Page(Schema):
    items: List[object]
    count: int
    page: int
    page_size: int


class ObraSocialCatalogoOut(Schema):
    id: str
    rnos_codigo: Optional[str]
    nombre: str
    sigla: Optional[str]
    porcentaje_cobertura_informado: Optional[Decimal]
    simulado: bool = False


class ObraSocialPageOut(Schema):
    items: List[ObraSocialCatalogoOut]
    count: int
    page: int
    page_size: int


class PresupuestoOut(Schema):
    id_presupuesto: int
    importe: Decimal
    estudio_base_usd: int = 500
    genes_adicionales_usd: int = 30
    cantidad_genes_adicionales: int
    hallazgos_secundarios_registrados: bool
    total_usd: Decimal
    id_estudio: int
    fecha_creacion: datetime
    fecha_actualizacion: datetime


class EmitirPresupuestoIn(Schema):
    id_estudio: int
    cantidad_genes_adicionales: int
    hallazgos_secundarios: bool


class AutorizacionOut(Schema):
    id_autorizacion: int
    resultado: str
    id_estudio: int
    id_obra_social: Optional[int]
    fecha_creacion: datetime
    fecha_actualizacion: datetime


class AutorizacionIn(Schema):
    id_estudio: int
    id_obra_social: int
    resultado: str


class RegistroFinancieroOut(Schema):
    id: int
    tipo: str
    fecha_creacion: datetime
    pago_id: Optional[int] = None
    autorizacion_id: Optional[int] = None
    obra_social_id: Optional[int] = None