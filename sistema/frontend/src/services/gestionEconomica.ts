import { api } from './api';
import type {
  Presupuesto,
  EmitirPresupuestoPayload,
  ObraSocialPage,
  Autorizacion,
  Decision,
  EstudioConDecisiones,
  CuponLotePayload,
  CuponLoteResponse,
  CuponAsignarMedicoPayload,
  CuponAsignarPacientePayload,
  CuponValidarResponse,
  CuponCanjearPayload,
  CuponPage,
  CuponAsignadoOut,
  MPPreferenciaOut,
  CrearSolicitudPayload,
  SolicitudOut,
  SolicitudOutPaciente,
  EstadoSolicitud,
} from '@/types';

const BASE = '/gestion-economica';

export async function emitirPresupuesto(payload: EmitirPresupuestoPayload): Promise<Presupuesto> {
  return api.post<Presupuesto>(`${BASE}/presupuestos/emitir`, payload);
}

export async function obtenerPresupuesto(estudioId: number): Promise<Presupuesto> {
  return api.get<Presupuesto>(`${BASE}/presupuestos/${estudioId}`);
}

/** D-43: plazo nuevo para pagar, una sola vez y con el plazo vencido. */
export async function renovarPlazoPago(estudioId: number): Promise<Presupuesto> {
  return api.post<Presupuesto>(`${BASE}/presupuestos/${estudioId}/plazo/renovacion`, {});
}

/** D-43: desistir del estudio con el plazo vencido. No se revierte. */
export async function desistirEstudio(estudioId: number): Promise<Presupuesto> {
  return api.post<Presupuesto>(`${BASE}/presupuestos/${estudioId}/desistimiento`, {});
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
  return api.get<ObraSocialPage>(`${BASE}/obras-sociales?${query.toString()}`);
}

export async function registrarAutorizacion(payload: {
  id_estudio: number;
  id_obra_social: number;
  resultado: 'Autorizada' | 'Rechazada';
}): Promise<Autorizacion> {
  return api.post<Autorizacion>(`${BASE}/autorizaciones`, payload);
}

export async function listarAutorizaciones(estudioId?: number): Promise<Autorizacion[]> {
  const query = estudioId ? `?estudio_id=${estudioId}` : '';
  return api.get<Autorizacion[]>(`${BASE}/autorizaciones${query}`);
}

/** GET /autorizaciones/estudios - Estudios con sus decisiones de autorización (paginado, servidor). */
export async function listarEstudiosConDecisiones(pagina: number = 1): Promise<{
  items: EstudioConDecisiones[];
  count: number;
}> {
  const query = new URLSearchParams();
  query.append('pagina', pagina.toString());
  return api.get<{ items: EstudioConDecisiones[]; count: number }>(
    `${BASE}/autorizaciones/estudios?${query.toString()}`
  );
}

// ============================================================
// Cupones
// ============================================================

export async function crearCuponesGerencia(payload: CuponLotePayload): Promise<CuponLoteResponse> {
  return api.post<CuponLoteResponse>(`${BASE}/cupones/gerencia`, payload);
}

export async function asignarCuponAMedico(codigo: string, payload: CuponAsignarMedicoPayload): Promise<CuponValidarResponse> {
  return api.post<CuponValidarResponse>(`${BASE}/cupones/${codigo}/asignar-medico`, payload);
}

export async function asignarCuponAPaciente(codigo: string, payload: CuponAsignarPacientePayload): Promise<CuponValidarResponse> {
  return api.post<CuponValidarResponse>(`${BASE}/cupones/${codigo}/asignar-paciente`, payload);
}

export async function validarCupon(codigo: string, payload: CuponCanjearPayload): Promise<CuponValidarResponse> {
  return api.post<CuponValidarResponse>(`${BASE}/cupones/${codigo}/validar`, payload);
}

export async function canjearCupon(payload: CuponCanjearPayload): Promise<CuponValidarResponse> {
  return api.post<CuponValidarResponse>(`${BASE}/cupones/${payload.codigo}/canjear`, { paciente_id: payload.paciente_id });
}

export async function listarCuponesGerente(pagina: number = 1, por_pagina: number = 20, estado?: string): Promise<CuponPage> {
  const query = new URLSearchParams();
  query.append('pagina', pagina.toString());
  query.append('por_pagina', por_pagina.toString());
  if (estado) query.append('estado', estado);
  return api.get<CuponPage>(`${BASE}/cupones/gerente?${query.toString()}`);
}

export async function listarCuponesMedico(pagina: number = 1, por_pagina: number = 20, estado?: string): Promise<CuponPage> {
  const query = new URLSearchParams();
  query.append('pagina', pagina.toString());
  query.append('por_pagina', por_pagina.toString());
  if (estado) query.append('estado', estado);
  return api.get<CuponPage>(`${BASE}/cupones/medico?${query.toString()}`);
}

export async function obtenerCuponPaciente(): Promise<CuponAsignadoOut | null> {
  return api.get<CuponAsignadoOut | null>(`${BASE}/cupones/paciente`);
}

// ============================================================
// Pagos
// ============================================================

export async function registrarPago(payload: { id_estudio: number; cupon_codigo?: string; origen?: string; cuotas_totales?: 1 | 3 | 6 | 12 }): Promise<{ id_pago: number; importe: number; origen: string; id_estudio: number; id_cupon: number | null; fecha_creacion: string; fecha_actualizacion: string; importe_neto: number | null; porcentaje_descuento_aplicado: number | null; cuotas_totales: number; cuota_actual: number; monto_por_cuota: number }> {
  return api.post(`${BASE}/pagos`, { id_estudio: payload.id_estudio, cupon_codigo: payload.cupon_codigo, origen: payload.origen, cuotas_totales: payload.cuotas_totales });
}

export async function aplicarCuponAPago(pagoId: number, cupon_codigo: string): Promise<{ id_pago: number; importe: number; origen: string; id_estudio: number; id_cupon: number | null; fecha_creacion: string; fecha_actualizacion: string; importe_neto: number | null; porcentaje_descuento_aplicado: number | null }> {
  return api.post(`${BASE}/pagos/${pagoId}/aplicar-cupon`, { cupon_codigo });
}

export async function obtenerPagos(estudioId: number): Promise<Array<{ id_pago: number; importe: number; origen: string; id_estudio: number; id_cupon: number | null; fecha_creacion: string; fecha_actualizacion: string; importe_neto: number | null; porcentaje_descuento_aplicado: number | null }>> {
  return api.get(`${BASE}/pagos/estudio/${estudioId}`);
}

export async function obtenerRegistroFinanciero(estudioId: number): Promise<{ id: number; tipo: string; fecha_creacion: string; pago_id: number | null; autorizacion_id: number | null; obra_social_id: number | null } | null> {
  return api.get(`${BASE}/registros-financieros/${estudioId}`);
}

export async function crearPreferenciaMP(payload: { id_estudio: number; cupon_codigo?: string; cuotas?: number }) {
  return api.post<MPPreferenciaOut>(`${BASE}/pagos/mercadopago/preferencia`, payload);
}

// ============================================================
// Feature 07: Solicitudes de Obra Social
// ============================================================

/** POST /solicitudes - Paciente crea solicitud de cobertura. */
export async function crearSolicitud(payload: CrearSolicitudPayload): Promise<SolicitudOut> {
  return api.post<SolicitudOut>(`${BASE}/solicitudes`, payload);
}

/** POST /solicitudes/{id_solicitud}/desistir - Paciente desiste de la solicitud. */
export async function desistirSolicitud(idSolicitud: number): Promise<SolicitudOutPaciente> {
  return api.post<SolicitudOutPaciente>(`${BASE}/solicitudes/${idSolicitud}/desistir`, {});
}

/** POST /solicitudes/{id_solicitud}/reclamo - Paciente carga PDF de reclamo (multipart). */
export async function cargarReclamo(idSolicitud: number, archivo: File): Promise<SolicitudOutPaciente> {
  const formData = new FormData();
  formData.append('archivo', archivo);
  return api.postForm<SolicitudOutPaciente>(`${BASE}/solicitudes/${idSolicitud}/reclamo`, formData);
}

/** POST /solicitudes/{id_solicitud}/reclamo/presentar - Administrativo presenta reclamo. */
export async function presentarReclamo(idSolicitud: number): Promise<SolicitudOut> {
  return api.post<SolicitudOut>(`${BASE}/solicitudes/${idSolicitud}/reclamo/presentar`, {});
}

/** GET /solicitudes/{id_solicitud}/reclamo/archivo - Descarga PDF del reclamo. */
export async function descargarReclamoArchivo(idSolicitud: number, nombreArchivo: string): Promise<void> {
  return api.descargar(`${BASE}/solicitudes/${idSolicitud}/reclamo/archivo`, nombreArchivo);
}

/** GET /solicitudes/estudio/{id_estudio} - Obtiene solicitud vigente de un estudio. */
export async function obtenerSolicitudEstudio(idEstudio: number): Promise<SolicitudOut | SolicitudOutPaciente> {
  return api.get<SolicitudOut | SolicitudOutPaciente>(`${BASE}/solicitudes/estudio/${idEstudio}`);
}

/** GET /solicitudes - Administrativo lista solicitudes con filtro y paginación. */
export async function listarSolicitudes(params?: {
  estado?: EstadoSolicitud;
  pagina?: number;
  por_pagina?: number;
}): Promise<SolicitudOut[]> {
  const query = new URLSearchParams();
  if (params?.estado) query.append('estado', params.estado);
  if (params?.pagina) query.append('pagina', params.pagina.toString());
  if (params?.por_pagina) query.append('por_pagina', params.por_pagina.toString());
  return api.get<SolicitudOut[]>(`${BASE}/solicitudes?${query.toString()}`);
}

/** POST /solicitudes/{id_solicitud}/autorizar - Administrativo autoriza solicitud. */
export async function autorizarSolicitud(idSolicitud: number, porcentaje?: number | null): Promise<SolicitudOut> {
  return api.post<SolicitudOut>(`${BASE}/solicitudes/${idSolicitud}/autorizar`, { porcentaje });
}

/** POST /solicitudes/{id_solicitud}/rechazar - Administrativo rechaza solicitud con motivo. */
export async function rechazarSolicitud(idSolicitud: number, motivo: string): Promise<SolicitudOut> {
  return api.post<SolicitudOut>(`${BASE}/solicitudes/${idSolicitud}/rechazar`, { motivo });
}
