"""D-44 (P-03 provisorio) y D-46 (ESC-50, P-17 provisorio): etapas de la Facility registradas por el Administrativo.
Plan: plans/features/logistica/plan-etapas-facility.md."""
from datetime import datetime, timedelta
from unittest import mock

from django.test import Client
from django.utils import timezone

from config.errores import PermisoDenegado, RecursoNoEncontrado, TransicionInvalida
from config.factories import usuario
from estudios.estados import EstadoEstudio
from estudios.models import CambioDeEstado, Estudio
from extracciones import services as extracciones_services
from extracciones.models import CambioEstadoMuestra, Muestra
from usuarios.roles import BIOINFORMATICO

from . import services
from .models import CambioEstadoSampleSet, SampleSet
from .tests import ZONA, BaseLogistica

EN_VIAJE = Muestra.EstadoLogistico.EN_VIAJE_FACILITY
PROCESANDO = Muestra.EstadoLogistico.PROCESANDO_FACILITY


class BaseFacility(BaseLogistica):
    def lote_con_retiro(self, cantidad=10):
        self.traer(self.t1, self.centro1, [self.muestra() for _ in range(cantidad)])
        lote = SampleSet.objects.get()
        services.registrar_sellado(actor=self.admin, id_lote=lote.pk)
        services.programar_retiro(actor=self.admin, id_lote=lote.pk, fecha_hora=self.retiro_valido(), lugar="LP")
        return lote

    def lote_en_secuenciacion(self):
        lote = self.lote_con_retiro()
        services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        services.marcar_lote_en_secuenciacion(actor=self.admin, id_lote=lote.pk)
        return lote

    @staticmethod
    def estudios(lote):
        return [m.id_turno.id_estudio for m in lote.muestras.select_related("id_turno__id_estudio").order_by("pk")]


class EnViajeTests(BaseFacility):
    def test_marca_en_viaje_sin_consultar_fedex(self):
        lote = self.lote_con_retiro()
        with mock.patch("logistica.services.obtener_cliente") as cliente:
            salida = services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        cliente.assert_not_called()
        self.assertEqual(salida.localizacion, EN_VIAJE)
        for estudio in self.estudios(lote):
            self.assertEqual(estudio.estado, EstadoEstudio.EN_VIAJE)
            self.assertTrue(CambioDeEstado.objects.filter(id_estudio=estudio, estado=EstadoEstudio.EN_VIAJE).exists())
        self.assertFalse(lote.muestras.exclude(estado_logistico=EN_VIAJE).exists())
        self.assertTrue(CambioEstadoSampleSet.objects.filter(sample_set=lote, localizacion=EN_VIAJE).exists())

    def test_sin_retiro_programado_409(self):
        self.traer(self.t1, self.centro1, [self.muestra() for _ in range(10)])
        lote = SampleSet.objects.get()
        with self.assertRaises(TransicionInvalida):
            services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)

    def test_dos_veces_409_y_el_comando_ya_no_lo_toca(self):
        lote = self.lote_con_retiro()
        services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        with self.assertRaises(TransicionInvalida):
            services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        self.assertFalse(services.queries.lotes_con_retiro_pendiente().exists())

    def test_rol_y_lote_inexistente(self):
        lote = self.lote_con_retiro()
        with self.assertRaises(PermisoDenegado):
            services.marcar_lote_en_viaje(actor=self.t1, id_lote=lote.pk)
        with self.assertRaises(RecursoNoEncontrado):
            services.marcar_lote_en_viaje(actor=self.admin, id_lote=9999)


class EnSecuenciacionTests(BaseFacility):
    def test_pasa_muestras_estudios_y_lote(self):
        lote = self.lote_con_retiro()
        services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        salida = services.marcar_lote_en_secuenciacion(actor=self.admin, id_lote=lote.pk)
        self.assertEqual(salida.localizacion, PROCESANDO)
        for estudio in self.estudios(lote):
            self.assertEqual(estudio.estado, EstadoEstudio.PROCESANDO)
        self.assertEqual(CambioEstadoMuestra.objects.filter(estado=PROCESANDO).count(), 10)
        resumen = services.queries.resumen_sample_sets()
        self.assertEqual((resumen["en_viaje"], resumen["en_secuenciacion"], resumen["retiro_programado"]), (0, 1, 0))

    def test_requiere_lote_en_viaje(self):
        lote = self.lote_con_retiro()
        with self.assertRaises(TransicionInvalida):
            services.marcar_lote_en_secuenciacion(actor=self.admin, id_lote=lote.pk)
        services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        services.marcar_lote_en_secuenciacion(actor=self.admin, id_lote=lote.pk)
        with self.assertRaises(TransicionInvalida):
            services.marcar_lote_en_secuenciacion(actor=self.admin, id_lote=lote.pk)


class DatosRecibidosTests(BaseFacility):
    def test_registra_datos_y_avisa_a_bioinformaticos(self):
        bio = usuario("bio-f", BIOINFORMATICO)
        lote = self.lote_en_secuenciacion()
        estudio = self.estudios(lote)[0]
        with mock.patch("resultados.services._avisar") as avisar, self.captureOnCommitCallbacks(execute=True):
            salida = services.registrar_datos_recibidos(actor=self.admin, id_estudio=estudio.pk)
        estudio.refresh_from_db()
        self.assertEqual(estudio.estado, EstadoEstudio.DATOS_RECIBIDOS)
        self.assertTrue(estudio.archivo_datos_crudos)
        self.assertEqual(salida.id_turno.id_estudio_id, estudio.pk)
        self.assertIn(bio, avisar.call_args.kwargs["usuarios"])
        with self.assertRaises(TransicionInvalida):
            services.registrar_datos_recibidos(actor=self.admin, id_estudio=estudio.pk)

    def test_lote_que_no_esta_en_secuenciacion_409(self):
        lote = self.lote_con_retiro()
        services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        with self.assertRaises(TransicionInvalida):
            services.registrar_datos_recibidos(actor=self.admin, id_estudio=self.estudios(lote)[0].pk)

    def test_inexistente_404_y_rol_403(self):
        lote = self.lote_en_secuenciacion()
        with self.assertRaises(RecursoNoEncontrado):
            services.registrar_datos_recibidos(actor=self.admin, id_estudio=9999)
        with self.assertRaises(PermisoDenegado):
            services.registrar_datos_recibidos(actor=self.medico, id_estudio=self.estudios(lote)[0].pk)


class MuestraInutilizableTests(BaseFacility):
    """ESC-50 / V19 con D-46: remuestreo sin nuevo cobro; el Estudio pasa a Turno sacado al reservar."""

    def proximo_lunes(self):
        hoy = timezone.localdate()
        dia = hoy + timedelta(days=(7 - hoy.weekday()) or 7)
        return datetime(dia.year, dia.month, dia.day, 10, 0, tzinfo=ZONA)

    def test_marca_avisa_y_habilita_remuestreo(self):
        lote = self.lote_en_secuenciacion()
        estudio = self.estudios(lote)[0]
        with mock.patch("notificaciones.services.avisar") as avisar, self.captureOnCommitCallbacks(execute=True):
            salida = services.registrar_muestra_inutilizable(actor=self.admin, id_estudio=estudio.pk)
        self.assertTrue(salida.fecha_inutilizable)
        # D-50: dos pedidos, uno al Paciente (con la copia al Tutor si es menor) y otro al Médico.
        destinatarios = {u for llamada in avisar.call_args_list for u in llamada.kwargs["usuarios"]}
        self.assertEqual(destinatarios, {estudio.id_paciente.id_usuario, estudio.id_usuario})
        self.assertEqual(avisar.call_count, 2)
        estudio.refresh_from_db()
        self.assertEqual(estudio.estado, EstadoEstudio.PROCESANDO)
        self.assertTrue(extracciones_services.remuestreo_habilitado(estudio))
        with self.assertRaises(TransicionInvalida):
            services.registrar_datos_recibidos(actor=self.admin, id_estudio=estudio.pk)
        with self.assertRaises(TransicionInvalida):
            services.registrar_muestra_inutilizable(actor=self.admin, id_estudio=estudio.pk)

    def test_reserva_sin_pagar_pasa_a_turno_sacado(self):
        lote = self.lote_en_secuenciacion()
        estudio = self.estudios(lote)[0]
        with mock.patch("notificaciones.services.avisar"), self.captureOnCommitCallbacks(execute=True):
            services.registrar_muestra_inutilizable(actor=self.admin, id_estudio=estudio.pk)
        paciente = estudio.id_paciente.id_usuario
        habilitado, motivo = extracciones_services.situacion_reserva(Estudio.objects.get(pk=estudio.pk))
        self.assertTrue(habilitado, motivo)
        propio = next(e for e in extracciones_services.mis_estudios(actor=paciente) if e["id_estudio"] == estudio.pk)
        self.assertEqual((propio["remuestreo"], propio["motivo_remuestreo"]), (True, "inutilizable"))
        extracciones_services._reservar_turno(actor=paciente, id_estudio=estudio.pk, id_centro=self.centro1.pk,
                                              fecha_hora=self.proximo_lunes())
        estudio.refresh_from_db()
        self.assertEqual(estudio.estado, EstadoEstudio.TURNO_SACADO)

    def test_la_muestra_inutilizable_no_avanza_con_el_lote(self):
        lote = self.lote_con_retiro()
        services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        services.marcar_lote_en_secuenciacion(actor=self.admin, id_lote=lote.pk)
        estudios = self.estudios(lote)
        with mock.patch("notificaciones.services.avisar"), self.captureOnCommitCallbacks(execute=True):
            services.registrar_muestra_inutilizable(actor=self.admin, id_estudio=estudios[0].pk)
        # los demás Estudios del lote siguen su curso
        services.registrar_datos_recibidos(actor=self.admin, id_estudio=estudios[1].pk)
        self.assertEqual(Estudio.objects.get(pk=estudios[1].pk).estado, EstadoEstudio.DATOS_RECIBIDOS)

    def test_inutilizable_en_paralelo_no_deja_el_estudio_en_datos_recibidos(self):
        """Revisión F1: la marca llega entre la validación del lote y la recepción de los datos."""
        lote = self.lote_en_secuenciacion()
        estudio = self.estudios(lote)[0]
        original = services._lote_en_secuenciacion_de

        def validar_y_marcar(id_estudio):
            muestra = original(id_estudio)
            Muestra.objects.filter(pk=muestra.pk).update(fecha_inutilizable=timezone.now())
            return muestra

        with mock.patch("logistica.services._lote_en_secuenciacion_de", side_effect=validar_y_marcar), \
                self.assertRaises(TransicionInvalida):
            services.registrar_datos_recibidos(actor=self.admin, id_estudio=estudio.pk)
        self.assertEqual(Estudio.objects.get(pk=estudio.pk).estado, EstadoEstudio.PROCESANDO)

    def test_solo_en_secuenciacion(self):
        lote = self.lote_con_retiro()
        services.marcar_lote_en_viaje(actor=self.admin, id_lote=lote.pk)
        with self.assertRaises(TransicionInvalida):
            services.registrar_muestra_inutilizable(actor=self.admin, id_estudio=self.estudios(lote)[0].pk)


class ApiFacilityTests(BaseFacility):
    def cliente(self, actor):
        c = Client()
        c.force_login(actor)
        return c

    def test_endpoints(self):
        lote = self.lote_con_retiro()
        a = self.cliente(self.admin)
        base = f"/api/logistica/sample-sets/{lote.pk}"
        self.assertEqual(Client().post(f"{base}/en-viaje").status_code, 401)
        self.assertEqual(self.cliente(self.t1).post(f"{base}/en-viaje").status_code, 403)
        self.assertEqual(a.post("/api/logistica/sample-sets/9999/en-viaje").status_code, 404)
        self.assertEqual(a.post(f"{base}/en-secuenciacion").status_code, 409)
        r = a.post(f"{base}/en-viaje")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["localizacion"], EN_VIAJE)
        self.assertEqual(a.post(f"{base}/en-secuenciacion").status_code, 200)
        r = a.get(f"{base}/estudios")
        self.assertEqual(r.status_code, 200)
        fila = r.json()[0]
        self.assertEqual(set(fila), {"id_estudio", "estudio", "estado", "patologias", "muestra_inutilizable"})
        self.assertEqual(fila["estado"], EstadoEstudio.PROCESANDO)
        self.assertEqual(a.get("/api/logistica/sample-sets?etapa=en_secuenciacion").json()["count"], 1)
        with mock.patch("resultados.services._avisar"):
            r = a.post(f"/api/logistica/estudios/{fila['id_estudio']}/datos-recibidos")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["estado"], EstadoEstudio.DATOS_RECIBIDOS)
        self.assertEqual(a.post(f"/api/logistica/estudios/{fila['id_estudio']}/datos-recibidos").status_code, 409)
        otro = a.get(f"{base}/estudios").json()[1]["id_estudio"]
        with mock.patch("notificaciones.services.avisar"):
            r = a.post(f"/api/logistica/estudios/{otro}/muestra-inutilizable")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["muestra_inutilizable"])
        self.assertEqual(a.post("/api/logistica/estudios/9999/muestra-inutilizable").status_code, 404)
