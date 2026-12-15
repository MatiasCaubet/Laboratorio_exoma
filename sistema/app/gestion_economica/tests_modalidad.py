"""E01 I1-I2 / ESC-11 / ESC-13: el Estudio sale de Creado al pagar (Por pagar) o al pedir cobertura
(Pendiente de autorización); la habilitación se deriva y no agrega estados (D-28)."""
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.test import TestCase
from django.utils import timezone

from almacen.extraccion import retornos_a_pago
from almacen.proxima_accion import armar_contexto, proxima_accion
from config.factories import estudio, usuario
from estudios.estados import EstadoEstudio
from estudios.models import CambioDeEstado
from notificaciones.queries import elementos_del_grupo
from resultados.schemas import HistorialOut
from resultados.services import historial_detalle
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE

from .models import MPPreference, ObraSocial, Presupuesto
from .services import (autorizar_solicitud, crear_solicitud, desistir_solicitud, rechazar_solicitud,
                       registrar_decision_autorizacion, registrar_pago_particular)
from .services_mercadopago import _aprobar_pago_mp


class ModalidadTests(TestCase):
    def setUp(self):
        self.admin = usuario('admin_mod', rol=ADMINISTRATIVO)
        self.paciente = usuario('paciente_mod', rol=PACIENTE)
        self.estudio = estudio(medico=usuario('medico_mod', rol=MEDICO_TRATANTE), paciente_usuario=self.paciente)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.obra = ObraSocial.objects.create(nombre='OSDE', porcentaje_cobertura=Decimal('70'),
                                              id_externo='sim-os-001')

    def _pagar(self):
        registrar_pago_particular(self.paciente, SimpleNamespace(id_estudio=self.estudio.pk, cupon_codigo=None,
                                                                 origen='particular_simulado'))

    def _estado(self):
        self.estudio.refresh_from_db()
        return self.estudio.estado

    def _cambios(self):
        return list(CambioDeEstado.objects.filter(id_estudio=self.estudio).values_list('estado', flat=True))

    def _historial(self):
        return HistorialOut.from_orm(historial_detalle(actor=self.paciente, id_estudio=self.estudio.pk))

    def test_pago_con_tarjeta_pasa_a_por_pagar_y_habilita(self):
        self.assertFalse(self._historial().habilitado)
        self._pagar()
        self.assertEqual(self._estado(), EstadoEstudio.POR_PAGAR)
        self.assertEqual(self._cambios(), [EstadoEstudio.POR_PAGAR])
        self.assertTrue(self._historial().habilitado)

    def test_el_pago_previo_al_turno_no_es_un_retorno(self):
        self._pagar()
        self.assertEqual(retornos_a_pago(), {})
        self.estudio.refresh_from_db()
        self.assertEqual(proxima_accion(self.estudio, armar_contexto([self.estudio.pk])),
                         ("Reservar el turno", "Paciente"))

    def test_por_pagar_despues_de_turno_sacado_es_un_retorno(self):
        self._pagar()
        CambioDeEstado.objects.create(id_estudio=self.estudio, estado=EstadoEstudio.TURNO_SACADO)
        CambioDeEstado.objects.create(id_estudio=self.estudio, estado=EstadoEstudio.POR_PAGAR)
        self.assertEqual(len(retornos_a_pago()[self.estudio.pk]), 1)

    def test_pago_de_mercado_pago_pasa_a_por_pagar(self):
        pref = MPPreference.objects.create(
            id_estudio=self.estudio, preference_id='PREF-MOD', init_point='https://mp.test', cuotas=1,
            importe_neto_usd=Decimal('500'), importe_neto_ars=Decimal('500000'),
            cotizacion_usd_ars=Decimal('1000'), estado='pendiente', external_reference='mod')
        resultado = _aprobar_pago_mp(pref, 'PAY-MOD', {'transaction_amount': 500000}, SimpleNamespace(
            error=lambda *a: None, exception=lambda *a: None))
        self.assertTrue(resultado['ok'])
        self.assertEqual(self._estado(), EstadoEstudio.POR_PAGAR)

    def test_solicitud_pasa_a_pendiente(self):
        crear_solicitud(self.paciente, self.estudio.pk, 'sim-os-001', '12345678')
        self.assertEqual(self._estado(), EstadoEstudio.PENDIENTE_AUTORIZACION)
        self.assertEqual(self._cambios(), [EstadoEstudio.PENDIENTE_AUTORIZACION])
        self.assertFalse(self._historial().habilitado)

    def test_decision_autorizada_desde_creado_pasa_a_pendiente(self):
        registrar_decision_autorizacion(self.admin, SimpleNamespace(
            id_estudio=self.estudio.pk, id_obra_social=self.obra.pk, resultado='Autorizada', motivo=None))
        self.assertEqual(self._estado(), EstadoEstudio.PENDIENTE_AUTORIZACION)

    def test_bandeja_no_pide_decision_de_un_estudio_pagado(self):
        registrar_decision_autorizacion(self.admin, SimpleNamespace(
            id_estudio=self.estudio.pk, id_obra_social=self.obra.pk, resultado='Rechazada', motivo='Sin cobertura'))
        self.assertEqual(elementos_del_grupo('autorizacion_os').count(), 1)
        self._pagar()
        self.assertEqual(self._estado(), EstadoEstudio.PENDIENTE_AUTORIZACION)
        self.assertEqual(elementos_del_grupo('autorizacion_os').count(), 0)

    def _solicitar(self):
        return crear_solicitud(self.paciente, self.estudio.pk, 'sim-os-001', '12345678')

    def _accion(self):
        self.estudio.refresh_from_db()
        return proxima_accion(self.estudio, armar_contexto([self.estudio.pk]))[0]

    def test_cobertura_parcial_habilita_recien_con_el_saldo(self):
        autorizada = autorizar_solicitud(self.admin, self._solicitar().pk)
        self.assertLess(autorizada.porcentaje_cobertura, 100)
        self.assertFalse(self._historial().habilitado)
        self.estudio.refresh_from_db()
        self.assertEqual(proxima_accion(self.estudio, armar_contexto([self.estudio.pk])), ('Pagar el saldo', 'Paciente'))
        self._pagar()
        self.assertEqual(self._estado(), EstadoEstudio.PENDIENTE_AUTORIZACION)
        self.assertTrue(self._historial().habilitado)
        self.assertEqual(self._accion(), 'Reservar el turno')

    def test_rechazo_y_pago_particular(self):
        rechazar_solicitud(self.admin, self._solicitar().pk, 'Sin cobertura')
        self.assertEqual(self._estado(), EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._pagar()
        self.assertTrue(self._historial().habilitado)

    def test_solicitud_desistida_no_queda_por_decidir(self):
        solicitud = self._solicitar()
        self.assertEqual(elementos_del_grupo('autorizacion_os').count(), 1)
        self.assertEqual(self._accion(), 'Registrar la decisión de la obra social')
        desistir_solicitud(self.paciente, solicitud.pk)
        self.assertEqual(elementos_del_grupo('autorizacion_os').count(), 0)
        self.assertEqual(self._accion(), 'Pago o autorización pendiente')
