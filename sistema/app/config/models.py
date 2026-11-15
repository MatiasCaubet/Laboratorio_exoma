from django.db import models


class Auditable(models.Model):
    """D-21: fechas en entidades principales, sin inventar autoría (P-15)."""

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class RegistroInmutable(models.Model):
    """CT: registros históricos sin edición mediante las instancias del dominio."""
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("El registro histórico no admite edición.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("El registro histórico debe conservarse.")
