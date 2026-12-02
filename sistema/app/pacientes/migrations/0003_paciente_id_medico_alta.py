from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('pacientes', '0002_informacion_familiar_y_familiograma'),
    ]

    operations = [
        migrations.AddField(
            model_name='paciente',
            name='id_medico_alta',
            field=models.ForeignKey(blank=True, db_column='id_medico_alta', null=True, on_delete=django.db.models.deletion.PROTECT, related_name='pacientes_dados_de_alta', to='usuarios.usuario'),
        ),
    ]
