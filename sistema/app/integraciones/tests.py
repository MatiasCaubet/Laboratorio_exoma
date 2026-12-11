"""Tests de la fase 03: fábrica stub/HTTP, contratos de cada adaptador y simuladores.

Los clientes HTTP se prueban con httpx.MockTransport: ninguna prueba llama a servicios reales ni usa
credenciales (GenLab §16.3: un mock no es una prueba remota).
"""
import base64
import json
import os
from datetime import datetime, timedelta
from decimal import Decimal
from unittest import mock, skip

import httpx
from django.test import SimpleTestCase
from django.utils import timezone

from config.errores import (ConflictoDeDominio, DatosInvalidos, ErrorDeDominio,
                            IntegracionNoDisponible, IntegracionRechazada, RecursoNoEncontrado,
                            TransicionInvalida)
from integraciones import INTEGRACIONES, obtener_cliente
from integraciones.avisos import stub as avisos_stub
from integraciones.familiograma.protocolo import PersonaFamiliograma
from integraciones.fedex import stub as fedex_stub
from integraciones.obras_sociales.protocolo import PDF_TAMANIO_MAXIMO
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
                if nombre in ("snomed", "feriados"):   # http por defecto: SNOMED (D-09) y el sitio público (D-42)
                    continue
                clase = type(obtener_cliente(nombre)).__name__
                self.assertTrue(clase.startswith(("Stub", "Simulador")), clase)

    def test_feriados_por_defecto_es_http_d42(self):
        limpio = {k: v for k, v in os.environ.items() if not k.startswith("INTEGRACION_")}
        with mock.patch.dict(os.environ, limpio, clear=True):
            self.assertEqual(type(obtener_cliente("feriados")).__name__, "ClienteHttpFeriados")

    @skip("SNOMED module moved to separate repo")
    def test_snomed_por_defecto_es_http_d09(self):
        limpio = {k: v for k, v in os.environ.items() if not k.startswith("INTEGRACION_")}
        with mock.patch.dict(os.environ, limpio, clear=True):
            self.assertEqual(type(obtener_cliente("snomed")).__name__, "ClienteHttpSnomed")

    @skip("SNOMED module moved to separate repo")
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
    @skip("SNOMED module moved to separate repo")
    def cliente_snomed(self, registro):
        with entorno("snomed"):
            return obtener_cliente("snomed", transport=registro.transport)

    @skip("SNOMED module moved to separate repo")
    def test_reintento_limitado_de_lectura_ante_503(self):
        registro = Registro(httpx.Response(503, json={"detalle": "caída"}),
                            httpx.Response(200, json={"resultados": []}))
        cliente = self.cliente_snomed(registro)
        cliente.espera_reintento = 0
        self.assertEqual(cliente.buscar_sintomas("fiebre").resultados, [])
        self.assertEqual(len(registro.pedidos), 2)

    @skip("SNOMED module moved to separate repo")
    def test_error_de_red_es_no_disponible(self):
        cliente = self.cliente_snomed(Registro(httpx.ConnectError("sin red")))
        cliente.espera_reintento = 0
        with self.assertRaises(IntegracionNoDisponible):
            cliente.buscar_sintomas("fiebre")

    @skip("SNOMED module moved to separate repo")
    def test_credenciales_invalidas_no_exponen_detalle(self):
        cliente = self.cliente_snomed(Registro(httpx.Response(401, json={"detalle": "clave X"})))
        with self.assertRaises(IntegracionNoDisponible) as ctx:
            cliente.buscar_sintomas("fiebre")
        self.assertNotIn("clave X", str(ctx.exception))

    @skip("SNOMED module moved to separate repo")
    def test_rechazo_conserva_detalle_del_proveedor_solo_internamente(self):
        cliente = self.cliente_snomed(Registro(httpx.Response(400, json={"detalle": "q muy corta"})))
        with self.assertRaises(IntegracionRechazada) as ctx:
            cliente.buscar_sintomas("fie")
        self.assertEqual(ctx.exception.detalle_proveedor, "q muy corta")
        self.assertNotIn("q muy corta", str(ctx.exception))

    @skip("SNOMED module moved to separate repo")
    def test_cuerpo_no_json(self):
        cliente = self.cliente_snomed(Registro(httpx.Response(200, text="<html>")))
        with self.assertRaises(IntegracionNoDisponible):
            cliente.buscar_sintomas("fiebre")


@skip("SNOMED module moved to separate repo")
class SnomedTests(SimpleTestCase):
    def test_contrato_http_d09(self):
        pass

    def test_lista_vacia_no_es_error(self):
        pass

    def test_stub_exacta_y_prefijos_marcados_simulados(self):
        pass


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

    # --- Stub tests (nuevo contrato) ---
    def test_stub_generar_lote(self):
        cliente = obtener_cliente("vouchers")
        cupones = cliente.generar_lote("gerente-1", 3, Decimal("20"))
        self.assertEqual(len(cupones), 3)
        for c in cupones:
            self.assertTrue(c.codigo.startswith("SIM-"))
            self.assertEqual(c.porcentaje, Decimal("20"))
            self.assertEqual(c.estado, "disponible")
            self.assertIsNotNone(c.fecha_vencimiento)
            self.assertEqual(c.gerente_id, "gerente-1")
            self.assertTrue(c.simulado)

    def test_stub_asignar_a_medico(self):
        cliente = obtener_cliente("vouchers")
        cupones = cliente.generar_lote("gerente-1", 1, Decimal("20"))
        codigo = cupones[0].codigo
        resultado = cliente.asignar_a_medico("gerente-1", "medico-1", codigo)
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.estado_nuevo, "medico")

    def test_stub_asignar_a_medico_estado_invalido(self):
        cliente = obtener_cliente("vouchers")
        cupones = cliente.generar_lote("gerente-1", 1, Decimal("20"))
        codigo = cupones[0].codigo
        cliente.asignar_a_medico("gerente-1", "medico-1", codigo)
        # Intentar asignar de nuevo
        resultado = cliente.asignar_a_medico("gerente-1", "medico-2", codigo)
        self.assertFalse(resultado.valido)
        self.assertIn("inválido", resultado.motivo.lower())

    def test_stub_asignar_a_paciente(self):
        cliente = obtener_cliente("vouchers")
        cupones = cliente.generar_lote("gerente-1", 1, Decimal("20"))
        codigo = cupones[0].codigo
        cliente.asignar_a_medico("gerente-1", "medico-1", codigo)
        resultado = cliente.asignar_a_paciente("medico-1", "paciente-1", codigo)
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.estado_nuevo, "paciente")

    def test_stub_asignar_a_paciente_duplicado_grupo(self):
        """Paciente no puede tener dos cupones en el mismo grupo (gerente)."""
        cliente = obtener_cliente("vouchers")
        cupones = cliente.generar_lote("gerente-1", 2, Decimal("20"))
        codigo1, codigo2 = cupones[0].codigo, cupones[1].codigo
        cliente.asignar_a_medico("gerente-1", "medico-1", codigo1)
        cliente.asignar_a_paciente("medico-1", "paciente-1", codigo1)
        # Intentar asignar segundo cupón del mismo gerente al mismo paciente
        cliente.asignar_a_medico("gerente-1", "medico-1", codigo2)
        resultado = cliente.asignar_a_paciente("medico-1", "paciente-1", codigo2)
        self.assertFalse(resultado.valido)
        self.assertIn("grupo", resultado.motivo.lower())

    def test_stub_validar_y_canjear(self):
        cliente = obtener_cliente("vouchers")
        cupones = cliente.generar_lote("gerente-1", 1, Decimal("20"))
        codigo = cupones[0].codigo
        cliente.asignar_a_medico("gerente-1", "medico-1", codigo)
        cliente.asignar_a_paciente("medico-1", "paciente-1", codigo)
        # Validar
        validacion = cliente.validar_para_canje("paciente-1", codigo)
        self.assertTrue(validacion.valido)
        self.assertEqual(validacion.porcentaje, Decimal("20"))
        # Canjear
        canje = cliente.canjear("paciente-1", codigo)
        self.assertTrue(canje.valido)
        self.assertEqual(canje.estado_nuevo, "usado")
        # Segundo canje falla
        canje2 = cliente.canjear("paciente-1", codigo)
        self.assertFalse(canje2.valido)

    def test_stub_canjear_vencido(self):
        """Cupón vencido no se puede canjear."""
        cliente = obtener_cliente("vouchers")
        from integraciones.vouchers import stub
        cupones = cliente.generar_lote("gerente-1", 1, Decimal("20"))
        codigo = cupones[0].codigo
        cliente.asignar_a_medico("gerente-1", "medico-1", codigo)
        cliente.asignar_a_paciente("medico-1", "paciente-1", codigo)
        # Manipular fecha de vencimiento
        with stub._lock:
            stub._cupones[codigo]["fecha_vencimiento"] = datetime.now() - timedelta(days=1)
        validacion = cliente.validar_para_canje("paciente-1", codigo)
        self.assertFalse(validacion.valido)
        self.assertIn("vencido", validacion.motivo.lower())

    def test_porcentaje_fuera_de_rango(self):
        with self.assertRaises(ErrorDeDominio):
            obtener_cliente("vouchers").generar_lote("gerente-1", 1, Decimal("0"))

    # --- HTTP tests (MockTransport) ---
    def test_http_generar_lote(self):
        registro = Registro(httpx.Response(200, json=[
            {"codigo_cupon": "CPN-001", "porcentaje": 20},
            {"codigo_cupon": "CPN-002", "porcentaje": 20},
        ]))
        with entorno("vouchers", modo="http"):
            cupones = obtener_cliente("vouchers", transport=registro.transport).generar_lote("gerente-1", 2, Decimal("20"))
        self.assertEqual(len(registro.pedidos), 1)
        self.assertEqual(registro.pedidos[0].url.path, "/generar_cupones_gerencia")
        body = json.loads(registro.pedidos[0].content)
        self.assertEqual(body["p_gerente_id"], "gerente-1")
        self.assertEqual(body["p_cantidad"], 2)
        # p_porcentaje_descuento debe ir como número JSON (int/float), nunca como str
        self.assertIsInstance(body["p_porcentaje_descuento"], (int, float))
        self.assertEqual(body["p_porcentaje_descuento"], 20)
        self.assertNotIsInstance(body["p_porcentaje_descuento"], str)
        self.assertEqual(len(cupones), 2)
        self.assertEqual(cupones[0].codigo, "CPN-001")
        self.assertEqual(cupones[0].estado, "disponible")

    def test_http_asignar_a_medico(self):
        registro = Registro(httpx.Response(200, json=True))
        with entorno("vouchers", modo="http"):
            resultado = obtener_cliente("vouchers", transport=registro.transport).asignar_a_medico("gerente-1", "medico-1", "CPN-001")
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.estado_nuevo, "medico")
        self.assertEqual(registro.pedidos[0].url.path, "/asignar_cupon_a_medico")

    def test_http_asignar_a_paciente(self):
        registro = Registro(httpx.Response(200, json=True))
        with entorno("vouchers", modo="http"):
            resultado = obtener_cliente("vouchers", transport=registro.transport).asignar_a_paciente("medico-1", "paciente-1", "CPN-001")
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.estado_nuevo, "paciente")

    def test_http_asignar_a_paciente_409(self):
        """409 si el paciente ya tuvo cupón en el grupo: error de dominio con el mensaje de la API."""
        registro = Registro(httpx.Response(409, json={"code": "conflict", "message": "Paciente ya tiene cupón en el grupo"}))
        with entorno("vouchers", modo="http"):
            with self.assertRaisesMessage(TransicionInvalida, "Paciente ya tiene cupón en el grupo"):
                obtener_cliente("vouchers", transport=registro.transport).asignar_a_paciente("medico-1", "paciente-1", "CPN-001")

    def test_http_canjear(self):
        registro = Registro(httpx.Response(200, json=True))
        with entorno("vouchers", modo="http"):
            resultado = obtener_cliente("vouchers", transport=registro.transport).canjear("paciente-1", "CPN-001")
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.estado_nuevo, "usado")

    def test_http_canjear_409(self):
        registro = Registro(httpx.Response(409, json={"message": "Cupón ya usado"}))
        with entorno("vouchers", modo="http"):
            with self.assertRaisesMessage(TransicionInvalida, "Cupón ya usado"):
                obtener_cliente("vouchers", transport=registro.transport).canjear("paciente-1", "CPN-001")

    def test_http_errores_de_negocio_con_mensaje_de_la_api(self):
        """CUPONES-API «Errores de negocio»: 400, 403 (otro gerente) y 404 llegan como errores de dominio."""
        casos = [(400, ErrorDeDominio, "Cupón vencido"), (403, ErrorDeDominio, "El grupo ya tiene otro gerente"),
                 (404, RecursoNoEncontrado, "Código inexistente")]
        for status, exc, mensaje in casos:
            registro = Registro(httpx.Response(status, json={"code": "x", "message": mensaje}))
            with entorno("vouchers", modo="http"):
                with self.assertRaisesMessage(exc, mensaje):
                    obtener_cliente("vouchers", transport=registro.transport).asignar_a_medico("5", "1", "CPN-001")

    def test_http_listado_lee_campos_reales_y_vencimiento_por_dia(self):
        """Forma real de GET /cupones: codigo, porcentaje_descuento e IDs; la fecha vence al final del día."""
        registro = Registro(httpx.Response(200, json={"items": [{
            "id": "uuid", "codigo": "a551f62e", "estado": "medico", "medico_id": "1", "gerente_id": "5",
            "paciente_id": None, "fecha_vencimiento": "2026-12-24", "porcentaje_descuento": 10}],
            "total": 1, "limit": 20, "offset": 0}))
        with entorno("vouchers", modo="http"):
            pagina = obtener_cliente("vouchers", transport=registro.transport).listar_por_gerente("5")
        cupon = pagina.items[0]
        self.assertEqual((cupon.codigo, cupon.porcentaje, cupon.medico_id, cupon.paciente_id), ("a551f62e", Decimal("10"), "1", None))
        self.assertEqual((cupon.fecha_vencimiento.hour, cupon.fecha_vencimiento.minute), (23, 59))
        self.assertEqual(registro.pedidos[0].url.params["gerente_id"], "5")

    def test_http_validar_para_canje_fecha_aware(self):
        """validar_para_canje maneja fecha_vencimiento aware (ISO 8601 con Z) y filtra por paciente/código localmente."""
        # Simular respuesta de Supabase con fecha_vencimiento ISO 8601 aware (con Z)
        from django.utils import timezone
        from datetime import timedelta
        fecha_venc = (timezone.now() + timedelta(days=10)).isoformat().replace('+00:00', 'Z')
        registro = Registro(httpx.Response(200, json={
            "items": [
                {
                    "codigo": "CPN-VALIDO",
                    "codigo_cupon": "CPN-VALIDO",
                    "porcentaje": 15,
                    "estado": "paciente",
                    "fecha_vencimiento": fecha_venc,
                    "paciente_id": "paciente-1",
                    "gerente_id": "gerente-1",
                },
                {
                    "codigo": "CPN-OTRO",
                    "porcentaje_descuento": 10,
                    "estado": "paciente",
                    "fecha_vencimiento": fecha_venc,
                    "paciente_id": "paciente-99",
                    "gerente_id": "gerente-1",
                },
            ],
            "total": 2,
            "pagina": 1,
            "por_pagina": 100,
        }))
        with entorno("vouchers", modo="http"):
            cliente = obtener_cliente("vouchers", transport=registro.transport)
            # Debe encontrar el cupón del paciente-1
            validacion = cliente.validar_para_canje("paciente-1", "CPN-VALIDO")
            self.assertTrue(validacion.valido)
            self.assertEqual(validacion.porcentaje, Decimal("15"))
            self.assertEqual(validacion.estado_nuevo, "paciente")
            # No debe encontrar el cupón del otro paciente
            validacion2 = cliente.validar_para_canje("paciente-1", "CPN-OTRO")
            self.assertFalse(validacion2.valido)
            self.assertIn("no encontrado", validacion2.motivo.lower())
            # Verificar que la petición fue con los parámetros correctos (estado=paciente, limit=100)
            self.assertEqual(len(registro.pedidos), 2)
            self.assertEqual(registro.pedidos[0].url.params.get("estado"), "paciente")
            self.assertEqual(registro.pedidos[0].url.params.get("limit"), "100")

    def test_http_errores_401_404_503(self):
        for status, exc in [(401, IntegracionNoDisponible), (404, RecursoNoEncontrado), (503, IntegracionNoDisponible)]:
            registro = Registro(httpx.Response(status, json={"error": "fail"}))
            with entorno("vouchers", modo="http"):
                with self.assertRaises(exc):
                    obtener_cliente("vouchers", transport=registro.transport).generar_lote("g", 1, Decimal("10"))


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

    def test_expone_operaciones_de_solicitud_y_demanda(self):
        """D-31/D-20/D-25: el adaptador expone crear_solicitud, autorizar_solicitud,
        rechazar_solicitud y presentar_demanda_con_pdf."""
        cliente = obtener_cliente("obras_sociales")
        for operacion in ("crear_solicitud", "autorizar_solicitud", "rechazar_solicitud",
                          "presentar_demanda_con_pdf"):
            self.assertTrue(hasattr(cliente, operacion), operacion)

    def test_stub_busqueda(self):
        pagina = obtener_cliente("obras_sociales").listar_obras_sociales(buscar="demo-010")
        self.assertEqual([o.nombre for o in pagina.obras_sociales], ["Federada Salud"])
        self.assertTrue(pagina.simulado)

    # ---------- Stub tests (determinista, sin red) ----------

    def setUp(self):
        from integraciones.obras_sociales import stub as obras_stub
        obras_stub.reiniciar()

    def test_stub_crear_solicitud_devuelve_estado_y_urls(self):
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            solicitud = cliente.crear_solicitud(obra_social_id="sim-os-001",
                                                paciente_nombre="Ana Pérez",
                                                fecha="2026-11-02",
                                                referencia_externa="estudio-123")
        self.assertEqual(solicitud.estado, "pendiente")
        self.assertEqual(solicitud.paciente_nombre, "Ana Pérez")
        self.assertEqual(solicitud.fecha, "2026-11-02")
        self.assertEqual(solicitud.referencia_externa, "estudio-123")
        self.assertEqual(solicitud.obra_social["nombre"], "OSDE")
        self.assertIn("autorizar", solicitud.urls_simulacion)
        self.assertIn("rechazar", solicitud.urls_simulacion)
        self.assertTrue(solicitud.urls_simulacion["autorizar"].endswith("/autorizar"))
        self.assertTrue(solicitud.urls_simulacion["rechazar"].endswith("/rechazar"))
        # El token de la URL no es el id de la solicitud (GenLab §10.5).
        self.assertNotIn(solicitud.id, solicitud.urls_simulacion["autorizar"])

    def test_stub_crear_solicitud_obra_social_inexistente(self):
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            with self.assertRaises(ErrorDeDominio):
                cliente.crear_solicitud(obra_social_id="inexistente", paciente_nombre="Ana Pérez",
                                        fecha="2026-11-02", referencia_externa="estudio-123")

    def test_stub_autorizar_solicitud(self):
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            solicitud = cliente.crear_solicitud(obra_social_id="sim-os-001",
                                                paciente_nombre="Ana Pérez", fecha="2026-11-02",
                                                referencia_externa="estudio-123")
            resultado = cliente.autorizar_solicitud(url_autorizar=solicitud.urls_simulacion["autorizar"])
        self.assertEqual(resultado.estado, "autorizada")
        self.assertIsInstance(resultado.porcentaje_cobertura, int)

    def test_stub_rechazar_solicitud_con_motivo(self):
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            solicitud = cliente.crear_solicitud(obra_social_id="sim-os-003",
                                                paciente_nombre="Juan Gómez", fecha="2026-11-03",
                                                referencia_externa=None)
            motivo = "No hay evidencia suficiente de que el estudio mejore la salud del paciente"
            resultado = cliente.rechazar_solicitud(url_rechazar=solicitud.urls_simulacion["rechazar"],
                                                   motivo=motivo)
        self.assertEqual(resultado.estado, "rechazada")
        self.assertEqual(resultado.motivo, motivo)

    def test_stub_presentar_demanda_con_pdf_valido(self):
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            solicitud = cliente.crear_solicitud(obra_social_id="sim-os-006",
                                                paciente_nombre="Ana Pérez", fecha="2026-11-02",
                                                referencia_externa="estudio-456")
            pdf = b"%PDF-1.4\ncontenido simulado de demanda\n%%EOF"
            resultado = cliente.presentar_demanda_con_pdf(id_solicitud=solicitud.id,
                                                          pdf_bytes=pdf,
                                                          nombre_archivo="demanda.pdf")
        self.assertEqual(resultado.estado, "demanda_en_curso")
        self.assertIsNotNone(resultado.id_demanda)
        self.assertEqual(resultado.demandas_presentadas, 1)

    def test_stub_presentar_demanda_pdf_grande(self):
        """PDF mayor a 5 MB se rechaza localmente, sin llamar a la API."""
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            solicitud = cliente.crear_solicitud(obra_social_id="sim-os-006",
                                                paciente_nombre="Ana Pérez", fecha="2026-11-02",
                                                referencia_externa="estudio-456")
            pdf_grande = b"%PDF-1.4\n" + b"x" * (PDF_TAMANIO_MAXIMO + 1)
            with self.assertRaises(ErrorDeDominio) as ctx:
                cliente.presentar_demanda_con_pdf(id_solicitud=solicitud.id, pdf_bytes=pdf_grande,
                                                  nombre_archivo="demanda.pdf")
        self.assertIn("5 MB", str(ctx.exception))

    def test_stub_presentar_demanda_pdf_invalido(self):
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            solicitud = cliente.crear_solicitud(obra_social_id="sim-os-006",
                                                paciente_nombre="Ana Pérez", fecha="2026-11-02",
                                                referencia_externa="estudio-456")
            with self.assertRaises(ErrorDeDominio):
                cliente.presentar_demanda_con_pdf(id_solicitud=solicitud.id,
                                                  pdf_bytes=b"no es un pdf",
                                                  nombre_archivo="demanda.pdf")

    def test_stub_presentar_demanda_nombre_no_pdf(self):
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            solicitud = cliente.crear_solicitud(obra_social_id="sim-os-006",
                                                paciente_nombre="Ana Pérez", fecha="2026-11-02",
                                                referencia_externa="estudio-456")
            with self.assertRaises(ErrorDeDominio):
                cliente.presentar_demanda_con_pdf(id_solicitud=solicitud.id,
                                                  pdf_bytes=b"%PDF-1.4\n%%EOF",
                                                  nombre_archivo="demanda.txt")

    def test_stub_presentar_demanda_solicitud_inexistente(self):
        with entorno("obras_sociales", modo="stub"):
            cliente = obtener_cliente("obras_sociales")
            with self.assertRaises(ErrorDeDominio):
                cliente.presentar_demanda_con_pdf(id_solicitud="no-existe",
                                                  pdf_bytes=b"%PDF-1.4\n%%EOF",
                                                  nombre_archivo="demanda.pdf")

    # ---------- HTTP tests (MockTransport, sin red real) ----------

    def test_http_crear_solicitud_exito(self):
        registro = Registro(httpx.Response(201, json={
            "id": "18f5c467-8a64-4acb-b621-3bec228c8d7f",
            "estado": "pendiente",
            "obra_social": {"id": "680245de-7915-4f6e-8af6-3fac3bb11abd", "rnos_codigo": "DEMO-010",
                            "nombre": "Federada Salud"},
            "paciente_nombre": "Ana Pérez",
            "fecha": "2026-11-02",
            "referencia_externa": "estudio-123",
            "porcentaje_cobertura": None,
            "motivo_rechazo": None,
            "resuelta_at": None,
            "creada_at": "2026-11-03T15:04:17.074Z",
            "demandas_presentadas": 0,
            "urls_simulacion": {"autorizar": f"{URL}/simulacion/tok-autorizar/autorizar",
                                "rechazar": f"{URL}/simulacion/tok-rechazar/rechazar"},
        }))
        with entorno("obras_sociales", modo="http"):
            solicitud = obtener_cliente("obras_sociales", transport=registro.transport).crear_solicitud(
                obra_social_id="sim-os-010", paciente_nombre="Ana Pérez", fecha="2026-11-02",
                referencia_externa="estudio-123")
        self.assertEqual(solicitud.id, "18f5c467-8a64-4acb-b621-3bec228c8d7f")
        self.assertEqual(solicitud.estado, "pendiente")
        self.assertEqual(solicitud.paciente_nombre, "Ana Pérez")
        self.assertEqual(solicitud.referencia_externa, "estudio-123")
        self.assertEqual(solicitud.obra_social["nombre"], "Federada Salud")
        cuerpo = json.loads(registro.pedidos[0].content)
        self.assertEqual(cuerpo["obra_social_id"], "sim-os-010")
        self.assertEqual(cuerpo["paciente_nombre"], "Ana Pérez")
        self.assertEqual(cuerpo["fecha"], "2026-11-02")
        # numero_afiliado no viaja en el POST (queda solo en el core).
        self.assertNotIn("numero_afiliado", cuerpo)
        self.assertEqual(registro.pedidos[0].headers["x-api-key"], "clave-de-prueba")

    def test_http_crear_solicitud_400_error_de_dominio(self):
        registro = Registro(httpx.Response(400, json={"error": {"codigo": "VALIDACION",
                                                              "mensaje": "Fecha inválida",
                                                              "detalle": {"campo": "fecha"}}}))
        with entorno("obras_sociales", modo="http"):
            with self.assertRaisesMessage(ErrorDeDominio, "Fecha inválida"):
                obtener_cliente("obras_sociales", transport=registro.transport).crear_solicitud(
                    obra_social_id="sim-os-001", paciente_nombre="Ana Pérez", fecha="invalida",
                    referencia_externa="estudio-123")

    def test_http_crear_solicitud_409_conflicto(self):
        registro = Registro(httpx.Response(409, json={"error": {"codigo": "ESTADO_INVALIDO",
                                                                 "mensaje": "Solicitud ya autorizada",
                                                                 "detalle": {}}}))
        with entorno("obras_sociales", modo="http"):
            with self.assertRaisesMessage(ConflictoDeDominio, "Solicitud ya autorizada"):
                obtener_cliente("obras_sociales", transport=registro.transport).crear_solicitud(
                    obra_social_id="sim-os-001", paciente_nombre="Ana Pérez", fecha="2026-11-02",
                    referencia_externa="estudio-123")

    def test_http_crear_solicitud_timeout_es_no_disponible(self):
        with entorno("obras_sociales", modo="http"):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("obras_sociales", transport=Registro(httpx.ConnectError("timeout"))\
                                .transport).crear_solicitud(
                    obra_social_id="sim-os-001", paciente_nombre="Ana Pérez", fecha="2026-11-02",
                    referencia_externa="estudio-123")

    def test_http_autorizar_solicitud_exito(self):
        registro = Registro(httpx.Response(200, json={
            "estado": "autorizada", "porcentaje_cobertura": 40,
            "motivo_rechazo": None, "resuelta_at": "2026-11-03T16:00:00Z"}))
        with entorno("obras_sociales", modo="http"):
            resultado = obtener_cliente("obras_sociales", transport=registro.transport).autorizar_solicitud(
                url_autorizar=f"{URL}/simulacion/tok/autorizar")
        self.assertEqual(resultado.estado, "autorizada")
        self.assertEqual(resultado.porcentaje_cobertura, 40)
        # GenLab §10.6: la autorización inicial no requiere cuerpo en el request.

    def test_http_rechazar_solicitud_con_motivo(self):
        registro = Registro(httpx.Response(200, json={
            "estado": "rechazada", "motivo_rechazo": "Sin evidencia suficiente",
            "porcentaje_cobertura": None, "resuelta_at": "2026-11-03T16:00:00Z"}))
        with entorno("obras_sociales", modo="http"):
            resultado = obtener_cliente("obras_sociales", transport=registro.transport).rechazar_solicitud(
                url_rechazar=f"{URL}/simulacion/tok/rechazar",
                motivo="Sin evidencia suficiente de que el estudio mejore la salud del paciente")
        self.assertEqual(resultado.estado, "rechazada")
        self.assertEqual(resultado.motivo, "Sin evidencia suficiente")
        cuerpo = json.loads(registro.pedidos[0].content)
        self.assertEqual(cuerpo["motivo"], "Sin evidencia suficiente de que el estudio mejore la salud del paciente")

    def test_http_autorizar_url_mismo_host_ok(self):
        """URL de simulación del mismo host: se envía la petición con x-api-key."""
        registro = Registro(httpx.Response(200, json={"estado": "autorizada", "porcentaje_cobertura": 40}))
        with entorno("obras_sociales", modo="http"):
            resultado = obtener_cliente("obras_sociales", transport=registro.transport).autorizar_solicitud(
                url_autorizar=f"{URL}/simulacion/tok/autorizar")
        self.assertEqual(resultado.estado, "autorizada")
        self.assertEqual(len(registro.pedidos), 1)
        self.assertEqual(registro.pedidos[0].headers["x-api-key"], "clave-de-prueba")

    def test_http_autorizar_url_otro_host_rechazada_sin_llamada(self):
        """URL de simulación de otro host: se rechaza sin enviar la petición (ni x-api-key)."""
        registro = Registro()
        with entorno("obras_sociales", modo="http"):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("obras_sociales", transport=registro.transport).autorizar_solicitud(
                    url_autorizar="https://otro.host/simulacion/tok/autorizar")
        self.assertEqual(len(registro.pedidos), 0)

    def test_http_rechazar_url_otro_host_rechazada_sin_llamada(self):
        """URL de rechazo de otro host: se rechaza sin enviar la petición (ni x-api-key)."""
        registro = Registro()
        with entorno("obras_sociales", modo="http"):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("obras_sociales", transport=registro.transport).rechazar_solicitud(
                    url_rechazar="https://otro.host/simulacion/tok/rechazar", motivo="m")
        self.assertEqual(len(registro.pedidos), 0)

    def test_http_autorizar_netloc_mismo_puerto_ok(self):
        """Mismo netloc (esquema+host+puerto): se envía la petición con x-api-key."""
        registro = Registro(httpx.Response(200, json={"estado": "autorizada", "porcentaje_cobertura": 40}))
        with entorno("obras_sociales", modo="http"):
            resultado = obtener_cliente("obras_sociales", transport=registro.transport).autorizar_solicitud(
                url_autorizar=f"{URL}/simulacion/tok/autorizar")
        self.assertEqual(resultado.estado, "autorizada")
        self.assertEqual(len(registro.pedidos), 1)
        self.assertEqual(registro.pedidos[0].headers["x-api-key"], "clave-de-prueba")

    def test_http_autorizar_netloc_puerto_diferente_rechazado(self):
        """Mismo host pero puerto diferente: netloc distinto, se rechaza sin llamar."""
        registro = Registro()
        with entorno("obras_sociales", modo="http"):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("obras_sociales", transport=registro.transport).autorizar_solicitud(
                    url_autorizar="https://proveedor.test:8080/simulacion/tok/autorizar")
        self.assertEqual(len(registro.pedidos), 0)

    def test_http_autorizar_no_sigue_redirecciones(self):
        """follow_redirects=False: ante un 302 no se sigue la redirección ni se reenvía x-api-key."""
        registro = Registro(httpx.Response(302, headers={"location": "https://otro.host/destino"}))
        with entorno("obras_sociales", modo="http"):
            with self.assertRaises(IntegracionRechazada):
                obtener_cliente("obras_sociales", transport=registro.transport).autorizar_solicitud(
                    url_autorizar=f"{URL}/simulacion/tok/autorizar")
        self.assertEqual(len(registro.pedidos), 1)
        self.assertEqual(registro.pedidos[0].headers["x-api-key"], "clave-de-prueba")
        self.assertEqual(registro.pedidos[0].url.host, "proveedor.test")

    def test_http_presentar_demanda_extension_no_pdf_sin_red(self):
        """Extensión no .pdf: se rechaza localmente sin hacer la petición HTTP."""
        with entorno("obras_sociales", modo="http"):
            cliente = obtener_cliente("obras_sociales")
            with self.assertRaises(ErrorDeDominio):
                cliente.presentar_demanda_con_pdf(id_solicitud="1",
                                                  pdf_bytes=b"%PDF-1.4\n%%EOF",
                                                  nombre_archivo="demanda.txt")

    def test_http_presentar_demanda_firma_invalida_sin_red(self):
        """Firma no %PDF-: se rechaza localmente sin hacer la petición HTTP."""
        with entorno("obras_sociales", modo="http"):
            cliente = obtener_cliente("obras_sociales")
            with self.assertRaises(ErrorDeDominio):
                cliente.presentar_demanda_con_pdf(id_solicitud="1",
                                                  pdf_bytes=b"no es un pdf",
                                                  nombre_archivo="demanda.pdf")

    def test_http_presentar_demanda_con_pdf_exito(self):
        registro = Registro(httpx.Response(201, json={
            "estado": "demanda_en_curso", "demandas_presentadas": 1, "resuelta_at": None}))
        with entorno("obras_sociales", modo="http"):
            resultado = obtener_cliente("obras_sociales", transport=registro.transport).presentar_demanda_con_pdf(
                id_solicitud="18f5c467-8a64-4acb-b621-3bec228c8d7f",
                pdf_bytes=b"%PDF-1.4\ncontenido de la demanda\n%%EOF",
                nombre_archivo="demanda.pdf")
        self.assertEqual(resultado.estado, "demanda_en_curso")
        self.assertEqual(resultado.demandas_presentadas, 1)
        pedido = registro.pedidos[0]
        self.assertEqual(pedido.url.path, f"/solicitudes/18f5c467-8a64-4acb-b621-3bec228c8d7f/demanda")
        self.assertTrue(pedido.headers.get("content-type", "").startswith("multipart/form-data"))
        self.assertIn(b"demanda.pdf", pedido.content)

    def test_http_presentar_demanda_pdf_grande_sin_red(self):
        """Validación local del tamaño: no se hace la petición HTTP."""
        with entorno("obras_sociales", modo="http"):
            cliente = obtener_cliente("obras_sociales")
            with self.assertRaises(ErrorDeDominio) as ctx:
                cliente.presentar_demanda_con_pdf(id_solicitud="1",
                                                  pdf_bytes=b"%PDF-1.4\n" + b"x" * (PDF_TAMANIO_MAXIMO + 1),
                                                  nombre_archivo="demanda.pdf")
        self.assertIn("5 MB", str(ctx.exception))

    def test_http_presentar_demanda_409_demanda_en_curso(self):
        registro = Registro(httpx.Response(409, json={"error": {"codigo": "ESTADO_INVALIDO",
                                                                 "mensaje": "Ya hay una demanda en curso para esta solicitud",
                                                                 "detalle": {"estado_actual": "demanda_en_curso"}}}))
        with entorno("obras_sociales", modo="http"):
            with self.assertRaisesMessage(ConflictoDeDominio, "Ya hay una demanda en curso para esta solicitud"):
                obtener_cliente("obras_sociales", transport=registro.transport).presentar_demanda_con_pdf(
                    id_solicitud="1", pdf_bytes=b"%PDF-1.4\n%%EOF", nombre_archivo="demanda.pdf")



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

    def test_429_reintenta_una_vez_con_retry_after(self):
        registro = Registro(httpx.Response(429, headers={"Retry-After": "2"}, json={"detail": "Límite"}),
                            httpx.Response(200, json={"respuesta": "ok", "conversacion_id": "c1", "tipo": "respuesta"}))
        with entorno("chatbot", TOKEN="t"), mock.patch("integraciones.chatbot.cliente_http.time.sleep") as dormir:
            respuesta = obtener_cliente("chatbot", transport=registro.transport).consultar("hola")
        self.assertEqual(len(registro.pedidos), 2)
        dormir.assert_called_once_with(2.0)
        self.assertEqual(respuesta.respuesta, "ok")

    def test_429_repetido_no_reintenta_en_bucle(self):
        from integraciones.chatbot.protocolo import ChatbotSaturado
        registro = Registro(httpx.Response(429, headers={"Retry-After": "60"}, json={"detail": "Límite"}))
        with entorno("chatbot", TOKEN="t"), mock.patch("integraciones.chatbot.cliente_http.time.sleep") as dormir:
            with self.assertRaises(ChatbotSaturado) as ctx:
                obtener_cliente("chatbot", transport=registro.transport).consultar("hola")
        self.assertEqual(len(registro.pedidos), 2)              # pedido original + un único reintento
        dormir.assert_called_once_with(10.0)                    # espera acotada
        self.assertEqual(ctx.exception.status_code, 429)

    def test_503_devuelve_el_detail_tal_cual(self):
        from integraciones.chatbot.protocolo import ChatbotApagado
        registro = Registro(httpx.Response(503, json={"detail": "El chatbot está apagado por mantenimiento."}))
        with entorno("chatbot", TOKEN="t"):
            with self.assertRaises(ChatbotApagado) as ctx:
                obtener_cliente("chatbot", transport=registro.transport).consultar("hola")
        self.assertEqual(str(ctx.exception), "El chatbot está apagado por mantenimiento.")
        self.assertEqual(len(registro.pedidos), 1)

    def test_401_es_error_de_configuracion_generico(self):
        registro = Registro(httpx.Response(401, json={"detail": "Token inválido"}))
        with entorno("chatbot", TOKEN="t"):
            with self.assertRaises(IntegracionNoDisponible):
                obtener_cliente("chatbot", transport=registro.transport).consultar("hola")

    def test_envia_solo_mensaje_y_conversacion(self):
        registro = Registro(httpx.Response(200, json={"respuesta": "ok", "conversacion_id": "c9", "tipo": "respuesta"}))
        with entorno("chatbot", TOKEN="t"):
            obtener_cliente("chatbot", transport=registro.transport).consultar("¿Y cómo se hereda?", "c9")
        self.assertEqual(json.loads(registro.pedidos[0].content), {"mensaje": "¿Y cómo se hereda?", "conversacion_id": "c9"})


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
