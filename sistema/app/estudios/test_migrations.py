from django.test import TransactionTestCase
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


class ActualizacionEsquemaTests(TransactionTestCase):
    """Preservar tablas/columnas con datos anteriores a fase 02."""

    def test_upgrade_conserva_datos_y_rechaza_roles_invalidos(self):
        executor = MigrationExecutor(connection)
        finales = executor.loader.graph.leaf_nodes()
        anteriores = [('usuarios', '0001_initial'), ('pacientes', '0001_initial'),
                      ('estudios', '0001_initial')]
        try:
            executor.migrate(anteriores)
            apps = executor.loader.project_state(anteriores).apps
            Rol = apps.get_model('usuarios', 'Rol')
            Persona = apps.get_model('usuarios', 'Persona')
            rol = Rol.objects.create(nombre='Paciente')
            persona = Persona.objects.create(nombre='Anterior', apellido='Preservado')
            creacion = persona.fecha_creacion
            invalido = Rol.objects.create(nombre='Inventado')
            with self.assertRaisesRegex(RuntimeError, 'Roles existentes incompatibles'):
                MigrationExecutor(connection).migrate(finales)
            invalido.delete()
            MigrationExecutor(connection).migrate(anteriores)
            Usuario = apps.get_model('usuarios', 'Usuario')
            Paciente = apps.get_model('pacientes', 'Paciente')
            usuario = Usuario.objects.create(login='anterior', password='sin-acceso', id_rol=rol, id_persona=persona)
            paciente = Paciente.objects.create(id_usuario=usuario, fecha_nacimiento='2000-01-01', resumen_historia_clinica='', tipo_sospecha='Clínica')
            Estudio = apps.get_model('estudios', 'Estudio')
            estudio = Estudio.objects.create(id_usuario=usuario, id_paciente=paciente, estado='Inventado', modalidad_economica='Particular')
            with self.assertRaisesRegex(RuntimeError, 'Estados existentes incompatibles'):
                MigrationExecutor(connection).migrate(finales)
            estudio.estado='Creado'; estudio.save()
            apps.get_model('estudios', 'CambioDeEstado').objects.create(id_estudio=estudio, estado='Creado')
            executor = MigrationExecutor(connection)
            executor.migrate(finales)
            apps = executor.loader.project_state(finales).apps
            self.assertEqual(apps.get_model('usuarios', 'Rol').objects.get(pk=rol.pk).nombre, 'Paciente')
            actual = apps.get_model('usuarios', 'Persona').objects.get(pk=persona.pk)
            self.assertEqual(actual.nombre, 'Anterior')
            self.assertEqual(actual.fecha_creacion, creacion)
            actual_estudio = apps.get_model('estudios', 'Estudio').objects.get(pk=estudio.pk)
            self.assertEqual(actual_estudio.id_paciente_id, paciente.pk)
            self.assertEqual(apps.get_model('estudios', 'CambioDeEstado').objects.get().estado, 'Creado')
        finally:
            # Restaurar el esquema que necesitan los tests siguientes.
            executor = MigrationExecutor(connection)
            if 'rol' in connection.introspection.table_names():
                with connection.cursor() as cursor:
                    cursor.execute("DELETE FROM rol WHERE nombre = 'Inventado'")
            executor.migrate(finales)
