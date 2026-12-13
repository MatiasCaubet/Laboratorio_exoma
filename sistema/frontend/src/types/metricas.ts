// Contratos del tablero de la Dirección (D-41), sincronizados con `app/metricas/schemas.py` (snake_case).
// Los datos llegan ya agregados; un valor suprimido por privacidad llega como null.

export type FormatoMetrica = 'entero' | 'decimal' | 'porcentaje' | 'dinero' | 'dias';
export type TipoGrafico =
  | 'barras' | 'barras_apiladas' | 'barras_horizontales' | 'linea' | 'area' | 'proyeccion' | 'dona' | 'torta'
  | 'treemap' | 'radar' | 'radial' | 'tabla';
export type PestanaMetricas =
  | 'estudios' | 'ingresos' | 'clinica' | 'extracciones' | 'logistica' | 'bioinformatica' | 'medicos' | 'sistema'
  | 'proyecciones';

export interface IndicadorMetrica {
  clave: string;
  titulo: string;
  pregunta: string;
  valor: number | null;
  formato: FormatoMetrica;
  variacion: number | null;
  suprimido: boolean;
  no_medible: boolean;
  nota: string | null;
  /** Jerarquías por las que se puede desglosar (roll-up y drill-down); vacío si ninguna. */
  jerarquias: OpcionJerarquia[];
}

export interface OpcionJerarquia {
  valor: string;
  etiqueta: string;
}

export interface SerieMetrica {
  clave: string;
  etiqueta: string;
  /** Miembro de la jerarquía que representa la serie (para bajar de nivel con un clic). */
  valor?: string | null;
}

/** Nivel elegido de una jerarquía de categorías: de lo más agregado (Total) a lo más detallado. */
export interface CategoriaNiveles {
  jerarquia: string;
  etiqueta: string;
  niveles: { clave: string; etiqueta: string }[];
  nivel: string;
  ruta: { nivel: string; etiqueta: string; valor: string }[];
  puede_subir: boolean;
  puede_bajar: boolean;
}

/** Valor de un indicador repartido por el nivel elegido de una jerarquía. */
export interface DesgloseMetrica {
  clave: string;
  titulo: string;
  pregunta: string;
  formato: FormatoMetrica;
  categoria: CategoriaNiveles;
  eje_etiqueta: string;
  filas: { categoria: string; valor: number | null }[];
  suprimido: boolean;
  nota: string | null;
}

/** Pedido de navegación (roll-up y drill-down) de un gráfico o indicador. No se guarda. */
export interface ConsultaNavegacion {
  jerarquia?: string | null;
  nivel_cat?: string | null;
  /** Miembros elegidos con un clic, de los niveles más agregados. */
  filtros?: { nivel: string; valor: string }[];
  tiempo?: NivelTiempo | null;
  desde?: string;
  hasta?: string;
}

export type FilaMetrica = Record<string, string | number | null | number[]>;

export type NivelTiempo = 'dia' | 'semana' | 'mes' | 'trimestre' | 'semestre' | 'anio' | 'periodo';

export interface NivelesGrafico {
  tiempo: boolean;
  tiempo_actual: NivelTiempo | null;
  validos: NivelTiempo[];
  tiempo_propio: boolean;
  jerarquias: OpcionJerarquia[];
  categoria: CategoriaNiveles | null;
  /** Qué hace un clic: bajar dentro de una categoría, de una serie o de un período. */
  drill: 'categoria' | 'serie' | 'periodo' | null;
  circular: 'dona' | 'torta' | null;
}

export interface CargaAlmacen {
  fecha_hora: string;
  desactualizada: boolean;
}

export interface GraficoMetrica {
  clave: string;
  titulo: string;
  pregunta: string;
  tipo: TipoGrafico;
  eje: string;
  eje_etiqueta: string;
  series: SerieMetrica[];
  datos: FilaMetrica[];
  formato: FormatoMetrica;
  hay_suprimidos: boolean;
  no_medible: boolean;
  estimacion: boolean;
  nota: string | null;
  niveles: NivelesGrafico;
}

export interface PestanaDatos {
  pestana: PestanaMetricas;
  desde: string;
  hasta: string;
  foto_actual: boolean;
  nivel: NivelTiempo | null;
  niveles_validos: NivelTiempo[];
  carga: CargaAlmacen;
  indicadores: IndicadorMetrica[];
  graficos: GraficoMetrica[];
}

export interface AlertaTablero {
  nivel: 'info' | 'warn' | 'danger';
  titulo: string;
  detalle: string;
  pestana: PestanaMetricas;
}

export interface ResumenTablero {
  desde: string;
  hasta: string;
  carga: CargaAlmacen;
  frases: string[];
  alertas: AlertaTablero[];
}

export interface MetricaDisponible {
  clave: string;
  titulo: string;
  pestana: PestanaMetricas;
}

export interface InicioTablero {
  claves: string[];
  ocultos: string[];
  niveles_pestana: Partial<Record<PestanaMetricas, NivelTiempo>>;
  periodo_dias: number;
  umbral_estancado_dias: number;
  umbral_lote_dias: number;
  umbral_inasistencia_pct: number;
  limite: number;
  por_defecto: string[];
  disponibles: MetricaDisponible[];
}

// Tarjetas personalizadas de Inicio (D-41, 2026-12-06): configuración guardada y resultado recalculado.
export interface TarjetaPersonal {
  id_tarjeta: number;
  titulo: string;
  medida: string;
  medida_titulo: string;
  filtro_dimension: string | null;
  filtro_valor: string | null;
  periodo_dias: number | null;
  visual: 'numero' | 'linea';
  orden: number;
  descripcion: string;
  indicador: IndicadorMetrica | null;
  grafico: GraficoMetrica | null;
}

export interface TarjetaEntrada {
  titulo: string;
  medida: string;
  filtro_dimension: string | null;
  filtro_valor: string | null;
  periodo_dias: number | null;
  visual: 'numero' | 'linea';
}

export interface OpcionesTarjeta {
  medidas: { valor: string; etiqueta: string; filtros: string[]; jerarquias: string[] }[];
  dimensiones: { valor: string; etiqueta: string; clinica: boolean; valores: string[] }[];
  periodos: number[];
  limite: number;
}

export interface PreferenciasVista {
  ocultos: string[];
  niveles_pestana: Partial<Record<PestanaMetricas, NivelTiempo>>;
}
