"""CT: regresiones estáticas entre el OpenAPI real del tablero y los tipos de `frontend/src/types/metricas.ts`:
mismos campos, mismos campos anulables y mismos valores cerrados (Literal) en cada respuesta y entrada."""
import re
from pathlib import Path

from django.test import SimpleTestCase

from config.api import api as ninja_api

CONTRATOS = {
    "OpcionDimensionOut": "OpcionJerarquia",
    "IndicadorOut": "IndicadorMetrica",
    "SerieOut": "SerieMetrica",
    "CategoriaOut": "CategoriaNiveles",
    "DesgloseOut": "DesgloseMetrica",
    "NivelesGraficoOut": "NivelesGrafico",
    "GraficoOut": "GraficoMetrica",
    "CargaOut": "CargaAlmacen",
    "PestanaOut": "PestanaDatos",
    "AlertaOut": "AlertaTablero",
    "ResumenOut": "ResumenTablero",
    "MetricaDisponibleOut": "MetricaDisponible",
    "InicioOut": "InicioTablero",
    "TarjetaIn": "TarjetaEntrada",
    "TarjetaOut": "TarjetaPersonal",
    "OpcionesTarjetaOut": "OpcionesTarjeta",
    "PreferenciasVistaOut": "PreferenciasVista",
}

# Uniones cerradas declaradas como `export type` y el campo del OpenAPI que las define.
UNIONES = {
    "FormatoMetrica": ("GraficoOut", "formato"),
    "TipoGrafico": ("GraficoOut", "tipo"),
    "PestanaMetricas": ("PestanaOut", "pestana"),
    "NivelTiempo": ("NivelGraficoIn", "tiempo"),
}


class ContratosTableroTests(SimpleTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.schemas = ninja_api.get_openapi_schema()["components"]["schemas"]
        ruta = Path(__file__).resolve().parents[2] / "frontend" / "src" / "types" / "metricas.ts"
        cls.typescript = re.sub(r"/\*.*?\*/|//[^\n]*", "", ruta.read_text(encoding="utf-8"), flags=re.DOTALL)

    def campos_ts(self, interfaz):
        """Campos de primer nivel de una interface: {nombre: tipo}."""
        inicio = re.search(rf"export interface {interfaz}\s*\{{", self.typescript)
        self.assertIsNotNone(inicio, f"No se encontró la interface {interfaz}")
        campos, buffer, nivel = {}, "", 0
        for caracter in self.typescript[inicio.end():]:
            if caracter == "}" and nivel == 0:
                break
            nivel += {"{": 1, "}": -1}.get(caracter, 0)
            if caracter == ";" and nivel == 0:
                declaracion = re.match(r"(\w+)\??\s*:\s*(.*)$", buffer.strip(), flags=re.DOTALL)
                if declaracion:
                    campos[declaracion.group(1)] = " ".join(declaracion.group(2).split())
                buffer = ""
            else:
                buffer += caracter
        return campos

    @staticmethod
    def anulable_ts(tipo):
        """True si el `| null` está en el primer nivel del tipo (no dentro de un objeto o genérico)."""
        nivel, partes = 0, [""]
        for caracter in tipo:
            nivel += {"{": 1, "<": 1, "(": 1, "}": -1, ">": -1, ")": -1}.get(caracter, 0)
            if caracter == "|" and nivel == 0:
                partes.append("")
            else:
                partes[-1] += caracter
        return "null" in [parte.strip() for parte in partes]

    def test_ct_campos_del_tablero(self):
        for esquema, interfaz in CONTRATOS.items():
            with self.subTest(esquema=esquema):
                self.assertEqual(set(self.campos_ts(interfaz)), set(self.schemas[esquema]["properties"]))

    def test_ct_campos_anulables_del_tablero(self):
        for esquema, interfaz in CONTRATOS.items():
            campos = self.campos_ts(interfaz)
            for nombre, propiedad in self.schemas[esquema]["properties"].items():
                anulable = {"type": "null"} in propiedad.get("anyOf", [])
                with self.subTest(esquema=esquema, campo=nombre):
                    self.assertEqual(self.anulable_ts(campos.get(nombre, "")), anulable)

    def test_ct_valores_cerrados_del_tablero(self):
        for nombre, (esquema, campo) in UNIONES.items():
            propiedad = self.schemas[esquema]["properties"][campo]
            enum = propiedad.get("enum") or next(v["enum"] for v in propiedad["anyOf"] if "enum" in v)
            declaracion = re.search(rf"export type {nombre} =([^;]+);", self.typescript)
            with self.subTest(union=nombre):
                self.assertIsNotNone(declaracion)
                self.assertEqual(set(re.findall(r"'([^']+)'", declaracion.group(1))), set(enum))
