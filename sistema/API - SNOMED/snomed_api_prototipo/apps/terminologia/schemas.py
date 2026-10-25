from ninja import Schema

class SintomaResult(Schema):
    sctid: str
    termino_preferido: str
    termino_coincidente: str
    estrategia: str
    similitud: object = None

class BusquedaContractResponse(Schema):
    publicacion: str | None = None
    resultados: list[SintomaResult]
