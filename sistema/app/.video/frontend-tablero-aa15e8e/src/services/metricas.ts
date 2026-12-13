// Tablero de la Dirección (D-41): solo lectura de métricas agregadas y configuración de la pestaña Inicio.
import { api } from './api';
import type {
  CargaAlmacen, ConsultaNavegacion, DesgloseMetrica, GraficoMetrica, InicioTablero, NivelTiempo, OpcionesTarjeta, PestanaDatos, PestanaMetricas,
  PreferenciasVista, ResumenTablero, TarjetaEntrada, TarjetaPersonal,
} from '@/types/metricas';

export interface Periodo {
  desde?: string;
  hasta?: string;
}

const consulta = ({ desde, hasta }: Periodo, nivel?: NivelTiempo | null) => {
  const params = new URLSearchParams();
  if (desde) params.set('desde', desde);
  if (hasta) params.set('hasta', hasta);
  if (nivel) params.set('nivel', nivel);
  const texto = params.toString();
  return texto ? `?${texto}` : '';
};

/** Parámetros de navegación (roll-up y drill-down): los filtros van repetidos como `filtro=nivel:valor`. */
const navegacion = (periodo: Periodo, q: ConsultaNavegacion, nivel?: NivelTiempo | null) => {
  const params = new URLSearchParams();
  const desde = q.desde ?? periodo.desde;
  const hasta = q.hasta ?? periodo.hasta;
  if (desde) params.set('desde', desde);
  if (hasta) params.set('hasta', hasta);
  if (nivel) params.set('nivel', nivel);
  if (q.tiempo) params.set('tiempo', q.tiempo);
  if (q.jerarquia) params.set('jerarquia', q.jerarquia);
  if (q.nivel_cat) params.set('nivel_cat', q.nivel_cat);
  (q.filtros ?? []).forEach((f) => params.append('filtro', `${f.nivel}:${f.valor}`));
  const texto = params.toString();
  return texto ? `?${texto}` : '';
};

export const metricasService = {
  /** Un gráfico recalculado para navegarlo (subir o bajar de nivel, clic en un miembro). No guarda nada. */
  grafico: (clave: string, q: ConsultaNavegacion, periodo: Periodo, nivel?: NivelTiempo | null) =>
    api.get<GraficoMetrica>(`/metricas/graficos/${clave}${navegacion(periodo, q, nivel)}`),
  /** Valor de un indicador repartido por el nivel elegido de una jerarquía. */
  desglose: (clave: string, q: ConsultaNavegacion, periodo: Periodo) =>
    api.get<DesgloseMetrica>(`/metricas/indicadores/${clave}/desglose${navegacion(periodo, q)}`),
  /** Una tarjeta propia con otro nivel de tiempo (si es una línea). */
  tarjeta: (id: number, q: ConsultaNavegacion, periodo: Periodo) =>
    api.get<TarjetaPersonal>(`/metricas/tarjetas/${id}${navegacion(periodo, q)}`),
  desgloseTarjeta: (id: number, q: ConsultaNavegacion, periodo: Periodo) =>
    api.get<DesgloseMetrica>(`/metricas/tarjetas/${id}/desglose${navegacion(periodo, q)}`),
  /** Una pestaña completa leída del almacén. `nivel`: agregación de tiempo de la pestaña (sin él, la automática). */
  pestana: (pestana: PestanaMetricas, periodo: Periodo, nivel?: NivelTiempo | null) =>
    api.get<PestanaDatos>(`/metricas/pestanas/${pestana}${consulta(periodo, nivel)}`),
  /** Guarda el nivel propio de un gráfico (vacío: vuelve al de la pestaña) y devuelve solo ese gráfico. */
  nivelGrafico: (clave: string, eleccion: { tiempo?: NivelTiempo | null; jerarquia?: string | null; nivel_cat?: string | null; circular?: 'dona' | 'torta' | null },
    periodo: Periodo,
    nivel?: NivelTiempo | null) =>
    api.put<GraficoMetrica>(`/metricas/graficos/${clave}/nivel${consulta(periodo, nivel)}`, eleccion),
  actualizarAlmacen: () => api.post<CargaAlmacen>('/metricas/almacen/actualizar', {}),
  /** Muestra u oculta una métrica en su pestaña (se guarda en la preferencia). */
  visibilidad: (clave: string, visible: boolean) =>
    api.put<PreferenciasVista>('/metricas/preferencias/visibilidad', { clave, visible }),
  /** Nivel de tiempo de una pestaña; null vuelve al automático. */
  nivelPestana: (pestana: PestanaMetricas, nivel: NivelTiempo | null) =>
    api.put<PreferenciasVista>('/metricas/preferencias/nivel-pestana', { pestana, nivel }),
  opcionesTarjetas: () => api.get<OpcionesTarjeta>('/metricas/tarjetas/opciones'),
  tarjetas: (periodo: Periodo) => api.get<TarjetaPersonal[]>(`/metricas/tarjetas${consulta(periodo)}`),
  crearTarjeta: (datos: TarjetaEntrada, periodo: Periodo) =>
    api.post<TarjetaPersonal>(`/metricas/tarjetas${consulta(periodo)}`, datos),
  editarTarjeta: (id: number, datos: TarjetaEntrada, periodo: Periodo) =>
    api.put<TarjetaPersonal>(`/metricas/tarjetas/${id}${consulta(periodo)}`, datos),
  eliminarTarjeta: (id: number) => api.delete<void>(`/metricas/tarjetas/${id}`),
  ordenarTarjetas: (ids: number[]) => api.put<void>('/metricas/tarjetas/orden', { ids }),
  resumen: (periodo: Periodo) => api.get<ResumenTablero>(`/metricas/resumen${consulta(periodo)}`),
  inicio: () => api.get<InicioTablero>('/metricas/inicio'),
  /** Guarda las métricas fijadas junto con el período por defecto y los umbrales de las alertas. */
  guardarInicio: (claves: string[], config: Pick<InicioTablero,
    'periodo_dias' | 'umbral_estancado_dias' | 'umbral_lote_dias' | 'umbral_inasistencia_pct'>) =>
    api.put<InicioTablero>('/metricas/inicio', { claves, ...config }),
};
