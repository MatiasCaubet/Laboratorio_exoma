"""Seed funcional de la demo (`cargar_demo`). Plan: plans/features/demo/plan-seed-demo.md."""
import os
import shutil
import tempfile
from io import StringIO
from unittest import mock

from django.contrib.auth import authenticate
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase, override_settings

from estudios.estados import EstadoEstudio
from estudios.models import Estudio, SeCaracteriza
from extracciones.models import CentroDeExtraccion, Muestra
from logistica.models import OrdenDelDia, SampleSet
from resultados.models import Informe

from gestion_economica.services import plazo_pago_dias

from . import datos

MEDIA_TMP = tempfile.mkdtemp(prefix="exoma-demo-")


def tearDownModule():
    shutil.rmtree(MEDIA_TMP, ignore_errors=True)


@override_settings(DEBUG=True, MEDIA_ROOT=MEDIA_TMP)
class CargarDemoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.salida = StringIO()
        entorno = {f"INTEGRACION_{api}_MODO": "http" for api in ("AVISOS", "VOUCHERS", "OBRAS_SOCIALES", "CDSS")}
        # Sin red: el calendario oficial no se consulta y cualquier llamada HTTP real haría fallar el test.
        with override_settings(DEBUG=True, MEDIA_ROOT=MEDIA_TMP), mock.patch.dict(os.environ, entorno), \
                mock.patch("extracciones.calendario.preparar"), \
                mock.patch("httpx.Client.send", side_effect=AssertionError("llamada HTTP real")):
            call_command("cargar_demo", base_local=True, estudios_historia=40, stdout=cls.salida)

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
        # P-26 provisorio: solo hay Orden donde hay Muestras para retirar (Buenos Aires), con esas paradas y por
        # cercanía desde el laboratorio central (La Plata Centro primero).
        orden = OrdenDelDia.objects.get()
        self.assertEqual(orden.id_usuario.login, "transporte.ba")
        paradas = [r.id_centro_de_extraccion.nombre for r in orden.recorre_set.order_by("posicion")]
        self.assertEqual(paradas[0], "Centro de Extracción La Plata Centro")
        self.assertEqual(len(paradas), 3)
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
        from gestion_economica.models import Pago, Presupuesto, Solicitud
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
            cierre = Solicitud.objects.filter(referencia_externa=pago.id_estudio_id).values_list(
                "fecha_actualizacion", flat=True).first()
            desde = max(referencia, cierre) if cierre else referencia
            self.assertLessEqual((pago.fecha_creacion - desde).total_seconds(), 48 * 3600, pago.id_estudio_id)
        # --- Flujo HTTP del paciente dueño del estudio plazo_vencido ---
        from django.test import Client
        Usuario = get_user_model()
        paciente = escenario["plazo_vencido"].id_paciente
        usuario = Usuario.objects.get(pk=paciente.id_usuario_id)
        c = Client()
        c.force_login(usuario)
        base = f"/api/gestion-economica/presupuestos/{escenario['plazo_vencido'].pk}"
        # Lectura: vencido=true, puede_renovar_plazo=true, plazo_pago_dias == setting.
        r = c.get(base)
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = r.json()
        self.assertTrue(cuerpo["vencido"])
        self.assertTrue(cuerpo["puede_renovar_plazo"])
        self.assertEqual(cuerpo["plazo_pago_dias"], plazo_pago_dias())
        # Pagar con plazo vencido -> ConflictoDeDominio (409 en el endpoint).
        from gestion_economica.services import registrar_pago_particular
        from config.errores import ConflictoDeDominio
        from types import SimpleNamespace as _SN
        with self.assertRaises(ConflictoDeDominio):
            registrar_pago_particular(usuario, _SN(id_estudio=escenario["plazo_vencido"].pk,
                                                   cupon_codigo=None, origen='particular_simulado'))
        # Renovar plazo -> plazo nuevo y permite pagar.
        from gestion_economica.services import renovar_plazo_pago
        actualizado = renovar_plazo_pago(usuario, escenario["plazo_vencido"].pk)
        self.assertTrue(actualizado.plazo_renovado)
        self.assertFalse(actualizado.vencido)
        self.assertEqual(actualizado.plazo_pago_dias, plazo_pago_dias())
        # Después de renovar, se puede pagar.
        registrar_pago_particular(usuario, _SN(id_estudio=escenario["plazo_vencido"].pk,
                                               cupon_codigo=None, origen='particular_simulado'))
        self.assertEqual(Pago.objects.filter(id_estudio=escenario["plazo_vencido"].pk).count(), 1)

        # Aviso no duplicado: ya hay un aviso de plazo vencido para este estudio (creado al cargar la demo).
        from gestion_economica.services import avisar_plazo_vencido
        estudio_vencido = escenario["plazo_vencido"]
        with self.captureOnCommitCallbacks(execute=True):
            creado = avisar_plazo_vencido(estudio_vencido)
        self.assertFalse(creado, "avisar_plazo_vencido no debe crear un aviso nuevo cuando ya hay uno enviado después del vencimiento")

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

    def test_todo_diagnostico_presuntivo_tiene_sus_genes(self):
        """D-30: Alta Estudio exige la instantánea de Genes de cada Diagnóstico presuntivo, también en la historia."""
        from estudios.models import DiagnosticoPresuntivo
        self.assertTrue(DiagnosticoPresuntivo.objects.exists())
        self.assertFalse(DiagnosticoPresuntivo.objects.filter(genes__isnull=True).exists())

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
