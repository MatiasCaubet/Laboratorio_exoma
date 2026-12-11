from ninja import Schema
from pydantic import Field
from typing import Literal, Optional, List, Union

from .roles import BIOINFORMATICO, DIRECTOR, GERENTE_MEDICO, TRANSPORTISTA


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
    # max_length alineado con las columnas de Persona/Usuario: evita DataError (500) en PostgreSQL
    matricula: str = Field(max_length=50)
    especialidades: List[int]  # IDs de especialidades
    nombre: str = Field(max_length=150)
    apellido: str = Field(max_length=150)
    telefono: str = Field(max_length=30)
    email: str = Field(max_length=254)
    login: str = Field(max_length=150)
    password: str


class RegistroTransportistaIn(Schema):
    """D-33: alta de Transportista por Administrativo, con una única Provincia libre."""
    login: str = Field(max_length=150)
    password: str
    nombre: str = Field(max_length=150)
    apellido: str = Field(max_length=150)
    telefono: str = Field(max_length=30)
    email: str = Field(max_length=254)
    id_provincia: int


class AltaUsuarioIn(Schema):
    """D-47: alta de usuarios internos por el Administrativo. La Provincia solo corresponde al Transportista (D-33)."""
    rol: Literal[GERENTE_MEDICO, TRANSPORTISTA, BIOINFORMATICO, DIRECTOR]  # constantes de roles.py
    login: str = Field(max_length=150)
    password: str
    nombre: str = Field(max_length=150)
    apellido: str = Field(max_length=150)
    telefono: str = Field(max_length=30)
    email: str = Field(max_length=254)
    id_provincia: Optional[int] = None


class ProvinciaOut(Schema):
    id_provincia: int
    nombre: str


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
    telefono: Optional[str] = Field(default=None, max_length=30)
    email: Optional[str] = Field(default=None, max_length=254)


# ==============================================================================
# 2FA Schemas (t-3-12-5)
# ==============================================================================

class Codigo2FAIn(Schema):
    """Código de verificación 2FA: exactamente 6 dígitos ASCII (0-9)."""
    codigo: str = Field(pattern=r"^[0-9]{6}$")


class Codigo2FAOut(Schema):
    """Respuesta de validación 2FA."""
    exito: bool
    mensaje: str
    expira_en_segundos: Optional[int] = None
    reenvio_en_segundos: Optional[int] = None


class ReenviarCodigoIn(Schema):
    """Schema para reenvío de código 2FA (token viaja solo en cookie HttpOnly)."""
    pass


class Requiere2FAOut(Schema):
    """Respuesta de login cuando se requiere 2FA."""
    requiere_2fa: bool
    expira_en_segundos: Optional[int] = None
    reenvio_en_segundos: Optional[int] = None


class DispositivoConfianzaOut(Schema):
    """Dispositivo de confianza registrado para 2FA."""
    id_dispositivo: int
    nombre_legible: str
    fecha_ultimo_uso: str
    activo: bool
    huella: str  # Últimos 8 caracteres del token_hash (para identificación sin exponer el hash completo)
