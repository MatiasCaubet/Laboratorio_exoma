"""Listado de Patologías (D-01): el Gerente médico necesita verlas todas para poder cargarles Síntomas."""
from django.test import TestCase

from config.factories import usuario
from estudios.models import Patologia
from estudios.services import configurar_sintomas_patologia, listar_patologias
from usuarios.roles import GERENTE_MEDICO

CINCO = ("ASMD", "Fabry", "Gaucher", "Mucopolisacaridosis I", "Pompe")


class ListarPatologiasSinSintomasTests(TestCase):
    def setUp(self):
        self.gerente = usuario("gerente-listado", GERENTE_MEDICO)
        for nombre in CINCO:
            Patologia.objects.create(nombre=nombre)

    def test_catalogo_vacio_lista_las_cinco(self):
        self.assertEqual([p.nombre for p in listar_patologias(actor=self.gerente)], sorted(CINCO))

    def test_cargar_sintomas_de_una_no_oculta_las_demas(self):
        from estudios.models import Sintoma
        Sintoma.objects.create(sctid="247398009", termino_preferido="dolor neuropático", publicacion="2026-01-01")
        fabry = Patologia.objects.get(nombre="Fabry")
        configurar_sintomas_patologia(actor=self.gerente, id_patologia=fabry.pk, cardinal="247398009",
                                      secundarios=[])
        self.assertEqual(len(listar_patologias(actor=self.gerente)), 5)
