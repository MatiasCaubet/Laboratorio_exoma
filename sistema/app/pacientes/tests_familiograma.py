"""Tests de las features 7 y 8 de la fase 06: Información familiar (O46) y Familiograma (O22).

Plan: plans/features/pacientes/plan-familiograma.md. Escenarios: ESC-03 ep. 9, ESC-04, ESC-36, ESC-65, ESC-66; D-11 y
CA-02; P-20 (a), P-34 (a), P-43 (alcance provisorio). El módulo se simula con el stub o con un cliente falso, y el
cliente HTTP con httpx.MockTransport: ningún test llama a la red.
"""
import base64
import json
import os
import shutil
import tempfile
from datetime import timedelta
from unittest import mock

import httpx
from django.test import Client, TestCase, override_settings

from config.errores import IntegracionNoDisponible
from config.factories import estudio, usuario
from estudios.models import Manifiesta, Patologia, Sintoma, TieneUnDiagnosticoConocidoDe
from integraciones import obtener_cliente
from integraciones.familiograma.protocolo import (
    FamiliogramaGenerado, InformacionFamiliarNoRepresentable, PersonaFamiliograma,
)
from integraciones.familiograma.stub import StubFamiliograma
from usuarios.models import Persona, Rol
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE

from . import familia
from .models import Familiar, Familiograma, Paciente

_MEDIA = tempfile.mkdtemp(prefix="familiogramas-test-")
SVG = '<svg xmlns="http://www.w3.org/2000/svg"><text>real</text></svg>'


def _generado(svg=SVG, advertencias=(), tipo="image/svg+xml"):
    return FamiliogramaGenerado(tipo_mime=tipo, contenido_base64=base64.b64encode(svg.encode()).decode(),
                                advertencias=list(advertencias))


class _ModuloFalso:
    """Cliente del módulo con respuestas programadas. `efecto` puede ser una excepción o un callable."""

    def __init__(self, efecto=None, generado=None):
        self.efecto = efecto
        self.generado = generado or _generado()
        self.pedidos = []

    def obtener_parentescos(self):
        return StubFamiliograma().obtener_parentescos()

    def generar_familiograma(self, personas):
        self.pedidos.append(personas)
        if isinstance(self.efecto, Exception):
            raise self.efecto
        if callable(self.efecto):
            self.efecto()
        return self.generado


def _modulo(cliente):
    return mock.patch("pacientes.familia.obtener_cliente", return_value=cliente)


@override_settings(MEDIA_ROOT=_MEDIA)
class FamiliogramaBase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA, ignore_errors=True)

    def setUp(self):
        self.medico = usuario("medico-familia", MEDICO_TRATANTE)
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.cliente = Client()
        self.cliente.force_login(self.medico)
        self.fabry = Patologia.objects.create(nombre="Fabry")
        Sintoma.objects.create(sctid="22253000", termino_preferido="Dolor")

    @staticmethod
    def familiar(**cambios):
        datos = {"codigo_parentesco": 1, "nombre": "Carolina", "apellido": "Ruiz", "sexo": "mujer", "edad": 36}
        datos.update(cambios)
        return datos

    def datos_alta(self, **cambios):
        datos = {
            "dni": "40111222", "nombre": "Tomás", "apellido": "Ruiz", "fecha_nacimiento": "2017-03-01",
            "telefono": "221-5550000", "email": "tomas.ruiz@ejemplo.com",
            "resumen_historia_clinica": "Acroparestesias.", "tipo_sospecha": "Familiar",
            # Feature 10 (P-29): Tomás tiene 9 años, así que el alta exige el correo del tutor.
            "correo_tutor": "madre.ruiz@ejemplo.com",
        }
        datos.update(cambios)
        return datos

    def alta(self, datos):
        return self.cliente.post("/api/pacientes/", data=json.dumps(datos), content_type="application/json")

    def put(self, paciente_id, familiares, cliente=None):
        return self.cliente.put(f"/api/pacientes/{paciente_id}/informacion-familiar",
                                data=json.dumps({"familiares": familiares}), content_type="application/json")

    def paciente_con_estudio(self):
        """P-43 (provisorio): el Médico ve al Paciente si tiene al menos un Estudio suyo."""
        e = estudio(medico=self.medico)
        return e.id_paciente


class AltaConInformacionFamiliarTests(FamiliogramaBase):
    def test_esc03_esc04_alta_con_familiares_genera_el_familiograma_inicial(self):
        r = self.alta(self.datos_alta(familiares=[
            self.familiar(sintomas=[{"sctid": "22253000", "termino_preferido": "Dolor"}],
                          diagnosticos=[self.fabry.pk]),
            self.familiar(nombre="Martín", sexo="hombre", edad=43, fallecido=True),
        ]))
        self.assertEqual(r.status_code, 201, r.content)
        cuerpo = r.json()
        self.assertEqual(cuerpo["familiograma"]["estado"], familia.GENERADO)
        self.assertTrue(cuerpo["familiograma"]["simulado"])           # stub en test_settings
        svg = base64.b64decode(cuerpo["familiograma"]["imagen_base64"])
        self.assertIn(b"<svg", svg)
        paciente = Paciente.objects.get(pk=cuerpo["id_paciente"])
        self.assertEqual(paciente.version_informacion_familiar, 1)
        self.assertEqual(Familiar.objects.filter(id_paciente=paciente).count(), 2)
        martin = Familiar.objects.get(id_persona__nombre="Martín")
        self.assertTrue(martin.fallecido)
        self.assertEqual((martin.parentesco, martin.codigo_parentesco), ("progenitor", 1))
        self.assertIsNone(martin.id_persona.dni)
        self.assertEqual(Manifiesta.objects.count(), 1)
        self.assertEqual(TieneUnDiagnosticoConocidoDe.objects.get().id_patologia, self.fabry)
        f = Familiograma.objects.get(id_paciente=paciente)
        self.assertFalse(f.desactualizado)
        self.assertEqual((f.version_origen, f.tipo_contenido), (1, "image/svg+xml"))
        self.assertTrue(f.archivo_pdf.name.endswith(".svg"))

    def test_envio_al_modulo_paciente_como_persona_0_y_familiares_con_codigos(self):
        modulo = _ModuloFalso()
        with _modulo(modulo):
            r = self.alta(self.datos_alta(familiares=[self.familiar(
                sintomas=[{"sctid": "22253000", "termino_preferido": "Dolor"}], diagnosticos=[self.fabry.pk])]))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertFalse(r.json()["familiograma"]["simulado"])
        personas = modulo.pedidos[0]
        self.assertEqual([p.parentesco for p in personas], [0, 1])
        paciente = personas[0]
        self.assertEqual((paciente.nombre, paciente.apellido, paciente.sexo), ("Tomás", "Ruiz", None))
        self.assertGreater(paciente.edad, 8)
        self.assertEqual([(s.codigo, s.nombre) for s in personas[1].sintomas], [("22253000", "Dolor")])
        self.assertEqual([(d.codigo, d.nombre) for d in personas[1].diagnosticos], [(f"PAT-{self.fabry.pk}", "Fabry")])

    def test_alta_sin_informacion_familiar_no_pide_familiograma(self):
        modulo = _ModuloFalso()
        with _modulo(modulo):
            r = self.alta(self.datos_alta())
        self.assertEqual(r.status_code, 201, r.content)
        self.assertIsNone(r.json()["familiograma"])
        self.assertEqual(modulo.pedidos, [])
        self.assertEqual(Familiograma.objects.count(), 0)

    def test_esc36_modulo_caido_no_impide_el_alta(self):
        with _modulo(_ModuloFalso(IntegracionNoDisponible("caído", servicio="Familiograma", http_status=503))):
            r = self.alta(self.datos_alta(familiares=[self.familiar()]))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["familiograma"]["estado"], familia.NO_GENERADO)
        self.assertEqual(r.json()["familiograma"]["mensaje"], familia.MENSAJE_NO_DISPONIBLE)
        self.assertEqual(Familiar.objects.count(), 1)
        self.assertEqual(Familiograma.objects.count(), 0)

    def test_422_del_modulo_se_informa_al_medico_sin_impedir_el_alta(self):
        error = InformacionFamiliarNoRepresentable(
            'El Módulo de familiograma no pudo representar la Información familiar: "Abu Lo" (abuelo/a materno/a) '
            'necesita que haya exactamente un progenitor (parentesco 1) de sexo mujer; hay 0.')
        with _modulo(_ModuloFalso(error)):
            r = self.alta(self.datos_alta(familiares=[self.familiar(codigo_parentesco=3, nombre="Abu", apellido="Lo")]))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["familiograma"]["estado"], familia.NO_GENERADO)
        self.assertIn("Abu Lo", r.json()["familiograma"]["mensaje"])

    def test_respuesta_del_modulo_que_no_es_svg_no_se_guarda(self):
        with _modulo(_ModuloFalso(generado=_generado(svg="no es svg", tipo="image/png"))):
            r = self.alta(self.datos_alta(familiares=[self.familiar()]))
        self.assertEqual(r.json()["familiograma"]["estado"], familia.NO_GENERADO)
        self.assertEqual(Familiograma.objects.count(), 0)

    def test_paciente_existente_ignora_la_informacion_familiar(self):
        self.assertEqual(self.alta(self.datos_alta()).status_code, 201)
        r = self.alta(self.datos_alta(familiares=[self.familiar()]))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["existente"])
        self.assertIsNone(r.json()["familiograma"])
        self.assertEqual(Familiar.objects.count(), 0)

    def test_validaciones_responden_422_sin_registrar_nada(self):
        casos = [
            ({"codigo_parentesco": 0}, "el paciente no se carga como familiar"),
            ({"codigo_parentesco": 16}, "no existe en el catálogo"),
            ({"codigo_parentesco": None}, "parentesco es obligatorio"),
            ({"nombre": "  "}, "el nombre es obligatorio"),
            ({"apellido": ""}, "el apellido es obligatorio"),
            ({"sexo": "otro"}, "hombre, mujer o no_identificado"),
            ({"edad": -1}, "entre 0 y 130"),
            ({"edad": 131}, "entre 0 y 130"),
            ({"diagnosticos": [999999]}, "Patología del catálogo"),
            ({"sintomas": [{"sctid": "abc"}]}, "Familiar 1: El código SNOMED"),
        ]
        for cambio, texto in casos:
            with self.subTest(cambio=cambio):
                r = self.alta(self.datos_alta(familiares=[self.familiar(**cambio)]))
                self.assertEqual(r.status_code, 422, r.content)
                self.assertIn(texto, r.json()["detail"])
        self.assertEqual(Paciente.objects.count(), 0)
        self.assertFalse(Persona.objects.filter(nombre="Carolina").exists())

    def test_tope_de_familiares(self):
        r = self.alta(self.datos_alta(familiares=[self.familiar(codigo_parentesco=9)] * (familia.MAX_FAMILIARES + 1)))
        self.assertEqual(r.status_code, 422)
        self.assertIn(str(familia.MAX_FAMILIARES), r.json()["detail"])

    def test_paciente_menor_sin_correo_de_tutor_422(self):
        r = self.alta(self.datos_alta(correo_tutor=None))
        self.assertEqual(r.status_code, 422, r.content)
        self.assertIn("tutor", r.json()["detail"])

    def test_paciente_mayor_con_correo_de_tutor_422(self):
        r = self.alta(self.datos_alta(fecha_nacimiento="1990-03-01"))
        self.assertEqual(r.status_code, 422, r.content)

class InformacionFamiliarTests(FamiliogramaBase):
    def setUp(self):
        super().setUp()
        self.paciente = self.paciente_con_estudio()

    def test_esc65_esc66_guardar_reemplaza_desactualiza_y_regenera(self):
        r1 = self.put(self.paciente.pk, [self.familiar()])
        self.assertEqual(r1.status_code, 200, r1.content)
        self.assertEqual(r1.json()["generacion"]["estado"], familia.GENERADO)
        self.assertIsNone(r1.json()["generacion"]["imagen_base64"])     # la imagen se pide por GET
        primero = Familiograma.objects.get()

        r2 = self.put(self.paciente.pk, [self.familiar(), self.familiar(codigo_parentesco=9, nombre="Lía")])
        self.assertEqual(r2.status_code, 200, r2.content)
        cuerpo = r2.json()
        self.assertEqual(cuerpo["version"], 2)
        self.assertEqual([f["nombre"] for f in cuerpo["familiares"]], ["Carolina", "Lía"])
        self.assertTrue(cuerpo["familiograma"]["actual"])
        primero.refresh_from_db()
        self.assertTrue(primero.desactualizado)                        # D-11
        self.assertEqual(Familiograma.objects.count(), 2)              # CT-01: historial
        self.assertEqual(Persona.objects.filter(nombre="Carolina").count(), 1)   # se reemplazó, no se duplicó

    def test_ca02_la_siguiente_visualizacion_actual_incluye_al_familiar_agregado(self):
        self.put(self.paciente.pk, [self.familiar()])
        self.put(self.paciente.pk, [self.familiar(), self.familiar(codigo_parentesco=12, nombre="Sol")])
        r = self.cliente.get(f"/api/pacientes/{self.paciente.pk}/familiograma")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["X-Familiograma-Actual"], "true")
        self.assertIn("pareja del paciente", r.content.decode())       # el stub rotula por parentesco

    def test_d11_si_el_modulo_falla_el_anterior_queda_desactualizado(self):
        self.put(self.paciente.pk, [self.familiar()])
        with _modulo(_ModuloFalso(IntegracionNoDisponible("caído", servicio="Familiograma"))):
            r = self.put(self.paciente.pk, [self.familiar(), self.familiar(codigo_parentesco=9, nombre="Lía")])
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["generacion"]["estado"], familia.NO_GENERADO)
        self.assertFalse(r.json()["familiograma"]["actual"])
        self.assertEqual(len(r.json()["familiares"]), 2)               # lo guardado se conserva
        descarga = self.cliente.get(f"/api/pacientes/{self.paciente.pk}/familiograma")
        self.assertEqual(descarga["X-Familiograma-Actual"], "false")

    def test_reintento_genera_uno_actual(self):
        with _modulo(_ModuloFalso(IntegracionNoDisponible("caído", servicio="Familiograma"))):
            self.put(self.paciente.pk, [self.familiar()])
        r = self.cliente.post(f"/api/pacientes/{self.paciente.pk}/familiograma")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["generacion"]["estado"], familia.GENERADO)
        self.assertTrue(r.json()["familiograma"]["actual"])

    def test_carrera_un_familiograma_de_una_version_vieja_no_queda_como_actual(self):
        self.put(self.paciente.pk, [self.familiar()])

        def cambio_concurrente():
            Paciente.objects.filter(pk=self.paciente.pk).update(version_informacion_familiar=99)

        with _modulo(_ModuloFalso(cambio_concurrente)):
            r = self.cliente.post(f"/api/pacientes/{self.paciente.pk}/familiograma")
        self.assertEqual(r.json()["generacion"]["mensaje"], familia.MENSAJE_CARRERA)
        self.assertFalse(r.json()["familiograma"]["actual"])
        self.assertTrue(Familiograma.objects.latest("id_familiograma").desactualizado)

    def test_d11_una_generacion_vieja_que_termina_despues_no_tapa_a_la_actual(self):
        """Carrera inversa: B (v2) queda actual y después termina A (v1). La actual sigue siendo B."""
        self.put(self.paciente.pk, [self.familiar()])                                  # v1
        self.put(self.paciente.pk, [self.familiar(), self.familiar(codigo_parentesco=9, nombre="Lía")])   # v2, actual
        actual = Familiograma.objects.get(version_origen=2)
        vieja = Familiograma.objects.create(
            id_paciente=self.paciente, fecha_generacion=actual.fecha_generacion + timedelta(minutes=5),
            desactualizado=True, version_origen=1, archivo_pdf="familiogramas/vieja.svg")
        info = self.cliente.get(f"/api/pacientes/{self.paciente.pk}/informacion-familiar").json()
        self.assertEqual(info["familiograma"]["id_familiograma"], actual.pk)
        self.assertTrue(info["familiograma"]["actual"])
        r = self.cliente.get(f"/api/pacientes/{self.paciente.pk}/familiograma")
        self.assertEqual(r["X-Familiograma-Actual"], "true")
        self.assertNotEqual(vieja.pk, info["familiograma"]["id_familiograma"])

    def test_error_de_dominio_al_armar_el_pedido_se_informa_sin_lanzar(self):
        self.put(self.paciente.pk, [self.familiar()])
        Familiar.objects.update(codigo_parentesco=None, parentesco="vecino")         # dato previo a la 0002
        r = self.cliente.post(f"/api/pacientes/{self.paciente.pk}/familiograma")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["generacion"]["estado"], familia.NO_GENERADO)

    def test_lista_vacia_borra_la_informacion_y_no_queda_familiograma_actual(self):
        self.put(self.paciente.pk, [self.familiar()])
        r = self.put(self.paciente.pk, [])
        self.assertEqual(r.json()["familiares"], [])
        self.assertEqual(r.json()["generacion"]["estado"], familia.SIN_INFORMACION)
        self.assertFalse(r.json()["familiograma"]["actual"])
        self.assertFalse(Persona.objects.filter(nombre="Carolina").exists())

    def test_get_informacion_familiar(self):
        self.put(self.paciente.pk, [self.familiar(sintomas=[{"sctid": "22253000"}], diagnosticos=[self.fabry.pk])])
        r = self.cliente.get(f"/api/pacientes/{self.paciente.pk}/informacion-familiar")
        self.assertEqual(r.status_code, 200)
        f = r.json()["familiares"][0]
        self.assertEqual(f["sintomas"], [{"sctid": "22253000", "termino_preferido": "Dolor"}])
        self.assertEqual(f["diagnosticos"], [{"id_patologia": self.fabry.pk, "nombre": "Fabry"}])
        self.assertEqual((f["sexo"], f["edad"], f["parentesco"]), ("mujer", 36.0, "progenitor"))
        self.assertIsNone(r.json()["generacion"])

    def test_put_invalido_no_cambia_nada(self):
        self.put(self.paciente.pk, [self.familiar()])
        r = self.put(self.paciente.pk, [self.familiar(codigo_parentesco=0)])
        self.assertEqual(r.status_code, 422)
        self.paciente.refresh_from_db()
        self.assertEqual(self.paciente.version_informacion_familiar, 1)
        self.assertTrue(Familiograma.objects.get().desactualizado is False)

    def test_descarga_cabeceras_y_404_sin_familiograma(self):
        self.assertEqual(self.cliente.get(f"/api/pacientes/{self.paciente.pk}/familiograma").status_code, 404)
        self.put(self.paciente.pk, [self.familiar()])
        r = self.cliente.get(f"/api/pacientes/{self.paciente.pk}/familiograma")
        self.assertEqual(r["Content-Type"], "image/svg+xml")
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'none'", r["Content-Security-Policy"])
        self.assertIn("no-store", r["Cache-Control"])

    def test_parentescos_sin_el_paciente(self):
        r = self.cliente.get("/api/pacientes/parentescos")
        self.assertEqual(r.status_code, 200)
        ids = [p["id"] for p in r.json()["parentescos"]]
        self.assertEqual(ids, list(range(1, 16)))
        self.assertTrue(r.json()["simulado"])


class PermisosTests(FamiliogramaBase):
    def setUp(self):
        super().setUp()
        self.paciente = self.paciente_con_estudio()
        self.rutas = [("get", f"/api/pacientes/{self.paciente.pk}/informacion-familiar"),
                      ("put", f"/api/pacientes/{self.paciente.pk}/informacion-familiar"),
                      ("post", f"/api/pacientes/{self.paciente.pk}/familiograma"),
                      ("get", f"/api/pacientes/{self.paciente.pk}/familiograma")]

    def _llamar(self, cliente, metodo, ruta):
        if metodo == "put":
            return cliente.put(ruta, data=json.dumps({"familiares": []}), content_type="application/json")
        return getattr(cliente, metodo)(ruta)

    def test_otros_roles_403(self):
        for rol in (ADMINISTRATIVO, PACIENTE):
            otro = Client()
            otro.force_login(usuario(f"rol-{rol}", rol))
            for metodo, ruta in [*self.rutas, ("get", "/api/pacientes/parentescos")]:
                with self.subTest(rol=rol, ruta=ruta, metodo=metodo):
                    self.assertEqual(self._llamar(otro, metodo, ruta).status_code, 403)

    def test_medico_sin_estudio_del_paciente_404(self):
        """P-43 provisorio: el Paciente de otro Médico se informa como inexistente."""
        otro = Client()
        otro.force_login(usuario("otro-medico", MEDICO_TRATANTE))
        for metodo, ruta in self.rutas:
            with self.subTest(ruta=ruta, metodo=metodo):
                self.assertEqual(self._llamar(otro, metodo, ruta).status_code, 404)

    def test_sin_sesion_401(self):
        for metodo, ruta in self.rutas:
            with self.subTest(ruta=ruta, metodo=metodo):
                self.assertEqual(self._llamar(Client(), metodo, ruta).status_code, 401)


class ClienteHttpFamiliogramaTests(TestCase):
    URL = "https://familiograma.test/functions/v1/familiograma"

    def _cliente(self, respuesta):
        pedidos = []

        def manejar(request):
            pedidos.append(request)
            return respuesta

        entorno = {"INTEGRACION_FAMILIOGRAMA_MODO": "http", "INTEGRACION_FAMILIOGRAMA_URL": self.URL,
                   "INTEGRACION_FAMILIOGRAMA_KEY": "clave-de-prueba"}
        with mock.patch.dict(os.environ, entorno):
            return obtener_cliente("familiograma", transport=httpx.MockTransport(manejar)), pedidos

    personas = [PersonaFamiliograma(0, "Tomás", "Ruiz", edad=9.5),
                PersonaFamiliograma(3, "Abu", "Lo")]

    def test_422_se_traduce_con_los_detalles_sin_el_codigo(self):
        cuerpo = {"error": {"codigo": "ENTRADA_INVALIDA", "mensaje": "Revisá los campos indicados.", "detalles": [
            {"ruta": "personas.1.parentesco", "mensaje": 'LADO_MATERNO_NO_DEDUCIBLE: "Abu Lo" (abuelo/a materno/a) '
                                                         'necesita un progenitor de sexo mujer; hay 0.'}]}}
        cliente, pedidos = self._cliente(httpx.Response(422, json=cuerpo))
        with self.assertRaises(InformacionFamiliarNoRepresentable) as ctx:
            cliente.generar_familiograma(self.personas)
        self.assertIn('"Abu Lo" (abuelo/a materno/a) necesita', str(ctx.exception))
        self.assertNotIn("LADO_MATERNO", str(ctx.exception))
        self.assertEqual(ctx.exception.status_code, 422)
        enviado = json.loads(pedidos[0].content)
        self.assertEqual(set(enviado), {"personas"})                    # sin opciones.reglaSospecha
        self.assertEqual(pedidos[0].headers["x-api-key"], "clave-de-prueba")
        self.assertEqual(str(pedidos[0].url), self.URL)

    def test_502_del_evaluador_es_no_disponible(self):
        cliente, _ = self._cliente(httpx.Response(502, json={"error": {"codigo": "EVALUADOR_NO_DISPONIBLE"}}))
        with self.assertRaises(IntegracionNoDisponible):
            cliente.generar_familiograma(self.personas)

    def test_parentesco_fuera_del_catalogo_no_llama_al_modulo(self):
        cliente, pedidos = self._cliente(httpx.Response(200, json={}))
        with self.assertRaises(Exception):
            cliente.generar_familiograma([PersonaFamiliograma(0, "A", "B"), PersonaFamiliograma(16, "C", "D")])
        self.assertEqual(pedidos, [])

    def test_catalogo_con_id_no_numerico_es_respuesta_invalida(self):
        cliente, _ = self._cliente(httpx.Response(200, json=[{"id": "x", "parentesco": "progenitor"}]))
        with self.assertRaises(IntegracionNoDisponible):
            cliente.obtener_parentescos()

    def test_200_devuelve_svg_y_advertencias(self):
        cuerpo = {"advertencias": ["catálogo provisorio"],
                  "imagen": {"tipo": "image/svg+xml", "base64": base64.b64encode(SVG.encode()).decode()}}
        cliente, _ = self._cliente(httpx.Response(200, json=cuerpo))
        generado = cliente.generar_familiograma(self.personas)
        self.assertEqual(generado.advertencias, ["catálogo provisorio"])
        self.assertEqual(base64.b64decode(generado.contenido_base64).decode(), SVG)
