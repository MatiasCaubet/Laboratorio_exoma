from datetime import date, datetime

from ninja import Schema


class PacienteOut(Schema):
    """Detalle mínimo del Paciente (el campo anterior, id_persona_id, no existe en Paciente y daba 500).

    `credenciales_reenviables` (2026-12-09, plan-avisos-completos.md): el Paciente todavía no hizo su primer acceso,
    así que el Médico que lo dio de alta puede reenviarle las credenciales (plan-reenvio-credenciales.md).
    `alta_propia`: lo dio de alta el Médico que consulta (se resuelve en el controller con el actor)."""
    id_paciente: int
    dni: str | None = None
    nombre: str | None = None
    apellido: str | None = None
    credenciales_reenviables: bool = False
    alta_propia: bool = False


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


class FamiliarIn(Schema):
    """Un familiar de la Información familiar (O46; features 7 y 8). Campos opcionales en el schema para que el servicio
    responda 422 con `detail` en texto (como ESC-36).

    - `codigo_parentesco`: id del catálogo `GET /api/pacientes/parentescos` (1–15; el 0 es el paciente).
    - `sexo`, `edad` y `fallecido`: los pide el contrato del módulo y no están en O46 (CT, opcionales).
    - `sintomas`: SCTID de SNOMED, como los del Paciente (P-33). `diagnosticos`: ids de Patologías del catálogo.
    """
    codigo_parentesco: int | None = None
    nombre: str | None = None
    apellido: str | None = None
    sexo: str | None = None
    edad: float | None = None
    fallecido: bool = False
    sintomas: list[SintomaAltaIn] | None = None
    diagnosticos: list[int] | None = None


class AltaPacienteIn(Schema):
    """Alta de Paciente por el Médico tratante (V01 p.1–2, S02 I1, ESC-03).

    Todos los campos son opcionales a nivel de schema a propósito: el servicio valida cada obligatorio y responde
    422 (DatosInvalidos) con un `detail` en texto que nombra el dato faltante (ESC-36). Un 422 automático de Ninja
    devuelve un arreglo que `api.ts` reduce a «Datos inválidos.».
    `sintomas` es opcional en el schema porque V01 y la exención P-01 son reglas del servicio, no estructura JSON.
    `correo_tutor` (feature 10) es el correo del padre, madre o tutor del Paciente menor; se ignora si el DNI ya existe.
    `patologias` admite IDs de la vista previa y de las cinco Patologías D-01. El servidor autoincluye V01 ∩ CDSS ∩
    D-01 y suma las manuales válidas sin duplicar. No consulta Apigen: los Genes se obtienen en Alta Estudio. No se
    fijan en el schema reglas que dependen de P-01 ni del tutor P-29.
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
    patologias: list[int] | None = None
    familiares: list[FamiliarIn] | None = None
    # Feature 10 (S04, P-29 provisorio): obligatorio si el Paciente es menor de 18 años y rechazado si es mayor. Lo
    # valida el servicio (`pacientes/tutor.py`) para responder 422 con `detail` en texto. No se devuelve en la salida.
    correo_tutor: str | None = None

class GeneracionFamiliogramaOut(Schema):
    """Resultado de pedir el Familiograma al módulo (ESC-04/66). `estado`: generado, no_generado o sin_informacion.

    `imagen_base64` (SVG) viene en el alta. Desde D-32, el Médico también puede consultar Familia/Familiograma de
    Pacientes que dio de alta o con Estudios propios, incluidos propios sin Estudio. La SPA lo muestra con <img>.
    """
    estado: str
    mensaje: str | None = None
    advertencias: list[str] = []
    tipo_contenido: str | None = None
    imagen_base64: str | None = None
    simulado: bool = False


class SugerirPatologiasIn(Schema):
    """Vista previa de la Patología sospechada (fase 06, feature 3). Solo importan los `sctid`; `sintomas` es
    opcional a nivel de schema para que el servicio responda 422 con un `detail` en texto."""
    sintomas: list[SintomaAltaIn] | None = None


class PatologiaSugeridaOut(Schema):
    """Patología sugerida en la vista previa; los Genes se consultan después en Alta Estudio."""
    id_patologia: int
    nombre: str


class PatologiaPreconfiguracionOut(Schema):
    id_patologia: int
    nombre: str
    genes_obligatorios: list[str] = []


class PreconfiguracionEstudioOut(Schema):
    id_paciente: int
    patologias: list[PatologiaPreconfiguracionOut]


class PatologiasSugeridasOut(Schema):
    """Respuesta de la vista previa. `estado`: una | varias | sin_coincidencias | no_compatible (P-19 provisorio).

    `puede_continuar` es False cuando el alta quedaría bloqueada. `mensaje` es del core, no del CDSS. No se expone
    la estrategia del CDSS (P-28) ni los códigos del tercero.
    """
    estado: str
    puede_continuar: bool
    patologias: list[PatologiaSugeridaOut]
    mensaje: str
    simulado: bool = False


class AltaPacienteOut(Schema):
    """Respuesta del alta: 201 si creó al Paciente, 200 si ya existía y se lo seleccionó (`existente`).

    Solo datos de identificación: ni la contraseña inicial (Análisis §3) ni datos clínicos, tampoco los síntomas ni las patologías.
    P-43 y la privacidad (zona 25) siguen abiertas.
    """
    id_paciente: int
    dni: str | None = None
    nombre: str | None = None
    apellido: str | None = None
    existente: bool = False
    familiograma: GeneracionFamiliogramaOut | None = None


class ParentescoOut(Schema):
    id: int
    parentesco: str


class ParentescosOut(Schema):
    parentescos: list[ParentescoOut]
    simulado: bool = False


class SintomaFamiliarOut(Schema):
    sctid: str
    termino_preferido: str


class DiagnosticoFamiliarOut(Schema):
    id_patologia: int
    nombre: str


class FamiliarOut(Schema):
    id_familiar: int
    codigo_parentesco: int | None = None
    parentesco: str
    nombre: str
    apellido: str
    sexo: str | None = None
    edad: float | None = None
    fallecido: bool = False
    sintomas: list[SintomaFamiliarOut] = []
    diagnosticos: list[DiagnosticoFamiliarOut] = []


class FamiliogramaOut(Schema):
    """Último Familiograma generado. `actual` es False si la Información familiar cambió después (D-11)."""
    id_familiograma: int
    fecha_generacion: datetime
    actual: bool
    advertencias: list[str] = []
    simulado: bool = False


class InformacionFamiliarIn(Schema):
    """Lista completa de familiares: reemplaza la anterior (ESC-65, S02 I18). Una lista vacía la borra."""
    familiares: list[FamiliarIn] = []


class InformacionFamiliarOut(Schema):
    id_paciente: int
    version: int
    familiares: list[FamiliarOut]
    familiograma: FamiliogramaOut | None = None
    generacion: GeneracionFamiliogramaOut | None = None

class ReenvioCredencialesOut(Schema):
    """Resultado del reenvío de credenciales iniciales (plan-reenvio-credenciales.md). Nunca incluye la contraseña."""
    enviado: bool
    mensaje: str
