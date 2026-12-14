"""Seed funcional de la demo (`cargar_demo`). Plan: plans/features/demo/plan-seed-demo.md."""
import os
import shutil
import tempfile
from io import StringIO
from unittest import mock

from django.contrib.auth import authenticate
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase, override_settings

from estudios.estados import EstadoEstudio
from estudios.models import Estudio, SeCaracteriza
from extracciones.models import CentroDeExtraccion, Muestra
from logistica.models import OrdenDelDia, SampleSet
from resultados.models import Informe

from . import datos

MEDIA_TMP = tempfile.mkdtemp(prefix="exoma-demo-")


def tearDownModule():
    shutil.rmtree(MEDIA_TMP, ignore_errors=True)


@override_settings(DEBUG=True, MEDIA_ROOT=MEDIA_TMP)
class CargarDemoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.salida = StringIO()
        cls.entorno_antes = {k: v for k, v in os.environ.items() if k.startswith("INTEGRACION_")}
        # Desde el 2026-12-14 el seed no fuerza stubs: usa el modo configurado, que en los tests (test_settings) es
        # el stub. Sin red: el calendario oficial no se consulta y cualquier llamada HTTP real haría fallar el test.
        # El stub de SNOMED no conoce los SCTID de la demo: en la carga real se confirman en SNOMED.
        sin_snomed = lambda catalogo: {str(s["sctid"]): (s["termino_preferido"], None)   # noqa: E731
                                       for p in catalogo["patologias"] for s in p["sintomas"]}
        with override_settings(DEBUG=True, MEDIA_ROOT=MEDIA_TMP), \
                mock.patch("demo.externos.sintomas_snomed", side_effect=sin_snomed), \
                mock.patch("estudios.services._simbolos_hallazgos_secundarios_apigen",
                           return_value=["GLA", "BRCA1"]), \
                mock.patch("extracciones.calendario.preparar"), \
                mock.patch("httpx.Client.send", side_effect=AssertionError("llamada HTTP real")), \
                cls.captureOnCommitCallbacks(execute=True):
            # Ejecuta los envíos posteriores al commit (el TestCase los descartaría).
            call_command("cargar_demo", base_local=True, estudios_historia=40, stdout=cls.salida)
        cls.entorno_despues = {k: v for k, v in os.environ.items() if k.startswith("INTEGRACION_")}

    def test_hallazgo_que_tambien_es_obligatorio_no_se_duplica(self):
        from estudios.models import Incluye
        estudios = Estudio.objects.filter(solicita_hallazgos_secundarios=True,
                                          investiga__id_patologia__nombre="Fabry")
        self.assertTrue(estudios.exists())
        for estudio in estudios:
            gla = Incluye.objects.get(id_estudio=estudio, id_gen__nombre="GLA")
            self.assertTrue(gla.es_hallazgo_secundario)

    def test_no_fuerza_stubs_y_conecta_los_modulos(self):
        from gestion_economica.models import Solicitud
        from notificaciones.models import Aviso
        from pacientes.models import Paciente
        self.assertEqual(self.entorno_antes, self.entorno_despues)          # no toca el modo de ninguna integración
        # Solicitudes creadas en el módulo de Obras sociales (en los tests, su stub), con sus URL de simulación.
        self.assertTrue(Solicitud.objects.exists())
        self.assertFalse(Solicitud.objects.filter(id_solicitud_externa__startswith="pendiente-").exists())
        self.assertFalse(Solicitud.objects.filter(url_autorizar__isnull=True).exists())
        # El lote con retiro a futuro quedó programado en FedEx; los pasados conservan su marca local.
        self.assertTrue(SampleSet.objects.filter(id_retiro_fedex__isnull=False, retiro_fedex_simulado=True,
                                                 localizacion="").exists())
        # Avisos enviados por el módulo de Avisos, a alias de la casilla de prueba del grupo.
        self.assertTrue(Aviso.objects.filter(estado=Aviso.Estado.ENVIADO, evento="Remuestreo").exists())
        self.assertTrue(Aviso.objects.filter(estado=Aviso.Estado.ENVIADO, evento="Informe disponible").exists())
        for evento in ("Plazo de pago vencido", "Datos crudos recibidos"):
            self.assertTrue(Aviso.objects.filter(estado=Aviso.Estado.ENVIADO, evento=evento).exists(), evento)
        # La autorización de obra social solo se avisa en el escenario vigente (Lautaro), no en las históricas.
        autorizaciones = Aviso.objects.filter(evento="Autorización de obra social")
        self.assertEqual(set(autorizaciones.values_list("id_estudio__id_paciente__id_usuario__id_persona__nombre",
                                                        flat=True)), {"Lautaro"})
        # Todos los avisos de la carga llevan la marca de la demo (ninguno sale con una clave del core).
        self.assertFalse(Aviso.objects.exclude(clave__startswith="demo-").exclude(evento="Plazo de pago vencido")
                         .exists(), list(Aviso.objects.values_list("clave", flat=True)[:5]))
        # Los retiros pasados no llevan un enlace a FedEx.
        self.assertFalse(SampleSet.objects.filter(id_retiro_fedex__startswith="FDX-DEMO-",
                                                  url_retiro_fedex__isnull=False).exists())
        correos = set(Aviso.objects.values_list("id_usuario__id_persona__correo", flat=True))
        self.assertTrue(correos and all(c.startswith("notificacionesgrupo04+") for c in correos), correos)
        # Tutor del menor con su alias (D-50, P-29 provisorio).
        self.assertTrue(Paciente.objects.filter(correo_tutor__startswith="notificacionesgrupo04+tutor-").exists())

    def test_cubre_todos_los_estados_del_circuito(self):
        estados = set(Estudio.objects.values_list("estado", flat=True))
        for estado in (EstadoEstudio.CREADO, EstadoEstudio.PENDIENTE_AUTORIZACION, EstadoEstudio.TURNO_SACADO,
                       EstadoEstudio.LISTO_PARA_RETIRAR, EstadoEstudio.EN_VIAJE, EstadoEstudio.PROCESANDO,
                       EstadoEstudio.DATOS_RECIBIDOS, EstadoEstudio.EN_ANALISIS, EstadoEstudio.INFORMADO):
            self.assertIn(estado, estados)
        texto = self.salida.getvalue()
        for clave in ("creado_sin_presupuesto", "plazo_vencido", "obra_social_pendiente", "cobertura_parcial_con_saldo",
                      "remuestreo_insuficiente", "cinco_inasistencias", "pompe_urgente", "muestra_inutilizable",
                      "datos_recibidos", "en_analisis", "informado_positivo", "hallazgos_secundarios"):
            self.assertIn(clave, texto)
        self.assertNotIn(datos.CONTRASENA_DEMO, texto)

    def test_cuentas_de_la_demo_inician_sesion(self):
        for login in ("dra.benitez", "admin.romero", "bio.paredes", "gerente.alonso", "direccion.vidal",
                      "transporte.ba"):
            self.assertIsNotNone(authenticate(username=login, password=datos.CONTRASENA_DEMO), login)
        # Pacientes de los escenarios: usuario paciente<n>, numerados desde 1 en el orden de carga.
        self.assertIsNotNone(authenticate(username="paciente1", password=datos.CONTRASENA_DEMO))

    def test_catalogos_y_logistica(self):
        self.assertEqual(CentroDeExtraccion.objects.count(), len(datos.CENTROS))
        self.assertEqual(SeCaracteriza.objects.filter(tipo="Cardinal").count(), 5)
        # D-51: solo hay Orden donde hay Muestras para retirar (Buenos Aires), con esas paradas y armada con el
        # servicio de recorridos (en los tests, su stub), no por cercanía.
        orden = OrdenDelDia.objects.get()
        self.assertEqual(orden.id_usuario.login, "transporte.ba")
        self.assertEqual(orden.recorre_set.count(), 3)
        self.assertFalse(orden.orden_por_cercania)
        self.assertIsNotNone(orden.optimizacion_simulada)
        self.assertTrue(Muestra.objects.filter(fecha_inutilizable__isnull=False).exists())
        self.assertTrue(SampleSet.objects.filter(localizacion=Muestra.EstadoLogistico.PROCESANDO_FACILITY).exists())

    def test_archivos_generados(self):
        for informe in Informe.objects.all():
            self.assertTrue(informe.archivo_pdf.storage.exists(informe.archivo_pdf.name), informe.pk)
        for lote in SampleSet.objects.exclude(fecha_autorizacion_ministerio=None):
            if lote.archivo_csv:
                self.assertTrue(lote.archivo_csv.storage.exists(lote.archivo_csv.name))
        con_crudos = Estudio.objects.filter(estado=EstadoEstudio.DATOS_RECIBIDOS).exclude(archivo_datos_crudos="")
        self.assertTrue(con_crudos.exists())

    def test_plazos_de_pago_de_los_escenarios(self):
        """D-40/D-43: lo que la guía muestra como pagable está en plazo; lo vencido y lo desistido, como tal."""
        from gestion_economica.models import Pago, Presupuesto
        from gestion_economica.services import calcular_plazo_pago
        import re
        escenario = {clave: Estudio.objects.get(pk=int(numero)) for clave, numero in
                     re.findall(r"^\s+(\w+): EST-(\d+)", self.salida.getvalue(), flags=re.MULTILINE)}
        for clave in ("obra_social_rechazada", "cobertura_parcial_con_saldo", "presupuesto_vigente"):
            self.assertFalse(calcular_plazo_pago(escenario[clave]).vencido, clave)
        vencido = calcular_plazo_pago(escenario["plazo_vencido"])
        self.assertTrue(vencido.vencido and vencido.puede_renovar)
        self.assertTrue(calcular_plazo_pago(escenario["desistido"]).desistido)
        # Cada Pago de un escenario cae dentro de las 48 h desde el Presupuesto (o la decisión de la obra social).
        for pago in Pago.objects.filter(id_estudio__id_paciente__id_usuario__id_persona__dni__startswith=datos.MARCA_DNI):
            referencia = Presupuesto.objects.get(id_estudio=pago.id_estudio_id).fecha_creacion
            from gestion_economica.models import Solicitud
            cierre = Solicitud.objects.filter(referencia_externa=pago.id_estudio_id).values_list(
                "fecha_actualizacion", flat=True).first()
            desde = max(referencia, cierre) if cierre else referencia
            self.assertLessEqual((pago.fecha_creacion - desde).total_seconds(), 48 * 3600, pago.id_estudio_id)

    def test_logistica_en_curso_lista_para_el_guion(self):
        from logistica import queries
        from usuarios.models import Usuario
        abierto = queries.lotes_abiertos().first()
        self.assertEqual(abierto.muestras.count(), 9)
        self.assertEqual(queries.lotes_abiertos().count(), 1)
        cba = Usuario.objects.get(login="transporte.cba")
        self.assertEqual(queries.muestras_en_transporte_de(cba).count(), 2)
        self.assertEqual(Muestra.objects.filter(estado_logistico=Muestra.EstadoLogistico.EN_TRANSPORTE).count(), 2)

    def test_lotes_como_los_armaria_el_core(self):
        """D-18 / D-08 / P-24 (CT): en orden de llegada, cada Muestra apta va al lote abierto más antiguo con lugar; un
        lote se cierra al llegar a 10 o al recibir una Muestra Pompe urgente (evaluada al final de cada llegada)."""
        from collections import defaultdict
        from itertools import groupby
        from logistica.models import CAPACIDAD_LOTE
        muestras = (Muestra.objects.filter(id_sample_set__isnull=False).select_related("id_turno__id_estudio__id_paciente")
                    .order_by("fecha_llegada_central", "pk"))
        abiertos, simulado = [], []          # listas de pk
        for llegada, grupo in groupby(muestras, key=lambda m: m.fecha_llegada_central):
            tocados = []
            for muestra in grupo:
                lote = next((l for l in abiertos if len(l) < CAPACIDAD_LOTE), None)
                if lote is None:
                    lote = []
                    abiertos.append(lote)
                    simulado.append(lote)
                lote.append(muestra)
                tocados.append(lote)
            for lote in {id(l): l for l in tocados}.values():
                urgente = any(m.es_pompe_urgente(fecha_referencia=llegada.date()) for m in lote)
                if len(lote) == CAPACIDAD_LOTE or urgente:
                    abiertos.remove(lote)
        real = defaultdict(set)
        for muestra in muestras:
            real[muestra.id_sample_set_id].add(muestra.pk)
        self.assertEqual(sorted(sorted(m.pk for m in l) for l in simulado), sorted(sorted(s) for s in real.values()))

    def test_el_dia_de_la_demo_solo_tiene_los_turnos_de_los_escenarios(self):
        import re
        from datetime import datetime
        from django.utils import timezone
        from extracciones.models import Turno
        dia = datetime.strptime(re.search(r"Demo cargada para el (\d\d/\d\d/\d{4})", self.salida.getvalue()).group(1),
                                "%d/%m/%Y").date()
        del_dia = [t for t in Turno.objects.select_related("id_estudio__id_paciente__id_usuario")
                   if timezone.localtime(t.fecha_hora).date() == dia]
        self.assertTrue(del_dia)
        for turno in del_dia:
            self.assertTrue(turno.id_estudio.id_paciente.id_usuario.login.startswith("paciente"))

    def test_ninguna_fecha_del_pasado_queda_en_el_futuro(self):
        """Autorización, listo, llegada, recogida, inutilizable, informes y avisos, en toda la base, no superan la carga.
        Quedan afuera los turnos futuros y el retiro programado."""
        from django.utils import timezone
        from notificaciones.models import Aviso
        limite = timezone.now()
        campos = ((SampleSet, ("fecha_autorizacion_ministerio", "fecha_listo_envio", "fecha_creacion")),
                  (Muestra, ("fecha_recogida", "fecha_llegada_central", "fecha_inutilizable", "fecha_creacion")),
                  (Informe, ("fecha_publicacion",)), (Aviso, ("fecha_envio",)), (Estudio, ("fecha_creacion",)))
        for modelo, nombres in campos:
            for nombre in nombres:
                self.assertFalse(modelo.objects.filter(**{f"{nombre}__gt": limite}).exists(),
                                 f"{modelo.__name__}.{nombre}")

    def test_los_nombres_del_guion_no_se_repiten(self):
        from collections import Counter
        from usuarios.models import Persona
        from .escenarios import GUION
        repetidos = {par: n for par, n in Counter(Persona.objects.values_list("nombre", "apellido")).items()
                     if par in GUION and n > 1}
        self.assertEqual(repetidos, {})
        self.assertEqual(sum(1 for par in Persona.objects.values_list("nombre", "apellido") if par in GUION), len(GUION))

    def test_demo_no_crea_instantaneas_apigen_de_la_version_anterior(self):
        """La demo conserva Patologías y deja los Genes para su consulta en Alta Estudio."""
        from estudios.models import DiagnosticoPresuntivo, DiagnosticoPresuntivoGen
        self.assertTrue(DiagnosticoPresuntivo.objects.exists())
        self.assertFalse(DiagnosticoPresuntivoGen.objects.exists())

    def test_gerente_con_el_id_del_modulo_de_cupones(self):
        from usuarios.models import Usuario
        self.assertEqual(Usuario.objects.get(login="gerente.alonso").pk, datos.GERENTE_ID_CUPONES)
        # el resto del personal sigue después, sin chocar con ese id
        self.assertTrue(Usuario.objects.filter(login="dra.benitez", pk__gt=datos.GERENTE_ID_CUPONES).exists())

    def test_tablero_cargado(self):
        from almacen.models import Carga
        self.assertTrue(Carga.objects.exists())

    def test_se_niega_con_la_base_cargada_o_sin_resguardos(self):
        with self.assertRaisesMessage(CommandError, "ya tiene Pacientes"):
            call_command("cargar_demo", base_local=True, stdout=StringIO())
        with self.settings(DEBUG=False), self.assertRaises(CommandError):
            call_command("cargar_demo", base_local=True, stdout=StringIO())
        with self.assertRaises(CommandError):
            call_command("cargar_demo", stdout=StringIO())


class MomentosTests(SimpleTestCase):
    """Fechas del lote Pompe y de la autorización con un `resto` de llegadas recientes (sin base)."""

    def setUp(self):
        from datetime import datetime, timezone as tz
        self.ahora = datetime(2026, 12, 9, 15, 0, tzinfo=tz.utc)

    def test_pompe_con_resto_reciente_queda_ordenado_y_en_el_pasado(self):
        from datetime import timedelta
        from .constructor import momento_autorizacion, momentos_pompe
        deseado_pompe, deseado_incompleto = self.ahora - timedelta(days=2), self.ahora - timedelta(days=1)
        for ultima in (None, self.ahora - timedelta(days=5), self.ahora - timedelta(hours=3),
                       self.ahora - timedelta(minutes=20), self.ahora - timedelta(seconds=30)):
            pompe, listo, incompleto = momentos_pompe(ultima, self.ahora, pompe=deseado_pompe,
                                                      incompleto=deseado_incompleto)
            if ultima is not None:
                self.assertLess(ultima, pompe, ultima)
            self.assertTrue(pompe < listo < incompleto < self.ahora, ultima)
            autorizado = momento_autorizacion(listo, self.ahora)
            self.assertTrue(listo < autorizado < self.ahora, ultima)

    def test_sin_apuro_respeta_los_momentos_deseados(self):
        from datetime import timedelta
        from .constructor import momento_autorizacion, momentos_pompe
        deseado_pompe, deseado_incompleto = self.ahora - timedelta(days=2), self.ahora - timedelta(days=1)
        pompe, listo, incompleto = momentos_pompe(None, self.ahora, pompe=deseado_pompe, incompleto=deseado_incompleto)
        self.assertEqual((pompe, incompleto), (deseado_pompe, deseado_incompleto))
        self.assertEqual(listo, pompe + timedelta(minutes=1))
        self.assertEqual(momento_autorizacion(listo, self.ahora), listo + timedelta(days=1))


class SintomasSnomedTests(SimpleTestCase):
    """`externos.sintomas_snomed`: confirma cada SCTID en SNOMED antes de la carga (P-33)."""

    CATALOGO = {"patologias": [{"nombre": "Fabry", "sintomas": [
        {"sctid": "111", "termino_preferido": "dolor", "tipo": "Cardinal"},
        {"sctid": "111", "termino_preferido": "dolor", "tipo": "Cardinal"}]}]}

    def _snomed(self, sctids):
        from types import SimpleNamespace
        resultado = SimpleNamespace(publicacion="2026-11",
                                    resultados=[SimpleNamespace(sctid=s, termino_preferido="dolor (SNOMED)")
                                                for s in sctids])
        return mock.Mock(buscar_sintomas=mock.Mock(return_value=resultado))

    def test_guarda_lo_que_informa_snomed_y_consulta_una_vez_por_sctid(self):
        from demo.externos import sintomas_snomed
        snomed = self._snomed([111])
        with mock.patch("integraciones.obtener_cliente", return_value=snomed):
            self.assertEqual(sintomas_snomed(self.CATALOGO), {"111": ("dolor (SNOMED)", "2026-11")})
        snomed.buscar_sintomas.assert_called_once()

    def test_sctid_no_confirmado_corta_la_carga(self):
        from config.errores import ErrorDeDominio
        from demo.externos import sintomas_snomed
        with mock.patch("integraciones.obtener_cliente", return_value=self._snomed([999])), \
                self.assertRaises(ErrorDeDominio):
            sintomas_snomed(self.CATALOGO)
