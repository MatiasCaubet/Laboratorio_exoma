// Llamadas del módulo logística (fase 10). Contrato: sistema/app/logistica/controller.py.
import { api } from './api';
import type { EtapaLote, Llegada, MuestraRecibida, MuestraTransporte, OrdenDelDia, Pagina, RecorridoHistorial, ResumenSampleSets, SampleSetLote } from '@/types';

const BASE = '/logistica';

export const codigoLote = (id: number) => `SS-${String(id).padStart(4, '0')}`;
export const codigoMuestra = (id: number) => `M-${String(id).padStart(4, '0')}`;

export const logisticaService = {
  ordenDelDia: (fecha?: string) => api.get<OrdenDelDia>(`${BASE}/orden-del-dia${fecha ? `?fecha=${fecha}` : ''}`),
  historial: (pagina = 1) => api.get<Pagina<RecorridoHistorial>>(`${BASE}/historial?page=${pagina}`),
  registrarRecogida: (idCentro: number, muestras: number[]) =>
    api.post<MuestraTransporte[]>(`${BASE}/recogidas`, { id_centro: idCentro, muestras }),
  registrarLlegada: () => api.post<Llegada>(`${BASE}/llegadas`, {}),
  muestrasRecibidas: (pagina = 1) => api.get<Pagina<MuestraRecibida>>(`${BASE}/muestras-recibidas?page=${pagina}`),
  sampleSets: (pagina = 1, etapa?: EtapaLote) =>
    api.get<Pagina<SampleSetLote>>(`${BASE}/sample-sets?page=${pagina}${etapa ? `&etapa=${etapa}` : ''}`),
  resumenSampleSets: () => api.get<ResumenSampleSets>(`${BASE}/sample-sets/resumen`),
  registrarSellado: (id: number) => api.post<SampleSetLote>(`${BASE}/sample-sets/${id}/sellado`, {}),
  programarRetiro: (id: number, fechaHora: string, lugar: string) =>
    api.post<SampleSetLote>(`${BASE}/sample-sets/${id}/retiro`, { fecha_hora: fechaHora, lugar }),
  descargarCsv: (id: number) => api.descargar(`${BASE}/sample-sets/${id}/csv`, `${codigoLote(id)}.csv`),
  descargarAutorizacion: (id: number) =>
    api.descargar(`${BASE}/sample-sets/${id}/autorizacion.pdf`, `autorizacion-${codigoLote(id)}.pdf`),
};

/** Solo se enlaza una URL de estado https (la valida también el backend, D-24). */
export const esUrlSegura = (url: string | null): url is string => Boolean(url && url.startsWith('https://'));

export const formatearFechaHora = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' }) : '—';
