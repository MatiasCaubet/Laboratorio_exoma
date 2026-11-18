"""Tests de la fase 03: fábrica stub/HTTP, contratos de cada adaptador y simuladores.

Los clientes HTTP se prueban con httpx.MockTransport: ninguna prueba llama a servicios reales ni usa
credenciales (GenLab §16.3: un mock no es una prueba remota).
"""
import base64
import json
import os
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import httpx
from django.test import SimpleTestCase
from django.utils import timezone

from config.errores import ErrorDeDominio, IntegracionNoDisponible, IntegracionRechazada
from integraciones import INTEGRACIONES, obtener_cliente
from integraciones.avisos import stub as avisos_stub
from integraciones.familiograma.protocolo import PersonaFamiliograma
from integraciones.fedex import stub as fedex_stub
from integraciones.recorridos.protocolo import Coordenada
from integraciones.vouchers import stub as vouchers_stub

URL = "https://proveedor.test"

_aislamiento = None


def setUpModule():
    """Aísla todo el módulo del .env local: sin INTEGRACION_* ni SNOMED_API_KEY, cada integración
    queda en su modo por defecto y ningún test puede llamar a un servicio real (revisión F3)."""
    global _aislamiento
    limpio = {k: v for k, v in os.environ.items()
              if not k.startswith("INTEGRACION_") and k != "SNOMED_API_KEY"}
    _aislamiento = mock.patch.dict(os.environ, limpio, clear=True)
    _aislamiento.start()


def tearDownModule():
    _aislamiento.stop()


def entorno(api, modo="http", **extras):
    valores = {f"INTEGRACION_{api.upper()}_MODO": modo, f"INTEGRACION_{api.upper()}_URL": URL,
               f"INTEGRACION_{api.upper()}_KEY": "clave-de-prueba"}
    valores.update({f"INTEGRACION_{api.upper()}_{k}": v for k, v in extras.items()})
    return mock.patch.dict(os.environ, valores)


class Registro:
    """Transporte simulado que guarda los pedidos para inspeccionarlos."""

    def __init__(self, *respuestas):
        self.respuestas = list(respuestas)
        self.pedidos = []

    def __call__(self, request):
        self.pedidos.append(request)
        respuesta = self.respuestas.pop(0) if len(self.respuestas) > 1 else self.respuestas[0]
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    @property
    def transport(self):
        return httpx.MockTransport(self)


class FabricaTests(SimpleTestCase):
    def test_todas_las_integraciones_tienen_stub_por_defecto(self):
        limpio = {k: v for k, v in os.environ.items() if not k.startswith("INTEGRACION_")}
        with mock.patch.dict(os.environ, limpio, clear=True):
            for nombre in INTEGRACIONES:
                if nombre == "snomed":
                    continue
                clase = type(obtener_cliente(nombre)).__name__
                self.assertTrue(clase.startswith(("Stub", "Simulador")), clase)

    def test_snomed_por_defecto_es_http_d09(self):
        limpio = {k: v for k, v in os.environ.items() if not k.startswith("INTEGRACION_")}
        with mock.patch.dict(os.environ, limpio, clear=True):
            self.assertEqual(type(obtener_cliente("snomed")).__name__, "ClienteHttpSnomed")

    def test_snomed_acepta_alias_del_instructivo_y_url_publica(self):
        limpio = {k: v for k, v in os.environ.items() if not k.startswith("INTEGRACION_")}
        limpio["SNOMED_API_KEY"] = "clave-alias"
        with mock.patch.dict(os.environ, limpio, clear=True):
            cliente = obtener_cliente("snomed")
        self.assertEqual(cliente.configuracion.clave, "clave-alias")
        self.assertTrue(cliente.configuracion.url.endswith("/functions/v1/terminologia"))

    def test_modo_http_sin_configuracion_no_cae_en_stub(self):
        with mock.patch.dict(os.environ, {"INTEGRACION_CDSS_MODO": "http", "INTEGRACION_CDSS_URL": "",
                                          "INTEGRACION_CDSS_KEY": ""}):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("cdss").sugerir_patologias(["247398009"])

    def test_modo_invalido(self):
        with mock.patch.dict(os.environ, {"INTEGRACION_CDSS_MODO": "real"}):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("cdss")

    def test_integracion_desconocida(self):
        with self.assertRaises(ValueError):
            obtener_cliente("inexistente")


class TransporteComunTests(SimpleTestCase):
    def cliente_snomed(self, registro):
        with entorno("snomed"):
            return obtener_cliente("snomed", transport=registro.transport)

    def test_reintento_limitado_de_lectura_ante_503(self):
        registro = Registro(httpx.Response(503, json={"detalle": "caída"}),
                            httpx.Response(200, json={"resultados": []}))
        cliente = self.cliente_snomed(registro)
        cliente.espera_reintento = 0
        self.assertEqual(cliente.buscar_sintomas("fiebre").resultados, [])
        self.assertEqual(len(registro.pedidos), 2)

    def test_error_de_red_es_no_disponible(self):
        cliente = self.cliente_snomed(Registro(httpx.ConnectError("sin red")))
        cliente.espera_reintento = 0
        with self.assertRaises(IntegracionNoDisponible):
            cliente.buscar_sintomas("fiebre")

    def test_credenciales_invalidas_no_exponen_detalle(self):
        cliente = self.cliente_snomed(Registro(httpx.Response(401, json={"detalle": "clave X"})))
        with self.assertRaises(IntegracionNoDisponible) as ctx:
            cliente.buscar_sintomas("fiebre")
        self.assertNotIn("clave X", str(ctx.exception))

    def test_rechazo_conserva_detalle_del_proveedor_solo_internamente(self):
        cliente = self.cliente_snomed(Registro(httpx.Response(400, json={"detalle": "q muy corta"})))
        with self.assertRaises(IntegracionRechazada) as ctx:
            cliente.buscar_sintomas("fie")
        self.assertEqual(ctx.exception.detalle_proveedor, "q muy corta")
        self.assertNotIn("q muy corta", str(ctx.exception))

    def test_cuerpo_no_json(self):
        cliente = self.cliente_snomed(Registro(httpx.Response(200, text="<html>")))
        with self.assertRaises(IntegracionNoDisponible):
            cliente.buscar_sintomas("fiebre")


class SnomedTests(SimpleTestCase):
    def test_contrato_http_d09(self):
        registro = Registro(httpx.Response(200, json={
            "publicacion": "2026-08-20",
            "resultados": [{"sctid": 386661006, "termino_preferido": "fiebre", "estrategia": "exacta",
                            "similitud": None, "origen": "snomed"},
                           {"sctid": "267036007", "termino_preferido": "disnea", "estrategia": "semantica",
                            "termino_coincidente": "falta de aire", "similitud": 0.93}]}))
        with entorno("snomed"):
            resultado = obtener_cliente("snomed", transport=registro.transport).buscar_sintomas("fiebre", 5)
        pedido = registro.pedidos[0]
        self.assertEqual(pedido.url.path, "/sintomas")
        self.assertEqual(pedido.url.params["q"], "fiebre")
        self.assertEqual(pedido.url.params["limite"], "5")
        self.assertEqual(pedido.headers["X-API-Key"], "clave-de-prueba")
        self.assertEqual(pedido.headers["x-region"], "us-east-1")
        self.assertEqual(resultado.resultados[0].sctid, "386661006")       # SCTID como texto
        self.assertIsNone(resultado.resultados[0].similitud)
        self.assertEqual(resultado.publicacion, "2026-08-20")
        self.assertFalse(resultado.simulado)

    def test_lista_vacia_no_es_error(self):
        with entorno("snomed"):
            cliente = obtener_cliente("snomed", transport=Registro(httpx.Response(200, json={"resultados": []})).transport)
            self.assertEqual(cliente.buscar_sintomas("zzz").resultados, [])

    def test_stub_exacta_y_prefijos_marcados_simulados(self):
        with entorno("snomed", modo="stub"):
            resultado = obtener_cliente("snomed").buscar_sintomas("fiebre", 3)
        self.assertTrue(resultado.simulado)
        self.assertEqual(resultado.resultados[0].estrategia, "exacta")
        self.assertEqual(len(resultado.resultados), 3)


class CdssTests(SimpleTestCase):
    def test_http_no_compatible_y_lista_multiple_p19(self):
        registro = Registro(httpx.Response(200, json={"compatible": True, "estrategia": "MAYOR_CANTIDAD_SINTOMAS",
                                                      "patologias": ["FABRY", {"codigo": "GAUCHER"}],
                                                      "ranking": [], "mensaje": None}))
        with entorno("cdss"):
            sugerencia = obtener_cliente("cdss", transport=registro.transport).sugerir_patologias(["247398009"])
        self.assertEqual(json.loads(registro.pedidos[0].content), {"sintomas": ["247398009"]})
        self.assertEqual(registro.pedidos[0].url.path, "/api/v1/diagnostico")
        self.assertEqual([p.codigo for p in sugerencia.patologias], ["FABRY", "GAUCHER"])   # sin elegir una

    def test_stub_dos_caminos(self):
        with entorno("cdss", modo="stub"):
            cliente = obtener_cliente("cdss")
            self.assertTrue(cliente.sugerir_patologias(["247398009"]).compatible)
            no_compatible = cliente.sugerir_patologias(["386661006"])
        self.assertFalse(no_compatible.compatible)
        self.assertEqual(no_compatible.patologias, [])
        self.assertTrue(no_compatible.simulado)

    def test_p28_no_se_expone_cambio_de_estrategia(self):
        for modo in ("stub", "http"):
            with entorno("cdss", modo=modo):
                self.assertFalse(hasattr(obtener_cliente("cdss"), "cambiar_estrategia"))


class ApigenTests(SimpleTestCase):
    def test_http_variantes_con_content_range_y_apikey(self):
        registro = Registro(httpx.Response(200, headers={"Content-Range": "0-0/3662"}, json=[
            {"id": "GAA:c.-32-13T>G", "hgvs_c": "c.-32-13T>G", "proteina": None, "clasificacion": "patogenica"}]))
        with entorno("apigen"):
            pagina = obtener_cliente("apigen", transport=registro.transport).variantes_por_gen("gaa", limite=1)
        pedido = registro.pedidos[0]
        self.assertEqual(pedido.headers["apikey"], "clave-de-prueba")
        self.assertNotIn("authorization", pedido.headers)
        self.assertEqual(pedido.url.params["gen"], "eq.GAA")
        self.assertEqual(pagina.total, 3662)
        self.assertEqual(pagina.variantes[0].identificador, "GAA:c.-32-13T>G")

    def test_http_genes_por_patologia_con_grupo(self):
        registro = Registro(httpx.Response(200, json=["GAA"]))
        with entorno("apigen", GRUPO_ID="grupo-configurado"):
            genes = obtener_cliente("apigen", transport=registro.transport).genes_por_patologia("POMPE")
        self.assertEqual(json.loads(registro.pedidos[0].content),
                         {"p_patologia": "POMPE", "p_grupo_id": "grupo-configurado"})
        self.assertEqual(genes.genes, ["GAA"])

    def test_gen_invalido_no_inyecta_operadores(self):
        with entorno("apigen"):
            with self.assertRaises(IntegracionRechazada):
                obtener_cliente("apigen", transport=Registro(httpx.Response(200, json=[])).transport
                                ).buscar_genes("GA*,or=(x)")

    def test_p31_no_expone_diagnostico(self):
        with entorno("apigen", modo="stub"):
            cliente = obtener_cliente("apigen")
        for operacion in ("confirma_diagnostico", "resultado_diagnostico", "hallazgos_secundarios", "alta_patologia"):
            self.assertFalse(hasattr(cliente, operacion))

    def test_stub_genes_de_las_cinco_patologias_d01(self):
        with entorno("apigen", modo="stub"):
            cliente = obtener_cliente("apigen")
            for codigo in ("FABRY", "POMPE", "GAUCHER", "MPS1", "ASMD"):
                self.assertTrue(cliente.genes_por_patologia(codigo).genes)
            self.assertTrue(cliente.variantes_por_gen("GAA").simulado)
            with self.assertRaises(IntegracionRechazada):
                cliente.genes_por_patologia("MPS2")


class FamiliogramaTests(SimpleTestCase):
    personas = [PersonaFamiliograma(0, "Tomás", "Ruiz", "hombre", 9),
                PersonaFamiliograma(1, "Martín", "Ruiz", "hombre", 43, fallecido=True)]

    def test_exactamente_un_paciente(self):
        with entorno("familiograma", modo="stub"):
            cliente = obtener_cliente("familiograma")
            with self.assertRaises(ErrorDeDominio):
                cliente.generar_familiograma([PersonaFamiliograma(1, "Ana", "Ruiz")])

    def test_http_post_a_la_base_exacta(self):
        registro = Registro(httpx.Response(200, json={"advertencias": ["catálogo provisorio"],
                                                      "imagen": {"tipo": "image/svg+xml", "base64": "PHN2Zz4="}}))
        with entorno("familiograma"):
            resultado = obtener_cliente("familiograma", transport=registro.transport).generar_familiograma(self.personas)
        self.assertEqual(str(registro.pedidos[0].url), URL)
        self.assertEqual(registro.pedidos[0].headers["x-api-key"], "clave-de-prueba")
        self.assertEqual(json.loads(registro.pedidos[0].content)["personas"][1]["fallecido"], True)
        self.assertEqual(resultado.advertencias, ["catálogo provisorio"])

    def test_stub_svg_valido(self):
        with entorno("familiograma", modo="stub"):
            resultado = obtener_cliente("familiograma").generar_familiograma(self.personas)
            self.assertEqual(len(obtener_cliente("familiograma").obtener_parentescos().parentescos), 16)
        self.assertIn(b"SIMULADO", base64.b64decode(resultado.contenido_base64))
        self.assertTrue(resultado.simulado)


class VouchersTests(SimpleTestCase):
    def setUp(self):
        vouchers_stub.reiniciar()

    def test_stub_crear_validar_y_utilizar(self):
        cliente = obtener_cliente("vouchers")
        cupon = cliente.crear_cupon(Decimal("20"))
        self.assertTrue(cliente.validar_cupon(cupon.codigo).valido)
        self.assertTrue(cliente.marcar_utilizado(cupon.codigo).valido)
        self.assertFalse(cliente.validar_cupon(cupon.codigo).valido)
        self.assertFalse(cliente.marcar_utilizado(cupon.codigo).valido)
        self.assertFalse(cliente.validar_cupon("SIM-999999").valido)

    def test_porcentaje_fuera_de_rango(self):
        with self.assertRaises(ErrorDeDominio):
            obtener_cliente("vouchers").crear_cupon(Decimal("0"))

    def test_http_sin_contrato(self):
        with entorno("vouchers"):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("vouchers").validar_cupon("X")


class ObrasSocialesTests(SimpleTestCase):
    def test_http_catalogo(self):
        registro = Registro(httpx.Response(200, json={
            "datos": [{"id": "uuid-1", "rnos_codigo": "DEMO-001", "nombre": "OSDE", "sigla": "OSDE",
                       "porcentaje_cobertura": 80}], "pagina": 1, "por_pagina": 20, "total": 1, "total_paginas": 1}))
        with entorno("obras_sociales"):
            pagina = obtener_cliente("obras_sociales", transport=registro.transport).listar_obras_sociales(
                buscar="osde", por_pagina=500)
        self.assertEqual(registro.pedidos[0].url.params["por_pagina"], "100")
        self.assertEqual(registro.pedidos[0].url.params["buscar"], "osde")
        self.assertEqual(pagina.obras_sociales[0].porcentaje_cobertura_informado, Decimal("80"))

    def test_d25_no_expone_solicitudes_ni_demandas(self):
        cliente = obtener_cliente("obras_sociales")
        for operacion in ("crear_solicitud", "autorizar", "rechazar", "cargar_demanda"):
            self.assertFalse(hasattr(cliente, operacion))

    def test_stub_busqueda(self):
        pagina = obtener_cliente("obras_sociales").listar_obras_sociales(buscar="demo-010")
        self.assertEqual([o.nombre for o in pagina.obras_sociales], ["Federada Salud"])
        self.assertTrue(pagina.simulado)


class AvisosTests(SimpleTestCase):
    datos = dict(asunto="Resultado disponible", mensaje="Ya podés consultar la web.",
                 destinatarios=["paciente@example.com"], clave_idempotencia="evento-1")

    def setUp(self):
        avisos_stub.reiniciar()

    def test_http_idempotency_key_y_solo_correo_p30(self):
        registro = Registro(httpx.Response(202, json={"id": "696a0cfc-4925-4ee1-8426-41eb5040a0ea",
                                                      "estado": "pendiente", "creado": True}))
        with entorno("avisos"):
            aceptado = obtener_cliente("avisos", transport=registro.transport).enviar_aviso(**self.datos)
        pedido = registro.pedidos[0]
        self.assertEqual(pedido.headers["Idempotency-Key"], "evento-1")
        self.assertEqual(json.loads(pedido.content)["destinatarios"], [{"canal": "email", "destino": "paciente@example.com"}])
        self.assertTrue(aceptado.creado)

    def test_stub_idempotencia(self):
        cliente = obtener_cliente("avisos")
        primero = cliente.enviar_aviso(**self.datos)
        repetido = cliente.enviar_aviso(**self.datos)
        self.assertEqual(primero.id, repetido.id)
        self.assertFalse(repetido.creado)
        with self.assertRaises(IntegracionRechazada):
            cliente.enviar_aviso(**{**self.datos, "mensaje": "otro contenido"})
        self.assertEqual(cliente.consultar_aviso(primero.id).estado, "pendiente")

    def test_validacion_previa(self):
        with self.assertRaises(ErrorDeDominio):
            obtener_cliente("avisos").enviar_aviso(**{**self.datos, "destinatarios": []})


class ChatbotTests(SimpleTestCase):
    def test_http_headers_y_token(self):
        registro = Registro(httpx.Response(200, json={"respuesta": "texto", "conversacion_id": "c1",
                                                      "tipo": "derivar_medico"}))
        with entorno("chatbot", TOKEN="token-grupo"):
            respuesta = obtener_cliente("chatbot", transport=registro.transport).consultar("¿Qué es un exoma?")
        self.assertEqual(registro.pedidos[0].headers["apikey"], "clave-de-prueba")
        self.assertEqual(registro.pedidos[0].headers["x-chatbot-token"], "token-grupo")
        self.assertEqual(respuesta.tipo, "derivar_medico")

    def test_http_sin_token_no_configurado(self):
        with entorno("chatbot", TOKEN=""):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("chatbot").consultar("hola")

    def test_mensaje_vacio_o_largo(self):
        cliente = obtener_cliente("chatbot")
        for mensaje in ("   ", "x" * 1001):
            with self.assertRaises(ErrorDeDominio):
                cliente.consultar(mensaje)


class RecorridosTests(SimpleTestCase):
    puntos = [Coordenada(-38.7196, -62.2724), Coordenada(-38.0055, -57.5562),
              Coordenada(-37.3217, -59.1332), Coordenada(-34.9214, -57.9545)]

    def test_http_conserva_extremos(self):
        salida = [self.puntos[0], self.puntos[2], self.puntos[1], self.puntos[3]]
        registro = Registro(httpx.Response(200, json={"coordenadas": [{"lat": c.lat, "lon": c.lon} for c in salida]}))
        with entorno("recorridos"):
            recorrido = obtener_cliente("recorridos", transport=registro.transport).optimizar(self.puntos)
        self.assertEqual(recorrido.coordenadas, salida)

    def test_http_respuesta_inconsistente(self):
        registro = Registro(httpx.Response(200, json={"coordenadas": [{"lat": 0, "lon": 0}]}))
        with entorno("recorridos"):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("recorridos", transport=registro.transport).optimizar(self.puntos)

    def test_stub_no_reordena(self):
        self.assertEqual(obtener_cliente("recorridos").optimizar(self.puntos).coordenadas, self.puntos)


class FedexTests(SimpleTestCase):
    def setUp(self):
        fedex_stub.reiniciar()

    def test_http_envia_hora_argentina_sin_zona_d24(self):
        fecha = timezone.now().replace(microsecond=0) + timedelta(days=2)
        registro = Registro(httpx.Response(201, json={"mensaje": "ok", "retiro": {
            "id": "f274b15b-c227-4211-a554-4f367bb4e1ae", "lugar": "La Plata",
            "fecha_programada": "2030-01-01T15:00:00-03:00",
            "url_seguimiento": f"{URL}/retiros/f274b15b-c227-4211-a554-4f367bb4e1ae"}}))
        with entorno("fedex", USER="usuario", PASSWORD="secreto"):
            retiro = obtener_cliente("fedex", transport=registro.transport).programar_retiro(
                lugar="La Plata", fecha_programada=fecha)
        enviado = json.loads(registro.pedidos[0].content)["fecha_programada"]
        self.assertNotIn("+", enviado)
        self.assertFalse(enviado.endswith("Z"))
        self.assertTrue(registro.pedidos[0].headers["authorization"].startswith("Basic "))
        self.assertTrue(retiro.url_seguimiento.endswith(retiro.id))

    def test_fecha_pasada_rechazada_antes_de_llamar(self):
        registro = Registro(httpx.Response(201, json={}))
        with entorno("fedex", USER="u", PASSWORD="p"):
            with self.assertRaises(ErrorDeDominio):
                obtener_cliente("fedex", transport=registro.transport).programar_retiro(
                    lugar="La Plata", fecha_programada=timezone.now() - timedelta(hours=1))
        self.assertEqual(registro.pedidos, [])

    def test_stub_programado_luego_retirado(self):
        cliente = obtener_cliente("fedex")
        retiro = cliente.programar_retiro(lugar="La Plata", fecha_programada=timezone.now() + timedelta(hours=1))
        self.assertEqual(cliente.consultar_estado(retiro.id).estado, "PROGRAMADO")
        with mock.patch("integraciones.fedex.stub.timezone.now",
                        return_value=timezone.now() + timedelta(hours=2)):
            self.assertEqual(cliente.consultar_estado(retiro.id).estado, "RETIRADO")

    def test_stub_sin_estado_y_id_invalido(self):
        # CT fase 10: el id codifica la fecha; una instancia nueva (otro proceso) consulta igual.
        retiro = obtener_cliente("fedex").programar_retiro(
            lugar="La Plata", fecha_programada=timezone.now() + timedelta(hours=1))
        self.assertEqual(obtener_cliente("fedex").consultar_estado(retiro.id).estado, "PROGRAMADO")
        for invalido in ("inexistente", "SIM-abc-1", ""):
            with self.subTest(id=invalido), self.assertRaises(IntegracionRechazada):
                obtener_cliente("fedex").consultar_estado(invalido)


class SimuladoresTests(SimpleTestCase):
    def test_ministerio_devuelve_pdf_sin_rechazos_zona17(self):
        autorizacion = obtener_cliente("ministerio").solicitar_autorizacion(
            referencia_sample_set="SS-1", csv="dni,nombre\n1,Paciente")
        self.assertTrue(autorizacion.pdf.startswith(b"%PDF-1.4"))
        self.assertTrue(autorizacion.pdf.rstrip().endswith(b"%%EOF"))
        self.assertTrue(autorizacion.simulado)

    def test_ministerio_tolera_referencia_no_latin1(self):
        autorizacion = obtener_cliente("ministerio").solicitar_autorizacion(
            referencia_sample_set="SS–1 \U0001f9ec\nlínea", csv="dni\n1")
        self.assertTrue(autorizacion.pdf.startswith(b"%PDF-1.4"))

    def test_facility_datos_crudos_actg_deterministas_r05(self):
        facility = obtener_cliente("facility")
        datos = facility.entregar_datos_crudos(referencia_estudio="EST-1")
        secuencia = "".join(datos.contenido_actg.splitlines()[1:])
        self.assertTrue(set(secuencia) <= set("ACTG"))
        self.assertEqual(datos, facility.entregar_datos_crudos(referencia_estudio="EST-1"))
        self.assertFalse(hasattr(facility, "iniciar_procesamiento"))      # P-03

    def test_bot_transmite_aviso_sin_mililitros_p02(self):
        aviso = obtener_cliente("bot_mensajeria").transmitir_aviso_extraccion(referencia_muestra="M-1")
        self.assertEqual(aviso.referencia_muestra, "M-1")
        self.assertFalse(hasattr(aviso, "mililitros"))

    def test_pago_una_operacion_esc12(self):
        pago = obtener_cliente("pago").registrar_pago(importe=Decimal("500"), referencia="EST-1")
        self.assertTrue(pago.id_operacion.startswith("PAGO-SIM-"))
        with self.assertRaises(ErrorDeDominio):
            obtener_cliente("pago").registrar_pago(importe=Decimal("0"), referencia="EST-1")
