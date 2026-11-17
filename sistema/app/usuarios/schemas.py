from ninja import Schema
from typing import Optional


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
