"""D-53: agrega la marca de cierre y cierra las Órdenes anteriores.

Queda abierta, por Transportista, a lo sumo una: si tiene Muestras en transporte, la última ya iniciada (para que pueda
registrar la llegada); si no, la primera de hoy o posterior, salteando la de hoy si ya entregó hoy (la llegada la
habría cerrado y la que está en uso es la siguiente). Las pasadas se cierran al final de su propio día, para que
el historial siga atribuyendo las recogidas a la fecha de la Orden."""
from datetime import datetime, time

from django.db import migrations, models
from django.utils import timezone


def cerrar_ordenes_anteriores(apps, schema_editor):
    OrdenDelDia = apps.get_model('logistica', 'OrdenDelDia')
    Muestra = apps.get_model('extracciones', 'Muestra')
    db = schema_editor.connection.alias
    hoy, ahora = timezone.localdate(), timezone.now()
    transportistas = OrdenDelDia.objects.using(db).values_list('id_usuario', flat=True).distinct()
    for id_usuario in list(transportistas):
        ordenes = OrdenDelDia.objects.using(db).filter(id_usuario=id_usuario)
        abierta = None
        if Muestra.objects.using(db).filter(id_transportista=id_usuario,
                                            estado_logistico='En transporte al laboratorio central').exists():
            abierta = ordenes.filter(fecha__lte=hoy).order_by('-fecha').first()
        entrego_hoy = Muestra.objects.using(db).filter(id_transportista=id_usuario,
                                                       fecha_recogida__date=hoy,
                                                       fecha_llegada_central__date=hoy).exists()
        pendientes = ordenes.filter(fecha__gt=hoy) if entrego_hoy else ordenes.filter(fecha__gte=hoy)
        abierta = abierta or pendientes.order_by('fecha').first()
        for orden in ordenes:
            if abierta is not None and orden.pk == abierta.pk:
                continue
            fin_del_dia = timezone.make_aware(datetime.combine(orden.fecha, time.max))
            orden.cerrado_en = min(fin_del_dia, ahora)
            orden.save(using=db, update_fields=['cerrado_en'])


class Migration(migrations.Migration):

    dependencies = [
        ('logistica', '0007_cambio_orden_del_dia'),
        ('extracciones', '0007_centro_desactivacion'),
    ]

    operations = [
        migrations.AddField(
            model_name='ordendeldia', name='cerrado_en', field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(cerrar_ordenes_anteriores, migrations.RunPython.noop),
    ]
