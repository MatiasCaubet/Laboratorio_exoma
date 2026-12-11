from ninja import Schema
from pydantic import Field, field_validator
from decimal import Decimal
from datetime import datetime
from typing import Optional, List
import os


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
    # Habilitación económica resuelta (solo en endpoint de lectura).
    habilitacion_completa: Optional[bool] = None
    porcentaje_cobertura: Optional[Decimal] = None
    saldo_a_pagar: Optional[Decimal] = None
    # D-40: el plazo lo calcula el backend; null = no corre plazo
    # (habilitado, solicitud en curso o sin presupuesto).
    vence_en: Optional[datetime] = None
    vencido: bool = False
    # D-40: días calendario del plazo para pagar (configurable, default 15).
    plazo_pago_dias: int = 0
    # D-43: con el plazo vencido, plazo nuevo (una vez) o desistir del Estudio.
    puede_renovar_plazo: bool = False
    plazo_renovado: bool = False
    desistido: bool = False
    fecha_desistimiento: Optional[datetime] = None


class EmitirPresupuestoIn(Schema):
    id_estudio: int
    cantidad_genes_adicionales: int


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


class DecisionOut(Schema):
    id_autorizacion: int
    resultado: str
    fecha_creacion: datetime
    obra_social_nombre: Optional[str] = None
    porcentaje_cobertura: Optional[Decimal] = None
    motivo_rechazo: Optional[str] = None


class EstudioConDecisionesOut(Schema):
    id_estudio: int
    ultima_decision: str
    ultima_decision_fecha: datetime
    obra_social_nombre: Optional[str] = None
    decisiones: List[DecisionOut]


class RegistroFinancieroOut(Schema):
    id: int
    tipo: str
    fecha_creacion: datetime
    pago_id: Optional[int] = None
    autorizacion_id: Optional[int] = None
    obra_social_id: Optional[int] = None


class CuponAsignadoOut(Schema):
    """Cupón asignado al paciente (estado 'paciente' y vigente)."""
    codigo: str
    porcentaje: Decimal
    estado: str
    fecha_vencimiento: datetime
    id_medico: Optional[int] = None
    fecha_asignacion: datetime


MAX_CUPONES_POR_LOTE = 100


class CuponLoteIn(Schema):
    gerente_id: str
    cantidad: int = Field(ge=1, le=MAX_CUPONES_POR_LOTE)
    porcentaje_descuento: Decimal = Field(ge=1, le=100)
    medico_id: Optional[str] = None  # Opcional: asignar los cupones creados a este médico


class CuponResumen(Schema):
    codigo: str
    porcentaje: Decimal
    estado: str
    fecha_vencimiento: datetime
    gerente_id: str


class CuponLoteOut(Schema):
    cupones: List[CuponResumen]


class CuponAsignarMedicoIn(Schema):
    gerente_id: str
    medico_id: str


class CuponAsignarPacienteIn(Schema):
    medico_id: str
    paciente_id: str


class CuponValidarOut(Schema):
    codigo: str
    valido: bool
    motivo: Optional[str] = None
    estado_nuevo: Optional[str] = None
    porcentaje: Optional[Decimal] = None
    fecha_vencimiento: Optional[datetime] = None


class CuponCanjearIn(Schema):
    paciente_id: str
    codigo: str


class CuponOut(Schema):
    id_cupon: int
    codigo: str
    porcentaje_descuento: Decimal
    estado: str
    fecha_vencimiento: datetime
    id_usuario: int
    id_medico: Optional[int] = None
    id_paciente: Optional[int] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    # Detalle para «Ver detalle»: nombre del médico; el del paciente solo para el Médico tratante.
    medico_nombre: Optional[str] = None
    paciente_nombre: Optional[str] = None
    # Estudio del Pago donde se aplicó el cupón (estado «usado»).
    id_estudio_uso: Optional[int] = None


class CuponPageOut(Schema):
    items: List[CuponOut]
    count: int
    page: int
    page_size: int


class PagoIn(Schema):
    id_estudio: int
    origen: str = "particular_simulado"
    cupon_codigo: Optional[str] = None
    cuotas_totales: int = Field(default=1, le=12)

    @field_validator('cuotas_totales')
    @classmethod
    def validar_cuotas_totales(cls, v: int) -> int:
        if v not in (1, 3, 6, 12):
            raise ValueError('cuotas_totales debe ser 1, 3, 6 o 12')
        return v


class PagoConCuponIn(Schema):
    cupon_codigo: str


class ComprobanteARCAOut(Schema):
    estado: str
    tipo_comprobante: int
    punto_venta: int
    numero_comprobante: Optional[int] = None
    cae: str = ''
    vencimiento_cae: Optional[datetime] = None
    importe_usd: Decimal
    cotizacion_usd: Decimal
    importe_ars: Decimal
    emisor_cuit: str = ''
    receptor_nombre: str = ''
    receptor_doc_tipo: str = ''
    receptor_doc_nro: str = ''


class PagoOut(Schema):
    id_pago: int
    importe: Decimal
    origen: str
    id_estudio: int
    id_cupon: Optional[int] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    importe_neto: Optional[Decimal] = None
    porcentaje_descuento_aplicado: Optional[Decimal] = None
    cuotas_totales: int = 1
    cuota_actual: int = 1
    monto_por_cuota: float = 0.0
    comprobante_arca: Optional[ComprobanteARCAOut] = None



class MPPreferenciaIn(Schema):
    id_estudio: int
    cupon_codigo: Optional[str] = None
    cuotas: int = Field(default=1, ge=1, le=12)


class MPPreferenciaOut(Schema):
    """`simulado`: checkout simulado (sin credenciales de Mercado Pago)."""
    preference_id: str
    init_point: str
    sandbox_init_point: str
    simulado: bool = False


class MPWebhookIn(Schema):
    action: str
    api_version: str
    data: dict
    date_created: str
    id: int
    live_mode: bool
    type: str
    user_id: int


class MPConfirmarRetornoIn(Schema):
    payment_id: Optional[str] = None
    collection_id: Optional[str] = None
    status: Optional[str] = None
    collection_status: Optional[str] = None
    external_reference: Optional[str] = None
    id_estudio: Optional[int] = None


class PagoMPOut(Schema):
    id_pago: int
    importe: Decimal
    origen: str
    id_estudio: int
    id_cupon: Optional[int] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    importe_neto: Optional[Decimal] = None
    porcentaje_descuento_aplicado: Optional[Decimal] = None
    cuotas: int
    mp_preference_id: str
    mp_payment_id: Optional[str] = None


class SolicitudOutPaciente(Schema):
    """Esquema de salida para el Paciente: SIN url_autorizar ni url_rechazar.
    Nunca expone la ruta ni URL del archivo."""
    id_solicitud: int
    referencia_externa: int
    id_solicitud_externa: Optional[str] = None
    id_obra_social: int
    numero_afiliado: str
    estado: str
    porcentaje_cobertura: Optional[Decimal] = None
    motivo_rechazo: Optional[str] = None
    reclamo_cargado: bool = False
    demanda_presentada_en: Optional[datetime] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime


class SolicitudOut(Schema):
    """Esquema de salida para el Administrativo: CON url_autorizar y url_rechazar."""
    id_solicitud: int
    referencia_externa: int
    id_solicitud_externa: Optional[str] = None
    id_obra_social: int
    numero_afiliado: str
    estado: str
    url_autorizar: Optional[str] = None
    url_rechazar: Optional[str] = None
    porcentaje_cobertura: Optional[Decimal] = None
    motivo_rechazo: Optional[str] = None
    reclamo_cargado: bool = False
    demanda_presentada_en: Optional[datetime] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    porcentaje_cobertura_defecto: Optional[Decimal] = None
    obra_social_nombre: Optional[str] = None


class CrearSolicitudIn(Schema):
    id_estudio: int
    id_obra_social: str
    numero_afiliado: str


class ReclamoIn(Schema):
    """Payload de POST /solicitudes/{id}/demanda (commit 7).
    Se define en el commit 1 por trazabilidad del plan 07.
    """
    pass


class AutorizarSolicitudIn(Schema):
    """Payload de POST /solicitudes/{id}/autorizar (commit 6).
    porcentaje: porcentaje de cobertura (1-100), obligatorio cuando la solicitud
    está en en_reclamo con demanda presentada.
    """
    porcentaje: Optional[int] = None


class RechazarSolicitudIn(Schema):
    motivo: str

