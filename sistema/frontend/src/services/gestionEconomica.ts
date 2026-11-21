import { api } from './api';
import type { Presupuesto, EmitirPresupuestoPayload, ObraSocialPage, Autorizacion, CuponAsignadoOut } from '@/types';

export async function emitirPresupuesto(payload: EmitirPresupuestoPayload): Promise<Presupuesto> {
  return api.post<Presupuesto>('/presupuestos/emitir', payload);
}

export async function obtenerPresupuesto(estudioId: number): Promise<Presupuesto> {
  return api.get<Presupuesto>(`/presupuestos/${estudioId}`);
}

export async function listarObrasSociales(params?: {
  buscar?: string;
  pagina?: number;
  por_pagina?: number;
}): Promise<ObraSocialPage> {
  const query = new URLSearchParams();
  if (params?.buscar) query.append('buscar', params.buscar);
  if (params?.pagina) query.append('pagina', params.pagina.toString());
  if (params?.por_pagina) query.append('por_pagina', params.por_pagina.toString());
  return api.get<ObraSocialPage>(`/obras-sociales?${query.toString()}`);
}

export async function registrarAutorizacion(payload: {
  id_estudio: number;
  id_obra_social: number;
  resultado: 'Autorizada' | 'Rechazada';
}): Promise<Autorizacion> {
  return api.post<Autorizacion>('/autorizaciones', payload);
}

export async function listarAutorizaciones(estudioId?: number): Promise<Autorizacion[]> {
  const query = estudioId ? `?estudio_id=${estudioId}` : '';
  return api.get<Autorizacion[]>(`/autorizaciones${query}`);
}

export async function obtenerCuponPaciente(): Promise<CuponAsignadoOut | null> {
  return api.get<CuponAsignadoOut | null>(`/cupones/paciente`);
}