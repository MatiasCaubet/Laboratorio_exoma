from django.db import migrations


def corregir_es_hallazgo_secundario(apps, schema_editor):
    """0009 marcó como hallazgo secundario genes adicionales elegidos por el médico
    y genes de estudios sin la solicitud activa: se desmarcan (CT, divergencia 2 fase 07)."""
    Incluye = apps.get_model('estudios', 'Incluye')
    Incluye.objects.filter(es_hallazgo_secundario=True, agregado_por_medico=True).update(es_hallazgo_secundario=False)
    Incluye.objects.filter(
        es_hallazgo_secundario=True, id_estudio__solicita_hallazgos_secundarios=False,
    ).update(es_hallazgo_secundario=False)


class Migration(migrations.Migration):

    dependencies = [
        ('estudios', '0009_populate_es_hallazgo_secundario'),
    ]

    operations = [
        migrations.RunPython(corregir_es_hallazgo_secundario, migrations.RunPython.noop),
    ]
