"""Tests de la bandeja del Administrativo y de los Avisos internos (fase 12, t-3-12-1 y t-3-12-3)."""
from decimal import Decimal

from django.test import Client, TestCase
from django.utils import timezone

from config.factories import estudio, usuario
from estudios.estados import EstadoEstudio
from gestion_economica.models import Autorizacion, Presupuesto
from logistica.models import SampleSet
from usuarios.roles import ADMINISTRATIVO, BIOINFORMATICO, MEDICO_TRATANTE, PACIENTE

from .models import Aviso


class BaseNotificaciones(TestCase):
    def setUp(self):
        self.admin = usuario("admin-bandeja", ADMINISTRATIVO)
        self.medico = usuario("medico-bandeja", MEDICO_TRATANTE)
        self._n = 0

    def nuevo_estudio(self, estado):
        self._n += 1
        return estudio(estado, medico=self.medico, paciente_usuario=usuario(f"pac-{self._n}", PACIENTE))

    def cliente(self, actor=None):
        c = Client()
        if actor:
            c.force_login(actor)
        return c


class BandejaTests(BaseNotificaciones):
    def setUp(self):
        super().setUp()
        ahora = timezone.now()
        # presupuesto: Creado sin Presupuesto (cuenta 1); el que ya tiene Presupuesto no cuenta.
        self.sin_presupuesto = self.nuevo_estudio(EstadoEstudio.CREADO)
        Presupuesto.objects.create(id_estudio=self.nuevo_estudio(EstadoEstudio.CREADO), importe=Decimal("500"))
        # autorizacion_os: Pendiente sin decisión y Pendiente rechazado cuentan; el autorizado no.
        self.nuevo_estudio(EstadoEstudio.PENDIENTE_AUTORIZACION)
        rechazado = self.nuevo_estudio(EstadoEstudio.PENDIENTE_AUTORIZACION)
        Autorizacion.objects.create(id_estudio=rechazado, resultado=Autorizacion.Resultado.RECHAZADA)
        autorizado = self.nuevo_estudio(EstadoEstudio.PENDIENTE_AUTORIZACION)
        Autorizacion.objects.create(id_estudio=autorizado, resultado=Autorizacion.Resultado.AUTORIZADA)
        # lotes: uno por etapa, más uno abierto que no está en ningún grupo.
        SampleSet.objects.create()
        self.esperando = SampleSet.objects.create(fecha_listo_envio=ahora)
        SampleSet.objects.create(fecha_listo_envio=ahora, fecha_autorizacion_ministerio=ahora)
        SampleSet.objects.create(fecha_listo_envio=ahora, fecha_autorizacion_ministerio=ahora, sellado=True)
        SampleSet.objects.create(fecha_listo_envio=ahora, fecha_autorizacion_ministerio=ahora, sellado=True,
                                 id_retiro_fedex="R-1")

    def test_conteos_por_grupo_y_ministerio_solo_lectura(self):
        r = self.cliente(self.admin).get("/api/notificaciones/bandeja")
        self.assertEqual(r.status_code, 200)
        grupos = {g["clave"]: g for g in r.json()}
        self.assertEqual({k: g["cantidad"] for k, g in grupos.items()},
                         {"presupuesto": 1, "autorizacion_os": 2, "sellado": 1, "retiro": 1, "ministerio": 1})
        self.assertTrue(grupos["ministerio"]["solo_lectura"])
        self.assertFalse(any(g["solo_lectura"] for k, g in grupos.items() if k != "ministerio"))

    def test_elementos_de_un_grupo(self):
        r = self.cliente(self.admin).get("/api/notificaciones/bandeja/presupuesto")
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(cuerpo["count"], 1)
        item = cuerpo["items"][0]
        self.assertEqual((item["tipo"], item["id"], item["codigo"]),
                         ("estudio", self.sin_presupuesto.pk, f"EST-{self.sin_presupuesto.pk:04d}"))
        lote = self.cliente(self.admin).get("/api/notificaciones/bandeja/ministerio").json()["items"][0]
        self.assertEqual((lote["tipo"], lote["id"]), ("sample_set", self.esperando.pk))

    def test_no_transiciona_estados(self):
        self.cliente(self.admin).get("/api/notificaciones/bandeja")
        self.sin_presupuesto.refresh_from_db()
        self.assertEqual(self.sin_presupuesto.estado, EstadoEstudio.CREADO)

    def test_grupo_inexistente_404(self):
        self.assertEqual(self.cliente(self.admin).get("/api/notificaciones/bandeja/otro").status_code, 404)

    def test_paginacion(self):
        for _ in range(21):
            self.nuevo_estudio(EstadoEstudio.CREADO)
        c = self.cliente(self.admin)
        primera = c.get("/api/notificaciones/bandeja/presupuesto").json()
        segunda = c.get("/api/notificaciones/bandeja/presupuesto?page=2").json()
        self.assertEqual(primera["count"], 22)
        self.assertEqual((len(primera["items"]), len(segunda["items"])), (20, 2))

    def test_permisos(self):
        for ruta in ("/api/notificaciones/bandeja", "/api/notificaciones/bandeja/presupuesto"):
            self.assertEqual(self.cliente().get(ruta).status_code, 401)
            for rol in (MEDICO_TRATANTE, PACIENTE, BIOINFORMATICO):
                actor = usuario(f"otro-{rol}-{ruta.count('/')}", rol)
                self.assertEqual(self.cliente(actor).get(ruta).status_code, 403, (ruta, rol))


class MisAvisosTests(BaseNotificaciones):
    def test_solo_avisos_propios_ordenados(self):
        e = self.nuevo_estudio(EstadoEstudio.INFORMADO)
        otro = usuario("otro-avisos", PACIENTE)
        ahora = timezone.now()
        viejo = Aviso.objects.create(evento="Informe disponible", canal="correo", fecha_envio=ahora - timezone.timedelta(days=1),
                                     id_usuario=self.medico, id_estudio=e)
        nuevo = Aviso.objects.create(evento="Remuestreo", canal="correo", fecha_envio=ahora, id_usuario=self.medico)
        Aviso.objects.create(evento="Informe disponible", canal="correo", fecha_envio=ahora, id_usuario=otro, id_estudio=e)
        r = self.cliente(self.medico).get("/api/notificaciones/mis-avisos")
        self.assertEqual(r.status_code, 200)
        items = r.json()["items"]
        self.assertEqual([i["id"] for i in items], [nuevo.pk, viejo.pk])
        self.assertIsNone(items[0]["codigo_estudio"])
        self.assertEqual(items[1]["codigo_estudio"], f"EST-{e.pk:04d}")

    def test_sin_sesion_401(self):
        self.assertEqual(self.cliente().get("/api/notificaciones/mis-avisos").status_code, 401)
