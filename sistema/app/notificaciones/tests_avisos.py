"""Avisos documentados con su destinatario, copia al Tutor del menor (D-50), estado de envío y reintento (CT
2026-12-09). Plan: plans/features/notificaciones/plan-avisos-completos.md."""
import os
import types
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.db import transaction
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from config.errores import IntegracionNoDisponible
from config.factories import estudio as crear_estudio, usuario
from estudios.estados import EstadoEstudio
from extracciones.models import CentroDeExtraccion, Provincia, Turno
from gestion_economica.models import ObraSocial, Presupuesto
from gestion_economica.tests_helpers import _plazo_dias
from integraciones.avisos import stub as avisos_stub
from resultados.tests import BaseResultados
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE

from . import catalogo
from .models import Aviso
from .services import avisar, reintentar_avisos_fallidos

TUTOR = "tutor@example.com"
STUB = {"INTEGRACION_AVISOS_MODO": "stub"}


def enviados():
    """Destinatarios por clave de lo que el stub aceptó."""
    return {clave: datos["destinatarios"] for clave, datos in avisos_stub._avisos.items()}


def menor(paciente_usuario, correo_tutor=TUTOR):
    """Hace menor de edad al Paciente del Usuario y le registra el correo del Tutor."""
    from pacientes.models import Paciente
    paciente = Paciente.objects.get(id_usuario=paciente_usuario)
    paciente.fecha_nacimiento = timezone.localdate() - timedelta(days=365 * 10)
    paciente.correo_tutor = correo_tutor
    paciente.save(update_fields=["fecha_nacimiento", "correo_tutor"])
    return paciente


class AvisosBase(TestCase):
    def setUp(self):
        entorno = mock.patch.dict(os.environ, STUB)
        entorno.start()
        self.addCleanup(entorno.stop)
        avisos_stub.reiniciar()
        self.medico = usuario("med-av", MEDICO_TRATANTE, correo="medico@example.com")
        self.pac = usuario("pac-av", PACIENTE, correo="paciente@example.com")


class AutorizacionObraSocialTests(AvisosBase):
    """O27 I7, O41 I6, ESC-14 ep. 8: la autorización favorable se avisa al Paciente; el rechazo no."""

    def setUp(self):
        super().setUp()
        self.estudio = crear_estudio(EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.pac)
        Presupuesto.objects.create(id_estudio=self.estudio, importe=Decimal("500"))
        self.os = ObraSocial.objects.create(nombre="OSDE")

    def decidir(self, resultado, porcentaje=None):
        from gestion_economica.services import _registrar_decision_autorizacion_interno
        with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
            return _registrar_decision_autorizacion_interno(self.estudio.pk, self.os.pk, resultado,
                                                            porcentaje_cobertura=porcentaje,
                                                            motivo="Sin cobertura del plan")

    def test_autorizada_parcial_avisa_al_paciente_con_el_saldo(self):
        autorizacion = self.decidir("Autorizada", porcentaje=Decimal("70"))
        aviso = Aviso.objects.get(evento=catalogo.AUTORIZACION_OS)
        self.assertEqual((aviso.id_usuario, aviso.estado, aviso.clave),
                         (self.pac, Aviso.Estado.ENVIADO, f"autorizacion-{autorizacion.pk}"))
        self.assertIn("150.00", aviso.mensaje)                       # 30 % de USD 500
        self.assertIn("antes de aplicar un cupón", aviso.mensaje)
        self.assertEqual(enviados()[aviso.clave], ["paciente@example.com"])

    def test_autorizada_total_o_sin_porcentaje_invita_a_reservar(self):
        self.decidir("Autorizada")                                   # flujo viejo: sin porcentaje = total (D-38)
        self.assertIn("Ya podés reservar el turno", Aviso.objects.get(evento=catalogo.AUTORIZACION_OS).mensaje)

    def test_flujo_viejo_tambien_avisa(self):
        from gestion_economica.services import registrar_decision_autorizacion
        admin = usuario("admin-av", ADMINISTRATIVO)
        payload = types.SimpleNamespace(id_estudio=self.estudio.pk, id_obra_social=self.os.pk, resultado="Autorizada",
                                        motivo=None)
        with self.captureOnCommitCallbacks(execute=True):
            registrar_decision_autorizacion(admin, payload)
        self.assertTrue(Aviso.objects.filter(evento=catalogo.AUTORIZACION_OS, id_usuario=self.pac).exists())

    def test_rechazo_no_se_avisa(self):
        self.decidir("Rechazada")
        self.assertFalse(Aviso.objects.exists())

    def test_copia_al_tutor_del_menor(self):
        menor(self.pac)
        autorizacion = self.decidir("Autorizada", porcentaje=Decimal("100"))
        self.assertEqual(enviados()[f"autorizacion-{autorizacion.pk}"], ["paciente@example.com", TUTOR])
        aviso = Aviso.objects.get(evento=catalogo.AUTORIZACION_OS)
        self.assertIn("tutor", aviso.mensaje)
        self.assertEqual(aviso.correos_copia, [TUTOR])
        self.assertEqual(Aviso.objects.count(), 1)                   # el Tutor no es Usuario: no tiene Aviso


class RemuestreoTests(AvisosBase):
    """V19 / ESC-43: Paciente y Médico, más el Tutor del menor (D-50)."""

    def test_muestra_insuficiente_avisa_paciente_medico_y_tutor(self):
        from extracciones.services import recibir_aviso_bot
        e = crear_estudio(EstadoEstudio.TURNO_SACADO, medico=self.medico, paciente_usuario=self.pac)
        menor(self.pac)
        centro = CentroDeExtraccion.objects.create(ubicacion="Centro", id_provincia=Provincia.objects.create(nombre="BA"))
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                     fecha_hora=timezone.now() - timedelta(hours=1))
        with self.captureOnCommitCallbacks(execute=True):
            muestra = recibir_aviso_bot(id_turno=turno.pk, volumen_ml=Decimal("1.5"))
        # D-50: pedidos separados; el Médico no recibe la copia ni la nota del Tutor.
        self.assertEqual(enviados()[f"remuestreo-{muestra.pk}-paciente"], ["paciente@example.com", TUTOR])
        self.assertEqual(enviados()[f"remuestreo-{muestra.pk}-medico"], ["medico@example.com"])
        al_medico = Aviso.objects.get(evento=catalogo.REMUESTREO, id_usuario=self.medico)
        self.assertNotIn("tutor", al_medico.mensaje)
        self.assertEqual(al_medico.correos_copia, [])
        self.assertEqual(set(Aviso.objects.filter(evento=catalogo.REMUESTREO).values_list("id_usuario", flat=True)),
                         {self.pac.pk, self.medico.pk})


class InformeYDatosCrudosTests(BaseResultados):
    """V15/ESC-24 a todos los Bioinformáticos; V18/ESC-26/27 al Médico y al Paciente, más el Tutor del menor."""

    def emitir(self, e):
        from resultados import services
        with self.captureOnCommitCallbacks(execute=True):
            return services.emitir_informe(actor=self.bio, id_estudio=e.pk, resultado="Negativo")

    def test_datos_crudos_a_todos_los_bioinformaticos(self):
        e = self.nuevo_estudio()
        self.recibir(e)
        self.assertEqual(sorted(enviados()[f"datos-crudos-{e.pk}"]), ["bio2@example.com", "bio@example.com"])

    def test_informe_a_medico_paciente_y_tutor_del_menor(self):
        e = self.en_analisis()
        menor(self.paciente)
        self.emitir(e)
        self.assertEqual(enviados()[f"informe-{e.pk}-paciente"], ["paciente@example.com", TUTOR])
        self.assertEqual(enviados()[f"informe-{e.pk}-medico"], ["medico@example.com"])

    def test_mayor_de_edad_sin_copia_aunque_tenga_correo_de_tutor(self):
        e = self.en_analisis()
        from pacientes.models import Paciente
        Paciente.objects.filter(id_usuario=self.paciente).update(correo_tutor=TUTOR)   # mayor: se evalúa al enviar (P-74)
        self.emitir(e)
        self.assertEqual(enviados()[f"informe-{e.pk}-paciente"], ["paciente@example.com"])


class PlazoVencidoTutorTests(AvisosBase):
    def test_plazo_vencido_con_copia_al_tutor(self):
        from gestion_economica.services import avisar_plazo_vencido
        e = crear_estudio(EstadoEstudio.POR_PAGAR, medico=self.medico, paciente_usuario=self.pac)
        menor(self.pac)
        presupuesto = Presupuesto.objects.create(id_estudio=e, importe=Decimal("500"))
        Presupuesto.objects.filter(pk=presupuesto.pk).update(fecha_creacion=timezone.now() - timedelta(days=_plazo_dias() + 5))
        e = type(e).objects.get(pk=e.pk)                 # Paciente fresco, con el correo del Tutor
        with self.captureOnCommitCallbacks(execute=True):
            self.assertTrue(avisar_plazo_vencido(e))
        clave = next(c for c in enviados() if c.startswith(f"plazo-vencido-{e.pk}-"))
        self.assertEqual(enviados()[clave], ["paciente@example.com", TUTOR])


class EstadoYReintentoTests(AvisosBase):
    """CT 2026-12-09: el resultado de cada pedido queda registrado; los fallidos se reintentan con su clave."""

    def enviar(self, clave="prueba-1", **extra):
        return avisar(evento=catalogo.INFORME_DISPONIBLE, usuarios=[self.pac], asunto="Asunto", mensaje="Mensaje",
                      clave=clave, **extra)

    def test_canal_correo_y_registro_enviado(self):
        self.assertTrue(self.enviar())
        aviso = Aviso.objects.get()
        self.assertEqual((aviso.canal, aviso.estado, aviso.asunto, aviso.intentos),
                         ("correo", Aviso.Estado.ENVIADO, "Asunto", 1))

    def test_falla_queda_registrada_y_el_reintento_la_envia(self):
        with mock.patch.object(avisos_stub.StubAvisos, "enviar_aviso", side_effect=IntegracionNoDisponible("caído")), \
                self.assertLogs("notificaciones", level="WARNING"):
            self.assertFalse(self.enviar(correos_adicionales=[TUTOR]))
        aviso = Aviso.objects.get()
        self.assertEqual((aviso.estado, aviso.error, aviso.correos_copia),
                         (Aviso.Estado.FALLIDO, "IntegracionNoDisponible", [TUTOR]))
        resultado = reintentar_avisos_fallidos()
        self.assertEqual((resultado["enviados"], resultado["fallidos"]), (1, 0))
        aviso.refresh_from_db()
        self.assertEqual((aviso.estado, aviso.intentos, aviso.error), (Aviso.Estado.ENVIADO, 2, ""))
        self.assertEqual(Aviso.objects.count(), 1)                    # misma fila, no duplica
        self.assertEqual(enviados()["prueba-1"], ["paciente@example.com", TUTOR])

    def test_tope_de_intentos_y_sin_contenido_no_se_reintentan(self):
        with mock.patch.object(avisos_stub.StubAvisos, "enviar_aviso", side_effect=IntegracionNoDisponible("caído")), \
                self.assertLogs("notificaciones", level="WARNING"):
            self.enviar(clave="agotado")
            avisar(evento=catalogo.CREDENCIALES, usuarios=[self.pac], asunto="Credenciales", mensaje="clave secreta",
                   clave="credenciales-x", guardar_contenido=False)
        Aviso.objects.filter(clave="agotado").update(intentos=5)
        resultado = reintentar_avisos_fallidos()
        self.assertEqual((resultado["enviados"], resultado["agotados"], resultado["sin_contenido"]), (0, 1, 1))
        self.assertEqual(Aviso.objects.get(clave="credenciales-x").mensaje, "")    # la contraseña no se guarda

    def test_mis_avisos_muestra_tambien_los_fallidos_con_su_estado(self):
        self.enviar(clave="ok")
        with mock.patch.object(avisos_stub.StubAvisos, "enviar_aviso", side_effect=IntegracionNoDisponible("caído")), \
                self.assertLogs("notificaciones", level="WARNING"):
            self.enviar(clave="mal")
        c = Client()
        c.force_login(self.pac)
        items = c.get("/api/notificaciones/mis-avisos").json()["items"]
        self.assertEqual(sorted((i["correo_enviado"], i["reenviable"]) for i in items), [(False, True), (True, False)])

    def test_comando(self):
        with mock.patch.object(avisos_stub.StubAvisos, "enviar_aviso", side_effect=IntegracionNoDisponible("caído")), \
                self.assertLogs("notificaciones", level="WARNING"):
            self.enviar()
        salida = StringIO()
        call_command("reintentar_avisos", stdout=salida)
        self.assertIn("Avisos reenviados: 1", salida.getvalue())

    @override_settings(SIMULACIONES_DEMO=True)
    def test_boton_de_la_demo_solo_administrativo(self):
        admin, c = usuario("admin-r", ADMINISTRATIVO), Client()
        c.force_login(admin)
        self.assertEqual(c.post("/api/simulaciones/avisos").status_code, 200)
        c.force_login(self.pac)
        self.assertEqual(c.post("/api/simulaciones/avisos").status_code, 403)

    @override_settings(SIMULACIONES_DEMO=False)
    def test_boton_apagado_404(self):
        c = Client()
        c.force_login(usuario("admin-s", ADMINISTRATIVO))
        self.assertEqual(c.post("/api/simulaciones/avisos").status_code, 404)


class CredencialesReemplazadasTests(AvisosBase):
    def test_reenvio_exitoso_reemplaza_el_fallido_y_no_queda_pendiente(self):
        with mock.patch.object(avisos_stub.StubAvisos, "enviar_aviso", side_effect=IntegracionNoDisponible("caído")),                 self.assertLogs("notificaciones", level="WARNING"):
            avisar(evento=catalogo.CREDENCIALES, usuarios=[self.pac], asunto="A", mensaje="clave 1",
                   clave="credenciales-1", guardar_contenido=False)
        self.assertTrue(avisar(evento=catalogo.CREDENCIALES, usuarios=[self.pac], asunto="A", mensaje="clave 2",
                               clave="reenvio-2", guardar_contenido=False))
        self.assertEqual(Aviso.objects.get(clave="credenciales-1").estado, Aviso.Estado.REEMPLAZADO)
        self.assertEqual(reintentar_avisos_fallidos()["sin_contenido"], 0)
        c = Client()
        c.force_login(self.pac)
        items = c.get("/api/notificaciones/mis-avisos").json()["items"]
        self.assertEqual([i["correo_enviado"] for i in items], [True])          # el reemplazado no se muestra

    def test_misma_clave_aceptada_otra_vez_no_duplica(self):
        self.assertTrue(avisar(evento=catalogo.INFORME_DISPONIBLE, usuarios=[self.pac], asunto="A", mensaje="M",
                               clave="dup"))
        self.assertTrue(avisar(evento=catalogo.INFORME_DISPONIBLE, usuarios=[self.pac], asunto="A", mensaje="M",
                               clave="dup"))
        self.assertEqual(Aviso.objects.filter(clave="dup").count(), 1)


class CatalogoTests(TestCase):
    def test_eventos_sin_identificadores_internos(self):
        import re
        e = types.SimpleNamespace(pk=7)
        textos = [*catalogo.EVENTOS, *catalogo.remuestreo_insuficiente(e), *catalogo.remuestreo_inutilizable(e),
                  *catalogo.datos_crudos(e), *catalogo.informe_disponible(e),
                  *catalogo.autorizacion_os(e, porcentaje=Decimal("70"), saldo=Decimal("150.00")),
                  *catalogo.plazo_vencido(e, vence=timezone.now(), opciones="Podés pedir un plazo nuevo.")]
        for texto in textos:
            self.assertIsNone(re.search(r"\b(ESC|D|P|CT|N|O|V|S)-?\d+\b(?!\.)", texto.replace("EST-0007", "")), texto)


class ReenvioDesdeElDetalleTests(AvisosBase):
    """Decisión del usuario del 2026-12-09: el detalle del Paciente dice si el Médico que lo dio de alta puede
    reenviarle las credenciales (todavía no ingresó)."""

    def test_campos_del_detalle(self):
        from pacientes.models import Paciente
        e = crear_estudio(EstadoEstudio.CREADO, medico=self.medico, paciente_usuario=self.pac)
        Paciente.objects.filter(pk=e.id_paciente_id).update(id_medico_alta=self.medico)
        type(self.pac).objects.filter(pk=self.pac.pk).update(debe_cambiar_contrasena=True)
        c = Client()
        c.force_login(self.medico)
        r = c.get(f"/api/pacientes/{e.id_paciente_id}").json()
        self.assertEqual((r["alta_propia"], r["credenciales_reenviables"]), (True, True))
        type(self.pac).objects.filter(pk=self.pac.pk).update(debe_cambiar_contrasena=False)
        self.assertFalse(c.get(f"/api/pacientes/{e.id_paciente_id}").json()["credenciales_reenviables"])


class SinCorreoTests(AvisosBase):
    def test_reintento_sin_correo_suma_el_intento(self):
        with mock.patch.object(avisos_stub.StubAvisos, "enviar_aviso", side_effect=IntegracionNoDisponible("caído")), \
                self.assertLogs("notificaciones", level="WARNING"):
            avisar(evento=catalogo.INFORME_DISPONIBLE, usuarios=[self.pac], asunto="A", mensaje="M", clave="sin-correo")
        from usuarios.models import Persona
        Persona.objects.filter(pk=self.pac.id_persona_id).update(correo=None)
        with self.assertLogs("notificaciones", level="WARNING"):
            reintentar_avisos_fallidos()
        self.assertEqual(Aviso.objects.get(clave="sin-correo").intentos, 2)
