"""Tests de la feature 3 de la fase 06: Patología sospechada por el CDSS (P-19 provisorio).

D-10, D-23, CA-01, S22, O20, ESC-03 ep. 4-5, ESC-35. Endpoints: POST /api/pacientes/patologias-sugeridas/ (vista
previa) y POST /api/pacientes/ (el alta vuelve a consultar al CDSS). No se prueba V01 (feature 5) ni P-01 completo
(feature 6). El CDSS se simula con un cliente falso: ningún test llama a la red.
"""
import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import Client, TestCase

from config.errores import ErrorDeDominio, IntegracionNoDisponible, IntegracionRechazada
from config.factories import usuario
from estudios.estados import TipoSintoma
from estudios.models import DiagnosticoPresuntivo, DiagnosticoPresuntivoGen, Patologia, Presentar, SeCaracteriza, Sintoma
from integraciones.apigen.stub import StubApigen
from integraciones.snomed.stub import StubSnomed
from usuarios.models import Persona, Rol, Usuario
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE

from . import services
from .models import Paciente

URL_SUGERIR = "/api/pacientes/patologias-sugeridas/"
URL_ALTA = "/api/pacientes/"


def _cdss_falso(*patologias, compatible=True, error=None, simulado=False):
    """Cliente CDSS falso: `patologias` son pares (codigo, nombre). Guarda cada consulta en `llamadas`."""
    cliente = SimpleNamespace(llamadas=[])

    def sugerir(sctids):
        cliente.llamadas.append(list(sctids))
        if error is not None:
            raise error
        return SimpleNamespace(
            compatible=compatible, estrategia="MAYOR_CANTIDAD_SINTOMAS", ranking=[],
            mensaje="texto-del-tercero", simulado=simulado,
            patologias=[SimpleNamespace(codigo=c, nombre=n) for c, n in patologias],
        )

    cliente.sugerir_patologias = sugerir
    return cliente


class _Base(TestCase):
    def setUp(self):
        self.medico = usuario("medico-patologias", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.fabry = Patologia.objects.create(nombre="Fabry")
        self.pompe = Patologia.objects.create(nombre="Pompe")
        self.gaucher = Patologia.objects.create(nombre="Gaucher")
        Sintoma.objects.create(sctid="1001", termino_preferido="Uno")
        Sintoma.objects.create(sctid="1002", termino_preferido="Dos")
        for patologia in (self.fabry, self.pompe, self.gaucher):
            SeCaracteriza.objects.create(
                id_patologia=patologia, id_sintoma_id="1001", tipo=TipoSintoma.CARDINAL,
            )
        self.cliente = Client()
        self.cliente.force_login(self.medico)

    def _datos(self, **cambios):
        datos = {
            "dni": "30111222", "nombre": "Ana", "apellido": "Gómez", "fecha_nacimiento": "1990-05-17",
            "telefono": "221-5551234", "email": "ana.gomez@ejemplo.com",
            "resumen_historia_clinica": "Dolor neuropático desde la infancia.", "tipo_sospecha": "Clínica",
            "sintomas": [{"sctid": "1001", "termino_preferido": "Uno"}],
        }
        datos.update(cambios)
        return datos

    def _post(self, url, datos, cdss=None, cliente=None, apigen=None):
        # SNOMED no debe consultarse en estos tests (los síntomas están en el catálogo): si se pide, KeyError.
        clientes = {
            "cdss": cdss or _cdss_falso(("FABRY", "Enfermedad de Fabry")),
            "apigen": apigen or StubApigen(),
            "snomed": StubSnomed(),
        }
        with patch("integraciones.obtener_cliente", side_effect=lambda nombre, **kw: clientes[nombre]):
            return (cliente or self.cliente).post(url, data=json.dumps(datos), content_type="application/json")

    def _sin_registros(self):
        self.assertFalse(Persona.objects.filter(dni="30111222").exists())
        self.assertFalse(Usuario.objects.filter(login="30111222").exists())
        self.assertEqual(Paciente.objects.count(), 0)
        self.assertEqual(Presentar.objects.count(), 0)
        self.assertEqual(DiagnosticoPresuntivo.objects.count(), 0)


class SugerirPatologiasApiTests(_Base):
    """Vista previa: no escribe nada y clasifica la respuesta del CDSS (P-19 provisorio)."""

    def _sugerir(self, cdss, sintomas=None, apigen=None):
        sintomas = sintomas if sintomas is not None else [{"sctid": "1001", "termino_preferido": "Uno"}]
        return self._post(URL_SUGERIR, {"sintomas": sintomas}, cdss=cdss, apigen=apigen)

    def test_esc03_una_coincidencia(self):
        r = self._sugerir(_cdss_falso(("FABRY", "Enfermedad de Fabry"), simulado=True))
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = r.json()
        self.assertEqual(cuerpo["estado"], "una")
        self.assertTrue(cuerpo["puede_continuar"])
        self.assertEqual(cuerpo["patologias"], [
            {"id_patologia": self.fabry.pk, "nombre": "Fabry"},
        ])
        self.assertTrue(cuerpo["simulado"])

    def test_varias_coincidencias(self):
        r = self._sugerir(_cdss_falso(("FABRY", None), ("POMPE", None)))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["estado"], "varias")
        self.assertTrue(r.json()["puede_continuar"])
        self.assertEqual({p["nombre"] for p in r.json()["patologias"]}, {"Fabry", "Pompe"})

    def test_no_compatible_bloquea_y_no_reenvia_el_texto_del_tercero(self):
        r = self._sugerir(_cdss_falso(compatible=False))
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = r.json()
        self.assertEqual(cuerpo["estado"], "no_compatible")
        self.assertFalse(cuerpo["puede_continuar"])
        self.assertEqual(cuerpo["patologias"], [])
        self.assertNotIn("texto-del-tercero", r.content.decode())

    def test_compatible_pero_ninguna_esta_en_el_catalogo_es_sin_coincidencias(self):
        r = self._sugerir(_cdss_falso(("OTRA", "Enfermedad inexistente")))
        self.assertEqual(r.json()["estado"], "sin_coincidencias")
        self.assertFalse(r.json()["puede_continuar"])

    def test_compatible_con_lista_vacia_es_sin_coincidencias(self):
        self.assertEqual(self._sugerir(_cdss_falso())  .json()["estado"], "sin_coincidencias")

    def test_el_codigo_mps1_se_relaciona_con_mucopolisacaridosis_i(self):
        mps = Patologia.objects.create(nombre="Mucopolisacaridosis I")
        SeCaracteriza.objects.create(id_patologia=mps, id_sintoma_id="1001", tipo=TipoSintoma.CARDINAL)
        r = self._sugerir(_cdss_falso(("MPS1", None)))
        self.assertEqual(r.json()["patologias"], [
            {"id_patologia": mps.pk, "nombre": "Mucopolisacaridosis I"},
        ])

    def test_los_sintomas_repetidos_se_envian_una_sola_vez_y_en_orden(self):
        cdss = _cdss_falso(("FABRY", None))
        self._sugerir(cdss, sintomas=[{"sctid": "1002"}, {"sctid": "1001"}, {"sctid": "1002"}])
        self.assertEqual(cdss.llamadas, [["1002", "1001"]])

    def test_la_respuesta_no_expone_estrategia_ni_codigos(self):
        r = self._sugerir(_cdss_falso(("FABRY", None)))
        self.assertEqual(set(r.json()), {"estado", "puede_continuar", "patologias", "mensaje", "simulado"})
        self.assertNotIn("MAYOR_CANTIDAD_SINTOMAS", r.content.decode())

    def test_vista_previa_no_consulta_apigen_y_conserva_simulado_del_cdss(self):
        apigen = SimpleNamespace(genes_por_patologia=Mock(side_effect=AssertionError("No debe consultar Apigen")))
        r = self._sugerir(_cdss_falso(("FABRY", None), simulado=False), apigen=apigen)
        self.assertFalse(r.json()["simulado"])
        apigen.genes_por_patologia.assert_not_called()

    def test_d30_simulado_true_cuando_solo_cdss_es_stub(self):
        apigen_real = SimpleNamespace(
            genes_por_patologia=lambda codigo: SimpleNamespace(genes=["GLA"], simulado=False),
        )
        r = self._sugerir(_cdss_falso(("FABRY", None), simulado=True), apigen=apigen_real)
        self.assertTrue(r.json()["simulado"])

    def test_la_vista_previa_no_escribe_nada(self):
        self._sugerir(_cdss_falso(("FABRY", None)))
        self._sin_registros()

    # ---- errores
    def test_esc36_sin_sintomas_422_y_no_consulta_al_cdss(self):
        for sintomas in ([], None):
            cdss = _cdss_falso(("FABRY", None))
            r = self._sugerir(cdss, sintomas=sintomas) if sintomas is not None else self._post(URL_SUGERIR, {}, cdss)
            self.assertEqual(r.status_code, 422)
            self.assertIsInstance(r.json()["detail"], str)
            self.assertEqual(cdss.llamadas, [])

    def test_sintoma_con_codigo_invalido_422(self):
        r = self._sugerir(_cdss_falso(("FABRY", None)), sintomas=[{"sctid": "abc"}])
        self.assertEqual(r.status_code, 422)

    def test_403_si_no_es_medico_tratante(self):
        otro = Client()
        otro.force_login(usuario("administrativo-patologias", ADMINISTRATIVO))
        r = self._post(URL_SUGERIR, {"sintomas": [{"sctid": "1001"}]}, cliente=otro)
        self.assertEqual(r.status_code, 403)

    def test_401_sin_sesion(self):
        r = self._post(URL_SUGERIR, {"sintomas": [{"sctid": "1001"}]}, cliente=Client())
        self.assertEqual(r.status_code, 401)

    def test_cdss_caido_503_sin_detalle_del_proveedor(self):
        error = IntegracionNoDisponible("timeout", servicio="cdss", detalle_proveedor="secreto-del-proveedor")
        r = self._sugerir(_cdss_falso(error=error))
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("secreto-del-proveedor", r.content.decode())

    def test_cdss_rechaza_502_sin_detalle_del_proveedor(self):
        error = IntegracionRechazada("rechazo", servicio="cdss", detalle_proveedor="secreto-del-proveedor")
        r = self._sugerir(_cdss_falso(error=error))
        self.assertEqual(r.status_code, 502)
        self.assertNotIn("secreto-del-proveedor", r.content.decode())


class ValidacionClinicaLocalApiTests(_Base):
    """D-31/V01: la vista previa solo incluye la intersección del catálogo local y el CDSS."""

    def test_d31_un_solo_secundario_no_habilita_la_patologia(self):
        SeCaracteriza.objects.filter(id_patologia=self.fabry).update(tipo=TipoSintoma.SECUNDARIO)
        r = self._post(URL_SUGERIR, {"sintomas": [{"sctid": "1001", "termino_preferido": "Uno"}]},
                       cdss=_cdss_falso(("FABRY", None)))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["estado"], "sin_coincidencias")
        self.assertEqual(r.json()["patologias"], [])

    def test_d31_dos_secundarios_de_la_misma_patologia_la_habilitan(self):
        SeCaracteriza.objects.filter(id_patologia=self.fabry).update(tipo=TipoSintoma.SECUNDARIO)
        SeCaracteriza.objects.create(id_patologia=self.fabry, id_sintoma_id="1002", tipo=TipoSintoma.SECUNDARIO)
        r = self._post(URL_SUGERIR, {"sintomas": [
            {"sctid": "1001", "termino_preferido": "Uno"},
            {"sctid": "1002", "termino_preferido": "Dos"},
        ]}, cdss=_cdss_falso(("FABRY", None)))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual([p["id_patologia"] for p in r.json()["patologias"]], [self.fabry.pk])

    def test_d31_no_suma_secundarios_de_patologias_diferentes(self):
        SeCaracteriza.objects.all().delete()
        SeCaracteriza.objects.create(id_patologia=self.fabry, id_sintoma_id="1001", tipo=TipoSintoma.SECUNDARIO)
        SeCaracteriza.objects.create(id_patologia=self.pompe, id_sintoma_id="1002", tipo=TipoSintoma.SECUNDARIO)
        r = self._post(URL_SUGERIR, {"sintomas": [
            {"sctid": "1001", "termino_preferido": "Uno"},
            {"sctid": "1002", "termino_preferido": "Dos"},
        ]}, cdss=_cdss_falso(("FABRY", None), ("POMPE", None)))
        self.assertEqual(r.json()["estado"], "sin_coincidencias")

    def test_d31_descarta_sugerencia_cdss_que_no_cumple_v01(self):
        SeCaracteriza.objects.filter(id_patologia=self.pompe).delete()
        r = self._post(URL_SUGERIR, {"sintomas": [{"sctid": "1001", "termino_preferido": "Uno"}]},
                       cdss=_cdss_falso(("FABRY", None), ("POMPE", None)))
        self.assertEqual([p["id_patologia"] for p in r.json()["patologias"]], [self.fabry.pk])

    def test_d31_no_incluye_una_patologia_local_valida_que_cdss_no_sugirio(self):
        r = self._post(URL_SUGERIR, {"sintomas": [{"sctid": "1001", "termino_preferido": "Uno"}]},
                       cdss=_cdss_falso(("FABRY", None)))
        self.assertEqual([p["id_patologia"] for p in r.json()["patologias"]], [self.fabry.pk])

    def test_d31_una_sexta_patologia_local_queda_fuera_aunque_cdss_la_sugiera(self):
        otra = Patologia.objects.create(nombre="MPS2")
        SeCaracteriza.objects.create(id_patologia=otra, id_sintoma_id="1001", tipo=TipoSintoma.CARDINAL)
        r = self._post(URL_SUGERIR, {"sintomas": [{"sctid": "1001", "termino_preferido": "Uno"}]},
                       cdss=_cdss_falso(("FABRY", None), ("MPS2", "Mucopolisacaridosis II")))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual([p["id_patologia"] for p in r.json()["patologias"]], [self.fabry.pk])

    def test_d31_dos_secundarios_no_anulan_un_no_compatible_del_cdss(self):
        SeCaracteriza.objects.filter(id_patologia=self.fabry).update(tipo=TipoSintoma.SECUNDARIO)
        SeCaracteriza.objects.create(id_patologia=self.fabry, id_sintoma_id="1002", tipo=TipoSintoma.SECUNDARIO)
        r = self._post(URL_SUGERIR, {"sintomas": [
            {"sctid": "1001", "termino_preferido": "Uno"},
            {"sctid": "1002", "termino_preferido": "Dos"},
        ]}, cdss=_cdss_falso(compatible=False))
        self.assertEqual(r.json()["estado"], "no_compatible")


class PatologiaEnAltaPacienteTests(_Base):
    """Alta: el servidor vuelve a consultar al CDSS y guarda el Diagnóstico presuntivo (D-10, CA-01)."""

    def _alta(self, cdss, apigen=None, **cambios):
        return self._post(URL_ALTA, self._datos(**cambios), cdss=cdss, apigen=apigen)

    def _guardadas(self):
        return set(DiagnosticoPresuntivo.objects.values_list("id_patologia_id", flat=True))

    # ---- caso feliz
    def test_esc03_una_patologia_se_autocompleta_aunque_el_cliente_no_la_envie(self):
        cdss = _cdss_falso(("FABRY", "Enfermedad de Fabry"))
        r = self._alta(cdss)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk})
        paciente = Paciente.objects.get(pk=r.json()["id_paciente"])
        self.assertEqual(DiagnosticoPresuntivo.objects.get().id_paciente, paciente)

    def test_d30_endpoint_preconfiguracion_estudio(self):
        alta = self._alta(_cdss_falso(("FABRY", None)))
        self.assertEqual(alta.status_code, 201, alta.content)
        r = self.cliente.get(f"/api/pacientes/{alta.json()['id_paciente']}/preconfiguracion-estudio")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["patologias"], [{
            "id_patologia": self.fabry.pk,
            "nombre": "Fabry",
            "genes_obligatorios": ["GLA"],
        }])

    def test_el_alta_revalida_contra_el_cdss_y_no_confia_en_la_vista_previa(self):
        cdss = _cdss_falso(("FABRY", None))
        r = self._alta(cdss, patologias=[self.fabry.pk])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(cdss.llamadas, [["1001"]])

    def test_d31_varias_se_autoincluyen_todas_aunque_el_cliente_envie_una(self):
        r = self._alta(_cdss_falso(("FABRY", None), ("POMPE", None)), patologias=[self.pompe.pk])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk, self.pompe.pk})

    def test_d31_varias_se_autoincluyen_todas_aunque_el_cliente_envie_dos(self):
        r = self._alta(_cdss_falso(("FABRY", None), ("POMPE", None), ("GAUCHER", None)),
                       patologias=[self.fabry.pk, self.gaucher.pk, self.fabry.pk])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk, self.pompe.pk, self.gaucher.pk})

    def test_la_respuesta_del_alta_no_expone_patologias(self):
        r = self._alta(_cdss_falso(("FABRY", None)))
        self.assertEqual(set(r.json()), {"id_paciente", "dni", "nombre", "apellido", "existente", "familiograma"})

    # ---- P-19 provisorio: bloqueos
    def test_d31_varias_sin_eleccion_del_cliente_se_autoincluyen_todas(self):
        r = self._alta(_cdss_falso(("FABRY", None), ("POMPE", None)))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk, self.pompe.pk})

    def test_patologia_manual_se_suma_a_las_sugeridas_sin_duplicar(self):
        r = self._alta(_cdss_falso(("FABRY", None)), patologias=[self.pompe.pk, self.pompe.pk])
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self._guardadas(), {self.fabry.pk, self.pompe.pk})

    def test_patologia_inexistente_400_y_no_se_crea_nada(self):
        r = self._alta(_cdss_falso(("FABRY", None)), patologias=[999999])
        self.assertEqual(r.status_code, 400)
        self._sin_registros()

    def test_patologia_manual_fuera_de_las_cinco_es_rechazada(self):
        otra = Patologia.objects.create(nombre="MPS2")
        r = self._alta(_cdss_falso(("FABRY", None)), patologias=[otra.pk])
        self.assertEqual(r.status_code, 400)
        self._sin_registros()

    def test_no_compatible_400_y_no_se_crea_nada(self):
        r = self._alta(_cdss_falso(compatible=False))
        self.assertEqual(r.status_code, 400)
        self.assertIn("no son compatibles", r.json()["detail"])
        self._sin_registros()

    def test_sin_coincidencias_en_el_catalogo_400_y_no_se_crea_nada(self):
        r = self._alta(_cdss_falso(("OTRA", "Enfermedad inexistente")))
        self.assertEqual(r.status_code, 400)
        self._sin_registros()

    def test_el_ingreso_manual_nunca_es_el_origen_aunque_el_cdss_bloquee(self):
        r = self._alta(_cdss_falso(compatible=False), patologias=[self.fabry.pk])
        self.assertEqual(r.status_code, 400)
        self._sin_registros()

    def test_cdss_caido_503_sin_alta_ni_detalle_del_proveedor(self):
        error = IntegracionNoDisponible("timeout", servicio="cdss", detalle_proveedor="secreto-del-proveedor")
        r = self._alta(_cdss_falso(error=error))
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("secreto-del-proveedor", r.content.decode())
        self._sin_registros()

    def test_alta_paciente_no_consulta_apigen(self):
        apigen = SimpleNamespace(genes_por_patologia=Mock(side_effect=AssertionError("No debe consultar Apigen")))
        r = self._alta(_cdss_falso(("FABRY", None)), apigen=apigen)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(DiagnosticoPresuntivoGen.objects.count(), 0)
        apigen.genes_por_patologia.assert_not_called()

    def test_d30_preconfiguracion_medico_ajeno_404(self):
        alta = self._alta(_cdss_falso(("FABRY", None)))
        self.assertEqual(alta.status_code, 201)
        otro = Client()
        otro.force_login(usuario("medico-ajeno-preconfiguracion", MEDICO_TRATANTE))
        r = otro.get(f"/api/pacientes/{alta.json()['id_paciente']}/preconfiguracion-estudio")
        self.assertEqual(r.status_code, 404)
        self.assertNotIn("GLA", r.content.decode())
        self.assertNotIn("Fabry", r.content.decode())

    def test_un_bloqueo_del_cdss_no_registra_sintomas_nuevos_en_el_catalogo(self):
        # El CDSS se consulta antes que SNOMED: si bloquea, no queda ningún Síntoma nuevo en el catálogo local.
        r = self._alta(_cdss_falso(compatible=False), sintomas=[{"sctid": "22253000", "termino_preferido": "Dolor"}])
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Sintoma.objects.filter(pk="22253000").exists())

    # ---- compatibilidad con las features 1 y 2 (P-01 provisorio)
    def test_p01_familiar_sin_sintomas_no_consulta_cdss_y_el_alta_sigue_funcionando(self):
        for datos in (
            self._datos(sintomas=None, tipo_sospecha="Familiar"),
            self._datos(sintomas=[], dni="30111223", email="b@ejemplo.com", tipo_sospecha="Familiar"),
        ):
            cdss = _cdss_falso(("FABRY", None))
            r = self._post(URL_ALTA, datos, cdss=cdss)
            self.assertEqual(r.status_code, 201, r.content)
            self.assertEqual(cdss.llamadas, [])
        self.assertEqual(DiagnosticoPresuntivo.objects.count(), 0)

    def test_esc37_clinica_sin_sintomas_422_y_no_consulta_cdss(self):
        cdss = _cdss_falso(("FABRY", None))
        r = self._alta(cdss, sintomas=[])
        self.assertEqual(r.status_code, 422)
        self.assertEqual(cdss.llamadas, [])
        self._sin_registros()

    def test_patologias_sin_sintomas_422(self):
        r = self._alta(_cdss_falso(("FABRY", None)), sintomas=[], patologias=[self.fabry.pk])
        self.assertEqual(r.status_code, 422)
        self.assertIsInstance(r.json()["detail"], str)
        self._sin_registros()

    def test_paciente_existente_no_consulta_al_cdss_ni_cambia_su_diagnostico(self):
        self.assertEqual(self._alta(_cdss_falso(("FABRY", None))).status_code, 201)
        cdss = _cdss_falso(("POMPE", None))
        r = self._alta(cdss)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(cdss.llamadas, [])
        self.assertEqual(self._guardadas(), {self.fabry.pk})

    def test_paciente_existente_clinico_sin_sintomas_se_selecciona_sin_revalidar(self):
        self.assertEqual(self._alta(_cdss_falso(("FABRY", None))).status_code, 201)
        cdss = _cdss_falso(("POMPE", None))
        r = self._alta(cdss, sintomas=[])
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["existente"])
        self.assertEqual(cdss.llamadas, [])

    # ---- atomicidad
    def test_atomicidad_si_falla_el_diagnostico_no_quedan_persona_ni_usuario_ni_paciente(self):
        with patch.object(DiagnosticoPresuntivo.objects, "bulk_create", side_effect=RuntimeError("falla simulada")):
            with self.assertRaises(RuntimeError):
                self._alta(_cdss_falso(("FABRY", None)))
        self._sin_registros()

    # ---- servicio
    def _datos_servicio(self, **cambios):
        datos = dict(
            dni="30111222", nombre="Ana", apellido="Gómez", fecha_nacimiento=date(1990, 5, 17),
            telefono="221-5551234", email="ana.gomez@ejemplo.com", resumen_historia_clinica="Resumen",
            tipo_sospecha="Clínica", sintomas=[SimpleNamespace(sctid="1001", termino_preferido="Uno")],
            patologias=None,
        )
        datos.update(cambios)
        return SimpleNamespace(**datos)

    def test_servicio_acepta_un_cliente_cdss_inyectado(self):
        resultado = services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio(),
                                               cliente_cdss=_cdss_falso(("FABRY", None)))
        self.assertTrue(resultado.creado)
        self.assertEqual(DiagnosticoPresuntivo.objects.get().id_patologia, self.fabry)

    def test_servicio_el_bloqueo_del_cdss_es_error_de_dominio(self):
        with self.assertRaises(ErrorDeDominio):
            services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio(),
                                       cliente_cdss=_cdss_falso(compatible=False))
        self._sin_registros()

    def test_preconfiguracion_consulta_apigen_en_lugar_de_la_instantanea(self):
        resultado = services.dar_alta_paciente(
            actor=self.medico, datos=self._datos_servicio(),
            cliente_cdss=_cdss_falso(("FABRY", None)), cliente_apigen=StubApigen(),
        )
        self.assertFalse(DiagnosticoPresuntivoGen.objects.exists())
        with patch("integraciones.apigen.stub.StubApigen.genes_por_patologia",
                   wraps=StubApigen().genes_por_patologia) as consulta:
            datos = services.preconfiguracion_estudio(actor=self.medico, paciente_id=resultado.paciente.pk)
        consulta.assert_called_once_with("FABRY")
        self.assertEqual(datos, [{
            "id_patologia": self.fabry.pk,
            "nombre": "Fabry",
            "genes_obligatorios": ["GLA"],
        }])


class RelacionCdssConCatalogoTests(TestCase):
    """CT: el código o nombre del CDSS se relaciona con `Patologia.nombre`; ante ambigüedad no se adivina."""

    def _local(self, codigo, nombre, *catalogo):
        pares = [(n, services._normalizar(n)) for n in catalogo]
        return services._patologia_local(SimpleNamespace(codigo=codigo, nombre=nombre), pares)

    def test_normaliza_tildes_mayusculas_y_signos(self):
        self.assertEqual(services._normalizar("  Pompé (Glucogenosis II) "), "pompe glucogenosis ii")
        self.assertEqual(services._normalizar(None), "")

    def test_coincide_por_nombre_exacto_sin_tildes(self):
        self.assertEqual(self._local("X", "ENFERMEDAD DE FABRY", "Enfermedad de Fabry", "Pompe"), "Enfermedad de Fabry")

    def test_coincide_por_codigo_como_palabra_del_nombre(self):
        self.assertEqual(self._local("GAUCHER", None, "Enfermedad de Gaucher", "Pompe"), "Enfermedad de Gaucher")

    def test_coincide_por_alias_de_codigo(self):
        self.assertEqual(self._local("MPS1", None, "Mucopolisacaridosis I", "Gaucher"), "Mucopolisacaridosis I")

    def test_ambiguo_no_elige_ninguna(self):
        self.assertIsNone(self._local("FABRY", None, "Fabry tipo 1", "Fabry tipo 2"))

    def test_sin_relacion_devuelve_none(self):
        self.assertIsNone(self._local("OTRA", "Otra enfermedad", "Fabry"))

    def test_un_codigo_corto_no_coincide_por_subcadena(self):
        self.assertIsNone(self._local("AB", None, "ASMD ab"))