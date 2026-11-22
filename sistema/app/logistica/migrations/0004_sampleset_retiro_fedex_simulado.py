from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("logistica", "0003_sampleset_fecha_autorizacion_ministerio_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="sampleset",
            name="retiro_fedex_simulado",
            field=models.BooleanField(default=False),
        ),
    ]
