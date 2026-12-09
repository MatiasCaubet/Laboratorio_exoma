"""Tests FASE 2: filtro estado en listado de cupones, mapeo 405/413/415 y log de _id_numerico."""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from config.errores import ErrorDeDominio, IntegracionRechazada
from config.factories import usuario
from gestion_economica.models import Cupon
from gestion_economica.services import (
    crear_cupones_gerencia,
    listar_cupones_gerente,
    listar_cupones_medico,
    _sincronizar_cupon,
)
from integraciones.vouchers.cliente_http import ClienteHttpVouchers
from integraciones.vouchers.protocolo import CuponExterno, Page
from usuarios.roles import GERENTE_MEDICO, MEDICO_TRATANTE


class ConfigFake:
    """Configuración mínima para instanciar ClienteHttpVouchers sin leer variables de entorno."""
    url = "https://example.com/functions/v1/cupones-api"
    clave = "ecg_test"

    def requerir(self, *campos):
        pass


class FiltroEstadoCuponesTests(TestCase):
    """Filtro opcional `estado` en listado de cupones (gerente y médico)."""

    def setUp(self):
        self.gerente = usuario('gerente_filtro', rol=GERENTE_MEDICO)
        self.medico = usuario('medico_filtro', rol=MEDICO_TRATANTE)
        from integraciones.vouchers import stub as vouchers_stub
        vouchers_stub.reiniciar()

    def _items_con_estados(self):
        return [
            CuponExterno(codigo="C-1", porcentaje=Decimal("10"), estado="disponible",
                         gerente_id=str(self.gerente.id_usuario), simulado=True),
            CuponExterno(codigo="C-2", porcentaje=Decimal("10"), estado="medico",
                         gerente_id=str(self.gerente.id_usuario), simulado=True),
            CuponExterno(codigo="C-3", porcentaje=Decimal("10"), estado="paciente",
                         gerente_id=str(self.gerente.id_usuario), simulado=True),
            CuponExterno(codigo="C-4", porcentaje=Decimal("10"), estado="usado",
                         gerente_id=str(self.gerente.id_usuario), simulado=True),
        ]

    def test_listar_gerente_filtro_estado_disponible(self):
        """Estado='disponible' devuelve solo cupones disponibles."""
        items = self._items_con_estados()
        cliente = mock.Mock()
        def listar_gerente(gerente_id, pagina=1, por_pagina=20, estado=None):
            filtrados = [i for i in items if estado is None or i.estado == estado]
            return Page(items=filtrados, count=len(filtrados), page=pagina, page_size=por_pagina)
        cliente.listar_por_gerente.side_effect = listar_gerente
        cliente.listar_por_medico.side_effect = listar_gerente

        from integraciones import obtener_cliente
        with mock.patch('integraciones.obtener_cliente', return_value=cliente):
            resultado = listar_cupones_gerente(self.gerente, pagina=1, por_pagina=20, estado="disponible")
        self.assertEqual(len(resultado.items), 1)
        self.assertEqual(resultado.items[0].estado, "disponible")
        self.assertEqual(resultado.items[0].codigo, "C-1")

    def test_listar_gerente_filtro_estado_medico(self):
        """Estado='medico' devuelve solo cupones asignados a médico."""
        items = self._items_con_estados()
        cliente = mock.Mock()
        def listar_gerente(gerente_id, pagina=1, por_pagina=20, estado=None):
            filtrados = [i for i in items if estado is None or i.estado == estado]
            return Page(items=filtrados, count=len(filtrados), page=pagina, page_size=por_pagina)
        cliente.listar_por_gerente.side_effect = listar_gerente
        cliente.listar_por_medico.side_effect = listar_gerente

        from integraciones import obtener_cliente
        with mock.patch('integraciones.obtener_cliente', return_value=cliente):
            resultado = listar_cupones_gerente(self.gerente, pagina=1, por_pagina=20, estado="medico")
        self.assertEqual(len(resultado.items), 1)
        self.assertEqual(resultado.items[0].estado, "medico")
        self.assertEqual(resultado.items[0].codigo, "C-2")

    def test_listar_medico_filtro_estado_paciente(self):
        """Médico filtra por estado='paciente'."""
        items = self._items_con_estados()
        cliente = mock.Mock()
        def listar_medico(medico_id, pagina=1, por_pagina=20, estado=None):
            filtrados = [i for i in items if estado is None or i.estado == estado]
            return Page(items=filtrados, count=len(filtrados), page=pagina, page_size=por_pagina)
        cliente.listar_por_medico.side_effect = listar_medico
        cliente.listar_por_gerente.side_effect = listar_medico

        from integraciones import obtener_cliente
        with mock.patch('integraciones.obtener_cliente', return_value=cliente):
            resultado = listar_cupones_medico(self.medico, pagina=1, por_pagina=20, estado="paciente")
        self.assertEqual(len(resultado.items), 1)
        self.assertEqual(resultado.items[0].estado, "paciente")
        self.assertEqual(resultado.items[0].codigo, "C-3")

    def test_listar_sin_estado_devuelve_todos(self):
        """Sin parámetro estado se devuelven todos los ítems (compatibilidad)."""
        items = self._items_con_estados()
        cliente = mock.Mock()
        def listar_gerente(gerente_id, pagina=1, por_pagina=20, estado=None):
            return Page(items=items, count=len(items), page=pagina, page_size=por_pagina)
        cliente.listar_por_gerente.side_effect = listar_gerente
        cliente.listar_por_medico.side_effect = listar_gerente

        from integraciones import obtener_cliente
        with mock.patch('integraciones.obtener_cliente', return_value=cliente):
            resultado = listar_cupones_gerente(self.gerente, pagina=1, por_pagina=20)
        self.assertEqual(len(resultado.items), 4)


class ControladorEstadoInvalidoTests(TestCase):
    """Validación del parámetro `estado` en los endpoints HTTP (controller)."""

    def setUp(self):
        self.gerente = usuario('gerente_ctrl', rol=GERENTE_MEDICO)
        from integraciones.vouchers import stub as vouchers_stub
        vouchers_stub.reiniciar()

    def test_estado_invalido_devuelve_400(self):
        """GET con estado inválido responde 400 con mensaje claro."""
        self.client.force_login(self.gerente)
        response = self.client.get(
            '/api/gestion-economica/cupones/gerente?estado=invalido',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Estado inválido", response.json().get("detail", ""))

    def test_estado_valido_no_falla(self):
        """GET con estado válido no responde 400 por validación de estado."""
        self.client.force_login(self.gerente)
        response = self.client.get(
            '/api/gestion-economica/cupones/gerente?estado=disponible',
            content_type='application/json',
        )
        # Puede ser 200 o 503 (si el stub no está configurado en tests), pero no 400 por estado inválido.
        self.assertNotEqual(response.status_code, 400)


class MapeoErrores405413415Tests(TestCase):
    """Mapeo de 405, 413 y 415 a IntegracionRechazada con detalle_proveedor."""

    def setUp(self):
        self.cliente = ClienteHttpVouchers(ConfigFake())

    def _llamar_escribir_con_error(self, http_status, code, message):
        """Hace que solicitar lance IntegracionRechazada y llama _escribir."""
        exc = IntegracionRechazada(
            "rechazado", servicio="Vouchers", http_status=http_status,
            detalle_proveedor=f"code={code}; message={message}",
        )
        self.cliente.solicitar = mock.Mock(side_effect=exc)
        return self.cliente._escribir("asignar_cupon_a_medico", {})

    def test_405_mapea_a_integracion_rechazada(self):
        with self.assertRaises(IntegracionRechazada) as ctx:
            self._llamar_escribir_con_error(405, "METHOD_NOT_ALLOWED", "Método no permitido")
        self.assertEqual(ctx.exception.http_status, 405)
        self.assertIn("code=METHOD_NOT_ALLOWED", ctx.exception.detalle_proveedor)
        self.assertIn("message=Método no permitido", ctx.exception.detalle_proveedor)
        self.assertIn("HTTP 405", str(ctx.exception))

    def test_413_mapea_a_integracion_rechazada(self):
        with self.assertRaises(IntegracionRechazada) as ctx:
            self._llamar_escribir_con_error(413, "ENTITY_TOO_LARGE", "Cuerpo demasiado grande")
        self.assertEqual(ctx.exception.http_status, 413)
        self.assertIn("code=ENTITY_TOO_LARGE", ctx.exception.detalle_proveedor)

    def test_415_mapea_a_integracion_rechazada(self):
        with self.assertRaises(IntegracionRechazada) as ctx:
            self._llamar_escribir_con_error(415, "UNSUPPORTED_MEDIA_TYPE", "Content-Type no es JSON")
        self.assertEqual(ctx.exception.http_status, 415)
        self.assertIn("code=UNSUPPORTED_MEDIA_TYPE", ctx.exception.detalle_proveedor)


class LogIdNumericoTests(TestCase):
    """Log de diagnóstico cuando _id_numerico no puede convertir un ID."""

    def setUp(self):
        self.gerente = usuario('gerente_log', rol=GERENTE_MEDICO)

    def test_warning_cuando_paciente_id_no_es_numerico(self):
        """Si paciente_id no es numérico se emite logger.warning con código del cupón."""
        ce = CuponExterno(
            codigo="C-LOG-1",
            porcentaje=Decimal("10"),
            estado="paciente",
            fecha_vencimiento=None,
            gerente_id=str(self.gerente.id_usuario),
            medico_id=str(self.gerente.id_usuario),
            paciente_id="P-ABC-NONUMERIC",
            simulado=True,
        )
        with self.assertLogs("gestion_economica", level="WARNING") as cm:
            _sincronizar_cupon(ce, gerente_por_defecto=self.gerente)
        self.assertTrue(any("ID de paciente no numérico para cupón C-LOG-1" in m for m in cm.output))

    def test_no_warning_cuando_paciente_id_es_numerico(self):
        """Si paciente_id es numérico no se emite logger.warning."""
        ce = CuponExterno(
            codigo="C-LOG-2",
            porcentaje=Decimal("10"),
            estado="paciente",
            fecha_vencimiento=None,
            gerente_id=str(self.gerente.id_usuario),
            medico_id=str(self.gerente.id_usuario),
            paciente_id="42",
            simulado=True,
        )
        with self.assertNoLogs("gestion_economica", level="WARNING"):
            _sincronizar_cupon(ce, gerente_por_defecto=self.gerente)

    def test_warning_cuando_gerente_id_no_es_numerico(self):
        """Si gerente_id no es numérico se emite logger.warning."""
        ce = CuponExterno(
            codigo="C-LOG-3",
            porcentaje=Decimal("10"),
            estado="disponible",
            fecha_vencimiento=None,
            gerente_id="G-XYZ",
            medico_id=None,
            paciente_id=None,
            simulado=True,
        )
        with self.assertLogs("gestion_economica", level="WARNING") as cm:
            _sincronizar_cupon(ce, gerente_por_defecto=self.gerente)
        self.assertTrue(any("ID de gerente no numérico para cupón C-LOG-3" in m for m in cm.output))
