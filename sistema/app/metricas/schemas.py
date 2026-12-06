"""Contratos del tablero de la Dirección (D-41). Respuestas genéricas y ya agregadas: el frontend dibuja cada gráfico
con los charts de shadcn según `tipo`, sin recibir filas de Pacientes ni identificadores internos.

Un valor suprimido por privacidad llega como null; `suprimido` / `hay_suprimidos` avisan al cliente para rotularlo."""
from datetime import date, datetime
from typing import Any, Literal

from ninja import Field, Schema
from pydantic import field_validator

from .catalogo import LIMITE_INICIO, METRICAS, PERIODO_MAXIMO_DIAS

Formato = Literal["entero", "decimal", "porcentaje", "dinero", "dias"]
TipoGrafico = Literal[
    "barras", "barras_apiladas", "barras_horizontales", "linea", "area", "proyeccion", "dona", "torta", "treemap",
    "radar", "radial", "tabla",
]
Pestana = Literal[
    "estudios", "ingresos", "clinica", "extracciones", "logistica", "bioinformatica", "medicos", "sistema",
    "proyecciones",
]


class IndicadorOut(Schema):
    clave: str
    titulo: str
    pregunta: str
    valor: float | None = None
    formato: Formato
    variacion: float | None = None          # % contra el período anterior; null si no corresponde
    suprimido: bool = False
    no_medible: bool = False
    nota: str | None = None


class SerieOut(Schema):
    clave: str
    etiqueta: str


NivelTiempo = Literal["dia", "semana", "mes", "trimestre", "anio"]


class OpcionDimensionOut(Schema):
    valor: str
    etiqueta: str


class NivelesGraficoOut(Schema):
    tiempo: bool                               # admite elegir día / semana / mes / trimestre / año
    tiempo_actual: NivelTiempo | None = None
    validos: list[NivelTiempo] = []             # niveles de tiempo que admite este gráfico
    tiempo_propio: bool = False                # el gráfico tiene un nivel propio, distinto del de la pestaña
    dimensiones: list[OpcionDimensionOut]      # categorías alternativas (vacío: no admite)
    dimension_actual: str | None = None
    circular: Literal["dona", "torta"] | None = None   # distribución chica: forma elegida (null: no aplica)


class GraficoOut(Schema):
    clave: str
    titulo: str
    pregunta: str
    tipo: TipoGrafico
    eje: str                                 # clave de la categoría en cada fila de `datos`
    eje_etiqueta: str                        # nombre visible de esa columna
    series: list[SerieOut]
    datos: list[dict[str, Any]]
    formato: Formato = "entero"
    hay_suprimidos: bool = False
    no_medible: bool = False
    estimacion: bool = False                 # proyección: rotular como estimación no normativa
    nota: str | None = None
    niveles: NivelesGraficoOut


class CargaOut(Schema):
    fecha_hora: datetime                       # momento de la carga del almacén que se está mostrando
    desactualizada: bool                       # más vieja que ALMACEN_VIGENCIA_MINUTOS


class PestanaOut(Schema):
    pestana: Pestana
    desde: date
    hasta: date
    foto_actual: bool                         # las métricas de estado son las de la última carga
    nivel: NivelTiempo | None                 # nivel de tiempo de la pestaña (null si no tiene series de tiempo)
    niveles_validos: list[NivelTiempo]
    carga: CargaOut
    indicadores: list[IndicadorOut]
    graficos: list[GraficoOut]


class NivelGraficoIn(Schema):
    """Nivel propio de un gráfico. `tiempo` vacío vuelve al nivel de la pestaña; `circular` elige dona o torta."""
    tiempo: NivelTiempo | None = None
    dimension: str | None = Field(None, max_length=30)
    circular: Literal["dona", "torta"] | None = None


class VisibilidadIn(Schema):
    clave: str = Field(..., max_length=80)
    visible: bool


class NivelPestanaIn(Schema):
    pestana: Pestana
    nivel: NivelTiempo | None = None              # null: vuelve al nivel automático


class PreferenciasVistaOut(Schema):
    ocultos: list[str]
    niveles_pestana: dict[str, NivelTiempo]


class AlertaOut(Schema):
    nivel: Literal["info", "warn", "danger"]
    titulo: str
    detalle: str
    pestana: Pestana


class ResumenOut(Schema):
    desde: date
    hasta: date
    carga: CargaOut
    frases: list[str]
    alertas: list[AlertaOut]


class MetricaDisponibleOut(Schema):
    clave: str
    titulo: str
    pestana: Pestana


class InicioOut(Schema):
    claves: list[str]
    ocultos: list[str] = []
    niveles_pestana: dict[str, NivelTiempo] = {}
    periodo_dias: int
    umbral_estancado_dias: int
    umbral_lote_dias: int
    umbral_inasistencia_pct: int
    limite: int
    por_defecto: list[str]
    disponibles: list[MetricaDisponibleOut]


class InicioIn(Schema):
    claves: list[str] = Field(..., max_length=LIMITE_INICIO)
    # Opcionales: lo que no se envía conserva el valor guardado.
    periodo_dias: int | None = Field(None, ge=7, le=PERIODO_MAXIMO_DIAS)
    umbral_estancado_dias: int | None = Field(None, ge=1, le=365)
    umbral_lote_dias: int | None = Field(None, ge=1, le=365)
    umbral_inasistencia_pct: int | None = Field(None, ge=1, le=100)

    @field_validator("claves")
    @classmethod
    def claves_validas(cls, claves: list[str]) -> list[str]:
        desconocidas = [c for c in claves if c not in METRICAS]
        if desconocidas:
            raise ValueError("Hay métricas que no existen en el tablero.")
        if len(set(claves)) != len(claves):
            raise ValueError("Una métrica no puede fijarse dos veces.")
        return claves


# ------------------------------------------------------------------ tarjetas personalizadas
class TarjetaIn(Schema):
    titulo: str = Field(..., min_length=1, max_length=80)
    medida: str = Field(..., max_length=40)
    filtro_dimension: str | None = Field(None, max_length=20)
    filtro_valor: str | None = Field(None, max_length=255)
    periodo_dias: int | None = None                 # null: el período del tablero
    visual: Literal["numero", "linea"] = "numero"


class TarjetaOut(Schema):
    id_tarjeta: int
    titulo: str
    medida: str
    medida_titulo: str
    filtro_dimension: str | None
    filtro_valor: str | None
    periodo_dias: int | None
    visual: Literal["numero", "linea"]
    orden: int
    descripcion: str
    indicador: IndicadorOut | None = None
    grafico: GraficoOut | None = None


class OpcionMedidaOut(Schema):
    valor: str
    etiqueta: str
    filtros: list[str]


class OpcionDimensionTarjetaOut(Schema):
    valor: str
    etiqueta: str
    clinica: bool
    valores: list[str]


class OpcionesTarjetaOut(Schema):
    medidas: list[OpcionMedidaOut]
    dimensiones: list[OpcionDimensionTarjetaOut]
    periodos: list[int]
    limite: int


class OrdenTarjetasIn(Schema):
    ids: list[int] = Field(..., max_length=20)
