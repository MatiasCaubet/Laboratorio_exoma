
from ninja import Schema


class EstadoSimulacionesOut(Schema):
    activas: bool


class ResultadoOut(Schema):
    mensaje: str


