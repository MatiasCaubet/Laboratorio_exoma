"""System checks para Segundo Factor (2FA) — t-3-12-5.

Valida configuración de seguridad en producción (DEBUG=False).
Se registra automáticamente via AppConfig.ready() en usuarios/apps.py.
"""
import os
from django.conf import settings
from django.core.checks import Error, register
from django.core.exceptions import ImproperlyConfigured


@register('seguridad', 'deploy')
def check_segundo_factor_config(app_configs, **kwargs):
    """
    Verifica configuración de 2FA en entorno productivo (DEBUG=False).

    Errores:
    - E001: 2FA habilitado + DEBUG=False + SECRET_KEY por defecto/vacía
    - E002: 2FA habilitado + DEBUG=False + modo stub en avisos (fuga de código)
    - E003: 2FA habilitado + DEBUG=False + modo inválido en avisos (config error)
    """
    errors = []

    # Solo verificar si 2FA está habilitado y no estamos en DEBUG
    if getattr(settings, 'SEGUNDO_FACTOR_HABILITADO', False) and not settings.DEBUG:
        default_secret = 'dev-insegura-cambiar'

        # E001: SECRET_KEY por defecto o vacía
        # Usar settings.SECRET_KEY directamente (Django ya lo carga de DJANGO_SECRET_KEY)
        try:
            secret_key = getattr(settings, 'SECRET_KEY', None)
        except ImproperlyConfigured:
            # SECRET_KEY vacío -> Django lanza ImproperlyConfigured
            secret_key = ''
        # Si Django lo enmascara en logging, será '<secreto-local>' - tratamos como no disponible
        if secret_key and secret_key.startswith('<') and secret_key.endswith('>'):
            secret_key = None
        if secret_key is None or not secret_key or secret_key == default_secret:
            errors.append(Error(
                "SEGUNDO_FACTOR_HABILITADO=True con DEBUG=False requiere DJANGO_SECRET_KEY "
                "distinto del valor por defecto ('dev-insegura-cambiar') y no vacío.",
                hint="Configura DJANGO_SECRET_KEY en .env.local con una clave segura.",
                id="usuarios.E001",
            ))

        # E002/E003: modo avisos
        try:
            from integraciones import modo_configurado
            avisos_modo = modo_configurado("avisos")
            if avisos_modo == 'stub':
                errors.append(Error(
                    "SEGUNDO_FACTOR_HABILITADO=True con DEBUG=False e INTEGRACION_AVISOS_MODO=stub "
                    "expone códigos 2FA en logs/consola. Usa modo 'http' en producción.",
                    hint="Configura INTEGRACION_AVISOS_MODO=http y credenciales reales en .env.local.",
                    id="usuarios.E002",
                ))
        except ImportError:
            # Integraciones no disponible (no debería pasar), asumir stub por seguridad
            errors.append(Error(
                "SEGUNDO_FACTOR_HABILITADO=True con DEBUG=False pero no se puede verificar "
                "modo de integración avisos. Asumiendo stub por seguridad.",
                hint="Verifica que integraciones esté en INSTALLED_APPS.",
                id="usuarios.E003",
            ))
        except Exception as e:
            # Modo inválido u otro error de configuración
            errors.append(Error(
                f"SEGUNDO_FACTOR_HABILITADO=True con DEBUG=False pero error al verificar "
                f"modo de avisos: {e}",
                hint="Verifica INTEGRACION_AVISOS_MODO (stub|http) y credenciales en .env.local.",
                id="usuarios.E003",
            ))

    return errors