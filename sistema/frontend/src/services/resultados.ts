// Llamadas del módulo resultados (fase 11). Contrato: sistema/app/resultados/controller.py.
import { api } from './api';
import type {
  DetalleEstudioBio, EstudioBandeja, EstudioHistorial, EstudioInformado, InformeEmitido, Pagina,
  VarianteRegistrada, VariantesDisponibles,
} from '@/types';

const BASE = '/resultados';

// Etiqueta N-01 exacta (sistema/app/estudios/estados.py).
export const ESTADO_EN_ANALISIS = 'En análisis de un bioinformático';

// O38: valores del Resultado del estudio (sistema/app/estudios/estados.py, ResultadoEstudio).
export const RESULTADOS_ESTUDIO = ['Positivo', 'Negativo'] as const;
export type ResultadoEstudio = (typeof RESULTADOS_ESTUDIO)[number];

export const codigoEstudio = (id: number) => `EST-${String(id).padStart(4, '0')}`;

export interface FiltrosInformados {
  estudio?: string;
  patologia?: string;
  desde?: string;
  hasta?: string;
}

export const TAMANIO_PAGINA = 20; // igual a resultados/controller.py

export const resultadosService = {
  bandeja: (pagina = 1) => api.get<Pagina<EstudioBandeja>>(`${BASE}/bandeja?page=${pagina}`),
  enAnalisis: () => api.get<EstudioBandeja[]>(`${BASE}/en-analisis`),
  tomar: (id: number) => api.post<EstudioBandeja>(`${BASE}/estudios/${id}/tomar`, {}),
  detalle: (id: number) => api.get<DetalleEstudioBio>(`${BASE}/estudios/${id}`),
  variantesDisponibles: (id: number, gen: string, limite = 20, desplazamiento = 0) =>
    api.get<VariantesDisponibles>(
      `${BASE}/estudios/${id}/genes/${encodeURIComponent(gen)}/variantes?limite=${limite}&desplazamiento=${desplazamiento}`,
    ),
  registrarVariante: (id: number, gen: string, identificador: string) =>
    api.post<VarianteRegistrada>(`${BASE}/estudios/${id}/variantes`, { gen, identificador }),
  emitirInforme: (id: number, resultado: ResultadoEstudio) =>
    api.post<InformeEmitido>(`${BASE}/estudios/${id}/informe`, { resultado }),
  informados: (filtros: FiltrosInformados = {}, pagina = 1) => {
    const params = new URLSearchParams({ page: String(pagina) });
    Object.entries(filtros).forEach(([clave, valor]) => {
      if (valor) params.set(clave, valor);
    });
    const query = params.toString();
    return api.get<Pagina<EstudioInformado>>(`${BASE}/informados${query ? `?${query}` : ''}`);
  },
  historial: (pagina = 1) => api.get<Pagina<EstudioHistorial>>(`${BASE}/historial?page=${pagina}`),
  historialDetalle: (id: number) => api.get<EstudioHistorial>(`${BASE}/historial/${id}`),
  descargarInforme: (id: number) => api.descargar(`${BASE}/estudios/${id}/informe.pdf`, `informe-${codigoEstudio(id)}.pdf`),
  descargarDatosCrudos: (id: number) =>
    api.descargar(`${BASE}/estudios/${id}/datos-crudos`, `datos-crudos-${codigoEstudio(id)}.actg`),
};

export const formatearFecha = (iso: string | null) =>
  iso ? new Date(iso).toLocaleDateString('es-AR') : '—';
