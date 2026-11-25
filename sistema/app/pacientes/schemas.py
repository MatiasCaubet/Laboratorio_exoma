from ninja import Schema


class PacienteOut(Schema):
    """Detalle mínimo del Paciente (el campo anterior, id_persona_id, no existe en Paciente y daba 500)."""
    id_paciente: int
    dni: str | None = None
    nombre: str | None = None
    apellido: str | None = None


class PacienteListOut(Schema):
    id_paciente: int
    dni: str | None = None
    nombre: str | None = None
    apellido: str | None = None
