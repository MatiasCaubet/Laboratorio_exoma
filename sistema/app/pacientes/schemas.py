from ninja import Schema


class PacienteOut(Schema):
    id_paciente: int
    id_persona_id: int
