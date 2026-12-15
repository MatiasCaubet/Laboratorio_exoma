from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [('logistica', '0008_orden_del_dia_cerrado_en')]

    operations = [
        migrations.AddConstraint(
            model_name='ordendeldia',
            constraint=models.UniqueConstraint(
                condition=models.Q(('cerrado_en__isnull', True)), fields=('id_usuario',),
                name='orden_del_dia_una_abierta_por_transportista'),
        ),
    ]
