from datetime import date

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


class SintomaAltaIn(Schema):
    """Síntoma elegido por el Médico tratante en el buscador de SNOMED (fase 06, feature 2).

    `sctid` es texto (integraciones.md §4). `termino_preferido` es el término que el buscador mostró: el servicio lo
    usa solo para volver a consultar a SNOMED cuando el síntoma todavía no está en el catálogo local (P-33); lo que se
    guarda es lo que SNOMED confirma, no lo que envía el cliente. Ambos campos son opcionales a nivel de schema para
    que el servicio responda 422 con un `detail` en texto (ESC-36).
    """
    sctid: str | None = None
    termino_preferido: str | None = None


class AltaPacienteIn(Schema):
    """Alta de Paciente por el Médico tratante (V01 p.1–2, S02 I1, ESC-03).

    Todos los campos son opcionales a nivel de schema a propósito: el servicio valida cada obligatorio y responde
    422 (DatosInvalidos) con un `detail` en texto que nombra el dato faltante (ESC-36). Un 422 automático de Ninja
    devuelve un arreglo que `api.ts` reduce a «Datos inválidos.».
    `sintomas` es opcional (feature 2): la exigencia de V01 (un cardinal o dos secundarios) es de la feature 5 y no
    se valida acá. No se validan reglas que dependen de P-xx (V01, P-01, tutor P-29).
    """
    dni: str | None = None
    nombre: str | None = None
    apellido: str | None = None
    fecha_nacimiento: date | None = None
    telefono: str | None = None
    email: str | None = None
    resumen_historia_clinica: str | None = None
    tipo_sospecha: str | None = None
    sintomas: list[SintomaAltaIn] | None = None


class AltaPacienteOut(Schema):
    """Respuesta del alta: 201 si creó al Paciente, 200 si ya existía y se lo seleccionó (`existente`).

    Solo datos de identificación: ni la contraseña inicial (Análisis §3) ni datos clínicos, tampoco los síntomas.
    P-43 y la privacidad (zona 25) siguen abiertas.
    """
    id_paciente: int
    dni: str | None = None
    nombre: str | None = None
    apellido: str | None = None
    existente: bool = False