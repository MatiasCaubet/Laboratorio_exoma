"""ESC-58: al presentar el Cupón, El sistema consulta su vigencia al Módulo de cupones e informa el resultado."""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from config.errores import ErrorDeDominio, IntegracionNoDisponible
from gestion_economica.models import Cupon
from gestion_economica.services import validar_cupon_para_canje
from integraciones.vouchers.protocolo import ValidacionCupon

from .tests_mercadopago import _crear_usuario_paciente


class CuponSegunModuloTests(TestCase):
    def setUp(self):
        self.usuario, self.paciente = _crear_usuario_paciente("paciente_cupon")
        Cupon.objects.create(codigo="C-1", porcentaje_descuento=Decimal("10"), id_usuario=self.usuario,
                             estado="paciente", id_paciente=self.paciente,
                             fecha_vencimiento=timezone.now() + timedelta(days=10))

    def _con_modulo(self, **respuesta):
        cliente = mock.Mock()
        if "error" in respuesta:
            cliente.validar_para_canje.side_effect = respuesta["error"]
        else:
            cliente.validar_para_canje.return_value = ValidacionCupon(codigo="C-1", **respuesta)
        return mock.patch("integraciones.obtener_cliente", return_value=cliente), cliente

    def test_valido_segun_el_modulo(self):
        parche, cliente = self._con_modulo(valido=True)
        with parche:
            resultado = validar_cupon_para_canje(self.usuario, "C-1")
        self.assertTrue(resultado["valido"])
        cliente.validar_para_canje.assert_called_once_with(str(self.paciente.id_paciente), "C-1")

    def test_el_modulo_informa_no_valido(self):
        parche, _ = self._con_modulo(valido=False, motivo="Cupón vencido")
        with parche, self.assertRaisesMessage(ErrorDeDominio, "Cupón vencido"):
            validar_cupon_para_canje(self.usuario, "C-1")

    def test_modulo_caido_no_valida_con_datos_locales(self):
        parche, _ = self._con_modulo(error=IntegracionNoDisponible("caído", servicio="Cupones"))
        with parche, self.assertRaises(IntegracionNoDisponible):
            validar_cupon_para_canje(self.usuario, "C-1")
