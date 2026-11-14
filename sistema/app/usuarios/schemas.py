from ninja import Schema
from typing import Optional


class UsuarioOut(Schema):
    id_usuario: int
    login: str
    id_rol_id: int
    id_persona_id: int


class LoginIn(Schema):
    login: str
    password: str


class CambiarContrasenaIn(Schema):
    password_actual: str
    password_nueva: str
