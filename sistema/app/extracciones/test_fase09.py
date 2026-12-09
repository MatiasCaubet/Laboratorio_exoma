"""Tests de la fase 09 (extracciones). Plan: plans/fases/09-extracciones.md, «Cómo se verifica».

Avisos forzados a stub; el Bot es simulador. Pago y Autorización se crean con datos directos (fase 08 pendiente).
"""
import os
from datetime import date, datetime, timedelta
from decimal import Decimal
from io import StringIO
from unittest import mock
from zoneinfo import ZoneInfo

from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from config.errores import ErrorDeDominio, RecursoNoEncontrado, TransicionInvalida
from config.factories import estudio as crear_estudio, usuario
from estudios.estados import EstadoEstudio
from estudios.models import CambioDeEstado
from gestion_economica.models import Autorizacion, ObraSocial, Pago, Solicitud, SolicitudEstado
from integraciones.avisos import stub as avisos_stub
from logistica import queries as logistica_queries
from notificaciones.models import Aviso
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE

from . import services
from .models import CentroDeExtraccion, Muestra, Provincia, Turno

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")


def proximo_habil(dias=1, hora=10, minuto=0):
    fecha = timezone.localdate() + timedelta(days=dias)
    while fecha.weekday() >= 5:
        fecha += timedelta(days=1)
    return datetime(fecha.year, fecha.month, fecha.day, hora, minuto, tzinfo=ZONA)


class BaseExtracciones(TestCase):
    contador = 0

    def setUp(self):
        entorno = mock.patch.dict(os.environ, {"INTEGRACION_AVISOS_MODO": "stub"})
        entorno.start()
        self.addCleanup(entorno.stop)
        avisos_stub.reiniciar()
        self.medico = usuario("medico-x", MEDICO_TRATANTE, correo="medico@example.com")
        self.paciente = usuario("paciente-x", PACIENTE, correo="paciente@example.com")
        self.otro_paciente = usuario("paciente-y", PACIENTE)
        self.admin = usuario("admin-x", ADMINISTRATIVO)
        self.centro = CentroDeExtraccion.objects.create(
            ubicacion="Centro La Plata", id_provincia=Provincia.objects.create(nombre="Buenos Aires"))

    def estudio(self, estado=EstadoEstudio.POR_PAGAR, *, pago=True, paciente=None):
        e = crear_estudio(estado, medico=self.medico, paciente_usuario=paciente or self.paciente)
        if pago:
            Pago.objects.create(importe=Decimal("500"), origen="Particular", id_estudio=e)
        return e

    def reservar(self, e, fecha=None):
        return services.reservar_turno(actor=self.paciente, id_estudio=e.pk, id_centro=self.centro.pk,
                                       fecha_hora=fecha or proximo_habil())

    def turno_vencido(self, e, n):
        return Turno.objects.create(id_estudio=e, id_centro_de_extraccion=self.centro,
                                    fecha_hora=datetime(2026, 11, 2, 9, tzinfo=ZONA) + timedelta(minutes=15 * n))


class ReservaTests(BaseExtracciones):
    def test_esc15_reserva_con_pago_pasa_a_turno_sacado_d28(self):
        e = self.estudio()
        turno = self.reservar(e)
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)
        self.assertTrue(CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.TURNO_SACADO).exists())
        self.assertEqual(turno.id_estudio_id, e.pk)

    def test_esc15_reserva_con_autorizacion_autorizada(self):
        e = self.estudio(EstadoEstudio.PENDIENTE_AUTORIZACION, pago=False)
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        self.reservar(e)
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)

    def test_motivo_cobertura_parcial_sin_pago(self):
        """Cobertura parcial (75) sin Pago: habilitado False, motivo específico."""
        e = self.estudio(EstadoEstudio.PENDIENTE_AUTORIZACION, pago=False)
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=Decimal("75"))
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado="123456",
            estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal("75"),
        )
        habilitado, motivo = services.situacion_reserva(e)
        self.assertFalse(habilitado)
        self.assertIn("Tu obra social cubre el 75%. Pagá el saldo para habilitar el estudio.", motivo)

    def test_motivo_cobertura_parcial_70(self):
        """Cobertura parcial 70 sin Pago: motivo '70%' (no notación científica)."""
        e = self.estudio(EstadoEstudio.PENDIENTE_AUTORIZACION, pago=False)
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=Decimal("70"))
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado="123456",
            estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal("70"),
        )
        habilitado, motivo = services.situacion_reserva(e)
        self.assertFalse(habilitado)
        self.assertIn("Tu obra social cubre el 70%. Pagá el saldo para habilitar el estudio.", motivo)

    def test_motivo_cobertura_parcial_37_5(self):
        """Cobertura parcial 37.5 sin Pago: motivo '37.5%'."""
        e = self.estudio(EstadoEstudio.PENDIENTE_AUTORIZACION, pago=False)
        os = ObraSocial.objects.create(nombre="OSDE", porcentaje_cobertura=Decimal("37.5"))
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        Solicitud.objects.create(
            referencia_externa_id=e.id_estudio,
            id_obra_social=os,
            numero_afiliado="123456",
            estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal("37.5"),
        )
        habilitado, motivo = services.situacion_reserva(e)
        self.assertFalse(habilitado)
        self.assertIn("Tu obra social cubre el 37.5%. Pagá el saldo para habilitar el estudio.", motivo)

    def test_sin_habilitacion_409(self):
        e = self.estudio(pago=False)
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.RECHAZADA)
        with self.assertRaises(TransicionInvalida):
            self.reservar(e)

    def test_horario_ocupado_409_y_un_turno_activo_por_estudio(self):
        e1 = self.estudio()
        self.reservar(e1)
        with self.assertRaises(TransicionInvalida):
            self.reservar(e1, proximo_habil(hora=11))
        e2 = self.estudio()
        with self.assertRaises(TransicionInvalida):
            self.reservar(e2)

    def test_bloque_invalido_y_feriado_400(self):
        e = self.estudio()
        with self.assertRaises(ErrorDeDominio):
            self.reservar(e, proximo_habil(minuto=7))
        fecha = proximo_habil()
        with override_settings(FERIADOS=[fecha.date().isoformat()]), self.assertRaises(ErrorDeDominio):
            self.reservar(e, fecha)
        with override_settings(FERIADOS=[fecha.date().isoformat()]):
            self.assertEqual(services.disponibilidad(actor=self.paciente, id_centro=self.centro.pk,
                                                     fecha=fecha.date()), [])

    def test_disponibilidad_excluye_ocupadas(self):
        e = self.estudio()
        fecha = proximo_habil()
        libres = services.disponibilidad(actor=self.paciente, id_centro=self.centro.pk, fecha=fecha.date())
        self.assertEqual(len(libres), 36)
        self.assertEqual(libres[-1].astimezone(ZONA).strftime("%H:%M"), "17:45")
        self.reservar(e, fecha)
        libres = services.disponibilidad(actor=self.paciente, id_centro=self.centro.pk, fecha=fecha.date())
        self.assertNotIn(fecha, libres)

    def test_estudio_ajeno_404(self):
        e = self.estudio(paciente=self.otro_paciente)
        with self.assertRaises(RecursoNoEncontrado):
            self.reservar(e)


class DocumentosYCancelacionTests(BaseExtracciones):
    def test_esc16_orden_y_consentimiento(self):
        turno = self.reservar(self.estudio())
        for pdf in (services.orden_extraccion_pdf(actor=self.paciente, id_turno=turno.pk),
                    services.consentimiento_pdf(actor=self.paciente, id_turno=turno.pk)):
            self.assertTrue(pdf.startswith(b"%PDF"))
        with self.assertRaises(RecursoNoEncontrado):
            services.orden_extraccion_pdf(actor=self.otro_paciente, id_turno=turno.pk)

    def test_esc41_cancelacion_sin_penalidad(self):
        e = self.estudio()
        fecha = proximo_habil()
        turno = self.reservar(e, fecha)
        services.cancelar_turno(actor=self.paciente, id_turno=turno.pk)
        turno.refresh_from_db()
        e.refresh_from_db()
        self.assertTrue(turno.cancelado)
        self.assertFalse(turno.inasistencia)
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)          # P-14 (CT)
        self.assertTrue(Pago.objects.filter(id_estudio=e).exists())
        self.reservar(e, fecha)                                          # la franja quedó libre
        with self.assertRaises(TransicionInvalida):
            services.cancelar_turno(actor=self.paciente, id_turno=turno.pk)


class InasistenciasTests(BaseExtracciones):
    def test_esc42_cinco_inasistencias_sigue_en_turno_sacado(self):
        e = self.estudio(EstadoEstudio.TURNO_SACADO)
        for n in range(5):
            self.turno_vencido(e, n)
        resultado = services.registrar_inasistencias(ahora=timezone.now())
        e.refresh_from_db()
        self.assertEqual(resultado["inasistencias"], 5)
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)
        self.reservar(e)

    def test_esc69_sexta_inasistencia_vuelve_a_por_pagar_d16(self):
        e = self.estudio(EstadoEstudio.TURNO_SACADO)
        for n in range(6):
            self.turno_vencido(e, n)
        call_command("registrar_inasistencias", stdout=StringIO())
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.POR_PAGAR)
        self.assertTrue(Pago.objects.filter(id_estudio=e).exists())     # no se borra el Pago
        with self.assertRaises(TransicionInvalida):                       # la habilitación anterior no vale
            self.reservar(e)
        retorno = CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.POR_PAGAR).latest('fecha_creacion')
        # Evita un empate del reloj en Windows: D-16 exige un Pago posterior al retorno, no uno simultáneo.
        with mock.patch('django.utils.timezone.now', return_value=retorno.fecha_creacion + timedelta(seconds=1)):
            Pago.objects.create(importe=Decimal("500"), origen="Particular", id_estudio=e)   # importe: P-10
        self.reservar(e)

    def test_turno_cancelado_o_con_muestra_no_es_inasistencia(self):
        e = self.estudio(EstadoEstudio.TURNO_SACADO)
        cancelado = self.turno_vencido(e, 0)
        cancelado.cancelado = True
        cancelado.save()
        resultado = services.registrar_inasistencias(ahora=timezone.now())
        self.assertEqual(resultado["inasistencias"], 0)


class AvisoBotTests(BaseExtracciones):
    def test_esc18_aviso_crea_muestra_y_pasa_a_listo(self):
        e = self.estudio()
        turno = self.reservar(e)
        call_command("simular_aviso_bot", "--turno", str(turno.pk), stdout=StringIO())
        e.refresh_from_db()
        muestra = Muestra.objects.get(id_turno=turno)
        self.assertEqual(muestra.estado_logistico, Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        self.assertEqual(e.estado, EstadoEstudio.LISTO_PARA_RETIRAR)
        self.assertEqual(muestra.historial_estados.count(), 1)
        # Integración con la fase 10: la Muestra queda recogible por el Transportista.
        self.assertIn(muestra, list(logistica_queries.muestras_para_retirar(self.centro.pk)))
        with self.assertRaises(TransicionInvalida):
            services.recibir_aviso_bot(id_turno=turno.pk)

    def test_esc43_insuficiente_avisa_y_habilita_remuestreo_sin_cobro(self):
        e = self.estudio()
        turno = self.reservar(e)
        with self.captureOnCommitCallbacks(execute=True):
            services.recibir_aviso_bot(id_turno=turno.pk, volumen_ml=Decimal("1.5"))
        avisados = set(Aviso.objects.filter(id_estudio=e, evento=services.EVENTO_REMUESTREO)
                       .values_list("id_usuario__login", flat=True))
        self.assertEqual(avisados, {"paciente-x", "medico-x"})
        e.refresh_from_db()
        self.assertTrue(services.remuestreo_habilitado(e))
        self.assertTrue(services.avisos_recibidos(actor=self.admin).get(id_turno=turno).remuestreo)   # sin N+1
        pagos = Pago.objects.filter(id_estudio=e).count()
        self.reservar(e, proximo_habil(hora=11))
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)
        self.assertEqual(Pago.objects.filter(id_estudio=e).count(), pagos)

    def test_avisos_solo_ultimos_90_dias(self):
        turno = self.reservar(self.estudio())
        muestra = services.recibir_aviso_bot(id_turno=turno.pk)
        self.assertEqual(services.avisos_recibidos(actor=self.admin).count(), 1)
        Muestra.objects.filter(pk=muestra.pk).update(fecha_creacion=timezone.now() - timedelta(days=91))
        self.assertEqual(services.avisos_recibidos(actor=self.admin).count(), 0)

    def test_aviso_de_estudio_fuera_de_turno_sacado_409(self):
        e = self.estudio()
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=self.centro, fecha_hora=proximo_habil())
        with self.assertRaises(TransicionInvalida):
            services.recibir_aviso_bot(id_turno=turno.pk)


class ApiExtraccionesTests(BaseExtracciones):
    def pedir(self, actor, metodo, ruta, datos=None):
        c = Client()
        if actor:
            c.force_login(actor)
        return c.get(ruta) if metodo == "get" else c.post(ruta, datos or {}, content_type="application/json")

    def test_flujo_http(self):
        e = self.estudio()
        estudios = self.pedir(self.paciente, "get", "/api/extracciones/mis-estudios").json()
        self.assertTrue(estudios[0]["habilitado"])
        self.assertEqual(self.pedir(self.paciente, "get", "/api/extracciones/centros").json()[0]["provincia"],
                         "Buenos Aires")
        fecha = proximo_habil()
        libres = self.pedir(self.paciente, "get",
                            f"/api/extracciones/centros/{self.centro.pk}/disponibilidad?fecha={fecha.date()}").json()
        self.assertEqual(len(libres), 36)
        r = self.pedir(self.paciente, "post", f"/api/extracciones/estudios/{e.pk}/turnos",
                       {"id_centro": self.centro.pk, "fecha_hora": fecha.isoformat()})
        self.assertEqual(r.status_code, 201)
        id_turno = r.json()["id_turno"]
        r = self.pedir(self.paciente, "get", f"/api/extracciones/turnos/{id_turno}/orden.pdf")
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertEqual(self.pedir(self.paciente, "get",
                                    f"/api/extracciones/turnos/{id_turno}/consentimiento.pdf").status_code, 200)
        services.recibir_aviso_bot(id_turno=id_turno, volumen_ml=Decimal("3"))
        avisos = self.pedir(self.admin, "get", "/api/extracciones/avisos").json()
        self.assertEqual(avisos["items"][0]["estudio"], f"EST-{e.pk:04d}")
        self.assertFalse(avisos["items"][0]["insuficiente"])

    def test_matriz_401_403_404_409_422(self):
        e = self.estudio()
        ajeno = self.estudio(paciente=self.otro_paciente)
        turno_ajeno = Turno.objects.create(id_estudio=ajeno, id_centro_de_extraccion=self.centro,
                                           fecha_hora=proximo_habil(hora=12))
        fecha = proximo_habil().isoformat()
        rutas_p = [("get", "/api/extracciones/mis-estudios", None), ("get", "/api/extracciones/centros", None),
                   ("get", f"/api/extracciones/centros/{self.centro.pk}/disponibilidad?fecha=2026-12-01", None),
                   ("post", f"/api/extracciones/estudios/{e.pk}/turnos", {"id_centro": self.centro.pk, "fecha_hora": fecha}),
                   ("post", f"/api/extracciones/turnos/{turno_ajeno.pk}/cancelacion", None),
                   ("get", f"/api/extracciones/turnos/{turno_ajeno.pk}/orden.pdf", None),
                   ("get", f"/api/extracciones/turnos/{turno_ajeno.pk}/consentimiento.pdf", None)]
        for metodo, ruta, datos in rutas_p + [("get", "/api/extracciones/avisos", None)]:
            with self.subTest(ruta=ruta, caso=401):
                self.assertEqual(self.pedir(None, metodo, ruta, datos).status_code, 401)
        for metodo, ruta, datos in rutas_p:
            with self.subTest(ruta=ruta, caso=403):
                self.assertEqual(self.pedir(self.admin, metodo, ruta, datos).status_code, 403)
        self.assertEqual(self.pedir(self.paciente, "get", "/api/extracciones/avisos").status_code, 403)
        for metodo, ruta, datos in [
            ("post", f"/api/extracciones/estudios/{ajeno.pk}/turnos", {"id_centro": self.centro.pk, "fecha_hora": fecha}),
            *rutas_p[4:],
            ("get", "/api/extracciones/centros/999/disponibilidad?fecha=2026-12-01", None),
        ]:
            with self.subTest(ruta=ruta, caso=404):
                self.assertEqual(self.pedir(self.paciente, metodo, ruta, datos).status_code, 404)
        sin_pago = self.estudio(pago=False)
        self.assertEqual(self.pedir(self.paciente, "post", f"/api/extracciones/estudios/{sin_pago.pk}/turnos",
                                    {"id_centro": self.centro.pk, "fecha_hora": fecha}).status_code, 409)
        self.assertEqual(self.pedir(self.paciente, "post", f"/api/extracciones/estudios/{e.pk}/turnos",
                                    {"id_centro": self.centro.pk}).status_code, 422)


class MedicoTratanteTests(BaseExtracciones):
    def _item(self, e, datos):
        return next(d for d in datos if d["id_estudio"] == e.id_estudio)

    def test_medico_tratante_presente_en_mis_estudios(self):
        """mis_estudios devuelve medico_tratante con el nombre completo del médico tratante del estudio."""
        e = self.estudio()
        datos = services.mis_estudios(actor=self.paciente)
        item = self._item(e, datos)
        self.assertEqual(item["medico_tratante"], self.medico.nombre_completo)


class HabilitacionEconomicaTests(BaseExtracciones):
    def _item(self, e, datos):
        return next(d for d in datos if d["id_estudio"] == e.id_estudio)

    def test_autorizada_total_estado_creado_sin_pago_habilita_true(self):
        """Autorizada cobertura 100 (flujo viejo), estado Creado, sin Pago -> habilitado True."""
        e = self.estudio(EstadoEstudio.CREADO, pago=False)
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        datos = services.mis_estudios(actor=self.paciente)
        item = self._item(e, datos)
        self.assertTrue(item["habilitacion_economica"])
        self.assertTrue(item["habilitado"])

    def test_pago_sin_autorizada_habilita_true(self):
        """Pago registrado, sin Autorizada -> True, habilitado True."""
        e = self.estudio(EstadoEstudio.CREADO, pago=True)
        datos = services.mis_estudios(actor=self.paciente)
        item = self._item(e, datos)
        self.assertTrue(item["habilitacion_economica"])
        self.assertTrue(item["habilitado"])

    def test_creado_pago_reserva_deja_turno_sacado(self):
        """Creado + Pago -> habilitado True y reservar_turno deja el Estudio en Turno sacado con CambioDeEstado."""
        e = self.estudio(EstadoEstudio.CREADO, pago=True)
        habilitado, motivo = services.situacion_reserva(e)
        self.assertTrue(habilitado)
        self.reservar(e)
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)
        self.assertTrue(CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.TURNO_SACADO).exists())

    def test_creado_autorizada_total_reserva_deja_turno_sacado(self):
        """Creado + Autorizada 100 -> habilitado True y reservar_turno deja el Estudio en Turno sacado."""
        e = self.estudio(EstadoEstudio.CREADO, pago=False)
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        habilitado, motivo = services.situacion_reserva(e)
        self.assertTrue(habilitado)
        self.reservar(e)
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)
        self.assertTrue(CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.TURNO_SACADO).exists())

    def test_creado_autorizada_parcial_sin_pago_no_habilita(self):
        """Creado + Autorizada 75 sin Pago -> no habilita y el motivo pide pagar el saldo."""
        os75 = ObraSocial.objects.create(nombre="OS 75", porcentaje_cobertura=Decimal("75"), id_externo="os-75")
        e = self.estudio(EstadoEstudio.CREADO, pago=False)
        Solicitud.objects.create(
            referencia_externa=e, id_obra_social=os75, estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal("75"), numero_afiliado="12345678")
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        habilitado, motivo = services.situacion_reserva(e)
        self.assertFalse(habilitado)
        self.assertIn("Tu obra social cubre el 75%. Pagá el saldo para habilitar el estudio.", motivo)
        with self.assertRaises(TransicionInvalida):
            self.reservar(e)

    def test_creado_sin_nada_no_habilita(self):
        """Creado sin Pago ni Autorizada -> no habilita ni admite reserva."""
        e = self.estudio(EstadoEstudio.CREADO, pago=False)
        habilitado, motivo = services.situacion_reserva(e)
        self.assertFalse(habilitado)
        with self.assertRaises(TransicionInvalida):
            self.reservar(e)

    def test_sin_nada_no_habilita(self):
        """Estado Creado, sin Pago ni Autorizada -> False."""
        e = self.estudio(EstadoEstudio.CREADO, pago=False)
        datos = services.mis_estudios(actor=self.paciente)
        item = self._item(e, datos)
        self.assertFalse(item["habilitacion_economica"])
        self.assertFalse(item["habilitado"])

    def test_autorizada_parcial_sin_pago_no_habilita(self):
        """Autorizada con cobertura 75 (Solicitud AUTORIZADA con porcentaje), sin Pago -> False."""
        os75 = ObraSocial.objects.create(nombre="OS 75", porcentaje_cobertura=Decimal("75"), id_externo="os-75")
        e = self.estudio(EstadoEstudio.CREADO, pago=False)
        Solicitud.objects.create(
            referencia_externa=e, id_obra_social=os75, estado=SolicitudEstado.AUTORIZADA,
            porcentaje_cobertura=Decimal("75"), numero_afiliado="12345678")
        Autorizacion.objects.create(id_estudio=e, resultado=Autorizacion.Resultado.AUTORIZADA)
        datos = services.mis_estudios(actor=self.paciente)
        item = self._item(e, datos)
        self.assertFalse(item["habilitacion_economica"])
        self.assertFalse(item["habilitado"])


class CentroDesactivadoTests(BaseExtracciones):
    """D-48 (P-72 provisorio): reserva rechazada, aviso del Centro aceptado y Orden del día sin el Centro."""

    def setUp(self):
        super().setUp()
        self.centro.fecha_desactivacion = timezone.now()
        self.centro.save()

    def test_reserva_en_centro_desactivado_se_rechaza_sin_cambiar_el_estudio(self):
        e = self.estudio()
        with mock.patch("extracciones.calendario.preparar"), self.assertRaises(ErrorDeDominio):
            self.reservar(e)
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.POR_PAGAR)
        self.assertFalse(Turno.objects.filter(id_estudio=e).exists())

    def test_aviso_del_centro_de_un_turno_existente_se_acepta(self):
        e = self.estudio(EstadoEstudio.TURNO_SACADO)
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=self.centro,
                                     fecha_hora=timezone.now() - timedelta(hours=1))
        muestra = services.recibir_aviso_bot(id_turno=turno.pk, volumen_ml=Decimal("3"))
        self.assertEqual(muestra.estado_logistico, Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)

    def test_comando_de_orden_del_dia_rechaza_centro_desactivado_sin_muestras(self):
        from django.core.management import CommandError
        from usuarios.roles import TRANSPORTISTA
        transportista = usuario("trans-x", TRANSPORTISTA)
        Provincia.objects.filter(pk=self.centro.id_provincia_id).update(id_usuario=transportista)
        fecha = proximo_habil(dias=3).date()
        with self.assertRaisesMessage(CommandError, "desactivados"):
            call_command("cargar_orden_del_dia", transportista="trans-x", fecha=fecha,
                         centros=str(self.centro.pk), feriado="no", stdout=StringIO())
