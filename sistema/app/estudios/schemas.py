from ninja import Schema


class EstudioOut(Schema):
    id_estudio: int
    estado: str


class SintomaCandidatoOut(Schema):
    """Síntoma estandarizado sugerido por SNOMED (S13). `sctid` es texto (integraciones.md §4)."""

    sctid: str
    termino_preferido: str
    estrategia: str
    termino_coincidente: str | None = None
    similitud: float | None = None
    origen: str | None = None


class BusquedaSintomasOut(Schema):
    publicacion: str | None
    resultados: list[SintomaCandidatoOut]
    simulado: bool          # skill django-ninja-api §11: la marca de simulado llega al frontend
