"""Tests de la fase 11 (resultados). Plan: plans/fases/11-resultados.md, «Cómo se verifica».

Integraciones forzadas a stub y MEDIA_ROOT temporal: ningún test llama a servicios reales ni escribe
fuera del directorio temporal.
"""
import os
from io import StringIO
import shutil
import tempfile
from datetime import date, timedelta
from unittest import mock

from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from config.errores import (
    DatosInvalidos, ErrorDeDominio, IntegracionNoDisponible, RecursoNoEncontrado, TransicionInvalida,
)
from config.factories import estudio as crear_estudio, usuario
from estudios.estados import EstadoEstudio
from estudios.models import CambioDeEstado, Gen, Incluye, Investiga, Patologia, SeRegistran, Variante
from integraciones.apigen.protocolo import PaginaVariantes, VarianteGenetica
from integraciones.avisos import stub as avisos_stub
from notificaciones.models import Aviso
from usuarios.roles import ADMINISTRATIVO, BIOINFORMATICO, MEDICO_TRATANTE, PACIENTE

from . import services
from .controller import TAMANIO_PAGINA
from .models import Informe

MEDIA_TMP = tempfile.mkdtemp(prefix="exoma-tests-")
ENTORNO = {"INTEGRACION_APIGEN_MODO": "stub", "INTEGRACION_AVISOS_MODO": "stub"}


def tearDownModule():
    shutil.rmtree(MEDIA_TMP, ignore_errors=True)


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class BaseResultados(TestCase):
    contador = 0

    def setUp(self):
        entorno = mock.patch.dict(os.environ, ENTORNO)
        entorno.start()
        self.addCleanup(entorno.stop)
        avisos_stub.reiniciar()
        self.medico = usuario("medico-r", MEDICO_TRATANTE, correo="medico@example.com")
        self.paciente = usuario("paciente-r", PACIENTE, correo="paciente@example.com")
        self.bio = usuario("bio-r", BIOINFORMATICO, correo="bio@example.com")
        self.otro_bio = usuario("bio-otro", BIOINFORMATICO, correo="bio2@example.com")
        self.pompe = Patologia.objects.create(nombre="Pompe")
        self.fabry = Patologia.objects.create(nombre="Fabry")
        self.gaa = Gen.objects.create(nombre="GAA")

    def nuevo_estudio(self, estado=EstadoEstudio.PROCESANDO, *, patologia=None, nacimiento=date(2000, 1, 1),
                      paciente=None, medico=None):
        BaseResultados.contador += 1
        paciente = paciente or usuario(f"pac-{BaseResultados.contador}", PACIENTE)
        e = crear_estudio(estado, medico=medico or self.medico, paciente_usuario=paciente, nacimiento=nacimiento)
        Investiga.objects.create(id_estudio=e, id_patologia=patologia or self.pompe)
        Incluye.objects.create(id_estudio=e, id_gen=self.gaa)
        return e

    def recibir(self, e):
        with self.captureOnCommitCallbacks(execute=True):
            return services.recibir_datos_crudos(id_estudio=e.pk)

    def en_analisis(self, **kwargs):
        e = self.nuevo_estudio(paciente=kwargs.pop("paciente", self.paciente), **kwargs)
        self.recibir(e)
        services.tomar(actor=self.bio, id_estudio=e.pk)
        return e


class RecepcionTests(BaseResultados):
    def test_esc24_recibe_datos_crudos_y_avisa_a_bioinformaticos(self):
        e = self.nuevo_estudio()
        self.recibir(e)
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.DATOS_RECIBIDOS)
        self.assertIsNotNone(e.fecha_recepcion_datos_crudos)
        with e.archivo_datos_crudos.open("rb") as f:
            self.assertTrue(f.read().startswith(b">SIMULADO"))
        self.assertTrue(CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.DATOS_RECIBIDOS).exists())
        avisados = set(Aviso.objects.filter(id_estudio=e).values_list("id_usuario__login", flat=True))
        self.assertEqual(avisados, {"bio-r", "bio-otro"})

    def test_p03_no_recibe_fuera_de_procesamiento_sin_archivo(self):
        e = self.nuevo_estudio(EstadoEstudio.EN_VIAJE)
        with self.assertRaises(TransicionInvalida):
            services.recibir_datos_crudos(id_estudio=e.pk)
        e.refresh_from_db()
        self.assertFalse(e.archivo_datos_crudos)

    def test_comando_simular_entrega_facility(self):
        e = self.nuevo_estudio()
        with self.captureOnCommitCallbacks(execute=True):
            call_command("simular_entrega_facility", "--todos", stdout=StringIO())
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.DATOS_RECIBIDOS)


class BandejaYTomaTests(BaseResultados):
    def test_esc25_pompe_urgente_primero(self):
        comun = self.nuevo_estudio(patologia=self.fabry)
        self.recibir(comun)
        urgente = self.nuevo_estudio(nacimiento=timezone.localdate() - timedelta(days=30))
        self.recibir(urgente)
        bandeja = services.bandeja(actor=self.bio)
        self.assertEqual([e.pk for e in bandeja], [urgente.pk, comun.pk])
        self.assertTrue(bandeja[0].pompe_urgente)

    def test_doble_toma_409(self):
        e = self.nuevo_estudio()
        self.recibir(e)
        services.tomar(actor=self.bio, id_estudio=e.pk)
        with self.assertRaises(TransicionInvalida):
            services.tomar(actor=self.otro_bio, id_estudio=e.pk)
        self.assertEqual(services.bandeja(actor=self.bio), [])

    def test_otro_bioinformatico_no_ve_el_detalle(self):
        e = self.en_analisis()
        with self.assertRaises(RecursoNoEncontrado):
            services.detalle_estudio(actor=self.otro_bio, id_estudio=e.pk)


class VariantesTests(BaseResultados):
    def test_v17_registra_clasificacion_informada_por_la_api(self):
        e = self.en_analisis()
        pagina = services.variantes_disponibles(actor=self.bio, id_estudio=e.pk, gen="gaa", limite=5, desplazamiento=0)
        elegida = pagina.variantes[0]
        registro = services.registrar_variante_informada(actor=self.bio, id_estudio=e.pk, gen="GAA",
                                                         identificador=elegida.identificador)
        self.assertEqual(registro.clasificacion, elegida.clasificacion)
        # Registrar dos veces no duplica (UniqueConstraint + update_or_create).
        services.registrar_variante_informada(actor=self.bio, id_estudio=e.pk, gen="GAA",
                                              identificador=elegida.identificador)
        self.assertEqual(Variante.objects.filter(nombre=elegida.identificador).count(), 1)
        self.assertEqual(SeRegistran.objects.filter(id_estudio=e).count(), 1)

    def test_gen_no_incluido_400(self):
        e = self.en_analisis()
        with self.assertRaises(ErrorDeDominio) as ctx:
            services.variantes_disponibles(actor=self.bio, id_estudio=e.pk, gen="GLA", limite=5, desplazamiento=0)
        self.assertEqual(ctx.exception.status_code, 400)

    def test_identificador_no_informado_422(self):
        e = self.en_analisis()
        with self.assertRaises(DatosInvalidos):
            services.registrar_variante_informada(actor=self.bio, id_estudio=e.pk, gen="GAA",
                                                  identificador="GAA:c.999INVENTADA")

    def test_p35_clasificacion_nula_422(self):
        e = self.en_analisis()
        cliente = mock.Mock()
        cliente.variantes_por_gen.return_value = PaginaVariantes(
            gen="GAA", variantes=[VarianteGenetica("GAA:c.1A>G", "c.1A>G", None, None)],
            total=1, limite=1, desplazamiento=0)
        with self.assertRaises(DatosInvalidos):
            services.registrar_variante_informada(actor=self.bio, id_estudio=e.pk, gen="GAA",
                                                  identificador="GAA:c.1A>G", cliente_apigen=cliente)
        self.assertFalse(SeRegistran.objects.filter(id_estudio=e).exists())


class InformeTests(BaseResultados):
    def emitir(self, e, resultado="Negativo"):
        with self.captureOnCommitCallbacks(execute=True):
            return services.emitir_informe(actor=self.bio, id_estudio=e.pk, resultado=resultado)

    def test_esc26_emite_con_variantes_y_avisa(self):
        e = self.en_analisis()
        variante = services.variantes_disponibles(actor=self.bio, id_estudio=e.pk, gen="GAA",
                                                  limite=1, desplazamiento=0).variantes[0]
        services.registrar_variante_informada(actor=self.bio, id_estudio=e.pk, gen="GAA",
                                              identificador=variante.identificador)
        informe = self.emitir(e, "Positivo")
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.INFORMADO)
        self.assertEqual(e.resultado, "Positivo")
        self.assertTrue(CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.INFORMADO).exists())
        with informe.archivo_pdf.open("rb") as f:
            self.assertTrue(f.read().startswith(b"%PDF-1.4"))
        avisados = set(Aviso.objects.filter(id_estudio=e, evento=services.EVENTO_INFORME)
                       .values_list("id_usuario__login", flat=True))
        self.assertEqual(avisados, {"medico-r", "paciente-r"})

    def test_esc27_sin_variantes_se_emite(self):
        e = self.en_analisis()
        self.emitir(e)
        self.assertEqual(Informe.objects.filter(id_estudio=e).count(), 1)

    def test_resultado_vacio_422_y_segunda_emision_409(self):
        e = self.en_analisis()
        with self.assertRaises(DatosInvalidos):
            self.emitir(e, "   ")
        with self.assertRaises(DatosInvalidos):          # O38: solo Positivo o Negativo
            self.emitir(e, "Portador")
        self.emitir(e)
        with self.assertRaises(TransicionInvalida):
            self.emitir(e)

    def test_aviso_fallido_no_revierte_el_informe(self):
        e = self.en_analisis()
        with mock.patch("integraciones.avisos.stub.StubAvisos.enviar_aviso",
                        side_effect=IntegracionNoDisponible("caído")):
            self.emitir(e)
        e.refresh_from_db()
        self.assertEqual(e.estado, EstadoEstudio.INFORMADO)
        # CT 2026-12-09: la falla queda registrada como fallida (para reintentar), sin revertir el informe.
        avisos = Aviso.objects.filter(id_estudio=e, evento=services.EVENTO_INFORME)
        self.assertTrue(avisos.exists())
        self.assertEqual(set(avisos.values_list("estado", flat=True)), {Aviso.Estado.FALLIDO})


class AccesoInformeTests(BaseResultados):
    """ESC-28 y D-26."""

    def setUp(self):
        super().setUp()
        self.e = self.en_analisis()
        with self.captureOnCommitCallbacks(execute=True):
            services.emitir_informe(actor=self.bio, id_estudio=self.e.pk, resultado="Negativo")

    def test_descargan_paciente_medico_y_bioinformatico_asignado(self):
        for actor in (self.paciente, self.medico, self.bio):
            pdf, _ = services.obtener_informe_pdf(actor=actor, id_estudio=self.e.pk)
            self.assertTrue(pdf.startswith(b"%PDF"))

    def test_otros_reciben_404(self):
        ajenos = (usuario("otro-pac", PACIENTE), usuario("otro-med", MEDICO_TRATANTE), self.otro_bio,
                  usuario("admin-r", ADMINISTRATIVO))
        for actor in ajenos:
            with self.assertRaises(RecursoNoEncontrado):
                services.obtener_informe_pdf(actor=actor, id_estudio=self.e.pk)

    def test_archivo_faltante_da_404_claro_y_queda_en_el_log(self):
        """Un Informe sin su archivo (borrado o datos de demostración) no rompe la descarga con un 500."""
        from resultados.models import Informe
        informe = Informe.objects.get(id_estudio=self.e)
        informe.archivo_pdf.delete(save=False)
        with self.assertLogs("resultados", level="ERROR"), \
                self.assertRaisesMessage(RecursoNoEncontrado, "no está disponible"):
            services.obtener_informe_pdf(actor=self.paciente, id_estudio=self.e.pk)
        c = Client()
        c.force_login(self.paciente)
        with self.assertLogs("resultados", level="ERROR"):
            r = c.get(f"/api/resultados/estudios/{self.e.pk}/informe.pdf")
        self.assertEqual(r.status_code, 404)
        self.assertIn("no está disponible", r.json()["detail"])

    def test_demo_genera_solo_los_pdf_faltantes_de_la_demo(self):
        """cargar_demo_metricas --solo-pdfs: genera el PDF de los informes de la demo sin archivo y no toca los reales."""
        from django.core.management import call_command
        from resultados.models import Informe
        informe = Informe.objects.get(id_estudio=self.e)
        real_sin_archivo = informe.archivo_pdf.name
        informe.archivo_pdf.delete(save=False)
        Informe.objects.filter(pk=informe.pk).update(archivo_pdf=f"informes/demo-{self.e.pk}.pdf")
        salida = StringIO()
        with self.settings(DEBUG=True):
            call_command("cargar_demo_metricas", base_local=True, solo_pdfs=True, stdout=salida)
        self.assertIn("generados: 1", salida.getvalue())
        pdf, _ = services.obtener_informe_pdf(actor=self.paciente, id_estudio=self.e.pk)
        self.assertTrue(pdf.startswith(b"%PDF"))
        # Un informe real (no demo) sin archivo no se regenera.
        Informe.objects.filter(pk=informe.pk).update(archivo_pdf=real_sin_archivo)
        segunda = StringIO()
        with self.settings(DEBUG=True):
            call_command("cargar_demo_metricas", base_local=True, solo_pdfs=True, stdout=segunda)
        self.assertIn("generados: 0", segunda.getvalue())

    def test_pdf_del_informe_reutiliza_el_armado_del_emitido(self):
        from resultados import queries
        pdf = services.pdf_del_informe(queries.estudio_completo(self.e.pk))
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_historial_por_rol(self):
        self.assertEqual([e.pk for e in services.historial(actor=self.paciente)], [self.e.pk])
        self.assertEqual([e.pk for e in services.historial(actor=self.medico)], [self.e.pk])
        self.assertEqual(list(services.historial(actor=usuario("otro-med2", MEDICO_TRATANTE))), [])


class ApiResultadosTests(BaseResultados):
    """Contrato HTTP: 200/201, 401, 403, 404, 409, 422 y 503."""

    def cliente(self, actor=None):
        c = Client()
        if actor:
            c.force_login(actor)
        return c

    def test_flujo_http_completo(self):
        e = self.nuevo_estudio(paciente=self.paciente)
        self.recibir(e)
        bio = self.cliente(self.bio)
        r = bio.get("/api/resultados/bandeja")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["items"][0]["id_estudio"], e.pk)
        self.assertEqual(bio.post(f"/api/resultados/estudios/{e.pk}/tomar").status_code, 200)
        self.assertEqual(self.cliente(self.otro_bio).post(f"/api/resultados/estudios/{e.pk}/tomar").status_code, 409)
        detalle = bio.get(f"/api/resultados/estudios/{e.pk}").json()
        self.assertEqual(detalle["genes"][0]["nombre"], "GAA")
        self.assertEqual(bio.get(f"/api/resultados/estudios/{e.pk}/datos-crudos").status_code, 200)
        r = bio.get(f"/api/resultados/estudios/{e.pk}/genes/GAA/variantes", {"limite": 2})
        self.assertTrue(r.json()["simulado"])
        identificador = r.json()["variantes"][0]["identificador"]
        r = bio.post(f"/api/resultados/estudios/{e.pk}/variantes",
                     {"gen": "GAA", "identificador": identificador}, content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(bio.post(f"/api/resultados/estudios/{e.pk}/informe", {"resultado": ""},
                                  content_type="application/json").status_code, 422)
        with self.captureOnCommitCallbacks(execute=True):
            r = bio.post(f"/api/resultados/estudios/{e.pk}/informe", {"resultado": "Positivo"},
                         content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(bio.get("/api/resultados/informados").json()["items"][0]["id_estudio"], e.pk)
        historial = self.cliente(self.paciente).get("/api/resultados/historial").json()
        self.assertTrue(historial["items"][0]["informe_disponible"])
        self.assertNotIn("bioinformatico", str(historial["items"][0]))
        r = self.cliente(self.paciente).get(f"/api/resultados/estudios/{e.pk}/informe.pdf")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/pdf")

    def test_historial_paginado(self):
        # Página 1: TAMANIO_PAGINA ítems en orden descendente; página 2 con el sobrante.
        creados = []
        for _ in range(TAMANIO_PAGINA + 1):
            creados.append(self.nuevo_estudio(paciente=self.paciente).pk)
        esperado = sorted(creados, reverse=True)
        r = self.cliente(self.paciente).get("/api/resultados/historial")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["count"], TAMANIO_PAGINA + 1)
        self.assertEqual(len(data["items"]), TAMANIO_PAGINA)
        self.assertEqual([e["id_estudio"] for e in data["items"]], esperado[:TAMANIO_PAGINA])
        r2 = self.cliente(self.paciente).get("/api/resultados/historial?page=2")
        self.assertEqual(r2.status_code, 200)
        data2 = r2.json()
        self.assertEqual(len(data2["items"]), 1)
        self.assertEqual(data2["items"][0]["id_estudio"], esperado[TAMANIO_PAGINA])
        self.assertEqual(data2["count"], TAMANIO_PAGINA + 1)
        r3 = self.cliente(self.paciente).get("/api/resultados/historial?page=999")
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.json()["items"], [])
        self.assertEqual(r3.json()["count"], TAMANIO_PAGINA + 1)

    def test_historial_page_size_tope(self):
        # page_size=100 excede NINJA_MAX_PER_PAGE_SIZE (25): debe devolver exactamente TAMANIO_PAGINA.
        creados = []
        for _ in range(TAMANIO_PAGINA + 1):
            creados.append(self.nuevo_estudio(paciente=self.paciente).pk)
        esperado = sorted(creados, reverse=True)
        r = self.cliente(self.paciente).get("/api/resultados/historial?page=1&page_size=100")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(len(data["items"]), TAMANIO_PAGINA)
        self.assertEqual(data["count"], TAMANIO_PAGINA + 1)
        self.assertEqual([e["id_estudio"] for e in data["items"]], esperado[:TAMANIO_PAGINA])

    def test_historial_detalle_paciente_dueno_200(self):
        e = self.nuevo_estudio(paciente=self.paciente, estado=EstadoEstudio.INFORMADO)
        r = self.cliente(self.paciente).get(f"/api/resultados/historial/{e.pk}")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["id_estudio"], e.pk)
        self.assertEqual(data["medico_tratante"], self.medico.nombre_completo)

    def test_historial_detalle_estudio_otro_paciente_404(self):
        e = self.nuevo_estudio(paciente=usuario("pac-otro", PACIENTE))
        self.assertEqual(self.cliente(self.paciente).get(f"/api/resultados/historial/{e.pk}").status_code, 404)

    def test_historial_detalle_id_inexistente_404(self):
        self.assertEqual(self.cliente(self.paciente).get("/api/resultados/historial/99999").status_code, 404)

    def test_historial_detalle_sin_sesion_401(self):
        e = self.nuevo_estudio(paciente=self.paciente)
        self.assertEqual(self.cliente().get(f"/api/resultados/historial/{e.pk}").status_code, 401)

    def test_historial_detalle_rol_sin_acceso_403(self):
        e = self.nuevo_estudio(paciente=self.paciente)
        self.assertEqual(self.cliente(self.bio).get(f"/api/resultados/historial/{e.pk}").status_code, 403)
        admin = usuario("admin-r", ADMINISTRATIVO)
        self.assertEqual(self.cliente(admin).get(f"/api/resultados/historial/{e.pk}").status_code, 403)

    def test_historial_detalle_medico_ve_su_estudio_200(self):
        e = self.nuevo_estudio(medico=self.medico, estado=EstadoEstudio.INFORMADO)
        r = self.cliente(self.medico).get(f"/api/resultados/historial/{e.pk}")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["id_estudio"], e.pk)
        self.assertEqual(data["medico_tratante"], self.medico.nombre_completo)

    def test_historial_detalle_medico_estudio_otro_medico_404(self):
        otro_medico = usuario("medico-otro", MEDICO_TRATANTE)
        e = self.nuevo_estudio(medico=otro_medico, estado=EstadoEstudio.INFORMADO)
        self.assertEqual(self.cliente(self.medico).get(f"/api/resultados/historial/{e.pk}").status_code, 404)

    def test_401_403_404(self):
        e = self.en_analisis()
        self.assertEqual(self.cliente().get("/api/resultados/bandeja").status_code, 401)
        self.assertEqual(self.cliente(self.paciente).get("/api/resultados/bandeja").status_code, 403)
        self.assertEqual(self.cliente(self.bio).get("/api/resultados/historial").status_code, 403)
        self.assertEqual(self.cliente(self.otro_bio).get(f"/api/resultados/estudios/{e.pk}").status_code, 404)
        self.assertEqual(self.cliente(self.paciente).get(f"/api/resultados/estudios/{e.pk}/informe.pdf").status_code,
                         404)

    def test_apigen_caido_503(self):
        e = self.en_analisis()
        with mock.patch("integraciones.apigen.stub.StubApigen.variantes_por_gen",
                        side_effect=IntegracionNoDisponible("caído")):
            r = self.cliente(self.bio).get(f"/api/resultados/estudios/{e.pk}/genes/GAA/variantes")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["detail"], "Servicio externo no disponible.")


class MatrizEndpointsTests(BaseResultados):
    """Mínimo por endpoint del plan (401, 403 por rol, 404 ajeno, 409 de estado, 422 de entrada)."""

    def setUp(self):
        super().setUp()
        self.e = self.en_analisis()
        self.base = f"/api/resultados/estudios/{self.e.pk}"

    def pedir(self, actor, metodo, ruta, datos=None):
        c = Client()
        if actor:
            c.force_login(actor)
        if metodo == "get":
            return c.get(ruta)
        return c.post(ruta, datos or {}, content_type="application/json")

    def rutas_bio(self):
        return [
            ("get", "/api/resultados/bandeja", None), ("get", "/api/resultados/en-analisis", None),
            ("get", "/api/resultados/informados", None), ("post", f"{self.base}/tomar", None),
            ("get", self.base, None), ("get", f"{self.base}/datos-crudos", None),
            ("get", f"{self.base}/genes/GAA/variantes", None),
            ("post", f"{self.base}/variantes", {"gen": "GAA", "identificador": "GAA:c.100SIM>T"}),
            ("post", f"{self.base}/informe", {"resultado": "Negativo"}),
        ]

    def test_401_sin_sesion_en_todos(self):
        rutas = self.rutas_bio() + [("get", "/api/resultados/historial", None), ("get", f"/api/resultados/historial/{self.e.pk}", None), ("get", f"{self.base}/informe.pdf", None)]
        for metodo, ruta, datos in rutas:
            with self.subTest(ruta=ruta):
                self.assertEqual(self.pedir(None, metodo, ruta, datos).status_code, 401)

    def test_403_por_rol(self):
        for metodo, ruta, datos in self.rutas_bio():
            with self.subTest(ruta=ruta):
                self.assertEqual(self.pedir(self.paciente, metodo, ruta, datos).status_code, 403)
        self.assertEqual(self.pedir(self.bio, "get", "/api/resultados/historial").status_code, 403)
        self.assertEqual(self.pedir(self.bio, "get", f"/api/resultados/historial/{self.e.pk}").status_code, 403)

    def test_404_bioinformatico_ajeno(self):
        rutas = [("get", self.base, None), ("get", f"{self.base}/datos-crudos", None),
                 ("get", f"{self.base}/genes/GAA/variantes", None),
                 ("post", f"{self.base}/variantes", {"gen": "GAA", "identificador": "GAA:c.100SIM>T"}),
                 ("post", f"{self.base}/informe", {"resultado": "Negativo"}),
                 ("get", f"{self.base}/informe.pdf", None)]
        for metodo, ruta, datos in rutas:
            with self.subTest(ruta=ruta):
                self.assertEqual(self.pedir(self.otro_bio, metodo, ruta, datos).status_code, 404)
        self.assertEqual(self.pedir(self.bio, "post", "/api/resultados/estudios/99999/tomar").status_code, 404)

    def test_422_entrada(self):
        self.assertEqual(self.pedir(self.bio, "post", f"{self.base}/variantes", {"gen": "GAA"}).status_code, 422)
        self.assertEqual(self.pedir(self.bio, "post", f"{self.base}/informe", {"resultado": ""}).status_code, 422)
        self.assertEqual(self.pedir(self.bio, "post", f"{self.base}/informe", {"resultado": "Portador"}).status_code, 422)
        self.assertEqual(self.pedir(self.bio, "get", f"{self.base}/genes/GAA/variantes?limite=0").status_code, 422)

    def test_409_fuera_de_analisis(self):
        with self.captureOnCommitCallbacks(execute=True):
            services.emitir_informe(actor=self.bio, id_estudio=self.e.pk, resultado="Negativo")
        for metodo, ruta, datos in [
            ("get", f"{self.base}/genes/GAA/variantes", None),
            ("post", f"{self.base}/variantes", {"gen": "GAA", "identificador": "GAA:c.100SIM>T"}),
            ("post", f"{self.base}/informe", {"resultado": "Positivo"}),
        ]:
            with self.subTest(ruta=ruta):
                self.assertEqual(self.pedir(self.bio, metodo, ruta, datos).status_code, 409)

    def test_bandeja_funciona_el_29_de_febrero(self):
        otro = self.nuevo_estudio()
        self.recibir(otro)
        bisiesto = timezone.make_aware(timezone.datetime(2028, 2, 29, 12, 0))
        with mock.patch("resultados.services.timezone.now", return_value=bisiesto):
            self.assertEqual([e.pk for e in services.bandeja(actor=self.bio, hoy=date(2028, 2, 29))], [otro.pk])
