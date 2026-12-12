"""Tests del tablero de la Dirección (D-41). Plan: plans/features/metricas/plan-tablero-director.md."""
from datetime import date, timedelta
from decimal import Decimal

import unittest
from concurrent.futures import ThreadPoolExecutor

from django.db import close_old_connections, connection
from django.test import Client, SimpleTestCase, TestCase, TransactionTestCase
from django.utils import timezone

from config.factories import estudio as crear_estudio, usuario
from estudios.estados import EstadoEstudio as E
from estudios.models import CambioDeEstado, Estudio, Investiga, Patologia
from extracciones.models import CentroDeExtraccion, Muestra, Provincia, Turno
from gestion_economica.models import Autorizacion, Cupon, Pago, Presupuesto
from usuarios.roles import ROLES, DIRECTOR

from .catalogo import INICIO_POR_DEFECTO, LIMITE_INICIO, METRICAS, PESTANAS, pestana_de
from .models import PreferenciaTablero
from almacen import models as dw
from almacen.etl import cargar, neto
from almacen.proxima_accion import armar_contexto, proxima_accion
from almacen.router import alias_almacen

from .privacidad import porcentaje_protegido, suprimir, suprimir_desglose
from .proyecciones import tendencia_lineal


class ClienteConCarga(Client):
    """El tablero lee el almacén: antes de cada consulta de métricas se recarga, como lo haría la tarea programada."""

    def get(self, path, *args, **kwargs):
        if path.startswith("/api/metricas/pestanas") or path.startswith("/api/metricas/resumen"):
            cargar()
        return super().get(path, *args, **kwargs)


def _cliente(actor):
    c = ClienteConCarga()
    c.force_login(actor)
    return c


class PermisosTests(TestCase):
    def test_solo_el_director_accede(self):
        for i, rol in enumerate(r for r in ROLES if r != DIRECTOR):
            c = _cliente(usuario(f"otro{i}", rol))
            for url in ("/api/metricas/pestanas/estudios", "/api/metricas/resumen", "/api/metricas/inicio"):
                with self.subTest(rol=rol, url=url):
                    self.assertEqual(c.get(url).status_code, 403)

    def test_sin_sesion_401(self):
        self.assertEqual(Client().get("/api/metricas/pestanas/estudios").status_code, 401)

    def test_pestana_inexistente_422(self):
        c = _cliente(usuario("dir", DIRECTOR))
        self.assertEqual(c.get("/api/metricas/pestanas/pacientes").status_code, 422)


class PestanasTests(TestCase):
    def setUp(self):
        self.c = _cliente(usuario("dir", DIRECTOR))

    def test_cada_pestana_devuelve_exactamente_sus_claves_del_catalogo(self):
        for pestana in PESTANAS:
            with self.subTest(pestana=pestana):
                r = self.c.get(f"/api/metricas/pestanas/{pestana}")
                self.assertEqual(r.status_code, 200, r.content)
                cuerpo = r.json()
                claves = [i["clave"] for i in cuerpo["indicadores"]] + [g["clave"] for g in cuerpo["graficos"]]
                esperadas = [c for c in METRICAS if pestana_de(c) == pestana]
                self.assertCountEqual(claves, esperadas)

    def test_no_expone_identificadores_ni_datos_de_pacientes(self):
        e = crear_estudio(E.CREADO)
        persona = e.id_paciente.id_usuario.id_persona
        for pestana in PESTANAS:
            texto = self.c.get(f"/api/metricas/pestanas/{pestana}").content.decode()
            with self.subTest(pestana=pestana):
                self.assertNotIn(persona.correo, texto)
                self.assertNotIn('"id_estudio"', texto)
                self.assertNotIn('"id_paciente"', texto)

    def test_textos_sin_identificadores_internos(self):
        """app/AGENTS.md, «Textos de la interfaz»: ninguna pantalla muestra P-xx, D-xx, ESC-xx ni CT."""
        import re
        for pestana in PESTANAS:
            texto = self.c.get(f"/api/metricas/pestanas/{pestana}").content.decode()
            with self.subTest(pestana=pestana):
                self.assertIsNone(re.search(r"\b(?:[DP]-\d+|ESC-\d+|CT(?:-\w+)?|N-01)\b", texto))

    def test_rango_invalido_422(self):
        self.assertEqual(self.c.get("/api/metricas/pestanas/estudios?desde=2026-02-01&hasta=2026-01-01").status_code,
                         422)
        self.assertEqual(self.c.get("/api/metricas/pestanas/estudios?desde=2020-01-01&hasta=2026-01-01").status_code,
                         422)

    def test_estudios_por_estado_es_foto_actual(self):
        crear_estudio(E.CREADO)
        cuerpo = self.c.get("/api/metricas/pestanas/estudios").json()
        por_estado = next(g for g in cuerpo["graficos"] if g["clave"] == "estudios.por_estado")
        self.assertEqual(len(por_estado["datos"]), len(E))
        self.assertEqual(next(d for d in por_estado["datos"] if d["categoria"] == E.CREADO.label)["cantidad"], 1)

    def test_clinica_suprime_valores_chicos(self):
        fabry, _ = Patologia.objects.get_or_create(nombre="Fabry")
        for i in range(2):
            e = crear_estudio(E.CREADO, medico=usuario(f"m{i}"), paciente_usuario=usuario(f"p{i}", "Paciente"))
            Investiga.objects.create(id_estudio=e, id_patologia=fabry)
        cuerpo = self.c.get("/api/metricas/pestanas/clinica").json()
        grafico = next(g for g in cuerpo["graficos"] if g["clave"] == "clinica.por_patologia")
        fila = next(d for d in grafico["datos"] if d["categoria"] == "Fabry")
        self.assertIsNone(fila["investigados"])
        self.assertTrue(grafico["hay_suprimidos"])

    def test_no_medibles_rotulados(self):
        cuerpo = self.c.get("/api/metricas/pestanas/ingresos").json()
        tasa = next(g for g in cuerpo["graficos"] if g["clave"] == "ingresos.tasa_por_os")
        self.assertTrue(tasa["no_medible"])
        self.assertEqual(tasa["datos"], [])

    def test_resumen(self):
        r = self.c.get("/api/metricas/resumen")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["frases"])


class SupresionEnPestanasTests(TestCase):
    def setUp(self):
        self.c = _cliente(usuario("dir", DIRECTOR))

    def test_ranking_de_medicos_oculta_valores_chicos(self):
        medico = usuario("medicoA")
        for i in range(3):
            crear_estudio(E.CREADO, medico=medico, paciente_usuario=usuario(f"pa{i}", "Paciente"))
        cuerpo = self.c.get("/api/metricas/pestanas/medicos").json()
        ranking = next(g for g in cuerpo["graficos"] if g["clave"] == "medicos.ranking")
        self.assertTrue(ranking["hay_suprimidos"])
        self.assertTrue(all(fila["cantidad"] is None for fila in ranking["datos"]))

    def test_traslado_por_provincia_oculta_pocos_casos(self):
        e = crear_estudio(E.LISTO_PARA_RETIRAR)
        centro = CentroDeExtraccion.objects.create(ubicacion="Centro", id_provincia=Provincia.objects.create(
            nombre="Provincia"))
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                     fecha_hora=timezone.now() - timedelta(days=3))
        Muestra.objects.create(id_turno=turno, estado_logistico=Muestra.EstadoLogistico.RECIBIDA,
                               fecha_recogida=timezone.now() - timedelta(days=2),
                               fecha_llegada_central=timezone.now() - timedelta(days=1))
        cuerpo = self.c.get("/api/metricas/pestanas/logistica").json()
        traslado = next(g for g in cuerpo["graficos"] if g["clave"] == "logistica.traslado")
        self.assertTrue(traslado["hay_suprimidos"])
        self.assertIsNone(traslado["datos"][0]["mediana"])
        self.assertNotIn("suprimido", traslado["datos"][0])

    def test_pipeline_cuenta_el_pago_anterior_al_retorno_d16(self):
        e = crear_estudio(E.POR_PAGAR)
        Presupuesto.objects.create(id_estudio=e, importe=500)
        pago = Pago.objects.create(id_estudio=e, importe=500, origen="particular_tarjeta")
        Pago.objects.filter(pk=pago.pk).update(fecha_creacion=timezone.now() - timedelta(days=30))
        CambioDeEstado.objects.create(id_estudio=e, estado=E.POR_PAGAR)
        cuerpo = self.c.get("/api/metricas/pestanas/proyecciones").json()
        pipeline = next(i for i in cuerpo["indicadores"] if i["clave"] == "proyecciones.pipeline")
        self.assertEqual(pipeline["valor"], 500)


class AlmacenTests(TestCase):
    """Esquema estrella: el ETL llena dimensiones, hechos y agregados desde la base operativa."""

    def _estudio_completo(self):
        e = crear_estudio(E.POR_PAGAR)
        Presupuesto.objects.create(id_estudio=e, importe=500)
        Pago.objects.create(id_estudio=e, importe=500, origen="mercadopago", cuotas_totales=3)
        centro = CentroDeExtraccion.objects.create(ubicacion="Centro de extracción Norte (Calle 1)",
                                                   id_provincia=Provincia.objects.create(nombre="Provincia A"))
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                     fecha_hora=timezone.now() - timedelta(days=1))
        Muestra.objects.create(id_turno=turno, volumen_ml=Decimal("1.5"),
                               estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        return e

    def test_carga_dimensiones_hechos_y_agregados(self):
        self._estudio_completo()
        carga = cargar()
        self.assertTrue(carga.exitosa)
        self.assertEqual(dw.HechoEstudio.objects.count(), 1)
        self.assertEqual(dw.HechoPago.objects.get().medio, "Mercado Pago")
        self.assertTrue(dw.DimFecha.objects.filter(fecha=timezone.localdate()).exists())
        self.assertEqual(dw.DimCentro.objects.get().nombre, "Norte")
        self.assertTrue(dw.HechoMuestra.objects.get().insuficiente)
        self.assertEqual(sum(dw.AgregadoEstudiosDia.objects.values_list("solicitados", flat=True)), 1)
        self.assertEqual(sum(dw.AgregadoMuestrasDia.objects.values_list("insuficientes", flat=True)), 1)
        self.assertEqual(dw.HechoEstudio.objects.get().accion, "Reservar el turno")   # derivada a la fecha de la carga
        self.assertEqual(alias_almacen(), "default")

    def test_recarga_reemplaza_sin_duplicar(self):
        self._estudio_completo()
        cargar()
        cargar()
        self.assertEqual(dw.HechoEstudio.objects.count(), 1)
        self.assertEqual(dw.Carga.objects.filter(exitosa=True).count(), 2)

    def test_no_guarda_datos_identificatorios_de_pacientes(self):
        e = self._estudio_completo()
        persona = e.id_paciente.id_usuario.id_persona
        persona.apellido, persona.dni = "Zarategui", "40111222"
        persona.save()
        cargar()
        from django.apps import apps
        texto = []
        for modelo in apps.get_app_config("almacen").get_models():
            texto += [str(v) for fila in modelo.objects.values_list() for v in fila]
        contenido = " ".join(texto)
        for dato in (persona.correo, persona.dni, persona.apellido, str(e.id_paciente.fecha_nacimiento)):
            if dato:
                self.assertNotIn(dato, contenido)

    def test_niveles_de_tiempo_de_la_pestana(self):
        c = _cliente(usuario("dir", DIRECTOR))
        for nivel in ("dia", "semana", "mes", "trimestre", "anio"):
            with self.subTest(nivel=nivel):
                r = c.get(f"/api/metricas/pestanas/estudios?desde=2026-01-01&hasta=2026-03-31&nivel={nivel}")
                self.assertEqual(r.status_code, 200, r.content)
                serie = next(g for g in r.json()["graficos"] if g["clave"] == "estudios.serie")
                self.assertEqual(serie["niveles"]["tiempo_actual"], nivel)
        meses = next(g for g in c.get("/api/metricas/pestanas/estudios?desde=2026-01-01&hasta=2026-03-31&nivel=mes")
                     .json()["graficos"] if g["clave"] == "estudios.serie")
        self.assertEqual([f["periodo"] for f in meses["datos"]], ["ene 2026", "feb 2026", "mar 2026"])
        r = c.get("/api/metricas/pestanas/estudios?desde=2025-01-01&hasta=2026-12-31&nivel=dia")
        self.assertEqual(r.status_code, 422)              # más de 400 días: demasiadas cubetas

    def test_nivel_propio_de_un_grafico(self):
        director = usuario("dir", DIRECTOR)
        c = _cliente(director)
        cargar()
        url = "/api/metricas/graficos/extracciones.muestras_por_centro/nivel"
        r = c.put(url, {"tiempo": "mes", "jerarquia": "geografia", "nivel_cat": "provincia"}, content_type="application/json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.json()["niveles"]["tiempo_actual"], r.json()["niveles"]["categoria"]["nivel"]),
                         ("mes", "provincia"))
        self.assertEqual(PreferenciaTablero.objects.get(id_usuario=director).niveles["extracciones.muestras_por_centro"],
                         {"tiempo": "mes", "jerarquia": "geografia", "nivel_cat": "provincia"})
        pestana = c.get("/api/metricas/pestanas/extracciones").json()
        grafico = next(g for g in pestana["graficos"] if g["clave"] == "extracciones.muestras_por_centro")
        self.assertTrue(grafico["niveles"]["tiempo_propio"])
        self.assertEqual(c.put(url, {"nivel_cat": "galaxia"}, content_type="application/json").status_code, 422)
        self.assertEqual(c.put("/api/metricas/graficos/medicos.catalogo/nivel", {"tiempo": "mes"},
                               content_type="application/json").status_code, 422)
        self.assertEqual(c.put("/api/metricas/graficos/no.existe/nivel", {}, content_type="application/json")
                         .status_code, 404)
        c.put(url, {}, content_type="application/json")
        self.assertNotIn("extracciones.muestras_por_centro",
                         PreferenciaTablero.objects.get(id_usuario=director).niveles)

    def test_actualizar_almacen_solo_director(self):
        self.assertEqual(_cliente(usuario("med", "Médico tratante")).post("/api/metricas/almacen/actualizar")
                         .status_code, 403)
        r = _cliente(usuario("dir", DIRECTOR)).post("/api/metricas/almacen/actualizar")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["desactualizada"])

    def test_put_inicio_sin_umbrales_conserva_los_guardados(self):
        director = usuario("dir", DIRECTOR)
        c = _cliente(director)
        c.put("/api/metricas/inicio", {"claves": [], "umbral_estancado_dias": 3}, content_type="application/json")
        c.put("/api/metricas/inicio", {"claves": ["estudios.serie"]}, content_type="application/json")
        self.assertEqual(PreferenciaTablero.objects.get(id_usuario=director).umbral_estancado_dias, 3)


class AlmacenCorreccionTests(TestCase):
    def test_primer_uso_carga_el_almacen_vacio(self):
        c = Client()
        c.force_login(usuario("dir", DIRECTOR))
        self.assertFalse(dw.Carga.objects.exists())
        r = c.get("/api/metricas/pestanas/estudios")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(dw.Carga.objects.filter(exitosa=True).count(), 1)
        c.get("/api/metricas/resumen")                      # la segunda consulta reutiliza la carga
        self.assertEqual(dw.Carga.objects.filter(exitosa=True).count(), 1)

    def test_nivel_de_grafico_invalido_no_se_guarda(self):
        director = usuario("dir", DIRECTOR)
        c = _cliente(director)
        r = c.put("/api/metricas/graficos/estudios.serie/nivel?desde=2026-03-01&hasta=2026-01-01", {"tiempo": "mes"},
                  content_type="application/json")
        self.assertEqual(r.status_code, 422)
        self.assertFalse(PreferenciaTablero.objects.filter(id_usuario=director).exclude(niveles={}).exists())

    def test_sumas_por_cubeta_en_cada_nivel(self):
        medico = usuario("medico")
        fechas = [date(2026, 1, 5), date(2026, 1, 6), date(2026, 2, 10), date(2026, 4, 1), date(2026, 4, 2)]
        for i, dia in enumerate(fechas):
            e = crear_estudio(E.CREADO, medico=medico, paciente_usuario=usuario(f"pac{i}", "Paciente"))
            type(e).objects.filter(pk=e.pk).update(
                fecha_creacion=timezone.make_aware(timezone.datetime(dia.year, dia.month, dia.day, 12)))
        c = _cliente(usuario("dir", DIRECTOR))
        esperado = {
            "mes": {"ene 2026": 2, "feb 2026": 1, "mar 2026": 0, "abr 2026": 2},
            "trimestre": {"T1 2026": 3, "T2 2026": 2},
            "anio": {"2026": 5},
            "semana": {"sem. 05/01/26": 2, "sem. 09/02/26": 1, "sem. 30/03/26": 2},
        }
        for nivel, sumas in esperado.items():
            with self.subTest(nivel=nivel):
                serie = next(g for g in c.get(f"/api/metricas/pestanas/estudios?desde=2026-01-01&hasta=2026-04-30"
                                              f"&nivel={nivel}").json()["graficos"] if g["clave"] == "estudios.serie")
                obtenido = {f["periodo"]: f["solicitados"] for f in serie["datos"]}
                for periodo, n in sumas.items():
                    self.assertEqual(obtenido[periodo], n)
                self.assertEqual(sum(obtenido.values()), 5)

    def test_hechos_con_claves_nulas(self):
        e = crear_estudio(E.TURNO_SACADO)                     # sin centro ni bioinformático
        centro = CentroDeExtraccion.objects.create(ubicacion="Centro", id_provincia=Provincia.objects.create(nombre="P"))
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                     fecha_hora=timezone.now() + timedelta(days=200))
        Muestra.objects.create(id_turno=turno, estado_logistico=Muestra.EstadoLogistico.LISTO_PARA_RETIRAR)
        carga = cargar()
        self.assertTrue(carga.exitosa)
        self.assertIsNone(dw.HechoMuestra.objects.get().transportista_id)
        self.assertIsNone(dw.HechoEstudio.objects.get().bioinformatico_id)
        self.assertTrue(dw.DimFecha.objects.filter(fecha=timezone.localdate(turno.fecha_hora)).exists())


class NivelesEnTodasLasPestanasTests(TestCase):
    def setUp(self):
        self.c = _cliente(usuario("dir", DIRECTOR))

    def test_cada_pestana_ofrece_niveles_de_tiempo(self):
        for pestana in PESTANAS:
            with self.subTest(pestana=pestana):
                cuerpo = self.c.get(f"/api/metricas/pestanas/{pestana}").json()
                self.assertTrue(cuerpo["niveles_validos"])
                self.assertIn(cuerpo["nivel"], cuerpo["niveles_validos"])
                self.assertTrue(any(g["niveles"]["tiempo"] for g in cuerpo["graficos"]))

    def test_proyecciones_semanal_o_mensual(self):
        semanal = self.c.get("/api/metricas/pestanas/proyecciones?nivel=semana").json()
        self.assertEqual(semanal["niveles_validos"], ["semana", "mes"])
        ingresos = next(g for g in semanal["graficos"] if g["clave"] == "proyecciones.ingresos")
        self.assertEqual(ingresos["niveles"]["tiempo_actual"], "semana")
        self.assertTrue(ingresos["datos"][0]["periodo"].startswith("sem."))
        self.assertEqual(self.c.get("/api/metricas/pestanas/proyecciones?nivel=dia").status_code, 422)

    def test_avisos_por_canal(self):
        cargar()
        r = self.c.put("/api/metricas/graficos/sistema.avisos/nivel", {"jerarquia": "canal"},
                       content_type="application/json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["niveles"]["categoria"]["jerarquia"], "canal")

    def test_retornos_a_pago_cuentan_solo_despues_de_un_turno(self):
        con_retorno = crear_estudio(E.POR_PAGAR)
        CambioDeEstado.objects.create(id_estudio=con_retorno, estado=E.TURNO_SACADO)
        CambioDeEstado.objects.create(id_estudio=con_retorno, estado=E.POR_PAGAR)       # retorno D-16
        sin_turno = crear_estudio(E.POR_PAGAR, medico=usuario("m2"), paciente_usuario=usuario("p2", "Paciente"))
        CambioDeEstado.objects.create(id_estudio=sin_turno, estado=E.POR_PAGAR)
        cargar()
        self.assertEqual(sorted(dw.HechoEstudio.objects.values_list("retornos_a_pago", flat=True)), [0, 1])


class VisualizacionYPreferenciasTests(TestCase):
    def setUp(self):
        self.director = usuario("dir", DIRECTOR)
        self.c = _cliente(self.director)

    def test_reglas_de_tipo_de_grafico(self):
        from .pestanas import GRAFICOS
        for pestana in PESTANAS:
            for g in self.c.get(f"/api/metricas/pestanas/{pestana}").json()["graficos"]:
                with self.subTest(clave=g["clave"]):
                    if g["no_medible"] or g["tipo"] in ("tabla", "proyeccion"):
                        continue
                    if g["eje"] == "periodo":
                        self.assertEqual(g["tipo"], "linea")            # lo temporal, en línea de tiempo
                    if GRAFICOS[g["clave"]].distribucion:
                        serie = g["series"][0]["clave"]
                        n = len([f for f in g["datos"] if f.get(serie) is None or f.get(serie)])
                        self.assertEqual(g["tipo"], "treemap" if n > 5 else "dona")

    def test_dona_o_torta_persistente(self):
        cargar()
        r = self.c.put("/api/metricas/graficos/ingresos.medios_pago/nivel", {"circular": "torta"},
                       content_type="application/json")
        self.assertEqual(r.json()["niveles"]["circular"], "torta")
        cuerpo = self.c.get("/api/metricas/pestanas/ingresos").json()
        medios = next(g for g in cuerpo["graficos"] if g["clave"] == "ingresos.medios_pago")
        self.assertEqual(medios["tipo"], "torta")

    def test_ocultar_y_mostrar_metricas(self):
        r = self.c.put("/api/metricas/preferencias/visibilidad", {"clave": "estudios.por_etapa", "visible": False},
                       content_type="application/json")
        self.assertEqual(r.json()["ocultos"], ["estudios.por_etapa"])
        cuerpo = self.c.get("/api/metricas/pestanas/estudios").json()
        self.assertNotIn("estudios.por_etapa", [g["clave"] for g in cuerpo["graficos"]])
        self.assertEqual(self.c.get("/api/metricas/inicio").json()["ocultos"], ["estudios.por_etapa"])   # persiste
        self.c.put("/api/metricas/preferencias/visibilidad", {"clave": "estudios.por_etapa", "visible": True},
                   content_type="application/json")
        cuerpo = self.c.get("/api/metricas/pestanas/estudios").json()
        self.assertIn("estudios.por_etapa", [g["clave"] for g in cuerpo["graficos"]])
        self.assertEqual(self.c.put("/api/metricas/preferencias/visibilidad", {"clave": "no.existe", "visible": False},
                                    content_type="application/json").status_code, 404)

    def test_ocultar_una_fijada_no_la_saca_de_inicio(self):
        self.assertIn("estudios.pct_informados", INICIO_POR_DEFECTO)
        self.c.get("/api/metricas/inicio")              # crea la preferencia con las fijadas por defecto
        self.c.put("/api/metricas/preferencias/visibilidad", {"clave": "estudios.pct_informados", "visible": False},
                   content_type="application/json")
        cuerpo = self.c.get("/api/metricas/pestanas/estudios").json()
        # Sigue calculándose para Inicio; la pestaña la filtra con `ocultos`.
        self.assertIn("estudios.pct_informados", [i["clave"] for i in cuerpo["indicadores"]])
        self.assertIn("estudios.pct_informados", self.c.get("/api/metricas/inicio").json()["claves"])

    def test_conteos_no_excluyentes_no_van_en_dona(self):
        from .pestanas import GRAFICOS
        for clave in ("medicos.ranking", "clinica.sintomas", "ingresos.decisiones_os"):
            self.assertFalse(GRAFICOS[clave].distribucion, clave)
        cargar()
        r = self.c.put("/api/metricas/graficos/medicos.ranking/nivel", {"jerarquia": "medico", "nivel_cat": "especialidad"},
                       content_type="application/json").json()
        self.assertNotIn(r["tipo"], ("dona", "torta", "treemap"))
        hora = next(g for g in self.c.get("/api/metricas/pestanas/extracciones").json()["graficos"]
                    if g["clave"] == "extracciones.demanda_hora")
        self.assertEqual(hora["tipo"], "linea")

    def test_nivel_de_pestana_persistente_y_con_caida(self):
        self.c.put("/api/metricas/preferencias/nivel-pestana", {"pestana": "estudios", "nivel": "trimestre"},
                   content_type="application/json")
        self.assertEqual(self.c.get("/api/metricas/pestanas/estudios?desde=2026-01-01&hasta=2026-06-30")
                         .json()["nivel"], "trimestre")
        self.c.put("/api/metricas/preferencias/nivel-pestana", {"pestana": "estudios", "nivel": "dia"},
                   content_type="application/json")
        # «día» no vale para 730 días: se usa el automático en lugar de fallar.
        r = self.c.get("/api/metricas/pestanas/estudios?desde=2025-01-01&hasta=2026-12-30")
        self.assertEqual(r.status_code, 200)
        self.assertNotEqual(r.json()["nivel"], "dia")


class TarjetasPersonalesTests(TestCase):
    def setUp(self):
        self.director = usuario("dir", DIRECTOR)
        self.c = _cliente(self.director)
        Patologia.objects.get_or_create(nombre="Fabry")
        cargar()

    def _crear(self, **datos):
        cuerpo = {"titulo": "Mi tarjeta", "medida": "estudios_solicitados", "visual": "numero", **datos}
        return self.c.post("/api/metricas/tarjetas", cuerpo, content_type="application/json")

    def test_crear_listar_editar_ordenar_y_borrar(self):
        a = self._crear(titulo="Solicitados").json()
        b = self._crear(titulo="Recaudación MP", medida="recaudacion", filtro_dimension="medio",
                        filtro_valor="Mercado Pago", visual="linea", periodo_dias=90).json()
        self.assertEqual(b["grafico"]["tipo"], "linea")
        self.assertEqual([t["titulo"] for t in self.c.get("/api/metricas/tarjetas").json()],
                         ["Solicitados", "Recaudación MP"])
        self.assertEqual(self.c.put("/api/metricas/tarjetas/orden", {"ids": [b["id_tarjeta"], a["id_tarjeta"]]},
                                    content_type="application/json").status_code, 204)
        self.assertEqual(self.c.get("/api/metricas/tarjetas").json()[0]["titulo"], "Recaudación MP")
        r = self.c.put(f"/api/metricas/tarjetas/{a['id_tarjeta']}",
                       {"titulo": "Informados", "medida": "estudios_informados", "visual": "numero"},
                       content_type="application/json")
        self.assertEqual(r.json()["medida"], "estudios_informados")
        self.assertEqual(self.c.delete(f"/api/metricas/tarjetas/{a['id_tarjeta']}").status_code, 204)
        self.assertEqual(len(self.c.get("/api/metricas/tarjetas").json()), 1)

    def test_validaciones_y_privacidad(self):
        # La patología solo se combina con medidas que la tienen y usa el período del tablero.
        self.assertEqual(self._crear(medida="recaudacion", filtro_dimension="patologia", filtro_valor="Fabry")
                         .status_code, 422)
        self.assertEqual(self._crear(filtro_dimension="patologia", filtro_valor="Fabry", periodo_dias=30)
                         .status_code, 422)
        self.assertEqual(self._crear(filtro_dimension="patologia", filtro_valor="Inexistente").status_code, 422)
        self.assertEqual(self._crear(titulo="   ").status_code, 422)
        # Con pocos casos el número clínico se oculta.
        e = crear_estudio(E.CREADO, medico=usuario("m"), paciente_usuario=usuario("p", "Paciente"))
        Investiga.objects.create(id_estudio=e, id_patologia=Patologia.objects.get(nombre="Fabry"))
        cargar()
        t = self._crear(filtro_dimension="patologia", filtro_valor="Fabry").json()
        self.assertIsNone(t["indicador"]["valor"])
        self.assertTrue(t["indicador"]["suprimido"])

    def _estudios(self, patologia, cantidad, alta):
        for _ in range(cantidad):
            e = crear_estudio(E.CREADO, medico=usuario(f"m{patologia}{alta}{_}"),
                              paciente_usuario=usuario(f"p{patologia}{alta}{_}", "Paciente"))
            Investiga.objects.create(id_estudio=e, id_patologia=Patologia.objects.get(nombre=patologia))
            Estudio.objects.filter(pk=e.pk).update(fecha_creacion=alta)

    def test_tarjeta_clinica_usa_la_misma_supresion_que_la_pestana(self):
        from datetime import datetime
        Patologia.objects.get_or_create(nombre="Pompe")
        tz = timezone.get_current_timezone()
        # Fabry: 3 y 6 en dos meses; Pompe: 6 en el primero. Total visible de Fabry = 9.
        self._estudios("Fabry", 3, datetime(2026, 9, 10, tzinfo=tz))
        self._estudios("Fabry", 6, datetime(2026, 10, 10, tzinfo=tz))
        self._estudios("Pompe", 6, datetime(2026, 9, 12, tzinfo=tz))
        cargar()
        q = "?desde=2026-09-01&hasta=2026-10-31"
        clinica = self.c.get(f"/api/metricas/pestanas/clinica{q}&nivel=mes").json()
        evolucion = next(g for g in clinica["graficos"] if g["clave"] == "clinica.evolucion")
        clave_fabry = next(s["clave"] for s in evolucion["series"] if s["etiqueta"] == "Fabry")
        pestana = [f[clave_fabry] for f in evolucion["datos"]]
        t = self.c.post(f"/api/metricas/tarjetas{q}", {"titulo": "Fabry", "medida": "estudios_solicitados",
                                                         "filtro_dimension": "patologia", "filtro_valor": "Fabry",
                                                         "visual": "linea"}, content_type="application/json").json()
        tarjeta = [f["valor"] for f in t["grafico"]["datos"]]
        self.assertEqual(tarjeta, pestana)           # mismas celdas visibles y ocultas que la pestaña
        self.assertIsNone(tarjeta[0])                # el mes con 3 no se deduce de la tarjeta

    def test_numero_clinico_respeta_la_complementaria_entre_patologias(self):
        Patologia.objects.get_or_create(nombre="Pompe")
        e = crear_estudio(E.CREADO, medico=usuario("mx"), paciente_usuario=usuario("px", "Paciente"))
        Investiga.objects.create(id_estudio=e, id_patologia=Patologia.objects.get(nombre="Fabry"))
        for i in range(6):
            e = crear_estudio(E.CREADO, medico=usuario(f"my{i}"), paciente_usuario=usuario(f"py{i}", "Paciente"))
            Investiga.objects.create(id_estudio=e, id_patologia=Patologia.objects.get(nombre="Pompe"))
        cargar()
        # Fabry=1 se oculta; Pompe=6 se oculta como complementaria y la tarjeta de Pompe no lo revela.
        t = self._crear(titulo="Pompe", filtro_dimension="patologia", filtro_valor="Pompe").json()
        self.assertIsNone(t["indicador"]["valor"])

    def test_solo_las_propias_y_con_limite(self):
        ajena = self._crear().json()
        otro = _cliente(usuario("dir2", DIRECTOR))
        self.assertEqual(otro.delete(f"/api/metricas/tarjetas/{ajena['id_tarjeta']}").status_code, 404)
        self.assertEqual(otro.get("/api/metricas/tarjetas").json(), [])
        for _ in range(7):
            self._crear()
        self.assertEqual(self._crear().status_code, 400)            # límite de 8 (regla, no entrada inválida)
        self.assertEqual(_cliente(usuario("med", "Médico tratante")).get("/api/metricas/tarjetas").status_code, 403)


@unittest.skipUnless(connection.vendor == "postgresql", "Concurrencia real: requiere PostgreSQL")
class AlmacenConcurrenciaTests(TransactionTestCase):
    """Concurrencia real del almacén y de las tarjetas (solo PostgreSQL)."""
    def test_dos_cargas_a_la_vez_no_fallan(self):
        crear_estudio(E.CREADO)

        def una_carga(_):
            try:
                return cargar().exitosa
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=3) as hilos:
            self.assertEqual(list(hilos.map(una_carga, range(3))), [True, True, True])
        self.assertEqual(dw.HechoEstudio.objects.count(), 1)

    def test_altas_simultaneas_de_tarjetas_respetan_el_limite(self):
        from .services import crear_tarjeta
        from .tarjetas import LIMITE_TARJETAS
        director = usuario("dirc", DIRECTOR)
        cargar()

        def alta(i):
            try:
                crear_tarjeta(actor=director, datos={"titulo": f"T{i}", "medida": "pagos", "visual": "numero"})
                return True
            except Exception:
                return False
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=6) as hilos:
            resultados = list(hilos.map(alta, range(LIMITE_TARJETAS + 4)))
        from .models import TarjetaPersonalizada
        self.assertEqual(TarjetaPersonalizada.objects.filter(id_usuario=director).count(), LIMITE_TARJETAS)
        self.assertEqual(resultados.count(True), LIMITE_TARJETAS)


class DemoTests(TestCase):
    def test_se_niega_sin_bandera_o_con_base_remota(self):
        from unittest import mock
        from django.core.management import CommandError, call_command
        with self.assertRaises(CommandError):
            call_command("cargar_demo_metricas")
        with mock.patch("metricas.management.commands.cargar_demo_metricas.base_es_local", return_value=False),                 self.settings(DEBUG=True), self.assertRaises(CommandError):
            call_command("cargar_demo_metricas", base_local=True)


class InicioTests(TestCase):
    def setUp(self):
        self.director = usuario("dir", DIRECTOR)
        self.c = _cliente(self.director)

    def test_por_defecto_catorce_tarjetas(self):
        cuerpo = self.c.get("/api/metricas/inicio").json()
        self.assertEqual(cuerpo["claves"], INICIO_POR_DEFECTO)
        self.assertEqual(len(cuerpo["claves"]), 14)
        self.assertEqual(cuerpo["limite"], LIMITE_INICIO)

    def test_guardar_y_leer(self):
        claves = ["ingresos.recaudado", "estudios.serie"]
        r = self.c.put("/api/metricas/inicio", {"claves": claves, "periodo_dias": 30},
                       content_type="application/json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.c.get("/api/metricas/inicio").json()["claves"], claves)
        self.assertEqual(PreferenciaTablero.objects.get(id_usuario=self.director).periodo_dias, 30)

    def test_rechaza_claves_invalidas_duplicadas_o_de_mas(self):
        for claves in (["no.existe"], ["estudios.serie", "estudios.serie"], list(METRICAS)[:LIMITE_INICIO + 1]):
            with self.subTest(claves=claves):
                r = self.c.put("/api/metricas/inicio", {"claves": claves, "periodo_dias": 90},
                               content_type="application/json")
                self.assertEqual(r.status_code, 422)

    def test_umbrales_configurables(self):
        r = self.c.put("/api/metricas/inicio", {"claves": [], "periodo_dias": 30, "umbral_estancado_dias": 3,
                                                "umbral_lote_dias": 7, "umbral_inasistencia_pct": 10},
                       content_type="application/json")
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = self.c.get("/api/metricas/inicio").json()
        self.assertEqual((cuerpo["umbral_estancado_dias"], cuerpo["umbral_lote_dias"], cuerpo["umbral_inasistencia_pct"]),
                         (3, 7, 10))
        e = crear_estudio(E.CREADO)
        type(e).objects.filter(pk=e.pk).update(fecha_actualizacion=timezone.now() - timedelta(days=5))
        estudios = self.c.get("/api/metricas/pestanas/estudios").json()
        estancados = next(i for i in estudios["indicadores"] if i["clave"] == "estudios.estancados")
        self.assertEqual(estancados["valor"], 1)
        alertas = self.c.get("/api/metricas/resumen").json()["alertas"]
        self.assertTrue(any("estancados" in a["titulo"] for a in alertas))
        r = self.c.put("/api/metricas/inicio", {"claves": [], "periodo_dias": 30, "umbral_inasistencia_pct": 150},
                       content_type="application/json")
        self.assertEqual(r.status_code, 422)

    def test_periodo_de_la_preferencia_define_el_rango(self):
        PreferenciaTablero.objects.create(id_usuario=self.director, claves=[], periodo_dias=30)
        cuerpo = self.c.get("/api/metricas/pestanas/estudios").json()
        self.assertEqual(date.fromisoformat(cuerpo["hasta"]) - date.fromisoformat(cuerpo["desde"]), timedelta(days=29))


class ReglasPurasTests(SimpleTestCase):
    def test_supresion_y_complementaria(self):
        self.assertIsNone(suprimir(3))
        self.assertEqual(suprimir(0), 0)
        self.assertEqual(suprimir(5), 5)
        resultado = suprimir_desglose({"a": 2, "b": 7, "c": 20})
        self.assertIsNone(resultado["a"])
        self.assertIsNone(resultado["b"])          # complementaria: la menor visible
        self.assertEqual(resultado["c"], 20)
        self.assertIsNone(porcentaje_protegido(1, 4))
        # Única celda distinta de cero y oculta: valdría el total publicado en otro gráfico → se retiene todo.
        self.assertEqual(suprimir_desglose({"a": 3, "b": 0}), {"a": None, "b": None})
        self.assertEqual(suprimir_desglose({"a": 3, "b": 7}), {"a": None, "b": None})
        self.assertEqual(suprimir_desglose({"a": 0, "b": 0}), {"a": 0, "b": 0})

    def test_supresion_de_tabla_en_filas_y_columnas(self):
        from .privacidad import suprimir_tabla

        def lineas_con_una_oculta(original, tabla):
            filas, columnas = len(original), len(original[0])
            lineas = ([[(i, j) for j in range(columnas)] for i in range(filas)]
                      + [[(i, j) for i in range(filas)] for j in range(columnas)])
            # Lo que ve quien mira el gráfico: celdas ocultas (None). Si la tabla se retiene entera, también los ceros
            # quedan ocultos y no se sabe qué celda tenía casos: ninguna línea revela un valor con su total.
            return [c for c in lineas if sum(1 for i, j in c if tabla[i][j] is None) == 1
                    and any(tabla[i][j] is None and original[i][j] > 0 for i, j in c)]

        casos = [
            [[10, 6], [2, 6]],          # Fabry 10 y 2 (total visible en otro gráfico)
            [[2, 6], [10, 0]],          # línea con un solo valor distinto de cero
            [[3, 0], [0, 0]],           # un único valor chico en toda la tabla
            [[1, 9, 9], [9, 9, 9], [9, 9, 0]],
        ]
        for original in casos:
            with self.subTest(original=original):
                tabla = suprimir_tabla(original)
                self.assertEqual(lineas_con_una_oculta(original, tabla), [])
                for i, fila in enumerate(original):     # todo valor chico queda oculto
                    for j, v in enumerate(fila):
                        if 0 < v < 5:
                            self.assertIsNone(tabla[i][j])
        self.assertEqual(suprimir_tabla([[2, 6], [10, 0]]), [[None, None], [None, None]])
        self.assertEqual(suprimir_tabla([[10, 6], [7, 6]]), [[10, 6], [7, 6]])

    def test_percentil_por_rango_mas_cercano(self):
        from almacen.extraccion import percentil
        self.assertEqual(percentil(list(range(1, 11)), 90), 9)
        self.assertEqual(percentil(list(range(1, 21)), 90), 18)
        self.assertEqual(percentil([7], 90), 7)

    def test_tasa_clinica_oculta_numerador_o_complemento_chicos(self):
        from .privacidad import tasa_clinica_protegida
        self.assertIsNone(tasa_clinica_protegida(1, 6))      # 1 positivo: se despejaría con el total
        self.assertIsNone(tasa_clinica_protegida(5, 7))      # 2 negativos
        self.assertIsNone(tasa_clinica_protegida(2, 3))      # total chico
        self.assertEqual(tasa_clinica_protegida(5, 10), 50.0)
        self.assertEqual(tasa_clinica_protegida(0, 10), 0.0)

    def test_tendencia_lineal(self):
        proy = tendencia_lineal([10, 20, 30, 40], 2)
        self.assertEqual(proy.valores, [50, 60])
        self.assertEqual(proy.minimos, proy.valores)
        self.assertIsNone(tendencia_lineal([0, 0, 5, 10], 2))      # menos de 4 períodos con datos
        self.assertEqual(tendencia_lineal([40, 30, 20, 10], 6).valores[-1], 0)   # nunca negativo

    def test_neto_descuenta_el_cupon_salvo_mercado_pago(self):
        self.assertEqual(neto(Decimal("500"), "particular_tarjeta", Decimal("15")), 425.0)
        self.assertEqual(neto(Decimal("425"), "mercadopago", Decimal("15")), 425.0)
        self.assertEqual(neto(Decimal("500"), "particular_tarjeta", None), 500.0)


class ProximaAccionTests(TestCase):
    def _accion(self, estudio):
        estudio.refresh_from_db()
        return proxima_accion(estudio, armar_contexto([estudio.id_estudio]))

    def test_creado_sin_presupuesto(self):
        self.assertEqual(self._accion(crear_estudio(E.CREADO)), ("Emitir el presupuesto", "Administrativo"))

    def test_rechazada_va_al_reclamo_del_paciente(self):
        e = crear_estudio(E.PENDIENTE_AUTORIZACION)
        Presupuesto.objects.create(id_estudio=e, importe=500)
        Autorizacion.objects.create(id_estudio=e, resultado="Rechazada")
        self.assertEqual(self._accion(e), ("Reclamar ante la obra social", "Paciente"))

    def test_pago_anterior_al_retorno_d16_no_habilita(self):
        e = crear_estudio(E.POR_PAGAR)
        Presupuesto.objects.create(id_estudio=e, importe=500)
        pago = Pago.objects.create(id_estudio=e, importe=500, origen="particular_tarjeta")
        Pago.objects.filter(pk=pago.pk).update(fecha_creacion=timezone.now() - timedelta(days=30))
        CambioDeEstado.objects.create(id_estudio=e, estado=E.POR_PAGAR)       # retorno por más de 5 inasistencias
        self.assertEqual(self._accion(e)[0], "Pago o autorización pendiente")

    def test_pago_vigente_sin_turno_reserva(self):
        e = crear_estudio(E.POR_PAGAR)
        Presupuesto.objects.create(id_estudio=e, importe=500)
        Pago.objects.create(id_estudio=e, importe=500, origen="particular_tarjeta")
        self.assertEqual(self._accion(e), ("Reservar el turno", "Paciente"))

    def test_muestra_insuficiente_pide_remuestreo(self):
        e = crear_estudio(E.LISTO_PARA_RETIRAR)
        centro = CentroDeExtraccion.objects.create(ubicacion="Centro", id_provincia=Provincia.objects.create(
            nombre="Provincia"))
        turno = Turno.objects.create(id_estudio=e, id_centro_de_extraccion=centro,
                                     fecha_hora=timezone.now() - timedelta(days=2))
        Muestra.objects.create(id_turno=turno, volumen_ml=Decimal("1.5"),
                               estado_logistico=Muestra.EstadoLogistico.RECIBIDA)
        self.assertEqual(self._accion(e)[0], "Reservar un turno nuevo (remuestreo sin costo)")

    def test_cupon_no_cambia_la_accion(self):
        e = crear_estudio(E.POR_PAGAR)
        Presupuesto.objects.create(id_estudio=e, importe=500)
        cupon = Cupon.objects.create(codigo="X1", porcentaje_descuento=10, estado="usado",
                                     id_usuario=usuario("gerente", "Gerente médico"))
        Pago.objects.create(id_estudio=e, importe=500, origen="particular_tarjeta", id_cupon=cupon)
        self.assertEqual(self._accion(e)[0], "Reservar el turno")
