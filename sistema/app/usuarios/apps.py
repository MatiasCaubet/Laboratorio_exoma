from django.apps import AppConfig
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

class UsuariosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'usuarios'

    def ready(self):
        # Desconectar update_last_login para no actualizar last_login
        from django.contrib.auth.signals import user_logged_in
        from django.contrib.auth.models import update_last_login
        user_logged_in.disconnect(update_last_login)
