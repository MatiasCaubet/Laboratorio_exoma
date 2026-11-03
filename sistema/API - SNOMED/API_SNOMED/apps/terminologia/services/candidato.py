from dataclasses import dataclass


@dataclass(frozen=True)
class Candidato:
    sctid: str
    termino_preferido: str
    termino_coincidente: str
    metodo: str  # directa_exacta | directa_prefijo | lexica | semantica
    similitud: float | None = None  # nula en las directas
    origen: str = "snomed"  # snomed | coloquial (SEM-02): una expresión coloquial no es término de SNOMED
