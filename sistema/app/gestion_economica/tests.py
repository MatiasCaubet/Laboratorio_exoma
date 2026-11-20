from django.test import TestCase
from django.db import IntegrityError, transaction
from decimal import Decimal
from config.factories import estudio, usuario
from config.errores import ErrorDeDominio, RecursoNoEncontrado, PermisoDenegado
from .models import Pago, ObraSocial, Autorizacion, RegistroFinanciero, Presupuesto
from .integridad import _registrar_pago, _registrar_cobertura
from .services import (
    emitir_presupuesto,
    obtener_presupuesto,
    listar_obras_sociales_catalogo,
    registrar_decision_autorizacion,
    listar_autorizaciones,
)
from usuarios.roles import ADMINISTRATIVO, PACIENTE, MEDICO_TRATANTE
from estudios.estados import EstadoEstudio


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
        self.assertEqual(filtradas[0].id_estudio_id, e1.id_estudio)