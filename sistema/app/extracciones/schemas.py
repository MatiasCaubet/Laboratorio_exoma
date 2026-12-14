"""Contratos del módulo extracciones (fase 09). Tipos reales y etiquetas N-01."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from ninja import Field, Schema

from usuarios.schemas import ProvinciaOut  # noqa: F401  (mismo contrato que /usuarios/provincias/disponibles)


class CentroOut(Schema):
    id_centro: int
    nombre: str
    ubicacion: str
    id_provincia: int
    provincia: str
    # Mapa de Centros (V07 paso 1, ESC-15 ep. 1): par opcional cargado a mano, nunca geocodificado (P-27 abierto).
    lat: float | None = None
    lon: float | None = None

    @staticmethod
    def resolve_id_provincia(obj):
        return obj.id_provincia_id

    @staticmethod
    def resolve_provincia(obj):
        return obj.id_provincia.nombre


class CentroAdminOut(CentroOut):
    """D-45/D-48: vista del Administrativo. El Transportista es el de la Provincia (S07, D-33), solo lectura."""
    activo: bool
    fecha_desactivacion: datetime | None = None
    transportista: str | None = None
    turnos_futuros: int = 0

    @staticmethod
    def resolve_activo(obj):
        return obj.fecha_desactivacion is None

    @staticmethod
    def resolve_transportista(obj):
        usuario = obj.id_provincia.id_usuario
        if usuario is None:
            return None
        return f"{usuario.id_persona.nombre} {usuario.id_persona.apellido}".strip()

    @staticmethod
    def resolve_turnos_futuros(obj):
        return getattr(obj, "turnos_futuros", 0)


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
        lugar = f"{centro.ubicacion} ({centro.id_provincia.nombre})"
        return f"{centro.nombre} · {lugar}" if centro.nombre else lugar


class EstudioTurnoOut(Schema):
    id_estudio: int
    estado: str
    patologias: list[str]
    medico_tratante: str | None = None
    habilitado: bool
    motivo: str
    inasistencias: int
    remuestreo: bool
    # «insuficiente» (menos de 2 ml, ESC-43) o «inutilizable» (informada por la Facility, ESC-50 / D-46).
    motivo_remuestreo: Literal["insuficiente", "inutilizable"] | None = None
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
        return obj.id_turno.id_centro_de_extraccion.etiqueta

    @staticmethod
    def resolve_provincia(obj):
        return obj.id_turno.id_centro_de_extraccion.id_provincia.nombre

    @staticmethod
    def resolve_insuficiente(obj):
        return obj.es_insuficiente


class CentroIn(Schema):
    """D-45/D-51: alta y edición del Administrativo. El punto del mapa es obligatorio (latitud y longitud); el servicio
    responde 422 si falta."""
    nombre: str = Field(..., max_length=150)
    ubicacion: str = Field(..., max_length=255)
    id_provincia: int
    lat: float | None = None
    lon: float | None = None


class TurnoSinAvisoOut(Schema):
    """Simulación de demo: turno sin aviso del Centro de extracción."""
    id_turno: int
    fecha_hora: datetime
    estudio: str
    centro: str

    @staticmethod
    def resolve_estudio(obj):
        return f"EST-{obj.id_estudio_id:04d}"

    @staticmethod
    def resolve_centro(obj):
        centro = obj.id_centro_de_extraccion
        return f"{centro.etiqueta} ({centro.id_provincia.nombre})"


class AvisoCentroIn(Schema):
    volumen_ml: Decimal | None = Field(None, gt=0, lt=10000)


class FeriadoOut(Schema):
    """Día sin turnos por feriado (D-42): calendario oficial de argentina.gob.ar y los agregados por configuración."""
    fecha: date
    nombre: str
