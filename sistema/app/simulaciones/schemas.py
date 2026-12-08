from datetime import date

from ninja import Schema


class EstadoSimulacionesOut(Schema):
    activas: bool


class ResultadoOut(Schema):
    mensaje: str


class OrdenDelDiaIn(Schema):
    id_provincia: int
    fecha: date
