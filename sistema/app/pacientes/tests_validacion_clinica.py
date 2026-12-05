"""Feature 5 de la fase 06: V01, validación del Diagnóstico presuntivo con el catálogo propio del core.

D-23 (V01 se conserva y usa el catálogo del Gerente médico, no el criterio del CDSS), O17 I4–I7, O18, O19, O20 I2–I5,
V01 p.9, ESC-37, ESC-51, ESC-52. Plan: plans/features/pacientes/plan-validacion-v01.md.

Los SCTID son ficticios. El CDSS se simula parcheando `pacientes.services._sugerencia_cdss` y Apigen con
`estudios.services.genes_obligatorios_desde_apigen`, como el resto de los tests del alta.
"""
import json
from types import SimpleNamespace
from unittest.mock import patch

from django.test import Client, SimpleTestCase, TestCase

from config.errores import ErrorDeDominio
from config.factories import usuario
from estudios.models import DiagnosticoPresuntivo, Patologia, Sintoma
from usuarios.models import Persona, Rol, Usuario
from usuarios.roles import MEDICO_TRATANTE, PACIENTE

from . import services
from .models import Paciente
from .tests_helpers import catalogo_v01, sintoma

# SCTID ficticios.
CARDINAL_A, SEC_A1, SEC_A2, SEC_A3 = "900000001", "900000002", "900000003", "900000004"
CARDINAL_B, SEC_B1 = "900000011", "900000012"
AJENO = "900000099"


def _p(nombre="X", pk=1):
    return SimpleNamespace(pk=pk, nombre=nombre)


class ReglaV01PuraTests(SimpleTestCase):
    """`_evaluar_v01`: la regla sin base de datos (O17 I7, O18 I3, O19 I3)."""

    CAT = {"1": "Cardinal", "2": "Secundario", "3": "Secundario", "4": "Secundario"}

    def _ev(self, presentes, catalogo=None):
        return services._evaluar_v01(_p(), self.CAT if catalogo is None else catalogo, set(presentes), "Cardinal")

    def test_esc03_el_cardinal_alcanza(self):
        r = self._ev({"1"})
        self.assertTrue(r.cumple)
        self.assertEqual(r.motivo, services.MOTIVO_V01_CARDINAL)

    def test_esc51_dos_secundarios_sin_cardinal_alcanzan(self):
        r = self._ev({"2", "3"})
        self.assertTrue(r.cumple)
        self.assertEqual(r.motivo, services.MOTIVO_V01_SECUNDARIOS)

    def test_esc37_un_solo_secundario_no_alcanza(self):
        r = self._ev({"2"})
        self.assertFalse(r.cumple)
        self.assertEqual(r.motivo, services.MOTIVO_V01_INSUFICIENTE)

    def test_esc37_ningun_sintoma_del_catalogo_no_alcanza(self):
        self.assertFalse(self._ev({"8", "9"}).cumple)

    def test_el_cardinal_mas_un_secundario_cumple_por_el_cardinal(self):
        self.assertEqual(self._ev({"1", "2"}).motivo, services.MOTIVO_V01_CARDINAL)

    def test_tres_secundarios_cumplen(self):
        self.assertTrue(self._ev({"2", "3", "4"}).cumple)

    def test_sin_catalogo_no_se_puede_validar(self):
        r = self._ev({"1", "2", "3"}, catalogo={})
        self.assertFalse(r.cumple)
        self.assertEqual(r.motivo, services.MOTIVO_V01_SIN_CATALOGO)

    def test_un_tipo_que_no_es_cardinal_cuenta_como_secundario_o19(self):
        r = services._evaluar_v01(_p(), {"1": "Cardinal", "2": "Otro", "3": "Otro"}, {"2", "3"}, "Cardinal")
        self.assertTrue(r.cumple)


class MensajeV01Tests(SimpleTestCase):
    def test_nombra_las_patologias_que_no_cumplen_sin_exponer_el_catalogo(self):
        r = services.ResultadoV01(_p("Fabry"), False, services.MOTIVO_V01_INSUFICIENTE)
        mensaje = services.mensaje_v01([r])
        self.assertIn("Fabry", mensaje)
        self.assertIn("cardinal", mensaje)
        self.assertIn("dos", mensaje)

    def test_distingue_la_patologia_sin_catalogo(self):
        r = services.ResultadoV01(_p("Pompe"), False, services.MOTIVO_V01_SIN_CATALOGO)
        mensaje = services.mensaje_v01([r])
        self.assertIn("Pompe", mensaje)
        self.assertIn("catálogo", mensaje)
        self.assertNotIn("no cumplen la validación", mensaje)


class EvaluacionConCatalogoTests(TestCase):
    """`evaluar_validacion_clinica` contra `se_caracteriza` real."""

    def setUp(self):
        self.a = catalogo_v01(Patologia.objects.create(nombre="Patología A"), cardinal=CARDINAL_A,
                              secundarios=[SEC_A1, SEC_A2])
        self.b = catalogo_v01(Patologia.objects.create(nombre="Patología B"), cardinal=CARDINAL_B,
                              secundarios=[SEC_B1])

    def test_solo_cuentan_los_sintomas_de_esa_patologia(self):
        # El Cardinal de B no vale para A (O18: Síntoma principal de ESA Patología).
        r = services.evaluar_validacion_clinica([CARDINAL_B], [self.a])[0]
        self.assertFalse(r.cumple)

    def test_evalua_cada_patologia_por_separado(self):
        ra, rb = services.evaluar_validacion_clinica([CARDINAL_A], [self.a, self.b])
        self.assertTrue(ra.cumple)
        self.assertFalse(rb.cumple)

    def test_sctid_numerico_se_compara_como_texto(self):
        self.assertTrue(services.evaluar_validacion_clinica([int(CARDINAL_A)], [self.a])[0].cumple)

    def test_patologia_sin_catalogo(self):
        vacia = Patologia.objects.create(nombre="Sin catálogo")
        r = services.evaluar_validacion_clinica([CARDINAL_A], [vacia])[0]
        self.assertEqual(r.motivo, services.MOTIVO_V01_SIN_CATALOGO)

    def test_una_sola_consulta_para_todas_las_patologias(self):
        with self.assertNumQueries(1):
            services.evaluar_validacion_clinica([CARDINAL_A], [self.a, self.b])

    def test_sin_patologias_no_consulta(self):
        with self.assertNumQueries(0):
            self.assertEqual(services.evaluar_validacion_clinica([CARDINAL_A], []), [])

    def test_validar_diagnostico_presuntivo_lanza_error_de_dominio_400(self):
        with self.assertRaises(ErrorDeDominio) as ctx:
            services.validar_diagnostico_presuntivo([SEC_A1], [self.a])
        self.assertEqual(ctx.exception.status_code, 400)
        services.validar_diagnostico_presuntivo([SEC_A1, SEC_A2], [self.a])      # no lanza


class AltaConV01Tests(TestCase):
    """POST /api/pacientes/ con Síntomas: V01 en el alta (ESC-03, ESC-37, ESC-51, ESC-52, D-23)."""

    def setUp(self):
        self.medico = usuario("medico-v01", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.cliente = Client()
        self.cliente.force_login(self.medico)
        self.a = catalogo_v01(Patologia.objects.create(nombre="Patología A"), cardinal=CARDINAL_A,
                              secundarios=[SEC_A1, SEC_A2, SEC_A3])
        self.b = catalogo_v01(Patologia.objects.create(nombre="Patología B"), cardinal=CARDINAL_B,
                              secundarios=[SEC_B1])
        for sctid in (AJENO,):
            sintoma(sctid)

    # ---- utilidades
    def _datos(self, sintomas, **cambios):
        datos = {
            "dni": "30111222", "nombre": "Ana", "apellido": "Gómez", "fecha_nacimiento": "1990-05-17",
            "telefono": "221-5551234", "email": "ana.gomez@ejemplo.com",
            "resumen_historia_clinica": "Dolor neuropático desde la infancia.", "tipo_sospecha": "Clínica",
            "sintomas": [{"sctid": s, "termino_preferido": f"Síntoma {s}"} for s in sintomas],
        }
        datos.update(cambios)
        return datos

    def _alta(self, sintomas, sugeridas=None, **cambios):
        """Alta con el CDSS y Apigen simulados. Devuelve (respuesta, mock de Apigen)."""
        sugeridas = [self.a] if sugeridas is None else sugeridas
        estado = services.ESTADO_UNA if len(sugeridas) == 1 else services.ESTADO_VARIAS
        sugerencia = services.SugerenciaPaciente(estado, list(sugeridas), True)
        with patch("pacientes.services._sugerencia_cdss", return_value=sugerencia), \
                patch("estudios.services.genes_obligatorios_desde_apigen") as apigen:
            apigen.side_effect = lambda **kw: SimpleNamespace(
                genes={p.pk: ["GEN1"] for p in kw["patologias"]}, simulado=True)
            respuesta = self.cliente.post("/api/pacientes/", data=json.dumps(self._datos(sintomas, **cambios)),
                                          content_type="application/json")
        return respuesta, apigen

    def _nada_registrado(self):
        self.assertFalse(Persona.objects.filter(dni="30111222").exists())
        self.assertFalse(Usuario.objects.filter(login="30111222").exists())
        self.assertEqual(Paciente.objects.count(), 0)
        self.assertEqual(DiagnosticoPresuntivo.objects.count(), 0)

    # ---- cumple
    def test_esc03_con_el_cardinal_el_alta_se_registra(self):
        r, _ = self._alta([CARDINAL_A])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(DiagnosticoPresuntivo.objects.get().id_patologia, self.a)

    def test_esc51_con_dos_secundarios_y_sin_cardinal_el_alta_se_registra(self):
        r, _ = self._alta([SEC_A1, SEC_A2])
        self.assertEqual(r.status_code, 201, r.content)

    def test_esc52_dos_secundarios_con_sintomas_ajenos_de_relleno(self):
        r, _ = self._alta([AJENO, SEC_A1, SEC_A3])
        self.assertEqual(r.status_code, 201, r.content)

    # ---- no cumple
    def test_esc37_un_solo_secundario_400_y_no_se_registra_nada(self):
        r, _ = self._alta([SEC_A1])
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn("Patología A", r.json()["detail"])
        self._nada_registrado()

    def test_esc37_sintomas_que_no_son_del_catalogo_de_la_patologia_400(self):
        r, _ = self._alta([AJENO])
        self.assertEqual(r.status_code, 400)
        self._nada_registrado()

    def test_el_cardinal_de_otra_patologia_no_habilita_la_sugerida_esc37(self):
        r, _ = self._alta([CARDINAL_B], sugeridas=[self.a])
        self.assertEqual(r.status_code, 400)
        self._nada_registrado()

    def test_patologia_sin_catalogo_400_con_mensaje_propio(self):
        vacia = Patologia.objects.create(nombre="Sin catálogo")
        r, _ = self._alta([CARDINAL_A], sugeridas=[vacia])
        self.assertEqual(r.status_code, 400)
        self.assertIn("catálogo", r.json()["detail"])
        self._nada_registrado()

    def test_el_rechazo_de_v01_no_llama_a_apigen_ni_a_snomed_ni_registra_sintomas_nuevos(self):
        nuevo = "900000555"      # SCTID que no está en el catálogo local: no debe confirmarse en SNOMED
        with patch("pacientes.services._asegurar_sintomas_en_catalogo") as snomed:
            r, apigen = self._alta([nuevo, SEC_A1])
        self.assertEqual(r.status_code, 400, r.content)
        apigen.assert_not_called()
        snomed.assert_not_called()
        self.assertFalse(Sintoma.objects.filter(sctid=nuevo).exists())

    # ---- varias patologías
    def test_varias_todas_las_elegidas_deben_cumplir(self):
        r, _ = self._alta([CARDINAL_A], sugeridas=[self.a, self.b],
                          patologias=[self.a.pk, self.b.pk])
        self.assertEqual(r.status_code, 400)
        self.assertIn("Patología B", r.json()["detail"])
        self.assertNotIn("Patología A", r.json()["detail"])
        self._nada_registrado()

    def test_varias_el_medico_puede_descartar_la_que_no_cumple(self):
        r, _ = self._alta([CARDINAL_A], sugeridas=[self.a, self.b], patologias=[self.a.pk])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(list(DiagnosticoPresuntivo.objects.values_list("id_patologia", flat=True)), [self.a.pk])

    def test_varias_cumplen_todas_se_guardan_todas(self):
        r, _ = self._alta([CARDINAL_A, CARDINAL_B], sugeridas=[self.a, self.b], patologias=[self.a.pk, self.b.pk])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(DiagnosticoPresuntivo.objects.count(), 2)

    # ---- lo que V01 no toca
    def test_sin_sintomas_no_se_evalua_v01_p01_provisorio(self):
        r, _ = self._alta([])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(DiagnosticoPresuntivo.objects.count(), 0)

    def test_paciente_existente_no_se_vuelve_a_validar(self):
        self.assertEqual(self._alta([CARDINAL_A])[0].status_code, 201)
        r, _ = self._alta([AJENO])           # mismo DNI, síntomas que no cumplirían: se lo selecciona sin evaluar
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["existente"])

    def test_la_respuesta_del_alta_no_expone_la_validacion_ni_el_catalogo(self):
        r, _ = self._alta([CARDINAL_A])
        self.assertEqual(set(r.json()), {"id_paciente", "dni", "nombre", "apellido", "existente", "familiograma"})

    def test_403_si_no_es_medico_tratante_antes_de_evaluar(self):
        c = Client()
        c.force_login(usuario("otro-rol", PACIENTE))
        with patch("pacientes.services.validar_diagnostico_presuntivo") as v01:
            r = c.post("/api/pacientes/", data=json.dumps(self._datos([CARDINAL_A])),
                       content_type="application/json")
        self.assertEqual(r.status_code, 403)
        v01.assert_not_called()


class VistaPreviaConV01Tests(TestCase):
    """POST /api/pacientes/patologias-sugeridas/: `cumple_validacion` por Patología (feature 5)."""

    def setUp(self):
        self.medico = usuario("medico-previa", MEDICO_TRATANTE)
        self.cliente = Client()
        self.cliente.force_login(self.medico)
        self.a = catalogo_v01(Patologia.objects.create(nombre="Patología A"), cardinal=CARDINAL_A,
                              secundarios=[SEC_A1, SEC_A2])
        self.b = catalogo_v01(Patologia.objects.create(nombre="Patología B"), cardinal=CARDINAL_B)

    def _previa(self, sintomas, sugerencia):
        with patch("pacientes.services._sugerencia_cdss", return_value=sugerencia), \
                patch("estudios.services.genes_obligatorios_desde_apigen") as apigen:
            apigen.side_effect = lambda **kw: SimpleNamespace(
                genes={p.pk: ["GEN1"] for p in kw["patologias"]}, simulado=True)
            return self.cliente.post(
                "/api/pacientes/patologias-sugeridas/",
                data=json.dumps({"sintomas": [{"sctid": s, "termino_preferido": f"Síntoma {s}"} for s in sintomas]}),
                content_type="application/json")

    def test_indica_por_patologia_si_cumple_v01(self):
        sug = services.SugerenciaPaciente(services.ESTADO_VARIAS, [self.a, self.b], True)
        r = self._previa([CARDINAL_A], sug)
        self.assertEqual(r.status_code, 200, r.content)
        por_id = {p["id_patologia"]: p for p in r.json()["patologias"]}
        self.assertTrue(por_id[self.a.pk]["cumple_validacion"])
        self.assertIsNone(por_id[self.a.pk]["mensaje_validacion"])
        self.assertFalse(por_id[self.b.pk]["cumple_validacion"])
        self.assertIn("Patología B", por_id[self.b.pk]["mensaje_validacion"])

    def test_la_vista_previa_sigue_sin_escribir_nada(self):
        sug = services.SugerenciaPaciente(services.ESTADO_UNA, [self.a], True)
        self._previa([SEC_A1], sug)
        self.assertEqual(Paciente.objects.count(), 0)
        self.assertEqual(DiagnosticoPresuntivo.objects.count(), 0)

    def test_no_compatible_no_trae_patologias_que_validar(self):
        sug = services.SugerenciaPaciente(services.ESTADO_NO_COMPATIBLE, [], True)
        r = self._previa([CARDINAL_A], sug)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["patologias"], [])
        self.assertFalse(r.json()["puede_continuar"])

    def test_el_servicio_devuelve_vacio_si_el_alta_no_puede_continuar(self):
        sug = services.SugerenciaPaciente(services.ESTADO_SIN_COINCIDENCIAS, [], False)
        self.assertEqual(services.validacion_clinica_de_sugerencia(SimpleNamespace(sintomas=[]), sug), {})
