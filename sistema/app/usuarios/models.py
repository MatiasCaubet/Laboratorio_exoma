from django.db import models
from config.models import Auditable
from .roles import ROLES
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager


class Persona(Auditable):
    id_persona = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    apellido = models.CharField(max_length=150)
    dni = models.CharField(max_length=20, unique=True, null=True, blank=True)
    correo = models.EmailField(unique=True, null=True, blank=True)
    telefono = models.CharField(max_length=30, null=True, blank=True)

    class Meta:
        db_table = 'persona'

    def __str__(self):
        return f"{self.apellido}, {self.nombre}"


class Rol(Auditable):
    id_rol = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = 'rol'
        constraints = [models.CheckConstraint(condition=models.Q(nombre__in=ROLES), name='rol_nombre_valido')]

    def __str__(self):
        return self.nombre


class Especialidad(Auditable):
    id_especialidad = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)

    class Meta:
        db_table = 'especialidad'

    def __str__(self):
        return self.nombre


class UsuarioManager(BaseUserManager):
    def create_user(self, login, password=None, **extra_fields):
        if not login:
            raise ValueError('login requerido')
        user = self.model(login=login, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, login, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(login, password, **extra_fields)


class Usuario(AbstractBaseUser, Auditable):
    id_usuario = models.AutoField(primary_key=True)
    login = models.CharField(max_length=150, unique=True)
    password = models.CharField(max_length=128, db_column='contrasena')
    matricula = models.CharField(max_length=50, null=True, blank=True)
    debe_cambiar_contrasena = models.BooleanField(default=False)
    id_rol = models.ForeignKey(Rol, db_column='id_rol', on_delete=models.PROTECT)
    id_persona = models.OneToOneField(Persona, db_column='id_persona', on_delete=models.CASCADE)
    last_login = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = 'login'
    REQUIRED_FIELDS = []

    objects = UsuarioManager()

    class Meta:
        db_table = 'usuario'

    def __str__(self):
        return self.login

    @property
    def email(self) -> str:
        # Persona.correo admite nulo; UsuarioOut.email es str (contrato del frontend).
        return (self.id_persona.correo or '') if self.id_persona else ''

    @property
    def nombre_completo(self) -> str:
        if self.id_persona:
            return f"{self.id_persona.nombre} {self.id_persona.apellido}".strip()
        return ''

    @property
    def rol(self) -> str:
        """Valor técnico del rol para routing: 'medico', 'paciente', etc."""
        if self.id_rol:
            nombre = self.id_rol.nombre.lower()
            mapping = {
                'médico tratante': 'medico',
                'paciente': 'paciente',
                'administrativo': 'administrativo',
                'bioinformático': 'bioinformatico',
                'transportista': 'transportista',
                'gerente médico': 'gerente',
            }
            return mapping.get(nombre, nombre.replace(' ', '_').replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u'))
        return ''

    @property
    def rol_nombre(self) -> str:
        """Nombre legible del rol para mostrar en UI."""
        return self.id_rol.nombre if self.id_rol else ''


class Declara(models.Model):
    id = models.AutoField(primary_key=True)
    id_usuario = models.ForeignKey(Usuario, db_column='id_usuario', on_delete=models.CASCADE)
    id_especialidad = models.ForeignKey(Especialidad, db_column='id_especialidad', on_delete=models.CASCADE)

    class Meta:
        db_table = 'declara'
        unique_together = ('id_usuario', 'id_especialidad')
