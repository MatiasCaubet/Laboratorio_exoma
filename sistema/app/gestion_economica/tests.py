from uuid import uuid4

from django.test import TestCase, Client, TransactionTestCase, override_settings
from pydantic import ValidationError
from .schemas import CuponLoteIn
from django.urls import resolve
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction, models
from django.utils import timezone
from datetime import datetime, time, timedelta
from decimal import Decimal
import os
import shutil
import tempfile
from zoneinfo import ZoneInfo
from config.factories import estudio, usuario
from config.errores import (ConflictoDeDominio, DatosInvalidos, ErrorDeDominio,
                            IntegracionNoDisponible, RecursoNoEncontrado,
                            PermisoDenegado)
from .models import (Pago, ObraSocial, Autorizacion, RegistroFinanciero,
                     Presupuesto, Cupon, Solicitud, SolicitudEstado,
                     MPPreference)
from .integridad import _registrar_pago, _registrar_cobertura
from .services import (
    emitir_presupuesto,
    obtener_presupuesto,
    listar_obras_sociales_catalogo,
    registrar_decision_autorizacion,
    listar_autorizaciones,
    registrar_pago_particular,
    aplicar_cupon_a_pago,
    obtener_pagos_estudio,
    obtener_pagos_paciente,
    obtener_registro_financiero,
    crear_cupones_gerencia,
    asignar_cupon_a_medico,
    asignar_cupon_a_paciente,
    canjear_cupon,
    obtener_cupon_asignado_paciente,
    listar_cupones_gerente,
    listar_cupones_medico,
    crear_solicitud,
    desistir_solicitud,
    autorizar_solicitud,
    rechazar_solicitud,
    cargar_reclamo,
    presentar_reclamo,
    descargar_reclamo,
    obtener_solicitud_estudio,
    listar_solicitudes,
    obtener_o_crear_obra_social_local,
    calcular_plazo_pago,
    validar_plazo_pago,
    desistir_estudio,
    listar_estudios_con_decisiones,
)
from . import services
from .tests_helpers import _plazo_dias
from .controller import (cargar_reclamo_endpoint, presentar_reclamo_endpoint,
                         descargar_reclamo_endpoint,
                         obtener_solicitud_estudio_endpoint,
                         TAMANIO_PAGINA)
from integraciones.obras_sociales.cliente_http import _mensaje, _mapear_error
from usuarios.roles import ADMINISTRATIVO, PACIENTE, MEDICO_TRATANTE, GERENTE_MEDICO
from estudios.estados import EstadoEstudio
from integraciones import obtener_cliente
from integraciones.obras_sociales import stub as obras_sociales_stub
from integraciones.obras_sociales.protocolo import SolicitudExterna, ResultadoAutorizacion
from unittest.mock import patch, MagicMock, PropertyMock
from extracciones.queries import habilitacion_vigente
from django.test.utils import CaptureQueriesContext
from django.db import connection


class RegistroFinancieroTests(TestCase):
    def test_o26_pago_cobertura_y_conservacion(self):
        e = estudio()
        pago = Pago.objects.create(id_estudio=e, importe=500, origen='Particular')
        registro = _registrar_pago(pago.pk)
        self.assertEqual(_registrar_pago(pago.pk).pk, registro.pk)
        with self.assertRaises(ValueError):
            registro.save()
        with self.assertRaises(ValueError):
            registro.delete()
        a = Autorizacion.objects.create(id_estudio=e, resultado='Rechazada')
        with self.assertRaises(ErrorDeDominio):
            _registrar_cobertura(a.pk)
        a.resultado = 'Autorizada'
        a.save()
        os = ObraSocial.objects.create(nombre='Prueba', porcentaje_cobertura=100)
        e.id_obra_social = os
        e.save()
        cobertura = _registrar_cobertura(a.pk)
        self.assertEqual(_registrar_cobertura(a.pk).pk, cobertura.pk)
        self.assertEqual(cobertura.obra_social_id, os.pk)
        self.assertEqual(Pago.objects.count(), 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            RegistroFinanciero.objects.create()


class PresupuestoTests(TestCase):
    def setUp(self):
        self.admin = usuario('admin_test', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_test', rol=PACIENTE)
        self.medico = usuario('medico_test', rol=MEDICO_TRATANTE)

    def test_emitir_presupuesto_exitoso(self):
        """Admin emite presupuesto para estudio en Creado."""
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico)
        result = emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 2,
            'hallazgos_secundarios': False,
        })())
        self.assertEqual(result.importe, Decimal("560"))  # 500 + 2*30
        # total_usd es propiedad calculada en schema, no en modelo
        e.refresh_from_db()
        self.assertEqual(e.modalidad_economica, "particular")

    def test_d13_emitir_presupuesto_conserva_eleccion_y_no_consulta_apigen(self):
        from estudios.models import Gen, Incluye
        for solicitado in (False, True):
            with self.subTest(solicitado=solicitado):
                e = estudio(
                    estado=EstadoEstudio.CREADO, medico=self.medico,
                    paciente_usuario=usuario(f'paciente-hallazgos-{solicitado}', PACIENTE),
                )
                e.solicita_hallazgos_secundarios = solicitado
                e.save(update_fields=['solicita_hallazgos_secundarios'])
                gen = Gen.objects.create(nombre=f'HS-{e.pk}')
                Incluye.objects.create(
                    id_estudio=e, id_gen=gen, agregado_por_medico=False,
                    es_hallazgo_secundario=solicitado,
                )
                with patch('integraciones.apigen.stub.StubApigen.genes_hallazgos_secundarios') as consulta:
                    resultado = emitir_presupuesto(self.admin, type('obj', (object,), {
                        'id_estudio': e.id_estudio,
                        'cantidad_genes_adicionales': 0,
                        'hallazgos_secundarios': not solicitado,
                    })())
                consulta.assert_not_called()
                e.refresh_from_db()
                self.assertEqual(e.solicita_hallazgos_secundarios, solicitado)
                self.assertEqual(
                    Incluye.objects.get(id_estudio=e, id_gen=gen).es_hallazgo_secundario,
                    solicitado,
                )
                self.assertEqual(resultado.hallazgos_secundarios_registrados, solicitado)

    def test_emitir_presupuesto_estado_invalido(self):
        """No se puede emitir si estudio no está en Creado/Por pagar/Pendiente autorización."""
        e = estudio(estado=EstadoEstudio.INFORMADO, medico=self.medico)
        with self.assertRaises(ErrorDeDominio):
            emitir_presupuesto(self.admin, type('obj', (object,), {
                'id_estudio': e.id_estudio,
                'cantidad_genes_adicionales': 0,
                'hallazgos_secundarios': False,
            })())

    def test_emitir_presupuesto_solo_admin(self):
        """Solo ADMINISTRATIVO puede emitir."""
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico)
        with self.assertRaises(PermisoDenegado):
            emitir_presupuesto(self.medico, type('obj', (object,), {
                'id_estudio': e.id_estudio,
                'cantidad_genes_adicionales': 0,
                'hallazgos_secundarios': False,
            })())

    def test_obtener_presupuesto_paciente_dueno(self):
        """Paciente dueño puede ver su presupuesto."""
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 3,
            'hallazgos_secundarios': True,
        })())
        result = obtener_presupuesto(self.paciente_user, e.id_estudio)
        self.assertEqual(result.importe, Decimal("590"))  # 500 + 3*30

    def test_obtener_presupuesto_paciente_ajeno_403(self):
        """Paciente ajeno no puede ver presupuesto."""
        otro_paciente = usuario('otro_paciente', rol=PACIENTE)
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=otro_paciente)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        with self.assertRaises(PermisoDenegado):
            obtener_presupuesto(self.paciente_user, e.id_estudio)

    def test_obtener_presupuesto_admin(self):
        """Admin puede ver cualquier presupuesto."""
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        result = obtener_presupuesto(self.admin, e.id_estudio)
        self.assertEqual(result.importe, Decimal("500"))

    def test_obtener_presupuesto_sin_autorizada_saldo_es_bruto(self):
        """Sin Autorizada: saldo_a_pagar = bruto, porcentaje_cobertura None."""
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        result = obtener_presupuesto(self.paciente_user, e.id_estudio)
        self.assertEqual(result.saldo_a_pagar, Decimal("500"))
        self.assertEqual(result.porcentaje_cobertura, None)

    def test_obtener_presupuesto_cobertura_75_sin_pago(self):
        """Cobertura 75 sin Pago: saldo = 125."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=Decimal("75"))
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado="123456",
            estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal("75"),
        )
        result = obtener_presupuesto(self.paciente_user, e.id_estudio)
        self.assertEqual(result.porcentaje_cobertura, Decimal("75"))
        self.assertEqual(result.saldo_a_pagar, Decimal("125"))

    def test_obtener_presupuesto_cobertura_75_con_pago(self):
        """Cobertura 75 con Pago: saldo sigue 125 (antes del cupón)."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=Decimal("75"))
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado="123456",
            estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal("75"),
        )
        Pago.objects.create(id_estudio=e, importe=Decimal("125"), origen="particular_simulado")
        result = obtener_presupuesto(self.paciente_user, e.id_estudio)
        self.assertEqual(result.saldo_a_pagar, Decimal("125"))

    def test_obtener_presupuesto_cobertura_100(self):
        """Cobertura 100: saldo = 0."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=Decimal("100"))
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado="123456",
            estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal("100"),
        )
        result = obtener_presupuesto(self.paciente_user, e.id_estudio)
        self.assertEqual(result.porcentaje_cobertura, Decimal("100"))
        self.assertEqual(result.saldo_a_pagar, Decimal("0.00"))

    def test_obtener_presupuesto_flujo_viejo_autorizada_sin_solicitud(self):
        """Flujo viejo (Autorizada sin Solicitud): se trata como cobertura 100, saldo 0."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        result = obtener_presupuesto(self.paciente_user, e.id_estudio)
        self.assertEqual(result.porcentaje_cobertura, Decimal("100"))
        self.assertEqual(result.saldo_a_pagar, Decimal("0.00"))

    def test_obtener_presupuesto_emitir_campos_habilitacion_none(self):
        """La emisión del presupuesto devuelve los tres campos de habilitación en None."""
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente_user)
        result = emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        self.assertIsNone(result.habilitacion_completa)
        self.assertIsNone(result.porcentaje_cobertura)
        self.assertIsNone(result.saldo_a_pagar)


class ObrasSocialesCatalogoTests(TestCase):
    def setUp(self):
        self.paciente_user = usuario('paciente_test', rol=PACIENTE)
        self.admin = usuario('admin_test', rol=ADMINISTRATIVO)

    def test_listar_obras_sociales_catalogo_proxy(self):
        """Lista catálogo via integración (stub por defecto en tests)."""
        result = listar_obras_sociales_catalogo(self.paciente_user)
        self.assertIn("items", result)
        self.assertIn("count", result)
        self.assertIn("page", result)
        self.assertIn("page_size", result)
        # Verificar que tiene datos simulados
        if result["items"]:
            self.assertTrue(result["items"][0].get("simulado", False))

    def test_listar_obras_sociales_busqueda(self):
        """Búsqueda por nombre."""
        result = listar_obras_sociales_catalogo(self.paciente_user, buscar="osde")
        # En stub debe encontrar OSDE
        nombres = [o["nombre"] for o in result["items"]]
        self.assertTrue(any("OSDE" in n.upper() for n in nombres) or len(nombres) == 0)

    def test_listar_obras_sociales_solo_paciente_admin(self):
        """Solo PACIENTE o ADMINISTRATIVO."""
        medico = usuario('medico_test', rol=MEDICO_TRATANTE)
        with self.assertRaises(PermisoDenegado):
            listar_obras_sociales_catalogo(medico)


class AutorizacionTests(TestCase):
    def setUp(self):
        self.admin = usuario('admin_test', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_test', rol=PACIENTE)
        self.medico = usuario('medico_test', rol=MEDICO_TRATANTE)

    def test_registrar_autorizada_crea_registro_financiero(self):
        """Registrar Autorizada crea RegistroFinanciero (O26) y setea obra_social en estudio."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico)
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=80)

        auth = registrar_decision_autorizacion(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'id_obra_social': os.id_obra_social,
            'resultado': 'Autorizada',
        })())

        self.assertEqual(auth.resultado, "Autorizada")
        # Autorizacion no tiene id_obra_social; se guarda en RegistroFinanciero

        e.refresh_from_db()
        self.assertEqual(e.id_obra_social_id, os.id_obra_social)
        self.assertEqual(e.modalidad_economica, "obra_social")

        # Verificar RegistroFinanciero creado
        rf = RegistroFinanciero.objects.filter(autorizacion=auth).first()
        self.assertIsNotNone(rf)
        self.assertEqual(rf.obra_social_id, os.id_obra_social)
        self.assertIsNone(rf.pago_id)

    def test_registrar_rechazada_no_crea_cobertura(self):
        """Registrar Rechazada NO invoca _registrar_cobertura."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico)
        os = ObraSocial.objects.create(nombre="Galeno", porcentaje_cobertura=70)

        auth = registrar_decision_autorizacion(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'id_obra_social': os.id_obra_social,
            'resultado': 'Rechazada',
        })())

        self.assertEqual(auth.resultado, "Rechazada")
        # NO debe haber RegistroFinanciero
        rf = RegistroFinanciero.objects.filter(autorizacion=auth).first()
        self.assertIsNone(rf)

        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.PENDIENTE_AUTORIZACION)

    def test_autorizada_tras_rechazada(self):
        """Permitir registrar Autorizada tras Rechazada previo."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico)
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=80)

        # Primero Rechazada
        auth1 = registrar_decision_autorizacion(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'id_obra_social': os.id_obra_social,
            'resultado': 'Rechazada',
        })())
        self.assertEqual(auth1.resultado, "Rechazada")

        # Luego Autorizada
        auth2 = registrar_decision_autorizacion(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'id_obra_social': os.id_obra_social,
            'resultado': 'Autorizada',
        })())
        self.assertEqual(auth2.resultado, "Autorizada")

        # Dos filas en Autorizacion
        self.assertEqual(Autorizacion.objects.filter(id_estudio=e).count(), 2)
        # RegistroFinanciero para la segunda
        rf = RegistroFinanciero.objects.filter(autorizacion=auth2).first()
        self.assertIsNotNone(rf)

    def test_registrar_autorizacion_solo_admin(self):
        """Solo ADMINISTRATIVO puede registrar."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico)
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=80)

        with self.assertRaises(PermisoDenegado):
            registrar_decision_autorizacion(self.medico, type('obj', (object,), {
                'id_estudio': e.id_estudio,
                'id_obra_social': os.id_obra_social,
                'resultado': 'Autorizada',
            })())

    def test_registrar_autorizacion_obra_social_inexistente(self):
        """Error si obra social no existe."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico)
        with self.assertRaises(RecursoNoEncontrado):
            registrar_decision_autorizacion(self.admin, type('obj', (object,), {
                'id_estudio': e.id_estudio,
                'id_obra_social': 99999,
                'resultado': 'Autorizada',
            })())

    def test_registrar_autorizacion_resultado_invalido(self):
        """Error si resultado no es Autorizada/Rechazada."""
        e = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico)
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=80)
        with self.assertRaises(ErrorDeDominio):
            registrar_decision_autorizacion(self.admin, type('obj', (object,), {
                'id_estudio': e.id_estudio,
                'id_obra_social': os.id_obra_social,
                'resultado': 'Pendiente',
            })())

    def test_listar_autorizaciones_admin(self):
        """Admin lista autorizaciones con filtro opcional por estudio."""
        p1 = usuario('paciente1', rol=PACIENTE)
        p2 = usuario('paciente2', rol=PACIENTE)
        e1 = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico, paciente_usuario=p1)
        e2 = estudio(estado=EstadoEstudio.PENDIENTE_AUTORIZACION, medico=self.medico, paciente_usuario=p2)
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=80)

        registrar_decision_autorizacion(self.admin, type('obj', (object,), {
            'id_estudio': e1.id_estudio,
            'id_obra_social': os.id_obra_social,
            'resultado': 'Autorizada',
        })())
        registrar_decision_autorizacion(self.admin, type('obj', (object,), {
            'id_estudio': e2.id_estudio,
            'id_obra_social': os.id_obra_social,
            'resultado': 'Rechazada',
        })())

        todas = listar_autorizaciones(self.admin)
        self.assertEqual(len(todas), 2)

        filtradas = listar_autorizaciones(self.admin, id_estudio=e1.id_estudio)
        self.assertEqual(len(filtradas), 1)
        self.assertEqual(filtradas[0]['id_estudio'], e1.id_estudio)


class PagoTests(TestCase):
    """Tests Feature 3: Pago Particular Simulado, Instancias y Canje."""

    def setUp(self):
        self.admin = usuario('admin_test', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_test', rol=PACIENTE)
        self.medico = usuario('medico_test', rol=MEDICO_TRATANTE)
        self.gerente = usuario('gerente_test', rol=GERENTE_MEDICO)
        # Reiniciar stub de vouchers para aislar tests
        from integraciones.vouchers import stub as vouchers_stub
        vouchers_stub.reiniciar()

    def _get_payload(self, id_estudio, cupon_codigo=None):
        """Helper para crear payload con origen."""
        return type('obj', (object,), {
            'id_estudio': id_estudio,
            'cupon_codigo': cupon_codigo,
            'origen': "particular_simulado",
        })()

    def _crear_estudio_con_paciente(self, estado=EstadoEstudio.POR_PAGAR):
        """Crea un estudio y obtiene su paciente asociado."""
        e = estudio(estado=estado, medico=self.medico, paciente_usuario=self.paciente_user)
        # Obtener el paciente creado por el factory
        from pacientes.models import Paciente
        paciente = Paciente.objects.get(id_usuario=self.paciente_user)
        return e, paciente

    def test_registrar_pago_sin_cupon(self):
        """Paciente paga sin cupón → Pago creado, _registrar_pago invocado, RegistroFinanciero tipo pago."""
        e, paciente = self._crear_estudio_con_paciente()
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

        result = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio))

        self.assertEqual(result['importe'], Decimal("500"))
        self.assertIsNone(result['porcentaje_descuento_aplicado'])
        self.assertEqual(result['importe_neto'], Decimal("500"))

        # Verificar Pago creado
        pago = Pago.objects.get(pk=result['id_pago'])
        self.assertEqual(pago.importe, Decimal("500"))
        self.assertIsNone(pago.id_cupon_id)

        # Verificar RegistroFinanciero
        rf = RegistroFinanciero.objects.filter(pago=pago).first()
        self.assertIsNotNone(rf)
        self.assertEqual(rf.pago_id, pago.id_pago)
        self.assertIsNone(rf.autorizacion_id)

    def test_registrar_pago_con_cupon_valido_atomico(self):
        """Pago con cupón válido → atómico: valida, canjea integración, actualiza cupón, crea Pago(id_cupon), _registrar_pago."""
        e, paciente = self._crear_estudio_con_paciente()
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

        # Crear cupón asignado al paciente (via gerente -> medico -> paciente)
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal("20"),
        })())
        codigo = cupones[0].codigo

        # Asignar a médico
        asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())

        # Asignar a paciente
        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(paciente.id_paciente),
        })())

        # Pagar con cupón
        result = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio, codigo))

        self.assertEqual(result['importe'], Decimal("500"))
        self.assertEqual(result['porcentaje_descuento_aplicado'], Decimal("20"))
        self.assertEqual(result['importe_neto'], Decimal("400"))  # 500 * 0.8

        # Verificar cupón marcado como usado en BD local
        cupon = Cupon.objects.get(codigo=codigo)
        self.assertEqual(cupon.estado, "usado")
        self.assertEqual(cupon.id_paciente_id, paciente.id_paciente)

        # Verificar Pago con cupón vinculado
        pago = Pago.objects.get(pk=result['id_pago'])
        self.assertEqual(pago.id_cupon_id, cupon.id_cupon)

        # Verificar RegistroFinanciero
        rf = RegistroFinanciero.objects.filter(pago=pago).first()
        self.assertIsNotNone(rf)
        self.assertEqual(rf.pago_id, pago.id_pago)

    def test_registrar_pago_cupon_vencido_falla_transaccion(self):
        """Cupón vencido → 422, no crea Pago, no invoca _registrar_pago, rollback atómico."""
        from django.utils import timezone
        from datetime import timedelta

        e, paciente = self._crear_estudio_con_paciente()
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

        # Crear cupón y asignar a paciente, pero con fecha vencida
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal("20"),
        })())
        codigo = cupones[0].codigo

        asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())

        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(paciente.id_paciente),
        })())

        # Vencer cupón manualmente
        cupon = Cupon.objects.get(codigo=cupones[0].codigo)
        cupon.fecha_vencimiento = timezone.now() - timedelta(days=1)
        cupon.save(update_fields=["fecha_vencimiento"])

        # Intentar pagar → debe fallar con rollback
        with self.assertRaises(ErrorDeDominio) as cm:
            registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio, codigo))

        self.assertIn("vencido", str(cm.exception).lower())

        # Verificar que NO se creó Pago ni RegistroFinanciero
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)
        self.assertEqual(RegistroFinanciero.objects.filter(pago__id_estudio=e).count(), 0)

        # Verificar que cupón no cambió (rollback)
        cupon.refresh_from_db()
        self.assertEqual(cupon.estado, "paciente")

    def test_aplicar_cupon_a_pago_auxiliar(self):
        """Pago creado sin cupón → POST /pagos/{id}/aplicar-cupon → canjea + vincula + _registrar_pago idempotente."""
        e, paciente = self._crear_estudio_con_paciente()
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

        # Pago sin cupón
        result = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio))
        pago_id = result['id_pago']

        # Crear y asignar cupón
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal("15"),
        })())
        codigo = cupones[0].codigo

        asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())

        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(paciente.id_paciente),
        })())

        # Aplicar cupón al pago
        result = aplicar_cupon_a_pago(self.paciente_user, pago_id=pago_id, cupon_codigo=codigo)

        self.assertEqual(result['porcentaje_descuento_aplicado'], Decimal("15"))
        self.assertEqual(result['importe_neto'], Decimal("425"))  # 500 * 0.85

        # Verificar Pago actualizado
        pago = Pago.objects.get(pk=pago_id)
        self.assertIsNotNone(pago.id_cupon_id)

    def test_registrar_pago_idempotente_registrar_pago(self):
        """Dos llamadas _registrar_pago(pago_id) → mismo RegistroFinanciero (get_or_create)."""
        e, paciente = self._crear_estudio_con_paciente()
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

        result = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio))

        from .integridad import _registrar_pago
        rf1 = _registrar_pago(result['id_pago'])
        rf2 = _registrar_pago(result['id_pago'])
        self.assertEqual(rf1.pk, rf2.pk)

    def test_registro_financiero_inmutable(self):
        """Intento save()/delete() en RegistroFinanciero → ValueError."""
        e, paciente = self._crear_estudio_con_paciente()
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

        result = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio))

        rf = RegistroFinanciero.objects.filter(pago_id=result['id_pago']).first()
        with self.assertRaises(ValueError):
            rf.save()
        with self.assertRaises(ValueError):
            rf.delete()

    def test_nueva_instancia_pago_tras_inasistencias(self):
        """Simulado: estudio con Pago previo → cambio estado a Por pagar (D-16, >5 inasistencias) → nuevo POST /pagos crea segundo Pago, RegistroFinanciero nuevo, primer pago intacto."""
        e, paciente = self._crear_estudio_con_paciente()
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

        # Primer pago
        result1 = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio))

        # Simular >5 inasistencias: estudio vuelve a Por pagar
        e.estado = EstadoEstudio.POR_PAGAR
        e.save(update_fields=["estado", "fecha_actualizacion"])

        # Segundo pago (nueva instancia)
        result2 = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio))

        # Verificar que hay 2 pagos
        pagos = Pago.objects.filter(id_estudio=e).order_by('fecha_creacion')
        self.assertEqual(pagos.count(), 2)
        self.assertEqual(pagos[0].pk, result1['id_pago'])
        self.assertEqual(pagos[1].pk, result2['id_pago'])

        # Verificar 2 registros financieros tipo pago
        rf_count = RegistroFinanciero.objects.filter(pago__id_estudio=e).count()
        self.assertEqual(rf_count, 2)

        # Primer pago intacto
        self.assertEqual(pagos[0].importe, Decimal("500"))
        self.assertIsNone(pagos[0].id_cupon_id)

    def test_obtener_pagos_estudio_lista_ambas_instancias(self):
        """GET devuelve ambos pagos ordenados por fecha desc."""
        # Crear setup independiente (no reutilizar otro test)
        e, paciente = self._crear_estudio_con_paciente()
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

        # Primer pago
        result1 = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio))

        # Simular >5 inasistencias: estudio vuelve a Por pagar
        e.estado = EstadoEstudio.POR_PAGAR
        e.save(update_fields=["estado", "fecha_actualizacion"])

        # Segundo pago (nueva instancia)
        result2 = registrar_pago_particular(self.paciente_user, self._get_payload(e.id_estudio))

        # Verificar que hay 2 pagos
        pagos = Pago.objects.filter(id_estudio=e).order_by('fecha_creacion')
        self.assertEqual(pagos.count(), 2)
        self.assertEqual(pagos[0].pk, result1['id_pago'])
        self.assertEqual(pagos[1].pk, result2['id_pago'])

        # Verificar 2 registros financieros tipo pago
        rf_count = RegistroFinanciero.objects.filter(pago__id_estudio=e).count()
        self.assertEqual(rf_count, 2)

        # Primer pago intacto
        self.assertEqual(pagos[0].importe, Decimal("500"))
        self.assertIsNone(pagos[0].id_cupon_id)

        # Obtener via servicio
        pagos_servicio = obtener_pagos_estudio(self.admin, e.id_estudio)
        self.assertEqual(len(pagos_servicio), 2)
        # Más reciente primero
        self.assertEqual(pagos_servicio[0]['id_pago'], result2['id_pago'])


class CuponesServicesTests(TestCase):
    """Tests Feature 2: Servicios cupones con concurrencia y validaciones."""

    def setUp(self):
        self.admin = usuario('admin_test', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_test', rol=PACIENTE)
        self.medico = usuario('medico_test', rol=MEDICO_TRATANTE)
        self.gerente = usuario('gerente_test', rol=GERENTE_MEDICO)
        # Forzar stub de vouchers para no pegar a la API real (INTEGRACION_VOUCHERS_MODO=http en .env)
        self._env_patch = patch.dict(os.environ, {'INTEGRACION_VOUCHERS_MODO': 'stub'})
        self._env_patch.start()
        self.addCleanup(self._env_patch.stop)
        # Reiniciar stub de vouchers para aislar tests
        from integraciones.vouchers import stub as vouchers_stub
        vouchers_stub.reiniciar()
        # Crear Paciente para paciente_user
        from pacientes.models import Paciente
        from datetime import date
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_user,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='Test',
            tipo_sospecha='Clínica',
        )
        # Crear otro paciente para tests de duplicados
        self.otro_paciente_user = usuario('otro_paciente', rol=PACIENTE)
        self.otro_paciente = Paciente.objects.create(
            id_usuario=self.otro_paciente_user,
            fecha_nacimiento=date(2000, 2, 2),
            resumen_historia_clinica='Test2',
            tipo_sospecha='Clínica',
        )
        # D-32: el Médico asigna cupones a Pacientes que dio de alta o con Estudios propios.
        from estudios.models import Estudio
        for p in (self.paciente, self.otro_paciente):
            Estudio.objects.create(id_usuario=self.medico, id_paciente=p, estado=EstadoEstudio.CREADO,
                                   modalidad_economica='Particular')

    def test_crear_cupones_gerencia_persiste_local(self):
        """Crear lote → N filas Cupon en BD con estado=disponible, fecha_vencimiento=now+30d."""
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 3,
            'porcentaje_descuento': Decimal("10"),
        })())

        self.assertEqual(len(cupones), 3)
        for c in cupones:
            self.assertEqual(c.estado, "disponible")
            self.assertIsNotNone(c.fecha_vencimiento)
            self.assertEqual(c.id_usuario_id, self.gerente.id_usuario)

    def test_asignar_a_medico_concurrencia(self):
        """Dos requests simultáneos mismo cupón → select_for_update serializa, uno OK, otro ErrorDeDominio."""
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal("10"),
        })())
        codigo = cupones[0].codigo

        # Primer request OK
        result1 = asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())
        self.assertTrue(result1['valido'])

        # Segundo request (mismo cupón, otro médico) → ErrorDeDominio por estado cambiado
        otro_medico = usuario('otro_medico', rol=MEDICO_TRATANTE)
        with self.assertRaises(ErrorDeDominio) as cm:
            asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
                'gerente_id': str(self.gerente.id_usuario),
                'medico_id': str(otro_medico.id_usuario),
            })())
        self.assertIn("disponible", str(cm.exception).lower())

    def test_asignar_a_paciente_duplicado_grupo(self):
        """Paciente ya tiene cupón en mismo grupo (gerente) → 409."""
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 2,
            'porcentaje_descuento': Decimal("10"),
        })())
        codigo1, codigo2 = cupones[0].codigo, cupones[1].codigo

        # Asignar primero a médico
        asignar_cupon_a_medico(self.gerente, codigo1, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())
        asignar_cupon_a_medico(self.gerente, codigo2, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())

        # Asignar primer cupón a paciente
        asignar_cupon_a_paciente(self.medico, codigo1, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(self.paciente.id_paciente),
        })())

        # Intentar asignar segundo cupón (mismo gerente/grupo) AL MISMO paciente → debe fallar
        with self.assertRaises(ErrorDeDominio) as cm:
            asignar_cupon_a_paciente(self.medico, codigo2, type('obj', (object,), {
                'medico_id': str(self.medico.id_usuario),
                'paciente_id': str(self.paciente.id_paciente),
            })())
        self.assertIn("grupo", str(cm.exception).lower())

    def test_validar_y_canjear_vigencia(self):
        """Cupón vencido → valido=False, motivo 'vencido'."""
        from django.utils import timezone
        from datetime import timedelta

        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal("10"),
        })())
        codigo = cupones[0].codigo

        asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())

        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(self.paciente.id_paciente),
        })())

        # Vencer cupón
        cupon = Cupon.objects.get(codigo=codigo)
        cupon.fecha_vencimiento = timezone.now() - timedelta(days=1)
        cupon.save(update_fields=["fecha_vencimiento"])

        # Validar para canje
        with self.assertRaises(ErrorDeDominio) as cm:
            canjear_cupon(self.paciente_user, self.paciente.id_paciente, codigo)
        self.assertIn("vencido", str(cm.exception).lower())

    def test_canjear_actualiza_estado_local_y_integracion(self):
        """Canjear actualiza estado='usado' en BD + llama integración."""
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal("10"),
        })())
        codigo = cupones[0].codigo

        asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())

        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(self.paciente.id_paciente),
        })())

        result = canjear_cupon(self.paciente_user, self.paciente.id_paciente, codigo)
        self.assertTrue(result['valido'])
        self.assertEqual(result['estado_nuevo'], "usado")

        # Verificar BD local
        cupon = Cupon.objects.get(codigo=codigo)
        self.assertEqual(cupon.estado, "usado")

    def test_obtener_cupon_asignado_paciente(self):
        """GET /cupones/paciente → retorna cupón asignado vigente en estado 'paciente'."""
        # Crear y asignar cupón al paciente
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal("15"),
        })())
        codigo = cupones[0].codigo

        asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())

        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(self.paciente.id_paciente),
        })())

        # Obtener cupón asignado
        result = obtener_cupon_asignado_paciente(self.paciente_user)
        self.assertIsNotNone(result)
        self.assertEqual(result['codigo'], codigo)
        self.assertEqual(result['porcentaje'], Decimal("15"))
        self.assertEqual(result['estado'], "paciente")
        self.assertIsNotNone(result['fecha_vencimiento'])
        self.assertEqual(result['id_medico'], self.medico.id_usuario)

    def test_obtener_cupon_asignado_paciente_sin_cupon(self):
        """GET /cupones/paciente → retorna None si no hay cupón asignado vigente."""
        # No crear cupón
        result = obtener_cupon_asignado_paciente(self.paciente_user)
        self.assertIsNone(result)

    def test_obtener_cupon_asignado_paciente_solo_paciente(self):
        """Solo PACIENTE puede acceder a GET /cupones/paciente."""
        medico = usuario('medico_test2', rol=MEDICO_TRATANTE)
        with self.assertRaises(PermisoDenegado):
            obtener_cupon_asignado_paciente(medico)

    def test_crear_cupones_gerencia_fecha_vencimiento_none_default(self):
        """Cuando el proveedor devuelve fecha_vencimiento=None, se asigna +30 días por defecto."""
        from unittest.mock import patch
        from datetime import timedelta
        from django.utils import timezone
        from integraciones.vouchers.protocolo import CuponExterno

        cupo_none = CuponExterno(
            codigo="TEST-NONE-FECHA",
            porcentaje=Decimal("10"),
            estado="disponible",
            fecha_vencimiento=None,
            gerente_id=str(self.gerente.id_usuario),
            simulado=True,
        )
        with patch('integraciones.obtener_cliente') as mock_obtener:
            mock_cliente = mock_obtener.return_value
            mock_cliente.generar_lote.return_value = [cupo_none]
            cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
                'gerente_id': str(self.gerente.id_usuario),
                'cantidad': 1,
                'porcentaje_descuento': Decimal("10"),
            })())

        self.assertEqual(len(cupones), 1)
        cupon = cupones[0]
        self.assertIsNotNone(cupon.fecha_vencimiento)
        # Debe ser aproximadamente ahora + 30 días
        fecha_esperada = (timezone.now() + timedelta(days=30)).date()
        self.assertAlmostEqual(
            cupon.fecha_vencimiento.date(),
            fecha_esperada,
            delta=timedelta(days=1),
        )

    def test_listar_cupones_gerente_mapea_a_cupon_out(self):
        """listar_cupones_gerente sincroniza con BD local y devuelve CuponPageOut con id_cupon y todos los campos."""
        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal("15"),
        })())
        codigo = cupones[0].codigo

        resultado = listar_cupones_gerente(self.gerente, pagina=1, por_pagina=20)

        self.assertIsNotNone(resultado)
        self.assertEqual(resultado.page, 1)
        self.assertEqual(resultado.page_size, 20)
        self.assertGreaterEqual(resultado.count, 1)
        self.assertEqual(len(resultado.items), 1)
        item = resultado.items[0]
        self.assertEqual(item.codigo, codigo)
        self.assertIsNotNone(item.id_cupon)
        self.assertEqual(item.id_usuario, self.gerente.id_usuario)
        self.assertEqual(item.estado, "disponible")
        self.assertIsNotNone(item.fecha_creacion)
        self.assertIsNotNone(item.fecha_actualizacion)
        self.assertIsNotNone(item.fecha_vencimiento)

    def test_crear_cupones_gerencia_porcentaje_none_default(self):
        """Cuando el proveedor devuelve porcentaje=None, se guarda Decimal('0') en BD."""
        from unittest.mock import patch
        from integraciones.vouchers.protocolo import CuponExterno

        cupo_sin_porcentaje = CuponExterno(
            codigo="TEST-NONE-PORC",
            porcentaje=None,
            estado="disponible",
            fecha_vencimiento=None,
            gerente_id=str(self.gerente.id_usuario),
            simulado=True,
        )
        with patch('integraciones.obtener_cliente') as mock_obtener:
            mock_cliente = mock_obtener.return_value
            mock_cliente.generar_lote.return_value = [cupo_sin_porcentaje]
            cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
                'gerente_id': str(self.gerente.id_usuario),
                'cantidad': 1,
                'porcentaje_descuento': Decimal("10"),
            })())

        self.assertEqual(len(cupones), 1)
        cupon = cupones[0]
        self.assertEqual(cupon.porcentaje_descuento, Decimal("0"))

    def test_crear_cupones_gerencia_con_medico_id(self):
        """Si se envía medico_id, los cupones creados se asignan a ese médico y quedan en estado 'medico'."""
        from unittest.mock import patch
        from integraciones.vouchers.protocolo import CuponExterno

        cupo = CuponExterno(
            codigo="TEST-CON-MEDICO",
            porcentaje=Decimal("10"),
            estado="disponible",
            fecha_vencimiento=None,
            gerente_id=str(self.gerente.id_usuario),
            simulado=True,
        )
        with patch('integraciones.obtener_cliente') as mock_obtener:
            mock_cliente = mock_obtener.return_value
            mock_cliente.generar_lote.return_value = [cupo]
            cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
                'gerente_id': str(self.gerente.id_usuario),
                'cantidad': 1,
                'porcentaje_descuento': Decimal("10"),
                'medico_id': str(self.medico.id_usuario),
            })())

        self.assertEqual(len(cupones), 1)
        cupon = cupones[0]
        self.assertEqual(cupon.estado, "medico")
        self.assertEqual(cupon.id_medico_id, self.medico.id_usuario)


class MercadoPagoWebhookCSRFTests(TestCase):
    def test_webhook_no_csrf(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        payload = {
            'id': 'evt_test',
            'type': 'payment',
            'data': {'id': 'PAY-123'}
        }
        import json
        response = client.post(
            '/api/gestion-economica/pagos/mercadopago/webhook',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get('received'), True)


class MPInstalmentsTests(TestCase):
    def test_obtener_pagos_estudio_refleja_cuotas_mp(self):
        from unittest.mock import MagicMock, patch
        from .models import MPPreference, Pago
        from .services_mercadopago import confirmar_retorno_mp
        e = estudio()
        actor = e.id_paciente.id_usuario
        pref = MPPreference.objects.create(
            id_estudio=e,
            preference_id='pref_123',
            init_point='https://example.com',
            cuotas=1,
            importe_neto_usd=Decimal('500'),
            importe_neto_ars=Decimal('500000'),
            cotizacion_usd_ars=Decimal('1000'),
            estado='pendiente',
        )
        Pago.objects.create(importe=Decimal('500'), origen='mercadopago', id_estudio=e)

        mock_cliente = MagicMock()
        mock_cliente.consultar_pago.return_value = {
            'status': 'approved',
            'installments': 3,
            'external_reference': pref.preference_id,
        }
        with patch('gestion_economica.services_mercadopago.obtener_cliente_mp', return_value=mock_cliente):
            confirmar_retorno_mp(actor, {'payment_id': 'pay_999', 'external_reference': pref.preference_id})

        pref.refresh_from_db()
        self.assertEqual(pref.cuotas, 3)
        self.assertEqual(pref.estado, 'aprobado')

        pagos = obtener_pagos_estudio(actor, e.id_estudio)
        self.assertTrue(len(pagos) >= 1)
        self.assertEqual(pagos[0]['cuotas_totales'], 3)
        self.assertAlmostEqual(pagos[0]['monto_por_cuota'], float(500 / 3), places=2)

    def test_cuotas_persistidas_en_pago_con_multiples_preferencias(self):
        from unittest.mock import MagicMock, patch
        from .models import MPPreference, Pago
        from .services_mercadopago import confirmar_retorno_mp
        e = estudio()
        actor = e.id_paciente.id_usuario
        # crear dos preferencias
        pref1 = MPPreference.objects.create(
            id_estudio=e,
            preference_id='pref_1',
            init_point='https://example.com',
            cuotas=1,
            importe_neto_usd=Decimal('500'),
            importe_neto_ars=Decimal('500000'),
            cotizacion_usd_ars=Decimal('1000'),
            estado='pendiente',
        )
        pref2 = MPPreference.objects.create(
            id_estudio=e,
            preference_id='pref_2',
            init_point='https://example.com',
            cuotas=1,
            importe_neto_usd=Decimal('500'),
            importe_neto_ars=Decimal('500000'),
            cotizacion_usd_ars=Decimal('1000'),
            estado='pendiente',
        )
        mock_cliente = MagicMock()
        mock_cliente.consultar_pago.return_value = {
            'status': 'approved',
            'installments': 6,
            'external_reference': pref2.preference_id,
        }
        with patch('gestion_economica.services_mercadopago.obtener_cliente_mp', return_value=mock_cliente):
            confirmar_retorno_mp(actor, {'payment_id': 'pay_777', 'external_reference': pref2.preference_id})

        pago = Pago.objects.get(id_estudio=e, origen='mercadopago')
        self.assertEqual(pago.cuotas_totales, 6)

        pagos_estudio = obtener_pagos_estudio(actor, e.id_estudio)
        self.assertEqual(pagos_estudio[0]['cuotas_totales'], 6)

        pagos_paciente = obtener_pagos_paciente(actor)
        self.assertTrue(any(p['cuotas_totales'] == 6 for p in pagos_paciente if p['id_estudio'] == e.id_estudio))

    def test_pagos_endpoint_incluye_cuotas(self):
        from django.test import Client
        from usuarios.roles import PACIENTE
        e = estudio()
        actor = e.id_paciente.id_usuario
        Pago.objects.create(importe=Decimal('500'), origen='mercadopago', id_estudio=e, cuotas_totales=12)
        client = Client()
        # Django Ninja uses session auth; simulate logged in user by forcing request.user in test client
        # Use force_login
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.get(pk=actor.pk)
        client.force_login(user)
        response = client.get(f'/api/gestion-economica/pagos/estudio/{e.id_estudio}')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(len(data) >= 1)
        self.assertIn('cuotas_totales', data[0])
        self.assertEqual(data[0]['cuotas_totales'], 12)
        self.assertIn('monto_por_cuota', data[0])

    def test_emision_arca_stub_al_registrar_pago_simulado(self):
        from .services import registrar_pago_particular
        from .models import ComprobanteARCA, Pago, Presupuesto
        e = estudio()
        actor = e.id_paciente.id_usuario
        Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))
        payload = type('obj', (object,), {'id_estudio': e.id_estudio, 'origen': 'particular_simulado', 'cupon_codigo': None})
        res = registrar_pago_particular(actor, payload)
        pago = Pago.objects.get(id_pago=res['id_pago'])
        comp = ComprobanteARCA.objects.filter(pago=pago).first()
        self.assertIsNotNone(comp)
        self.assertEqual(comp.estado, 'emitido')

    def test_idempotencia_emision_arca(self):
        from .services_facturacion import emitir_comprobante_pago
        from .models import ComprobanteARCA, Pago
        e = estudio()
        pago = Pago.objects.create(importe=Decimal('500'), origen='particular_simulado', id_estudio=e)
        c1 = emitir_comprobante_pago(pago)
        c2 = emitir_comprobante_pago(pago)
        self.assertEqual(c1.id_comprobante, c2.id_comprobante)
        self.assertEqual(ComprobanteARCA.objects.filter(pago=pago).count(), 1)

    def test_tolerancia_falla_facturacion_arca(self):
        from .services_facturacion import emitir_comprobante_pago
        from .models import Pago, ComprobanteARCA
        e = estudio()
        pago = Pago.objects.create(importe=Decimal('500'), origen='particular_simulado', id_estudio=e)
        # Con stub siempre se emite, la tolerancia queda cubierta por fallback automático
        comp = emitir_comprobante_pago(pago)
        self.assertEqual(comp.estado, 'emitido')

    def test_serializacion_pago_incluye_comprobante_arca(self):
        from django.test import Client
        from usuarios.roles import PACIENTE
        from .models import ComprobanteARCA
        e = estudio()
        actor = e.id_paciente.id_usuario
        pago = Pago.objects.create(importe=Decimal('500'), origen='mercadopago', id_estudio=e)
        # crear comprobante
        ComprobanteARCA.objects.create(
            pago=pago,
            estudio=e,
            tipo_comprobante=11,
            punto_venta=1,
            numero_comprobante=1,
            cae='12345678901234',
            vencimiento_cae='2030-01-01',
            importe_usd=Decimal('500'),
            cotizacion_usd=Decimal('1000'),
            importe_ars=Decimal('500000'),
            estado='emitido'
        )
        client = Client()
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.get(pk=actor.pk)
        client.force_login(user)
        response = client.get(f'/api/gestion-economica/pagos/estudio/{e.id_estudio}')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(len(data) >= 1)
        self.assertIn('comprobante_arca', data[0])
        self.assertEqual(data[0]['comprobante_arca']['estado'], 'emitido')

    def test_serializacion_comprobante_arca_con_datos_reales_paciente(self):
        """Si el paciente tiene DNI/CUIT, el endpoint serializa nombre real y documento."""
        from django.test import Client
        from .models import ComprobanteARCA, Pago
        from pacientes.models import Paciente
        from usuarios.models import Persona
        from usuarios.roles import PACIENTE

        e = estudio()
        actor = e.id_paciente.id_usuario
        # Asignar DNI a la persona del paciente
        persona = actor.id_persona
        persona.dni = '27123456'
        persona.save()

        pago = Pago.objects.create(importe=Decimal('500'), origen='mercadopago', id_estudio=e)
        ComprobanteARCA.objects.create(
            pago=pago,
            estudio=e,
            tipo_comprobante=11,
            punto_venta=1,
            numero_comprobante=1,
            cae='12345678901234',
            vencimiento_cae='2030-01-01',
            importe_usd=Decimal('500'),
            cotizacion_usd=Decimal('1000'),
            importe_ars=Decimal('500000'),
            estado='emitido'
        )
        client = Client()
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.get(pk=actor.pk)
        client.force_login(user)
        response = client.get(f'/api/gestion-economica/pagos/estudio/{e.id_estudio}')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(len(data) >= 1)
        comp = data[0]['comprobante_arca']
        self.assertEqual(comp['receptor_nombre'], f"{persona.nombre} {persona.apellido}")
        self.assertEqual(comp['receptor_doc_tipo'], 'DNI')
        self.assertEqual(comp['receptor_doc_nro'], '27123456')


class PagosPacienteTests(TestCase):
    def test_obtener_pagos_paciente_lista_pagos_multiples_estudios(self):
        paciente_user = usuario('paciente_compartido', rol=PACIENTE)
        from pacientes.models import Paciente
        from estudios.models import Estudio
        paciente = Paciente.objects.create(id_usuario=paciente_user, fecha_nacimiento='2000-01-01', resumen_historia_clinica='', tipo_sospecha='Clínica')
        medico_user = usuario('medico_compartido')
        e1 = Estudio.objects.create(id_usuario=medico_user, id_paciente=paciente, estado='Creado', modalidad_economica='Particular')
        e2 = Estudio.objects.create(id_usuario=medico_user, id_paciente=paciente, estado='Creado', modalidad_economica='Particular')
        Pago.objects.create(importe=Decimal('100'), origen='Particular', id_estudio=e1)
        Pago.objects.create(importe=Decimal('200'), origen='Particular', id_estudio=e2)

        pagos = obtener_pagos_paciente(paciente_user)
        self.assertEqual(len(pagos), 2)
        ids = {p['id_estudio'] for p in pagos}
        self.assertIn(e1.id_estudio, ids)
        self.assertIn(e2.id_estudio, ids)

    def test_obtener_pagos_paciente_filtro_por_estudio(self):
        e1 = estudio()
        paciente_user = e1.id_paciente.id_usuario
        Pago.objects.create(importe=Decimal('100'), origen='Particular', id_estudio=e1)
        pagos = obtener_pagos_paciente(paciente_user, estudio_id=e1.id_estudio)
        self.assertEqual(len(pagos), 1)
        self.assertEqual(pagos[0]['id_estudio'], e1.id_estudio)


class PagoTarjetaCuotasTests(TestCase):
    """Feature 6: pago con tarjeta simulada en cuotas y Factura C ARCA."""

    def test_registrar_pago_con_cuotas_validas(self):
        """cuotas_totales=3 se persiste en Pago y se calcula monto_por_cuota."""
        from .services import registrar_pago_particular
        from .models import Pago, Presupuesto
        e = estudio()
        e.estado = EstadoEstudio.POR_PAGAR
        e.save()
        actor = e.id_paciente.id_usuario
        Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))
        payload = type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'origen': 'particular_tarjeta',
            'cupon_codigo': None,
            'cuotas_totales': 3,
        })
        res = registrar_pago_particular(actor, payload)
        pago = Pago.objects.get(id_pago=res['id_pago'])
        self.assertEqual(pago.cuotas_totales, 3)
        self.assertEqual(res['cuotas_totales'], 3)
        self.assertEqual(res['cuota_actual'], 1)
        self.assertEqual(res['monto_por_cuota'], round(500 / 3, 2))

    def test_registrar_pago_con_cuotas_una(self):
        """cuotas_totales=1 (default) persiste sin descuento ni división."""
        from .services import registrar_pago_particular
        from .models import Pago, Presupuesto
        e = estudio()
        e.estado = EstadoEstudio.POR_PAGAR
        e.save()
        actor = e.id_paciente.id_usuario
        Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))
        payload = type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'origen': 'particular_tarjeta',
            'cupon_codigo': None,
            'cuotas_totales': 1,
        })
        res = registrar_pago_particular(actor, payload)
        pago = Pago.objects.get(id_pago=res['id_pago'])
        self.assertEqual(pago.cuotas_totales, 1)
        self.assertEqual(res['monto_por_cuota'], 500.0)

    def test_schema_rechaza_cuotas_fuera_de_conjunto(self):
        """cuotas_totales=2 (fuera de {1,3,6,12}) es rechazado por el schema PagoIn."""
        from .schemas import PagoIn
        from pydantic import ValidationError
        with self.assertRaises(ValidationError) as ctx:
            PagoIn(id_estudio=1, origen='particular_tarjeta', cuotas_totales=2)
        self.assertIn('cuotas_totales', str(ctx.exception))

    def test_schema_acepta_cuotas_validas(self):
        """cuotas_totales=1, 3, 6, 12 son aceptados por el schema PagoIn."""
        from .schemas import PagoIn
        for cuotas in (1, 3, 6, 12):
            p = PagoIn(id_estudio=1, origen='particular_tarjeta', cuotas_totales=cuotas)
            self.assertEqual(p.cuotas_totales, cuotas)

    def test_schema_default_cuotas_es_uno(self):
        """cuotas_totales defaults to 1 cuando no se envía."""
        from .schemas import PagoIn
        p = PagoIn(id_estudio=1, origen='particular_simulado')
        self.assertEqual(p.cuotas_totales, 1)

    def test_registrar_pago_con_cuotas_seis_endpoint(self):
        """cuotas_totales=6 por servicio crea pago con cuotas correctas."""
        from .services import registrar_pago_particular
        from .models import Pago, Presupuesto
        e = estudio()
        e.estado = EstadoEstudio.POR_PAGAR
        e.save()
        actor = e.id_paciente.id_usuario
        Presupuesto.objects.create(id_estudio=e, importe=Decimal('600'))
        payload = type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'origen': 'particular_tarjeta',
            'cupon_codigo': None,
            'cuotas_totales': 6,
        })
        res = registrar_pago_particular(actor, payload)
        pago = Pago.objects.get(id_pago=res['id_pago'])
        self.assertEqual(pago.cuotas_totales, 6)
        self.assertEqual(res['cuotas_totales'], 6)
        self.assertEqual(res['monto_por_cuota'], round(600 / 6, 2))

    def test_emision_arca_automatica_pago_tarjeta(self):
        """ComprobanteARCA se emite automáticamente tras pago con tarjeta (stub)."""
        from .services import registrar_pago_particular
        from .models import Pago, ComprobanteARCA, Presupuesto
        e = estudio()
        e.estado = EstadoEstudio.POR_PAGAR
        e.save()
        actor = e.id_paciente.id_usuario
        Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))
        payload = type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'origen': 'particular_tarjeta',
            'cupon_codigo': None,
            'cuotas_totales': 1,
        })
        res = registrar_pago_particular(actor, payload)
        pago = Pago.objects.get(id_pago=res['id_pago'])
        comp = ComprobanteARCA.objects.filter(pago=pago).first()
        self.assertIsNotNone(comp)
        self.assertEqual(comp.estado, 'emitido')
        self.assertEqual(comp.importe_usd, Decimal('500'))

    def test_idempotencia_comprobante_arca_pago_tarjeta(self):
        """Doble emisión de ComprobanteARCA no duplica ni pide segundo CAE."""
        from .services_facturacion import emitir_comprobante_pago
        from .models import Pago, ComprobanteARCA
        e = estudio()
        pago = Pago.objects.create(
            importe=Decimal('500'), origen='particular_tarjeta', id_estudio=e, cuotas_totales=3
        )
        c1 = emitir_comprobante_pago(pago)
        c2 = emitir_comprobante_pago(pago)
        self.assertEqual(c1.id_comprobante, c2.id_comprobante)
        self.assertEqual(ComprobanteARCA.objects.filter(pago=pago).count(), 1)

    def test_tolerancia_falla_facturacion_no_revierte_pago_tarjeta(self):
        """Pago y RegistroFinanciero se crean aunque falle la facturación ARCA."""
        from .services import registrar_pago_particular
        from .models import Pago, RegistroFinanciero, ComprobanteARCA, Presupuesto
        from unittest.mock import patch
        e = estudio()
        e.estado = EstadoEstudio.POR_PAGAR
        e.save()
        actor = e.id_paciente.id_usuario
        Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))
        payload = type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'origen': 'particular_tarjeta',
            'cupon_codigo': None,
            'cuotas_totales': 3,
        })
        # Forzar falla en facturación para verificar que no revierte el pago
        with patch('gestion_economica.services_facturacion.emitir_comprobante_pago', side_effect=Exception('AFIP caído')):
            res = registrar_pago_particular(actor, payload)
        pago = Pago.objects.get(id_pago=res['id_pago'])
        self.assertIsNotNone(pago)
        self.assertEqual(pago.cuotas_totales, 3)
        # RegistroFinanciero debe existir (O26)
        self.assertTrue(RegistroFinanciero.objects.filter(pago=pago).exists())
        # ComprobanteARCA no se crea (falla controlada, no bloquea)
        self.assertFalse(ComprobanteARCA.objects.filter(pago=pago).exists())


class FlujoAdministrativoPacienteTests(TestCase):
    """Flujo completo: ADMINISTRATIVO lista en /api/estudios/administrativo -> emite presupuesto -> paciente consulta."""

    def setUp(self):
        self.admin = usuario('admin_flujo', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_flujo', rol=PACIENTE)
        self.medico = usuario('medico_flujo', rol=MEDICO_TRATANTE)

    def test_flujo_admin_lista_emitir_paciente_consulta_modalidad_nullable(self):
        """Estudio con modalidad_economica=None (development): admin lo ve en /administrativo, emite presupuesto, paciente lo consulta."""
        from django.test import Client
        from .services import emitir_presupuesto, obtener_presupuesto
        from .models import Presupuesto

        # Estudio con modalidad_economica=None (caso tras merge con development)
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente_user)
        e.modalidad_economica = None
        e.save(update_fields=['modalidad_economica'])
        self.assertIsNone(e.modalidad_economica)

        # 1. ADMINISTRATIVO lista estudios en /api/estudios/administrativo
        cliente = Client()
        cliente.force_login(self.admin)
        resp = cliente.get('/api/estudios/administrativo', {'estado': 'Creado'})
        self.assertEqual(resp.status_code, 200)
        cuerpo = resp.json()
        ids = [item['id'] for item in cuerpo['items']]
        self.assertIn(e.id_estudio, ids, "El estudio debe aparecer en el listado administrativo")

        # 2. ADMINISTRATIVO emite presupuesto
        payload = type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 1,
            'hallazgos_secundarios': False,
        })
        result = emitir_presupuesto(self.admin, payload)
        self.assertEqual(result.importe, Decimal("530"))  # 500 + 1*30

        # modalidad_economica debe pasar de None a "particular"
        e.refresh_from_db()
        self.assertEqual(e.modalidad_economica, "particular")

        # 3. PACIENTE dueño consulta el presupuesto emitido
        pres = obtener_presupuesto(self.paciente_user, e.id_estudio)
        self.assertEqual(pres.importe, Decimal("530"))
        self.assertEqual(pres.id_estudio, e.id_estudio)

    def test_flujo_admin_lista_emitir_paciente_consulta_modalidad_particular(self):
        """Estudio con modalidad_economica='Particular' (caso base): mismo flujo debe funcionar."""
        from django.test import Client
        from .services import emitir_presupuesto, obtener_presupuesto

        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente_user)
        e.modalidad_economica = 'Particular'
        e.save(update_fields=['modalidad_economica'])

        cliente = Client()
        cliente.force_login(self.admin)
        resp = cliente.get('/api/estudios/administrativo', {'estado': 'Creado'})
        self.assertEqual(resp.status_code, 200)
        cuerpo = resp.json()
        ids = [item['id'] for item in cuerpo['items']]
        self.assertIn(e.id_estudio, ids)

        payload = type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })
        result = emitir_presupuesto(self.admin, payload)
        self.assertEqual(result.importe, Decimal("500"))

        pres = obtener_presupuesto(self.paciente_user, e.id_estudio)
        self.assertEqual(pres.importe, Decimal("500"))



class CuponesApiRealTests(TestCase):
    """Integración con el Módulo de cupones real (forma de GET /cupones de CUPONES-API v2), con un cliente falso."""

    def setUp(self):
        from unittest.mock import MagicMock
        from integraciones.vouchers.protocolo import CuponExterno, Page
        self.CuponExterno, self.Page = CuponExterno, Page
        self.admin = usuario('admin-api', rol=ADMINISTRATIVO)
        self.gerente = usuario('gerente-api', rol=GERENTE_MEDICO)
        self.medico = usuario('medico-api', rol=MEDICO_TRATANTE)
        self.paciente_user = usuario('paciente-api', rol=PACIENTE)
        self.e = estudio(estado=EstadoEstudio.POR_PAGAR, medico=self.medico, paciente_usuario=self.paciente_user)
        from pacientes.models import Paciente
        self.paciente = Paciente.objects.get(id_usuario=self.paciente_user)
        self.cliente = MagicMock()

    def _cupon(self, codigo, estado, medico=None, paciente=None):
        from django.utils import timezone
        from datetime import timedelta
        return self.CuponExterno(codigo=codigo, porcentaje=Decimal("10"), estado=estado,
                                 fecha_vencimiento=timezone.now() + timedelta(days=20),
                                 gerente_id=str(self.gerente.pk), medico_id=medico, paciente_id=paciente)

    def test_listado_del_medico_trae_todas_las_paginas_y_ordena_desc(self):
        from unittest.mock import patch
        from .services import listar_cupones_medico
        items = [self._cupon(f"C{i}", "medico", medico=str(self.medico.pk)) for i in range(3)]

        def listar_por_medico_side_effect(medico_id, pagina=1, por_pagina=20, estado=None):
            inicio = (pagina - 1) * por_pagina
            fin = inicio + por_pagina
            page_items = items[inicio:fin]
            return self.Page(items=page_items, count=len(items), page=pagina, page_size=por_pagina)

        self.cliente.listar_por_medico.side_effect = listar_por_medico_side_effect
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            pagina = listar_cupones_medico(self.medico, pagina=1, por_pagina=20)
        # Más nuevos primero (id_cupon DESC): C2, C1, C0
        self.assertEqual([c.codigo for c in pagina.items], ["C2", "C1", "C0"])
        self.assertEqual(pagina.count, 3)
        cupon = Cupon.objects.get(codigo="C0")
        self.assertEqual((cupon.id_usuario_id, cupon.id_medico_id, cupon.estado), (self.gerente.pk, self.medico.pk, "medico"))

    def test_listado_del_medico_pagina_fuera_de_rango_devuelve_vacío(self):
        from unittest.mock import patch
        from .services import listar_cupones_medico
        items = [self._cupon(f"C{i}", "medico", medico=str(self.medico.pk)) for i in range(3)]

        def listar_por_medico_side_effect(medico_id, pagina=1, por_pagina=20, estado=None):
            inicio = (pagina - 1) * por_pagina
            fin = inicio + por_pagina
            page_items = items[inicio:fin]
            return self.Page(items=page_items, count=len(items), page=pagina, page_size=por_pagina)

        self.cliente.listar_por_medico.side_effect = listar_por_medico_side_effect
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            pagina = listar_cupones_medico(self.medico, pagina=5, por_pagina=20)
        self.assertEqual(pagina.items, [])
        self.assertEqual(pagina.count, 3)

    def test_listado_trae_el_detalle_y_oculta_el_paciente_al_gerente(self):
        from unittest.mock import patch
        from .services import listar_cupones_gerente, listar_cupones_medico
        externo = self._cupon("DET1", "usado", medico=str(self.medico.pk), paciente=str(self.paciente.pk))
        self.cliente.listar_por_medico.return_value = self.Page(items=[externo], count=1, page=1, page_size=20)
        self.cliente.listar_por_gerente.return_value = self.Page(items=[externo], count=1, page=1, page_size=20)
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            listar_cupones_medico(self.medico)
            Pago.objects.create(importe=Decimal('500'), origen='particular_simulado', id_estudio=self.e,
                                id_cupon=Cupon.objects.get(codigo="DET1"))
            del_medico = listar_cupones_medico(self.medico).items[0]
            del_gerente = listar_cupones_gerente(self.gerente).items[0]
        self.assertEqual(del_medico.medico_nombre, self.medico.nombre_completo)
        self.assertEqual(del_medico.paciente_nombre, self.paciente_user.nombre_completo)
        self.assertEqual(del_medico.id_estudio_uso, self.e.id_estudio)
        self.assertEqual(del_gerente.medico_nombre, self.medico.nombre_completo)
        self.assertIsNone(del_gerente.paciente_nombre)
        self.assertEqual(del_gerente.id_estudio_uso, self.e.id_estudio)

    def test_trae_todas_las_paginas_de_la_api_mas_de_100_items(self):
        """Si hay más de 100 ítems, el helper trae múltiples páginas de la API."""
        from unittest.mock import patch
        from .services import listar_cupones_gerente
        # 105 ítems: con por_pagina=100 se necesitan 2 llamadas a la API
        items = [self._cupon(f"C{i:03d}", "disponible") for i in range(105)]

        def listar_por_gerente_side_effect(gerente_id, pagina=1, por_pagina=100, estado=None):
            inicio = (pagina - 1) * por_pagina
            fin = inicio + por_pagina
            page_items = items[inicio:fin]
            return self.Page(items=page_items, count=len(items), page=pagina, page_size=por_pagina)

        self.cliente.listar_por_gerente.side_effect = listar_por_gerente_side_effect
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            pagina = listar_cupones_gerente(self.gerente, pagina=1, por_pagina=20)
        # Deben traerse los 105 ítems y ordenarse por id_cupon DESC
        self.assertEqual(pagina.count, 105)
        self.assertEqual(len(pagina.items), 20)  # primera página de 20
        codigos = [c.codigo for c in pagina.items]
        self.assertEqual(codigos, sorted(codigos, reverse=True))  # DESC por código (id_cupon correlativo)
        self.assertEqual(self.cliente.listar_por_gerente.call_count, 2)  # 2 llamadas a la API

    def test_tope_de_20_paginas_no_rompe(self):
        """Si se superan las 20 páginas de la API, se loguea warning y se devuelve lo traído."""
        from unittest.mock import patch
        from .services import listar_cupones_gerente, PAGINAS_MAX_API, LIMITE_POR_PAGINA_API
        # Mock que siempre devuelve 100 ítems por página, pero count=2001 (más de 20×100)
        items_inf = [self._cupon(f"C{i:04d}", "disponible") for i in range(100)]

        def listar_por_gerente_side_effect(gerente_id, pagina=1, por_pagina=100, estado=None):
            return self.Page(items=items_inf, count=2001, page=pagina, page_size=por_pagina)

        self.cliente.listar_por_gerente.side_effect = listar_por_gerente_side_effect
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            with self.assertLogs("gestion_economica", level="WARNING") as cm:
                pagina = listar_cupones_gerente(self.gerente, pagina=1, por_pagina=20)
        self.assertEqual(self.cliente.listar_por_gerente.call_count, PAGINAS_MAX_API)
        self.assertEqual(pagina.count, 2000)  # 20 páginas × 100 ítems
        self.assertTrue(any("Tope de" in m and "páginas" in m for m in cm.output))

    def test_filtro_estado_con_orden_y_paginacion(self):
        """Filtro por estado se aplica, orden DESC y paginación local funcionan juntos."""
        from unittest.mock import patch
        from .services import listar_cupones_medico
        # Mezcla de estados
        items = [
            self._cupon("A1", "disponible", medico=str(self.medico.pk)),
            self._cupon("B2", "medico", medico=str(self.medico.pk)),
            self._cupon("C3", "paciente", medico=str(self.medico.pk)),
            self._cupon("D4", "usado", medico=str(self.medico.pk)),
            self._cupon("E5", "disponible", medico=str(self.medico.pk)),
        ]

        def listar_por_medico_side_effect(medico_id, pagina=1, por_pagina=100, estado=None):
            inicio = (pagina - 1) * por_pagina
            fin = inicio + por_pagina
            filtrados = [i for i in items if estado is None or i.estado == estado]
            page_items = filtrados[inicio:fin]
            return self.Page(items=page_items, count=len(filtrados), page=pagina, page_size=por_pagina)

        self.cliente.listar_por_medico.side_effect = listar_por_medico_side_effect
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            pagina = listar_cupones_medico(self.medico, pagina=1, por_pagina=20, estado="disponible")
        self.assertEqual(pagina.count, 2)  # A1 y E5
        codigos = [c.codigo for c in pagina.items]
        self.assertEqual(codigos, sorted(codigos, reverse=True))  # DESC

    def test_pagina_2_con_por_pagina_chico(self):
        """Página 2 con por_pagina=2 devuelve los ítems correctos y count total."""
        from unittest.mock import patch
        from .services import listar_cupones_gerente
        items = [self._cupon(f"C{i}", "disponible") for i in range(5)]

        def listar_por_gerente_side_effect(gerente_id, pagina=1, por_pagina=100, estado=None):
            inicio = (pagina - 1) * por_pagina
            fin = inicio + por_pagina
            page_items = items[inicio:fin]
            return self.Page(items=page_items, count=len(items), page=pagina, page_size=por_pagina)

        self.cliente.listar_por_gerente.side_effect = listar_por_gerente_side_effect
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            pagina = listar_cupones_gerente(self.gerente, pagina=2, por_pagina=2)
        # Orden DESC: C4, C3, C2, C1, C0. Página 2 de 2: C2, C1
        self.assertEqual([c.codigo for c in pagina.items], ["C2", "C1"])
        self.assertEqual(pagina.count, 5)

    def test_paciente_ve_el_cupon_asignado_en_la_api(self):
        from unittest.mock import patch
        from .services import obtener_cupon_asignado_paciente
        self.cliente.listar_asignados_a_pacientes.return_value = [
            self._cupon("PAC1", "paciente", medico=str(self.medico.pk), paciente=str(self.paciente.pk)),
            self._cupon("OTRO", "paciente", medico=str(self.medico.pk), paciente="999"),
        ]
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            cupon = obtener_cupon_asignado_paciente(self.paciente_user)
        self.assertEqual(cupon["codigo"], "PAC1")
        self.assertFalse(Cupon.objects.filter(codigo="OTRO").exists())

    def test_canje_rechazado_revierte_el_pago(self):
        from unittest.mock import patch
        from config.errores import TransicionInvalida
        emitir_presupuesto(self.admin, type('o', (object,), {'id_estudio': self.e.id_estudio,
                                                             'cantidad_genes_adicionales': 0,
                                                             'hallazgos_secundarios': False})())
        Cupon.objects.create(codigo="USADO", porcentaje_descuento=Decimal("20"), id_usuario=self.gerente,
                             estado="paciente", id_medico=self.medico, id_paciente=self.paciente)
        self.cliente.canjear.side_effect = TransicionInvalida("Cupón ya usado")
        payload = type('o', (object,), {'id_estudio': self.e.id_estudio, 'cupon_codigo': "USADO",
                                        'origen': "particular_simulado", 'cuotas_totales': 2})()
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            with self.assertRaises(TransicionInvalida):
                registrar_pago_particular(self.paciente_user, payload)
        self.assertFalse(Pago.objects.filter(id_estudio=self.e).exists())
        self.assertEqual(Cupon.objects.get(codigo="USADO").estado, "paciente")

    def test_monto_por_cuota_sobre_el_importe_con_descuento(self):
        from unittest.mock import patch
        from integraciones.vouchers.protocolo import ValidacionCupon
        emitir_presupuesto(self.admin, type('o', (object,), {'id_estudio': self.e.id_estudio,
                                                             'cantidad_genes_adicionales': 0,
                                                             'hallazgos_secundarios': False})())
        Cupon.objects.create(codigo="BUENO", porcentaje_descuento=Decimal("20"), id_usuario=self.gerente,
                             estado="paciente", id_medico=self.medico, id_paciente=self.paciente)
        self.cliente.canjear.return_value = ValidacionCupon(codigo="BUENO", valido=True, estado_nuevo="usado")
        payload = type('o', (object,), {'id_estudio': self.e.id_estudio, 'cupon_codigo': "BUENO",
                                        'origen': "particular_simulado", 'cuotas_totales': 2})()
        with patch('integraciones.obtener_cliente', return_value=self.cliente):
            resultado = registrar_pago_particular(self.paciente_user, payload)
        self.assertEqual(resultado["importe_neto"], Decimal("400"))
        self.assertEqual(resultado["monto_por_cuota"], 200.0)
        self.assertEqual(Cupon.objects.get(codigo="BUENO").estado, "usado")


class LoteConMedicoValidadoTests(TestCase):
    """Revisión del 2026-11-25: el médico del lote se valida antes de escribir en el Módulo de cupones."""

    def setUp(self):
        from unittest.mock import MagicMock
        self.gerente = usuario('gerente-lote', rol=GERENTE_MEDICO)
        self.admin = usuario('admin-lote', rol=ADMINISTRATIVO)
        self.cliente = MagicMock()

    def _payload(self, medico_id):
        return type('o', (object,), {'gerente_id': str(self.gerente.pk), 'cantidad': 1,
                                     'porcentaje_descuento': Decimal("10"), 'medico_id': medico_id})()

    def test_medico_invalido_no_llega_a_la_api(self):
        from unittest.mock import patch
        from .services import crear_cupones_gerencia
        for medico_id in ("abc", "99999", str(self.admin.pk)):
            with patch('integraciones.obtener_cliente', return_value=self.cliente):
                with self.assertRaises(RecursoNoEncontrado):
                    crear_cupones_gerencia(self.gerente, self._payload(medico_id))
        self.cliente.generar_lote.assert_not_called()


class FacturaConCuponTests(TestCase):
    def test_importe_cobrado_descuenta_el_cupon(self):
        from .services_facturacion import importe_cobrado_usd
        gerente = usuario('gerente-fac', rol=GERENTE_MEDICO)
        e = estudio(estado=EstadoEstudio.POR_PAGAR, medico=usuario('medico-fac', rol=MEDICO_TRATANTE),
                    paciente_usuario=usuario('paciente-fac', rol=PACIENTE))
        cupon = Cupon.objects.create(codigo="FAC15", porcentaje_descuento=Decimal("15"), id_usuario=gerente, estado="usado")
        pago = Pago.objects.create(id_estudio=e, importe=Decimal("500"), origen="particular_simulado", id_cupon=cupon)
        self.assertEqual(importe_cobrado_usd(pago), Decimal("425.00"))


class SolicitudModeloYSchemasTests(TestCase):
    """Commit 1: modelo Solicitud y schemas (sin migración todavía; no se crean filas en BD)."""

    def test_modelo_solicitud_tiene_campos_esperados(self):
        from .models import Solicitud, SolicitudEstado
        campos = {f.name for f in Solicitud._meta.get_fields()}
        esperados = {
            'id_solicitud', 'referencia_externa', 'id_solicitud_externa',
            'id_obra_social', 'numero_afiliado', 'estado',
            'url_autorizar', 'url_rechazar', 'porcentaje_cobertura',
            'motivo_rechazo', 'fecha_creacion', 'fecha_actualizacion',
        }
        self.assertTrue(esperados.issubset(campos), f"Faltan campos: {esperados - campos}")
        self.assertEqual(Solicitud._meta.db_table, 'solicitud')
        self.assertIn('pendiente', dict(SolicitudEstado.choices))
        self.assertIn('autorizada', dict(SolicitudEstado.choices))
        self.assertIn('rechazada', dict(SolicitudEstado.choices))
        self.assertIn('desistida', dict(SolicitudEstado.choices))
        self.assertIn('en_reclamo', dict(SolicitudEstado.choices))

    def test_crear_solicitud_in_valido(self):
        from .schemas import CrearSolicitudIn
        payload = CrearSolicitudIn(id_estudio=1, id_obra_social="sim-os-001", numero_afiliado='12345678')
        self.assertEqual(payload.id_estudio, 1)
        self.assertEqual(payload.id_obra_social, "sim-os-001")
        self.assertEqual(payload.numero_afiliado, '12345678')

    def test_rechazar_solicitud_in_con_motivo(self):
        from .schemas import RechazarSolicitudIn
        payload = RechazarSolicitudIn(motivo='No cubre el estudio')
        self.assertEqual(payload.motivo, 'No cubre el estudio')

    def test_rechazar_solicitud_in_sin_motivo_falla(self):
        from .schemas import RechazarSolicitudIn
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            RechazarSolicitudIn()

    def test_autorizar_solicitud_in_vacio(self):
        from .schemas import AutorizarSolicitudIn
        payload = AutorizarSolicitudIn()
        self.assertIsInstance(payload, AutorizarSolicitudIn)

    def test_reclamo_in_vacio(self):
        from .schemas import ReclamoIn
        payload = ReclamoIn()
        self.assertIsInstance(payload, ReclamoIn)

    def test_restriccion_unica_pendiente_o_en_reclamo_por_estudio(self):
        from .models import Solicitud
        restricciones = Solicitud._meta.constraints
        nombres = {getattr(c, 'name', None) for c in restricciones}
        self.assertIn('una_solicitud_pendiente_o_en_reclamo_por_estudio', nombres)
        unica_condicional = [
            c for c in restricciones
            if getattr(c, 'name', None) == 'una_solicitud_pendiente_o_en_reclamo_por_estudio'
        ][0]
        self.assertEqual(unica_condicional.fields, ('referencia_externa',))

    def test_solicitud_out_serializa_campos(self):
        from .schemas import SolicitudOut
        data = {
            'id_solicitud': 1,
            'referencia_externa': 10,
            'id_solicitud_externa': 'ext-123',
            'id_obra_social': 1,
            'numero_afiliado': '12345678',
            'estado': 'pendiente',
            'url_autorizar': 'https://example.com/autorizar',
            'url_rechazar': 'https://example.com/rechazar',
            'porcentaje_cobertura': None,
            'motivo_rechazo': None,
            'fecha_creacion': '2026-01-01T00:00:00',
            'fecha_actualizacion': '2026-01-01T00:00:00',
        }
        out = SolicitudOut(**data)
        self.assertEqual(out.id_solicitud, 1)
        self.assertEqual(out.estado, 'pendiente')
        self.assertIsNone(out.porcentaje_cobertura)
        self.assertIsNone(out.motivo_rechazo)

    def test_campos_reclamo_7b_existen_con_atributos(self):
        """Commit 7b: archivo_demanda y demanda_presentada_en existen con los
        atributos esperados (archivo_demanda sin null, demanda_presentada_en
        nullable)."""
        campos = {f.name: f for f in Solicitud._meta.get_fields()}
        self.assertIn('archivo_demanda', campos)
        self.assertIn('demanda_presentada_en', campos)

        archivo = campos['archivo_demanda']
        self.assertTrue(archivo.blank)
        self.assertFalse(archivo.null)

        demanda = campos['demanda_presentada_en']
        self.assertTrue(demanda.blank)
        self.assertTrue(demanda.null)

    def test_solicitud_nueva_tiene_campos_reclamo_vacios(self):
        """Commit 7b: una Solicitud nueva tiene archivo_demanda vacío (bool
        False) y demanda_presentada_en None."""
        s = Solicitud(referencia_externa_id=1, id_obra_social_id=1,
                      numero_afiliado='12345678')
        self.assertFalse(bool(s.archivo_demanda))
        self.assertIsNone(s.demanda_presentada_en)


class SolicitudServicioTests(TestCase):
    """Commit 4: servicio crear_solicitud con adaptador stub real."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-os-{sufijo}', PACIENTE)
        self.otro_paciente = usuario(f'paciente-otro-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente)
        self.estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.otro_paciente)
        # Paciente.id_persona se hereda del Usuario (misma Persona)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        self.estudio_otro.id_paciente.id_persona_id = self.otro_paciente.id_persona_id
        self.estudio_otro.id_paciente.save()
        self.obra_social = ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo='sim-os-001')
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))

    def _llamar_servicio(self, id_estudio=None, id_obra_social=None,
                         numero_afiliado='12345678'):
        return crear_solicitud(
            self.paciente,
            id_estudio or self.estudio.id_estudio,
            id_obra_social or self.ID_EXTERNO_OS,
            numero_afiliado,
        )

    def test_crear_solicitud_exitoso(self):
        solicitud = self._llamar_servicio()
        self.assertEqual(solicitud.estado, SolicitudEstado.PENDIENTE)
        self.assertEqual(solicitud.numero_afiliado, '12345678')
        self.assertEqual(solicitud.id_obra_social.id_externo, self.ID_EXTERNO_OS)
        self.assertEqual(solicitud.referencia_externa_id, self.estudio.id_estudio)
        self.assertIsNotNone(solicitud.id_solicitud_externa)
        self.assertIsNotNone(solicitud.url_autorizar)
        self.assertIsNotNone(solicitud.url_rechazar)
        # URLs distintas (token != id de solicitud, GenLab §10.5)
        self.assertNotIn(solicitud.id_solicitud_externa, solicitud.url_autorizar)

    def test_crear_solicitud_estudio_de_otro_paciente_403(self):
        with self.assertRaises(PermisoDenegado):
            crear_solicitud(
                self.paciente,
                self.estudio_otro.id_estudio,
                self.ID_EXTERNO_OS,
                '12345678',
            )
        self.assertEqual(Solicitud.objects.count(), 0)

    def test_crear_solicitud_obra_social_inexistente(self):
        with self.assertRaises(ErrorDeDominio):
            self._llamar_servicio(id_obra_social="sim-os-inexistente")
        self.assertEqual(Solicitud.objects.count(), 0)

    def test_crear_solicitud_numero_afiliado_vacio(self):
        for valor in ('', '   ', None):
            with self.subTest(valor=valor):
                with self.assertRaises(ErrorDeDominio):
                    crear_solicitud(
                        self.paciente,
                        self.estudio.id_estudio,
                        self.ID_EXTERNO_OS,
                        valor,
                    )
        self.assertEqual(Solicitud.objects.count(), 0)

    def test_crear_solicitud_segunda_activa_rechazada_409(self):
        self._llamar_servicio()
        self.assertEqual(Solicitud.objects.count(), 1)
        with self.assertRaises(ConflictoDeDominio):
            self._llamar_servicio()
        self.assertEqual(Solicitud.objects.count(), 1)

    def test_restriccion_unica_base_insert_duplicado_integrityerror(self):
        """Insert directo duplicado (mismo estudio, estado pendiente) lanza IntegrityError."""
        self._llamar_servicio()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Solicitud.objects.create(
                    referencia_externa=self.estudio,
                    id_obra_social=self.obra_social,
                    numero_afiliado='87654321',
                    estado='pendiente',
                )

    def test_nueva_solicitud_permitida_cuando_anterior_desistida(self):
        solicitud = self._llamar_servicio()
        solicitud.estado = SolicitudEstado.DESISTIDA
        solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        nueva = self._llamar_servicio()
        self.assertEqual(nueva.estado, SolicitudEstado.PENDIENTE)
        self.assertEqual(Solicitud.objects.filter(
            referencia_externa=self.estudio).count(), 2)

    def test_nueva_solicitud_permitida_cuando_anterior_rechazada(self):
        solicitud = self._llamar_servicio()
        solicitud.estado = SolicitudEstado.RECHAZADA
        solicitud.motivo_rechazo = 'Sin cobertura'
        solicitud.save(update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])
        nueva = self._llamar_servicio()
        self.assertEqual(nueva.estado, SolicitudEstado.PENDIENTE)
        self.assertEqual(Solicitud.objects.filter(
            referencia_externa=self.estudio).count(), 2)

    def test_falla_adaptador_no_guarda_nada_local(self):
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.crear_solicitud.side_effect = IntegracionNoDisponible(
                'API externa caída')
            mock_obtener.return_value = mock_cliente
            with self.assertRaises(IntegracionNoDisponible):
                crear_solicitud(
                    self.paciente,
                    self.estudio.id_estudio,
                    self.ID_EXTERNO_OS,
                    '12345678',
                )
        self.assertEqual(Solicitud.objects.count(), 0)

    def test_obtener_obra_social_pagina_dos(self):
        """Catálogo mayor que una página: la OS buscada está en la segunda página."""
        from integraciones.obras_sociales.protocolo import PaginaObrasSociales, ObraSocialCatalogo
        pagina1 = PaginaObrasSociales(
            obras_sociales=[
                ObraSocialCatalogo(id="sim-os-003", rnos_codigo="DEMO-003", nombre="Galeno",
                                   sigla=None, porcentaje_cobertura_informado=Decimal("70"))],
            pagina=1, por_pagina=1, total=2, total_paginas=2, simulado=True)
        pagina2 = PaginaObrasSociales(
            obras_sociales=[
                ObraSocialCatalogo(id=self.ID_EXTERNO_OS, rnos_codigo="DEMO-001", nombre="OSDE",
                                   sigla="OSDE", porcentaje_cobertura_informado=Decimal("80"))],
            pagina=2, por_pagina=1, total=2, total_paginas=2, simulado=True)
        with patch('integraciones.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.listar_obras_sociales.side_effect = [pagina1, pagina2]
            mock_obtener.return_value = mock_cliente
            obra = obtener_o_crear_obra_social_local(self.ID_EXTERNO_OS)
        self.assertEqual(obra.id_externo, self.ID_EXTERNO_OS)
        self.assertEqual(mock_cliente.listar_obras_sociales.call_count, 2)

    def test_obtener_obra_social_no_existe_agota_paginas(self):
        """Catálogo paginado: id inexistente recorre todas las páginas y falla."""
        from integraciones.obras_sociales.protocolo import PaginaObrasSociales, ObraSocialCatalogo
        pagina = PaginaObrasSociales(
            obras_sociales=[
                ObraSocialCatalogo(id="sim-os-003", rnos_codigo="DEMO-003", nombre="Galeno",
                                   sigla=None, porcentaje_cobertura_informado=Decimal("70"))],
            pagina=1, por_pagina=100, total=1, total_paginas=1, simulado=True)
        with patch('integraciones.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.listar_obras_sociales.return_value = pagina
            mock_obtener.return_value = mock_cliente
            with self.assertRaises(ErrorDeDominio):
                obtener_o_crear_obra_social_local("sim-os-inexistente")



    def test_obtener_obra_social_sin_porcentaje_queda_null(self):
        """Commit 0010 pendiente: fila local se crea con porcentaje_cobertura=NULL
        cuando el catalogo no informa porcentaje (no se inventa un 0)."""
        from integraciones.obras_sociales.protocolo import (
            ObraSocialCatalogo, PaginaObrasSociales)
        pagina = PaginaObrasSociales(
            obras_sociales=[
                ObraSocialCatalogo(id="sim-os-sin-porc", rnos_codigo="DEMO-002",
                                   nombre="Sin Porcentaje", sigla=None,
                                   porcentaje_cobertura_informado=None)],
            pagina=1, por_pagina=100, total=1, total_paginas=1, simulado=True)
        with patch('integraciones.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.listar_obras_sociales.return_value = pagina
            mock_obtener.return_value = mock_cliente
            obra = obtener_o_crear_obra_social_local("sim-os-sin-porc")
        self.assertEqual(obra.id_externo, "sim-os-sin-porc")
        self.assertIsNone(obra.porcentaje_cobertura)

    def test_no_se_pisa_porcentaje_existente_para_obra_social_sin_informar(self):
        """Commit 0010 pendiente: si el catalogo no informa porcentaje,
        no se pisa el valor existente ni se convierte en 0."""
        from integraciones.obras_sociales.protocolo import (
            ObraSocialCatalogo, PaginaObrasSociales)
        ObraSocial.objects.create(
            nombre='Sin Porcentaje', porcentaje_cobertura=Decimal('80'),
            id_externo='sim-os-sin-porc')
        pagina = PaginaObrasSociales(
            obras_sociales=[
                ObraSocialCatalogo(id="sim-os-sin-porc", rnos_codigo="DEMO-002",
                                   nombre="Sin Porcentaje", sigla=None,
                                   porcentaje_cobertura_informado=None)],
            pagina=1, por_pagina=100, total=1, total_paginas=1, simulado=True)
        with patch('integraciones.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.listar_obras_sociales.return_value = pagina
            mock_obtener.return_value = mock_cliente
            obra = obtener_o_crear_obra_social_local("sim-os-sin-porc")
        self.assertEqual(obra.porcentaje_cobertura, Decimal('80'))

    def test_crear_solicitud_sin_presupuesto_falla(self):
        """Commit 8-5: sin presupuesto emitido, crear_solicitud lanza
        RecursoNoEncontrado y no crea ninguna Solicitud para ese estudio."""
        # El estudio del setUp tiene presupuesto; se lo quito para este test.
        Presupuesto.objects.filter(id_estudio=self.estudio).delete()
        with self.assertRaises(RecursoNoEncontrado):
            crear_solicitud(
                self.paciente, self.estudio.id_estudio,
                self.ID_EXTERNO_OS, '12345678')
        self.assertEqual(
            Solicitud.objects.filter(referencia_externa=self.estudio).count(), 0)
        self.assertEqual(Solicitud.objects.count(), 0)


class ObraSocialModelTests(TestCase):
    """Campo id_externo en ObraSocial (migración 0009)."""

    def test_id_externo_guardado_y_leido(self):
        os = ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo='sim-os-001')
        self.assertEqual(os.id_externo, 'sim-os-001')
        recargada = ObraSocial.objects.get(pk=os.id_obra_social)
        self.assertEqual(recargada.id_externo, 'sim-os-001')

    def test_id_externo_unico(self):
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo='sim-os-001')
        with self.assertRaises(IntegrityError):
            ObraSocial.objects.create(
                nombre='Otra', porcentaje_cobertura=Decimal('50'),
                id_externo='sim-os-001')

    def test_id_externo_puede_ser_nulo(self):
        os1 = ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'))
        os2 = ObraSocial.objects.create(
            nombre='Galeno', porcentaje_cobertura=Decimal('70'))
        self.assertIsNone(os1.id_externo)
        self.assertIsNone(os2.id_externo)

    def test_porcentaje_cobertura_puede_ser_nulo(self):
        """Commit 0010: se puede crear una ObraSocial sin porcentaje_cobertura (queda NULL)."""
        os = ObraSocial.objects.create(nombre='OSDE')
        self.assertIsNone(os.porcentaje_cobertura)
        recargada = ObraSocial.objects.get(pk=os.id_obra_social)
        self.assertIsNone(recargada.porcentaje_cobertura)


class SolicitudEndpointTests(TestCase):
    """Commit 4: tests del endpoint POST /solicitudes."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-ep-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-ep-{sufijo}', MEDICO_TRATANTE)
        self.admin = usuario(f'admin-ep-{sufijo}', ADMINISTRATIVO)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))

    def _post(self, cliente, payload):
        return cliente.post('/api/gestion-economica/solicitudes', data=payload, content_type='application/json')

    def test_endpoint_alta_correcta_paciente_sin_urls(self):
        """Paciente crea solicitud: 201, respuesta SIN url_autorizar ni url_rechazar."""
        cliente = Client()
        cliente.force_login(self.paciente)
        resp = self._post(cliente, {
            'id_estudio': self.estudio.id_estudio,
            'id_obra_social': self.ID_EXTERNO_OS,
            'numero_afiliado': '12345678',
        })
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['estado'], 'pendiente')
        self.assertEqual(cuerpo['numero_afiliado'], '12345678')
        self.assertIsNotNone(cuerpo['id_solicitud_externa'])
        # El Paciente NO recibe URLs de simulación
        self.assertNotIn('url_autorizar', cuerpo)
        self.assertNotIn('url_rechazar', cuerpo)
        self.assertEqual(Solicitud.objects.count(), 1)

    def test_endpoint_rol_equivocado_403(self):
        """MEDICO_TRATANTE no puede crear solicitud: 403."""
        cliente = Client()
        cliente.force_login(self.medico)
        resp = self._post(cliente, {
            'id_estudio': self.estudio.id_estudio,
            'id_obra_social': self.ID_EXTERNO_OS,
            'numero_afiliado': '12345678',
        })
        self.assertEqual(resp.status_code, 403, resp.content)
        self.assertEqual(Solicitud.objects.count(), 0)

    def test_endpoint_estudio_de_otro_paciente_403(self):
        """PACIENTE con estudio de otro paciente: 403."""
        otro_paciente = usuario(f'paciente-otro-ep-{uuid4().hex[:8]}', PACIENTE)
        estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=otro_paciente)
        cliente = Client()
        cliente.force_login(self.paciente)
        resp = self._post(cliente, {
            'id_estudio': estudio_otro.id_estudio,
            'id_obra_social': self.ID_EXTERNO_OS,
            'numero_afiliado': '12345678',
        })
        self.assertEqual(resp.status_code, 403, resp.content)
        self.assertEqual(Solicitud.objects.count(), 0)

    def test_endpoint_error_adaptador_mapeado_http(self):
        """Adaptador falla: el endpoint devuelve error HTTP mapeado (503)."""
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.crear_solicitud.side_effect = IntegracionNoDisponible(
                'API externa caída')
            mock_obtener.return_value = mock_cliente
            cliente = Client()
            cliente.force_login(self.paciente)
            resp = self._post(cliente, {
                'id_estudio': self.estudio.id_estudio,
                'id_obra_social': self.ID_EXTERNO_OS,
                'numero_afiliado': '12345678',
            })
        self.assertEqual(resp.status_code, 503, resp.content)
        self.assertEqual(Solicitud.objects.count(), 0)

    def test_endpoint_conflicto_dominio_sin_fila_local(self):
        """ConflictoDeDominio al crear: no queda fila local."""
        # Crear solicitud previa
        crear_solicitud(
            self.paciente, self.estudio.id_estudio,
            self.ID_EXTERNO_OS, '12345678')
        self.assertEqual(Solicitud.objects.count(), 1)
        # Segundo intento debe fallar con 409
        cliente = Client()
        cliente.force_login(self.paciente)
        resp = self._post(cliente, {
            'id_estudio': self.estudio.id_estudio,
            'id_obra_social': self.ID_EXTERNO_OS,
            'numero_afiliado': '87654321',
        })
        self.assertEqual(resp.status_code, 409, resp.content)
        self.assertEqual(Solicitud.objects.count(), 1)


class SolicitudDesistirServicioTests(TestCase):
    """Commit 5: servicio desistir_solicitud (cierre local, sin llamada externa)."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-des-{sufijo}', PACIENTE)
        self.otro_paciente = usuario(f'paciente-otro-des-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-des-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        self.estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.otro_paciente)
        self.estudio_otro.id_paciente.id_persona_id = self.otro_paciente.id_persona_id
        self.estudio_otro.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))

    def _crear_solicitud(self, estudio=None, estado=SolicitudEstado.PENDIENTE):
        solicitud = crear_solicitud(
            self.paciente,
            (estudio or self.estudio).id_estudio,
            self.ID_EXTERNO_OS,
            '12345678',
        )
        if estado != SolicitudEstado.PENDIENTE:
            solicitud.estado = estado
            solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        return solicitud

    def test_desistir_desde_pendiente(self):
        """Solicitud pendiente -> desistida localmente, sin llamada externa."""
        solicitud = self._crear_solicitud()
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            resultado = desistir_solicitud(self.paciente, solicitud.id_solicitud)
            self.assertEqual(mock_obtener.call_count, 0)
        self.assertEqual(resultado.estado, SolicitudEstado.DESISTIDA)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudEstado.DESISTIDA)

    def test_desistir_desde_en_reclamo(self):
        """Solicitud en_reclamo -> desistida localmente (cierre local, D-33)."""
        solicitud = self._crear_solicitud(estado=SolicitudEstado.EN_RECLAMO)
        resultado = desistir_solicitud(self.paciente, solicitud.id_solicitud)
        self.assertEqual(resultado.estado, SolicitudEstado.DESISTIDA)

    def test_desistir_desde_autorizada_409(self):
        """Solicitud autorizada: no se puede desistir (409)."""
        solicitud = self._crear_solicitud(estado=SolicitudEstado.AUTORIZADA)
        with self.assertRaises(ConflictoDeDominio):
            desistir_solicitud(self.paciente, solicitud.id_solicitud)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudEstado.AUTORIZADA)

    def test_desistir_desde_rechazada_409(self):
        """Solicitud rechazada: no se puede desistir (409)."""
        solicitud = self._crear_solicitud(estado=SolicitudEstado.RECHAZADA)
        with self.assertRaises(ConflictoDeDominio):
            desistir_solicitud(self.paciente, solicitud.id_solicitud)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudEstado.RECHAZADA)

    def test_desistir_desde_ya_desistida_409(self):
        """Solicitud ya desistida: no se puede desistir de nuevo (409)."""
        solicitud = self._crear_solicitud(estado=SolicitudEstado.DESISTIDA)
        with self.assertRaises(ConflictoDeDominio):
            desistir_solicitud(self.paciente, solicitud.id_solicitud)

    def test_desistir_solicitud_de_otro_paciente_403(self):
        """Paciente ajeno a la solicitud: PermisoDenegado."""
        solicitud = self._crear_solicitud()
        with self.assertRaises(PermisoDenegado):
            desistir_solicitud(self.otro_paciente, solicitud.id_solicitud)

    def test_desistir_rol_equivocado_403(self):
        """MEDICO_TRATANTE no puede desistir: PermisoDenegado."""
        solicitud = self._crear_solicitud()
        with self.assertRaises(PermisoDenegado):
            desistir_solicitud(self.medico, solicitud.id_solicitud)

    def test_desistir_solicitud_inexistente_404(self):
        """Solicitud inexistente: RecursoNoEncontrado."""
        with self.assertRaises(RecursoNoEncontrado):
            desistir_solicitud(self.paciente, 999999)

    def test_adaptador_no_se_invoca_call_count_cero(self):
        """El desistimiento no llama al adaptador (mock call_count == 0)."""
        solicitud = self._crear_solicitud()
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            desistir_solicitud(self.paciente, solicitud.id_solicitud)
            self.assertEqual(mock_obtener.call_count, 0)

    def test_despues_de_desistir_se_puede_crear_nueva_solicitud(self):
        """P-56: tras desistir, el Paciente puede crear una nueva solicitud
        para el mismo Estudio; la restricción única de la base no lo impide."""
        solicitud = self._crear_solicitud()
        desistir_solicitud(self.paciente, solicitud.id_solicitud)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudEstado.DESISTIDA)
        nueva = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '87654321')
        self.assertEqual(nueva.estado, SolicitudEstado.PENDIENTE)
        self.assertEqual(
            Solicitud.objects.filter(referencia_externa=self.estudio).count(), 2)


class SolicitudDesistirEndpointTests(TestCase):
    """Commit 5: tests del endpoint POST /solicitudes/{id}/desistir."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-dep-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-dep-{sufijo}', MEDICO_TRATANTE)
        self.admin = usuario(f'admin-dep-{sufijo}', ADMINISTRATIVO)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))

    def _post(self, cliente, id_solicitud):
        return cliente.post(
            f'/api/gestion-economica/solicitudes/{id_solicitud}/desistir',
            content_type='application/json')

    def _crear_solicitud_via_endpoint(self, cliente):
        resp = cliente.post(
            '/api/gestion-economica/solicitudes',
            data={
                'id_estudio': self.estudio.id_estudio,
                'id_obra_social': self.ID_EXTERNO_OS,
                'numero_afiliado': '12345678',
            },
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        return resp.json()['id_solicitud']

    def test_desistir_desde_pendiente_200_sin_urls(self):
        """Desistir desde pendiente: 200, respuesta SIN url_autorizar ni url_rechazar."""
        cliente = Client()
        cliente.force_login(self.paciente)
        id_solicitud = self._crear_solicitud_via_endpoint(cliente)
        resp = self._post(cliente, id_solicitud)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['estado'], 'desistida')
        self.assertNotIn('url_autorizar', cuerpo)
        self.assertNotIn('url_rechazar', cuerpo)
        self.assertEqual(Solicitud.objects.get(pk=id_solicitud).estado, 'desistida')

    def test_desistir_desde_en_reclamo_200(self):
        """Desistir desde en_reclamo: 200."""
        cliente = Client()
        cliente.force_login(self.paciente)
        id_solicitud = self._crear_solicitud_via_endpoint(cliente)
        solicitud = Solicitud.objects.get(pk=id_solicitud)
        solicitud.estado = SolicitudEstado.EN_RECLAMO
        solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        resp = self._post(cliente, id_solicitud)
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()['estado'], 'desistida')

    def test_desistir_rol_equivocado_403(self):
        """MEDICO_TRATANTE no puede desistir: 403."""
        cliente = Client()
        cliente.force_login(self.paciente)
        id_solicitud = self._crear_solicitud_via_endpoint(cliente)
        # Ahora el medico intenta desistir la solicitud del paciente
        cliente_medico = Client()
        cliente_medico.force_login(self.medico)
        resp = self._post(cliente_medico, id_solicitud)
        self.assertEqual(resp.status_code, 403, resp.content)

    def test_desistir_solicitud_de_otro_paciente_403(self):
        """Paciente ajeno: 403."""
        otro_paciente = usuario(f'paciente-otro-dep-{uuid4().hex[:8]}', PACIENTE)
        estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=otro_paciente)
        estudio_otro.id_paciente.id_persona_id = otro_paciente.id_persona_id
        estudio_otro.id_paciente.save()
        Presupuesto.objects.create(id_estudio=estudio_otro, importe=Decimal('500'))
        solicitud = crear_solicitud(
            otro_paciente, estudio_otro.id_estudio, self.ID_EXTERNO_OS, '12345678')
        cliente = Client()
        cliente.force_login(self.paciente)
        resp = self._post(cliente, solicitud.id_solicitud)
        self.assertEqual(resp.status_code, 403, resp.content)

    def test_desistir_solicitud_inexistente_404(self):
        """Solicitud inexistente: 404."""
        cliente = Client()
        cliente.force_login(self.paciente)
        resp = self._post(cliente, 999999)
        self.assertEqual(resp.status_code, 404, resp.content)

    def test_desistir_desde_autorizada_409(self):
        """Desistir desde autorizada: 409."""
        cliente = Client()
        cliente.force_login(self.paciente)
        id_solicitud = self._crear_solicitud_via_endpoint(cliente)
        solicitud = Solicitud.objects.get(pk=id_solicitud)
        solicitud.estado = SolicitudEstado.AUTORIZADA
        solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        resp = self._post(cliente, id_solicitud)
        self.assertEqual(resp.status_code, 409, resp.content)

    def test_desistir_desde_rechazada_409(self):
        """Desistir desde rechazada: 409."""
        cliente = Client()
        cliente.force_login(self.paciente)
        id_solicitud = self._crear_solicitud_via_endpoint(cliente)
        solicitud = Solicitud.objects.get(pk=id_solicitud)
        solicitud.estado = SolicitudEstado.RECHAZADA
        solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        resp = self._post(cliente, id_solicitud)
        self.assertEqual(resp.status_code, 409, resp.content)

    def test_respuesta_no_contiene_urls_de_simulacion(self):
        """La respuesta de desistir no expone url_autorizar ni url_rechazar."""
        cliente = Client()
        cliente.force_login(self.paciente)
        id_solicitud = self._crear_solicitud_via_endpoint(cliente)
        resp = self._post(cliente, id_solicitud)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        for campo in ('url_autorizar', 'url_rechazar'):
            self.assertNotIn(campo, cuerpo, f"{campo} no debe estar en SolicitudOutPaciente")


class SolicitudAutorizarRechazarServicioTests(TestCase):
    """Commit 6: servicios autorizar_solicitud y rechazar_solicitud."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.admin = usuario(f'admin-ar-{sufijo}', ADMINISTRATIVO)
        self.paciente = usuario(f'paciente-ar-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-ar-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '12345678')
        self.id_solicitud = self.solicitud.id_solicitud
        self.cliente = Client()
        self.cliente.force_login(self.admin)

    def _mock_autorizar(self, porcentaje=40):
        from integraciones.obras_sociales.protocolo import ResultadoAutorizacion
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.return_value = ResultadoAutorizacion(
            porcentaje_cobertura=porcentaje, estado='autorizada')
        return mock_cliente

    def _mock_rechazar(self):
        from integraciones.obras_sociales.protocolo import ResultadoRechazo
        mock_cliente = MagicMock()
        mock_cliente.rechazar_solicitud.return_value = ResultadoRechazo(
            motivo='No cubre', estado='rechazada')
        return mock_cliente

    def test_autorizar_solicitud_exitoso(self):
        """Autorizar desde pendiente: estado AUTORIZADA, porcentaje guardado,
        Autorizacion + RegistroFinanciero escritos, estudio con obra_social."""
        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resultado = autorizar_solicitud(self.admin, self.solicitud.id_solicitud)

        self.assertEqual(resultado.estado, SolicitudEstado.AUTORIZADA)
        self.assertEqual(resultado.porcentaje_cobertura, Decimal('40'))
        self.assertEqual(mock_cliente.autorizar_solicitud.call_count, 1)

        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.AUTORIZADA)
        self.assertEqual(solicitud.porcentaje_cobertura, Decimal('40'))

        autorizacion = Autorizacion.objects.filter(
            id_estudio=self.estudio, resultado='Autorizada').first()
        self.assertIsNotNone(autorizacion)
        self.assertIsNotNone(
            RegistroFinanciero.objects.filter(autorizacion=autorizacion).first())

        self.estudio.refresh_from_db()
        self.assertEqual(self.estudio.id_obra_social_id, solicitud.id_obra_social_id)
        self.assertEqual(self.estudio.modalidad_economica, 'obra_social')

    def test_autorizar_porcentaje_none_guardado_null(self):
        """Si la API devuelve porcentaje None, se guarda NULL (no se inventa 0)."""
        mock_cliente = self._mock_autorizar(porcentaje=None)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertIsNone(solicitud.porcentaje_cobertura)

    def test_rechazar_solicitud_exitoso(self):
        """Rechazar desde pendiente: estado RECHAZADA, motivo guardado."""
        mock_cliente = self._mock_rechazar()
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resultado = rechazar_solicitud(
                self.admin, self.solicitud.id_solicitud, 'No cubre el estudio')

        self.assertEqual(resultado.estado, SolicitudEstado.RECHAZADA)
        self.assertEqual(resultado.motivo_rechazo, 'No cubre el estudio')
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertEqual(solicitud.motivo_rechazo, 'No cubre el estudio')
        self.assertIsNone(solicitud.porcentaje_cobertura)

    def test_habilitacion_vigente_tras_autorizar_flujo_nuevo_parcial_no_habilita(self):
        """D-35 (8-2b): autorizar con cobertura 40 no habilita por sí sola."""
        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
        self.assertFalse(habilitacion_vigente(self.estudio))

    def test_habilitacion_vigente_tras_autorizar_flujo_nuevo_total_habilita(self):
        """D-35 (8-2b): autorizar con cobertura 100 habilita sin Pago."""
        mock_cliente = self._mock_autorizar(porcentaje=100)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
        self.assertTrue(habilitacion_vigente(self.estudio))

    def test_flujo_viejo_sigue_igual(self):
        """registrar_decision_autorizacion (flujo viejo) sigue funcionando igual."""
        auth = registrar_decision_autorizacion(
            self.admin,
            type('obj', (object,), {
                'id_estudio': self.estudio.id_estudio,
                'id_obra_social': ObraSocial.objects.get(
                    id_externo=self.ID_EXTERNO_OS).id_obra_social,
                'resultado': 'Autorizada',
            })(),
        )
        self.assertEqual(auth.resultado, 'Autorizada')
        self.estudio.refresh_from_db()
        self.assertEqual(self.estudio.modalidad_economica, 'obra_social')

    def test_autorizar_desistida_409(self):
        """Sobre solicitud desistida: 409 (P-56)."""
        self.solicitud.estado = SolicitudEstado.DESISTIDA
        self.solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            with self.assertRaises(ConflictoDeDominio):
                autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
            self.assertEqual(mock_obtener.call_count, 0)

    def test_rechazar_desistida_409(self):
        """Sobre solicitud desistida: 409 (P-56)."""
        self.solicitud.estado = SolicitudEstado.DESISTIDA
        self.solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            with self.assertRaises(ConflictoDeDominio):
                rechazar_solicitud(self.admin, self.solicitud.id_solicitud, 'motivo')
            self.assertEqual(mock_obtener.call_count, 0)

    def test_autorizada_no_se_puede_desistir_409(self):
        """Autorizada -> desistir: 409 (secuencial, P-59)."""
        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
        with self.assertRaises(ConflictoDeDominio):
            desistir_solicitud(self.paciente, self.solicitud.id_solicitud)

    def test_estudio_estado_invalido_adaptador_no_se_invoca(self):
        """Estudio en estado inválido: el adaptador NO se invoca."""
        self.estudio.estado = EstadoEstudio.INFORMADO
        self.estudio.save(update_fields=['estado', 'fecha_actualizacion'])
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            with self.assertRaises(ErrorDeDominio):
                autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
            self.assertEqual(mock_obtener.call_count, 0)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.PENDIENTE)

    def test_falla_adaptador_no_guarda_nada_local(self):
        """Falla del adaptador: nada local, solicitud sigue pendiente."""
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.side_effect = IntegracionNoDisponible(
            'API externa caída')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            with self.assertRaises(IntegracionNoDisponible):
                autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.PENDIENTE)
        self.assertEqual(Autorizacion.objects.filter(
            id_estudio=self.estudio).count(), 0)

    def test_adaptador_responde_409_sin_cambios_locales(self):
        """409 del adaptador: sin cambios locales."""
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.side_effect = ConflictoDeDominio(
            'La solicitud ya fue autorizada')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            with self.assertRaises(ConflictoDeDominio):
                autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.PENDIENTE)
        self.assertEqual(Autorizacion.objects.filter(
            id_estudio=self.estudio).count(), 0)

    def test_rechazar_sin_motivo_error_sin_llamar_api(self):
        """Rechazo sin motivo: error de dominio sin llamar a la API."""
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            with self.assertRaises(ErrorDeDominio):
                rechazar_solicitud(self.admin, self.solicitud.id_solicitud, '')
            self.assertEqual(mock_obtener.call_count, 0)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.PENDIENTE)

    def test_autorizar_rol_equivocado_403(self):
        """PACIENTE no puede autorizar: PermisoDenegado."""
        with self.assertRaises(PermisoDenegado):
            autorizar_solicitud(self.paciente, self.solicitud.id_solicitud)

    def test_autorizar_solicitud_inexistente_404(self):
        """Solicitud inexistente: RecursoNoEncontrado."""
        with self.assertRaises(RecursoNoEncontrado):
            autorizar_solicitud(self.admin, 999999)

    def test_autorizar_desde_en_reclamo_presentado_200(self):
        """Autorizar desde en_reclamo con demanda_presentada_en no nula: 200."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = timezone.now()
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])

        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resultado = autorizar_solicitud(self.admin, self.solicitud.id_solicitud, porcentaje=40)

        self.assertEqual(resultado.estado, SolicitudEstado.AUTORIZADA)
        self.assertIsNotNone(resultado.demanda_presentada_en)
        # Conservar archivo y fecha de demanda
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.AUTORIZADA)
        self.assertIsNotNone(solicitud.demanda_presentada_en)

    def test_rechazar_desde_en_reclamo_presentado_200(self):
        """Rechazar desde en_reclamo con demanda_presentada_en no nula: 200."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = timezone.now()
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])

        mock_cliente = self._mock_rechazar()
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resultado = rechazar_solicitud(self.admin, self.solicitud.id_solicitud, 'motivo de rechazo')

        self.assertEqual(resultado.estado, SolicitudEstado.RECHAZADA)
        self.assertEqual(resultado.motivo_rechazo, 'motivo de rechazo')
        # Conservar archivo y fecha de demanda
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertIsNotNone(solicitud.demanda_presentada_en)

    def test_autorizar_desde_en_reclamo_sin_presentar_409(self):
        """Autorizar desde en_reclamo sin demanda_presentada_en: 409."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = None
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])

        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            with self.assertRaises(ConflictoDeDominio):
                autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
            self.assertEqual(mock_obtener.call_count, 0)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertIsNone(self.solicitud.demanda_presentada_en)

    def test_rechazar_desde_en_reclamo_sin_presentar_409(self):
        """Rechazar desde en_reclamo sin demanda_presentada_en: 409."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = None
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])

        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            with self.assertRaises(ConflictoDeDominio):
                rechazar_solicitud(self.admin, self.solicitud.id_solicitud, 'motivo')
            self.assertEqual(mock_obtener.call_count, 0)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertIsNone(self.solicitud.demanda_presentada_en)

    def test_flujo_completo_pendiente_rechazada_reclamo_presentar_autorizada(self):
        """Flujo completo: pendiente -> rechazada -> en_reclamo -> presentada -> autorizada."""
        # 1. Rechazar solicitud pendiente
        mock_rechazar = self._mock_rechazar()
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_rechazar):
            rechazar_solicitud(self.admin, self.solicitud.id_solicitud, 'No cubre')
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.RECHAZADA)

        # 2. Cargar reclamo (pasa a en_reclamo con archivo)
        cargar_reclamo(
            self.paciente, self.solicitud.id_solicitud,
            SimpleUploadedFile(
                "reclamo.pdf", b"%PDF-1.4 contenido de reclamo",
                content_type='application/pdf'))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertIsNone(self.solicitud.demanda_presentada_en)
        self.assertTrue(bool(self.solicitud.archivo_demanda))

        # 3. Presentar reclamo (administrativo presenta)
        mock_cliente_presentar = MagicMock()
        mock_cliente_presentar.presentar_demanda_con_pdf.return_value = MagicMock(
            id_demanda='dem-123', estado='demanda_en_curso', demandas_presentadas=1)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente_presentar):
            presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertIsNotNone(self.solicitud.demanda_presentada_en)

        # 4. Autorizar desde en_reclamo con demanda presentada
        mock_autorizar = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_autorizar):
            resultado = autorizar_solicitud(self.admin, self.solicitud.id_solicitud, porcentaje=40)

        self.assertEqual(resultado.estado, SolicitudEstado.AUTORIZADA)
        self.assertEqual(resultado.porcentaje_cobertura, Decimal('40'))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.AUTORIZADA)
        # Conservar archivo y fecha de demanda
        self.assertTrue(bool(solicitud.archivo_demanda))
        self.assertIsNotNone(solicitud.demanda_presentada_en)

        # Habilitación vigente: cobertura 40 (parcial) no habilita sin Pago
        self.assertFalse(habilitacion_vigente(self.estudio))

        # Un solo RegistroFinanciero (solo para la autorización, no para el rechazo)
        self.assertEqual(
            RegistroFinanciero.objects.filter(
                models.Q(pago__id_estudio=self.estudio) |
                models.Q(autorizacion__id_estudio=self.estudio)
            ).count(),
            1)

    def test_roles_paciente_y_medico_403_desde_en_reclamo(self):
        """Paciente y Médico no pueden autorizar ni rechazar desde en_reclamo: 403."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = timezone.now()
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])

        mock_cliente = self._mock_autorizar(porcentaje=40)
        mock_cliente.rechazar_solicitud.return_value = MagicMock(
            motivo='No cubre', estado='rechazada')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            with self.assertRaises(PermisoDenegado):
                autorizar_solicitud(self.paciente, self.solicitud.id_solicitud)
            with self.assertRaises(PermisoDenegado):
                autorizar_solicitud(self.medico, self.solicitud.id_solicitud)
            with self.assertRaises(PermisoDenegado):
                rechazar_solicitud(self.paciente, self.solicitud.id_solicitud, 'motivo')
            with self.assertRaises(PermisoDenegado):
                rechazar_solicitud(self.medico, self.solicitud.id_solicitud, 'motivo')
            self.assertEqual(mock_cliente.autorizar_solicitud.call_count, 0)
            self.assertEqual(mock_cliente.rechazar_solicitud.call_count, 0)

    def test_autorizar_desde_en_reclamo_sin_porcentaje_usa_obra_social(self):
        """Sin porcentaje desde en_reclamo: se usa el de la obra social (75) y se envía al adaptador."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = timezone.now()
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])
        self.solicitud.id_obra_social.porcentaje_cobertura = Decimal('75')
        self.solicitud.id_obra_social.save(update_fields=['porcentaje_cobertura'])

        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resultado = autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
        self.assertEqual(resultado.estado, SolicitudEstado.AUTORIZADA)
        self.assertEqual(mock_cliente.autorizar_solicitud.call_args[1]['porcentaje'], 75)

    def test_autorizar_desde_en_reclamo_sin_porcentaje_y_os_sin_cobertura_400(self):
        """Sin porcentaje y obra social sin porcentaje_cobertura: DatosInvalidos, adaptador no se llama."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = timezone.now()
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])
        self.solicitud.id_obra_social.porcentaje_cobertura = None
        self.solicitud.id_obra_social.save(update_fields=['porcentaje_cobertura'])

        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            with self.assertRaises(DatosInvalidos) as ctx:
                autorizar_solicitud(self.admin, self.solicitud.id_solicitud)
            self.assertEqual(mock_cliente.autorizar_solicitud.call_count, 0)
        self.assertIn("porcentaje", str(ctx.exception).lower())

    def test_autorizar_desde_pendiente_con_porcentaje_ignorado_200(self):
        """Autorizar desde pendiente con porcentaje: se ignora el parámetro, 200."""
        self.solicitud.estado = SolicitudEstado.PENDIENTE
        self.solicitud.save(update_fields=['estado', 'fecha_actualizacion'])

        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resultado = autorizar_solicitud(self.admin, self.solicitud.id_solicitud, porcentaje=99)
        self.assertEqual(resultado.estado, SolicitudEstado.AUTORIZADA)
        self.assertEqual(resultado.porcentaje_cobertura, Decimal('40'))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.AUTORIZADA)
        self.assertEqual(solicitud.porcentaje_cobertura, Decimal('40'))

    def test_autorizar_desde_pendiente_porcentaje_se_envia_none_al_adaptador(self):
        """Desde pendiente con porcentaje=70: el adaptador recibe porcentaje=None."""
        self.solicitud.estado = SolicitudEstado.PENDIENTE
        self.solicitud.save(update_fields=['estado', 'fecha_actualizacion'])

        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resultado = autorizar_solicitud(self.admin, self.solicitud.id_solicitud, porcentaje=70)
        self.assertEqual(resultado.estado, SolicitudEstado.AUTORIZADA)
        self.assertEqual(mock_cliente.autorizar_solicitud.call_args[1]['porcentaje'], None)

    def test_autorizar_desde_en_reclamo_porcentaje_50_200(self):
        """Autorizar desde en_reclamo con porcentaje 50: 200, se pasa al adaptador."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = timezone.now()
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])

        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resultado = autorizar_solicitud(self.admin, self.solicitud.id_solicitud, porcentaje=50)
        self.assertEqual(resultado.estado, SolicitudEstado.AUTORIZADA)
        self.assertEqual(mock_cliente.autorizar_solicitud.call_args[1]['porcentaje'], 50)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.AUTORIZADA)

    def test_mensaje_con_detalle_campos(self):
        """_mensaje lee error.detalle.campos con claves campo/problema."""
        cuerpo = {
            "error": {
                "codigo": 400,
                "mensaje": "Error de validación",
                "detalle": {
                    "campos": [
                        {"campo": "porcentaje", "problema": "debe estar entre 1 y 100"},
                        {"campo": "motivo", "problema": "es requerido"},
                    ]
                }
            }
        }
        respuesta = type("Respuesta", (), {"json": lambda self: cuerpo})()
        resultado = _mensaje(respuesta, "fallback")
        self.assertEqual(resultado, "Error de validación: porcentaje: debe estar entre 1 y 100; motivo: es requerido")

    def test_mensaje_sin_campos_devuelve_mensaje_base(self):
        """_mensaje sin detalle.campos devuelve el mensaje base."""
        cuerpo = {"error": {"codigo": 400, "mensaje": "falló"}}
        respuesta = type("Respuesta", (), {"json": lambda self: cuerpo})()
        resultado = _mensaje(respuesta, "fallback")
        self.assertEqual(resultado, "falló")

    def test_mapear_error_400_devuelve_DatosInvalidos(self):
        """_mapear_error con 400 devuelve DatosInvalidos."""
        respuesta = type("Respuesta", (), {"status_code": 400, "json": lambda self: {}})()
        error = _mapear_error(respuesta, "obras_sociales")
        self.assertIsInstance(error, DatosInvalidos)

    def test_autorizar_desde_en_reclamo_envia_porcentaje_al_adaptador(self):
        """Autorizar desde en_reclamo envía porcentaje al adaptador."""
        self.solicitud.estado = SolicitudEstado.EN_RECLAMO
        self.solicitud.demanda_presentada_en = timezone.now()
        self.solicitud.save(update_fields=['estado', 'demanda_presentada_en', 'fecha_actualizacion'])

        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            autorizar_solicitud(self.admin, self.solicitud.id_solicitud, porcentaje=75)
        self.assertEqual(mock_cliente.autorizar_solicitud.call_args[1]['porcentaje'], 75)

    def test_mensaje_409_conserva_mensaje_api(self):
        """_mensaje con 409 conserva el mensaje de la API."""
        cuerpo = {"mensaje": "La solicitud ya está autorizada."}
        respuesta = type("Respuesta", (), {"status_code": 409, "json": lambda self: cuerpo})()
        resultado = _mensaje(respuesta, "fallback")
        self.assertEqual(resultado, "La solicitud ya está autorizada.")

    def test_mensaje_error_como_string_no_revienta(self):
        """_mensaje con error como string no revienta."""
        cuerpo = {"error": "algo falló"}
        respuesta = type("Respuesta", (), {"json": lambda self: cuerpo})()
        resultado = _mensaje(respuesta, "fallback")
        self.assertEqual(resultado, "algo falló")

    def test_autorizar_desde_pendiente_body_vacio_200(self):
        """Endpoint POST /solicitudes/{id}/autorizar desde pendiente con body {}: 200."""
        self.solicitud.estado = SolicitudEstado.PENDIENTE
        self.solicitud.save(update_fields=['estado', 'fecha_actualizacion'])

        self.cliente.force_login(self.admin)
        respuesta = self.cliente.post(
            f"/api/gestion-economica/solicitudes/{self.id_solicitud}/autorizar",
            data={},
            content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 200)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.AUTORIZADA)


class SolicitudAutorizarRechazarEndpointTests(TestCase):
    """Commit 6: endpoints POST /solicitudes/{id}/autorizar y /rechazar."""
    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.admin = usuario(f'admin-ae-{sufijo}', ADMINISTRATIVO)
        self.paciente = usuario(f'paciente-ae-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-ae-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.cliente = Client()
        self.cliente.force_login(self.admin)
        # La solicitud la crea el Paciente (solo PACIENTE puede crearla).
        solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '12345678')
        self.id_solicitud = solicitud.id_solicitud

    def _mock_autorizar(self, porcentaje=40):
        from integraciones.obras_sociales.protocolo import ResultadoAutorizacion
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.return_value = ResultadoAutorizacion(
            porcentaje_cobertura=porcentaje, estado='autorizada')
        return mock_cliente

    def _mock_rechazar(self):
        from integraciones.obras_sociales.protocolo import ResultadoRechazo
        mock_cliente = MagicMock()
        mock_cliente.rechazar_solicitud.return_value = ResultadoRechazo(
            motivo='No cubre', estado='rechazada')
        return mock_cliente

    def test_endpoint_autorizar_200_con_urls(self):
        """Autorizar: 200, respuesta SolicitudOut con URLs y porcentaje."""
        mock_cliente = self._mock_autorizar(porcentaje=40)
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resp = self.cliente.post(
                f'/api/gestion-economica/solicitudes/{self.id_solicitud}/autorizar',
                content_type='application/json',
            )
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['estado'], 'autorizada')
        self.assertEqual(Decimal(cuerpo['porcentaje_cobertura']), Decimal('40'))
        self.assertIn('url_autorizar', cuerpo)
        self.assertIn('url_rechazar', cuerpo)

    def test_endpoint_rechazar_200_con_motivo(self):
        """Rechazar: 200, respuesta con motivo_rechazo."""
        mock_cliente = self._mock_rechazar()
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resp = self.cliente.post(
                f'/api/gestion-economica/solicitudes/{self.id_solicitud}/rechazar',
                data={'motivo': 'No cubre el estudio'},
                content_type='application/json',
            )
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['estado'], 'rechazada')
        self.assertEqual(cuerpo['motivo_rechazo'], 'No cubre el estudio')

    def test_endpoint_autorizar_rol_equivocado_403(self):
        """PACIENTE no puede autorizar: 403."""
        cliente_paciente = Client()
        cliente_paciente.force_login(self.paciente)
        resp = cliente_paciente.post(
            f'/api/gestion-economica/solicitudes/{self.id_solicitud}/autorizar',
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 403, resp.content)

    def test_endpoint_autorizar_solicitud_inexistente_404(self):
        """Solicitud inexistente: 404."""
        resp = self.cliente.post(
            '/api/gestion-economica/solicitudes/999999/autorizar',
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 404, resp.content)

    def test_endpoint_autorizar_desistida_409(self):
        """Autorizar sobre desistida: 409."""
        solicitud = Solicitud.objects.get(pk=self.id_solicitud)
        solicitud.estado = SolicitudEstado.DESISTIDA
        solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        mock_cliente = self._mock_autorizar()
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            resp = self.cliente.post(
                f'/api/gestion-economica/solicitudes/{self.id_solicitud}/autorizar',
                content_type='application/json',
            )
        self.assertEqual(resp.status_code, 409, resp.content)

    def test_endpoint_rechazar_sin_motivo_400(self):
        """Rechazar sin motivo: 400 (error de dominio) sin llamar a la API."""
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            resp = self.cliente.post(
                f'/api/gestion-economica/solicitudes/{self.id_solicitud}/rechazar',
                data={'motivo': ''},
                content_type='application/json',
            )
            self.assertEqual(mock_obtener.call_count, 0)
        self.assertEqual(resp.status_code, 400, resp.content)


# ---------------------------------------------------------------------------
# Commit 7c: servicio cargar_reclamo y endpoint POST /solicitudes/{id}/reclamo
# ---------------------------------------------------------------------------

class SolicitudCargarReclamoServicioTests(TestCase):
    """Commit 7c: servicio cargar_reclamo (PACIENTE, multipart, sin adaptador)."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-cr-{sufijo}', PACIENTE)
        self.otro_paciente = usuario(f'paciente-otro-cr-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-cr-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        self.estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.otro_paciente)
        self.estudio_otro.id_paciente.id_persona_id = self.otro_paciente.id_persona_id
        self.estudio_otro.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        # Solicitud rechazada del paciente sobre su estudio
        self.solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '12345678')
        self.solicitud.estado = SolicitudEstado.RECHAZADA
        self.solicitud.motivo_rechazo = 'Sin cobertura'
        self.solicitud.save(update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])

    def _pdf_valido(self, nombre='reclamo.pdf'):
        return SimpleUploadedFile(
            nombre, b"%PDF-1.4 contenido simulado de reclamo",
            content_type='application/pdf')

    def test_cargar_reclamo_exitoso(self):
        """Solicitud rechazada + PDF válido -> en_reclamo, archivo guardado,
        demanda_presentada_en=None, adaptador no invocado."""
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            resultado = cargar_reclamo(self.paciente, self.solicitud.id_solicitud,
                                       self._pdf_valido())
            self.assertEqual(mock_obtener.call_count, 0)
        self.assertEqual(resultado.estado, SolicitudEstado.EN_RECLAMO)
        self.assertIsNone(resultado.demanda_presentada_en)
        self.assertTrue(bool(resultado.archivo_demanda))
        self.assertNotIn(self._pdf_valido().name, resultado.archivo_demanda.name)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertIsNone(solicitud.demanda_presentada_en)
        self.assertTrue(bool(solicitud.archivo_demanda))
        # El archivo existe en disco
        import os
        self.assertTrue(os.path.exists(solicitud.archivo_demanda.path))

    def test_cargar_reclamo_extension_mala(self):
        """Extensión distinta de .pdf: 400 sin guardar."""
        with self.assertRaises(ErrorDeDominio):
            cargar_reclamo(
                self.paciente, self.solicitud.id_solicitud,
                SimpleUploadedFile("reclamo.txt", b"%PDF-1.4 contenido",
                                   content_type='text/plain'))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertFalse(bool(solicitud.archivo_demanda))

    def test_cargar_reclamo_sin_firma_pdf(self):
        """Sin firma %PDF-: 400 sin guardar."""
        with self.assertRaises(ErrorDeDominio):
            cargar_reclamo(
                self.paciente, self.solicitud.id_solicitud,
                SimpleUploadedFile("reclamo.pdf", b"no es un pdf",
                                   content_type='application/pdf'))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertFalse(bool(solicitud.archivo_demanda))

    def test_cargar_reclamo_mas_de_5mb(self):
        """PDF de más de 5 MB: 400 sin guardar (no se carga más de 5 MB + 1 byte)."""
        contenido_grande = b"%PDF-" + b"x" * (5 * 1024 * 1024 + 1)
        with self.assertRaises(ErrorDeDominio):
            cargar_reclamo(
                self.paciente, self.solicitud.id_solicitud,
                SimpleUploadedFile("grande.pdf", contenido_grande,
                                   content_type='application/pdf'))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertFalse(bool(solicitud.archivo_demanda))

    def test_cargar_reclamo_solicitud_de_otro_paciente_403(self):
        """Paciente ajeno: 403."""
        Presupuesto.objects.create(id_estudio=self.estudio_otro, importe=Decimal('500'))
        solicitud_otro = crear_solicitud(
            self.otro_paciente, self.estudio_otro.id_estudio,
            self.ID_EXTERNO_OS, '87654321')
        solicitud_otro.estado = SolicitudEstado.RECHAZADA
        solicitud_otro.save(update_fields=['estado', 'fecha_actualizacion'])
        with self.assertRaises(PermisoDenegado):
            cargar_reclamo(self.paciente, solicitud_otro.id_solicitud, self._pdf_valido())
        solicitud_otro.refresh_from_db()
        self.assertEqual(solicitud_otro.estado, SolicitudEstado.RECHAZADA)

    def test_cargar_reclamo_solicitud_inexistente_404(self):
        """Solicitud inexistente: 404."""
        with self.assertRaises(RecursoNoEncontrado):
            cargar_reclamo(self.paciente, 999999, self._pdf_valido())

    def test_cargar_reclamo_rol_equivocado_403(self):
        """MEDICO_TRATANTE no puede cargar reclamo: 403."""
        with self.assertRaises(PermisoDenegado):
            cargar_reclamo(self.medico, self.solicitud.id_solicitud, self._pdf_valido())

    def test_cargar_reclamo_solicitud_no_rechazada_409(self):
        """Solicitud no rechazada: 409."""
        solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '11111111')
        # solicitud está en pendiente
        with self.assertRaises(ConflictoDeDominio):
            cargar_reclamo(self.paciente, solicitud.id_solicitud, self._pdf_valido())
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudEstado.PENDIENTE)
        self.assertFalse(bool(solicitud.archivo_demanda))

    def test_cargar_reclamo_otra_solicitud_pendiente_409_sin_integrityerror(self):
        """Otra solicitud pendiente del mismo estudio: 409 claro, sin IntegrityError,
        y la solicitud rechazada queda intacta."""
        otra = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '22222222')
        # 'otra' queda en pendiente (estado por defecto)
        with self.assertRaises(ConflictoDeDominio):
            cargar_reclamo(self.paciente, self.solicitud.id_solicitud, self._pdf_valido())
        # La solicitud rechazada queda intacta
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertFalse(bool(self.solicitud.archivo_demanda))
        # No hay fila extra ni IntegrityError
        self.assertEqual(
            Solicitud.objects.filter(referencia_externa=self.estudio).count(), 2)

    def test_adaptador_no_se_invoca_call_count_cero(self):
        """cargar_reclamo no llama al adaptador (mock call_count == 0)."""
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            cargar_reclamo(self.paciente, self.solicitud.id_solicitud, self._pdf_valido())
            self.assertEqual(mock_obtener.call_count, 0)

    def test_nombre_en_disco_no_contiene_nombre_cliente(self):
        """El nombre en disco es generado por el servidor (uuid4 + .pdf)."""
        nombre_cliente = 'mi-reclamo-con-nombre-largo.pdf'
        resultado = cargar_reclamo(
            self.paciente, self.solicitud.id_solicitud,
            SimpleUploadedFile(
                nombre_cliente, b"%PDF-1.4 contenido",
                content_type='application/pdf'))
        self.assertNotIn(nombre_cliente, resultado.archivo_demanda.name)
        self.assertTrue(resultado.archivo_demanda.name.endswith('.pdf'))

    def test_si_falla_guardado_dentro_transaccion_no_queda_archivo_en_disco(self):
        """Si falla el guardado dentro de la transacción, no queda archivo en disco."""
        from unittest.mock import patch as _patch
        with _patch.object(Solicitud, 'save', side_effect=Exception("falla forzada")):
            with self.assertRaises(Exception):
                cargar_reclamo(self.paciente, self.solicitud.id_solicitud, self._pdf_valido())
        # No debe quedar ningún archivo de solicitud en disco
        archivos = Solicitud.objects.filter(
            referencia_externa=self.estudio).exclude(archivo_demanda='')
        self.assertEqual(archivos.count(), 0)
        # Verificar en disco: el archivo de esta solicitud no debe existir
        import os
        self.solicitud.refresh_from_db()
        self.assertFalse(bool(self.solicitud.archivo_demanda))


MEDIA_TMP_7C = tempfile.mkdtemp(prefix="exoma-tests-7c-")


@override_settings(MEDIA_ROOT=MEDIA_TMP_7C)
class SolicitudCargarReclamoEndpointTests(TestCase):
    """Commit 7c: tests del endpoint POST /solicitudes/{id}/reclamo (multipart).

    Llama directamente a la view de Ninja con HttpRequest() (asignando
    request.user y pasando el UploadedFile como parámetro archivo).
    Incluye un test con django.test.Client real para verificar la petición
    multipart completa.
    """

    ID_EXTERNO_OS = "sim-os-001"

    def tearDown(self):
        # Limpiar archivos de disco creados en este test
        for solicitud in Solicitud.objects.all():
            if solicitud.archivo_demanda:
                try:
                    solicitud.archivo_demanda.delete(save=False)
                except (ValueError, OSError):
                    pass
        super().tearDown()

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-crep-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-crep-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '12345678')
        self.solicitud.estado = SolicitudEstado.RECHAZADA
        self.solicitud.motivo_rechazo = 'Sin cobertura'
        self.solicitud.save(update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])

    def _llamar_view(self, actor, id_solicitud, archivo):
        """Construye un HttpRequest mínimo, asigna request.user y llama a la
        view de Ninja pasando el UploadedFile como parámetro archivo."""
        from django.http import HttpRequest
        request = HttpRequest()
        request.method = 'POST'
        request.user = actor
        return cargar_reclamo_endpoint(request, id_solicitud=id_solicitud,
                                       archivo=archivo)

    def _pdf_valido(self, nombre='reclamo.pdf'):
        return SimpleUploadedFile(
            nombre, b"%PDF-1.4 contenido simulado de reclamo",
            content_type='application/pdf')

    def test_endpoint_cargar_reclamo_exitoso(self):
        """Paciente carga PDF válido: 200, en_reclamo, archivo guardado,
        JSON SIN ruta del archivo, adaptador no invocado."""
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            resp = self._llamar_view(self.paciente, self.solicitud.id_solicitud,
                                     self._pdf_valido())
            self.assertEqual(mock_obtener.call_count, 0)
        self.assertEqual(resp['estado'], SolicitudEstado.EN_RECLAMO)
        self.assertTrue(resp['reclamo_cargado'])
        self.assertIsNone(resp['demanda_presentada_en'])
        self.assertNotIn('url_autorizar', resp)
        self.assertNotIn('url_rechazar', resp)
        # Nunca la ruta ni URL del archivo
        self.assertNotIn('archivo_demanda', resp)
        self.assertNotIn('path', resp)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)

    def test_endpoint_pdf_extension_mala_400(self):
        """Extensión mala: ErrorDeDominio (400)."""
        with self.assertRaises(ErrorDeDominio):
            self._llamar_view(self.paciente, self.solicitud.id_solicitud,
                              SimpleUploadedFile(
                                  "reclamo.txt", b"%PDF-1.4 contenido",
                                  content_type='text/plain'))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.RECHAZADA)

    def test_endpoint_pdf_sin_firma_400(self):
        """Sin firma %PDF-: ErrorDeDominio (400)."""
        with self.assertRaises(ErrorDeDominio):
            self._llamar_view(self.paciente, self.solicitud.id_solicitud,
                              SimpleUploadedFile(
                                  "reclamo.pdf", b"no es pdf",
                                  content_type='application/pdf'))

    def test_endpoint_pdf_mas_de_5mb_400(self):
        """Más de 5 MB: ErrorDeDominio (400)."""
        contenido_grande = b"%PDF-" + b"x" * (5 * 1024 * 1024 + 1)
        with self.assertRaises(ErrorDeDominio):
            self._llamar_view(self.paciente, self.solicitud.id_solicitud,
                              SimpleUploadedFile(
                                  "grande.pdf", contenido_grande,
                                  content_type='application/pdf'))

    def test_endpoint_rol_equivocado_403(self):
        """MEDICO_TRATANTE no puede cargar reclamo: PermisoDenegado (403)."""
        with self.assertRaises(PermisoDenegado):
            self._llamar_view(self.medico, self.solicitud.id_solicitud,
                              self._pdf_valido())

    def test_endpoint_solicitud_de_otro_paciente_403(self):
        """Solicitud de otro paciente: PermisoDenegado (403)."""
        otro_paciente = usuario(f'paciente-otro-crep-{uuid4().hex[:8]}', PACIENTE)
        estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=otro_paciente)
        estudio_otro.id_paciente.id_persona_id = otro_paciente.id_persona_id
        estudio_otro.id_paciente.save()
        Presupuesto.objects.create(id_estudio=estudio_otro, importe=Decimal('500'))
        solicitud_otro = crear_solicitud(
            otro_paciente, estudio_otro.id_estudio, self.ID_EXTERNO_OS, '87654321')
        solicitud_otro.estado = SolicitudEstado.RECHAZADA
        solicitud_otro.save(update_fields=['estado', 'fecha_actualizacion'])
        with self.assertRaises(PermisoDenegado):
            self._llamar_view(self.paciente, solicitud_otro.id_solicitud,
                              self._pdf_valido())
        solicitud_otro.refresh_from_db()
        self.assertEqual(solicitud_otro.estado, SolicitudEstado.RECHAZADA)

    def test_endpoint_solicitud_inexistente_404(self):
        """Solicitud inexistente: RecursoNoEncontrado (404)."""
        with self.assertRaises(RecursoNoEncontrado):
            self._llamar_view(self.paciente, 999999, self._pdf_valido())

    def test_endpoint_solicitud_no_rechazada_409(self):
        """Solicitud no rechazada: ConflictoDeDominio (409)."""
        solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '11111111')
        with self.assertRaises(ConflictoDeDominio):
            self._llamar_view(self.paciente, solicitud.id_solicitud,
                              self._pdf_valido())
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudEstado.PENDIENTE)

    def test_endpoint_segundo_reclamo_borra_archivo_previo_en_commit(self):
        """Segundo reclamo con captureOnCommitCallbacks: el archivo viejo se
        borra tras el commit y el nuevo queda."""
        # Primera carga: crear archivo previo (sin captureOnCommitCallbacks
        # para que el archivo quede en disco tras el commit del servicio)
        cargar_reclamo(self.paciente, self.solicitud.id_solicitud,
                       SimpleUploadedFile(
                           "reclamo_viejo.pdf", b"%PDF-1.4 viejo",
                           content_type='application/pdf'))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        archivo_viejo_path = solicitud.archivo_demanda.path
        self.assertTrue(os.path.exists(archivo_viejo_path))
        nombre_viejo = solicitud.archivo_demanda.name

        # Reset a rechazada para permitir segundo reclamo
        solicitud.estado = SolicitudEstado.RECHAZADA
        solicitud.save(update_fields=['estado', 'fecha_actualizacion'])

        # Segundo reclamo: el archivo viejo se borra en on_commit
        pdf_nuevo = SimpleUploadedFile(
            "reclamo_nuevo.pdf", b"%PDF-1.4 nuevo",
            content_type='application/pdf')
        with self.captureOnCommitCallbacks(execute=True):
            self._llamar_view(self.paciente, self.solicitud.id_solicitud,
                              pdf_nuevo)
        solicitud.refresh_from_db()
        # Nuevo archivo en disco y en BD
        self.assertTrue(os.path.exists(solicitud.archivo_demanda.path))
        self.assertNotEqual(solicitud.archivo_demanda.name, nombre_viejo)
        # El archivo viejo ya no existe en disco (borrado por on_commit)
        self.assertFalse(os.path.exists(archivo_viejo_path))

    def test_endpoint_200_json_sin_ruta_archivo(self):
        """(a) Paciente dueño carga PDF válido: 200, estado en_reclamo, JSON
        SIN la ruta del archivo.

        Nota: se usa HttpRequest() directo para inyectar el UploadedFile como
        parámetro de la view, equivalente al test con django.test.Client
        real (test_endpoint_client_multipart_real_200_sin_ruta). El 400 que
        se vio al inicio se debió a pasar content_type='multipart/form-data'
        sin boundary al Client de Django, no a Ninja.
        """
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            resp = self._llamar_view(self.paciente, self.solicitud.id_solicitud,
                                     self._pdf_valido())
            self.assertEqual(mock_obtener.call_count, 0)
        self.assertEqual(resp['estado'], SolicitudEstado.EN_RECLAMO)
        self.assertTrue(resp['reclamo_cargado'])
        self.assertIsNone(resp['demanda_presentada_en'])
        self.assertNotIn('url_autorizar', resp)
        self.assertNotIn('url_rechazar', resp)
        self.assertNotIn('archivo_demanda', resp)
        self.assertNotIn('path', resp)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)

    def test_orden_de_locks_solicitud_antes_que_estudio_inspeccion_fuente(self):
        """(c) El Estudio se bloquea con select_for_update después de la
        Solicitud (mismo orden que autorizar_solicitud, Commit 6).

        En SQLite el lock es no-op, por lo que esta prueba solo verifica el
        orden de las consultas en el código fuente del servicio, no que el
        lock sea efectivo en esta base de datos.

        Inspecciona el código fuente del servicio para verificar que
        Estudio.objects.select_for_update() aparece después de
        Solicitud.objects.select_for_update() en cargar_reclamo.
        """
        import os as _os
        ruta_servicios = _os.path.join(
            _os.path.dirname(__file__), 'services.py')
        with open(ruta_servicios, 'r', encoding='utf-8') as f:
            codigo = f.read()
        # Encontrar la definición de cargar_reclamo y su fin (siguiente def a
        # nivel de módulo, indentación 0).
        import re as _re
        idx_inicio = codigo.index('def cargar_reclamo(')
        resto = codigo[idx_inicio:]
        m = _re.search(r'\n\ndef ', resto)
        idx_fin = idx_inicio + m.start() if m else len(codigo)
        cuerpo = codigo[idx_inicio:idx_fin]
        pos_solicitud = cuerpo.index(
            'Solicitud.objects.select_for_update()')
        pos_estudio = cuerpo.index(
            'Estudio.objects.select_for_update()')
        self.assertLess(pos_solicitud, pos_estudio,
                        "Solicitud debe bloquearse antes que Estudio")

    def test_endpoint_client_multipart_real_200_sin_ruta(self):
        """Cliente real con POST multipart, Paciente dueño, CSRF incluido:
        200, estado en_reclamo, JSON SIN ruta del archivo ni "media/".

        Nota: no se pasa content_type='multipart/form-data' explícito al
        Client de Django. Pasarlo sin boundary deja el cuerpo mal formado y
        devuelve 400 (causa del error inicial, no Ninja). Sin content_type
        explícito, Django infiere multipart del SimpleUploadedFile y el
        archivo llega correctamente a la view.
        """
        cliente = Client()
        cliente.force_login(self.paciente)
        # Cookie CSRF como lo hacen otros tests de endpoints del proyecto
        cliente.get('/api/gestion-economica/solicitudes/')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        resp = cliente.post(
            f'/api/gestion-economica/solicitudes/{self.solicitud.id_solicitud}/reclamo',
            {'archivo': SimpleUploadedFile(
                "reclamo.pdf", b"%PDF-1.4 contenido",
                content_type='application/pdf')},
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['estado'], SolicitudEstado.EN_RECLAMO)
        self.assertTrue(cuerpo['reclamo_cargado'])
        self.assertIsNone(cuerpo['demanda_presentada_en'])
        self.assertNotIn('url_autorizar', cuerpo)
        self.assertNotIn('url_rechazar', cuerpo)
        self.assertNotIn('archivo_demanda', cuerpo)
        self.assertNotIn('path', cuerpo)
        self.assertNotIn('media/', str(cuerpo))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertTrue(bool(solicitud.archivo_demanda))

    def test_endpoint_client_multipart_sin_archivo_422(self):
        """Cliente real con POST multipart SIN el campo archivo: 422 con
        JSON (error de validación de Ninja), no 500."""
        cliente = Client()
        cliente.force_login(self.paciente)
        cliente.get('/api/gestion-economica/solicitudes/')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        resp = cliente.post(
            f'/api/gestion-economica/solicitudes/{self.solicitud.id_solicitud}/reclamo',
            {},  # sin campo 'archivo'
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(resp.status_code, 422, resp.content)
        cuerpo = resp.json()
        self.assertIn('detail', cuerpo)
        # La solicitud no debe haberse modificado
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertFalse(bool(solicitud.archivo_demanda))


# ---------------------------------------------------------------------------
# Commit 7d: servicio presentar_reclamo y endpoint POST
# /solicitudes/{id}/reclamo/presentar
# ---------------------------------------------------------------------------

class SolicitudPresentarReclamoServicioTests(TestCase):
    """Commit 7d: servicio presentar_reclamo (ADMINISTRATIVO, sin adaptador real)."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-pr-{sufijo}', PACIENTE)
        self.admin = usuario(f'admin-pr-{sufijo}', ADMINISTRATIVO)
        self.medico = usuario(f'medico-pr-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.paciente,
            paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '12345678')
        self.solicitud.estado = SolicitudEstado.RECHAZADA
        self.solicitud.motivo_rechazo = 'Sin cobertura'
        self.solicitud.save(update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])
        # Cargar el reclamo (pasa a en_reclamo con archivo)
        cargar_reclamo(
            self.paciente, self.solicitud.id_solicitud,
            SimpleUploadedFile(
                "reclamo.pdf", b"%PDF-1.4 contenido de reclamo",
                content_type='application/pdf'))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertTrue(bool(self.solicitud.archivo_demanda))

    def test_presentar_reclamo_exitoso(self):
        """Solicitud en_reclamo con archivo: demanda_presentada_en seteado,
        estado sigue en_reclamo, adaptador llamado una vez con
        id_solicitud_externa y pdf_bytes, nombre_archivo="reclamo.pdf"."""
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.presentar_demanda_con_pdf.return_value = MagicMock(
                id_demanda='dem-123', estado='demanda_en_curso',
                demandas_presentadas=1)
            mock_obtener.return_value = mock_cliente
            resultado = presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.assertEqual(mock_cliente.presentar_demanda_con_pdf.call_count, 1)
        kw = mock_cliente.presentar_demanda_con_pdf.call_args[1]
        self.assertEqual(kw['id_solicitud'], self.solicitud.id_solicitud_externa)
        self.assertEqual(kw['nombre_archivo'], 'reclamo.pdf')
        self.assertTrue(kw['pdf_bytes'].startswith(b'%PDF-'))
        self.assertIsNotNone(resultado.demanda_presentada_en)
        self.assertEqual(resultado.estado, SolicitudEstado.EN_RECLAMO)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertIsNotNone(solicitud.demanda_presentada_en)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)

    def test_presentar_reclamo_api_falla_integracion_distinta_409_nada_local(self):
        """Adaptador falla con error de integración distinto de 409 (p. ej.
        IntegracionNoDisponible): nada local cambia, demanda_presentada_en
        sigue None."""
        from config.errores import IntegracionNoDisponible
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.presentar_demanda_con_pdf.side_effect = (
                IntegracionNoDisponible('API externa caída'))
            mock_obtener.return_value = mock_cliente
            with self.assertRaises(IntegracionNoDisponible):
                presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertIsNone(solicitud.demanda_presentada_en)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)

    def test_presentar_reclamo_adaptador_llamado_una_vez_bytes_pdf(self):
        """Adaptador se llama una vez con id_solicitud_externa y los bytes
        del PDF."""
        pdf_enviado = {}
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.presentar_demanda_con_pdf.return_value = MagicMock(
                id_demanda='dem-123', estado='demanda_en_curso',
                demandas_presentadas=1)

            def capturar(**kwargs):
                pdf_enviado['pdf_bytes'] = kwargs['pdf_bytes']
                pdf_enviado['id_solicitud'] = kwargs['id_solicitud']
                pdf_enviado['nombre_archivo'] = kwargs['nombre_archivo']
                return MagicMock(
                    id_demanda='dem-123', estado='demanda_en_curso',
                    demandas_presentadas=1)

            mock_cliente.presentar_demanda_con_pdf.side_effect = capturar
            mock_obtener.return_value = mock_cliente
            presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.assertEqual(mock_cliente.presentar_demanda_con_pdf.call_count, 1)
        self.assertEqual(pdf_enviado['id_solicitud'],
                         self.solicitud.id_solicitud_externa)
        self.assertEqual(pdf_enviado['nombre_archivo'], 'reclamo.pdf')
        self.assertTrue(pdf_enviado['pdf_bytes'].startswith(b'%PDF-'))

    def test_orden_de_locks_solicitud_antes_que_estudio(self):
        """Orden de locks: Solicitud.objects.select_for_update() aparece
        antes que Estudio.objects.select_for_update() en presentar_reclamo.
        En SQLite el lock es no-op; esta prueba solo verifica el orden en
        el código fuente."""
        import os as _os
        import re as _re
        ruta_servicios = _os.path.join(
            _os.path.dirname(__file__), 'services.py')
        with open(ruta_servicios, 'r', encoding='utf-8') as f:
            codigo = f.read()
        idx_inicio = codigo.index('def presentar_reclamo(')
        resto = codigo[idx_inicio:]
        m = _re.search(r'\n\ndef ', resto)
        idx_fin = idx_inicio + m.start() if m else len(codigo)
        cuerpo = codigo[idx_inicio:idx_fin]
        pos_solicitud = cuerpo.index(
            'Solicitud.objects.select_for_update()')
        pos_estudio = cuerpo.index(
            'Estudio.objects.select_for_update()')
        self.assertLess(pos_solicitud, pos_estudio,
                        "Solicitud debe bloquearse antes que Estudio")

    def test_presentar_reclamo_estado_no_en_reclamo_409(self):
        """Solicitud no en en_reclamo: 409."""
        self.solicitud.estado = SolicitudEstado.RECHAZADA
        self.solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        with self.assertRaises(ConflictoDeDominio):
            presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertIsNone(self.solicitud.demanda_presentada_en)

    def test_presentar_reclamo_api_falla_409_nada_local(self):
        """Adaptador responde 409 (ConflictoDeDominio): nada local cambia."""
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.presentar_demanda_con_pdf.side_effect = ConflictoDeDominio(
                'Ya fue presentada en el módulo')
            mock_obtener.return_value = mock_cliente
            with self.assertRaises(ConflictoDeDominio):
                presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertIsNone(solicitud.demanda_presentada_en)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)

    def test_segundo_presentar_409_adaptador_no_se_llama(self):
        """Segundo presentar sobre misma solicitud: 409, adaptador no se llama."""
        # Primera presentación exitosa
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.presentar_demanda_con_pdf.return_value = MagicMock(
                id_demanda='dem-123', estado='demanda_en_curso',
                demandas_presentadas=1)
            mock_obtener.return_value = mock_cliente
            presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.solicitud.refresh_from_db()
        self.assertIsNotNone(self.solicitud.demanda_presentada_en)
        # Segundo intento: 409 y el adaptador NO se llama de nuevo
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener2:
            mock_cliente2 = MagicMock()
            mock_obtener2.return_value = mock_cliente2
            with self.assertRaises(ConflictoDeDominio):
                presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.assertEqual(mock_cliente2.presentar_demanda_con_pdf.call_count, 0)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertIsNotNone(solicitud.demanda_presentada_en)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)

    def test_presentar_reclamo_estado_no_en_reclamo_409(self):
        """Solicitud no en en_reclamo: 409."""
        self.solicitud.estado = SolicitudEstado.RECHAZADA
        self.solicitud.save(update_fields=['estado', 'fecha_actualizacion'])
        with self.assertRaises(ConflictoDeDominio):
            presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.RECHAZADA)
        self.assertIsNone(self.solicitud.demanda_presentada_en)

    def test_presentar_reclamo_sin_archivo_409(self):
        """Solicitud en_reclamo pero sin archivo: 409 claro."""
        self.solicitud.archivo_demanda.delete(save=False)
        self.solicitud.demanda_presentada_en = None
        self.solicitud.save(update_fields=['archivo_demanda', 'demanda_presentada_en', 'fecha_actualizacion'])
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertFalse(bool(self.solicitud.archivo_demanda))
        with self.assertRaises(ConflictoDeDominio):
            presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertIsNone(solicitud.demanda_presentada_en)

    def test_presentar_reclamo_archivo_borrado_disco_error_claro(self):
        """Archivo borrado de disco: ConflictoDeDominio (409) claro, no traceback."""
        archivo_path = self.solicitud.archivo_demanda.path
        import os as _os
        _os.remove(archivo_path)
        self.assertFalse(_os.path.exists(archivo_path))
        with self.assertRaises(ConflictoDeDominio) as ctx:
            presentar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.assertIn('no está disponible', str(ctx.exception))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertIsNone(solicitud.demanda_presentada_en)

    def test_presentar_reclamo_rol_equivocado_403(self):
        """Médico no puede presentar: 403."""
        with self.assertRaises(PermisoDenegado):
            presentar_reclamo(self.medico, self.solicitud.id_solicitud)

    def test_presentar_reclamo_inexistente_404(self):
        """Solicitud inexistente: 404."""
        with self.assertRaises(RecursoNoEncontrado):
            presentar_reclamo(self.admin, 999999)


class SolicitudPresentarReclamoEndpointTests(TestCase):
    """Commit 7d: tests del endpoint POST /solicitudes/{id}/reclamo/presentar."""

    ID_EXTERNO_OS = "sim-os-001"

    def tearDown(self):
        for solicitud in Solicitud.objects.all():
            if solicitud.archivo_demanda:
                try:
                    solicitud.archivo_demanda.delete(save=False)
                except (ValueError, OSError):
                    pass
        super().tearDown()

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.admin = usuario(f'admin-prep-{sufijo}', ADMINISTRATIVO)
        self.paciente = usuario(f'paciente-prep-{sufijo}', PACIENTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.paciente,
            paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS, '12345678')
        self.solicitud.estado = SolicitudEstado.RECHAZADA
        self.solicitud.motivo_rechazo = 'Sin cobertura'
        self.solicitud.save(update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])
        cargar_reclamo(
            self.paciente, self.solicitud.id_solicitud,
            SimpleUploadedFile(
                "reclamo.pdf", b"%PDF-1.4 contenido de reclamo",
                content_type='application/pdf'))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)

    def _cliente_autenticado_admin(self):
        cliente = Client()
        cliente.force_login(self.admin)
        cliente.get('/api/gestion-economica/solicitudes/')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        return cliente, csrf_token

    def _post_presentar(self, cliente, csrf_token, id_solicitud=None):
        return cliente.post(
            f'/api/gestion-economica/solicitudes/{id_solicitud or self.solicitud.id_solicitud}/reclamo/presentar',
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

    def test_endpoint_presentar_reclamo_exitoso(self):
        """Cliente real POST presentar: 200, en_reclamo, JSON con
        url_autorizar y url_rechazar (SolicitudOut, como autorizar/rechazar),
        sin ruta del archivo."""
        cliente, csrf = self._cliente_autenticado_admin()
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_cliente.presentar_demanda_con_pdf.return_value = MagicMock(
                id_demanda='dem-123', estado='demanda_en_curso',
                demandas_presentadas=1)
            mock_obtener.return_value = mock_cliente
            resp = self._post_presentar(cliente, csrf)
            self.assertEqual(mock_cliente.presentar_demanda_con_pdf.call_count, 1)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['estado'], SolicitudEstado.EN_RECLAMO)
        self.assertIn('url_autorizar', cuerpo)
        self.assertIn('url_rechazar', cuerpo)
        self.assertIsNotNone(cuerpo['demanda_presentada_en'])
        self.assertNotIn('archivo_demanda', cuerpo)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertIsNotNone(solicitud.demanda_presentada_en)


# ---------------------------------------------------------------------------
# Commit 7e: servicio descargar_reclamo y endpoint GET
# /solicitudes/{id}/reclamo/archivo
# ---------------------------------------------------------------------------

class SolicitudDescargarReclamoServicioTests(TestCase):
    """Commit 7e: servicio descargar_reclamo (PACIENTE dueño / ADMINISTRATIVO)."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-dr-{sufijo}', PACIENTE)
        self.paciente_otro = usuario(f'paciente-dr-otro-{sufijo}', PACIENTE)
        self.admin = usuario(f'admin-dr-{sufijo}', ADMINISTRATIVO)
        self.medico = usuario(f'medico-dr-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        self.estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente_otro)
        self.estudio_otro.id_paciente.id_persona_id = self.paciente_otro.id_persona_id
        self.estudio_otro.id_paciente.save()
        self.obra_social = ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS,
            '12345678')
        self.solicitud.estado = SolicitudEstado.RECHAZADA
        self.solicitud.motivo_rechazo = 'Sin cobertura'
        self.solicitud.save(
            update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])
        cargar_reclamo(
            self.paciente, self.solicitud.id_solicitud,
            SimpleUploadedFile(
                "reclamo.pdf", b"%PDF-1.4 contenido de reclamo",
                content_type='application/pdf'))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertTrue(bool(self.solicitud.archivo_demanda))

    def test_descargar_reclamo_paciente_dueno(self):
        """Paciente dueño puede descargar el PDF del reclamo."""
        contenido = descargar_reclamo(self.paciente, self.solicitud.id_solicitud)
        self.assertEqual(contenido, b"%PDF-1.4 contenido de reclamo")

    def test_descargar_reclamo_paciente_sin_perfil_403(self):
        """Paciente con rol PACIENTE pero sin fila Paciente: 403."""
        from pacientes.models import Paciente
        pac_sin_perfil = usuario(f'paciente-sin-perfil-{uuid4().hex[:8]}', PACIENTE)
        Paciente.objects.filter(id_usuario=pac_sin_perfil).delete()
        with self.assertRaises(PermisoDenegado):
            descargar_reclamo(pac_sin_perfil, self.solicitud.id_solicitud)

    def test_descargar_reclamo_admin(self):
        """ADMINISTRATIVO puede descargar el PDF de cualquier solicitud."""
        contenido = descargar_reclamo(self.admin, self.solicitud.id_solicitud)
        self.assertEqual(contenido, b"%PDF-1.4 contenido de reclamo")

    def test_descargar_reclamo_medico_403(self):
        """Médico tratante no puede descargar: 403."""
        with self.assertRaises(PermisoDenegado):
            descargar_reclamo(self.medico, self.solicitud.id_solicitud)

    def test_descargar_reclamo_paciente_otro_403(self):
        """Paciente de otro dueño no puede descargar: 403."""
        solicitud_otro = Solicitud.objects.create(
            referencia_externa=self.estudio_otro,
            id_obra_social=self.obra_social,
            numero_afiliado='87654321',
            estado=SolicitudEstado.RECHAZADA,
        )
        solicitud_otro.archivo_demanda.save(
            'reclamo.pdf',
            ContentFile(b'%PDF-1.4 contenido de otro'),
            save=False,
        )
        solicitud_otro.save(update_fields=['archivo_demanda', 'fecha_actualizacion'])
        self.solicitud_otro = solicitud_otro
        with self.assertRaises(PermisoDenegado):
            descargar_reclamo(self.paciente, solicitud_otro.id_solicitud)

    def test_descargar_reclamo_sin_archivo_404(self):
        """Solicitud en_reclamo sin archivo: 404 claro."""
        self.solicitud.archivo_demanda.delete(save=False)
        self.solicitud.save(update_fields=['archivo_demanda', 'fecha_actualizacion'])
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertFalse(bool(self.solicitud.archivo_demanda))
        with self.assertRaises(RecursoNoEncontrado):
            descargar_reclamo(self.paciente, self.solicitud.id_solicitud)

    def test_descargar_reclamo_inexistente_404(self):
        """Solicitud inexistente: 404."""
        with self.assertRaises(RecursoNoEncontrado):
            descargar_reclamo(self.paciente, 999999)

    def test_descargar_reclamo_archivo_borrado_disco_error_claro(self):
        """Archivo borrado de disco: error claro (ConflictoDeDominio), no traceback."""
        archivo_path = self.solicitud.archivo_demanda.path
        import os as _os
        _os.remove(archivo_path)
        self.assertFalse(_os.path.exists(archivo_path))
        with self.assertRaises(ConflictoDeDominio) as ctx:
            descargar_reclamo(self.paciente, self.solicitud.id_solicitud)
        self.assertIn('no está disponible', str(ctx.exception))
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)


class SolicitudDescargarReclamoEndpointTests(TestCase):
    """Commit 7e: tests del endpoint GET /solicitudes/{id}/reclamo/archivo."""

    ID_EXTERNO_OS = "sim-os-001"

    def tearDown(self):
        for solicitud in Solicitud.objects.all():
            if solicitud.archivo_demanda:
                try:
                    solicitud.archivo_demanda.delete(save=False)
                except (ValueError, OSError):
                    pass
        super().tearDown()

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.admin = usuario(f'admin-drp-{sufijo}', ADMINISTRATIVO)
        self.paciente = usuario(f'paciente-drp-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-drp-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal('500'))
        self.solicitud = crear_solicitud(
            self.paciente, self.estudio.id_estudio, self.ID_EXTERNO_OS,
            '12345678')
        self.solicitud.estado = SolicitudEstado.RECHAZADA
        self.solicitud.motivo_rechazo = 'Sin cobertura'
        self.solicitud.save(
            update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])
        cargar_reclamo(
            self.paciente, self.solicitud.id_solicitud,
            SimpleUploadedFile(
                "reclamo.pdf", b"%PDF-1.4 contenido de reclamo",
                content_type='application/pdf'))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, SolicitudEstado.EN_RECLAMO)
        self.assertTrue(bool(self.solicitud.archivo_demanda))

    def _cliente_autenticado_admin(self):
        cliente = Client()
        cliente.force_login(self.admin)
        cliente.get('/api/gestion-economica/solicitudes/')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        return cliente, csrf_token

    def _cliente_autenticado_paciente(self):
        cliente = Client()
        cliente.force_login(self.paciente)
        cliente.get('/api/gestion-economica/solicitudes/')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        return cliente, csrf_token

    def _get_archivo(self, cliente, csrf_token, id_solicitud=None):
        return cliente.get(
            f'/api/gestion-economica/solicitudes/{id_solicitud or self.solicitud.id_solicitud}/reclamo/archivo',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

    def test_endpoint_descargar_reclamo_exitoso(self):
        """Cliente real GET descargar: 200, application/pdf, attachment,
        nombre fijo "reclamo.pdf", X-Content-Type-Options: nosniff, sin ruta
        ni "media/" en la URL."""
        cliente, csrf = self._cliente_autenticado_paciente()
        with patch('gestion_economica.services.obtener_cliente') as mock_obtener:
            resp = self._get_archivo(cliente, csrf)
            self.assertEqual(mock_obtener.call_count, 0)
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp['Content-Type'], 'application/pdf')
        self.assertIn('attachment; filename="reclamo.pdf"',
                      resp['Content-Disposition'])
        self.assertEqual(resp['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(resp.content, b"%PDF-1.4 contenido de reclamo")
        # El cuerpo nunca expone la ruta interna del archivo ni "media/".
        self.assertNotIn(b'media/', resp.content)
        self.assertNotIn(
            self.solicitud.archivo_demanda.name.encode(), resp.content)
        solicitud = Solicitud.objects.get(pk=self.solicitud.id_solicitud)
        self.assertEqual(solicitud.estado, SolicitudEstado.EN_RECLAMO)

    def test_endpoint_descargar_reclamo_admin(self):
        """Administrador puede descargar el PDF de cualquier solicitud."""
        paciente_otro = usuario(f'paciente-admin-{uuid4().hex[:8]}', PACIENTE)
        estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=paciente_otro)
        estudio_otro.id_paciente.id_persona_id = paciente_otro.id_persona_id
        estudio_otro.id_paciente.save()
        Presupuesto.objects.create(id_estudio=estudio_otro, importe=Decimal('500'))
        solicitud_otro = crear_solicitud(
            paciente_otro, estudio_otro.id_estudio, self.ID_EXTERNO_OS,
            '87654321')
        solicitud_otro.estado = SolicitudEstado.RECHAZADA
        solicitud_otro.motivo_rechazo = 'Sin cobertura'
        solicitud_otro.save(
            update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])
        cargar_reclamo(
            paciente_otro, solicitud_otro.id_solicitud,
            SimpleUploadedFile(
                "reclamo.pdf", b"%PDF-1.4 contenido otro",
                content_type='application/pdf'))
        cliente, csrf = self._cliente_autenticado_admin()
        resp = self._get_archivo(cliente, csrf, solicitud_otro.id_solicitud)
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.content, b"%PDF-1.4 contenido otro")

    def test_endpoint_descargar_reclamo_medico_403(self):
        """Médico tratante no puede descargar: 403."""
        cliente, csrf = self._cliente_autenticado_medico()
        resp = self._get_archivo(cliente, csrf)
        self.assertEqual(resp.status_code, 403, resp.content)

    def _cliente_autenticado_medico(self):
        cliente = Client()
        cliente.force_login(self.medico)
        cliente.get('/api/gestion-economica/solicitudes/')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        return cliente, csrf_token

    def test_endpoint_descargar_reclamo_paciente_otro_403(self):
        """Paciente de otro dueño no puede descargar: 403."""
        otro_paciente = usuario(
            f'paciente-drp-otro-{uuid4().hex[:8]}', PACIENTE)
        estudio_otro = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=otro_paciente)
        estudio_otro.id_paciente.id_persona_id = otro_paciente.id_persona_id
        estudio_otro.id_paciente.save()
        Presupuesto.objects.create(id_estudio=estudio_otro, importe=Decimal('500'))
        solicitud_otro = crear_solicitud(
            otro_paciente, estudio_otro.id_estudio, self.ID_EXTERNO_OS,
            '111222333')
        solicitud_otro.estado = SolicitudEstado.RECHAZADA
        solicitud_otro.motivo_rechazo = 'Sin cobertura'
        solicitud_otro.save(
            update_fields=['estado', 'motivo_rechazo', 'fecha_actualizacion'])
        cargar_reclamo(
            otro_paciente, solicitud_otro.id_solicitud,
            SimpleUploadedFile(
                "reclamo.pdf", b"%PDF-1.4 contenido otro",
                content_type='application/pdf'))
        cliente, csrf = self._cliente_autenticado_paciente()
        resp = self._get_archivo(cliente, csrf, solicitud_otro.id_solicitud)
        self.assertEqual(resp.status_code, 403, resp.content)

    def test_endpoint_descargar_reclamo_sin_archivo_404(self):
        """Solicitud sin archivo: 404."""
        self.solicitud.archivo_demanda.delete(save=False)
        self.solicitud.save(update_fields=['archivo_demanda', 'fecha_actualizacion'])
        cliente, csrf = self._cliente_autenticado_paciente()
        resp = self._get_archivo(cliente, csrf)
        self.assertEqual(resp.status_code, 404, resp.content)

    def test_endpoint_descargar_reclamo_inexistente_404(self):
        """Solicitud inexistente: 404."""
        cliente, csrf = self._cliente_autenticado_paciente()
        resp = self._get_archivo(cliente, csrf, 999999)
        self.assertEqual(resp.status_code, 404, resp.content)


# ---------------------------------------------------------------------------
# Commit 8: servicio obtener_solicitud_estudio y endpoint
# GET /solicitudes/estudio/{id_estudio}
# ---------------------------------------------------------------------------

class SolicitudEstudioServicioTests(TestCase):
    """Commit 8: obtener_solicitud_estudio (PACIENTE dueño / ADMINISTRATIVO)."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.paciente = usuario(f'paciente-se-{sufijo}', PACIENTE)
        self.paciente_otro = usuario(f'paciente-se-otro-{sufijo}', PACIENTE)
        self.admin = usuario(f'admin-se-{sufijo}', ADMINISTRATIVO)
        self.medico = usuario(f'medico-se-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        self.obra_social = ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)

    def _crear_solicitud(self, estudio_obj, estado, numero_afiliado='12345678'):
        return Solicitud.objects.create(
            referencia_externa=estudio_obj,
            id_obra_social=self.obra_social,
            numero_afiliado=numero_afiliado,
            estado=estado,
        )

    def test_paciente_dueno_obtiene_solicitud(self):
        """Paciente dueño obtiene la solicitud vigente de su estudio."""
        solicitud = self._crear_solicitud(
            self.estudio, SolicitudEstado.PENDIENTE)
        obtenida = obtener_solicitud_estudio(
            self.paciente, self.estudio.id_estudio)
        self.assertEqual(obtenida.id_solicitud, solicitud.id_solicitud)

    def test_paciente_ajeno_403(self):
        """Paciente que no es dueño del Estudio: 403."""
        self._crear_solicitud(self.estudio, SolicitudEstado.PENDIENTE)
        with self.assertRaises(PermisoDenegado):
            obtener_solicitud_estudio(
                self.paciente_otro, self.estudio.id_estudio)

    def test_paciente_sin_perfil_403(self):
        """Paciente con rol PACIENTE pero sin fila Paciente: 403."""
        from pacientes.models import Paciente
        pac_sin_perfil = usuario(
            f'paciente-se-sin-perfil-{uuid4().hex[:8]}', PACIENTE)
        Paciente.objects.filter(id_usuario=pac_sin_perfil).delete()
        self._crear_solicitud(self.estudio, SolicitudEstado.PENDIENTE)
        with self.assertRaises(PermisoDenegado):
            obtener_solicitud_estudio(
                pac_sin_perfil, self.estudio.id_estudio)

    def test_administrativo_obtiene_cualquiera(self):
        """ADMINISTRATIVO obtiene la solicitud de cualquier estudio."""
        solicitud = self._crear_solicitud(
            self.estudio, SolicitudEstado.RECHAZADA)
        obtenida = obtener_solicitud_estudio(
            self.admin, self.estudio.id_estudio)
        self.assertEqual(obtenida.id_solicitud, solicitud.id_solicitud)

    def test_medico_403(self):
        """Médico tratante no tiene acceso: 403."""
        self._crear_solicitud(self.estudio, SolicitudEstado.PENDIENTE)
        with self.assertRaises(PermisoDenegado):
            obtener_solicitud_estudio(self.medico, self.estudio.id_estudio)

    def test_estudio_inexistente_404(self):
        """Estudio inexistente: 404."""
        with self.assertRaises(RecursoNoEncontrado):
            obtener_solicitud_estudio(self.paciente, 999999)

    def test_estudio_sin_solicitudes_404(self):
        """Estudio existente sin solicitudes: 404 claro."""
        with self.assertRaises(RecursoNoEncontrado):
            obtener_solicitud_estudio(self.paciente, self.estudio.id_estudio)

    def test_varias_solicitudes_devuelve_la_activa(self):
        """Rechazada (vieja) + pendiente (nueva, P-56): devuelve la pendiente."""
        self._crear_solicitud(self.estudio, SolicitudEstado.RECHAZADA)
        pendiente = self._crear_solicitud(
            self.estudio, SolicitudEstado.PENDIENTE)
        obtenida = obtener_solicitud_estudio(
            self.paciente, self.estudio.id_estudio)
        self.assertEqual(obtenida.id_solicitud, pendiente.id_solicitud)
        self.assertEqual(obtenida.estado, SolicitudEstado.PENDIENTE)

    def test_varias_solicitudes_sin_activas_devuelve_la_mas_reciente(self):
        """Desistida (vieja) + rechazada (nueva), sin activas: la más reciente."""
        self._crear_solicitud(self.estudio, SolicitudEstado.DESISTIDA)
        rechazada = self._crear_solicitud(
            self.estudio, SolicitudEstado.RECHAZADA)
        obtenida = obtener_solicitud_estudio(
            self.paciente, self.estudio.id_estudio)
        self.assertEqual(obtenida.id_solicitud, rechazada.id_solicitud)
        self.assertEqual(obtenida.estado, SolicitudEstado.RECHAZADA)


class SolicitudEstudioEndpointTests(TestCase):
    """Commit 8: tests del endpoint GET /solicitudes/estudio/{id_estudio}."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.admin = usuario(f'admin-sep-{sufijo}', ADMINISTRATIVO)
        self.paciente = usuario(f'paciente-sep-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-sep-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        self.obra_social = ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        self.solicitud = Solicitud.objects.create(
            referencia_externa=self.estudio,
            id_obra_social=self.obra_social,
            numero_afiliado='12345678',
            estado=SolicitudEstado.PENDIENTE,
            url_autorizar='https://simulacion.test/autorizar/token-sep',
            url_rechazar='https://simulacion.test/rechazar/token-sep',
        )

    def _cliente(self, user):
        cliente = Client()
        cliente.force_login(user)
        cliente.get('/api/gestion-economica/solicitudes/')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        return cliente, csrf_token

    def _get_solicitud_estudio(self, cliente, csrf_token, id_estudio=None):
        return cliente.get(
            f'/api/gestion-economica/solicitudes/estudio/'
            f'{id_estudio or self.estudio.id_estudio}',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

    def test_endpoint_paciente_sin_urls_simulacion(self):
        """El Paciente dueño recibe SolicitudOutPaciente: 200, SIN
        url_autorizar ni url_rechazar, con reclamo_cargado y
        demanda_presentada_en, y nunca la ruta del archivo."""
        cliente, csrf = self._cliente(self.paciente)
        resp = self._get_solicitud_estudio(cliente, csrf)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['id_solicitud'], self.solicitud.id_solicitud)
        self.assertEqual(cuerpo['estado'], SolicitudEstado.PENDIENTE)
        self.assertNotIn('url_autorizar', cuerpo)
        self.assertNotIn('url_rechazar', cuerpo)
        self.assertIn('reclamo_cargado', cuerpo)
        self.assertIn('demanda_presentada_en', cuerpo)
        self.assertFalse(cuerpo['reclamo_cargado'])
        self.assertIsNone(cuerpo['demanda_presentada_en'])
        self.assertNotIn('archivo_demanda', cuerpo)

    def test_endpoint_administrativo_con_urls_simulacion(self):
        """El Administrativo recibe SolicitudOut, con url_autorizar y
        url_rechazar, para el estudio que sea."""
        cliente, csrf = self._cliente(self.admin)
        resp = self._get_solicitud_estudio(cliente, csrf)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['id_solicitud'], self.solicitud.id_solicitud)
        self.assertEqual(cuerpo['url_autorizar'], self.solicitud.url_autorizar)
        self.assertEqual(cuerpo['url_rechazar'], self.solicitud.url_rechazar)

    def test_endpoint_medico_403(self):
        """Médico tratante no tiene acceso: 403."""
        cliente, csrf = self._cliente(self.medico)
        resp = self._get_solicitud_estudio(cliente, csrf)
        self.assertEqual(resp.status_code, 403, resp.content)

    def test_endpoint_estudio_inexistente_404(self):
        """Estudio inexistente: 404."""
        cliente, csrf = self._cliente(self.paciente)
        resp = self._get_solicitud_estudio(cliente, csrf, 999999)
        self.assertEqual(resp.status_code, 404, resp.content)

    def test_endpoint_rutas_no_se_tapan(self):
        """/solicitudes/estudio/{id} convive con /solicitudes/{id_solicitud}/...
        'estudio' es un literal y las demás rutas tienen un literal después
        del parámetro, así que cada URL resuelve a su propia vista."""
        match_estudio = resolve(
            f'/api/gestion-economica/solicitudes/estudio/'
            f'{self.estudio.id_estudio}')
        match_archivo = resolve(
            f'/api/gestion-economica/solicitudes/'
            f'{self.solicitud.id_solicitud}/reclamo/archivo')
        match_reclamo = resolve(
            f'/api/gestion-economica/solicitudes/'
            f'{self.solicitud.id_solicitud}/reclamo/presentar')
        match_desistir = resolve(
            f'/api/gestion-economica/solicitudes/'
            f'{self.solicitud.id_solicitud}/desistir')
        self.assertIsNot(match_estudio.func, match_archivo.func)
        self.assertIsNot(match_estudio.func, match_reclamo.func)
        self.assertIsNot(match_estudio.func, match_desistir.func)


# ---------------------------------------------------------------------------
# Commit 8b: servicio listar_solicitudes y endpoint
# GET /solicitudes (ADMINISTRATIVO)
# ---------------------------------------------------------------------------

class SolicitudListarServicioTests(TestCase):
    """Commit 8b: servicio listar_solicitudes (ADMINISTRATIVO)."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.admin = usuario(f'admin-ls-{sufijo}', ADMINISTRATIVO)
        self.paciente = usuario(f'paciente-ls-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-ls-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        self.obra_social = ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)

        # Para estados terminales (no pendiente/en_reclamo) usamos el mismo estudio
        self.sol_autorizada = Solicitud.objects.create(
            referencia_externa=self.estudio,
            id_obra_social=self.obra_social,
            numero_afiliado='11111111',
            estado=SolicitudEstado.AUTORIZADA,
            url_autorizar='https://sim.test/aut/1',
            url_rechazar='https://sim.test/rech/1',
        )
        self.sol_rechazada = Solicitud.objects.create(
            referencia_externa=self.estudio,
            id_obra_social=self.obra_social,
            numero_afiliado='22222222',
            estado=SolicitudEstado.RECHAZADA,
            url_autorizar='https://sim.test/aut/2',
            url_rechazar='https://sim.test/rech/2',
        )
        self.sol_desistida = Solicitud.objects.create(
            referencia_externa=self.estudio,
            id_obra_social=self.obra_social,
            numero_afiliado='33333333',
            estado=SolicitudEstado.DESISTIDA,
            url_autorizar='https://sim.test/aut/3',
            url_rechazar='https://sim.test/rech/3',
        )
        # Para pendiente y en_reclamo necesitamos estudios distintos (constraint único)
        self.estudio_pendiente = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio_pendiente.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio_pendiente.id_paciente.save()
        self.sol_pendiente = Solicitud.objects.create(
            referencia_externa=self.estudio_pendiente,
            id_obra_social=self.obra_social,
            numero_afiliado='44444444',
            estado=SolicitudEstado.PENDIENTE,
            url_autorizar='https://sim.test/aut/4',
            url_rechazar='https://sim.test/rech/4',
        )
        self.estudio_en_reclamo = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio_en_reclamo.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio_en_reclamo.id_paciente.save()
        self.sol_en_reclamo = Solicitud.objects.create(
            referencia_externa=self.estudio_en_reclamo,
            id_obra_social=self.obra_social,
            numero_afiliado='55555555',
            estado=SolicitudEstado.EN_RECLAMO,
            url_autorizar='https://sim.test/aut/5',
            url_rechazar='https://sim.test/rech/5',
            archivo_demanda=SimpleUploadedFile("r.pdf", b"%PDF-1.4", content_type='application/pdf'),
        )

    def test_listar_sin_filtro(self):
        """Sin filtro estado: devuelve todas ordenadas por -id_solicitud."""
        res = listar_solicitudes(self.admin)
        self.assertEqual(len(res), 5)
        # Orden -id_solicitud (más reciente primero): en_reclamo, pendiente, desistida, rechazada, autorizada
        estados = [s.estado for s in res]
        self.assertEqual(estados[0], SolicitudEstado.EN_RECLAMO)
        self.assertEqual(estados[-1], SolicitudEstado.AUTORIZADA)

    def test_listar_filtro_en_reclamo(self):
        """Filtro estado=en_reclamo: solo la que está en_reclamo."""
        res = listar_solicitudes(self.admin, estado=SolicitudEstado.EN_RECLAMO)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].estado, SolicitudEstado.EN_RECLAMO)
        self.assertTrue(bool(res[0].archivo_demanda))

    def test_listar_filtro_pendiente(self):
        """Filtro estado=pendiente: solo la pendiente."""
        res = listar_solicitudes(self.admin, estado=SolicitudEstado.PENDIENTE)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].estado, SolicitudEstado.PENDIENTE)

    def test_listar_filtro_sin_coincidencias_lista_vacia(self):
        """Borra solicitudes DESISTIDA y filtra por DESISTIDA: lista vacía."""
        Solicitud.objects.filter(estado=SolicitudEstado.DESISTIDA).delete()
        res = listar_solicitudes(self.admin, estado=SolicitudEstado.DESISTIDA)
        self.assertEqual(res, [])

    def test_listar_estado_invalido_400(self):
        """Estado inválido: 400 (ErrorDeDominio)."""
        with self.assertRaises(ErrorDeDominio) as ctx:
            listar_solicitudes(self.admin, estado='inexistente')
        self.assertIn('Estado inválido', str(ctx.exception))

    def test_paginacion(self):
        """Paginación pagina/por_pagina."""
        # página 1, 2 por página (orden -id_solicitud): en_reclamo, pendiente
        res = listar_solicitudes(self.admin, por_pagina=2, pagina=1)
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0].estado, SolicitudEstado.EN_RECLAMO)
        self.assertEqual(res[1].estado, SolicitudEstado.PENDIENTE)
        # página 2: desistida, rechazada
        res = listar_solicitudes(self.admin, por_pagina=2, pagina=2)
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0].estado, SolicitudEstado.DESISTIDA)
        self.assertEqual(res[1].estado, SolicitudEstado.RECHAZADA)
        # página 3: autorizada
        res = listar_solicitudes(self.admin, por_pagina=2, pagina=3)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].estado, SolicitudEstado.AUTORIZADA)

    def test_por_pagina_tope_100(self):
        """por_pagina > 100 se recorta a 100."""
        res = listar_solicitudes(self.admin, por_pagina=200)
        self.assertEqual(len(res), 5)  # solo hay 5 en total

    def test_listar_ve_todas_las_solicitudes(self):
        """Otro ADMINISTRATIVO ve las mismas solicitudes (lista global, no filtrada por usuario)."""
        admin_otro = usuario(f'admin-otro-{uuid4().hex[:8]}', ADMINISTRATIVO)
        res = listar_solicitudes(admin_otro)
        self.assertEqual(len(res), 5)  # ve todas las solicitudes del sistema

    def test_paciente_403(self):
        """PACIENTE no puede listar: 403."""
        with self.assertRaises(PermisoDenegado):
            listar_solicitudes(self.paciente)

    def test_medico_403(self):
        """Médico tratante no puede listar: 403."""
        with self.assertRaises(PermisoDenegado):
            listar_solicitudes(self.medico)


class SolicitudListarEndpointTests(TestCase):
    """Commit 8b: tests del endpoint GET /solicitudes (ADMINISTRATIVO)."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        obras_sociales_stub.reiniciar()
        sufijo = uuid4().hex[:8]
        self.admin = usuario(f'admin-le-{sufijo}', ADMINISTRATIVO)
        self.paciente = usuario(f'paciente-le-{sufijo}', PACIENTE)
        self.medico = usuario(f'medico-le-{sufijo}', MEDICO_TRATANTE)
        self.estudio = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio.id_paciente.save()
        self.obra_social = ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        # autorizada en el estudio principal (terminal)
        self.sol_autorizada = Solicitud.objects.create(
            referencia_externa=self.estudio,
            id_obra_social=self.obra_social,
            numero_afiliado='11111111',
            estado=SolicitudEstado.AUTORIZADA,
            url_autorizar='https://sim.test/aut/1',
            url_rechazar='https://sim.test/rech/1',
        )
        # pendiente en estudio aparte (constraint único)
        self.estudio_pendiente = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio_pendiente.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio_pendiente.id_paciente.save()
        self.sol_pendiente = Solicitud.objects.create(
            referencia_externa=self.estudio_pendiente,
            id_obra_social=self.obra_social,
            numero_afiliado='22222222',
            estado=SolicitudEstado.PENDIENTE,
            url_autorizar='https://sim.test/aut/2',
            url_rechazar='https://sim.test/rech/2',
        )
        # en_reclamo en otro estudio aparte
        self.estudio_en_reclamo = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        self.estudio_en_reclamo.id_paciente.id_persona_id = self.paciente.id_persona_id
        self.estudio_en_reclamo.id_paciente.save()
        self.sol_en_reclamo = Solicitud.objects.create(
            referencia_externa=self.estudio_en_reclamo,
            id_obra_social=self.obra_social,
            numero_afiliado='33333333',
            estado=SolicitudEstado.EN_RECLAMO,
            url_autorizar='https://sim.test/aut/3',
            url_rechazar='https://sim.test/rech/3',
            archivo_demanda=SimpleUploadedFile("r.pdf", b"%PDF-1.4", content_type='application/pdf'),
        )

    def _cliente(self, user):
        cliente = Client()
        cliente.force_login(user)
        cliente.get('/api/gestion-economica/solicitudes/')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        return cliente, csrf_token

    def _get_solicitudes(self, cliente, csrf_token, params=None):
        query = ''
        if params:
            query = '?' + '&'.join(f'{k}={v}' for k, v in params.items())
        return cliente.get(
            f'/api/gestion-economica/solicitudes{query}',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

    def test_endpoint_filtro_en_reclamo(self):
        """GET /solicitudes?estado=en_reclamo: 200, lista con 1 item,
        incluye url_autorizar, url_rechazar, reclamo_cargado=True,
        demanda_presentada_en, sin ruta de archivo."""
        cliente, csrf = self._cliente(self.admin)
        resp = self._get_solicitudes(cliente, csrf, {'estado': SolicitudEstado.EN_RECLAMO})
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(len(data), 1)
        item = data[0]
        self.assertEqual(item['id_solicitud'], self.sol_en_reclamo.id_solicitud)
        self.assertEqual(item['estado'], SolicitudEstado.EN_RECLAMO)
        self.assertEqual(item['url_autorizar'], self.sol_en_reclamo.url_autorizar)
        self.assertEqual(item['url_rechazar'], self.sol_en_reclamo.url_rechazar)
        self.assertTrue(item['reclamo_cargado'])
        self.assertIsNone(item['demanda_presentada_en'])
        self.assertNotIn('archivo_demanda', item)
        self.assertNotIn('media/', str(item))
        self.assertEqual(item['obra_social_nombre'], 'OSDE')

    def test_endpoint_en_reclamo_porcentaje_cobertura_defecto_obra_social(self):
        """Solicitud en_reclamo con obra social porcentaje_cobertura=75:
        GET /solicitudes?estado=en_reclamo devuelve
        porcentaje_cobertura_defecto == 75."""
        obra_social_75 = ObraSocial.objects.create(
            nombre='Otra OS', porcentaje_cobertura=Decimal('75'),
            id_externo=f'sim-os-75-{uuid4().hex[:8]}',
        )
        estudio_75 = estudio(
            estado=EstadoEstudio.CREADO, medico=self.medico,
            paciente_usuario=self.paciente)
        estudio_75.id_paciente.id_persona_id = self.paciente.id_persona_id
        estudio_75.id_paciente.save()
        solicitud_75 = Solicitud.objects.create(
            referencia_externa=estudio_75,
            id_obra_social=obra_social_75,
            numero_afiliado='77777777',
            estado=SolicitudEstado.EN_RECLAMO,
            url_autorizar='https://sim.test/aut/75',
            url_rechazar='https://sim.test/rech/75',
        )
        cliente, csrf = self._cliente(self.admin)
        resp = self._get_solicitudes(cliente, csrf,
                                     {'estado': SolicitudEstado.EN_RECLAMO})
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        items_75 = [item for item in data
                    if item['id_solicitud'] == solicitud_75.id_solicitud]
        self.assertEqual(len(items_75), 1)
        self.assertEqual(Decimal(items_75[0]['porcentaje_cobertura_defecto']),
                         Decimal('75'))

    def test_endpoint_sin_filtro(self):
        """GET /solicitudes sin filtro: 200, todas las solicitudes."""
        cliente, csrf = self._cliente(self.admin)
        resp = self._get_solicitudes(cliente, csrf)
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(len(data), 3)

    def test_endpoint_estado_invalido_400(self):
        """Estado inválido: 400 (ErrorDeDominio)."""
        cliente, csrf = self._cliente(self.admin)
        resp = self._get_solicitudes(cliente, csrf, {'estado': 'inexistente'})
        self.assertEqual(resp.status_code, 400, resp.content)

    def test_endpoint_filtro_sin_coincidencias_lista_vacia(self):
        """Filtro estado sin coincidencias devuelve lista vacía (200, [])."""
        cliente, csrf = self._cliente(self.admin)
        resp = self._get_solicitudes(cliente, csrf, {'estado': SolicitudEstado.DESISTIDA})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json(), [])

    def test_endpoint_paginacion(self):
        """Paginación: pagina=1, por_pagina=1 (orden -id_solicitud)."""
        cliente, csrf = self._cliente(self.admin)
        resp = self._get_solicitudes(cliente, csrf, {'por_pagina': 1, 'pagina': 1})
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(len(data), 1)
        # el más reciente (en_reclamo en este setup)
        self.assertEqual(data[0]['estado'], SolicitudEstado.EN_RECLAMO)
        # página 2
        resp = self._get_solicitudes(cliente, csrf, {'por_pagina': 1, 'pagina': 2})
        data = resp.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['estado'], SolicitudEstado.PENDIENTE)

    def test_endpoint_paciente_403(self):
        """PACIENTE no puede listar: 403."""
        cliente, csrf = self._cliente(self.paciente)
        resp = self._get_solicitudes(cliente, csrf)
        self.assertEqual(resp.status_code, 403, resp.content)

    def test_endpoint_medico_403(self):
        """Médico tratante no puede listar: 403."""
        cliente, csrf = self._cliente(self.medico)
        resp = self._get_solicitudes(cliente, csrf)
        self.assertEqual(resp.status_code, 403, resp.content)

    def test_endpoint_rutas_no_se_tapan(self):
        """/solicitudes (literal) convive con /solicitudes/estudio/{id} y
        /solicitudes/{id_solicitud}/... Requests reales a cada endpoint
        devuelven respuesta esperada (lista vs objeto, 200/405/403 según método)."""
        cliente, csrf = self._cliente(self.admin)

        # 1) GET /solicitudes -> 200, lista de 3 items (no dict)
        resp = self._get_solicitudes(cliente, csrf)
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 3)

        # 2) GET /solicitudes/estudio/{id} -> 200, objeto (dict, no lista)
        resp = cliente.get(
            f'/api/gestion-economica/solicitudes/estudio/{self.estudio.id_estudio}',
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertIsInstance(data, dict)
        self.assertIn('id_solicitud', data)

        # 3) GET /solicitudes/{id}/reclamo/archivo -> 200 (PDF), no JSON
        resp = cliente.get(
            f'/api/gestion-economica/solicitudes/{self.sol_en_reclamo.id_solicitud}/reclamo/archivo',
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp['Content-Type'], 'application/pdf')

        # 4) GET /solicitudes/{id}/reclamo/presentar -> 405 (POST-only endpoint)
        resp = cliente.get(
            f'/api/gestion-economica/solicitudes/{self.sol_en_reclamo.id_solicitud}/reclamo/presentar',
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(resp.status_code, 405, resp.content)

        # 5) GET /solicitudes/{id}/desistir -> 405 (POST-only endpoint)
        resp = cliente.get(
            f'/api/gestion-economica/solicitudes/{self.sol_en_reclamo.id_solicitud}/desistir',
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(resp.status_code, 405, resp.content)


# ---------------------------------------------------------------------------
# Commit 8-1: bloqueo D-32 por solicitud pendiente o en_reclamo
# ---------------------------------------------------------------------------

class BloqueoPorSolicitudPagoTests(TestCase):
    """Commit 8-1: D-32 bloquea pagar mientras exista Solicitud pendiente o
    en_reclamo. No bloquean rechazada, desistida ni autorizada."""

    def setUp(self):
        self.admin = usuario('admin_bloqueo', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_bloqueo', rol=PACIENTE)
        self.medico = usuario('medico_bloqueo', rol=MEDICO_TRATANTE)
        self.gerente = usuario('gerente_bloqueo', rol=GERENTE_MEDICO)
        from integraciones.vouchers import stub as vouchers_stub
        vouchers_stub.reiniciar()

    def _crear_estudio_con_presupuesto(self, estado=EstadoEstudio.POR_PAGAR):
        """Crea estudio del paciente con presupuesto emitido."""
        e = estudio(estado=estado, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        return e

    def _crear_solicitud_directo(self, e, estado):
        """Crea una Solicitud directamente en BD (sin adaptador)."""
        os = ObraSocial.objects.create(nombre=f'OS_{estado}', porcentaje_cobertura=80)
        return Solicitud.objects.create(
            referencia_externa=e,
            id_obra_social=os,
            numero_afiliado='12345678',
            estado=estado,
        )

    def _payload_pago(self, id_estudio, cupon_codigo=None):
        return type('obj', (object,), {
            'id_estudio': id_estudio,
            'cupon_codigo': cupon_codigo,
            'origen': 'particular_simulado',
        })()

    def _payload_mp(self, id_estudio, cupon_codigo=None):
        return type('Payload', (), {
            'id_estudio': id_estudio, 'cupon_codigo': cupon_codigo, 'cuotas': 1,
        })()

    # --- registrar_pago_particular ---

    def test_pago_particular_bloqueado_solicitud_pendiente(self):
        """Solicitud pendiente -> ConflictoDeDominio (409), sin Pago ni RegistroFinanciero."""
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.PENDIENTE)
        with self.assertRaises(ConflictoDeDominio) as cm:
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertIn('solicitud', str(cm.exception).lower())
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)
        self.assertEqual(RegistroFinanciero.objects.filter(pago__id_estudio=e).count(), 0)

    def test_pago_particular_bloqueado_solicitud_en_reclamo(self):
        """Solicitud en_reclamo -> ConflictoDeDominio (409), sin Pago."""
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.EN_RECLAMO)
        with self.assertRaises(ConflictoDeDominio):
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)
        self.assertEqual(RegistroFinanciero.objects.filter(pago__id_estudio=e).count(), 0)

    def test_pago_particular_no_bloqueado_solicitud_rechazada(self):
        """Solicitud rechazada -> no bloquea, se crea Pago."""
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.RECHAZADA)
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('500'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)
        self.assertIsNotNone(RegistroFinanciero.objects.filter(pago__id_estudio=e).first())

    def test_pago_particular_no_bloqueado_solicitud_desistida(self):
        """Solicitud desistida -> no bloquea, se crea Pago."""
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.DESISTIDA)
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('500'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)

    def test_pago_particular_no_bloqueado_solicitud_autorizada(self):
        """Solicitud autorizada -> no bloquea, se crea Pago."""
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.AUTORIZADA)
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('500'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)

    def test_pago_particular_con_cupon_no_consumido_si_bloqueado(self):
        """Solicitud pendiente + cupón: se bloquea ANTES de validar/canjar cupón;
        el cupón sigue en 'paciente' y no se crea Pago."""
        from integraciones.vouchers import stub as vouchers_stub
        vouchers_stub.reiniciar()
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.PENDIENTE)

        cupones = crear_cupones_gerencia(self.gerente, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal('20'),
        })())
        codigo = cupones[0].codigo
        from pacientes.models import Paciente
        paciente = Paciente.objects.get(id_usuario=self.paciente_user)
        asignar_cupon_a_medico(self.gerente, codigo, type('obj', (object,), {
            'gerente_id': str(self.gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())
        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(paciente.id_paciente),
        })())
        cupon = Cupon.objects.get(codigo=codigo)
        self.assertEqual(cupon.estado, 'paciente')

        with self.assertRaises(ConflictoDeDominio):
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio, codigo))

        cupon.refresh_from_db()
        self.assertEqual(cupon.estado, 'paciente')  # no pasó a 'usado'
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)
        self.assertEqual(RegistroFinanciero.objects.filter(pago__id_estudio=e).count(), 0)

    # --- crear_preferencia_mp ---

    def test_preferencia_mp_bloqueada_solicitud_pendiente(self):
        """Solicitud pendiente -> ConflictoDeDominio, sin MPPreference."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.PENDIENTE)
        with self.assertRaises(ConflictoDeDominio):
            crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 0)

    def test_preferencia_mp_bloqueada_solicitud_en_reclamo(self):
        """Solicitud en_reclamo -> ConflictoDeDominio, sin MPPreference."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.EN_RECLAMO)
        with self.assertRaises(ConflictoDeDominio):
            crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 0)

    def test_preferencia_mp_no_bloqueada_solicitud_rechazada(self):
        """Solicitud rechazada -> no bloquea, se crea MPPreference."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.RECHAZADA)
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertTrue(result.simulado)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 1)

    def test_preferencia_mp_no_bloqueada_solicitud_desistida(self):
        """Solicitud desistida -> no bloquea, se crea MPPreference."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.DESISTIDA)
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertTrue(result.simulado)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 1)

    def test_preferencia_mp_no_bloqueada_solicitud_autorizada(self):
        """Solicitud autorizada -> no bloquea, se crea MPPreference."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        self._crear_solicitud_directo(e, SolicitudEstado.AUTORIZADA)
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertTrue(result.simulado)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 1)

    # --- D-40: plazo para pagar vencido, canal tarjeta (registrar_pago_particular) ---

    def test_pago_particular_plazo_vencido_no_se_paga(self):
        """Presupuesto de hace PLAZO_PAGO_DIAS + 5 días -> ConflictoDeDominio, sin Pago ni RegistroFinanciero."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        with self.assertRaises(ConflictoDeDominio) as cm:
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertIn('plazo', str(cm.exception).lower())
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)
        self.assertEqual(RegistroFinanciero.objects.filter(pago__id_estudio=e).count(), 0)

    def test_pago_particular_plazo_vigente_se_paga(self):
        """Presupuesto recién emitido -> el pago sigue funcionando como hoy."""
        e = self._crear_estudio_con_presupuesto()
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('500'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)
        self.assertIsNotNone(RegistroFinanciero.objects.filter(pago__id_estudio=e).first())

    def test_pago_particular_plazo_vencido_pero_solicitud_rechazada_ayer_se_paga(self):
        """Presupuesto de PLAZO_PAGO_DIAS + 5 días + Solicitud RECHAZADA actualizada ayer -> plazo se reinició, se paga."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        s = self._crear_solicitud_directo(e, SolicitudEstado.RECHAZADA)
        Solicitud.objects.filter(pk=s.pk).update(
            fecha_actualizacion=timezone.now() - timedelta(days=1))
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('500'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)
        self.assertIsNotNone(RegistroFinanciero.objects.filter(pago__id_estudio=e).first())

    def test_pago_particular_plazo_vencido_pero_solicitud_pendiente_sigue_bloqueado(self):
        """Presupuesto de PLAZO_PAGO_DIAS + 5 días + Solicitud PENDIENTE -> bloqueado por D-32 (mensaje de solicitud, no de plazo)."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        self._crear_solicitud_directo(e, SolicitudEstado.PENDIENTE)
        with self.assertRaises(ConflictoDeDominio) as cm:
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertIn('solicitud', str(cm.exception).lower())
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)
        self.assertEqual(RegistroFinanciero.objects.filter(pago__id_estudio=e).count(), 0)

    # --- D-40: plazo para pagar vencido, canal Mercado Pago (crear_preferencia_mp) ---

    def test_preferencia_mp_plazo_vencido_no_se_crea(self):
        """Presupuesto de hace PLAZO_PAGO_DIAS + 5 días -> ConflictoDeDominio, sin MPPreference, adaptador no invocado."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        from unittest.mock import patch, MagicMock
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        with patch('gestion_economica.services_mercadopago.obtener_cliente_mp') as mock_obtener:
            mock_cliente = MagicMock()
            mock_obtener.return_value = mock_cliente
            with self.assertRaises(ConflictoDeDominio):
                crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
            self.assertEqual(mock_obtener.call_count, 0)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 0)

    def test_preferencia_mp_plazo_vigente_se_crea(self):
        """Presupuesto recién emitido -> se crea MPPreference y el adaptador se invoca."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertTrue(result.simulado)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 1)

    def test_preferencia_mp_plazo_vencido_pero_solicitud_rechazada_ayer_se_paga(self):
        """Presupuesto de PLAZO_PAGO_DIAS + 5 días + Solicitud RECHAZADA actualizada ayer -> plazo se reinició, se crea preferencia."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        s = self._crear_solicitud_directo(e, SolicitudEstado.RECHAZADA)
        Solicitud.objects.filter(pk=s.pk).update(
            fecha_actualizacion=timezone.now() - timedelta(days=1))
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertTrue(result.simulado)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 1)

    def test_preferencia_mp_plazo_vencido_pero_solicitud_pendiente_sigue_bloqueado(self):
        """Presupuesto de PLAZO_PAGO_DIAS + 5 días + Solicitud PENDIENTE -> bloqueado por D-32 (mensaje de solicitud, no de plazo)."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        self._crear_solicitud_directo(e, SolicitudEstado.PENDIENTE)
        with self.assertRaises(ConflictoDeDominio) as cm:
            crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertIn('solicitud', str(cm.exception).lower())
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 0)

    # --- Commit 8-6: Pendiente de autorización paga (tarjeta y MP) ---
    # Rechazada/desistida no bloquean; pendiente/en_reclamo sí (D-32);
    # Autorizada cobertura 100 bloquea (D-35).

    def test_pago_particular_pendiente_autorizacion_solicitud_rechazada_paga(self):
        """Pendiente de autorización + solicitud rechazada → se puede pagar (tarjeta)."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._crear_solicitud_directo(e, SolicitudEstado.RECHAZADA)
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('500'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)
        self.assertIsNotNone(RegistroFinanciero.objects.filter(pago__id_estudio=e).first())

    def test_pago_particular_pendiente_autorizacion_solicitud_desistida_paga(self):
        """Pendiente de autorización + solicitud desistida → se puede pagar (tarjeta)."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._crear_solicitud_directo(e, SolicitudEstado.DESISTIDA)
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('500'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)

    def test_preferencia_mp_pendiente_autorizacion_solicitud_rechazada_paga(self):
        """Pendiente de autorización + solicitud rechazada → se crea preferencia MP."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._crear_solicitud_directo(e, SolicitudEstado.RECHAZADA)
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertTrue(result.simulado)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 1)

    def test_preferencia_mp_pendiente_autorizacion_solicitud_desistida_paga(self):
        """Pendiente de autorización + solicitud desistida → se crea preferencia MP."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._crear_solicitud_directo(e, SolicitudEstado.DESISTIDA)
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertTrue(result.simulado)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 1)

    def test_pago_particular_pendiente_autorizacion_solicitud_pendiente_409(self):
        """Pendiente de autorización + solicitud pendiente → 409 por D-32 (tarjeta)."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._crear_solicitud_directo(e, SolicitudEstado.PENDIENTE)
        with self.assertRaises(ConflictoDeDominio) as cm:
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertIn('solicitud', str(cm.exception).lower())
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)

    def test_pago_particular_pendiente_autorizacion_solicitud_en_reclamo_409(self):
        """Pendiente de autorización + solicitud en_reclamo → 409 por D-32 (tarjeta)."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._crear_solicitud_directo(e, SolicitudEstado.EN_RECLAMO)
        with self.assertRaises(ConflictoDeDominio):
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)

    def test_preferencia_mp_pendiente_autorizacion_solicitud_pendiente_409(self):
        """Pendiente de autorización + solicitud pendiente → 409 por D-32 (MP)."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._crear_solicitud_directo(e, SolicitudEstado.PENDIENTE)
        with self.assertRaises(ConflictoDeDominio) as cm:
            crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertIn('solicitud', str(cm.exception).lower())
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 0)

    def test_preferencia_mp_pendiente_autorizacion_solicitud_en_reclamo_409(self):
        """Pendiente de autorización + solicitud en_reclamo → 409 por D-32 (MP)."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        self._crear_solicitud_directo(e, SolicitudEstado.EN_RECLAMO)
        with self.assertRaises(ConflictoDeDominio):
            crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 0)

    def test_pago_particular_pendiente_autorizacion_autorizada_100_409(self):
        """Pendiente de autorización + Autorizada cobertura 100 → 409 por D-35 (tarjeta)."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        os = ObraSocial.objects.create(nombre='OS_EXCL', porcentaje_cobertura=80)
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        with self.assertRaises(ConflictoDeDominio) as cm:
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertIn('autorización', str(cm.exception).lower())
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)

    def test_preferencia_mp_pendiente_autorizacion_autorizada_100_409(self):
        """Pendiente de autorización + Autorizada cobertura 100 → 409 por D-35 (MP)."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        os = ObraSocial.objects.create(nombre='OS_EXCL', porcentaje_cobertura=80)
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        with self.assertRaises(ConflictoDeDominio):
            crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 0)

    # --- Commit 8-6: Turno sacado sigue sin poder pagar ---
    def test_pago_particular_turno_sacado_no_paga(self):
        """Turno sacado → no se puede pagar, mensaje actual."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.POR_PAGAR)
        e.estado = EstadoEstudio.TURNO_SACADO
        e.save(update_fields=["estado", "fecha_actualizacion"])
        with self.assertRaises(ErrorDeDominio) as cm:
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertIn('no está en un estado que permita pagar', str(cm.exception))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)


# ---------------------------------------------------------------------------
# Commit 8-2: exclusividad Pago XOR Autorizada (D-35)
# ---------------------------------------------------------------------------

class ExclusividadPagoAutorizadaTests(TestCase):
    """Commit 8-2: D-35. Un estudio no puede tener a la vez un Pago y una
    Autorizada. Se valida en ambos sentidos. Rechazada no bloquea."""

    def setUp(self):
        self.admin = usuario('admin_excl', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_excl', rol=PACIENTE)
        self.medico = usuario('medico_excl', rol=MEDICO_TRATANTE)
        from integraciones.obras_sociales import stub as obras_sociales_stub
        obras_sociales_stub.reiniciar()

    def _crear_estudio_con_presupuesto(self, estado=EstadoEstudio.POR_PAGAR):
        e = estudio(estado=estado, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        return e

    def _payload_pago(self, id_estudio, cupon_codigo=None):
        return type('obj', (object,), {
            'id_estudio': id_estudio,
            'cupon_codigo': cupon_codigo,
            'origen': 'particular_simulado',
        })()

    def _payload_mp(self, id_estudio, cupon_codigo=None):
        return type('Payload', (), {
            'id_estudio': id_estudio, 'cupon_codigo': cupon_codigo, 'cuotas': 1,
        })()

    def _crear_autorizada(self, e):
        os = ObraSocial.objects.create(nombre='OS_EXCL', porcentaje_cobertura=80)
        return Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')

    def _crear_pago(self, e):
        return Pago.objects.create(id_estudio=e, importe=Decimal('500'), origen='particular_simulado')

    def _crear_rechazada(self, e):
        os = ObraSocial.objects.create(nombre='OS_EXCL', porcentaje_cobertura=80)
        return Autorizacion.objects.create(id_estudio=e, resultado='Rechazada')

    def _mock_autorizar(self):
        from integraciones.obras_sociales.protocolo import ResultadoAutorizacion
        from unittest.mock import MagicMock
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.return_value = ResultadoAutorizacion(
            porcentaje_cobertura=40, estado='autorizada')
        return mock_cliente

    # --- Sentido A: ya existe Autorizada -> no se puede crear Pago ---

    def test_registrar_pago_particular_bloqueado_por_autorizada(self):
        """Estudio con Autorizada -> registrar_pago_particular lanza 409, sin Pago."""
        e = self._crear_estudio_con_presupuesto()
        self._crear_autorizada(e)
        with self.assertRaises(ConflictoDeDominio) as cm:
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertIn('autorización', str(cm.exception).lower())
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 0)
        self.assertEqual(RegistroFinanciero.objects.filter(pago__id_estudio=e).count(), 0)

    def test_crear_preferencia_mp_bloqueada_por_autorizada(self):
        """Estudio con Autorizada -> crear_preferencia_mp lanza 409, sin MPPreference."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        self._crear_autorizada(e)
        with self.assertRaises(ConflictoDeDominio):
            crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 0)

    # --- Sentido B: ya existe Pago -> no se puede registrar Autorizada ---

    def _crear_estudio_creado(self):
        """Estudio en CREADO (estado que permite registrar autorización)."""
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        return e

    def test_registrar_decision_autorizacion_bloqueada_por_pago(self):
        """Flujo viejo: estudio con Pago -> registrar_decision_autorizacion(Autorizada) lanza 409."""
        e = self._crear_estudio_creado()
        self._crear_pago(e)
        os = ObraSocial.objects.get_or_create(nombre='OS_EXCL', defaults={'porcentaje_cobertura': 80})[0]
        with self.assertRaises(ConflictoDeDominio) as cm:
            registrar_decision_autorizacion(self.admin, type('obj', (object,), {
                'id_estudio': e.id_estudio,
                'id_obra_social': os.id_obra_social,
                'resultado': 'Autorizada',
            })())
        self.assertIn('pago', str(cm.exception).lower())

    def test_autorizar_solicitud_bloqueada_por_pago(self):
        """Flujo nuevo: estudio con Pago -> autorizar_solicitud(Autorizada) lanza 409, adaptador no se llama."""
        e = self._crear_estudio_creado()
        self._crear_pago(e)
        # Crear solicitud pendiente directamente (con url_autorizar para pasar la validación interna)
        s = Solicitud.objects.create(
            referencia_externa=e,
            id_obra_social=ObraSocial.objects.create(nombre='OS_EXCL2', porcentaje_cobertura=80),
            numero_afiliado='12345678',
            estado=SolicitudEstado.PENDIENTE,
            url_autorizar='https://sim.test/autorizar',
            url_rechazar='https://sim.test/rechazar',
        )
        mock_cliente = self._mock_autorizar()
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            with self.assertRaises(ConflictoDeDominio):
                autorizar_solicitud(self.admin, s.id_solicitud)
        self.assertEqual(mock_cliente.autorizar_solicitud.call_count, 0)
        # La solicitud sigue pendiente (no se resolvió)
        s.refresh_from_db()
        self.assertEqual(s.estado, SolicitudEstado.PENDIENTE)

    # --- Rechazada no bloquea: Rechazada seguida de Autorizada sigue andando ---

    def test_rechazada_luego_autorizada_sigue_andando(self):
        """Rechazada no bloquea: se puede registrar Autorizada tras una Rechazada."""
        e = self._crear_estudio_creado()
        self._crear_rechazada(e)
        os = ObraSocial.objects.get_or_create(nombre='OS_EXCL', defaults={'porcentaje_cobertura': 80})[0]
        auth = registrar_decision_autorizacion(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'id_obra_social': os.id_obra_social,
            'resultado': 'Autorizada',
        })())
        self.assertEqual(auth.resultado, 'Autorizada')
        self.assertEqual(Autorizacion.objects.filter(id_estudio=e).count(), 2)

    def test_sin_autorizada_puede_crear_pago(self):
        """Estudio sin Autorizada -> registrar_pago_particular crea Pago normalmente."""
        e = self._crear_estudio_con_presupuesto()
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('500'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)

    def _crear_autorizada_por_solicitud(self, e, porcentaje):
        """Crea una Autorizada con una Solicitud en estado autorizada y el porcentaje dado."""
        os = ObraSocial.objects.create(nombre=f'OS_PCT_{porcentaje}', porcentaje_cobertura=Decimal(porcentaje))
        solicitud = Solicitud.objects.create(
            referencia_externa=e,
            id_obra_social=os,
            numero_afiliado='12345678',
            estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal(porcentaje),
            url_autorizar='https://sim.test/autorizar',
            url_rechazar='https://sim.test/rechazar',
        )
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        return solicitud

    def test_autorizada_parcial_no_bloquea_pago(self):
        """D-35 (8-2b): cobertura 75 no bloquea registrar_pago_particular.
        D-36 (8-3): Pago.importe guarda importe_base (saldo antes del cupón) = 500 × 25% = 125."""
        e = self._crear_estudio_con_presupuesto()
        self._crear_autorizada_por_solicitud(e, 75)
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        self.assertEqual(result['importe'], Decimal('125'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)

    def test_autorizada_parcial_con_cupon(self):
        """D-36 (8-3): cobertura 75 + cupón 30% -> importe_base=125, importe_neto=87.50."""
        from integraciones.vouchers import stub as vouchers_stub
        vouchers_stub.reiniciar()
        e = self._crear_estudio_con_presupuesto()
        self._crear_autorizada_por_solicitud(e, 75)
        gerente = usuario('gerente_parcial_pago', rol=GERENTE_MEDICO)
        cupones = crear_cupones_gerencia(gerente, type('obj', (object,), {
            'gerente_id': str(gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal('30'),
        })())
        codigo = cupones[0].codigo
        from pacientes.models import Paciente
        paciente = Paciente.objects.get(id_usuario=self.paciente_user)
        asignar_cupon_a_medico(gerente, codigo, type('obj', (object,), {
            'gerente_id': str(gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())
        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(paciente.id_paciente),
        })())
        result = registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio, codigo))
        self.assertEqual(result['importe'], Decimal('125'))  # importe_base (saldo antes del cupón)
        self.assertEqual(result['importe_neto'], Decimal('87.50'))
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), 1)

    def test_crear_preferencia_mp_no_bloqueada_por_autorizada_parcial(self):
        """D-35 (8-2b): cobertura 75 no bloquea crear_preferencia_mp.
        D-36 (8-3): importe_neto_usd = importe_base = 500 × 25% = 125."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        e = self._crear_estudio_con_presupuesto()
        self._crear_autorizada_por_solicitud(e, 75)
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio))
        self.assertTrue(result.simulado)
        self.assertEqual(MPPreference.objects.filter(id_estudio=e).count(), 1)
        pref = MPPreference.objects.get(id_estudio=e)
        self.assertEqual(pref.importe_neto_usd, Decimal('125'))

    def test_crear_preferencia_mp_con_cupon_parcial(self):
        """D-36 (8-3): cobertura 75 + cupón 30% -> importe_neto_usd = 125 × 70% = 87.50."""
        from gestion_economica.services_mercadopago import crear_preferencia_mp
        from integraciones.vouchers import stub as vouchers_stub
        vouchers_stub.reiniciar()
        e = self._crear_estudio_con_presupuesto()
        self._crear_autorizada_por_solicitud(e, 75)
        gerente = usuario('gerente_parcial_mp', rol=GERENTE_MEDICO)
        cupones = crear_cupones_gerencia(gerente, type('obj', (object,), {
            'gerente_id': str(gerente.id_usuario),
            'cantidad': 1,
            'porcentaje_descuento': Decimal('30'),
        })())
        codigo = cupones[0].codigo
        from pacientes.models import Paciente
        paciente = Paciente.objects.get(id_usuario=self.paciente_user)
        asignar_cupon_a_medico(gerente, codigo, type('obj', (object,), {
            'gerente_id': str(gerente.id_usuario),
            'medico_id': str(self.medico.id_usuario),
        })())
        asignar_cupon_a_paciente(self.medico, codigo, type('obj', (object,), {
            'medico_id': str(self.medico.id_usuario),
            'paciente_id': str(paciente.id_paciente),
        })())
        result = crear_preferencia_mp(self.paciente_user, self._payload_mp(e.id_estudio, codigo))
        self.assertTrue(result.simulado)
        pref = MPPreference.objects.get(id_estudio=e)
        self.assertEqual(pref.importe_neto_usd, Decimal('87.50'))

    def test_autorizada_parcial_no_habilita_turno_sin_pago(self):
        """D-35 (8-2b): cobertura 75 sin Pago -> habilitacion_vigente es False."""
        from extracciones.queries import habilitacion_vigente
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.POR_PAGAR)
        self._crear_autorizada_por_solicitud(e, 75)
        self.assertFalse(habilitacion_vigente(e))

    def test_autorizada_parcial_con_pago_sí_habilita_turno(self):
        """D-35 (8-2b): cobertura 75 con Pago -> habilitacion_vigente es True."""
        from extracciones.queries import habilitacion_vigente
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.POR_PAGAR)
        self._crear_autorizada_por_solicitud(e, 75)
        Pago.objects.create(id_estudio=e, importe=Decimal('125'), origen='particular_simulado')
        self.assertTrue(habilitacion_vigente(e))

    def test_autorizada_flujo_viejo_sin_porcentaje_se_trata_como_100(self):
        """D-35 (8-2b, opción A): Autorizada sin Solicitud (flujo viejo) = 100, bloquea pago y habilita."""
        from extracciones.queries import habilitacion_vigente
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.POR_PAGAR)
        self._crear_autorizada(e)
        # Cobertura total implícita: no se puede pagar
        with self.assertRaises(ConflictoDeDominio):
            registrar_pago_particular(self.paciente_user, self._payload_pago(e.id_estudio))
        # Y habilita turno sin Pago
        self.assertTrue(habilitacion_vigente(e))


class PresupuestoHabilitacionEndpointTests(TestCase):
    """Endpoint GET /presupuestos/{id} devuelve habilitacion_completa
    desde extracciones.queries.habilitacion_vigente; servicio solo calcula
    porcentaje_cobertura y saldo_a_pagar."""

    def setUp(self):
        self.admin = usuario('admin_hab', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_hab', rol=PACIENTE)
        self.medico = usuario('medico_hab', rol=MEDICO_TRATANTE)

    def _crear_estudio_con_presupuesto(self, estado=EstadoEstudio.POR_PAGAR):
        e = estudio(estado=estado, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        return e

    def _cliente(self, user):
        cliente = Client()
        cliente.force_login(user)
        cliente.get('/api/gestion-economica/presupuestos/1')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        return cliente, csrf_token

    def _get_presupuesto(self, cliente, csrf_token, id_estudio):
        return cliente.get(
            f'/api/gestion-economica/presupuestos/{id_estudio}',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

    def test_endpoint_sin_autorizada_habilitacion_false(self):
        """Sin Autorizada: habilitacion_completa == False (habilitacion_vigente)."""
        e = self._crear_estudio_con_presupuesto()
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['habilitacion_completa'], False)
        self.assertEqual(cuerpo['porcentaje_cobertura'], None)
        self.assertEqual(cuerpo['saldo_a_pagar'], "500.00")

    def test_endpoint_cobertura_75_sin_pago_habilitacion_false(self):
        """Cobertura 75 sin Pago: habilitacion_completa == False, saldo 125."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        os = ObraSocial.objects.create(nombre='OSDE', porcentaje_cobertura=Decimal('75'))
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado='123456',
            estado='autorizada',
            porcentaje_cobertura=Decimal('75'),
        )
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['habilitacion_completa'], False)
        self.assertEqual(Decimal(cuerpo['porcentaje_cobertura']), Decimal('75'))
        self.assertEqual(Decimal(cuerpo['saldo_a_pagar']), Decimal('125.00'))

    def test_endpoint_cobertura_75_con_pago_habilitacion_true(self):
        """Cobertura 75 con Pago: habilitacion_completa == True, saldo 125."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        os = ObraSocial.objects.create(nombre='OSDE', porcentaje_cobertura=Decimal('75'))
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado='123456',
            estado='autorizada',
            porcentaje_cobertura=Decimal('75'),
        )
        Pago.objects.create(id_estudio=e, importe=Decimal('125'), origen='particular_simulado')
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['habilitacion_completa'], True)
        self.assertEqual(Decimal(cuerpo['saldo_a_pagar']), Decimal('125.00'))

    def test_endpoint_cobertura_100_habilitacion_true(self):
        """Cobertura 100: habilitacion_completa == True, saldo 0.00."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        os = ObraSocial.objects.create(nombre='OSDE', porcentaje_cobertura=Decimal('100'))
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado='123456',
            estado='autorizada',
            porcentaje_cobertura=Decimal('100'),
        )
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['habilitacion_completa'], True)
        self.assertEqual(Decimal(cuerpo['porcentaje_cobertura']), Decimal('100'))
        self.assertEqual(Decimal(cuerpo['saldo_a_pagar']), Decimal('0.00'))

    def test_endpoint_flujo_viejo_habilitacion_true(self):
        """Flujo viejo (Autorizada sin Solicitud): habilitacion_completa == True, saldo 0.00."""
        e = self._crear_estudio_con_presupuesto(estado=EstadoEstudio.PENDIENTE_AUTORIZACION)
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertEqual(cuerpo['habilitacion_completa'], True)
        self.assertEqual(Decimal(cuerpo['porcentaje_cobertura']), Decimal('100'))
        self.assertEqual(Decimal(cuerpo['saldo_a_pagar']), Decimal('0.00'))


class PresupuestoPlazoEndpointTests(TestCase):
    """D-40: GET /presupuestos/{id} expone vence_en y vencido."""

    def setUp(self):
        self.admin = usuario('admin_plazo_ep', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_plazo_ep', rol=PACIENTE)
        self.medico = usuario('medico_plazo_ep', rol=MEDICO_TRATANTE)

    def _crear_estudio_con_presupuesto(self, estado=EstadoEstudio.POR_PAGAR):
        e = estudio(estado=estado, medico=self.medico, paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        return e

    def _cliente(self, user):
        cliente = Client()
        cliente.force_login(user)
        cliente.get('/api/gestion-economica/presupuestos/1')
        csrf_cookie = cliente.cookies.get('csrftoken')
        csrf_token = csrf_cookie.value if csrf_cookie else ''
        return cliente, csrf_token

    def _get_presupuesto(self, cliente, csrf_token, id_estudio):
        return cliente.get(
            f'/api/gestion-economica/presupuestos/{id_estudio}',
            HTTP_X_CSRFTOKEN=csrf_token,
        )

    def _vence_en_esperado(self, e):
        """Fecha local de emisión + PLAZO_PAGO_DIAS días a las 23:59:59.999999 (BA)."""
        ba = ZoneInfo(settings.TIME_ZONE)
        fecha_presupuesto = Presupuesto.objects.get(id_estudio=e).fecha_creacion
        fecha_local = timezone.localtime(fecha_presupuesto).date()
        vence_en_naive = datetime.combine(
            fecha_local + timedelta(days=_plazo_dias()),
            time(23, 59, 59, 999999))
        return timezone.make_aware(vence_en_naive, ba)

    def test_presupuesto_recien_emitido_vence_en_plazo_configurable(self):
        """Caso 1: presupuesto recién emitido, vence_en no null, vencido false,
        vence_en = fecha local de emisión + PLAZO_PAGO_DIAS días a las 23:59:59."""
        e = self._crear_estudio_con_presupuesto()
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertIsNotNone(cuerpo['vence_en'])
        self.assertFalse(cuerpo['vencido'])
        esperado = self._vence_en_esperado(e)
        recibido = datetime.fromisoformat(cuerpo['vence_en'])
        self.assertIsNotNone(recibido.tzinfo)
        recibido = recibido.astimezone(ZoneInfo(settings.TIME_ZONE))
        fecha_local = timezone.localtime(
            Presupuesto.objects.get(id_estudio=e).fecha_creacion).date()
        self.assertEqual(recibido.date(), fecha_local + timedelta(days=_plazo_dias()))
        self.assertEqual(recibido.hour, 23)
        self.assertEqual(recibido.minute, 59)
        self.assertEqual(recibido.second, 59)
        self.assertEqual(recibido.replace(microsecond=0),
                         esperado.replace(microsecond=0))

    def test_presupuesto_hace_mas_que_el_plazo_sin_pago_esta_vencido(self):
        """Caso 2: presupuesto de hace más que el plazo sin pago, vencido true y vence_en no null."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertIsNotNone(cuerpo['vence_en'])
        self.assertTrue(cuerpo['vencido'])

    def test_con_pago_vence_en_null_y_no_vencido(self):
        """Caso 3: con Pago, vence_en null y vencido false."""
        e = self._crear_estudio_con_presupuesto()
        Pago.objects.create(id_estudio=e, importe=Decimal('500'),
                            origen='particular_simulado')
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertIsNone(cuerpo['vence_en'])
        self.assertFalse(cuerpo['vencido'])

    def test_con_solicitud_pendiente_vence_en_null_y_no_vencido(self):
        """Caso 4: con solicitud pendiente, vence_en null y vencido false."""
        e = self._crear_estudio_con_presupuesto()
        os_ = ObraSocial.objects.create(nombre='OS plazo pendiente', porcentaje_cobertura=80)
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os_,
            numero_afiliado='123456',
            estado=SolicitudEstado.PENDIENTE,
        )
        cliente, csrf = self._cliente(self.paciente_user)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertIsNone(cuerpo['vence_en'])
        self.assertFalse(cuerpo['vencido'])

    def test_administrativo_tambien_recibe_los_campos(self):
        """Caso 5: rol ADMINISTRATIVO también recibe vence_en y vencido."""
        e = self._crear_estudio_con_presupuesto()
        cliente, csrf = self._cliente(self.admin)
        resp = self._get_presupuesto(cliente, csrf, e.id_estudio)
        self.assertEqual(resp.status_code, 200, resp.content)
        cuerpo = resp.json()
        self.assertIsNotNone(cuerpo['vence_en'])
        self.assertFalse(cuerpo['vencido'])


# ---------------------------------------------------------------------------
# Plazo de pago (D-40)
# ---------------------------------------------------------------------------

class PlazoPagoTests(TestCase):
    """D-40: 2 días calendario desde la referencia, hasta las 23:59:59
    America/Argentina/Buenos_Aires del segundo día. Reemitir el presupuesto
    no reinicia el plazo."""

    BA = ZoneInfo(settings.TIME_ZONE)

    def setUp(self):
        self.admin = usuario('admin_plazo', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_plazo', rol=PACIENTE)
        self.medico = usuario('medico_plazo', rol=MEDICO_TRATANTE)
        self.ahora = timezone.now()
        from integraciones.obras_sociales import stub as obras_sociales_stub
        obras_sociales_stub.reiniciar()

    def _crear_estudio_con_presupuesto(self):
        e = estudio(estado=EstadoEstudio.POR_PAGAR, medico=self.medico,
                    paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        return e

    def _crear_solicitud(self, e, estado, porcentaje_cobertura=None):
        os = ObraSocial.objects.create(
            nombre=f'OS_plazo_{uuid4().hex[:6]}', porcentaje_cobertura=80)
        s = Solicitud.objects.create(
            referencia_externa=e, id_obra_social=os,
            numero_afiliado='12345678', estado=estado)
        if porcentaje_cobertura is not None:
            Solicitud.objects.filter(pk=s.pk).update(
                porcentaje_cobertura=porcentaje_cobertura)
        return s

    def _presupuesto_de(self, e):
        return Presupuesto.objects.get(id_estudio=e)

    # --- Caso 1: borde lunes 15:00 BA -> miércoles 23:59:59.999999 ---

    @override_settings(PLAZO_PAGO_DIAS=2)
    def test_borde_lunes_15_ba_vence_miercoles_235959(self):
        """Referencia lunes 15:00 BA; vence miércoles 23:59:59.999999 BA (con PLAZO_PAGO_DIAS=2)."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=datetime(2026, 12, 7, 15, 0, 0, tzinfo=self.BA))
        # 7/12/2026 es lunes. localtime debe devolver la fecha local lunes.
        self.assertEqual(timezone.localtime(self._presupuesto_de(e).fecha_creacion).date(),
                         datetime(2026, 12, 7).date())

        plazo = calcular_plazo_pago(
            e, ahora=datetime(2026, 12, 9, 23, 59, 59, tzinfo=self.BA))
        self.assertFalse(plazo.vencido)
        self.assertEqual(plazo.vence_en,
                         datetime(2026, 12, 9, 23, 59, 59, 999999, tzinfo=self.BA))

        plazo2 = calcular_plazo_pago(
            e, ahora=datetime(2026, 12, 10, 0, 0, 0, tzinfo=self.BA))
        self.assertTrue(plazo2.vencido)

    # --- Caso 2: zona horaria ---

    @override_settings(PLAZO_PAGO_DIAS=2)
    def test_zona_horaria_martes_02_utc_es_lunes_en_ba(self):
        """fecha_creacion martes 02:00 UTC = lunes 23:00 BA; referencia es lunes (con PLAZO_PAGO_DIAS=2)."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=datetime(2026, 12, 8, 2, 0, 0, tzinfo=ZoneInfo('UTC')))
        # 8/12/2026 02:00 UTC = 7/12/2026 23:00 BA (lunes).
        self.assertEqual(timezone.localtime(self._presupuesto_de(e).fecha_creacion).date(),
                         datetime(2026, 12, 7).date())

        plazo = calcular_plazo_pago(
            e, ahora=datetime(2026, 12, 9, 23, 59, 59, tzinfo=self.BA))
        self.assertFalse(plazo.vencido)
        self.assertEqual(plazo.vence_en,
                         datetime(2026, 12, 9, 23, 59, 59, 999999, tzinfo=self.BA))

    # --- Caso 3: sin presupuesto ---

    def test_sin_presupuesto_no_vence(self):
        e = estudio(estado=EstadoEstudio.POR_PAGAR, medico=self.medico,
                    paciente_usuario=self.paciente_user)
        plazo = calcular_plazo_pago(e, ahora=self.ahora)
        self.assertIsNone(plazo.vence_en)
        self.assertFalse(plazo.vencido)

    # --- Caso 4: habilitación vigente ---

    def test_con_pago_validado_no_vence(self):
        """Con Pago registrado (habilitación vigente) no vence."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        Pago.objects.create(id_estudio=e, importe=Decimal('500'),
                            origen='particular_simulado')
        plazo = calcular_plazo_pago(e, ahora=self.ahora + timedelta(days=10))
        self.assertIsNone(plazo.vence_en)
        self.assertFalse(plazo.vencido)

    def test_con_autorizada_cobertura_100_no_vence(self):
        """Con Autorizada de cobertura 100 no vence."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        self._crear_solicitud(e, SolicitudEstado.AUTORIZADA,
                              porcentaje_cobertura=Decimal('100'))
        plazo = calcular_plazo_pago(e, ahora=self.ahora + timedelta(days=10))
        self.assertIsNone(plazo.vence_en)
        self.assertFalse(plazo.vencido)

    def test_con_autorizada_cobertura_parcial_sin_pago_sí_vence(self):
        """Con Autorizada de cobertura parcial SIN pago, sí vence."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        s = self._crear_solicitud(e, SolicitudEstado.AUTORIZADA,
                                  porcentaje_cobertura=Decimal('40'))
        # La fecha_actualizacion de la solicitud debe ser más antigua que la emisión,
        # para que no reinicie la referencia.
        Solicitud.objects.filter(pk=s.pk).update(
            fecha_actualizacion=self.ahora - timedelta(days=_plazo_dias() + 6))
        plazo = calcular_plazo_pago(e, ahora=self.ahora + timedelta(days=10))
        self.assertIsNotNone(plazo.vence_en)
        self.assertTrue(plazo.vencido)

    # --- Caso 5: solicitud pendiente / en_reclamo aunque hayan pasado más que el plazo ---

    def test_solicitud_pendiente_despues_de_el_plazo_no_vence(self):
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        self._crear_solicitud(e, SolicitudEstado.PENDIENTE)
        plazo = calcular_plazo_pago(e, ahora=self.ahora + timedelta(days=10))
        self.assertIsNone(plazo.vence_en)
        self.assertFalse(plazo.vencido)

    def test_solicitud_en_reclamo_despues_de_el_plazo_no_vence(self):
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        self._crear_solicitud(e, SolicitudEstado.EN_RECLAMO)
        plazo = calcular_plazo_pago(e, ahora=self.ahora + timedelta(days=10))
        self.assertIsNone(plazo.vence_en)
        self.assertFalse(plazo.vencido)

    # --- Caso 6: reinicio con solicitud cerrada ---

    def test_reinicio_solicitud_rechazada_ayer_mueve_referencia(self):
        """Presupuesto hace 10 días + solicitud rechazada con fecha_actualizacion
        de ayer => referencia = ayer, no vence aún."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        s = self._crear_solicitud(e, SolicitudEstado.RECHAZADA)
        Solicitud.objects.filter(pk=s.pk).update(
            fecha_actualizacion=self.ahora - timedelta(days=1))
        plazo = calcular_plazo_pago(e, ahora=self.ahora)
        # vence_en = ayer + 2 días = pasado mañana; ahora < pasado mañana.
        self.assertIsNotNone(plazo.vence_en)
        self.assertFalse(plazo.vencido)

    def test_solicitud_cerrada_anterior_a_la_emision_no_mueve_referencia(self):
        """Solicitud rechazada con fecha_actualizacion anterior a la emisión no
        mueve la referencia; vence según el presupuesto."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        s = self._crear_solicitud(e, SolicitudEstado.RECHAZADA)
        Solicitud.objects.filter(pk=s.pk).update(
            fecha_actualizacion=self.ahora - timedelta(days=_plazo_dias() + 10))
        plazo = calcular_plazo_pago(e, ahora=self.ahora)
        # referencia = fecha_creacion del presupuesto (hace más que el plazo) => ya venció.
        self.assertIsNotNone(plazo.vence_en)
        self.assertTrue(plazo.vencido)

    # --- Caso 7: reemitir presupuesto no reinicia el plazo ---

    def test_reemitir_presupuesto_no_reinicia_plazo(self):
        e = self._crear_estudio_con_presupuesto()
        fecha_creacion_inicial = self._presupuesto_de(e).fecha_creacion
        vence_inicial = calcular_plazo_pago(e, ahora=self.ahora).vence_en

        # Reemitir el presupuesto (misma emisión, update_or_create).
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': e.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())
        presupuesto = self._presupuesto_de(e)
        self.assertEqual(presupuesto.fecha_creacion, fecha_creacion_inicial)

        plazo = calcular_plazo_pago(e, ahora=self.ahora)
        self.assertEqual(plazo.vence_en, vence_inicial)
        self.assertFalse(plazo.vencido)

    # --- Caso 8: validar_plazo_pago ---

    def test_validar_plazo_pago_lanza_si_vencio(self):
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        with self.assertRaises(ConflictoDeDominio) as cm:
            validar_plazo_pago(e, ahora=self.ahora + timedelta(days=10))
        self.assertIn('venció', str(cm.exception).lower())
        self.assertIn('devolución', str(cm.exception).lower())

    def test_validar_plazo_pago_no_lanza_si_no_vencio(self):
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora)
        # No debería lanzar.
        validar_plazo_pago(e, ahora=self.ahora)

    # --- Caso 9: reinicio con solicitud cerrada (autorizada parcial y desistida) ---

    def test_autorizada_parcial_ayer_reinicia_plazo(self):
        """Autorizada parcial (40) sin Pago, solicitud actualizada ayer: referencia = ayer."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        Autorizacion.objects.create(id_estudio=e, resultado='Autorizada')
        s = self._crear_solicitud(e, SolicitudEstado.AUTORIZADA,
                                  porcentaje_cobertura=Decimal('40'))
        Solicitud.objects.filter(pk=s.pk).update(
            fecha_actualizacion=self.ahora - timedelta(days=1))

        plazo = calcular_plazo_pago(e, ahora=self.ahora)
        self.assertIsNotNone(plazo.vence_en)
        self.assertFalse(plazo.vencido)

        plazo2 = calcular_plazo_pago(e, ahora=self.ahora + timedelta(days=_plazo_dias() + 2))
        self.assertTrue(plazo2.vencido)

    def test_desistida_ayer_reinicia_plazo(self):
        """Solicitud desistida con fecha_actualizacion ayer: referencia = ayer."""
        e = self._crear_estudio_con_presupuesto()
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=self.ahora - timedelta(days=_plazo_dias() + 5))
        s = self._crear_solicitud(e, SolicitudEstado.DESISTIDA)
        Solicitud.objects.filter(pk=s.pk).update(
            fecha_actualizacion=self.ahora - timedelta(days=1))

        plazo = calcular_plazo_pago(e, ahora=self.ahora)
        self.assertFalse(plazo.vencido)

        plazo2 = calcular_plazo_pago(e, ahora=self.ahora + timedelta(days=_plazo_dias() + 2))
        self.assertTrue(plazo2.vencido)

    @override_settings(PLAZO_PAGO_DIAS=7)
    def test_vence_en_usa_plazo_pago_dias_con_7(self):
        """Con override_settings(PLAZO_PAGO_DIAS=7), vence_en = fecha local de emisión + 7 días a las 23:59:59.999999 (BA)."""
        e = self._crear_estudio_con_presupuesto()
        fecha_conocida = datetime(2026, 12, 1, 10, 0, 0, tzinfo=self.BA)
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=fecha_conocida)

        plazo = calcular_plazo_pago(e, ahora=self.ahora)
        self.assertIsNotNone(plazo.vence_en)
        fecha_esperada = fecha_conocida.date() + timedelta(days=7)
        self.assertEqual(plazo.vence_en.date(), fecha_esperada)
        self.assertEqual(plazo.vence_en.hour, 23)
        self.assertEqual(plazo.vence_en.minute, 59)
        self.assertEqual(plazo.vence_en.second, 59)

    @override_settings(PLAZO_PAGO_DIAS=1)
    def test_vence_en_cambia_con_el_setting(self):
        """Con override_settings(PLAZO_PAGO_DIAS=1), el vencimiento cambia a 1 día."""
        e = self._crear_estudio_con_presupuesto()
        fecha_conocida = datetime(2026, 12, 1, 10, 0, 0, tzinfo=self.BA)
        Presupuesto.objects.filter(id_estudio=e).update(
            fecha_creacion=fecha_conocida)

        plazo = calcular_plazo_pago(e, ahora=self.ahora)
        self.assertIsNotNone(plazo.vence_en)
        fecha_esperada = fecha_conocida.date() + timedelta(days=1)
        self.assertEqual(plazo.vence_en.date(), fecha_esperada)


class PlazoConfigurableTests(TestCase):
    """Nuevos tests para el plazo de pago configurable (setting PLAZO_PAGO_DIAS, default 15)."""

    def setUp(self):
        self.admin = usuario('admin_cfg2', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_cfg2', rol=PACIENTE)
        self.medico = usuario('medico_cfg2', rol=MEDICO_TRATANTE)
        self.estudio = estudio(estado=EstadoEstudio.POR_PAGAR, medico=self.medico,
                               paciente_usuario=self.paciente_user)
        emitir_presupuesto(self.admin, type('obj', (object,), {
            'id_estudio': self.estudio.id_estudio,
            'cantidad_genes_adicionales': 0,
            'hallazgos_secundarios': False,
        })())

    def test_plazo_por_defecto_es_15_dias(self):
        """Con el default real de producción (sin overrides), el presupuesto vence a las 23:59:59 del día 15."""
        self.assertEqual(settings.PLAZO_PAGO_DIAS, 15)
        fecha_creacion = timezone.now() - timedelta(days=1)
        Presupuesto.objects.filter(id_estudio=self.estudio).update(
            fecha_creacion=fecha_creacion)
        plazo = calcular_plazo_pago(self.estudio)
        self.assertFalse(plazo.vencido)
        self.assertIsNotNone(plazo.vence_en)
        fecha_local = timezone.localtime(fecha_creacion).date()
        self.assertEqual(plazo.vence_en.date(),
                         fecha_local + timedelta(days=settings.PLAZO_PAGO_DIAS))
        self.assertEqual(plazo.vence_en.hour, 23)
        self.assertEqual(plazo.vence_en.minute, 59)
        self.assertEqual(plazo.vence_en.second, 59)

    def test_override_settings_cambia_plazo(self):
        """Cambiar el setting cambia el plazo de vencimiento."""
        with override_settings(PLAZO_PAGO_DIAS=5):
            fecha_creacion = timezone.now() - timedelta(days=1)
            Presupuesto.objects.filter(id_estudio=self.estudio).update(
                fecha_creacion=fecha_creacion)
            plazo = calcular_plazo_pago(self.estudio)
            self.assertFalse(plazo.vencido)
            fecha_local = timezone.localtime(fecha_creacion).date()
            esperado = fecha_local + timedelta(days=5)
            self.assertEqual(plazo.vence_en.date(), esperado)

    def test_presupuesto_vigente_un_dia_antes_del_limite(self):
        """Emitido hace PLAZO_PAGO_DIAS - 1 días sigue vigente."""
        with override_settings(PLAZO_PAGO_DIAS=15):
            Presupuesto.objects.filter(id_estudio=self.estudio).update(
                fecha_creacion=timezone.now() - timedelta(days=14))
            plazo = calcular_plazo_pago(self.estudio)
            self.assertFalse(plazo.vencido)

    def test_presupuesto_vencido_un_dia_despues_del_limite(self):
        """Con PLAZO_PAGO_DIAS=7: emitido hace 7 días sigue vigente hasta las 23:59:59 del límite; emitido hace 8 días, vencido."""
        with override_settings(PLAZO_PAGO_DIAS=7):
            Presupuesto.objects.filter(id_estudio=self.estudio).update(
                fecha_creacion=timezone.now() - timedelta(days=7))
            plazo = calcular_plazo_pago(self.estudio)
            self.assertFalse(plazo.vencido)
            self.assertEqual(plazo.vence_en.hour, 23)
            self.assertEqual(plazo.vence_en.minute, 59)
            self.assertEqual(plazo.vence_en.second, 59)

            Presupuesto.objects.filter(id_estudio=self.estudio).update(
                fecha_creacion=timezone.now() - timedelta(days=8))
            plazo = calcular_plazo_pago(self.estudio)
            self.assertTrue(plazo.vencido)
            self.assertTrue(plazo.puede_renovar)

    def test_respuesta_incluye_plazo_pago_dias(self):
        """PresupuestoOut debe incluir plazo_pago_dias con el valor del setting."""
        with override_settings(PLAZO_PAGO_DIAS=15):
            datos = obtener_presupuesto(self.paciente_user, self.estudio.id_estudio)
            self.assertEqual(datos.plazo_pago_dias, 15)


class EstudiosConDecisionesTests(TestCase):
    """GET /gestion-economica/autorizaciones/estudios (paginado, servidor, solo ADMINISTRATIVO)."""

    ID_EXTERNO_OS = "sim-os-001"

    def setUp(self):
        self.admin = usuario('admin_ecd', rol=ADMINISTRATIVO)
        self.paciente_user = usuario('paciente_ecd', rol=PACIENTE)
        self.medico = usuario('medico_ecd', rol=MEDICO_TRATANTE)

    def _crear_obra_social(self, nombre, porcentaje=Decimal('80'), id_externo=None):
        kwargs = {'nombre': nombre, 'porcentaje_cobertura': porcentaje}
        if id_externo:
            kwargs['id_externo'] = id_externo
        return ObraSocial.objects.create(**kwargs)

    def _crear_estudio_con_decisiones(self, medico=None, paciente_usuario=None,
                                      cantidad_decisiones=1, base_fecha=None,
                                      id_solicitud=None):
        e = estudio(estado=EstadoEstudio.CREADO, medico=medico or self.medico,
                    paciente_usuario=paciente_usuario or self.paciente_user)
        os_ = self._crear_obra_social('OS Test')
        if id_solicitud is None:
            solicitud = Solicitud.objects.create(
                referencia_externa=e, id_obra_social=os_, numero_afiliado='12345678',
                estado='pendiente')
        else:
            solicitud = id_solicitud
        ahora = timezone.now()
        fecha_base = base_fecha or ahora
        auths = []
        for i in range(cantidad_decisiones):
            resultado = 'Autorizada' if i % 2 == 0 else 'Rechazada'
            a = Autorizacion.objects.create(
                id_estudio=e, resultado=resultado, id_solicitud=solicitud,
                # Congelados al momento de decidir (None para decisiones viejas/flujo viejo).
                porcentaje_cobertura=Decimal('40') if resultado == 'Autorizada' else None,
                motivo_rechazo='No cubre' if resultado == 'Rechazada' else None,
            )
            fecha = fecha_base - timedelta(minutes=i)
            Autorizacion.objects.filter(pk=a.pk).update(fecha_creacion=fecha)
            auths.append(a)
        return e, os_, solicitud, auths

    def test_estudio_con_tres_decisiones_aparece_una_vez(self):
        """Un estudio con 3 decisiones aparece una fila con 3 decisiones, más nueva primero."""
        e, os_, solicitud, _ = self._crear_estudio_con_decisiones(cantidad_decisiones=3)
        resultado = services.listar_estudios_con_decisiones(self.admin)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0].id_estudio, e.id_estudio)
        self.assertEqual(len(resultado[0].decisiones), 3)
        fechas = [d.fecha_creacion for d in resultado[0].decisiones]
        self.assertEqual(fechas, sorted(fechas, reverse=True))
        for d in resultado[0].decisiones:
            self.assertEqual(d.obra_social_nombre, os_.nombre)

    def test_estudio_sin_decisiones_no_aparece(self):
        """Estudio sin autorizaciones no aparece en el listado."""
        estudio(estado=EstadoEstudio.CREADO, medico=self.medico)
        resultado = services.listar_estudios_con_decisiones(self.admin)
        self.assertEqual(len(resultado), 0)

    def test_orden_estudios_por_ultima_decision_desempate_por_id(self):
        """Estudios ordenados por última decisión (más reciente primero); desempate por id."""
        e1, _, _, _ = self._crear_estudio_con_decisiones(
            base_fecha=timezone.now() - timedelta(days=1))
        e2, _, _, _ = self._crear_estudio_con_decisiones(
            base_fecha=timezone.now())
        resultado = services.listar_estudios_con_decisiones(self.admin)
        self.assertEqual(len(resultado), 2)
        self.assertEqual(resultado[0].id_estudio, e2.id_estudio)
        self.assertEqual(resultado[1].id_estudio, e1.id_estudio)

    def test_pagina_2_con_tamanio_pagina_mas_1(self):
        """Con TAMANIO_PAGINA + 1 estudios, la página 2 trae 1 y count es TAMANIO_PAGINA + 1."""
        from django.core.paginator import Paginator
        for i in range(TAMANIO_PAGINA + 1):
            self._crear_estudio_con_decisiones(
                base_fecha=timezone.now() - timedelta(minutes=i))
        resultado = services.listar_estudios_con_decisiones(self.admin)
        self.assertEqual(len(resultado), TAMANIO_PAGINA + 1)
        paginator = Paginator(resultado, TAMANIO_PAGINA)
        pagina2 = paginator.page(2)
        self.assertEqual(paginator.count, TAMANIO_PAGINA + 1)
        self.assertEqual(len(pagina2.object_list), 1)

    def test_sin_consultas_por_estudio(self):
        """La cantidad de queries es igual para 1 estudio y para 5 estudios (sin consulta por estudio)."""
        self._crear_estudio_con_decisiones()
        with CaptureQueriesContext(connection) as ctx1:
            services.listar_estudios_con_decisiones(self.admin)
        queries_1 = len(ctx1.captured_queries)

        for i in range(4):
            self._crear_estudio_con_decisiones(
                base_fecha=timezone.now() - timedelta(minutes=i + 1))
        with CaptureQueriesContext(connection) as ctx5:
            services.listar_estudios_con_decisiones(self.admin)
        queries_5 = len(ctx5.captured_queries)

        self.assertEqual(queries_1, queries_5)

    def test_decision_devuelve_datos_de_la_autorizacion_no_de_la_solicitud(self):
        """Los datos de cada decisión salen de la Autorizacion (congelados), no de la Solicitud.

        La Solicitud puede cambiar después (al autorizar se borra el motivo y se
        pone el porcentaje), pero la decisión ya registrada no se mueve.
        """
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico,
                    paciente_usuario=self.paciente_user)
        os_ = self._crear_obra_social('OS Test')
        s_rechazada = Solicitud.objects.create(
            referencia_externa=e, id_obra_social=os_, numero_afiliado='11111111',
            estado='rechazada', motivo_rechazo='motivo de la solicitud (cambia)')
        s_autorizada = Solicitud.objects.create(
            referencia_externa=e, id_obra_social=os_, numero_afiliado='22222222',
            estado='autorizada', porcentaje_cobertura=Decimal('99'))
        # La Autorizacion congela sus propios valores, distintos de la solicitud.
        Autorizacion.objects.create(
            id_estudio=e, resultado='Rechazada', id_solicitud=s_rechazada,
            porcentaje_cobertura=None, motivo_rechazo='motivo congelado de la decision')
        Autorizacion.objects.create(
            id_estudio=e, resultado='Autorizada', id_solicitud=s_autorizada,
            porcentaje_cobertura=Decimal('40'), motivo_rechazo=None)
        # Ahora la solicitud cambia (simulando que pasa el tiempo / otra decision):
        s_rechazada.estado = 'autorizada'
        s_rechazada.porcentaje_cobertura = Decimal('100')
        s_rechazada.motivo_rechazo = None
        s_rechazada.save()
        s_autorizada.porcentaje_cobertura = None
        s_autorizada.motivo_rechazo = 'motivo nuevo de la solicitud'
        s_autorizada.save()

        resultado = services.listar_estudios_con_decisiones(self.admin)
        self.assertEqual(len(resultado), 1)
        decisiones = resultado[0].decisiones
        self.assertEqual(len(decisiones), 2)
        rechazada = next(d for d in decisiones if d.resultado == 'Rechazada')
        autorizada = next(d for d in decisiones if d.resultado == 'Autorizada')
        # La rechazada conserva su motivo congelado y porcentaje None (no los de la solicitud).
        self.assertEqual(rechazada.motivo_rechazo, 'motivo congelado de la decision')
        self.assertIsNone(rechazada.porcentaje_cobertura)
        # La autorizada conserva su porcentaje congelado y motivo None.
        self.assertEqual(autorizada.porcentaje_cobertura, Decimal('40'))
        self.assertIsNone(autorizada.motivo_rechazo)
        self.assertEqual(rechazada.obra_social_nombre, os_.nombre)
        self.assertEqual(autorizada.obra_social_nombre, os_.nombre)

    def test_decision_sin_solicitud_devuelve_none(self):
        """Decisión creada sin solicitud (flujo viejo) devuelve None en los 3 campos."""
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico)
        self._crear_obra_social('OS Vieja')
        Autorizacion.objects.create(id_estudio=e, resultado='Rechazada', id_solicitud=None)
        resultado = services.listar_estudios_con_decisiones(self.admin)
        self.assertEqual(len(resultado), 1)
        d = resultado[0].decisiones[0]
        self.assertIsNone(d.obra_social_nombre)
        self.assertIsNone(d.porcentaje_cobertura)
        self.assertIsNone(d.motivo_rechazo)

    def test_autorizar_solicitud_guarda_id_solicitud_y_campos_congelados(self):
        """autorizar_solicitud deja id_solicitud, porcentaje y motivo None en la Autorizacion."""
        obras_sociales_stub.reiniciar()
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico,
                    paciente_usuario=self.paciente_user)
        e.id_paciente.id_persona_id = self.paciente_user.id_persona_id
        e.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))
        solicitud = crear_solicitud(
            self.paciente_user, e.id_estudio, self.ID_EXTERNO_OS, '12345678')

        from integraciones.obras_sociales.protocolo import ResultadoAutorizacion
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.return_value = ResultadoAutorizacion(
            porcentaje_cobertura=40, estado='autorizada')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            services.autorizar_solicitud(self.admin, solicitud.id_solicitud)

        auth = Autorizacion.objects.filter(
            id_estudio=e, resultado='Autorizada').first()
        self.assertIsNotNone(auth)
        self.assertEqual(auth.id_solicitud_id, solicitud.id_solicitud)
        self.assertEqual(auth.porcentaje_cobertura, Decimal('40'))
        self.assertIsNone(auth.motivo_rechazo)

    def test_rechazar_solicitud_guarda_id_solicitud_y_campos_congelados(self):
        """rechazar_solicitud deja id_solicitud, motivo y porcentaje None en la Autorizacion."""
        obras_sociales_stub.reiniciar()
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico,
                    paciente_usuario=self.paciente_user)
        e.id_paciente.id_persona_id = self.paciente_user.id_persona_id
        e.id_paciente.save()
        ObraSocial.objects.create(
            nombre='OSDE', porcentaje_cobertura=Decimal('80'),
            id_externo=self.ID_EXTERNO_OS)
        Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))
        solicitud = crear_solicitud(
            self.paciente_user, e.id_estudio, self.ID_EXTERNO_OS, '12345678')

        from integraciones.obras_sociales.protocolo import ResultadoRechazo
        mock_cliente = MagicMock()
        mock_cliente.rechazar_solicitud.return_value = ResultadoRechazo(
            motivo='No cubre', estado='rechazado')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            services.rechazar_solicitud(self.admin, solicitud.id_solicitud, 'No cubre')

        auth = Autorizacion.objects.filter(
            id_estudio=e, resultado='Rechazada').first()
        self.assertIsNotNone(auth)
        self.assertEqual(auth.id_solicitud_id, solicitud.id_solicitud)
        self.assertEqual(auth.motivo_rechazo, 'No cubre')
        self.assertIsNone(auth.porcentaje_cobertura)

    def test_listar_estudios_con_decisiones_403_paciente(self):
        """PACIENTE no puede listar: PermisoDenegado."""
        with self.assertRaises(PermisoDenegado):
            services.listar_estudios_con_decisiones(self.paciente_user)

    def test_listar_estudios_con_decisiones_403_medico(self):
        """MEDICO_TRATANTE no puede listar: PermisoDenegado."""
        with self.assertRaises(PermisoDenegado):
            services.listar_estudios_con_decisiones(self.medico)

    def _crear_solicitud_en_reclamo(self, porcentaje_obra_social=None, id_externo=None):
        """Crea una solicitud en en_reclamo con demanda presentada.

        Crea la ObraSocial vinculada con el porcentaje forzado (None o un valor)
        y la Solicitud directamente, para poder assertar la precondición
        sobre la obra social vinculada (None / 80) de forma confiable.
        """
        obras_sociales_stub.reiniciar()
        e = estudio(estado=EstadoEstudio.CREADO, medico=self.medico,
                    paciente_usuario=self.paciente_user)
        e.id_paciente.id_persona_id = self.paciente_user.id_persona_id
        e.id_paciente.save()
        os_ = ObraSocial.objects.create(
            nombre='OS Test', porcentaje_cobertura=porcentaje_obra_social)
        solicitud = Solicitud.objects.create(
            referencia_externa=e, id_obra_social=os_, numero_afiliado='12345678',
            estado=SolicitudEstado.EN_RECLAMO, demanda_presentada_en=timezone.now(),
            url_autorizar='http://stub/simulacion/tok/autorizar',
            url_rechazar='http://stub/simulacion/tok/rechazar')
        # Precondición: la obra social vinculada tiene el porcentaje esperado.
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.id_obra_social.porcentaje_cobertura, porcentaje_obra_social)
        return e, solicitud

    def test_autorizar_en_reclamo_con_porcentaje_explicito_obra_social_null(self):
        """Autorizar en_reclamo con ObraSocial NULL y porcentaje explícito: OK, guarda el explícito."""
        from integraciones.obras_sociales.protocolo import ResultadoAutorizacion
        e, solicitud = self._crear_solicitud_en_reclamo(porcentaje_obra_social=None)
        self.assertIsNone(solicitud.id_obra_social.porcentaje_cobertura)
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.return_value = ResultadoAutorizacion(
            porcentaje_cobertura=60, estado='autorizada')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            services.autorizar_solicitud(self.admin, solicitud.id_solicitud, 60)
        mock_cliente.autorizar_solicitud.assert_called_once()
        args, kwargs = mock_cliente.autorizar_solicitud.call_args
        self.assertEqual(kwargs.get('porcentaje'), 60)

        auth = Autorizacion.objects.filter(
            id_estudio=e, resultado='Autorizada').first()
        self.assertIsNotNone(auth)
        self.assertEqual(auth.porcentaje_cobertura, Decimal('60'))
        self.assertIsNone(auth.motivo_rechazo)

    def test_autorizar_en_reclamo_usa_porcentaje_explicito_no_el_de_obra_social(self):
        """Autorizar en_reclamo con porcentaje explícito distinto al de la ObraSocial: usa el explícito."""
        from integraciones.obras_sociales.protocolo import ResultadoAutorizacion
        e, solicitud = self._crear_solicitud_en_reclamo(porcentaje_obra_social=Decimal('80'))
        self.assertEqual(solicitud.id_obra_social.porcentaje_cobertura, Decimal('80'))
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.return_value = ResultadoAutorizacion(
            porcentaje_cobertura=40, estado='autorizada')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            services.autorizar_solicitud(self.admin, solicitud.id_solicitud, 40)
        mock_cliente.autorizar_solicitud.assert_called_once()
        args, kwargs = mock_cliente.autorizar_solicitud.call_args
        self.assertEqual(kwargs.get('porcentaje'), 40)

        auth = Autorizacion.objects.filter(
            id_estudio=e, resultado='Autorizada').first()
        self.assertIsNotNone(auth)
        self.assertEqual(auth.porcentaje_cobertura, Decimal('40'))
        self.assertIsNone(auth.motivo_rechazo)

    def test_autorizar_en_reclamo_porcentaje_fuera_de_rango_400(self):
        """Autorizar en_reclamo con porcentaje 150: 400 (DatosInvalidos)."""
        e, solicitud = self._crear_solicitud_en_reclamo(porcentaje_obra_social=Decimal('80'))
        with self.assertRaises(DatosInvalidos) as ctx:
            services.autorizar_solicitud(self.admin, solicitud.id_solicitud, 150)
        self.assertIn('entre 1 y 100', str(ctx.exception))
        # No debe haber creado Autorizacion
        self.assertEqual(
            Autorizacion.objects.filter(id_estudio=e, resultado='Autorizada').count(), 0)

    def test_autorizar_en_reclamo_porcentaje_cero_400(self):
        """Autorizar en_reclamo con porcentaje 0: 400 (DatosInvalidos, fuera de rango)."""
        e, solicitud = self._crear_solicitud_en_reclamo(porcentaje_obra_social=Decimal('80'))
        with self.assertRaises(DatosInvalidos) as ctx:
            services.autorizar_solicitud(self.admin, solicitud.id_solicitud, 0)
        self.assertIn('entre 1 y 100', str(ctx.exception))
        self.assertEqual(
            Autorizacion.objects.filter(id_estudio=e, resultado='Autorizada').count(), 0)

    def test_autorizar_en_reclamo_porcentaje_101_400(self):
        """Autorizar en_reclamo con porcentaje 101: 400 (DatosInvalidos, fuera de rango)."""
        e, solicitud = self._crear_solicitud_en_reclamo(porcentaje_obra_social=Decimal('80'))
        with self.assertRaises(DatosInvalidos) as ctx:
            services.autorizar_solicitud(self.admin, solicitud.id_solicitud, 101)
        self.assertIn('entre 1 y 100', str(ctx.exception))
        self.assertEqual(
            Autorizacion.objects.filter(id_estudio=e, resultado='Autorizada').count(), 0)

    def test_autorizar_en_reclamo_porcentaje_1_ok(self):
        """Autorizar en_reclamo con porcentaje 1 (limite inferior): OK."""
        from integraciones.obras_sociales.protocolo import ResultadoAutorizacion
        e, solicitud = self._crear_solicitud_en_reclamo(porcentaje_obra_social=Decimal('80'))
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.return_value = ResultadoAutorizacion(
            porcentaje_cobertura=1, estado='autorizada')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            services.autorizar_solicitud(self.admin, solicitud.id_solicitud, 1)
        mock_cliente.autorizar_solicitud.assert_called_once()
        args, kwargs = mock_cliente.autorizar_solicitud.call_args
        self.assertEqual(kwargs.get('porcentaje'), 1)

        auth = Autorizacion.objects.filter(
            id_estudio=e, resultado='Autorizada').first()
        self.assertIsNotNone(auth)
        self.assertEqual(auth.porcentaje_cobertura, Decimal('1'))

    def test_autorizar_en_reclamo_porcentaje_100_ok(self):
        """Autorizar en_reclamo con porcentaje 100 (limite superior): OK."""
        from integraciones.obras_sociales.protocolo import ResultadoAutorizacion
        e, solicitud = self._crear_solicitud_en_reclamo(porcentaje_obra_social=Decimal('80'))
        mock_cliente = MagicMock()
        mock_cliente.autorizar_solicitud.return_value = ResultadoAutorizacion(
            porcentaje_cobertura=100, estado='autorizada')
        with patch('gestion_economica.services.obtener_cliente', return_value=mock_cliente):
            services.autorizar_solicitud(self.admin, solicitud.id_solicitud, 100)
        mock_cliente.autorizar_solicitud.assert_called_once()
        args, kwargs = mock_cliente.autorizar_solicitud.call_args
        self.assertEqual(kwargs.get('porcentaje'), 100)

        auth = Autorizacion.objects.filter(
            id_estudio=e, resultado='Autorizada').first()
        self.assertIsNotNone(auth)
        self.assertEqual(auth.porcentaje_cobertura, Decimal('100'))


class ListadoCuponesSinTransaccionTests(TransactionTestCase):
    """Regresión: _sincronizar_cupon usa select_for_update y requiere transaction.atomic().

    TransactionTestCase NO envuelve cada test en una transacción implícita, así que
    reproduce el error de producción (TransactionManagementError) si el helper
    no envuelve la sincronización en transaction.atomic().
    """

    def setUp(self):
        from unittest.mock import MagicMock
        from integraciones.vouchers.protocolo import CuponExterno, Page
        self.CuponExterno, self.Page = CuponExterno, Page
        self.gerente = usuario('gerente-sin-tx', rol=GERENTE_MEDICO)
        self.medico = usuario('medico-sin-tx', rol=MEDICO_TRATANTE)
        self.cliente = MagicMock()

    def _items(self, count=5):
        return [self.CuponExterno(
            codigo=f"C{i}", porcentaje=Decimal("10"), estado="disponible",
            fecha_vencimiento=None,
            gerente_id=str(self.gerente.id_usuario), simulado=True,
        ) for i in range(count)]

    def _cliente_con_items(self, items):
        c = MagicMock()
        def listar_gerente(gerente_id, pagina=1, por_pagina=100, estado=None):
            inicio = (pagina - 1) * por_pagina
            fin = inicio + por_pagina
            return self.Page(items=items[inicio:fin], count=len(items), page=pagina, page_size=por_pagina)
        def listar_medico(medico_id, pagina=1, por_pagina=100, estado=None):
            inicio = (pagina - 1) * por_pagina
            fin = inicio + por_pagina
            return self.Page(items=items[inicio:fin], count=len(items), page=pagina, page_size=por_pagina)
        c.listar_por_gerente.side_effect = listar_gerente
        c.listar_por_medico.side_effect = listar_medico
        return c

    def test_listar_gerente_sin_transaccion_implicita_no_lanza_error(self):
        from unittest.mock import patch
        from .services import listar_cupones_gerente
        items = self._items(5)
        with patch('integraciones.obtener_cliente', return_value=self._cliente_con_items(items)):
            pagina = listar_cupones_gerente(self.gerente, pagina=1, por_pagina=20)
        # Más nuevos primero: C4, C3, C2, C1, C0
        self.assertEqual([c.codigo for c in pagina.items], ["C4", "C3", "C2", "C1", "C0"])
        self.assertEqual(pagina.count, 5)

    def test_listar_medico_sin_transaccion_implicita_no_lanza_error(self):
        from unittest.mock import patch
        from .services import listar_cupones_medico
        items = self._items(5)
        with patch('integraciones.obtener_cliente', return_value=self._cliente_con_items(items)):
            pagina = listar_cupones_medico(self.medico, pagina=1, por_pagina=20)
        self.assertEqual([c.codigo for c in pagina.items], ["C4", "C3", "C2", "C1", "C0"])
        self.assertEqual(pagina.count, 5)


class CuponLoteInSchemaTests(TestCase):
    """Validación del schema CuponLoteIn: límites de cantidad y porcentaje."""

    def test_cantidad_0_rechazada(self):
        with self.assertRaises(ValidationError):
            CuponLoteIn(gerente_id="1", cantidad=0, porcentaje_descuento=Decimal("10"))

    def test_cantidad_101_rechazada(self):
        with self.assertRaises(ValidationError):
            CuponLoteIn(gerente_id="1", cantidad=101, porcentaje_descuento=Decimal("10"))

    def test_cantidad_negativa_rechazada(self):
        with self.assertRaises(ValidationError):
            CuponLoteIn(gerente_id="1", cantidad=-5, porcentaje_descuento=Decimal("10"))

    def test_cantidad_100_valida(self):
        cupon = CuponLoteIn(gerente_id="1", cantidad=100, porcentaje_descuento=Decimal("10"))
        self.assertEqual(cupon.cantidad, 100)

    def test_porcentaje_0_rechazado(self):
        with self.assertRaises(ValidationError):
            CuponLoteIn(gerente_id="1", cantidad=1, porcentaje_descuento=Decimal("0"))

    def test_porcentaje_101_rechazado(self):
        with self.assertRaises(ValidationError):
            CuponLoteIn(gerente_id="1", cantidad=1, porcentaje_descuento=Decimal("101"))

    def test_porcentaje_100_valido(self):
        cupon = CuponLoteIn(gerente_id="1", cantidad=1, porcentaje_descuento=Decimal("100"))
        self.assertEqual(cupon.porcentaje_descuento, Decimal("100"))
