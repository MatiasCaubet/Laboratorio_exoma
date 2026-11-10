from ninja import Schema
from typing import Optional


# Schemas para Orden del día del Transportista - ESC-19
class OrdenDiaOut(Schema):
    id: int
    transportista_id: int
    provincia: str
    fecha: str
    paradas: list[dict]


# Schemas para recogida y llegada de Muestras - V10, V11
class RecogidaIn(Schema):
    muestra_id: int
    parada_id: int
    hora_recogida: str


class LlegadaIn(Schema):
    muestra_id: int
    hora_llegada: str
    volumen_ml: Optional[float] = None


class LlegadaOut(Schema):
    muestra_id: int
    estado: str  # Recibida en laboratorio central E09


# Schemas para Sample set - V12
class SampleSetOut(Schema):
    id: int
    codigo: str
    estado: str  # E10, E11, E12
    muestras: list[int]
    origen_transportistas: list[int]
    es_pompe_urgente: bool


# Schemas para Ministerio - V13
class CsvLoteOut(Schema):
    sample_set_id: int
    csv_url: str


class AutorizacionMinisterioOut(Schema):
    sample_set_id: int
    pdf_url: str
    estado: str


# Schemas para FedEx - V14
class ProgramarRetiroIn(Schema):
    sample_set_id: int
    fecha_retiro: str
    hora_retiro: str
    lugar: str


class ProgramarRetiroOut(Schema):
    sample_set_id: int
    url_estado_fedex: str
    fecha_programada: str
    hora_programada: str


class EstadoFedexOut(Schema):
    sample_set_id: int
    estado: str  # En viaje a la Facility E13


# Schemas para bandeja Administrativa
class BandejaActividadOut(Schema):
    actividad: str
    cantidad_pendiente: int
    sample_sets: list[SampleSetOut]
