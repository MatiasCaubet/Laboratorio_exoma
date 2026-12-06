from django.core.management.base import BaseCommand, CommandError
from usuarios.models import Usuario


class Command(BaseCommand):
    help = "Lista los Usuarios cuya Persona asociada no tiene correo electrónico."

    def handle(self, *args, **options):
        usuarios_sin_correo = Usuario.objects.filter(
            id_persona__correo__isnull=True
        ) | Usuario.objects.filter(id_persona__correo='')

        count = usuarios_sin_correo.count()
        for u in usuarios_sin_correo:
            self.stdout.write(f"{u.login}\t{u.id_rol.nombre}")

        if count > 0:
            self.stdout.write(self.style.ERROR(f"Total usuarios sin correo: {count}"))
            raise CommandError(f"Total usuarios sin correo: {count}")