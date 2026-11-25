from django.test import Client, TestCase

from config.factories import estudio, usuario
from usuarios.roles import (
    ADMINISTRATIVO, BIOINFORMATICO, GERENTE_MEDICO, MEDICO_TRATANTE, PACIENTE, TRANSPORTISTA,
)


class AlcancePacientesTests(TestCase):
    """GET /api/pacientes y /api/pacientes/{id}: solo Administrativo (todos) y Médico tratante (los de sus Estudios)."""

    def setUp(self):
        self.medico = usuario('medico-a', MEDICO_TRATANTE)
        self.otro_medico = usuario('medico-b', MEDICO_TRATANTE)
        self.propio = estudio(medico=self.medico, paciente_usuario=usuario('pac-propio', PACIENTE)).id_paciente
        self.ajeno = estudio(medico=self.otro_medico, paciente_usuario=usuario('pac-ajeno', PACIENTE)).id_paciente
        # Un segundo Estudio del mismo Paciente no lo duplica en el listado.
        estudio_extra = estudio(medico=self.medico, paciente_usuario=usuario('pac-extra', PACIENTE))
        estudio_extra.id_paciente = self.propio
        estudio_extra.save()

    def _cliente(self, user):
        c = Client()
        c.force_login(user)
        return c

    def _ids(self, respuesta):
        return sorted(p['id_paciente'] for p in respuesta.json())

    def test_medico_ve_solo_los_pacientes_de_sus_estudios(self):
        r = self._cliente(self.medico).get('/api/pacientes/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._ids(r), [self.propio.pk])

    def test_medico_no_ve_el_detalle_de_un_paciente_ajeno(self):
        c = self._cliente(self.medico)
        self.assertEqual(c.get(f'/api/pacientes/{self.propio.pk}').status_code, 200)
        self.assertEqual(c.get(f'/api/pacientes/{self.ajeno.pk}').status_code, 404)

    def test_administrativo_ve_todos(self):
        r = self._cliente(usuario('admin', ADMINISTRATIVO)).get('/api/pacientes/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(self.ajeno.pk, self._ids(r))
        self.assertIn(self.propio.pk, self._ids(r))

    def test_otros_roles_403(self):
        for i, rol in enumerate((PACIENTE, GERENTE_MEDICO, TRANSPORTISTA, BIOINFORMATICO)):
            c = self._cliente(usuario(f'rol-{i}', rol))
            self.assertEqual(c.get('/api/pacientes/').status_code, 403, rol)
            self.assertEqual(c.get(f'/api/pacientes/{self.propio.pk}').status_code, 403, rol)

    def test_sin_sesion_401(self):
        self.assertEqual(Client().get('/api/pacientes/').status_code, 401)

    def test_medico_no_asigna_cupon_a_un_paciente_ajeno(self):
        from unittest.mock import patch
        from config.errores import RecursoNoEncontrado
        from gestion_economica.models import Cupon
        from gestion_economica.services import asignar_cupon_a_paciente
        Cupon.objects.create(codigo='AJ1', porcentaje_descuento=10, estado='medico',
                             id_usuario=usuario('gerente', GERENTE_MEDICO), id_medico=self.medico)
        payload = type('o', (object,), {'medico_id': str(self.medico.pk), 'paciente_id': str(self.ajeno.pk)})()
        with patch('integraciones.obtener_cliente') as cliente:
            with self.assertRaises(RecursoNoEncontrado):
                asignar_cupon_a_paciente(self.medico, 'AJ1', payload)
        cliente.return_value.asignar_a_paciente.assert_not_called()
