import { api } from './api';
import type { AltaEstudioPayload, EstudioOut, EstudioListOut, PatologiaOut } from '@/types';

export async function darAltaEstudio(payload: AltaEstudioPayload): Promise<EstudioOut> {
  return api.post<EstudioOut>('/estudios/', payload);
}

export async function listarEstudios(params?: {
  estado?: string;
  patologia?: string;
  pagina?: number;
  por_pagina?: number;
}): Promise<{ items: EstudioListOut[]; count: number; page: number; page_size: number }> {
  const query = new URLSearchParams();
  if (params?.estado) query.append('estado', params.estado);
  if (params?.patologia) query.append('patologia', params.patologia);
  // GET /api/estudios/ pagina con PageNumberPagination de Ninja (parámetro `page`, TAMANIO_PAGINA por página).
  if (params?.pagina) query.append('page', params.pagina.toString());
  return api.get<{ items: EstudioListOut[]; count: number; page: number; page_size: number }>(
    `/estudios/?${query.toString()}`
  );
}

export async function listarEstudiosAdministrativo(params?: {
  estado?: string;
  con_presupuesto?: boolean;
  pagina?: number;
  por_pagina?: number;
}): Promise<{
  items: Array<{ id: number; paciente: string; patologias: string; genes: number; hallazgos: string; estado: string }>;
  count: number;
  page: number;
  page_size: number;
}> {
  const query = new URLSearchParams();
  if (params?.estado) query.append('estado', params.estado);
  // con_presupuesto=false es un valor válido: viaja como "false" en la URL.
  // Usamos !== undefined (no truthy check) para no descartar false.
  if (params?.con_presupuesto !== undefined) query.append('con_presupuesto', String(params.con_presupuesto));
  if (params?.pagina) query.append('pagina', params.pagina.toString());
  if (params?.por_pagina) query.append('por_pagina', params.por_pagina.toString());
  return api.get<{
    items: Array<{ id: number; paciente: string; patologias: string; genes: number; hallazgos: string; estado: string }>;
    count: number;
    page: number;
    page_size: number;
  }>(`/estudios/administrativo?${query.toString()}`);
}

export async function obtenerEstudio(idEstudio: number): Promise<EstudioOut> {
  return api.get<EstudioOut>(`/estudios/${idEstudio}`);
}

export async function listarSintomas(q: string, limite: number = 10): Promise<{
  publicacion: string | null;
  resultados: Array<{
    sctid: string;
    termino_preferido: string;
    estrategia: string;
    termino_coincidente: string | null;
    similitud: number | null;
    origen: string | null;
  }>;
  simulado: boolean;
}> {
  const query = new URLSearchParams();
  query.append('q', q);
  query.append('limite', limite.toString());
  return api.get(`/sintomas/?${query.toString()}`);
}

export async function listarPatologias(): Promise<PatologiaOut[]> {
  return api.get<PatologiaOut[]>('/estudios/patologias/');
}

export async function genesPorPatologia(idPatologia: number): Promise<{ genes: string[]; simulado: boolean }> {
  return api.get<{ genes: string[]; simulado: boolean }>(`/estudios/patologias/${idPatologia}/genes`);
}

export async function buscarGenes(q: string, limite: number = 8): Promise<{ resultados: string[]; simulado: boolean }> {
  const query = new URLSearchParams({ q, limite: String(limite) });
  return api.get<{ resultados: string[]; simulado: boolean }>(`/estudios/genes/?${query.toString()}`);
}

export async function obtenerSintomasPatologia(idPatologia: number): Promise<Array<{
  sctid: string;
  termino_preferido: string;
  tipo: string;
}>> {
  return api.get(`/estudios/patologias/${idPatologia}/sintomas`);
}

// ============================================================
// Endpoints faltantes (Plan 03, Fase 07)
// ============================================================

export interface AsociarPatologiasPayload {
  id_estudio: number;
  patologias: number[];
}

export async function asociarPatologias(payload: AsociarPatologiasPayload): Promise<EstudioOut> {
  return api.post<EstudioOut>(`/estudios/${payload.id_estudio}/patologias`, payload);
}

export interface AgregarGenesAdicionalesPayload {
  id_estudio: number;
  genes: number[];
}

export async function agregarGenesAdicionales(payload: AgregarGenesAdicionalesPayload): Promise<EstudioOut> {
  return api.post<EstudioOut>(`/estudios/${payload.id_estudio}/genes-adicionales`, payload);
}

export interface SetHallazgosSecundariosPayload {
  id_estudio: number;
  solicita_hallazgos_secundarios: boolean;
}

export async function setHallazgosSecundarios(payload: SetHallazgosSecundariosPayload): Promise<EstudioOut> {
  return api.patch<EstudioOut>(`/estudios/${payload.id_estudio}/hallazgos-secundarios`, payload);
}

export interface ConfigurarSintomasPatologiaPayload {
  cardinal: string;
  secundarios: string[];
  /** Síntomas elegidos en SNOMED que todavía no están en el catálogo; el backend los verifica en SNOMED. */
  nuevos?: Array<{ sctid: string; termino_preferido: string }>;
}

export async function configurarSintomasPatologia(
  idPatologia: number,
  payload: ConfigurarSintomasPatologiaPayload
): Promise<Array<{ sctid: string; termino_preferido: string; tipo: string }>> {
  return api.post(`/estudios/patologias/${idPatologia}/sintomas`, payload);
}

export interface CDSSConsultaPayload {
  sctids: string[];
}

export interface CDSSConsultaResponse {
  compatible: boolean;
  estrategia: string | null;
  patologias: Array<{ codigo: string; nombre: string }>;
  mensaje: string | null;
}

export async function consultarCDSS(payload: CDSSConsultaPayload): Promise<CDSSConsultaResponse> {
  return api.post<CDSSConsultaResponse>('/estudios/cdss/sintomas', payload);
}
