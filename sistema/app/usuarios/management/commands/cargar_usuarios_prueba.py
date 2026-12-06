"""Comando para cargar usuarios de prueba idempotentes en la base local.

Uso: poetry run python manage.py cargar_usuarios_prueba

Crea usuarios de prueba idempotentes, uno por rol, con sus Personas asociadas:
- médico_test (Médico tratante)
- paciente_test (Paciente, con ficha Paciente vinculada)
- admin_test (Administrativo)
- gerente_test (Gerente médico)
- transportista_test (Transportista)
- bio_test (Bioinformático)
- director_test (Director/a del laboratorio, D-41)

Solo para la base local: las contraseñas son valores de prueba conocidos.

No modifica usuarios existentes; actualiza contraseña y flags si ya existen.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth.hashers import make_password
from usuarios.models import Rol, Persona, Usuario, Especialidad
from usuarios.roles import BIOINFORMATICO, DIRECTOR, GERENTE_MEDICO, ROLES, TRANSPORTISTA
from pacientes.models import Paciente


class Command(BaseCommand):
    help = "Carga usuarios de prueba idempotentes (médico, paciente, admin) con sus Personas y ficha Paciente."

    def handle(self, *args, **options):
        with transaction.atomic():
            # --- Obtener roles ---
            rol_medico = Rol.objects.get(nombre="Médico tratante")
            rol_paciente = Rol.objects.get(nombre="Paciente")
            rol_admin = Rol.objects.get(nombre="Administrativo")

            # --- Especialidades de prueba ---
            especialidades_nombres = [
                "Genética clínica",
                "Pediatría",
                "Neurología",
                "Medicina interna",
                "Oncología",
            ]
            for nombre in especialidades_nombres:
                Especialidad.objects.get_or_create(nombre=nombre)

            # --- 1. MÉDICO TRATANTE ---
            persona_medico, _ = Persona.objects.get_or_create(
                dni="12345679",
                defaults={
                    "nombre": "Médico",
                    "apellido": "Test",
                    "correo": "medico_test@test.com",
                    "telefono": "123456789",
                },
            )
            usuario_medico, created = Usuario.objects.get_or_create(
                login="medico_test",
                defaults={
                    "password": make_password("medico1234"),
                    "id_rol": rol_medico,
                    "id_persona": persona_medico,
                    "matricula": "MAT12345",
                    "debe_cambiar_contrasena": False,
                },
            )
            if not created:
                # Actualizar contraseña y flags por si cambió
                usuario_medico.set_password("medico1234")
                usuario_medico.debe_cambiar_contrasena = False
                usuario_medico.id_rol = rol_medico
                usuario_medico.id_persona = persona_medico
                usuario_medico.matricula = "MAT12345"
                usuario_medico.save(update_fields=["password", "debe_cambiar_contrasena", "id_rol", "id_persona", "matricula"])
            self.stdout.write(self.style.SUCCESS(f"Médico: {usuario_medico.login} ({'creado' if created else 'actualizado'})"))

            # --- 2. PACIENTE ---
            persona_paciente, _ = Persona.objects.get_or_create(
                dni="12345680",
                defaults={
                    "nombre": "Paciente",
                    "apellido": "Test",
                    "correo": "paciente_test@test.com",
                    "telefono": "123456780",
                },
            )
            usuario_paciente, created = Usuario.objects.get_or_create(
                login="paciente_test",
                defaults={
                    "password": make_password("paciente1234"),
                    "id_rol": rol_paciente,
                    "id_persona": persona_paciente,
                    "debe_cambiar_contrasena": False,
                },
            )
            if not created:
                usuario_paciente.set_password("paciente1234")
                usuario_paciente.debe_cambiar_contrasena = False
                usuario_paciente.id_rol = rol_paciente
                usuario_paciente.id_persona = persona_paciente
                usuario_paciente.save(update_fields=["password", "debe_cambiar_contrasena", "id_rol", "id_persona"])
            # Crear ficha Paciente vinculada al usuario
            Paciente.objects.get_or_create(
                id_usuario=usuario_paciente,
                defaults={
                    "fecha_nacimiento": "1990-01-01",
                    "resumen_historia_clinica": "Paciente de prueba para desarrollo",
                    "tipo_sospecha": "Clínica",
                },
            )
            self.stdout.write(self.style.SUCCESS(f"Paciente: {usuario_paciente.login} ({'creado' if created else 'actualizado'})"))

            # --- 3. ADMINISTRATIVO ---
            persona_admin, _ = Persona.objects.get_or_create(
                dni="12345681",
                defaults={
                    "nombre": "Admin",
                    "apellido": "Test",
                    "correo": "admin_test@test.com",
                    "telefono": "123456781",
                },
            )
            usuario_admin, created = Usuario.objects.get_or_create(
                login="admin_test",
                defaults={
                    "password": make_password("admin1234"),
                    "id_rol": rol_admin,
                    "id_persona": persona_admin,
                    "debe_cambiar_contrasena": False,
                },
            )
            if not created:
                usuario_admin.set_password("admin1234")
                usuario_admin.debe_cambiar_contrasena = False
                usuario_admin.id_rol = rol_admin
                usuario_admin.id_persona = persona_admin
                usuario_admin.save(update_fields=["password", "debe_cambiar_contrasena", "id_rol", "id_persona"])
            self.stdout.write(self.style.SUCCESS(f"Administrativo: {usuario_admin.login} ({'creado' if created else 'actualizado'})"))

            # --- 4 a 7. GERENTE MÉDICO, TRANSPORTISTA, BIOINFORMÁTICO Y DIRECTOR/A (D-41) ---
            for dni, nombre, login, clave, rol in (
                ("12345682", "Gerente", "gerente_test", "gerente1234", GERENTE_MEDICO),
                ("12345683", "Transportista", "transportista_test", "transportista1234", TRANSPORTISTA),
                ("12345684", "Bio", "bio_test", "bio1234", BIOINFORMATICO),
                ("12345690", "Directora", "director_test", "director1234", DIRECTOR),
            ):
                self._usuario_de_rol(dni=dni, nombre=nombre, login=login, clave=clave,
                                     rol=Rol.objects.get(nombre=rol))

        self.stdout.write(self.style.SUCCESS("Usuarios de prueba cargados correctamente."))

    def _usuario_de_rol(self, *, dni, nombre, login, clave, rol):
        persona, _ = Persona.objects.get_or_create(
            dni=dni,
            defaults={"nombre": nombre, "apellido": "Test", "correo": f"{login}@test.com", "telefono": dni},
        )
        usuario, created = Usuario.objects.get_or_create(
            login=login,
            defaults={"password": make_password(clave), "id_rol": rol, "id_persona": persona,
                      "debe_cambiar_contrasena": False},
        )
        if not created:
            usuario.set_password(clave)
            usuario.debe_cambiar_contrasena = False
            usuario.id_rol = rol
            usuario.id_persona = persona
            usuario.save(update_fields=["password", "debe_cambiar_contrasena", "id_rol", "id_persona"])
        self.stdout.write(self.style.SUCCESS(f"{rol.nombre}: {usuario.login} ({'creado' if created else 'actualizado'})"))