from django.contrib.auth import authenticate
from django.contrib.auth.hashers import check_password
from .models import Usuario
from ninja.security import django_auth
from typing import Optional
from config.errores import PermisoDenegado


def requiere_rol(actor, *roles: str) -> None:
    if actor is None or actor.id_rol.nombre not in roles:
        raise PermisoDenegado("Operación no permitida para el rol del usuario.")


def autenticar(login: str, password: str) -> Optional[Usuario]:
    user = authenticate(username=login, password=password)
    return user


def obtener_usuario_actual(usuario):
    return Usuario.objects.filter(pk=usuario.pk).first()


def cambiar_contrasena(usuario: Usuario, password_actual: str, password_nueva: str) -> bool:
    if not usuario.check_password(password_actual):
        return False
    usuario.set_password(password_nueva)
    usuario.debe_cambiar_contrasena = False
    usuario.save()
    return True
