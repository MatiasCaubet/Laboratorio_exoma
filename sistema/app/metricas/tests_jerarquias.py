"""Roll-up y drill-down del tablero (CT del 2026-12-10). Plan: plans/features/metricas/plan-jerarquias-rollup-drilldown.md."""
from datetime import date

from django.test import Client, SimpleTestCase, TestCase

from almacen.etl import cargar
from almacen import jerarquias as ref
from config.factories import estudio as crear_estudio, usuario
from estudios.estados import EstadoEstudio as E
from usuarios.roles import DIRECTOR

from .desglose import DESGLOSES
from .jerarquias import JERARQUIAS, parsear_filtros, seleccion
from .pestanas import GRAFICOS
from .catalogo import METRICAS

SIN_JERARQUIA = {"estudios.flujo", "ingresos.tasa_por_os", "sistema.fallos_integracion"}      # no medibles
DE_TIEMPO = {"estudios.serie", "bioinformatica.flujo_semanal", "proyecciones.informados", "proyecciones.altas",
             "proyecciones.ingresos", "proyecciones.turnos"}


class ReferenciasTests(SimpleTestCase):
    def test_regiones_y_rangos_etarios(self):
        self.assertEqual(ref.region_de("Chubut"), "Patagonia")
        self.assertEqual(ref.region_de("Atlántida"), "Sin clasificar")
        self.assertEqual(ref.rango_etario(date(2026, 1, 1), date(2026, 3, 1)), "Menor de 4 meses")

    def test_cuotas(self):
        self.assertEqual(ref.plazo_y_modalidad(1)[2], "Contado")


class CoberturaTests(TestCase):
    """Todo gráfico medible y todo indicador admiten al menos una jerarquía o el nivel de tiempo."""

    def test_cada_grafico_tiene_jerarquia_o_tiempo(self):
        for clave, d in GRAFICOS.items():
            if clave in SIN_JERARQUIA:
                continue
            with self.subTest(clave=clave):
                self.assertTrue(d.ejes or d.tiempo, clave)

    def test_cada_indicador_tiene_desglose(self):
        faltan = [k for k in METRICAS if k.split(".")[0] != "x" and k not in DESGLOSES and k not in GRAFICOS]
        self.assertEqual(faltan, [])


class NavegacionTests(TestCase):
    def setUp(self):
        self.c = Client()
        self.c.force_login(usuario("dir", DIRECTOR))
        for i in range(3):
            crear_estudio(E.CREADO, medico=usuario(f"m{i}"), paciente_usuario=usuario(f"p{i}", "Paciente"))
        cargar()

    def test_cada_nivel_de_cada_grafico_responde(self):
        for clave, d in GRAFICOS.items():
            for e in d.ejes:
                jer = JERARQUIAS[e.jerarquia]
                for n in jer.niveles:
                    with self.subTest(clave=clave, jerarquia=e.jerarquia, nivel=n.clave):
                        r = self.c.get(f"/api/metricas/graficos/{clave}?jerarquia={e.jerarquia}&nivel_cat={n.clave}")
                        self.assertEqual(r.status_code, 200, r.content)

    def test_cada_nivel_de_cada_indicador_responde(self):
        for clave, d in DESGLOSES.items():
            for e in d.ejes:
                for n in JERARQUIAS[e.jerarquia].niveles:
                    with self.subTest(clave=clave, jerarquia=e.jerarquia, nivel=n.clave):
                        r = self.c.get(f"/api/metricas/indicadores/{clave}/desglose?jerarquia={e.jerarquia}"
                                       f"&nivel_cat={n.clave}")
                        self.assertEqual(r.status_code, 200, r.content)

    def test_subir_conserva_el_total(self):
        def total(nivel):
            r = self.c.get(f"/api/metricas/graficos/estudios.por_estado?jerarquia=geografia&nivel_cat={nivel}").json()
            return sum(f["cantidad"] or 0 for f in r["datos"])
        self.assertEqual(total("centro"), total("provincia"))
        self.assertEqual(total("provincia"), total("region"))
        self.assertEqual(total("region"), total("total"))

    def test_entradas_invalidas_422(self):
        base = "/api/metricas/graficos/estudios.por_estado"
        self.assertEqual(self.c.get(f"{base}?jerarquia=galaxia").status_code, 422)
        self.assertEqual(self.c.get(f"{base}?jerarquia=geografia&nivel_cat=planeta").status_code, 422)
        self.assertEqual(self.c.get(f"{base}?filtro=basura").status_code, 422)
        self.assertEqual(self.c.get("/api/metricas/graficos/no.existe").status_code, 404)
        self.assertEqual(self.c.get("/api/metricas/indicadores/no.existe/desglose").status_code, 404)

    def test_navegar_no_guarda_nada(self):
        from .models import PreferenciaTablero
        self.c.get("/api/metricas/graficos/estudios.por_estado?jerarquia=geografia&nivel_cat=region")
        self.assertFalse(PreferenciaTablero.objects.exists())

    def test_ruta_de_clic_y_filtro(self):
        r = self.c.get("/api/metricas/graficos/estudios.por_estado?jerarquia=geografia&nivel_cat=provincia"
                       "&filtro=region:Pampeana").json()
        self.assertEqual(r["niveles"]["categoria"]["ruta"][0]["valor"], "Pampeana")

    def test_no_se_guarda_fecha_de_nacimiento(self):
        from almacen import models as dw
        nombres = {f.name for m in (dw.HechoPaciente, dw.HechoEstudio) for f in m._meta.get_fields()}
        self.assertNotIn("fecha_nacimiento", nombres)
