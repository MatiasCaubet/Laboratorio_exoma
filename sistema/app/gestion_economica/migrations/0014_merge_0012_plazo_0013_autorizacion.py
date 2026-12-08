from django.db import migrations


class Migration(migrations.Migration):
    """Une las ramas 0012 de plazo y 0012/0013 de autorizaciones; no cambia el esquema."""

    dependencies = [
        ("gestion_economica", "0012_plazo_renovacion_desistimiento"),
        ("gestion_economica", "0013_autorizacion_motivo_rechazo_and_more"),
    ]

    operations = []
