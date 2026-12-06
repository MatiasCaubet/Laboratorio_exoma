"""Feature 6 de la fase 06: sospecha familiar asintomática (P-01 provisorio, ESC-38).

Plan: plans/features/pacientes/plan-sospecha-familiar-asintomatica.md. Escenarios: ESC-37, ESC-38, ESC-36; D-10, D-30,
D-31; P-01 y P-19 (abiertos). Criterio provisorio del usuario (2026-11-28): la sospecha familiar sin Síntomas se
registra sin V01, sin consultar al CDSS ni a Apigen y sin Diagnóstico presuntivo. Los SCTID son ficticios. CDSS,
Apigen y SNOMED se simulan: ningún test llama a la red, y los que prueban la excepción fallan si algo los consulta.
"""
import json
from types import SimpleNamespace
from unittest.mock import patch

from django.test import Client, SimpleTestCase, TestCase

from config.factories import usuario
from estudios.estados import TipoSintoma
from estudios.models import DiagnosticoPresuntivo, DiagnosticoPresuntivoGen, Gen, Patologia, Presentar, SeCaracteriza, Sintoma
from integraciones.apigen.stub import StubApigen
from integraciones.snomed.stub import StubSnomed
from usuarios.models import Persona, Rol, Usuario
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE

from . import services
from .models import Familiar, Familiograma, Paciente

CLINICA = services.TIPO_SOSPECHA_CLINICA
FAMILIAR = services.TIPO_SOSPECHA_FAMILIAR


def _sin_consultas_clinicas(nombre, **kwargs):
    """`integraciones.obtener_cliente` para los tests de la excepción: ni el CDSS, ni Apigen, ni SNOMED se consultan."""
    raise AssertionError(f"P-01: no debe consultarse el servicio externo «{nombre}» sin Síntomas.")


class RegistroSinSintomasBase(TestCase):
    """Alta por HTTP contra el endpoint real, con el Médico logueado y el rol Paciente configurado."""

    def setUp(self):
        self.medico = usuario("medico-p01", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.cliente = Client()
        self.cliente.force_login(self.medico)
        self.fabry = Patologia.objects.create(nombre="Fabry")

    def datos(self, **cambios):
        datos = {
            "dni": "30111222", "nombre": "Ana", "apellido": "Gómez", "fecha_nacimiento": "1990-05-17",
            "telefono": "221-5551234", "email": "ana.gomez@ejemplo.com",
            "resumen_historia_clinica": "Refiere un familiar con diagnóstico de Fabry; sin síntomas propios.",
            "tipo_sospecha": FAMILIAR,
        }
        datos.update(cambios)
        return datos

    def familiar(self, **cambios):
        datos = {"codigo_parentesco": 1, "nombre": "Carolina", "apellido": "Gómez", "sexo": "mujer", "edad": 60}
        datos.update(cambios)
        return datos

    def alta(self, datos, obtener=_sin_consultas_clinicas):
        with patch("integraciones.obtener_cliente", side_effect=obtener):
            return self.cliente.post("/api/pacientes/", data=json.dumps(datos), content_type="application/json")

    def assertNadaCreado(self):
        self.assertFalse(Persona.objects.filter(dni="30111222").exists())
        self.assertFalse(Usuario.objects.filter(login="30111222").exists())
        self.assertEqual(Paciente.objects.count(), 0)
        self.assertEqual(Presentar.objects.count(), 0)
        self.assertEqual(DiagnosticoPresuntivo.objects.count(), 0)


class SospechaFamiliarAsintomaticaTests(RegistroSinSintomasBase):
    """ESC-38 (parcial, captura de datos) con el criterio provisorio de P-01."""

    def test_esc38_se_conservan_tipo_de_sospecha_resumen_e_informacion_familiar(self):
        r = self.alta(self.datos(familiares=[self.familiar(), self.familiar(nombre="Martín", sexo="hombre", edad=62)]))
        self.assertEqual(r.status_code, 201, r.content)
        paciente = Paciente.objects.get(pk=r.json()["id_paciente"])
        self.assertEqual(paciente.tipo_sospecha, FAMILIAR)
        self.assertIn("Fabry", paciente.resumen_historia_clinica)
        self.assertEqual(Familiar.objects.filter(id_paciente=paciente).count(), 2)
        self.assertEqual(paciente.version_informacion_familiar, 1)
        self.assertEqual(r.json()["familiograma"]["estado"], "generado")     # el Familiograma sigue siendo O22/ESC-04
        self.assertEqual(Familiograma.objects.filter(id_paciente=paciente).count(), 1)

    def test_esc38_la_ausencia_de_sintomas_no_crea_sintomas_ni_diagnostico_presuntivo(self):
        genes_antes = Gen.objects.count()
        r = self.alta(self.datos(familiares=[self.familiar()]))
        self.assertEqual(r.status_code, 201, r.content)
        paciente = Paciente.objects.get(pk=r.json()["id_paciente"])
        self.assertEqual(Presentar.objects.filter(id_paciente=paciente).count(), 0)
        self.assertEqual(DiagnosticoPresuntivo.objects.filter(id_paciente=paciente).count(), 0)
        self.assertEqual(DiagnosticoPresuntivoGen.objects.count(), 0)
        self.assertEqual(Gen.objects.count(), genes_antes)   # sin Patología no hay Genes obligatorios que registrar

    def test_p01_no_consulta_ni_al_cdss_ni_a_apigen_ni_a_snomed(self):
        # `_sin_consultas_clinicas` hace fallar el test si algún cliente externo se pide.
        for sintomas in (None, []):
            with self.subTest(sintomas=sintomas):
                datos = self.datos() if sintomas is None else self.datos(sintomas=sintomas, dni="30111223",
                                                                        email="otra@ejemplo.com")
                self.assertEqual(self.alta(datos).status_code, 201)

    def test_p01_la_informacion_familiar_sigue_siendo_opcional(self):
        r = self.alta(self.datos())
        self.assertEqual(r.status_code, 201, r.content)
        self.assertIsNone(r.json()["familiograma"])
        self.assertEqual(Familiar.objects.count(), 0)
        self.assertEqual(Familiograma.objects.count(), 0)

    def test_p01_la_respuesta_no_expone_patologias_ni_credenciales(self):
        r = self.alta(self.datos())
        self.assertEqual(set(r.json()), {"id_paciente", "dni", "nombre", "apellido", "existente", "familiograma"})
        self.assertNotIn("contrasena", r.content.decode().lower())

    def test_p01_el_alta_deja_credenciales_con_cambio_obligatorio(self):
        r = self.alta(self.datos())
        usuario_paciente = Usuario.objects.get(login="30111222")
        self.assertTrue(usuario_paciente.debe_cambiar_contrasena)
        self.assertEqual(usuario_paciente.id_rol.nombre, PACIENTE)
        self.assertEqual(Paciente.objects.get(pk=r.json()["id_paciente"]).id_medico_alta, self.medico)

    def test_d30_la_preconfiguracion_del_estudio_queda_vacia_sin_error(self):
        # Alta Estudio (fase 07) precarga solo lo registrado: aquí no hay Patologías. D-30 permite agregarlas allí.
        r = self.alta(self.datos())
        pre = self.cliente.get(f"/api/pacientes/{r.json()['id_paciente']}/preconfiguracion-estudio")
        self.assertEqual(pre.status_code, 200, pre.content)
        self.assertEqual(pre.json()["patologias"], [])

    def test_p01_paciente_existente_se_selecciona_sin_modificarlo(self):
        self.assertEqual(self.alta(self.datos()).status_code, 201)
        r = self.alta(self.datos(tipo_sospecha=CLINICA, resumen_historia_clinica="Otro texto"))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["existente"])
        paciente = Paciente.objects.get()
        self.assertEqual(paciente.tipo_sospecha, FAMILIAR)
        self.assertNotIn("Otro texto", paciente.resumen_historia_clinica)

    def test_esc36_la_excepcion_no_exime_los_datos_obligatorios(self):
        for campo in ("dni", "nombre", "apellido", "fecha_nacimiento", "telefono", "email", "resumen_historia_clinica"):
            with self.subTest(campo=campo):
                datos = self.datos()
                datos[campo] = None
                r = self.alta(datos)
                self.assertEqual(r.status_code, 422, r.content)
                self.assertIsInstance(r.json()["detail"], str)
                self.assertNadaCreado()


class LimitesDeLaExencionTests(RegistroSinSintomasBase):
    """Lo que P-01 NO exime: sospecha Clínica, Patología escrita a mano y sospecha familiar con Síntomas."""

    def relacionar(self, patologia, sctid, tipo):
        sintoma, _ = Sintoma.objects.get_or_create(sctid=sctid, defaults={"termino_preferido": f"Síntoma {sctid}"})
        return SeCaracteriza.objects.create(id_patologia=patologia, id_sintoma=sintoma, tipo=tipo)

    def con_cdss(self, *patologias, compatible=True):
        cdss = SimpleNamespace(sugerir_patologias=lambda sctids: SimpleNamespace(
            compatible=compatible, simulado=True,
            patologias=[SimpleNamespace(codigo=c, nombre=n) for c, n in patologias]))
        clientes = {"cdss": cdss, "apigen": StubApigen(), "snomed": StubSnomed()}
        return lambda nombre, **kw: clientes[nombre]

    def test_esc37_sospecha_clinica_sin_sintomas_422_y_no_se_crea_nada(self):
        for sintomas in (None, []):
            with self.subTest(sintomas=sintomas):
                datos = self.datos(tipo_sospecha=CLINICA)
                if sintomas is not None:
                    datos["sintomas"] = sintomas
                r = self.alta(datos)
                self.assertEqual(r.status_code, 422, r.content)
                self.assertIn("sospecha familiar", r.json()["detail"])
                self.assertNadaCreado()

    def test_d10_no_se_admite_escribir_la_patologia_aun_en_la_sospecha_familiar_asintomatica(self):
        r = self.alta(self.datos(patologias=[self.fabry.pk]))
        self.assertEqual(r.status_code, 422, r.content)
        self.assertNadaCreado()

    def test_la_sospecha_familiar_con_sintomas_sigue_la_regla_general_y_guarda_la_interseccion(self):
        self.relacionar(self.fabry, "900000001", TipoSintoma.CARDINAL)
        r = self.alta(self.datos(sintomas=[{"sctid": "900000001", "termino_preferido": "Síntoma 900000001"}]),
                      obtener=self.con_cdss(("FABRY", "Fabry")))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(list(DiagnosticoPresuntivo.objects.values_list("id_patologia_id", flat=True)),
                         [self.fabry.pk])
        self.assertEqual(Presentar.objects.count(), 1)

    def test_la_sospecha_familiar_con_sintomas_que_no_cumplen_v01_se_bloquea_400(self):
        self.relacionar(self.fabry, "900000002", TipoSintoma.SECUNDARIO)      # un solo Secundario no alcanza
        r = self.alta(self.datos(sintomas=[{"sctid": "900000002", "termino_preferido": "Síntoma 900000002"}]),
                      obtener=self.con_cdss(("FABRY", "Fabry")))
        self.assertEqual(r.status_code, 400, r.content)
        self.assertNadaCreado()

    def test_la_sospecha_familiar_con_sintomas_y_cdss_no_compatible_se_bloquea_400(self):
        self.relacionar(self.fabry, "900000001", TipoSintoma.CARDINAL)
        r = self.alta(self.datos(sintomas=[{"sctid": "900000001", "termino_preferido": "Síntoma 900000001"}]),
                      obtener=self.con_cdss(compatible=False))
        self.assertEqual(r.status_code, 400, r.content)
        self.assertNadaCreado()

    def test_la_vista_previa_sigue_exigiendo_sintomas_y_no_consulta_al_cdss(self):
        with patch("integraciones.obtener_cliente", side_effect=_sin_consultas_clinicas):
            for cuerpo in ({}, {"sintomas": []}):
                r = self.cliente.post("/api/pacientes/patologias-sugeridas/", data=json.dumps(cuerpo),
                                      content_type="application/json")
                self.assertEqual(r.status_code, 422, r.content)

    def test_solo_el_medico_tratante_puede_registrar(self):
        otro = Client()
        otro.force_login(usuario("administrativo-p01", ADMINISTRATIVO))
        with patch("integraciones.obtener_cliente", side_effect=_sin_consultas_clinicas):
            r = otro.post("/api/pacientes/", data=json.dumps(self.datos()), content_type="application/json")
        self.assertEqual(r.status_code, 403)
        self.assertNadaCreado()


class ReglaDeLaExencionTests(SimpleTestCase):
    """`_es_sospecha_familiar_asintomatica`: la regla pura, sin base de datos."""

    def test_solo_familiar_sin_sintomas_esta_eximida(self):
        casos = [
            (FAMILIAR, [], True),
            (FAMILIAR, None, True),
            (FAMILIAR, [SimpleNamespace(sctid="1")], False),
            (CLINICA, [], False),
            (CLINICA, None, False),
            (CLINICA, [SimpleNamespace(sctid="1")], False),
            ("", [], False),
        ]
        for tipo, sintomas, esperado in casos:
            with self.subTest(tipo=tipo, sintomas=sintomas):
                self.assertIs(services._es_sospecha_familiar_asintomatica(tipo, sintomas), esperado)

    def test_los_tipos_de_sospecha_siguen_siendo_los_del_contrato_con_el_frontend(self):
        # El tipo TS `TipoSospecha` espeja estos dos literales (types/index.ts).
        self.assertEqual(services.TIPOS_SOSPECHA, ("Clínica", "Familiar"))
