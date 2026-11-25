from ninja import Schema


class PacienteOut(Schema):
    id_paciente: int
    id_persona_id: int


class PacienteListOut(Schema):
    id_paciente: int
    dni: str | None = None
    nombre: str | None = None
    apellido: str | None = None
