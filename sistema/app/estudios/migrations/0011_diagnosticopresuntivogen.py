from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('estudios', '0010_corregir_es_hallazgo_secundario'),
    ]

    operations = [
        migrations.CreateModel(
            name='DiagnosticoPresuntivoGen',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('id_diagnostico', models.ForeignKey(db_column='id_diagnostico', on_delete=django.db.models.deletion.CASCADE, related_name='genes', to='estudios.diagnosticopresuntivo')),
                ('id_gen', models.ForeignKey(db_column='id_gen', on_delete=django.db.models.deletion.PROTECT, to='estudios.gen')),
            ],
            options={
                'db_table': 'diagnostico_presuntivo_gen',
                'unique_together': {('id_diagnostico', 'id_gen')},
            },
        ),
    ]
