from dataclasses import dataclass


@dataclass(frozen=True)
class Candidato:
    sctid: str
    termino_preferido: str
    termino_coincidente: str
    metodo: str  # directa_exacta | directa_prefijo | lexica | semantica
    similitud: float | None = None  # nula en las directas