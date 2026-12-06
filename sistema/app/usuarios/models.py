from django.db import models
from django.core.exceptions import ValidationError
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

    def save(self, *args, **kwargs):
        if self.pk is not None:
            try:
                original = Persona.objects.only('correo').get(pk=self.pk)
                if original.correo and self.correo in (None, '') and Usuario.objects.filter(id_persona=self.pk).exists():
                    raise ValidationError("No se puede vaciar el correo de un Usuario.")
            except Persona.DoesNotExist:
                pass
        super().save(*args, **kwargs)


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

    def save(self, *args, **kwargs):
        if self._state.adding:
            if not self.id_persona_id or not self.id_persona.correo:
                raise ValidationError("El usuario debe tener correo registrado.")
        super().save(*args, **kwargs)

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
                'director/a del laboratorio': 'director',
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


class DispositivoConfianza(Auditable):
    """Dispositivo de confianza para 2FA (t-3-12-5). Se identifica por hash de token en cookie HttpOnly."""
    id_dispositivo = models.AutoField(primary_key=True)
    id_usuario = models.ForeignKey(Usuario, db_column='id_usuario', on_delete=models.CASCADE, related_name='dispositivos_confianza')
    token_hash = models.CharField(max_length=64)  # SHA-256 hex
    nombre_legible = models.CharField(max_length=100, default='Dispositivo nuevo')
    fecha_ultimo_uso = models.DateTimeField(auto_now=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'dispositivo_confianza'
        constraints = [
            models.UniqueConstraint(fields=['id_usuario', 'token_hash'], name='disp_conf_usuario_token_unq')
        ]
        indexes = [
            models.Index(fields=['id_usuario', 'activo'], name='disp_conf_usuario_activo_idx'),
        ]

    def __str__(self):
        return f"{self.id_usuario} - {self.nombre_legible}"


class Intento2FA(Auditable):
    """Intento de validación 2FA (t-3-12-5). Uno activo por (usuario, token_hash) sin usar y no vencido."""
    id_intento = models.AutoField(primary_key=True)
    id_usuario = models.ForeignKey(Usuario, db_column='id_usuario', on_delete=models.CASCADE, related_name='intentos_2fa')
    token_hash = models.CharField(max_length=64)  # SHA-256 hex, coincide con DispositivoConfianza.token_hash
    codigo_hmac = models.CharField(max_length=64)  # HMAC-SHA256 hex del código
    expiracion = models.DateTimeField()
    intentos_validacion = models.PositiveSmallIntegerField(default=0)
    reenvios = models.PositiveSmallIntegerField(default=0)
    ultimo_reenvio = models.DateTimeField(null=True, blank=True)
    bloqueado_hasta = models.DateTimeField(null=True, blank=True)
    usado = models.BooleanField(default=False)
    envio_fallido = models.BooleanField(default=False)

    class Meta:
        db_table = 'intento_2fa'
        indexes = [
            models.Index(fields=['id_usuario', 'usado', 'expiracion'], name='intento2fa_usuario_activo_idx'),
            models.Index(fields=['id_usuario', 'fecha_creacion'], name='intento2fa_usuario_fecha_idx'),
        ]

    def __str__(self):
        return f"Intento2FA {self.id_intento} - {self.id_usuario} - {'usado' if self.usado else 'activo'}"
