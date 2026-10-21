from ninja import Schema, ModelSchema
from .models import Concept, Description


class BusquedaQuerySchema(Schema):
    q: str
    pagina: int = 1
    tamano: int = 20
    release_id: int | None = None


class ResultadoBusquedaSchema(Schema):
    sctid: str
    description_id: str
    term: str
    score: float
    etapa: int


class BusquedaRespuestaSchema(Schema):
    pagina: int
    tamano: int
    total: int
    resultados: list[ResultadoBusquedaSchema]


class ConceptoDescripcionSchema(Schema):
    description_id: str
    term: str
    language_code: str
    type_id: str | None
    active: bool


class ConceptoSchema(Schema):
    sctid: str
    active: bool
    module_id: str
    definition_status_id: str
    descripciones: list[ConceptoDescripcionSchema]


class ConceptoRespuestaSchema(Schema):
    concepto: ConceptoSchema | None
    mensaje: str | None = None
