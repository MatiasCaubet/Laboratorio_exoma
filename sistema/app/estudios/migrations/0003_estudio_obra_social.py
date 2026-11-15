from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("estudios", "0002_estudio_id_obra_social_alter_cambiodeestado_estado_and_more"), ("gestion_economica", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="estudio",
            name="id_obra_social",
            field=models.ForeignKey(
                blank=True,
                db_column="id_obra_social",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to="gestion_economica.obrasocial",
            ),
        ),
    ]
