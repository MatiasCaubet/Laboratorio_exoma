from ninja import Schema
from typing import Optional, List


class RolOut(Schema):
    id_rol: int
    nombre: str


class UsuarioOut(Schema):
    id_usuario: int
    login: str
    email: str
    nombre_completo: str
    rol: str  # valor técnico: 'medico', 'paciente', etc.
    rol_nombre: str  # nombre legible: 'Médico tratante', 'Paciente', etc.
    debe_cambiar_contrasena: bool


class LoginIn(Schema):
    login: str
    password: str


class CambiarContrasenaIn(Schema):
    password_actual: str
    password_nueva: str


class EspecialidadOut(Schema):
    id_especialidad: int
    nombre: str


class RegistroMedicoIn(Schema):
    matricula: str
    especialidades: List[int]  # IDs de especialidades
    nombre: str
    apellido: str
    telefono: Optional[str] = None
    email: str
    login: str
    password: str


class PerfilPacienteOut(Schema):
    """Datos de perfil del paciente (solo lectura + contacto editable)."""
    dni: str
    nombre: str
    apellido: str
    fecha_nacimiento: str
    telefono: Optional[str] = None
    email: Optional[str] = None
    obra_social: Optional[str] = None


class PerfilPacienteIn(Schema):
    """Datos editables del perfil del paciente (solo teléfono y email)."""
    telefono: Optional[str] = None
    email: Optional[str] = None
