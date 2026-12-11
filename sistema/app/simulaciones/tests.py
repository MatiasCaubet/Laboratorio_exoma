"""Botones de simulación de la demo (CT, 2026-12-08). Plan: plans/features/simulaciones/plan-botones-demo.md."""
from datetime import date, datetime, timedelta
from unittest import mock
from zoneinfo import ZoneInfo

from django.test import Client, TestCase, override_settings
from django.utils import timezone

from config.factories import estudio as crear_estudio, usuario
from estudios.estados import EstadoEstudio
from extracciones.models import CentroDeExtraccion, Muestra, Provincia, Turno
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE, TRANSPORTISTA

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
BOTONES = ["inasistencias", "retiros-fedex", "autorizaciones-ministerio", "plazos-vencidos", "avisos", "feriados"]


@override_settings(SIMULACIONES_DEMO=True)
class SimulacionesTests(TestCase):
    def setUp(self):
        self.admin = usuario("admin-s", ADMINISTRATIVO)
        self.trans = usuario("trans-s", TRANSPORTISTA)
        self.medico = usuario("med-s", MEDICO_TRATANTE)
        self.provincia = Provincia.objects.create(nombre="Buenos Aires", id_usuario=self.trans)
        self.centro = CentroDeExtraccion.objects.create(nombre="Centro", ubicacion="Dir", id_provincia=self.provincia)
        self.a = Client()
        self.a.force_login(self.admin)

    def test_estado_y_permisos(self):
        self.assertEqual(self.a.get("/api/simulaciones/estado").json(), {"activas": True})
        self.assertEqual(Client().post("/api/simulaciones/inasistencias").status_code, 401)
        otro = Client()
        otro.force_login(self.medico)
        self.assertEqual(otro.post("/api/simulaciones/inasistencias").status_code, 403)

    @override_settings(SIMULACIONES_DEMO=False)
    def test_apagadas_responden_404(self):
        self.assertEqual(self.a.get("/api/simulaciones/estado").json(), {"activas": False})
        for boton in BOTONES:
            self.assertEqual(self.a.post(f"/api/simulaciones/{boton}").status_code, 404, boton)
        self.assertEqual(self.a.get("/api/extracciones/simulacion/turnos-sin-aviso").status_code, 404)

    def test_botones_responden_un_resumen(self):
        with mock.patch("extracciones.calendario.actualizar_anio", return_value=None):
            for boton in BOTONES:
                r = self.a.post(f"/api/simulaciones/{boton}")
                self.assertEqual(r.status_code, 200, boton)
                self.assertTrue(r.json()["mensaje"])

    def test_inasistencias_marca_turnos_vencidos(self):
        e = crear_estudio(EstadoEstudio.TURNO_SACADO, medico=self.medico, paciente_usuario=usuario("pac-s", PACIENTE))
        Turno.objects.create(id_estudio=e, id_centro_de_extraccion=self.centro,
                             fecha_hora=timezone.now() - timedelta(days=1))
        r = self.a.post("/api/simulaciones/inasistencias")
        self.assertIn("Inasistencias registradas: 1", r.json()["mensaje"])

    def test_aviso_del_centro(self):
        e = crear_estudio(EstadoEstudio.TURNO_SACADO, medico=self.medico, paciente_usuario=usuario("pac-a", PACIENTE))
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=self.centro,
                                     fecha_hora=timezone.now() - timedelta(hours=1))
        pendientes = self.a.get("/api/extracciones/simulacion/turnos-sin-aviso").json()
        self.assertEqual([t["id_turno"] for t in pendientes["items"]], [turno.pk])
        with mock.patch("notificaciones.services.avisar"), self.captureOnCommitCallbacks(execute=True):
            r = self.a.post(f"/api/extracciones/simulacion/turnos/{turno.pk}/aviso-centro", {"volumen_ml": "1.5"},
                            content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.json()["insuficiente"])
        self.assertTrue(Muestra.objects.filter(id_turno=turno).exists())
        self.assertEqual(self.a.get("/api/extracciones/simulacion/turnos-sin-aviso").json()["count"], 0)
        repetido = self.a.post(f"/api/extracciones/simulacion/turnos/{turno.pk}/aviso-centro", {},
                               content_type="application/json")
        self.assertEqual(repetido.status_code, 409)
