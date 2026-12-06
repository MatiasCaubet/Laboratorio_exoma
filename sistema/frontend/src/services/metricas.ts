// Tablero de la Dirección (D-33): solo lectura de métricas agregadas y configuración de la pestaña Inicio.
import { api } from './api';
import type {
  CargaAlmacen, GraficoMetrica, InicioTablero, NivelTiempo, OpcionesTarjeta, PestanaDatos, PestanaMetricas,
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

export const metricasService = {
  /** Una pestaña completa leída del almacén. `nivel`: agregación de tiempo de la pestaña (sin él, la automática). */
  pestana: (pestana: PestanaMetricas, periodo: Periodo, nivel?: NivelTiempo | null) =>
    api.get<PestanaDatos>(`/metricas/pestanas/${pestana}${consulta(periodo, nivel)}`),
  /** Guarda el nivel propio de un gráfico (vacío: vuelve al de la pestaña) y devuelve solo ese gráfico. */
  nivelGrafico: (clave: string, eleccion: { tiempo?: NivelTiempo | null; dimension?: string | null; circular?: 'dona' | 'torta' | null },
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
