# Fase 06, feature 10 (Tutor, P-29 provisorio): correo del padre, madre o tutor del Paciente menor.
# Plan: plans/features/pacientes/plan-tutor.md. Campo nuevo nulo: los Pacientes existentes quedan sin Tutor.
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pacientes', '0003_paciente_id_medico_alta'),
    ]

    operations = [
        migrations.AddField(
            model_name='paciente',
            name='correo_tutor',
            field=models.EmailField(blank=True, max_length=254, null=True),
        ),
    ]
