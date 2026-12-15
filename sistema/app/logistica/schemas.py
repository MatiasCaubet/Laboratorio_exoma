"""Contratos del módulo logística (fase 10). Tipos reales y etiquetas N-01.
Salida por rol: el Transportista no ve ml ni datos de Pacientes (no documentado para ese actor)."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from django.utils import timezone
from ninja import Field, Schema
from pydantic import field_validator

from .reglas import en_franja_de_retiro, lote_pompe_urgente, muestra_pompe_urgente, origen_del_lote

# CT: etapas del filtro de Sample sets (claves de `queries.FILTROS_ETAPA`).
EtapaLote = Literal["pendiente_autorizacion", "autorizados", "autorizado", "sellado", "retiro_programado", "en_viaje",
                    "en_secuenciacion"]


# ---------------------------------------------------------------- Transportista
class ParadaOut(Schema):
    id_recorre: int
    posicion: int
    id_centro: int
    centro: str
    lat: float | None = None
    lon: float | None = None
    muestras_para_retirar: list[int]
    recogidas: int


class OrdenDelDiaOut(Schema):
    id_orden: int
    fecha: date
    paradas: list[ParadaOut]
    en_transporte: int
    # null = no se aplicó optimización previa; bool = marca de la integración utilizada.
    optimizacion_simulada: bool | None = None
    # CT (P-26 provisorio): orden estimado en el core por cercanía desde el laboratorio central.
    orden_por_cercania: bool = False
    # D-49: el Administrativo cambió la Orden antes de que quedara fija.
    ajustada_por_laboratorio: bool = False
    # D-53: null mientras la Orden está sin cerrar.
    cerrado_en: datetime | None = None
    # CT (P-26 provisorio): laboratorio central, inicio y fin del recorrido por cercanía en el mapa.
    laboratorio_lat: float
    laboratorio_lon: float

    @staticmethod
    def resolve_laboratorio_lat(obj):
        from django.conf import settings
        return settings.LABORATORIO_CENTRAL[0]

    @staticmethod
    def resolve_laboratorio_lon(obj):
        from django.conf import settings
        return settings.LABORATORIO_CENTRAL[1]


# ---------------------------------------------------------------- D-49: revisión del Administrativo
class ParadaRevisionOut(Schema):
    posicion: int
    id_centro: int
    centro: str
    lat: float | None = None
    lon: float | None = None
    muestras_para_retirar: int


class ParadaRegistradaOut(Schema):
    posicion: int
    id_centro: int
    centro: str


class CambioOrdenOut(Schema):
    fecha: datetime
    usuario: str
    motivo: str
    antes: list[ParadaRegistradaOut]
    despues: list[ParadaRegistradaOut]


class OrdenRevisionOut(Schema):
    id_orden: int
    paradas: list[ParadaRevisionOut]
    editable: bool
    cerrado_en: datetime | None = None
    # El Administrativo cambió las paradas (un cierre no cuenta).
    ajustada: bool
    orden_por_cercania: bool
    # D-51: False si la ordenó la API de Recorridos; null si no se usó (Órdenes anteriores a D-51).
    optimizacion_simulada: bool | None = None
    cambios: list[CambioOrdenOut]


class CentroDisponibleOut(Schema):
    id_centro: int
    centro: str
    lat: float | None = None
    lon: float | None = None
    muestras_para_retirar: int


class OrdenAbiertaOut(Schema):
    """D-53: Orden sin cerrar del Transportista de la Provincia."""
    id_orden: int
    fecha: date
    iniciada: bool
    centros: list[str]
    muestras_en_transporte: int


class ProvinciaOrdenOut(Schema):
    id_provincia: int
    provincia: str
    transportista: str
    orden: OrdenRevisionOut | None = None
    orden_abierta: OrdenAbiertaOut | None = None
    centros_disponibles: list[CentroDisponibleOut]


class OrdenesRevisionOut(Schema):
    fecha: date
    editable: bool
    provincias: list[ProvinciaOrdenOut]
    laboratorio_lat: float
    laboratorio_lon: float


class ResultadoArmadoProvinciaOut(Schema):
    provincia: str
    armada: bool
    paradas: int
    detalle: str
    # D-51: Centros con Muestras que no entraron en la Orden por no tener coordenadas.
    centros_sin_coordenadas: list[str] = []


class ArmadoOrdenesOut(Schema):
    fecha: date
    provincias: list[ResultadoArmadoProvinciaOut]


class EdicionOrdenIn(Schema):
    """D-49: paradas en el nuevo orden (ids de Centros) y motivo obligatorio."""
    centros: list[int] = Field(..., max_length=100)
    motivo: str = Field(..., max_length=500)


class CierreOrdenIn(Schema):
    """D-53: motivo obligatorio del cierre o la cancelación."""
    motivo: str = Field(..., max_length=500)


class ParadaHistorialOut(Schema):
    posicion: int
    centro: str

    @staticmethod
    def resolve_centro(obj):
        return obj.id_centro_de_extraccion.etiqueta


class RecorridoHistorialOut(Schema):
    """CT (P-54): Orden del día anterior. Las Muestras se atribuyen por fecha de recogida, no por la Orden."""
    id_orden: int
    fecha: date
    paradas: list[ParadaHistorialOut]
    muestras_recogidas: int
    muestras_con_llegada: int

    @staticmethod
    def resolve_paradas(obj):
        return list(obj.recorre_set.all())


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
        return obj.id_turno.id_centro_de_extraccion.etiqueta

    @staticmethod
    def resolve_transportista(obj):
        return obj.id_transportista.nombre_completo if obj.id_transportista else None

    @staticmethod
    def resolve_insuficiente(obj):
        return obj.es_insuficiente

    @staticmethod
    def resolve_id_sample_set(obj):
        return obj.id_sample_set_id

    @staticmethod
    def resolve_pompe_urgente(obj):
        # Derivado por objeto, solo sobre la página; patologías precargadas en queries (E19 / D-08).
        return muestra_pompe_urgente(obj, timezone.localdate())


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
    retiro_fedex_simulado: bool
    # V13 / E19: el lote quedó en condiciones de envío (completo o Pompe urgente) y está congelado.
    listo_envio: bool
    fecha_listo_envio: datetime | None
    localizacion: str
    fecha_creacion: datetime

    @staticmethod
    def resolve_listo_envio(obj):
        return obj.fecha_listo_envio is not None

    @staticmethod
    def resolve_estado_cantidad(obj):
        return obj.estado_cantidad

    @staticmethod
    def resolve_tiene_csv(obj):
        return bool(obj.archivo_csv)

    # Origen (D-18) y Pompe urgente (E19 / D-08) se derivan por lote, solo sobre la página o el lote devuelto,
    # con las Muestras precargadas por `queries.sample_sets` / `queries.sample_set`.
    @staticmethod
    def resolve_origen(obj):
        return origen_del_lote(obj)

    @staticmethod
    def resolve_pompe_urgente(obj):
        return lote_pompe_urgente(obj, timezone.localdate())


class ResumenSampleSetsOut(Schema):
    """CT: cantidad de lotes por etapa (mismas claves que el filtro `etapa`)."""

    pendiente_autorizacion: int
    autorizados: int
    autorizado: int
    sellado: int
    retiro_programado: int
    en_viaje: int
    en_secuenciacion: int


class EstudioDeLoteOut(Schema):
    """D-44: un Estudio del lote para registrar la entrega de la Facility. Solo código, estado y Patologías."""

    id_estudio: int
    estudio: str
    estado: str
    patologias: list[str]
    muestra_inutilizable: bool

    @staticmethod
    def resolve_id_estudio(obj):
        return obj.id_turno.id_estudio_id

    @staticmethod
    def resolve_estudio(obj):
        return f"EST-{obj.id_turno.id_estudio_id:04d}"

    @staticmethod
    def resolve_estado(obj):
        return obj.id_turno.id_estudio.estado

    @staticmethod
    def resolve_patologias(obj):
        return [i.id_patologia.nombre for i in obj.id_turno.id_estudio.investiga_set.all()]

    @staticmethod
    def resolve_muestra_inutilizable(obj):
        return obj.fecha_inutilizable is not None


class ProgramarRetiroIn(Schema):
    """V14: día y hora entre las 9 y las 18 (hora local) y lugar (D-24). La franja se valida acá → 422."""

    fecha_hora: datetime
    lugar: str = Field(..., min_length=1, max_length=500)

    @field_validator("fecha_hora")
    @classmethod
    def _franja(cls, valor: datetime) -> datetime:
        if valor.tzinfo is None:
            raise ValueError("La fecha y hora debe indicar zona horaria.")
        if not en_franja_de_retiro(valor):
            raise ValueError("El retiro se programa entre las 9 y las 18.")
        return valor


class SchedulerJobOut(Schema):
    """Job del scheduler periódico."""
    id: str
    name: str
    next_run_time: str | None
    trigger: str


class SchedulerEstadoOut(Schema):
    """Estado del scheduler de Logística."""
    activo: bool
    jobs: list[SchedulerJobOut]
    proximo_fedex: str | None
