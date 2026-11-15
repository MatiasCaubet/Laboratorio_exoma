from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from config.errores import PermisoDenegado
from .models import Usuario


def requiere_rol(actor, *roles: str) -> None:
    if (not getattr(actor, 'is_authenticated', False)
            or getattr(getattr(actor, 'id_rol', None), 'nombre', None) not in roles):
        raise PermisoDenegado("Operación no permitida para el rol del usuario.")


def autenticar(login: str, password: str):
    return authenticate(username=login, password=password)


def obtener_usuario_actual(usuario):
    return Usuario.objects.filter(pk=usuario.pk).first()


@transaction.atomic
def cambiar_contrasena(usuario: Usuario, password_actual: str, password_nueva: str):
    actualizado = Usuario.objects.select_for_update().get(pk=usuario.pk)
    if not actualizado.check_password(password_actual):
        raise PermisoDenegado("Contraseña actual incorrecta")
    validate_password(password_nueva, actualizado)
    actualizado.set_password(password_nueva)
    actualizado.debe_cambiar_contrasena = False
    actualizado.save(update_fields=['password', 'debe_cambiar_contrasena', 'fecha_actualizacion'])
    return actualizado
