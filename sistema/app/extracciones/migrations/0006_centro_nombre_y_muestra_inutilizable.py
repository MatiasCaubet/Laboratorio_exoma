# D-45: nombre de los Centros (los existentes toman su ubicación). D-46: marca de Muestra inutilizable.

from django.db import migrations, models


def nombre_desde_ubicacion(apps, schema_editor):
    Centro = apps.get_model("extracciones", "CentroDeExtraccion")
    for centro in Centro.objects.filter(nombre=""):
        centro.nombre = centro.ubicacion[:150]
        centro.save(update_fields=["nombre"])


class Migration(migrations.Migration):

    dependencies = [
        ("extracciones", "0005_calendario_feriados"),
    ]

    operations = [
        migrations.AddField(
            model_name="centrodeextraccion",
            name="nombre",
            field=models.CharField(default="", max_length=150),
        ),
        migrations.RunPython(nombre_desde_ubicacion, migrations.RunPython.noop),
        migrations.AddField(
            model_name="muestra",
            name="fecha_inutilizable",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
