import { useState, useCallback } from 'react';
import type {
  Presupuesto,
  EmitirPresupuestoPayload,
  ObraSocialPage,
  Autorizacion,
  CuponLoteResponse,
  CuponValidarResponse,
  CuponCanjearPayload,
  CuponPage,
  CuponAsignadoOut,
  Pago,
  RegistroFinanciero,
  MPPreferenciaOut,
  CrearSolicitudPayload,
  SolicitudOut,
  SolicitudOutPaciente,
  EstadoSolicitud,
  EstudioConDecisiones,
} from '@/types';
import {
  emitirPresupuesto,
  obtenerPresupuesto,
  listarObrasSociales,
  registrarAutorizacion,
  listarAutorizaciones,
  crearCuponesGerencia,
  asignarCuponAMedico,
  asignarCuponAPaciente,
  validarCupon,
  canjearCupon,
  listarCuponesGerente,
  listarCuponesMedico,
  obtenerCuponPaciente,
  registrarPago,
  aplicarCuponAPago,
  obtenerPagos,
  obtenerRegistroFinanciero,
  crearPreferenciaMP,
  crearSolicitud,
  desistirSolicitud,
  cargarReclamo,
  presentarReclamo,
  descargarReclamoArchivo,
  obtenerSolicitudEstudio,
  listarSolicitudes,
  listarEstudiosConDecisiones,
} from '@/services/gestionEconomica';
import { ApiError } from '@/services/api';

interface UseGestionEconomicaReturn {
  emitirPresupuesto: (payload: EmitirPresupuestoPayload) => Promise<Presupuesto | null>;
  obtenerPresupuesto: (estudioId: number) => Promise<Presupuesto | null>;
  listarObrasSociales: (params?: { buscar?: string, pagina?: number, por_pagina?: number }) => Promise<ObraSocialPage | null>;
  registrarAutorizacion: (payload: { id_estudio: number, id_obra_social: number, resultado: 'Autorizada' | 'Rechazada' }) => Promise<Autorizacion | null>;
  listarAutorizaciones: (estudioId?: number) => Promise<Autorizacion[] | null>;
  crearCuponesGerencia: (payload: { gerente_id: string, cantidad: number, porcentaje_descuento: number }) => Promise<CuponLoteResponse | null>;
  asignarCuponAMedico: (codigo: string, payload: { gerente_id: string, medico_id: string }) => Promise<CuponValidarResponse | null>;
  asignarCuponAPaciente: (codigo: string, payload: { medico_id: string, paciente_id: string }) => Promise<CuponValidarResponse | null>;
  validarCupon: (codigo: string, payload: CuponCanjearPayload) => Promise<CuponValidarResponse | null>;
  canjearCupon: (payload: CuponCanjearPayload) => Promise<CuponValidarResponse | null>;
  listarCuponesGerente: (pagina?: number, por_pagina?: number, estado?: string) => Promise<CuponPage | null>;
  listarCuponesMedico: (pagina?: number, por_pagina?: number, estado?: string) => Promise<CuponPage | null>;
  obtenerCuponPaciente: () => Promise<CuponAsignadoOut | null>;
  registrarPago: (payload: { id_estudio: number, cupon_codigo?: string, origen?: string, cuotas_totales?: 1 | 3 | 6 | 12 }) => Promise<Pago | null>;
  aplicarCuponAPago: (pagoId: number, cupon_codigo: string) => Promise<Pago | null>;
  obtenerPagos: (estudioId: number) => Promise<Pago[] | null>;
  obtenerRegistroFinanciero: (estudioId: number) => Promise<RegistroFinanciero | null>;
  crearPreferenciaMP: (payload: { id_estudio: number, cupon_codigo?: string, cuotas?: number }) => Promise<MPPreferenciaOut | null>;
  // Feature 07: Solicitudes de Obra Social
  crearSolicitud: (payload: CrearSolicitudPayload) => Promise<SolicitudOut | null>;
  desistirSolicitud: (idSolicitud: number) => Promise<SolicitudOutPaciente | null>;
  cargarReclamo: (idSolicitud: number, archivo: File) => Promise<SolicitudOutPaciente | null>;
  presentarReclamo: (idSolicitud: number) => Promise<SolicitudOut | null>;
  descargarReclamoArchivo: (idSolicitud: number, nombreArchivo: string) => Promise<void | null>;
  obtenerSolicitudEstudio: (idEstudio: number) => Promise<SolicitudOut | SolicitudOutPaciente | null>;
  listarSolicitudes: (params?: { estado?: EstadoSolicitud; pagina?: number; por_pagina?: number }) => Promise<SolicitudOut[] | null>;
  listarEstudiosConDecisiones: (pagina?: number) => Promise<{ items: EstudioConDecisiones[]; count: number } | null>;
  loading: boolean;
  error: string | null;
  errorDetalleProveedor: string | null;
  clearError: () => void;
}

export function useGestionEconomica(): UseGestionEconomicaReturn {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorDetalleProveedor, setErrorDetalleProveedor] = useState<string | null>(null);

  const clearError = useCallback(() => {
    setError(null);
    setErrorDetalleProveedor(null);
  }, []);

  const handleRequest = useCallback(async <T,>(fn: () => Promise<T>): Promise<T | null> => {
    setLoading(true);
    setError(null);
    setErrorDetalleProveedor(null);
    try {
      const result = await fn();
      return result;
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.detail);
        setErrorDetalleProveedor(err.detalleProveedor ?? null);
      } else if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Error desconocido');
      }
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const emitirPresupuestoFn = useCallback(
    (payload: EmitirPresupuestoPayload) => handleRequest(() => emitirPresupuesto(payload)),
    [handleRequest]
  );

  const obtenerPresupuestoFn = useCallback(
    (estudioId: number) => handleRequest(() => obtenerPresupuesto(estudioId)),
    [handleRequest]
  );

  const listarObrasSocialesFn = useCallback(
    (params?: { buscar?: string, pagina?: number, por_pagina?: number }) => handleRequest(() => listarObrasSociales(params)),
    [handleRequest]
  );

  const registrarAutorizacionFn = useCallback(
    (payload: { id_estudio: number, id_obra_social: number, resultado: 'Autorizada' | 'Rechazada' }) => handleRequest(() => registrarAutorizacion(payload)),
    [handleRequest]
  );

  const listarAutorizacionesFn = useCallback(
    (estudioId?: number) => handleRequest(() => listarAutorizaciones(estudioId)),
    [handleRequest]
  );

  const crearCuponesGerenciaFn = useCallback(
    (payload: { gerente_id: string, cantidad: number, porcentaje_descuento: number }) => handleRequest(() => crearCuponesGerencia(payload)),
    [handleRequest]
  );

  const asignarCuponAMedicoFn = useCallback(
    (codigo: string, payload: { gerente_id: string, medico_id: string }) => handleRequest(() => asignarCuponAMedico(codigo, payload)),
    [handleRequest]
  );

  const asignarCuponAPacienteFn = useCallback(
    (codigo: string, payload: { medico_id: string, paciente_id: string }) => handleRequest(() => asignarCuponAPaciente(codigo, payload)),
    [handleRequest]
  );

  const validarCuponFn = useCallback(
    (codigo: string, payload: CuponCanjearPayload) => handleRequest(() => validarCupon(codigo, payload)),
    [handleRequest]
  );

  const canjearCuponFn = useCallback(
    (payload: CuponCanjearPayload) => handleRequest(() => canjearCupon(payload)),
    [handleRequest]
  );

  const listarCuponesGerenteFn = useCallback(
    (pagina?: number, por_pagina?: number, estado?: string) => handleRequest(() => listarCuponesGerente(pagina, por_pagina, estado)),
    [handleRequest]
  );

  const listarCuponesMedicoFn = useCallback(
    (pagina?: number, por_pagina?: number, estado?: string) => handleRequest(() => listarCuponesMedico(pagina, por_pagina, estado)),
    [handleRequest]
  );

  const obtenerCuponPacienteFn = useCallback(
    () => handleRequest(() => obtenerCuponPaciente()),
    [handleRequest]
  );

  const registrarPagoFn = useCallback(
    (payload: { id_estudio: number, cupon_codigo?: string, origen?: string, cuotas_totales?: 1 | 3 | 6 | 12 }) => handleRequest(() => registrarPago(payload)),
    [handleRequest]
  );

  const aplicarCuponAPagoFn = useCallback(
    (pagoId: number, cupon_codigo: string) => handleRequest(() => aplicarCuponAPago(pagoId, cupon_codigo)),
    [handleRequest]
  );

  const obtenerPagosFn = useCallback(
    (estudioId: number) => handleRequest(() => obtenerPagos(estudioId)),
    [handleRequest]
  );

  const obtenerRegistroFinancieroFn = useCallback(
    (estudioId: number) => handleRequest(() => obtenerRegistroFinanciero(estudioId)),
    [handleRequest]
  );

  const crearPreferenciaMPFn = useCallback(
    (payload: { id_estudio: number, cupon_codigo?: string, cuotas?: number }) => handleRequest(() => crearPreferenciaMP(payload)),
    [handleRequest]
  );

  // Feature 07: Solicitudes de Obra Social
  const crearSolicitudFn = useCallback(
    (payload: CrearSolicitudPayload) => handleRequest(() => crearSolicitud(payload)),
    [handleRequest]
  );

  const desistirSolicitudFn = useCallback(
    (idSolicitud: number) => handleRequest(() => desistirSolicitud(idSolicitud)),
    [handleRequest]
  );

  const cargarReclamoFn = useCallback(
    (idSolicitud: number, archivo: File) => handleRequest(() => cargarReclamo(idSolicitud, archivo)),
    [handleRequest]
  );

  const presentarReclamoFn = useCallback(
    (idSolicitud: number) => handleRequest(() => presentarReclamo(idSolicitud)),
    [handleRequest]
  );

  const descargarReclamoArchivoFn = useCallback(
    (idSolicitud: number, nombreArchivo: string) => handleRequest(() => descargarReclamoArchivo(idSolicitud, nombreArchivo)),
    [handleRequest]
  );

  const obtenerSolicitudEstudioFn = useCallback(
    (idEstudio: number) => handleRequest(() => obtenerSolicitudEstudio(idEstudio)),
    [handleRequest]
  );

  const listarSolicitudesFn = useCallback(
    (params?: { estado?: EstadoSolicitud; pagina?: number; por_pagina?: number }) => handleRequest(() => listarSolicitudes(params)),
    [handleRequest]
  );

  const listarEstudiosConDecisionesFn = useCallback(
    (pagina?: number) => handleRequest(() => listarEstudiosConDecisiones(pagina)),
    [handleRequest]
  );

  return {
    emitirPresupuesto: emitirPresupuestoFn,
    obtenerPresupuesto: obtenerPresupuestoFn,
    listarObrasSociales: listarObrasSocialesFn,
    registrarAutorizacion: registrarAutorizacionFn,
    listarAutorizaciones: listarAutorizacionesFn,
    crearCuponesGerencia: crearCuponesGerenciaFn,
    asignarCuponAMedico: asignarCuponAMedicoFn,
    asignarCuponAPaciente: asignarCuponAPacienteFn,
    validarCupon: validarCuponFn,
    canjearCupon: canjearCuponFn,
    listarCuponesGerente: listarCuponesGerenteFn,
    listarCuponesMedico: listarCuponesMedicoFn,
    obtenerCuponPaciente: obtenerCuponPacienteFn,
    registrarPago: registrarPagoFn,
    aplicarCuponAPago: aplicarCuponAPagoFn,
    obtenerPagos: obtenerPagosFn,
    obtenerRegistroFinanciero: obtenerRegistroFinancieroFn,
    crearPreferenciaMP: crearPreferenciaMPFn,
    // Feature 07: Solicitudes de Obra Social
    crearSolicitud: crearSolicitudFn,
    desistirSolicitud: desistirSolicitudFn,
    cargarReclamo: cargarReclamoFn,
    presentarReclamo: presentarReclamoFn,
    descargarReclamoArchivo: descargarReclamoArchivoFn,
    obtenerSolicitudEstudio: obtenerSolicitudEstudioFn,
    listarSolicitudes: listarSolicitudesFn,
    listarEstudiosConDecisiones: listarEstudiosConDecisionesFn,
    loading,
    error,
    errorDetalleProveedor,
    clearError,
  };
}