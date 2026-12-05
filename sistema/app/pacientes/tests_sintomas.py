"""Tests de la feature 2 de la fase 06: Síntomas del Paciente en el alta (POST /api/pacientes/).

Adaptados el 2026-11-30 por la feature 3: el alta con síntomas consulta al CDSS, que acá se simula.

Adaptados el 2026-12-03 por la feature 5: el alta con síntomas y Patología sugerida exige V01 (cardinal o dos
secundarios, catálogo propio). `_datos` agrega a todo alta con síntomas el Síntoma Cardinal de Fabry (ya local), de modo
que V01 se cumple y los síntomas bajo prueba son los demás. Así la confirmación de síntomas nuevos en SNOMED se sigue
probando: ocurre cuando V01 se cumple con síntomas locales.

S02 I12, D-09, ESC-03 ep. 3, ESC-36, P-33. V01 y el CDSS se prueban en `tests_validacion_clinica.py` y
`tests_patologias.py`. SNOMED se simula con un cliente falso: ningún test llama a la red.
"""
import json
from types import SimpleNamespace
from unittest.mock import patch

from django.test import Client, TestCase

from config.errores import ErrorDeDominio, IntegracionNoDisponible
from config.factories import usuario
from estudios.models import Patologia, Presentar, Sintoma
from usuarios.models import Persona, Rol, Usuario
from usuarios.roles import MEDICO_TRATANTE, PACIENTE

from . import services
from .models import Paciente
from .tests_helpers import catalogo_v01

# Feature 5: SCTID ficticio del Cardinal de Fabry en estos tests (ningún dato clínico real).
CARDINAL = "800000001"
SINTOMA_CARDINAL = {"sctid": CARDINAL, "termino_preferido": "Cardinal de prueba"}


def _snomed_falso(*candidatos, publicacion="SNOMED-AR 20260820", error=None):
    """Cliente SNOMED falso: `candidatos` son pares (sctid, termino_preferido) que devuelve buscar_sintomas."""
    cliente = SimpleNamespace()
    if error is not None:
        def buscar(consulta, limite):
            raise error
    else:
        def buscar(consulta, limite):
            return SimpleNamespace(
                publicacion=publicacion,
                resultados=[SimpleNamespace(sctid=s, termino_preferido=t) for s, t in candidatos],
            )
    cliente.buscar_sintomas = buscar
    return cliente


def _cdss_falso():
    """CDSS falso para los tests de síntomas: sugiere FABRY. Desde la feature 3 el alta con síntomas lo consulta."""
    cliente = SimpleNamespace()
    cliente.sugerir_patologias = lambda sctids: SimpleNamespace(
        compatible=True, estrategia=None, ranking=[], mensaje=None, simulado=True,
        patologias=[SimpleNamespace(codigo="FABRY", nombre="Enfermedad de Fabry")])
    return cliente


class SintomasEnAltaPacienteTests(TestCase):
    def setUp(self):
        self.medico = usuario("medico-sintomas", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.fabry = Patologia.objects.create(nombre="Fabry")   # feature 3: el alta con síntomas consulta al CDSS
        catalogo_v01(self.fabry, cardinal=CARDINAL)              # feature 5: V01 exige el catálogo de la Patología
        self.cliente = Client()
        self.cliente.force_login(self.medico)

    def _datos(self, **cambios):
        datos = {
            "dni": "30111222", "nombre": "Ana", "apellido": "Gómez", "fecha_nacimiento": "1990-05-17",
            "telefono": "221-5551234", "email": "ana.gomez@ejemplo.com",
            "resumen_historia_clinica": "Dolor neuropático desde la infancia.", "tipo_sospecha": "Clínica",
        }
        datos.update(cambios)
        if datos.get("sintomas"):
            # Feature 5: con síntomas, V01 exige el Cardinal (o dos secundarios) de la Patología sugerida.
            datos["sintomas"] = [SINTOMA_CARDINAL, *datos["sintomas"]]
        return datos

    def _post(self, datos, snomed=None):
        # `integraciones.obtener_cliente` se importa dentro de la función del catálogo: se parchea en el origen.
        # Desde la feature 3 el CDSS se simula aparte (`_sugerencia_cdss`): estos tests prueban solo los síntomas, y
        # `obtener` sigue siendo exclusivamente el cliente SNOMED.
        sugerencia = services.SugerenciaPaciente(services.ESTADO_UNA, [self.fabry], True)
        with patch("pacientes.services._sugerencia_cdss", return_value=sugerencia), \
                patch("estudios.services.genes_obligatorios_desde_apigen",
                      return_value=SimpleNamespace(genes={self.fabry.pk: ["GLA"]}, simulado=True)), \
                patch("integraciones.obtener_cliente", return_value=snomed or _snomed_falso()) as obtener:
            r = self.cliente.post("/api/pacientes/", data=json.dumps(datos), content_type="application/json")
        return r, obtener

    def _sin_registros(self):
        self.assertFalse(Persona.objects.filter(dni="30111222").exists())
        self.assertFalse(Usuario.objects.filter(login="30111222").exists())
        self.assertEqual(Paciente.objects.count(), 0)
        self.assertEqual(Presentar.objects.count(), 0)

    # ---- caso feliz
    def test_esc03_sintoma_del_catalogo_se_asocia_sin_consultar_snomed(self):
        Sintoma.objects.create(sctid="247463004", termino_preferido="Dolor neuropático")
        r, obtener = self._post(self._datos(sintomas=[{"sctid": "247463004", "termino_preferido": "Dolor neuropático"}]))
        self.assertEqual(r.status_code, 201, r.content)
        obtener.assert_not_called()
        paciente = Paciente.objects.get(pk=r.json()["id_paciente"])
        self.assertEqual(set(Presentar.objects.filter(id_paciente=paciente).values_list("id_sintoma_id", flat=True)),
                         {"247463004", CARDINAL})

    def test_esc03_sintoma_nuevo_se_confirma_en_snomed_y_se_registra(self):
        snomed = _snomed_falso(("22253000", "Dolor"), ("999", "Otro"), publicacion="SNOMED-AR 20260820")
        r, _ = self._post(self._datos(sintomas=[{"sctid": "22253000", "termino_preferido": "Dolor"}]), snomed=snomed)
        self.assertEqual(r.status_code, 201, r.content)
        sintoma = Sintoma.objects.get(pk="22253000")
        self.assertEqual(sintoma.termino_preferido, "Dolor")
        self.assertEqual(sintoma.publicacion, "SNOMED-AR 20260820")
        self.assertEqual(Presentar.objects.filter(id_sintoma_id="22253000").count(), 1)

    def test_esc03_se_guarda_lo_que_confirma_snomed_no_lo_que_envia_el_cliente(self):
        snomed = _snomed_falso(("22253000", "Dolor (hallazgo)"))
        r, _ = self._post(self._datos(sintomas=[{"sctid": "22253000", "termino_preferido": "dolor"}]), snomed=snomed)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(Sintoma.objects.get(pk="22253000").termino_preferido, "Dolor (hallazgo)")

    def test_sintomas_repetidos_se_asocian_una_sola_vez(self):
        Sintoma.objects.create(sctid="1001", termino_preferido="Uno")
        r, _ = self._post(self._datos(sintomas=[{"sctid": "1001", "termino_preferido": "Uno"},
                                                {"sctid": "1001", "termino_preferido": "Uno"}]))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(Presentar.objects.filter(id_sintoma_id="1001").count(), 1)
        self.assertEqual(Presentar.objects.count(), 2)   # el Síntoma repetido y el Cardinal

    def test_sin_sintomas_el_alta_sigue_funcionando(self):
        # Sin síntomas (o con lista vacía) no se evalúa V01 (P-01 provisorio, feature 6): el alta no falla acá.
        for datos in (self._datos(), self._datos(dni="30111223", email="b@ejemplo.com", sintomas=[])):
            r, obtener = self._post(datos)
            self.assertEqual(r.status_code, 201, r.content)
            obtener.assert_not_called()
        self.assertEqual(Presentar.objects.count(), 0)

    def test_la_respuesta_no_expone_los_sintomas(self):
        Sintoma.objects.create(sctid="1001", termino_preferido="Uno")
        r, _ = self._post(self._datos(sintomas=[{"sctid": "1001", "termino_preferido": "Uno"}]))
        self.assertEqual(set(r.json()), {"id_paciente", "dni", "nombre", "apellido", "existente", "familiograma"})
        self.assertIsNone(r.json()["familiograma"])   # sin Información familiar (features 7 y 8)

    # ---- 422 (ESC-36)
    def test_esc36_sintoma_sin_codigo_422(self):
        r, _ = self._post(self._datos(sintomas=[{"sctid": "  ", "termino_preferido": "Dolor"}]))
        self.assertEqual(r.status_code, 422)
        self.assertIsInstance(r.json()["detail"], str)
        self._sin_registros()

    def test_esc36_codigo_snomed_no_numerico_422(self):
        for sctid in ("abc", "12.5", "²"):
            r, _ = self._post(self._datos(sintomas=[{"sctid": sctid, "termino_preferido": "Dolor"}]))
            self.assertEqual(r.status_code, 422, sctid)
        self._sin_registros()

    def test_esc36_sintoma_nuevo_sin_termino_422_y_sin_consultar_snomed(self):
        r, obtener = self._post(self._datos(sintomas=[{"sctid": "22253000"}]))
        self.assertEqual(r.status_code, 422)
        obtener.assert_not_called()
        self._sin_registros()

    def test_esc36_demasiados_sintomas_422(self):
        sintomas = [{"sctid": str(1000 + i), "termino_preferido": "Dolor"} for i in range(51)]
        r, _ = self._post(self._datos(sintomas=sintomas))
        self.assertEqual(r.status_code, 422)
        self._sin_registros()

    # ---- SNOMED no confirma / no responde
    def test_snomed_no_confirma_el_codigo_400_y_no_se_crea_nada(self):
        snomed = _snomed_falso(("111", "Otro síntoma"))
        r, _ = self._post(self._datos(sintomas=[{"sctid": "22253000", "termino_preferido": "Dolor"}]), snomed=snomed)
        self.assertEqual(r.status_code, 400)
        # Cumple V01 (tiene el Cardinal): el 400 es de SNOMED, no de la validación clínica.
        self.assertNotIn("validación clínica", r.json()["detail"])
        self.assertFalse(Sintoma.objects.filter(pk="22253000").exists())
        self._sin_registros()

    def test_snomed_caido_503_sin_detalle_del_proveedor_y_sin_alta(self):
        error = IntegracionNoDisponible("timeout", servicio="snomed", detalle_proveedor="secreto-del-proveedor")
        snomed = _snomed_falso(error=error)
        r, _ = self._post(self._datos(sintomas=[{"sctid": "22253000", "termino_preferido": "Dolor"}]), snomed=snomed)
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("secreto-del-proveedor", r.content.decode())
        self._sin_registros()

    # ---- Paciente existente
    def test_paciente_existente_ignora_los_sintomas_y_no_consulta_snomed(self):
        self.assertEqual(self._post(self._datos())[0].status_code, 201)
        r, obtener = self._post(self._datos(sintomas=[{"sctid": "22253000", "termino_preferido": "Dolor"}]))
        self.assertEqual(r.status_code, 200)
        obtener.assert_not_called()
        self.assertEqual(Presentar.objects.count(), 0)
        self.assertFalse(Sintoma.objects.filter(pk="22253000").exists())

    # ---- atomicidad
    def test_atomicidad_si_falla_presentar_no_quedan_persona_ni_usuario_ni_paciente(self):
        Sintoma.objects.create(sctid="1001", termino_preferido="Uno")
        sugerencia = services.SugerenciaPaciente(services.ESTADO_UNA, [self.fabry], True)
        with patch("pacientes.services._sugerencia_cdss", return_value=sugerencia), \
                patch.object(Presentar.objects, "bulk_create", side_effect=RuntimeError("falla simulada")):
            with self.assertRaises(RuntimeError):
                self.cliente.post("/api/pacientes/", content_type="application/json",
                                  data=json.dumps(self._datos(sintomas=[{"sctid": "1001",
                                                                         "termino_preferido": "Uno"}])))
        self._sin_registros()

    # ---- servicio
    def test_servicio_acepta_un_cliente_snomed_inyectado(self):
        from datetime import date
        datos = SimpleNamespace(
            dni="30111222", nombre="Ana", apellido="Gómez", fecha_nacimiento=date(1990, 5, 17),
            telefono="221-5551234", email="ana.gomez@ejemplo.com", resumen_historia_clinica="Resumen",
            tipo_sospecha="Familiar", sintomas=[SimpleNamespace(**SINTOMA_CARDINAL),
                                                SimpleNamespace(sctid="22253000", termino_preferido="Dolor")],
        )
        resultado = services.dar_alta_paciente(actor=self.medico, datos=datos,
                                               cliente_snomed=_snomed_falso(("22253000", "Dolor")),
                                               cliente_cdss=_cdss_falso())
        self.assertTrue(resultado.creado)
        self.assertEqual(Presentar.objects.filter(id_paciente=resultado.paciente).count(), 2)   # Cardinal + Dolor

    def test_servicio_el_error_de_dominio_de_snomed_es_error_de_dominio(self):
        from datetime import date
        datos = SimpleNamespace(
            dni="30111222", nombre="Ana", apellido="Gómez", fecha_nacimiento=date(1990, 5, 17),
            telefono="221-5551234", email="ana.gomez@ejemplo.com", resumen_historia_clinica="Resumen",
            tipo_sospecha="Clínica", sintomas=[SimpleNamespace(**SINTOMA_CARDINAL),
                                               SimpleNamespace(sctid="22253000", termino_preferido="Dolor")],
        )
        with self.assertRaises(ErrorDeDominio):
            services.dar_alta_paciente(actor=self.medico, datos=datos, cliente_snomed=_snomed_falso(("1", "X")),
                                       cliente_cdss=_cdss_falso())
        self._sin_registros()