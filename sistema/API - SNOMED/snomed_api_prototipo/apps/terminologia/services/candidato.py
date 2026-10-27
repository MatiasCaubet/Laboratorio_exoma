from dataclasses import dataclass
from typing import Optional


@dataclass
class Candidato:
    sctid: str
    termino_preferido: str
    termino_coincidente: str
    metodo: str
    similitud: Optional[float] = None
