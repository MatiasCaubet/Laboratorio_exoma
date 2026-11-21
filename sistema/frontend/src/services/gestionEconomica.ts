import { api } from './api';
import type {
  Presupuesto,
  EmitirPresupuestoPayload,
  ObraSocialPage,
  Autorizacion,
  CuponLotePayload,
  CuponLoteResponse,
  CuponAsignarMedicoPayload,
  CuponAsignarPacientePayload,
  CuponValidarResponse,
  CuponCanjearPayload,
  CuponPage,
  CuponAsignadoOut,
  MPPreferenciaOut,
} from '@/types';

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

// ============================================================
// Cupones
// ============================================================

export async function crearCuponesGerencia(payload: CuponLotePayload): Promise<CuponLoteResponse> {
  return api.post<CuponLoteResponse>('/cupones/gerencia', payload);
}

export async function asignarCuponAMedico(codigo: string, payload: CuponAsignarMedicoPayload): Promise<CuponValidarResponse> {
  return api.post<CuponValidarResponse>(`/cupones/${codigo}/asignar-medico`, payload);
}

export async function asignarCuponAPaciente(codigo: string, payload: CuponAsignarPacientePayload): Promise<CuponValidarResponse> {
  return api.post<CuponValidarResponse>(`/cupones/${codigo}/asignar-paciente`, payload);
}

export async function validarCupon(codigo: string, payload: CuponCanjearPayload): Promise<CuponValidarResponse> {
  return api.post<CuponValidarResponse>(`/cupones/${codigo}/validar`, payload);
}

export async function canjearCupon(payload: CuponCanjearPayload): Promise<CuponValidarResponse> {
  return api.post<CuponValidarResponse>(`/cupones/${payload.codigo}/canjear`, { paciente_id: payload.paciente_id });
}

export async function listarCuponesGerente(pagina: number = 1, por_pagina: number = 20): Promise<CuponPage> {
  return api.get<CuponPage>(`/cupones/gerente?pagina=${pagina}&por_pagina=${por_pagina}`);
}

export async function listarCuponesMedico(pagina: number = 1, por_pagina: number = 20): Promise<CuponPage> {
  return api.get<CuponPage>(`/cupones/medico?pagina=${pagina}&por_pagina=${por_pagina}`);
}

export async function obtenerCuponPaciente(): Promise<CuponAsignadoOut | null> {
  return api.get<CuponAsignadoOut | null>('/cupones/paciente');
}

// ============================================================
// Pagos
// ============================================================

export async function registrarPago(payload: { id_estudio: number; cupon_codigo?: string; origen?: string }): Promise<{ id_pago: number; importe: number; origen: string; id_estudio: number; id_cupon: number | null; fecha_creacion: string; fecha_actualizacion: string; importe_neto: number | null; porcentaje_descuento_aplicado: number | null }> {
  return api.post('/pagos', { id_estudio: payload.id_estudio, cupon_codigo: payload.cupon_codigo, origen: payload.origen });
}

export async function aplicarCuponAPago(pagoId: number, cupon_codigo: string): Promise<{ id_pago: number; importe: number; origen: string; id_estudio: number; id_cupon: number | null; fecha_creacion: string; fecha_actualizacion: string; importe_neto: number | null; porcentaje_descuento_aplicado: number | null }> {
  return api.post(`/pagos/${pagoId}/aplicar-cupon`, { cupon_codigo });
}

export async function obtenerPagos(estudioId: number): Promise<Array<{ id_pago: number; importe: number; origen: string; id_estudio: number; id_cupon: number | null; fecha_creacion: string; fecha_actualizacion: string; importe_neto: number | null; porcentaje_descuento_aplicado: number | null }>> {
  return api.get(`/pagos/estudio/${estudioId}`);
}

export async function obtenerRegistroFinanciero(estudioId: number): Promise<{ id: number; tipo: string; fecha_creacion: string; pago_id: number | null; autorizacion_id: number | null; obra_social_id: number | null } | null> {
  return api.get(`/registros-financieros/${estudioId}`);
}

export async function crearPreferenciaMP(payload: { id_estudio: number; cupon_codigo?: string; cuotas?: number }) {
  return api.post<MPPreferenciaOut>('/pagos/mercadopago/preferencia', payload);
}
