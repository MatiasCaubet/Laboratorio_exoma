"""Validación V01 bajo D-31 (fase 06, feature 5): intersección V01 local ∩ CDSS ∩ D-01 en el alta.

Sustituye la versión inicial de la feature 5 (2026-12-03), reemplazada por D-31 (2026-12-04): ya no se elige un
subconjunto de Patologías, el servidor autoincluye todas las que cumplen V01, y la sospecha Clínica exige Síntomas.
D-23, O17 I4–I7, O18, O19, V01 p.9, ESC-37. Los SCTID son ficticios. El CDSS y SNOMED se simulan: ningún test llama a
la red.
"""
import json
from types import SimpleNamespace
from unittest.mock import patch

from django.test import Client, TestCase

from config.factories import usuario
from estudios.estados import TipoSintoma
from estudios.models import DiagnosticoPresuntivo, Patologia, SeCaracteriza, Sintoma
from integraciones.apigen.stub import StubApigen
from integraciones.snomed.stub import StubSnomed
from usuarios.models import Rol
from usuarios.roles import MEDICO_TRATANTE, PACIENTE

from . import services
from .models import Paciente

CARDINAL = TipoSintoma.CARDINAL
SECUNDARIO = TipoSintoma.SECUNDARIO


def _relacionar(patologia, sctid, tipo):
    """Clasifica un Síntoma para una Patología en el catálogo propio del core (`se_caracteriza`)."""
    sintoma, _ = Sintoma.objects.get_or_create(sctid=sctid, defaults={"termino_preferido": f"Síntoma {sctid}"})
    return SeCaracteriza.objects.create(id_patologia=patologia, id_sintoma=sintoma, tipo=tipo)


class PatologiasQueCumplenV01Tests(TestCase):
    """`_patologias_que_cumplen_v01` (D-23, D-31): la regla, contra `se_caracteriza` real."""

    def setUp(self):
        self.fabry = Patologia.objects.create(nombre="Fabry")
        self.pompe = Patologia.objects.create(nombre="Pompe")

    def _cumplen(self, sctids, patologias):
        return services._patologias_que_cumplen_v01(sctids, patologias)

    def test_el_cardinal_alcanza(self):
        _relacionar(self.fabry, "900000001", CARDINAL)
        self.assertEqual(self._cumplen(["900000001"], [self.fabry]), [self.fabry])

    def test_dos_secundarios_alcanzan_sin_cardinal(self):
        _relacionar(self.fabry, "900000002", SECUNDARIO)
        _relacionar(self.fabry, "900000003", SECUNDARIO)
        self.assertEqual(self._cumplen(["900000002", "900000003"], [self.fabry]), [self.fabry])

    def test_un_solo_secundario_no_alcanza(self):
        _relacionar(self.fabry, "900000002", SECUNDARIO)
        self.assertEqual(self._cumplen(["900000002"], [self.fabry]), [])

    def test_los_secundarios_no_se_suman_entre_patologias(self):
        _relacionar(self.fabry, "900000002", SECUNDARIO)
        _relacionar(self.pompe, "900000003", SECUNDARIO)
        self.assertEqual(self._cumplen(["900000002", "900000003"], [self.fabry, self.pompe]), [])

    def test_el_cardinal_de_otra_patologia_no_sirve(self):
        _relacionar(self.pompe, "900000001", CARDINAL)
        self.assertEqual(self._cumplen(["900000001"], [self.fabry]), [])

    def test_un_sintoma_no_seleccionado_no_cuenta(self):
        _relacionar(self.fabry, "900000001", CARDINAL)
        self.assertEqual(self._cumplen(["900000002"], [self.fabry]), [])

    def test_sin_catalogo_no_cumple(self):
        self.assertEqual(self._cumplen(["900000001"], [self.fabry]), [])

    def test_no_consulta_la_base_sin_patologias(self):
        with self.assertNumQueries(0):
            self.assertEqual(self._cumplen(["900000001"], []), [])


class AltaConInterseccionV01Tests(TestCase):
    """POST /api/pacientes/ con el CDSS simulado: el servidor autoincluye la intersección V01 ∩ CDSS ∩ D-01 (D-31)."""

    def setUp(self):
        self.medico = usuario("medico-v01-d31", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.cliente = Client()
        self.cliente.force_login(self.medico)
        self.fabry = Patologia.objects.create(nombre="Fabry")
        self.pompe = Patologia.objects.create(nombre="Pompe")

    def _cdss(self, *patologias):
        """CDSS falso que sugiere `patologias` (pares codigo, nombre)."""
        return SimpleNamespace(
            sugerir_patologias=lambda sctids: SimpleNamespace(
                compatible=True, patologias=[SimpleNamespace(codigo=c, nombre=n) for c, n in patologias],
                simulado=True,
            ),
        )

    def _alta(self, sintomas, cdss, patologias=None, tipo_sospecha="Clínica"):
        datos = {
            "dni": "30111222", "nombre": "Ana", "apellido": "Gómez", "fecha_nacimiento": "1990-05-17",
            "telefono": "221-5551234", "email": "ana.gomez@ejemplo.com",
            "resumen_historia_clinica": "Resumen clínico.", "tipo_sospecha": tipo_sospecha,
            "sintomas": [{"sctid": s, "termino_preferido": f"Síntoma {s}"} for s in sintomas],
        }
        if patologias is not None:
            datos["patologias"] = patologias
        obtener = {"cdss": cdss, "apigen": StubApigen(), "snomed": StubSnomed()}
        with patch("integraciones.obtener_cliente", side_effect=lambda nombre, **kw: obtener[nombre]):
            return self.cliente.post("/api/pacientes/", data=json.dumps(datos), content_type="application/json")

    def _guardadas(self):
        return set(DiagnosticoPresuntivo.objects.values_list("id_patologia_id", flat=True))

    def test_cumple_con_el_cardinal_y_se_guarda(self):
        _relacionar(self.fabry, "900000001", CARDINAL)
        r = self._alta(["900000001"], self._cdss(("FABRY", "Fabry")))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk})

    def test_sin_cumplir_v01_no_hay_coincidencias_400_y_no_se_crea_nada(self):
        _relacionar(self.fabry, "900000002", SECUNDARIO)   # un solo secundario: no alcanza
        r = self._alta(["900000002"], self._cdss(("FABRY", "Fabry")))
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(Paciente.objects.exists())
        self.assertFalse(DiagnosticoPresuntivo.objects.exists())

    def test_d31_se_autoincluye_la_coincidencia_que_el_cliente_no_envio(self):
        # Fabry y Pompe cumplen V01 con los mismos Síntomas: el alta guarda las dos aunque el cliente envíe una sola.
        _relacionar(self.fabry, "900000001", CARDINAL)
        _relacionar(self.pompe, "900000001", CARDINAL)
        r = self._alta(["900000001"], self._cdss(("FABRY", "Fabry"), ("POMPE", "Pompe")), patologias=[self.fabry.pk])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk, self.pompe.pk})

    def test_solo_se_guardan_las_que_cumplen_v01(self):
        _relacionar(self.fabry, "900000001", CARDINAL)     # Pompe sugerida por el CDSS, pero sin cumplir V01
        r = self._alta(["900000001"], self._cdss(("FABRY", "Fabry"), ("POMPE", "Pompe")))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk})

    def test_patologia_manual_fuera_de_la_interseccion_se_suma(self):
        _relacionar(self.fabry, "900000001", CARDINAL)
        r = self._alta(["900000001"], self._cdss(("FABRY", "Fabry")), patologias=[self.pompe.pk])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk, self.pompe.pk})

    def test_sospecha_clinica_sin_sintomas_422(self):
        r = self._alta([], self._cdss(("FABRY", "Fabry")))
        self.assertEqual(r.status_code, 422, r.content)
        self.assertFalse(Paciente.objects.exists())

    def test_sospecha_familiar_sin_sintomas_201_sin_consultar_al_cdss(self):
        cdss = SimpleNamespace(sugerir_patologias=lambda sctids: self.fail("No debe consultar al CDSS"))
        r = self._alta([], cdss, tipo_sospecha="Familiar")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertFalse(DiagnosticoPresuntivo.objects.exists())
