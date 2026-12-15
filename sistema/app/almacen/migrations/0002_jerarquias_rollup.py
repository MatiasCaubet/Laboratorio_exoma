"""Jerarquías del almacén para roll-up y drill-down (CT 2026-12-10, decisión del usuario).

El almacén se reconstruye entero en cada carga (`almacen/etl.py`), así que la migración primero vacía las tablas
`dw_*` y el registro de cargas: el próximo uso del tablero vuelve a cargar con las columnas nuevas. Los valores por
defecto de abajo solo existen para agregar las columnas y no quedan en el modelo (no hay filas a las que aplicarlos).
"""
import django.db.models.deletion
from django.db import migrations, models

TABLAS = (
    "AgregadoTurnosDia", "AgregadoMuestrasDia", "AgregadoIngresosDia", "AgregadoEstudiosDia", "HechoBandeja",
    "HechoCatalogo", "HechoCupon", "HechoUsuario", "HechoAviso", "HechoVariante", "HechoOrden", "HechoLote",
    "HechoMuestra", "HechoTurno", "HechoAutorizacion", "HechoPago", "HechoPresupuesto", "HechoSintoma",
    "HechoPresuntivo", "HechoPaciente", "HechoTramo", "PuenteEstudioPatologia", "HechoEstudio",
    "PuenteMedicoEspecialidad", "DimPersonal", "DimEstado", "DimCentro", "DimPatologia", "DimFecha", "Carga",
)


def vaciar(apps, schema_editor):
    # SQL directo y no `QuerySet.delete()`: al revertir, el borrado del ORM falla con los modelos históricos.
    # TABLAS está en orden de dependencias (primero las que referencian a otras).
    for nombre in TABLAS:
        tabla = apps.get_model("almacen", nombre)._meta.db_table
        schema_editor.execute(f"DELETE FROM {schema_editor.quote_name(tabla)}")


def texto(largo, defecto=""):
    return models.CharField(max_length=largo, default=defecto)


def campo(modelo, nombre, definicion):
    return migrations.AddField(model_name=modelo, name=nombre, field=definicion, preserve_default=False)


class Migration(migrations.Migration):

    # Sin transacción única: en PostgreSQL, borrar filas y alterar la tabla en la misma falla por las FK diferidas.
    # Las tablas dw_* se reconstruyen enteras, así que un corte a mitad no pierde datos del core.
    atomic = False
    dependencies = [("almacen", "0001_initial")]

    operations = [
        migrations.RunPython(vaciar, migrations.RunPython.noop),
        migrations.CreateModel(
            name="DimEdad",
            fields=[
                ("rango", models.CharField(max_length=40, primary_key=True, serialize=False)),
                ("grupo", models.CharField(max_length=20)),
                ("orden", models.SmallIntegerField()),
            ],
            options={"db_table": "dw_dim_edad"},
        ),
        migrations.CreateModel(
            name="DimRol",
            fields=[
                ("rol", models.CharField(max_length=100, primary_key=True, serialize=False)),
                ("tipo", models.CharField(max_length=40)),
            ],
            options={"db_table": "dw_dim_rol"},
        ),
        campo("dimfecha", "semestre", models.SmallIntegerField(default=1)),
        campo("dimfecha", "clave_semestre", texto(8)),
        campo("dimfecha", "clave_trimestre", texto(8)),
        campo("dimfecha", "clave_mes", texto(8)),
        campo("dimpatologia", "grupo", texto(100)),
        campo("dimpatologia", "familia", texto(100)),
        campo("dimcentro", "region", texto(60)),
        migrations.AddField("dimpersonal", "provincia", models.CharField(blank=True, max_length=150)),
        migrations.AddField("dimpersonal", "region", models.CharField(blank=True, max_length=60)),
        campo("dimestado", "fase", texto(30)),
        campo("hechoestudio", "edad", models.ForeignKey(
            default="Sin dato", on_delete=django.db.models.deletion.PROTECT, related_name="+", to="almacen.dimedad")),
        campo("hechotramo", "fase", texto(30)),
        campo("hechopaciente", "edad", models.ForeignKey(
            default="Sin dato", on_delete=django.db.models.deletion.PROTECT, related_name="+", to="almacen.dimedad")),
        migrations.AddField("hechopaciente", "centro", models.ForeignKey(
            null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="almacen.dimcentro")),
        campo("hechosintoma", "tipo_catalogo", texto(40)),
        campo("hechopago", "via", texto(30)),
        campo("hechopago", "cuotas_etiqueta", texto(20)),
        campo("hechopago", "plazo", texto(60)),
        campo("hechopago", "modalidad", texto(20)),
        campo("hechoturno", "franja", texto(30)),
        campo("hechomuestra", "ubicacion", texto(60)),
        campo("hechomuestra", "orden_estado", models.SmallIntegerField(default=0)),
        campo("hecholote", "fase", texto(40)),
        campo("hechovariante", "grupo", texto(40)),
        migrations.RemoveField("hechoaviso", "rol_destinatario"),
        campo("hechoaviso", "proceso", texto(40)),
        campo("hechoaviso", "rol", models.ForeignKey(
            default="Sin rol", on_delete=django.db.models.deletion.PROTECT, related_name="+", to="almacen.dimrol")),
        migrations.RemoveField("hechousuario", "rol"),
        campo("hechousuario", "rol", models.ForeignKey(
            default="Sin rol", on_delete=django.db.models.deletion.PROTECT, related_name="+", to="almacen.dimrol")),
        campo("hechocupon", "fecha_creacion", models.ForeignKey(
            default=19700101, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="almacen.dimfecha")),
        migrations.AlterField("hechocupon", "estado", models.CharField(max_length=40)),
        campo("hechocupon", "situacion", texto(30)),
        campo("hechocupon", "porcentaje", models.DecimalField(decimal_places=2, default=0, max_digits=5)),
        campo("hechocupon", "banda", texto(20)),
        campo("hechobandeja", "area", texto(40)),
        campo("agregadoingresosdia", "via", texto(30)),
        # Al revertir se ejecuta primero: sin filas se pueden recrear las columnas obligatorias que se quitaron.
        migrations.RunPython(migrations.RunPython.noop, vaciar),
    ]
