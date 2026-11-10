from django.db import models
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager


class Persona(models.Model):
    id_persona = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    apellido = models.CharField(max_length=150)
    dni = models.CharField(max_length=20, unique=True, null=True, blank=True)
    correo = models.EmailField(unique=True, null=True, blank=True)
    telefono = models.CharField(max_length=30, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'persona'

    def __str__(self):
        return f"{self.apellido}, {self.nombre}"


class Rol(models.Model):
    id_rol = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'rol'

    def __str__(self):
        return self.nombre


class Especialidad(models.Model):
    id_especialidad = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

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


class Usuario(AbstractBaseUser):
    id_usuario = models.AutoField(primary_key=True)
    login = models.CharField(max_length=150, unique=True)
    password = models.CharField(max_length=128, db_column='contrasena')
    matricula = models.CharField(max_length=50, null=True, blank=True)
    debe_cambiar_contrasena = models.BooleanField(default=False)
    id_rol = models.ForeignKey(Rol, db_column='id_rol', on_delete=models.PROTECT)
    id_persona = models.OneToOneField(Persona, db_column='id_persona', on_delete=models.CASCADE)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    last_login = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = 'login'
    REQUIRED_FIELDS = []

    objects = UsuarioManager()

    class Meta:
        db_table = 'usuario'

    def __str__(self):
        return self.login


class Declara(models.Model):
    id = models.AutoField(primary_key=True)
    id_usuario = models.ForeignKey(Usuario, db_column='id_usuario', on_delete=models.CASCADE)
    id_especialidad = models.ForeignKey(Especialidad, db_column='id_especialidad', on_delete=models.CASCADE)

    class Meta:
        db_table = 'declara'
        unique_together = ('id_usuario', 'id_especialidad')
